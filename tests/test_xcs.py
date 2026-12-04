import tempfile
from pathlib import Path
import unittest

from xcs import ACTIONS, Classifier, XCS, parse_parameters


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

    def test_covering_uses_match_set_size(self):
        agent = XCS(3, seed=1)
        agent.population = [Classifier("1##", 0, action_set_size=6.0, numerosity=2),
                            Classifier("#0#", 1, action_set_size=3.0)]
        agent.get_match_set("101")
        covered = [r for r in agent.population if r.action in (2, 3)]
        self.assertEqual(len(covered), 2)
        self.assertTrue(all(r.action_set_size == 5.0 for r in covered))

    def test_ga_children_keep_parent_set_size(self):
        agent = XCS(4, seed=2, ga_threshold=0, mutation_probability=0, crossover_probability=0)
        agent.population = [Classifier("####", 0, fitness=1.0, numerosity=3)]
        agent.update("0101", 0, 1.0, None, True)
        self.assertEqual(sum(r.numerosity for r in agent.population if r.action == 0), 5)
        self.assertTrue(all(r.action_set_size == 3.0 for r in agent.population if r.action == 0))

    def test_condensing_copies_parents(self):
        agent = XCS(4, seed=2, ga_threshold=0, mutation_probability=1.0, crossover_probability=1.0)
        agent.population = [Classifier("0###", 0, fitness=1.0), Classifier("##01", 0, fitness=1.0)]
        agent.condensing = True
        for _ in range(10):
            agent.update("0101", 0, 1.0, None, True)
        self.assertEqual({r.condition for r in agent.population if r.action == 0}, {"0###", "##01"})

    def test_stats(self):
        agent = XCS(3, deletion_threshold=1)
        agent.population = [Classifier("1##", 0, experience=4, numerosity=3),
                            Classifier("#0#", 1, experience=0)]
        self.assertEqual(agent.stats(), {"rules": 2, "numerosity": 4, "mean_experience": 3.0, "experienced": 1})
        self.assertEqual(XCS(3).stats()["mean_experience"], 0.0)

    def test_save_load(self):
        agent = XCS(5, seed=1, deletion_threshold=7)
        action = agent.select_action("01101")
        agent.update("01101", action, 5.0, None, True)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "model.json"
            agent.save(path)
            loaded = XCS.load(path)
            self.assertEqual(loaded.steps, agent.steps)
            self.assertEqual(loaded.population, agent.population)
            self.assertEqual(loaded.state_length, 5)
            self.assertEqual(loaded.deletion_threshold, 7)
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


class TestParameters(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(parse_parameters("gamma=0.8, ga_threshold=50"), {"gamma": 0.8, "ga_threshold": 50})
        self.assertEqual(parse_parameters(""), {})

    def test_bad(self):
        for text in ("gamma", "speed=2", "ga_threshold=1.5"):
            with self.assertRaises(ValueError):
                parse_parameters(text)

    def test_saved_with_population(self):
        agent = XCS(5, **parse_parameters("gamma=0.7,wildcard_probability=0.1"))
        with tempfile.TemporaryDirectory() as tmp:
            agent.save(Path(tmp) / "pop.json")
            loaded = XCS.load(Path(tmp) / "pop.json")
        self.assertEqual((loaded.gamma, loaded.wildcard_probability), (0.7, 0.1))

    def test_training_settings_saved(self):
        agent = XCS(5)
        agent.training = {"hold": 2.0}
        with tempfile.TemporaryDirectory() as tmp:
            agent.save(Path(tmp) / "pop.json")
            self.assertEqual(XCS.load(Path(tmp) / "pop.json").training, {"hold": 2.0})


class TestDiscount(unittest.TestCase):
    def test_discount_replaces_gamma(self):
        for discount, expected in ((None, 1 + 0.5 * 10), (0.25, 1 + 0.25 * 10)):
            agent = XCS(2, gamma=0.5)
            agent.seed([("##", 0, 10.0)])
            agent.population[0].experience = 0
            agent.update("01", 0, 1.0, "10", False, discount=discount)
            prediction = [rule.prediction for rule in agent.population if rule.condition == "##" and rule.action == 0]
            self.assertAlmostEqual(prediction[0], expected)


if __name__ == "__main__":
    unittest.main()
