"""Run batches of episodes in Webots without the GUI.

    python3 run_experiments.py xcs_train --episodes 300 --seed 0 --out results/train
    python3 run_experiments.py xcs_train --seeded --model models/seeded.json --seed 0 --out results/train_seeded
    python3 run_experiments.py baseline xcs_eval --episodes 50 --out results/eval

Each mode gets its own Webots run on the same seeded start/goal pairs and block
layouts, so the modes are compared on identical episodes. Writes <out>/<mode>.csv (one row per
episode) and <out>/<mode>.log (everything Webots printed). Training seeds should
stay below EVAL_SEED so XCS is never evaluated on pairs it trained on.
"""
import argparse
import csv
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

from decisions import parse_settings

ROOT = Path(__file__).resolve().parent
MODES = ("baseline", "xcs_train", "xcs_eval")
OUTCOMES = ("goal", "collision", "timeout")
EVAL_SEED = 1000
MAC_WEBOTS = "/Applications/Webots.app/Contents/MacOS/webots"


def find_webots():
    if os.environ.get("WEBOTS"):
        return os.environ["WEBOTS"]
    if Path(MAC_WEBOTS).exists():
        return MAC_WEBOTS
    found = shutil.which("webots")
    if found is None:
        raise FileNotFoundError("couldn't find Webots, set WEBOTS=/path/to/webots")
    return found


def webots_command(webots, world, gui=False):
    if gui:
        view = ["--mode=realtime"]
    elif os.environ.get("SUP_RECORD"):
        view = ["--mode=fast"]  # a movie needs rendering, and runs on simulated time anyway
    else:
        view = ["--mode=fast", "--no-rendering", "--minimize"]
    return [webots, "--batch", *view, "--stdout", "--stderr", str(world)]


def run_env(mode, episodes, seed, log, model, base=None, seeded=False, xcs_seed=None, blocks="random", xcs="",
            checkpoint=0, condense=0):
    """Environment for one run. Other NAV_/SUP_ variables already set are passed through."""
    env = dict(os.environ if base is None else base)
    env.update({
        "NAV_MODE": mode,
        "NAV_LOG": str(log),
        "NAV_MODEL": str(model),
        "SUP_STARTS": "random",
        "SUP_SEED": str(seed),
        "SUP_EPISODES": str(episodes),
        "SUP_QUIT": "1",
        "SUP_BLOCKS": blocks,
        "NAV_SEEDED": "1" if seeded else "0",
    })
    if xcs_seed is not None:
        env["NAV_SEED"] = str(xcs_seed)
    if xcs:
        env["NAV_XCS"] = xcs
    if checkpoint:
        env["NAV_CHECKPOINT"] = str(checkpoint)
    if condense:
        env["NAV_CONDENSE_AFTER"] = str(episodes - condense)
    return env


def read_rows(path):
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def summarize(rows):
    n = len(rows)
    summary = {"episodes": n}
    for outcome in OUTCOMES:
        summary[outcome] = sum(row["outcome"] == outcome for row in rows) / n if n else 0.0
    summary["reward"] = sum(float(row["total_reward"]) for row in rows) / n if n else 0.0
    goals = [float(row["sim_time"]) for row in rows if row["outcome"] == "goal"]
    summary["goal_time"] = sum(goals) / len(goals) if goals else None
    return summary


def format_summary(mode, summary):
    goal_time = "-" if summary["goal_time"] is None else f"{summary['goal_time']:.1f}s"
    return (f"{mode:<10} {summary['episodes']:>4} episodes | goal {summary['goal']:.0%}, "
            f"collision {summary['collision']:.0%}, timeout {summary['timeout']:.0%} | "
            f"mean reward {summary['reward']:.1f} | mean time to goal {goal_time}")


