import math
import unittest

from reward import step_reward
from start_goal import Box, FreeSpace, PathDistance


class TestStepReward(unittest.TestCase):
    def test_outcomes(self):
        self.assertEqual(step_reward(1.0, 0.9, outcome="goal"), 1000.0)
        self.assertEqual(step_reward(1.0, 0.9, outcome="collision"), -500.0)
        self.assertEqual(step_reward(1.0, 0.9, outcome="timeout"), 0.0)

    def test_outcome_rewards_override(self):
        rewards = {"goal": 100.0, "collision": -50.0}
        self.assertEqual(step_reward(1.0, 0.9, "goal", rewards), 100.0)
        self.assertEqual(step_reward(1.0, 0.9, "timeout", rewards), 0.0)
        self.assertAlmostEqual(step_reward(2.0, 1.95, None, rewards), 4.0)

    def test_progress(self):
        self.assertAlmostEqual(step_reward(2.0, 1.95), 4.0)
        self.assertAlmostEqual(step_reward(1.95, 2.0), -6.0)

    def test_first_step_and_missing_distance(self):
        for prev, now in ((None, 2.0), (2.0, None), (math.inf, 2.0)):
            self.assertAlmostEqual(step_reward(prev, now), -1.0)

    def test_jump_clipped(self):
        self.assertAlmostEqual(step_reward(5.0, 1.0), 19.0)

    def test_unknown_outcome_is_a_normal_step(self):
        self.assertAlmostEqual(step_reward(2.0, 2.0, outcome="done"), -1.0)


class TestPathProgress(unittest.TestCase):
    def setUp(self):
        # wall across the middle with a gap at the top, goal straight across from the robot
        self.space = FreeSpace((4.0, 4.0), [Box(0.0, -0.5, 0.0, 0.15, 3.0)])
        self.goal = (1.0, -1.5)
        self.distance = PathDistance(self.space, self.goal)

    def test_matches_path_length(self):
        start = (-1.0, -1.5)
        self.assertAlmostEqual(self.distance(start), self.space.path_length(start, self.goal), delta=0.1)

    def test_driving_at_the_wall_is_not_progress(self):
        # heading for the goal also takes the robot further from the gap
        before, after = (-0.5, -1.0), (-0.4, -1.05)
        straight = step_reward(math.dist(before, self.goal), math.dist(after, self.goal))
        path = step_reward(self.distance(before), self.distance(after))
        self.assertGreater(straight, 5.0)
        self.assertLess(path, 0.0)

    def test_heading_for_the_gap_is_progress(self):
        before, after = (-0.5, 1.0), (-0.4, 1.2)
        straight = step_reward(math.dist(before, self.goal), math.dist(after, self.goal))
        path = step_reward(self.distance(before), self.distance(after))
        self.assertLess(straight, 0.0)
        self.assertGreater(path, 5.0)

    def test_smooth(self):
        values = [self.distance((-1.0 + i * 0.01, -1.5)) for i in range(20)]
        steps = [a - b for a, b in zip(values, values[1:])]
        self.assertTrue(all(abs(step) < 0.03 for step in steps))

    def test_against_wall_still_has_a_value(self):
        self.assertIsNotNone(self.distance((-0.12, -1.5)))

    def test_unreachable(self):
        space = FreeSpace((4.0, 4.0), [Box(0.0, 0.0, 0.0, 0.15, 4.0)])
        self.assertIsNone(PathDistance(space, (1.0, 0.0))((-1.0, 0.0)))


if __name__ == "__main__":
    unittest.main()
