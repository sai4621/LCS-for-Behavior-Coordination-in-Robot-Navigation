import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

from inspect_population import MEMORY_PROBES, PROBES, inspect, report  # noqa: E402
from seed_rules import SEED_RULES, SEED_RULES_MEMORY  # noqa: E402
from xcs import Classifier, XCS  # noqa: E402


class TestInspect(unittest.TestCase):
    def test_seed_rules_are_sensible(self):
        agent = XCS(15)
        agent.seed(SEED_RULES)
        result = inspect(agent)
        self.assertEqual(result["sensible"], len(PROBES))
        self.assertEqual(result["distinct_choices"], 4)
        self.assertEqual(result["general_share"], 0.0)

    def test_memory_seed_rules_are_sensible(self):
        agent = XCS(16)
        agent.seed(SEED_RULES_MEMORY)
        result = inspect(agent)
        self.assertEqual(len(result["probes"]), len(PROBES) + len(MEMORY_PROBES))
        self.assertEqual(result["sensible"], len(result["probes"]))
        self.assertIn("of 16 bits", report(result))

    def test_general_rules_pick_one_behavior(self):
        agent = XCS(15)
        agent.population = [Classifier("#" * 15, action, prediction=50.0 + action, fitness=0.5, numerosity=3)
                            for action in range(4)]
        result = inspect(agent)
        self.assertEqual(result["distinct_choices"], 1)
        self.assertEqual(result["general_share"], 1.0)
        self.assertEqual(result["mean_wildcards"], 15)
        self.assertIn("FOLLOW_RIGHT_WALL", report(result))

    def test_empty_population(self):
        result = inspect(XCS(15))
        self.assertEqual((result["sensible"], result["distinct_choices"]), (0, 0))
        self.assertTrue(all(probe["choice"] is None for probe in result["probes"]))


if __name__ == "__main__":
    unittest.main()
