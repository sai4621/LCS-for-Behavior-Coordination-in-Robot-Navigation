import math
import unittest

from behaviors import AVOID_OBSTACLE, FOLLOW_LEFT_WALL, FOLLOW_RIGHT_WALL, GO_TO_GOAL
from seed_rules import SEED_RULES, SEED_RULES_MEMORY
from state_encoder import encode_state
from xcs import XCS

CLEAR = 3.5
LEFT, RIGHT = math.radians(80), math.radians(-80)


def state(F=CLEAR, FL=CLEAR, FR=CLEAR, L=CLEAR, R=CLEAR, bearing=0.0, stuck=False, active=GO_TO_GOAL):
    return encode_state([F, FL, FR, L, R], bearing, stuck, active)


class TestSeedRules(unittest.TestCase):
    def setUp(self):
        self.agent = XCS(15, epsilon=0, seed=1)
        self.agent.seed(SEED_RULES)

    def choose(self, **kwargs):
        return self.agent.select_action(state(**kwargs), explore=False)

    def test_rules_are_valid(self):
        self.assertEqual(len(self.agent.population), len(SEED_RULES))
        self.assertTrue(all(rule.experience == 5 for rule in self.agent.population))

    def test_free_path_goes_to_goal(self):
        self.assertEqual(self.choose(), GO_TO_GOAL)

    def test_front_near_avoids(self):
        self.assertEqual(self.choose(F=0.2), AVOID_OBSTACLE)
        self.assertEqual(self.choose(F=0.2, active=FOLLOW_LEFT_WALL), AVOID_OBSTACLE)

    def test_blocked_goal_follows_nearer_side(self):
        self.assertEqual(self.choose(F=0.5, FL=0.5), FOLLOW_LEFT_WALL)
        self.assertEqual(self.choose(F=0.5, FR=0.5), FOLLOW_RIGHT_WALL)
        self.assertIn(self.choose(F=0.5), (FOLLOW_LEFT_WALL, FOLLOW_RIGHT_WALL))

    def test_blocked_sideways_goal_follows_that_side(self):
        self.assertEqual(self.choose(L=0.5, bearing=LEFT), FOLLOW_LEFT_WALL)
        self.assertEqual(self.choose(R=0.5, bearing=RIGHT), FOLLOW_RIGHT_WALL)

    def test_stuck_with_something_ahead_follows(self):
        self.assertIn(self.choose(F=1.0, stuck=True), (FOLLOW_LEFT_WALL, FOLLOW_RIGHT_WALL))
        self.assertEqual(self.choose(F=1.0), GO_TO_GOAL)

    def test_keeps_following_until_goal_is_open(self):
        self.assertEqual(self.choose(F=0.5, active=FOLLOW_LEFT_WALL), FOLLOW_LEFT_WALL)
        self.assertEqual(self.choose(F=0.5, active=FOLLOW_RIGHT_WALL), FOLLOW_RIGHT_WALL)
        self.assertEqual(self.choose(active=FOLLOW_LEFT_WALL), GO_TO_GOAL)
        self.assertEqual(self.choose(L=0.5, bearing=LEFT, active=FOLLOW_LEFT_WALL), FOLLOW_LEFT_WALL)

    def test_covering_rules_dont_override_seeds(self):
        for _ in range(20):
            self.choose(F=0.5, FL=0.5, active=FOLLOW_LEFT_WALL)
            self.choose(F=1.0, active=FOLLOW_RIGHT_WALL)
        self.assertEqual(self.choose(active=FOLLOW_LEFT_WALL), GO_TO_GOAL)

    def test_first_update_keeps_most_of_the_prior(self):
        s = state(F=0.2)
        self.agent.update(s, AVOID_OBSTACLE, 0.0, None, True)
        rule = next(r for r in self.agent.population if r.action == AVOID_OBSTACLE and r.matches(s))
        self.assertAlmostEqual(rule.prediction, 320.0)

    def test_memory_rules_leave_only_when_closer(self):
        agent = XCS(16, epsilon=0, seed=1)
        agent.seed(SEED_RULES_MEMORY)
        following_open = state(L=0.5, active=FOLLOW_LEFT_WALL)
        self.assertEqual(agent.select_action(following_open + "1", explore=False), GO_TO_GOAL)
        self.assertEqual(agent.select_action(following_open + "0", explore=False), FOLLOW_LEFT_WALL)
        self.assertEqual(agent.select_action(state() + "0", explore=False), GO_TO_GOAL)

    def test_bad_seed_rejected(self):
        with self.assertRaises(ValueError):
            self.agent.seed([("01", GO_TO_GOAL, 1.0)])
        with self.assertRaises(ValueError):
            self.agent.seed([("#" * 15, 7, 1.0)])


if __name__ == "__main__":
    unittest.main()
