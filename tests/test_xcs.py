import tempfile
from pathlib import Path
import unittest

from xcs import ACTIONS, Classifier, XCS


class TestClassifier(unittest.TestCase):
    def test_wildcards_and_length(self):
        rule = Classifier("01#0#", 1)
        self.assertTrue(rule.matches("01101"))
        self.assertTrue(rule.matches("01000"))
        self.assertFalse(rule.matches("11101"))
        self.assertFalse(rule.matches("0110"))

    def test_covering_every_action(self):
        agent = XCS(5, seed=1)
        matching = agent.get_match_set("10101")
        self.assertEqual({c.action for c in matching}, set(range(4)))
        self.assertTrue(all(c.matches("10101") for c in matching))
        self.assertEqual(len(agent.get_match_set("10101")), 4)

    def test_predictions_are_fitness_weighted(self):
        agent = XCS(3)
        rules = [Classifier("###", 0, prediction=10, fitness=1),
                 Classifier("###", 0, prediction=20, fitness=3)]
        self.assertAlmostEqual(agent.prediction_array(rules)[0], 17.5)

    def test_exploit_best_action(self):
        agent = XCS(3, epsilon=0, seed=5)
        agent.get_match_set("101")
        for rule in agent.population:
            rule.prediction = float(rule.action)
        self.assertEqual(agent.select_action("101"), 3)

    def test_learning_changes_prediction(self):
        agent = XCS(4, seed=3, ga_threshold=1000)
        state = "0101"
        agent.select_action(state)
        before = [r.prediction for r in agent.population if r.matches(state) and r.action == 2]
        agent.update(state, 2, 10, None, True)
        after = [r.prediction for r in agent.population if r.matches(state) and r.action == 2]
        self.assertNotEqual(before, after)
        self.assertTrue(all(x > 0 for x in after))

    def test_bootstrap_updates(self):
        agent = XCS(2, seed=1, gamma=0.5, ga_threshold=1000)
        agent.get_match_set("01")
        next_matches = agent.get_match_set("10")
        for rule in next_matches:
            rule.prediction = 4.0
        agent.update("01", 1, 2.0, "10", False)
        candidates = [r for r in agent.population if r.matches("01") and r.action == 1]
        self.assertTrue(any(abs(r.prediction - 4.0) < 1e-9 for r in candidates))

    def test_ga_and_population_limit(self):
        agent = XCS(8, seed=5, ga_threshold=0, max_population=20, mutation_probability=0.2)
        for _ in range(100):
            state = ''.join(agent.rng.choice('01') for _ in range(8))
            action = agent.select_action(state)
            agent.update(state, action, 1.0, None, True)
            self.assertLessEqual(sum(r.numerosity for r in agent.population), 20)
            self.assertTrue(all(r.numerosity >= 1 for r in agent.population))
            self.assertTrue(all(len(r.condition) == 8 for r in agent.population))

    def test_save_load(self):
        agent = XCS(5, seed=1)
        action = agent.select_action("01101")
        agent.update("01101", action, 5.0, None, True)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "model.json"
            agent.save(path)
            loaded = XCS.load(path)
            self.assertEqual(loaded.steps, agent.steps)
            self.assertEqual(loaded.population, agent.population)
            self.assertEqual(loaded.state_length, 5)
            self.assertIn(loaded.select_action("01101"), range(4))

    def test_bad_inputs_rejected(self):
        agent = XCS(5)
        for state in ("101", "1#101", "hello", None):
            with self.assertRaises(ValueError):
                agent.get_match_set(state)
        with self.assertRaises(ValueError):
            agent.update("01010", 5, 1, None, True)
        with self.assertRaises(ValueError):
            agent.update("01010", 1, 1, None, False)
        with self.assertRaises(ValueError):
            XCS(5, max_population=2)


if __name__ == "__main__":
    unittest.main()
