import importlib.util
import unittest
from pathlib import Path

PATH = Path(__file__).resolve().parents[1] / "tools" / "xcs_vs_pypi.py"
spec = importlib.util.spec_from_file_location("xcs_vs_pypi", PATH)
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


class TestMultiplexer(unittest.TestCase):
    def test_answer(self):
        self.assertEqual(check.answer([0, 0, 1, 0, 0, 0], 2), 1)
        self.assertEqual(check.answer([1, 1, 0, 0, 0, 1], 2), 1)
        self.assertEqual(check.answer([1, 0, 0, 0, 1, 0], 2), 1)
        self.assertEqual(check.answer([1, 0, 1, 1, 0, 1], 2), 0)

    def test_ours_learns_6_mux(self):
        learner = check.Ours(check.load_ours(), 6, 400, seed=0)
        curve = check.run(learner, 2, 6000, seed=0, window=500)
        self.assertGreater(curve[-1][1], 0.95)


if __name__ == "__main__":
    unittest.main()
