"""Short runs to pick XCS settings before the full experiment.

    caffeinate -i python3 run_tuning.py --out results/tuning

A 50-episode run ended with the all-# rules leading every action, so XCS chose
the same behavior everywhere, and changing XCS's own parameters didn't fix it
(the report's Results). The settings below change how XCS is trained instead:
how long a chosen behavior is held, and the size of the goal and collision
rewards (decisions.py). For each setting this trains unseeded and
seeded XCS on Maze A (seed 0), evaluates every population and the baseline on
the same episodes (seed 1000), and looks inside each population with
tools/inspect_population.py. Writes <out>/summary.md. Runs that already
finished are skipped, so it can be stopped and started again.

--setting NAME "name=value,..." replaces the default settings (repeat it to try several).
"""
import argparse
import csv
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import run_experiments as rx
from decisions import parse_settings
from xcs import XCS

sys.path.insert(0, str(Path(__file__).resolve().parent / "tools"))
from inspect_population import PROBES, inspect  # noqa: E402

ROOT = Path(__file__).resolve().parent
MAZE_A = ROOT / "worlds" / "maze_01.wbt"
VARIANTS = ("unseeded", "seeded")
SETTINGS = {
    # keep a behavior until the sensed state changes, at least 2 s, so one choice changes what happens next
    "hold_2": "hold=2",
    # smaller end-of-episode rewards, so they don't drown out the progress reward that tells behaviors apart
    "small_rewards": "goal_reward=100,collision_reward=-50",
    "hold_2_small_rewards": "hold=2,goal_reward=100,collision_reward=-50",
    # the same, with new rules starting more specific
    "hold_2_small_rewards_specific": "hold=2,goal_reward=100,collision_reward=-50,"
                                     "wildcard_probability=0.1,mutation_probability=0.01",
}
# Holding fixed the all-# takeover but XCS still followed one wall everywhere: the state can't tell whether
# leaving a wall is progress. These add the baseline's Bug2 memory bit (decisions.py); run them with
# --world worlds/open_arena.wbt as well as Maze A.
MEMORY_SETTINGS = {
    "hold_small": "hold=2,goal_reward=100,collision_reward=-50",
    "hold_small_memory": "hold=2,goal_reward=100,collision_reward=-50,memory=1",
}


def plan(settings, train_episodes, eval_episodes, out, world=MAZE_A):
    """One job per setting: (name, [(csv path, run_experiments args), ...]) in order."""
    jobs = [("baseline", [(out / "baseline.csv", ["baseline", "--episodes", str(eval_episodes), "--seed",
                                                  str(rx.EVAL_SEED), "--world", str(world), "--out", str(out)])])]
    for name, xcs in settings.items():
        folder = out / name
        runs = []
        for variant in VARIANTS:
            model = folder / "models" / f"{variant}.json"
            train = ["xcs_train", "--episodes", str(train_episodes), "--seed", "0", "--xcs-seed", "0",
                     "--model", str(model), "--world", str(world), "--out", str(folder / "train"), "--name", variant]
            train += ["--seeded"] if variant == "seeded" else []
            train += ["--xcs", xcs] if xcs else []
            runs.append((folder / "train" / f"{variant}.csv", train))
            runs.append((folder / "eval" / f"{variant}.csv",
                         ["xcs_eval", "--episodes", str(eval_episodes), "--seed", str(rx.EVAL_SEED), "--world",
                          str(world), "--model", str(model), "--out", str(folder / "eval"), "--name", variant]))
        jobs.append((name, runs))
    return jobs


def run_job(runs, dry_run=False):
    for csv_path, args in runs:
        episodes = int(args[args.index("--episodes") + 1])
        if len(rx.read_rows(csv_path)) == episodes:
            print(f"{csv_path} already done", flush=True)
            continue
        print(f"python3 run_experiments.py {' '.join(args)}", flush=True)
        if dry_run:
            continue
        if args[0] == "xcs_train":
            Path(args[args.index("--model") + 1]).unlink(missing_ok=True)
        try:
            rx.main(args + ["--overwrite"])
        except SystemExit as error:
            print(f"failed: {csv_path}: {error}", flush=True)
            return


def rate(rows, outcome):
    return sum(row["outcome"] == outcome for row in rows) / len(rows) if rows else None


