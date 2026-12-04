import argparse
import csv
import tempfile
import unittest
from pathlib import Path

import run_experiments as rx


def row(outcome, reward=0.0, sim_time=10.0):
    return {"outcome": outcome, "total_reward": str(reward), "sim_time": str(sim_time)}


class TestCommand(unittest.TestCase):
    def test_headless(self):
        command = rx.webots_command("webots", "worlds/maze_01.wbt")
        self.assertIn("--no-rendering", command)
        self.assertIn("--mode=fast", command)
        self.assertEqual(command[-1], "worlds/maze_01.wbt")

    def test_gui(self):
        command = rx.webots_command("webots", "w.wbt", gui=True)
        self.assertIn("--mode=realtime", command)
        self.assertNotIn("--no-rendering", command)

    def test_env(self):
        env = rx.run_env("baseline", 20, 1000, "/tmp/a.csv", "/tmp/m.json", base={"SUP_MIN_DISTANCE": "3", "NAV_MODE": "x"})
        self.assertEqual(env["NAV_MODE"], "baseline")
        self.assertEqual((env["SUP_STARTS"], env["SUP_SEED"], env["SUP_EPISODES"], env["SUP_QUIT"]),
                         ("random", "1000", "20", "1"))
        self.assertEqual(env["SUP_MIN_DISTANCE"], "3")
        self.assertEqual(env["NAV_SEEDED"], "0")
        self.assertEqual(rx.run_env("xcs_train", 1, 0, "a.csv", "m.json", base={}, seeded=True)["NAV_SEEDED"], "1")
        self.assertNotIn("NAV_SEED", env)
        self.assertEqual(rx.run_env("xcs_train", 1, 0, "a.csv", "m.json", base={}, xcs_seed=3)["NAV_SEED"], "3")
        self.assertEqual(env["SUP_BLOCKS"], "random")
        self.assertNotIn("NAV_XCS", env)
        self.assertEqual(rx.run_env("xcs_train", 1, 0, "a.csv", "m.json", base={}, xcs="gamma=0.8")["NAV_XCS"], "gamma=0.8")
        self.assertEqual(rx.run_env("baseline", 1, 0, "a.csv", "m.json", base={}, blocks="fixed")["SUP_BLOCKS"], "fixed")
        self.assertNotIn("NAV_CHECKPOINT", env)
        self.assertNotIn("NAV_CONDENSE_AFTER", env)
        env = rx.run_env("xcs_train", 300, 0, "a.csv", "m.json", base={}, checkpoint=50, condense=40)
        self.assertEqual((env["NAV_CHECKPOINT"], env["NAV_CONDENSE_AFTER"]), ("50", "260"))


class TestSummary(unittest.TestCase):
    def test_rates(self):
        rows = [row("goal", 100, 40), row("goal", 80, 60), row("timeout", -20), row("collision", -100)]
        summary = rx.summarize(rows)
        self.assertEqual((summary["goal"], summary["collision"], summary["timeout"]), (0.5, 0.25, 0.25))
        self.assertEqual(summary["reward"], 15.0)
        self.assertEqual(summary["goal_time"], 50.0)

    def test_no_goals(self):
        summary = rx.summarize([row("timeout")])
        self.assertIsNone(summary["goal_time"])
        self.assertIn("time to goal -", rx.format_summary("baseline", summary))

    def test_empty(self):
        self.assertEqual(rx.summarize([])["episodes"], 0)

    def test_read_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "a.csv"
            self.assertEqual(rx.read_rows(path), [])
            with path.open("w", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=["outcome", "total_reward", "sim_time"])
                writer.writeheader()
                writer.writerow(row("goal"))
            self.assertEqual(rx.read_rows(path)[0]["outcome"], "goal")


class TestArgs(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.out = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def args(self, modes, **kwargs):
        values = {"modes": modes, "episodes": 5, "seed": 1000, "out": self.out,
                  "model": self.out / "pop.json", "resume": False, "overwrite": False,
                  "seeded": False, "name": None, "xcs": "", "checkpoint": 0, "condense": 0}
        values.update(kwargs)
        return argparse.Namespace(**values)

    def test_ok(self):
        rx.check_args(self.args(["baseline"]))

    def test_unknown_mode(self):
        with self.assertRaises(SystemExit):
            rx.check_args(self.args(["random"]))

    def test_eval_needs_model(self):
        with self.assertRaises(SystemExit):
            rx.check_args(self.args(["xcs_eval"]))
        rx.check_args(self.args(["xcs_train", "xcs_eval"], seed=0))

    def test_train_wont_reuse_model(self):
        (self.out / "pop.json").write_text("{}")
        with self.assertRaises(SystemExit):
            rx.check_args(self.args(["xcs_train"], seed=0))
        rx.check_args(self.args(["xcs_train"], seed=0, resume=True))

    def test_seeded_needs_new_training(self):
        rx.check_args(self.args(["xcs_train"], seed=0, seeded=True))
        for modes, resume in ((["baseline"], False), (["xcs_train"], True)):
            with self.assertRaises(SystemExit):
                rx.check_args(self.args(modes, seed=0, seeded=True, resume=resume))

    def test_xcs_settings(self):
        rx.check_args(self.args(["xcs_train"], xcs="gamma=0.8,error_threshold=5"))
        rx.check_args(self.args(["xcs_train"], xcs="hold=2,goal_reward=100,collision_reward=-50"))
        for kwargs in ({"xcs": "gamma=0.8"}, {"xcs": "gamma=0.8", "resume": True}, {"xcs": "speed=2"}):
            modes = ["xcs_train"] if "speed=2" in kwargs["xcs"] or kwargs.get("resume") else ["baseline"]
            with self.assertRaises(SystemExit):
                rx.check_args(self.args(modes, **kwargs))

    def test_checkpoint_and_condense(self):
        rx.check_args(self.args(["xcs_train"], seed=0, checkpoint=2, condense=4))
        for modes, kwargs in ((["baseline"], {"checkpoint": 2}), (["xcs_eval"], {"condense": 2}),
                              (["xcs_train"], {"checkpoint": -1}), (["xcs_train"], {"condense": 5})):
            with self.assertRaises(SystemExit):
                rx.check_args(self.args(modes, seed=0, **kwargs))

    def test_name(self):
        (self.out / "baseline.csv").write_text("x")
        rx.check_args(self.args(["baseline"], name="other"))
        with self.assertRaises(SystemExit):
            rx.check_args(self.args(["baseline", "xcs_eval"], name="other"))
        (self.out / "other.csv").write_text("x")
        with self.assertRaises(SystemExit):
            rx.check_args(self.args(["baseline"], name="other"))

    def test_wont_overwrite(self):
        (self.out / "baseline.csv").write_text("x")
        with self.assertRaises(SystemExit):
            rx.check_args(self.args(["baseline"]))
        rx.check_args(self.args(["baseline"], overwrite=True))


if __name__ == "__main__":
    unittest.main()
