import csv
import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import run_tuning as rt
from xcs import XCS


def write_rows(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def episode(outcome, n_goal=10, switches=3):
    return {"outcome": outcome, "behavior_switches": switches, "n_GO_TO_GOAL": n_goal, "n_AVOID_OBSTACLE": 0,
            "n_FOLLOW_LEFT_WALL": 10, "n_FOLLOW_RIGHT_WALL": 0}


class TestPlan(unittest.TestCase):
    def test_runs(self):
        jobs = rt.plan({"default": "", "short": "gamma=0.8"}, 100, 20, Path("out"))
        self.assertEqual([name for name, _ in jobs], ["baseline", "default", "short"])
        short = [args for _, args in dict(jobs)["short"]]
        self.assertEqual([args[0] for args in short], ["xcs_train", "xcs_eval"] * 2)
        self.assertEqual(["--seeded" in args for args in short], [False, False, True, False])
        self.assertTrue(all(args[args.index("--xcs") + 1] == "gamma=0.8" for args in short if args[0] == "xcs_train"))
        self.assertTrue(all("--xcs" not in args for _, args in dict(jobs)["default"]))
        evals = [args for _, runs in jobs for _, args in runs if args[0] != "xcs_train"]
        self.assertEqual({args[args.index("--seed") + 1] for args in evals}, {"1000"})

    def test_world(self):
        jobs = rt.plan(rt.MEMORY_SETTINGS, 10, 5, Path("out"), Path("worlds/open_arena.wbt"))
        worlds = {args[args.index("--world") + 1] for _, runs in jobs for _, args in runs}
        self.assertEqual(worlds, {"worlds/open_arena.wbt"})

    def test_names_match_csvs(self):
        for _, runs in rt.plan(rt.SETTINGS | rt.MEMORY_SETTINGS, 10, 5, Path("out")):
            for csv_path, args in runs:
                self.assertEqual(csv_path.stem, args[args.index("--name") + 1] if "--name" in args else args[0])

    def test_dry_run_skips_finished(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            write_rows(out / "baseline.csv", [episode("goal")] * 2)
            with redirect_stdout(io.StringIO()) as printed:
                rt.main(["--train-episodes", "3", "--eval-episodes", "2", "--setting", "a", "", "--out", tmp,
                         "--dry-run", "--jobs", "1"])
            lines = printed.getvalue().splitlines()
            self.assertIn("already done", lines[0])
            self.assertEqual(len(lines), 5)

    def test_bad_setting(self):
        with self.assertRaises(SystemExit):
            rt.main(["--setting", "a", "speed=2", "--dry-run"])


class TestSummary(unittest.TestCase):
    def test_table(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            write_rows(out / "baseline.csv", [episode("goal"), episode("timeout")])
            write_rows(out / "a" / "train" / "unseeded.csv", [episode("timeout")] * 2 + [episode("goal")] * 2)
            write_rows(out / "a" / "eval" / "unseeded.csv", [episode("goal", n_goal=0), episode("collision", n_goal=0)])
            agent = XCS(15)
            agent.get_match_set("0" * 15)
            (out / "a" / "models").mkdir()
            agent.save(out / "a" / "models" / "unseeded.json")
            table = rt.summary({"a": "gamma=0.8"}, out)
        self.assertIn("| baseline | - | - | 50% | 0% | 3.0 | 50% |", table)
        self.assertIn("| a | unseeded | 100% | 50% | 50% | 3.0 | 0% |", table)
        self.assertNotIn("| a | seeded", table)


if __name__ == "__main__":
    unittest.main()
