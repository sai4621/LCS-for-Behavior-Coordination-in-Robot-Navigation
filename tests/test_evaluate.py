import csv
import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import evaluate as ev

FIELDS = ["mode", "episode", "goal_x", "goal_y", "outcome", "sim_time", "path_length", "behavior_switches",
          "total_reward", "n_GO_TO_GOAL", "n_AVOID_OBSTACLE", "n_FOLLOW_LEFT_WALL", "n_FOLLOW_RIGHT_WALL"]


def row(mode, episode, outcome, sim_time=50.0, reward=0.0, goal=(1.0, 2.0), counts=(10, 0, 0, 0)):
    return dict(zip(FIELDS, [mode, episode, goal[0], goal[1], outcome, sim_time, 5.0, 3, reward, *counts]))


def write(path, rows):
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)


class TestWilson(unittest.TestCase):
    def test_half(self):
        low, high = ev.wilson(25, 50)
        self.assertAlmostEqual(low, 0.366, places=3)
        self.assertAlmostEqual(high, 0.634, places=3)

    def test_zero_successes(self):
        low, high = ev.wilson(0, 10)
        self.assertEqual(low, 0.0)
        self.assertGreater(high, 0.2)

    def test_empty(self):
        self.assertEqual(ev.wilson(0, 0), (0.0, 0.0))


class TestMcNemar(unittest.TestCase):
    def test_no_disagreements(self):
        self.assertEqual(ev.mcnemar(0, 0), 1.0)

    def test_lopsided(self):
        self.assertAlmostEqual(ev.mcnemar(10, 0), 2 / 1024)

    def test_balanced(self):
        self.assertEqual(ev.mcnemar(5, 5), 1.0)


class TestSummary(unittest.TestCase):
    def test_rates_and_means(self):
        rows = [row("b", 1, "goal", 40, 100), row("b", 2, "goal", 60, 80), row("b", 3, "timeout", 120, -20),
                row("b", 4, "collision", 10, -100)]
        s = ev.summarize(rows)
        self.assertEqual(s["goal"]["count"], 2)
        self.assertEqual(s["goal"]["rate"], 0.5)
        self.assertEqual(s["reward"][0], 15.0)
        self.assertEqual(s["goal_time"][0], 50.0)

    def test_behavior_shares(self):
        s = ev.summarize([row("b", 1, "goal", counts=(6, 2, 2, 0))])
        self.assertEqual(s["behaviors"]["GO_TO_GOAL"], 0.6)
        self.assertEqual(s["behaviors"]["FOLLOW_RIGHT_WALL"], 0.0)

    def test_no_goals(self):
        s = ev.summarize([row("b", 1, "timeout")])
        self.assertEqual(s["goal_time"], (None, None))
        self.assertEqual(ev.fmt_mean(s["goal_time"]), "-")


class TestCompare(unittest.TestCase):
    def test_pairs_by_episode(self):
        a = [row("a", 1, "goal"), row("a", 2, "goal"), row("a", 3, "timeout"), row("a", 4, "goal")]
        b = [row("b", 1, "goal"), row("b", 2, "timeout"), row("b", 3, "goal")]
        c = ev.compare(a, b)
        self.assertEqual((c["shared"], c["both"], c["only_a"], c["only_b"], c["neither"]), (3, 1, 1, 1, 0))

    def test_different_goals_dont_pair(self):
        a = [row("a", 1, "goal", goal=(1.0, 2.0))]
        b = [row("b", 1, "goal", goal=(3.0, 2.0))]
        self.assertEqual(ev.compare(a, b)["shared"], 0)


class TestRolling(unittest.TestCase):
    def test_window(self):
        self.assertEqual(ev.rolling([0, 100, 100, 0], 2), [0, 50, 100, 50])


class TestMain(unittest.TestCase):
    def test_end_to_end(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp / "eval").mkdir()
            write(tmp / "eval" / "baseline.csv", [row("baseline", i, "goal" if i % 2 else "timeout") for i in range(1, 11)])
            write(tmp / "eval" / "xcs_eval.csv", [row("xcs_eval", i, "goal") for i in range(1, 11)])
            write(tmp / "train.csv", [row("xcs_train", i, "goal" if i > 5 else "collision") for i in range(1, 11)])
            out = tmp / "report"
            with redirect_stdout(io.StringIO()) as printed:
                ev.main([str(tmp / "eval"), "--train", str(tmp / "train.csv"), "--out", str(out)])
            self.assertIn("only xcs_eval 5", printed.getvalue())
            self.assertIn("| baseline | 10 | 50%", (out / "summary.md").read_text())
            with (out / "summary.csv").open() as handle:
                self.assertEqual([r["mode"] for r in csv.DictReader(handle)], ["baseline", "xcs_eval"])
            for name in ("outcomes.png", "behaviors.png", "goal_times.png", "learning_curve.png"):
                self.assertTrue((out / name).exists(), name)

    def test_repeats_are_averaged(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            write(tmp / "baseline.csv", [row("baseline", i, "timeout") for i in range(1, 5)])
            write(tmp / "seeded_r0.csv", [row("xcs_eval", i, "goal") for i in range(1, 5)])
            write(tmp / "seeded_r1.csv", [row("xcs_eval", i, "goal" if i <= 2 else "collision") for i in range(1, 5)])
            for i in range(2):
                write(tmp / f"train_r{i}.csv", [row("xcs_train", j, "goal") for j in range(1, 5)])
            out = tmp / "report"
            with redirect_stdout(io.StringIO()) as printed:
                ev.main([str(tmp / f) for f in ("baseline.csv", "seeded_r0.csv", "seeded_r1.csv")]
                        + ["--train", str(tmp / "train_r0.csv"), str(tmp / "train_r1.csv"), "--out", str(out)])
            self.assertIn("only seeded_r0 4", printed.getvalue())
            self.assertIn("| seeded | 2 | 75% ± 35% | 25% ± 35% | 0% ± 0% |", (out / "summary.md").read_text())
            self.assertNotIn("| baseline | 1 |", (out / "summary.md").read_text().split("Across")[1])
            for name in ("learning_curve_train_r0.png", "learning_curve_train_r1.png"):
                self.assertTrue((out / name).exists(), name)

    def test_no_csvs(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(SystemExit):
                ev.main([tmp, "--no-plots"])


if __name__ == "__main__":
    unittest.main()
