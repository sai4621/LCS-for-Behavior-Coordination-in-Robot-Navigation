import unittest
from pathlib import Path

import checkpoints


def summary(goal, collision):
    return {"goal": goal, "collision": collision}


class TestCheckpoints(unittest.TestCase):
    def test_path(self):
        self.assertEqual(checkpoints.path(Path("models/seeded_r0.json"), 50), Path("models/seeded_r0_ep0050.json"))

    def test_candidates_end_with_the_model(self):
        model = Path("m/a.json")
        self.assertEqual(checkpoints.candidates(model, 300, 100),
                         [(100, Path("m/a_ep0100.json")), (200, Path("m/a_ep0200.json")), (300, model)])
        self.assertEqual(checkpoints.candidates(model, 250, 100)[-1], (250, model))

    def test_best_prefers_goals_then_fewer_collisions_then_later(self):
        self.assertEqual(checkpoints.best([(50, summary(0.5, 0.0)), (100, summary(0.7, 0.2))]), 100)
        self.assertEqual(checkpoints.best([(50, summary(0.7, 0.0)), (100, summary(0.7, 0.2))]), 50)
        self.assertEqual(checkpoints.best([(50, summary(0.7, 0.1)), (100, summary(0.7, 0.1))]), 100)


if __name__ == "__main__":
    unittest.main()
