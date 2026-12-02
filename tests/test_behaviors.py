import math
import unittest

import behaviors
from behaviors import (
    AVOID_OBSTACLE,
    FOLLOW_LEFT_WALL,
    FOLLOW_RIGHT_WALL,
    GO_TO_GOAL,
    MAX_WHEEL_SPEED,
    command,
    step,
    to_wheels,
)
from sensors import Observation
from xcs import ACTIONS

CLEAR = [3.5] * 5


def obs(sectors=None, bearing=0.0, distance=3.0):
    return Observation(list(sectors or CLEAR), bearing, distance)


class TestKinematics(unittest.TestCase):
    def test_straight_and_turn(self):
        left, right = to_wheels(0.1, 0.0)
        self.assertAlmostEqual(left, right)
        self.assertGreater(left, 0)
        left, right = to_wheels(0.0, 1.0)
        self.assertLess(left, 0)
        self.assertGreater(right, 0)

    def test_saturation_keeps_ratio(self):
        left, right = to_wheels(1.0, 0.5)
        self.assertLessEqual(max(abs(left), abs(right)), MAX_WHEEL_SPEED + 1e-9)
        raw_l, raw_r = (1.0 - 0.5 * 0.08) / 0.033, (1.0 + 0.5 * 0.08) / 0.033
        self.assertAlmostEqual(left / right, raw_l / raw_r)


class TestBehaviors(unittest.TestCase):
    def test_ids_match_shared_actions(self):
        self.assertEqual(ACTIONS[GO_TO_GOAL], "GO_TO_GOAL")
        self.assertEqual(ACTIONS[AVOID_OBSTACLE], "AVOID_OBSTACLE")
        self.assertEqual(ACTIONS[FOLLOW_LEFT_WALL], "FOLLOW_LEFT_WALL")
        self.assertEqual(ACTIONS[FOLLOW_RIGHT_WALL], "FOLLOW_RIGHT_WALL")

    def test_go_to_goal_turns_toward_goal(self):
        v, w = command(GO_TO_GOAL, obs(bearing=math.radians(45)))
        self.assertGreater(w, 0)
        v, w = command(GO_TO_GOAL, obs(bearing=math.radians(-45)))
        self.assertLess(w, 0)
        v, w = command(GO_TO_GOAL, obs(bearing=0.0))
        self.assertGreater(v, 0)
        self.assertAlmostEqual(w, 0.0)

    def test_go_to_goal_no_forward_when_goal_behind(self):
        v, w = command(GO_TO_GOAL, obs(bearing=math.radians(170)))
        self.assertEqual(v, 0.0)
        self.assertGreater(abs(w), 0)

    def test_go_to_goal_stops_at_goal(self):
        self.assertEqual(command(GO_TO_GOAL, obs(distance=0.1)), (0.0, 0.0))
        # still drives at 0.15 m so it gets inside the supervisor's goal radius
        self.assertGreater(command(GO_TO_GOAL, obs(distance=0.15))[0], 0.0)

    def test_go_to_goal_slows_for_obstacle(self):
        free_v, _ = command(GO_TO_GOAL, obs())
        blocked_v, _ = command(GO_TO_GOAL, obs([0.1, 3.5, 3.5, 3.5, 3.5]))
        self.assertGreater(free_v, 0)
        self.assertEqual(blocked_v, 0.0)

    def test_avoid_turns_away_from_obstacle(self):
        # Obstacle front-left -> turn right.
        _, w = command(AVOID_OBSTACLE, obs([0.6, 0.3, 2.0, 2.0, 2.0]))
        self.assertLess(w, 0)
        # Obstacle front-right -> turn left.
        _, w = command(AVOID_OBSTACLE, obs([0.6, 2.0, 0.3, 2.0, 2.0]))
        self.assertGreater(w, 0)

    def test_avoid_backs_up_and_commits_when_boxed(self):
        v, w = command(AVOID_OBSTACLE, obs([0.15, 0.4, 0.4, 0.4, 0.4]))
        self.assertLess(v, 0)
        self.assertNotEqual(w, 0)

    def test_follow_left_wall_holds_distance(self):
        # Too far from the left wall -> steer left; too close -> steer right.
        _, w_far = command(FOLLOW_LEFT_WALL, obs([3.5, 3.5, 3.5, 0.6, 3.5]))
        _, w_near = command(FOLLOW_LEFT_WALL, obs([3.5, 3.5, 3.5, 0.2, 3.5]))
        self.assertGreater(w_far, 0)
        self.assertLess(w_near, 0)
        v, w = command(FOLLOW_LEFT_WALL, obs([3.5, 3.5, 3.5, behaviors.CONFIG["wall_target"], 3.5]))
        self.assertGreater(v, 0)
        self.assertAlmostEqual(w, 0.0)

    def test_follow_right_wall_mirrors_left(self):
        _, w_far = command(FOLLOW_RIGHT_WALL, obs([3.5, 3.5, 3.5, 3.5, 0.6]))
        _, w_near = command(FOLLOW_RIGHT_WALL, obs([3.5, 3.5, 3.5, 3.5, 0.2]))
        self.assertLess(w_far, 0)
        self.assertGreater(w_near, 0)

    def test_wall_follow_inside_corner_turns_away(self):
        _, w = command(FOLLOW_LEFT_WALL, obs([0.3, 0.4, 3.5, 0.35, 3.5]))
        self.assertLess(w, 0)
        _, w = command(FOLLOW_RIGHT_WALL, obs([0.3, 3.5, 0.4, 3.5, 0.35]))
        self.assertGreater(w, 0)

    def test_wall_follow_searches_when_lost(self):
        v, w = command(FOLLOW_LEFT_WALL, obs())
        self.assertGreater(v, 0)
        self.assertGreater(w, 0)

    def test_step_returns_bounded_wheels(self):
        for action in range(len(ACTIONS)):
            for sectors in (CLEAR, [0.15, 0.2, 0.2, 0.3, 0.3], [0.5, 0.4, 1.0, 0.3, 2.0]):
                left, right = step(action, obs(sectors, bearing=1.0))
                self.assertTrue(math.isfinite(left) and math.isfinite(right))
                self.assertLessEqual(max(abs(left), abs(right)), MAX_WHEEL_SPEED + 1e-9)

    def test_bad_action_rejected(self):
        for bad in (-1, 4, True, "0", 1.0):
            with self.assertRaises(ValueError):
                step(bad, obs())


if __name__ == "__main__":
    unittest.main()
