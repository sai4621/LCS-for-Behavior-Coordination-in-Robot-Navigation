import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import run_protocol as rp


class TestPlan(unittest.TestCase):
    def setUp(self):
        self.out = Path("out")
        self.runs = rp.plan(2, 300, 50, self.out)

    def test_counts(self):
        # 2 variants x 2 seeds trained, then baseline + 4 populations in each maze
        self.assertEqual(len(self.runs), 4 + 2 * 5)
        self.assertEqual(sum(args[0] == "xcs_train" for _, args in self.runs), 4)

    def test_training_seeds_differ(self):
        train = [args for _, args in self.runs if args[0] == "xcs_train"]
        seeds = [(args[args.index("--seed") + 1], args[args.index("--xcs-seed") + 1], "--seeded" in args)
                 for args in train]
        self.assertEqual(seeds, [("0", "0", False), ("1", "1", False), ("0", "0", True), ("1", "1", True)])
        self.assertTrue(all("maze_01" in args[args.index("--world") + 1] for args in train))

    def test_eval_is_shared_and_unseen(self):
        evals = [args for _, args in self.runs if args[0] != "xcs_train"]
        self.assertEqual({args[args.index("--seed") + 1] for args in evals}, {"1000"})
        worlds = {Path(args[args.index("--world") + 1]).name for args in evals}
        self.assertEqual(worlds, {"maze_01.wbt", "maze_02.wbt"})

    def test_other_worlds(self):
        runs = rp.plan(1, 10, 5, self.out, train_world="arena", eval_worlds=["arena"])
        self.assertEqual({Path(args[args.index("--world") + 1]).name for _, args in runs}, {"open_arena.wbt"})
        self.assertEqual({csv_path.parent.name for csv_path, args in runs if args[0] != "xcs_train"}, {"eval_arena"})

    def test_xcs_settings_only_for_training(self):
        runs = rp.plan(1, 10, 5, self.out, xcs="gamma=0.8")
        for _, args in runs:
            self.assertEqual("--xcs" in args, args[0] == "xcs_train")
        self.assertTrue(all("--xcs" not in args for _, args in self.runs))

    def test_names_match_csvs(self):
        for csv_path, args in self.runs:
            name = args[args.index("--name") + 1] if "--name" in args else args[0]
            self.assertEqual(csv_path.stem, name)

    def test_dry_run_skips_finished(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            (out / "train").mkdir()
            (out / "train" / "unseeded_r0.csv").write_text("outcome\ngoal\ngoal\n")
            with redirect_stdout(io.StringIO()) as printed:
                rp.main(["--repeats", "1", "--train-episodes", "2", "--out", str(out), "--dry-run"])
            lines = printed.getvalue().splitlines()
            self.assertIn("already done", lines[0])
            self.assertEqual(len(lines), 2 + 2 * 3)


if __name__ == "__main__":
    unittest.main()