def row_for(name, variant, train_rows, eval_rows, population):
    decisions = sum(int(row[f"n_{action}"]) for row in eval_rows for action in
                    ("GO_TO_GOAL", "AVOID_OBSTACLE", "FOLLOW_LEFT_WALL", "FOLLOW_RIGHT_WALL"))
    to_goal = sum(int(row["n_GO_TO_GOAL"]) for row in eval_rows)
    return {
        "setting": name, "variant": variant,
        "train_goal": rate(train_rows[len(train_rows) // 2:], "goal"),
        "eval_goal": rate(eval_rows, "goal"), "eval_collision": rate(eval_rows, "collision"),
        "switches": sum(int(row["behavior_switches"]) for row in eval_rows) / len(eval_rows) if eval_rows else None,
        "go_to_goal": to_goal / decisions if decisions else None,
        "sensible": population["sensible"] if population else None,
        "distinct": population["distinct_choices"] if population else None,
        "general": population["general_share"] if population else None,
    }


def summary(settings, out):
    def pct(value):
        return "-" if value is None else f"{value:.0%}"

    baseline = rx.read_rows(out / "baseline.csv")
    lines = ["| setting | XCS | goal, 2nd half of training | eval goal | eval collision | switches / episode "
             "| go-to-goal share | sensible choices | behaviors chosen | all-# share |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    if baseline:
        result = row_for("baseline", "-", [], baseline, None)
        lines.append(f"| baseline | - | - | {pct(result['eval_goal'])} | {pct(result['eval_collision'])} "
                     f"| {result['switches']:.1f} | {pct(result['go_to_goal'])} | - | - | - |")
    results = []
    for name, xcs in settings.items():
        for variant in VARIANTS:
            model = out / name / "models" / f"{variant}.json"
            eval_rows = rx.read_rows(out / name / "eval" / f"{variant}.csv")
            if not eval_rows or not model.exists():
                continue
            population = inspect(XCS.load(model))
            result = row_for(name, variant, rx.read_rows(out / name / "train" / f"{variant}.csv"), eval_rows,
                             population)
            result["xcs"], result["probes"] = xcs or "defaults", population["probes"]
            results.append(result)
            lines.append(f"| {name} | {variant} | {pct(result['train_goal'])} | {pct(result['eval_goal'])} "
                         f"| {pct(result['eval_collision'])} | {result['switches']:.1f} | {pct(result['go_to_goal'])} "
                         f"| {result['sensible']}/{len(population['probes'])} | {result['distinct']} "
                         f"| {pct(result['general'])} |")
    lines += ["", "Settings: " + "; ".join(f"{name} = {xcs or 'defaults'}" for name, xcs in settings.items()), "",
              f"Sensible choices: what the population picks in {len(PROBES)} situations with an obvious answer "
              "(2 more with the memory bit) "
              "(tools/inspect_population.py). Untrained seeded XCS gets all of them. A setting that works should "
              "keep most of them, choose 3-4 different behaviors, and not be mostly the all-# rule.", ""]
    (out / "summary.md").write_text("\n".join(lines), encoding="utf-8")
    (out / "summary.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--train-episodes", type=int, default=100)
    parser.add_argument("--eval-episodes", type=int, default=20)
    parser.add_argument("--setting", nargs=2, action="append", metavar=("NAME", "XCS"),
                        help='a setting to try instead of the defaults, e.g. --setting nu_10 "accuracy_nu=10"')
    parser.add_argument("--world", type=Path, default=MAZE_A, help="world to train and evaluate in (default Maze A)")
    parser.add_argument("--jobs", type=int, default=2, help="Webots runs at once (default %(default)s)")
    parser.add_argument("--out", type=Path, default=ROOT / "results" / "tuning")
    parser.add_argument("--memory", action="store_true", help="try MEMORY_SETTINGS instead of SETTINGS")
    parser.add_argument("--dry-run", action="store_true", help="print the runs without starting them")
    args = parser.parse_args(argv)
    settings = dict(args.setting) if args.setting else MEMORY_SETTINGS if args.memory else SETTINGS
    for name, xcs in settings.items():
        try:
            parse_settings(xcs)
        except ValueError as error:
            raise SystemExit(f"setting {name}: {error}")
    if args.jobs < 1:
        raise SystemExit("--jobs must be at least 1")

    jobs = plan(settings, args.train_episodes, args.eval_episodes, args.out, args.world)
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        list(pool.map(lambda job: run_job(job[1], args.dry_run), jobs))
    if not args.dry_run:
        print("\n" + summary(settings, args.out))


if __name__ == "__main__":
    sys.exit(main())
