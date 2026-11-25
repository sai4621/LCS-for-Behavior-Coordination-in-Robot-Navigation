import math
import unittest

import baseline
from baseline import Baseline
from behaviors import AVOID_OBSTACLE, FOLLOW_LEFT_WALL, FOLLOW_RIGHT_WALL, GO_TO_GOAL
from sensors import Observation

CLEAR = [3.5] * 5


def obs(sectors=None, bearing=0.0, distance=3.0, stuck=False):
    return Observation(list(sectors or CLEAR), bearing, distance, stuck)


class TestBaseline(unittest.TestCase):
    def setUp(self):
        self.ctrl = Baseline()

    def test_free_path_goes_to_goal(self):
        self.assertEqual(self.ctrl.select_action(obs()), GO_TO_GOAL)

    def test_emergency_avoid(self):
        self.assertEqual(self.ctrl.select_action(obs([0.15, 3.5, 3.5, 3.5, 3.5])), AVOID_OBSTACLE)
        self.assertEqual(self.ctrl.select_action(obs([3.5, 0.1, 3.5, 3.5, 3.5])), AVOID_OBSTACLE)
        self.ctrl.reset()
        self.assertNotEqual(self.ctrl.select_action(obs([3.5, 0.18, 3.5, 3.5, 3.5])), AVOID_OBSTACLE)

    def test_blocked_goal_starts_wall_follow_on_obstacle_side(self):
        # Obstacle ahead and to the left -> follow the left wall.
        self.assertEqual(self.ctrl.select_action(obs([0.5, 0.4, 2.0, 0.5, 2.0])), FOLLOW_LEFT_WALL)
        self.ctrl.reset()
        self.assertEqual(self.ctrl.select_action(obs([0.5, 2.0, 0.4, 2.0, 0.5])), FOLLOW_RIGHT_WALL)

    def test_tie_uses_goal_side(self):
        # Symmetric blockage, goal slightly left -> keep obstacle on the right.
        self.assertEqual(self.ctrl.select_action(obs([0.5, 1.0, 1.0, 1.0, 1.0], bearing=0.1)),
                         FOLLOW_RIGHT_WALL)

    def test_goal_sideways_but_clear_goes_to_goal(self):
        # Wall ahead, but the goal is to the left and that direction is open.
        self.assertEqual(self.ctrl.select_action(obs([0.5, 3.5, 3.5, 3.5, 3.5], bearing=math.radians(90))),
                         GO_TO_GOAL)

    def test_wall_follow_holds_then_leaves_after_progress(self):
        blocked = obs([0.5, 0.4, 2.0, 0.5, 2.0], distance=3.0)
        self.assertEqual(self.ctrl.select_action(blocked), FOLLOW_LEFT_WALL)
        # Goal clear immediately, but MIN_HOLD not reached -> keep following.
        for _ in range(baseline.MIN_HOLD - 1):
            self.assertEqual(self.ctrl.select_action(obs(distance=2.5)), FOLLOW_LEFT_WALL)
        # Held long enough, goal clear, closer than the hit point -> leave.
        self.assertEqual(self.ctrl.select_action(obs(distance=2.5)), GO_TO_GOAL)
        self.assertIsNone(self.ctrl.following)

    def test_wall_follow_does_not_leave_without_progress(self):
        self.ctrl.select_action(obs([0.5, 0.4, 2.0, 0.5, 2.0], distance=3.0))
        for _ in range(baseline.MIN_HOLD + 3):
            self.assertEqual(self.ctrl.select_action(obs(distance=3.2)), FOLLOW_LEFT_WALL)

    def test_stuck_wall_follow_switches_side(self):
        blocked = [0.5, 0.4, 2.0, 0.5, 2.0]
        self.ctrl.select_action(obs(blocked))
        actions = [self.ctrl.select_action(obs(blocked, stuck=True)) for _ in range(baseline.SWITCH_AFTER)]
        self.assertEqual(actions[-1], FOLLOW_RIGHT_WALL)
        self.assertTrue(all(a == FOLLOW_LEFT_WALL for a in actions[:-1]))

    def test_stuck_with_open_goal_direction_keeps_going_to_goal(self):
        self.assertEqual(self.ctrl.select_action(obs(stuck=True)), GO_TO_GOAL)

    def test_stuck_with_obstacle_toward_goal_starts_wall_follow(self):
        # Goal sector reads 1.0 m: "clear" (>= 0.75) but something is there.
        self.assertIn(self.ctrl.select_action(obs([1.0, 2.0, 2.0, 2.0, 2.0], stuck=True)),
                      (FOLLOW_LEFT_WALL, FOLLOW_RIGHT_WALL))

    def test_avoid_hysteresis(self):
        self.assertEqual(self.ctrl.select_action(obs([0.15, 3.5, 3.5, 3.5, 3.5])), AVOID_OBSTACLE)
        # Front still inside NEAR_LIMIT -> keep avoiding.
        self.assertEqual(self.ctrl.select_action(obs([0.30, 3.5, 3.5, 3.5, 3.5])), AVOID_OBSTACLE)
        # Front clear -> resume normal rules.
        self.assertEqual(self.ctrl.select_action(obs([1.0, 3.5, 3.5, 3.5, 3.5])), GO_TO_GOAL)

    def test_loop_around_island_switches_wall(self):
        blocked = [0.5, 0.4, 2.0, 0.5, 2.0]
        start = Observation(blocked, 0.0, 3.0, position=(0.0, 0.0))
        self.assertEqual(self.ctrl.select_action(start), FOLLOW_LEFT_WALL)
        far = Observation(blocked, 0.0, 3.2, position=(1.5, 0.0))
        self.assertEqual(self.ctrl.select_action(far), FOLLOW_LEFT_WALL)
        back = Observation(blocked, 0.0, 3.0, position=(0.1, 0.1))
        self.assertEqual(self.ctrl.select_action(back), FOLLOW_RIGHT_WALL)

    def test_no_loop_detection_without_position(self):
        blocked = [0.5, 0.4, 2.0, 0.5, 2.0]
        for _ in range(20):
            self.assertEqual(self.ctrl.select_action(obs(blocked)), FOLLOW_LEFT_WALL)

    def test_emergency_keeps_wall_follow_memory(self):
        self.ctrl.select_action(obs([0.5, 0.4, 2.0, 0.5, 2.0]))
        self.assertEqual(self.ctrl.select_action(obs([0.1, 0.4, 2.0, 0.5, 2.0])), AVOID_OBSTACLE)
        self.assertEqual(self.ctrl.select_action(obs([0.5, 0.4, 2.0, 0.5, 2.0])), FOLLOW_LEFT_WALL)

    def test_reset_clears_memory(self):
        self.ctrl.select_action(obs([0.5, 0.4, 2.0, 0.5, 2.0]))
        self.ctrl.reset()
        self.assertEqual(self.ctrl.select_action(obs()), GO_TO_GOAL)


if __name__ == "__main__":
    unittest.main()