def check_args(args):
    for mode in args.modes:
        if mode not in MODES:
            raise SystemExit(f"unknown mode {mode!r}, use {', '.join(MODES)}")
    if args.episodes < 1:
        raise SystemExit("--episodes must be at least 1")
    if "xcs_eval" in args.modes and "xcs_train" not in args.modes and not args.model.exists():
        raise SystemExit(f"xcs_eval needs a trained population at {args.model}")
    if "xcs_train" in args.modes and args.model.exists() and not args.resume:
        raise SystemExit(f"{args.model} already exists. Pass --resume to keep training it, "
                         "or pick a new --model for a fresh run")
    if args.seeded and ("xcs_train" not in args.modes or args.resume):
        raise SystemExit("--seeded only applies when xcs_train starts a new population")
    if args.xcs:
        if "xcs_train" not in args.modes or args.resume:
            raise SystemExit("--xcs only applies when xcs_train starts a new population")
        try:
            parse_settings(args.xcs)
        except ValueError as error:
            raise SystemExit(f"--xcs: {error}")
    if (args.checkpoint or args.condense) and "xcs_train" not in args.modes:
        raise SystemExit("--checkpoint and --condense only apply to xcs_train")
    if args.checkpoint < 0:
        raise SystemExit("--checkpoint must be at least 0")
    if not 0 <= args.condense < args.episodes:
        raise SystemExit("--condense must be at least 0 and fewer than --episodes")
    if "xcs_train" in args.modes and args.seed >= EVAL_SEED:
        print(f"warning: training on seed {args.seed}, which is in the evaluation range (>= {EVAL_SEED})")
    if args.name and len(args.modes) != 1:
        raise SystemExit("--name only works with a single mode")
    for mode in args.modes:
        log = args.out / f"{args.name or mode}.csv"
        if log.exists() and not args.overwrite:
            raise SystemExit(f"{log} already exists, pass --overwrite to replace it")


def run_mode(args, webots, mode):
    name = args.name or mode
    log = args.out / f"{name}.csv"
    if log.exists():
        log.unlink()
    env = run_env(mode, args.episodes, args.seed, log.resolve(), args.model.resolve(), seeded=args.seeded,
                  xcs_seed=args.xcs_seed, blocks="fixed" if args.fixed_blocks else "random", xcs=args.xcs,
                  checkpoint=args.checkpoint if mode == "xcs_train" else 0,
                  condense=args.condense if mode == "xcs_train" else 0)
    started = time.time()
    with (args.out / f"{name}.log").open("w", encoding="utf-8") as output:
        result = subprocess.run(webots_command(webots, args.world, args.gui), env=env, stdout=output,
                                stderr=subprocess.STDOUT, timeout=args.time_limit)
    rows = read_rows(log)
    print(f"{name}: {len(rows)}/{args.episodes} episodes in {time.time() - started:.0f}s", flush=True)
    if result.returncode != 0 or len(rows) != args.episodes:
        raise SystemExit(f"{name} run failed (exit code {result.returncode}), see {args.out / (name + '.log')}")
    return rows


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("modes", nargs="+", help="baseline, xcs_train and/or xcs_eval, run in this order")
    parser.add_argument("--episodes", type=int, default=50)
    parser.add_argument("--seed", type=int, default=EVAL_SEED, help="start/goal seed (default %(default)s)")
    parser.add_argument("--out", type=Path, default=ROOT / "results" / "eval")
    parser.add_argument("--world", type=Path, default=ROOT / "worlds" / "maze_01.wbt")
    parser.add_argument("--model", type=Path, default=ROOT / "models" / "xcs_population.json")
    parser.add_argument("--resume", action="store_true", help="keep training an existing population")
    parser.add_argument("--seeded", action="store_true", help="start a new population from the hand-written rules")
    parser.add_argument("--xcs", default="", help="settings for a new XCS population, e.g. gamma=0.8,hold=2 (see decisions.py)")
    parser.add_argument("--xcs-seed", type=int, default=None, help="XCS random seed (default: the controller's)")
    parser.add_argument("--checkpoint", type=int, default=0,
                        help="xcs_train also saves the population every N episodes as <model>_ep<N>.json")
    parser.add_argument("--condense", type=int, default=0,
                        help="xcs_train condenses for the last N episodes: GA without crossover or mutation")
    parser.add_argument("--fixed-blocks", action="store_true", help="keep the blocks where the world puts them")
    parser.add_argument("--name", help="file name for the CSV and log instead of the mode (single mode only)")
    parser.add_argument("--overwrite", action="store_true", help="replace existing CSVs in --out")
    parser.add_argument("--gui", action="store_true", help="watch it in real time instead")
    parser.add_argument("--time-limit", type=float, default=None, help="wall-clock seconds per mode")
    args = parser.parse_args(argv)
    check_args(args)
    args.out.mkdir(parents=True, exist_ok=True)
    webots = find_webots()

    summaries = {}
    for mode in args.modes:
        summaries[args.name or mode] = summarize(run_mode(args, webots, mode))
    print()
    for mode, summary in summaries.items():
        print(format_summary(mode, summary))


if __name__ == "__main__":
    sys.exit(main())
