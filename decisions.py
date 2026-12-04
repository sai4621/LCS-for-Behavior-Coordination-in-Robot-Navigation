"""How long XCS keeps a behavior before choosing again, and what it learns from in between.

With hold=0 XCS chooses every 0.5 s decision step, as in the proposal. A 0.5 s
step moves the robot about 9 cm, so one choice barely changes what happens next
and the four behaviors end up with almost the same value everywhere (see the
report's Results). With hold=S > 0 the chosen behavior keeps running until the
sensed state has changed and at least S seconds have passed. An obstacle coming
within the near band of a front sector always ends the hold, so a held behavior
can't drive into something it would otherwise react to.

XCS then learns once per held behavior, from the rewards of all its steps
discounted step by step (a semi-Markov update):

    target = r_0 + g r_1 + ... + g^(k-1) r_(k-1) + g^k max P(next state)

With hold=0 every hold is one step long and this is the usual update.

memory=1 adds a 16th state bit, the one fact the baseline uses to leave a wall
(Bug2): 1 while following a wall once the goal is at least 0.1 m closer than
when following started, else 0. It comes from the robot's own goal distance,
not the map. Without it, "following a wall, goal ahead and open" looks the same
whether leaving the wall is progress or a dead end.

The settings live in the same "name=value,..." text as XCS's own parameters
(--xcs), and are saved with the population, so evaluation uses the hold the
population was trained with:

    hold=2,goal_reward=100,collision_reward=-50,memory=1,gamma=0.9
"""
from state_encoder import DISTANCE_CODES
from xcs import PARAMETERS

SENSED_BITS = 13          # the state without the 2 active-behavior bits
BASE_LENGTH = 15          # the proposal's state; the memory bit comes after it
LEAVE_MARGIN = 0.10       # m closer than where following started, as in the baseline
FOLLOWING = (2, 3)        # FOLLOW_LEFT_WALL, FOLLOW_RIGHT_WALL
FRONT_SECTORS = (0, 2, 4)  # bit offsets of F, FL and FR
NEAR = DISTANCE_CODES["near"]

# name -> (type, default). The rewards only change training; evaluation logs the
# proposal's rewards so total reward stays comparable with the baseline.
CONTROLLER_SETTINGS = {
    "hold": (float, 0.0),
    "goal_reward": (float, 1000.0),
    "collision_reward": (float, -500.0),
    "memory": (int, 0),
}


def parse_settings(text):
    """'gamma=0.8,hold=2' -> ({'gamma': 0.8}, {'hold': 2.0}): XCS parameters and controller settings."""
    xcs, controller = {}, {}
    for item in filter(None, (part.strip() for part in (text or "").split(","))):
        name, sep, value = item.partition("=")
        name = name.strip()
        if sep and name in PARAMETERS:
            xcs[name] = PARAMETERS[name](value.strip())
        elif sep and name in CONTROLLER_SETTINGS:
            controller[name] = CONTROLLER_SETTINGS[name][0](value.strip())
        else:
            names = ", ".join([*PARAMETERS, *CONTROLLER_SETTINGS])
            raise ValueError(f"unknown XCS setting {item!r}, use name=value with one of {names}")
    if controller.get("hold", 0.0) < 0:
        raise ValueError("hold must be at least 0")
    if controller.get("memory", 0) not in (0, 1):
        raise ValueError("memory must be 0 or 1")
    return xcs, controller


def with_defaults(controller):
    return {name: controller.get(name, default) for name, (_, default) in CONTROLLER_SETTINGS.items()}


def keep_behavior(state, chosen_state, held, hold):
    """True if the behavior chosen in chosen_state should keep running after held seconds."""
    if hold <= 0:
        return False
    for i in FRONT_SECTORS:
        if state[i:i + 2] == NEAR and chosen_state[i:i + 2] != NEAR:
            return False
    return held < hold - 1e-6 or sensed(state) == sensed(chosen_state)


def sensed(state):
    """The state without the active-behavior bits (the memory bit counts as sensed)."""
    return state[:SENSED_BITS] + state[BASE_LENGTH:]


class WallMemory:
    """Goal distance when the current wall-following started, for the memory bit."""

    def __init__(self):
        self.start_distance = None

    def chosen(self, previous, action, goal_distance):
        """Call when a behavior is chosen."""
        if action not in FOLLOWING:
            self.start_distance = None
        elif action != previous or self.start_distance is None:
            self.start_distance = goal_distance

    def bit(self, action, goal_distance):
        closer = (action in FOLLOWING and self.start_distance is not None
                  and goal_distance <= self.start_distance - LEAVE_MARGIN)
        return "1" if closer else "0"


class HeldReward:
    """Discounted reward of one held behavior: r_0 + g r_1 + ..., and g^steps for the next state."""

    def __init__(self, gamma):
        self.gamma = gamma
        self.reward = 0.0
        self.steps = 0

    def add(self, reward):
        self.reward += self.gamma ** self.steps * reward
        self.steps += 1

    @property
    def discount(self):
        return self.gamma ** self.steps
