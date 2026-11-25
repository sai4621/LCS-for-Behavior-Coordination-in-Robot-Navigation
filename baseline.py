"""Handwritten IF-THEN behavior selector (the experimental baseline).

Uses the same behavior library (behaviors.py) and the same observations as the
XCS controller, and exposes the same ``select_action`` -> action-ID interface,
so the two controllers are directly comparable.

Rules, in priority order (one decision every 0.5 s):
  1. Emergency: F < DANGER or FL/FR < DIAG_DANGER          -> AVOID_OBSTACLE,
     held until F is beyond NEAR_LIMIT (hysteresis)
  2. Currently wall-following:
       a. held >= MIN_HOLD decisions, goal direction clear, and closer to the
          goal than where following started (Bug2-style leave rule) -> GO_TO_GOAL
       b. followed too long (MAX_FOLLOW) and goal direction clear  -> GO_TO_GOAL
       c. looped back to where following started (circling an island), or stuck
          for SWITCH_AFTER consecutive decisions -> follow the OTHER wall
       d. otherwise keep following the same wall
  3. Goal direction blocked (< MEDIUM_LIMIT), or stuck with an obstacle within
     FAR_LIMIT toward the goal -> start wall-following on
     the side of the nearer obstacle (tie -> keep the obstacle on the side away
     from the goal)
  4. Otherwise -> GO_TO_GOAL
"""

import math

from behaviors import AVOID_OBSTACLE, FOLLOW_LEFT_WALL, FOLLOW_RIGHT_WALL, GO_TO_GOAL
from state_encoder import FAR_LIMIT, MEDIUM_LIMIT, NEAR_LIMIT

DANGER = 0.6 * NEAR_LIMIT      # ~0.21 m: emergency avoidance threshold (front sector)
DIAG_DANGER = 0.15             # m: diagonal sectors (lets the robot pass along obstacles in gaps)
CLEAR = MEDIUM_LIMIT           # 0.75 m: goal direction counts as clear beyond this
MIN_HOLD = 4                   # decisions (2 s) before a wall-follow may end
# Wall-following must be allowed to move AWAY from the goal for a long time (dead ends,
# serpentine corridors), so goal-progress "stuck" only triggers a side switch after a
# long continuous stretch. Switching early made the robot oscillate in dead ends.
SWITCH_AFTER = 120             # consecutive stuck decisions (60 s) before switching side
MAX_FOLLOW = 240               # decisions (120 s) before leaving whenever the goal is clear
LEAVE_MARGIN = 0.10            # m of goal progress required to leave the wall
SIDE_TIE = 0.10                # m: left/right spaces within this count as equal
# Loop ("island") detection, needs obs.position: back within LOOP_RADIUS of the point
# where following started, after having been LOOP_LEAVE away -> circling a free-standing
# obstacle, so switch to the other wall.
LOOP_RADIUS = 0.35             # m
LOOP_LEAVE = 1.0               # m


class Baseline:
    def __init__(self):
        self.reset()

    def reset(self):
        """Clear wall-following memory (call at every episode start)."""
        self.following = None          # FOLLOW_LEFT_WALL / FOLLOW_RIGHT_WALL / None
        self.avoiding = False
        self.follow_decisions = 0
        self.stuck_decisions = 0
        self.hit_distance = None
        self.hit_position = None
        self.left_hit_area = False

    def _start_following(self, obs, behavior):
        self.following = behavior
        self.follow_decisions = 0
        self.stuck_decisions = 0
        self.hit_distance = obs.goal_distance
        self.hit_position = obs.position
        self.left_hit_area = False
        return behavior

    @staticmethod
    def _choose_side(obs):
        left_space = min(obs.left, obs.front_left)
        right_space = min(obs.right, obs.front_right)
        if abs(left_space - right_space) <= SIDE_TIE:
            # Goal on the left -> go around keeping the obstacle on the right.
            return FOLLOW_RIGHT_WALL if obs.goal_bearing > 0 else FOLLOW_LEFT_WALL
        return FOLLOW_LEFT_WALL if left_space < right_space else FOLLOW_RIGHT_WALL

    def _looped(self, obs):
        if obs.position is None or self.hit_position is None:
            return False
        away = math.dist(obs.position, self.hit_position)
        if away > LOOP_LEAVE:
            self.left_hit_area = True
        return self.left_hit_area and away < LOOP_RADIUS

    def select_action(self, obs):
        goal_clear = obs.distance_toward_goal() >= CLEAR

        # 1. Emergency avoidance (wall-follow memory is kept and resumed after).
        #    Hysteresis: once triggered, keep avoiding until the front is clear past
        #    NEAR_LIMIT; otherwise AVOID and wall-follow alternate every decision.
        diagonal = min(obs.front_left, obs.front_right)
        danger = obs.front < DANGER or diagonal < DIAG_DANGER
        if danger or (self.avoiding and obs.front < NEAR_LIMIT):
            self.avoiding = True
            return AVOID_OBSTACLE
        self.avoiding = False

        # 2. Wall-following in progress.
        if self.following is not None:
            self.follow_decisions += 1
            progressed = obs.goal_distance < self.hit_distance - LEAVE_MARGIN
            if self.follow_decisions >= MIN_HOLD and goal_clear and progressed:
                self.reset()
                return GO_TO_GOAL
            if self.follow_decisions >= MAX_FOLLOW and goal_clear:
                self.reset()
                return GO_TO_GOAL
            self.stuck_decisions = self.stuck_decisions + 1 if obs.stuck else 0
            if self._looped(obs) or self.stuck_decisions >= SWITCH_AFTER:
                other = FOLLOW_RIGHT_WALL if self.following == FOLLOW_LEFT_WALL else FOLLOW_LEFT_WALL
                return self._start_following(obs, other)
            return self.following

        # 3. Blocked toward the goal, or stuck with something in the goal direction:
        #    go around the obstacle. (Stuck alone is not enough: an avoidance turn
        #    also sets it, and the goal may then lie in open space.)
        toward_goal = obs.distance_toward_goal()
        if not goal_clear or (obs.stuck and toward_goal < FAR_LIMIT):
            return self._start_following(obs, self._choose_side(obs))

        # 4. Free path.
        return GO_TO_GOAL


_default = Baseline()


def select_action(obs):
    """Module-level convenience using a shared Baseline instance."""
    return _default.select_action(obs)
