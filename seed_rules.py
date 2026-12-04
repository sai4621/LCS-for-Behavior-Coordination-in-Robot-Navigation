"""Hand-written starting rules for seeded XCS, in the 15-bit state encoding.

The baseline written as XCS classifiers. The state can't hold the baseline's
memory (where wall-following started, how long it has run) or compare two
sectors, so these are an approximation of it, not a copy:

  1. Front near                                            -> AVOID_OBSTACLE
  2. Wall-following and the goal direction is open          -> GO_TO_GOAL
  3. Wall-following otherwise                               -> keep following that wall
  4. Goal direction blocked (or stuck with something ahead) -> follow the wall on that side
  5. Otherwise                                              -> GO_TO_GOAL

Each rule's starting prediction is its priority, so where rules for different
behaviors overlap the higher one wins until XCS learns otherwise. XCS averages
overlapping rules for the same behavior, so those are kept apart (the default
GO_TO_GOAL rule doesn't match while wall-following).
"""
from behaviors import AVOID_OBSTACLE, FOLLOW_LEFT_WALL, FOLLOW_RIGHT_WALL, GO_TO_GOAL
from state_encoder import DISTANCE_CODES, GOAL_CODES

NEAR = DISTANCE_CODES["near"]
FAR = DISTANCE_CODES["far"]
BLOCKED = "0#"      # near or medium: under MEDIUM_LIMIT, the baseline's "goal direction blocked"
OPEN = "1#"         # far or clear
FOLLOWING = "1#"    # active behavior is FOLLOW_LEFT_WALL (10) or FOLLOW_RIGHT_WALL (11)
NOT_FOLLOWING = "0#"

EMERGENCY, LEAVE, KEEP, START, DEFAULT = 400.0, 300.0, 200.0, 100.0, 50.0  # on the reward scale (goal +1000)


def condition(F="##", FL="##", FR="##", L="##", R="##", goal="##", stuck="#", active="##"):
    return F + FL + FR + L + R + goal + stuck + active


def _rules(memory=False):
    ahead, left, right = GOAL_CODES["ahead"], GOAL_CODES["left"], GOAL_CODES["right"]
    # With the memory bit (decisions.py), leave a wall only once closer to the goal than where following
    # started, as the baseline's Bug2 rule does. Every other rule ignores the bit.
    leave, other = ("1", "#") if memory else ("", "")
    rules = [
        (condition(F=NEAR) + other, AVOID_OBSTACLE, EMERGENCY),
        (condition(F=OPEN, goal=ahead, active=FOLLOWING) + leave, GO_TO_GOAL, LEAVE),
        (condition(FL=OPEN, L=OPEN, goal=left, active=FOLLOWING) + leave, GO_TO_GOAL, LEAVE),
        (condition(FR=OPEN, R=OPEN, goal=right, active=FOLLOWING) + leave, GO_TO_GOAL, LEAVE),
        (condition(active=format(FOLLOW_LEFT_WALL, "02b")), FOLLOW_LEFT_WALL, KEEP),
        (condition(active=format(FOLLOW_RIGHT_WALL, "02b")), FOLLOW_RIGHT_WALL, KEEP),
        (condition(L=BLOCKED, goal=left, active=NOT_FOLLOWING), FOLLOW_LEFT_WALL, START),
        (condition(FL=BLOCKED, goal=left, active=NOT_FOLLOWING), FOLLOW_LEFT_WALL, START),
        (condition(R=BLOCKED, goal=right, active=NOT_FOLLOWING), FOLLOW_RIGHT_WALL, START),
        (condition(FR=BLOCKED, goal=right, active=NOT_FOLLOWING), FOLLOW_RIGHT_WALL, START),
        (condition(active=NOT_FOLLOWING), GO_TO_GOAL, DEFAULT),
    ]
    rules = rules[:4] + [(cond + other, action, priority) for cond, action, priority in rules[4:]]
    # goal ahead but blocked, or stuck with something ahead: wall on the nearer side, either if no side is near
    for front, stuck in ((BLOCKED, "#"), (FAR, "1")):
        rules += [
            (condition(F=front, FL=BLOCKED, goal=ahead, stuck=stuck, active=NOT_FOLLOWING) + other,
             FOLLOW_LEFT_WALL, START + 10),
            (condition(F=front, FR=BLOCKED, goal=ahead, stuck=stuck, active=NOT_FOLLOWING) + other,
             FOLLOW_RIGHT_WALL, START + 10),
            (condition(F=front, goal=ahead, stuck=stuck, active=NOT_FOLLOWING) + other, FOLLOW_LEFT_WALL, START),
            (condition(F=front, goal=ahead, stuck=stuck, active=NOT_FOLLOWING) + other, FOLLOW_RIGHT_WALL, START),
        ]
    return rules


SEED_RULES = _rules()
SEED_RULES_MEMORY = _rules(memory=True)  # 16 bits, for memory=1
