"""The full experiment from the proposal, in one command.

    python3 run_protocol.py --repeats 3 --train-episodes 300 --eval-episodes 50 --out results/final

1. Train unseeded and seeded XCS on Maze A, once per training seed (0..repeats-1).
   Repeat r uses start/goal seed r and XCS seed r.
2. Evaluate the baseline and every trained population on the same episodes
   (start/goal seed 1000) in Maze A and in Maze B, which XCS never trained on.
3. Run evaluate.py on each maze.

Writes <out>/models/, <out>/train/, <out>/eval_maze_a/, <out>/eval_maze_b/ and
<out>/report_maze_a/, <out>/report_maze_b/. Runs that already finished are
skipped, so it can be stopped and started again. An unfinished run starts over.

--train-world and --eval-worlds pick other worlds by name, e.g. the open arena:

    python3 run_protocol.py --train-world arena --eval-worlds arena \
        --xcs hold=2,goal_reward=100,collision_reward=-50 --out results/arena
"""
import argparse
import sys
from pathlib import Path

import evaluate
import run_experiments as rx

ROOT = Path(__file__).resolve().parent
VARIANTS = ("unseeded", "seeded")
WORLDS = {"maze_a": ROOT / "worlds" / "maze_01.wbt", "maze_b": ROOT / "worlds" / "maze_02.wbt",
          "arena": ROOT / "worlds" / "open_arena.wbt", "traps": ROOT / "worlds" / "trap_arena.wbt"}


def plan(repeats, train_episodes, eval_episodes, out, xcs="", train_world="maze_a", eval_worlds=("maze_a", "maze_b")):
    """Every run as (csv path, run_experiments args), in order."""
    runs = []
    models = [(f"{variant}_r{r}", variant, r) for variant in VARIANTS for r in range(repeats)]
    for name, variant, r in models:
        args = ["xcs_train", "--episodes", str(train_episodes), "--seed", str(r), "--xcs-seed", str(r),
                "--model", str(out / "models" / f"{name}.json"), "--world", str(WORLDS[train_world]),
                "--out", str(out / "train"), "--name", name]
        args += ["--seeded"] if variant == "seeded" else []
        runs.append((out / "train" / f"{name}.csv", args + (["--xcs", xcs] if xcs else [])))
    for world in eval_worlds:
        folder = out / f"eval_{world}"
        common = ["--episodes", str(eval_episodes), "--seed", str(rx.EVAL_SEED), "--world", str(WORLDS[world]),
                  "--out", str(folder)]
        runs.append((folder / "baseline.csv", ["baseline", *common]))
        for name, _, _ in models:
            runs.append((folder / f"{name}.csv",
                         ["xcs_eval", *common, "--model", str(out / "models" / f"{name}.json"), "--name", name]))
    return runs


def finished(csv_path, episodes):
    return len(rx.read_rows(csv_path)) == episodes


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--repeats", type=int, default=3, help="training seeds per variant")
    parser.add_argument("--train-episodes", type=int, default=300)
    parser.add_argument("--eval-episodes", type=int, default=50)
    parser.add_argument("--out", type=Path, default=ROOT / "results" / "final")
    parser.add_argument("--xcs", default="", help="XCS settings for training, e.g. hold=2,goal_reward=100 (see run_tuning.py)")
    parser.add_argument("--train-world", choices=WORLDS, default="maze_a")
    parser.add_argument("--eval-worlds", nargs="+", choices=WORLDS, default=["maze_a", "maze_b"])
    parser.add_argument("--dry-run", action="store_true", help="print the runs without starting them")
    args = parser.parse_args(argv)
    if args.repeats < 1:
        raise SystemExit("--repeats must be at least 1")

    runs = plan(args.repeats, args.train_episodes, args.eval_episodes, args.out, args.xcs, args.train_world,
                args.eval_worlds)
    for i, (csv_path, run_args) in enumerate(runs, 1):
        episodes = int(run_args[run_args.index("--episodes") + 1])
        if finished(csv_path, episodes):
            print(f"[{i}/{len(runs)}] {csv_path.relative_to(args.out)} already done", flush=True)
            continue
        print(f"[{i}/{len(runs)}] python3 run_experiments.py {' '.join(run_args)}", flush=True)
        if args.dry_run:
            continue
        if run_args[0] == "xcs_train":
            # an unfinished training run would otherwise be resumed with the wrong episode count
            Path(run_args[run_args.index("--model") + 1]).unlink(missing_ok=True)
        rx.main(run_args + ["--overwrite"])
    if args.dry_run:
        return

    for world in args.eval_worlds:
        print(f"\n{world}", flush=True)
        evaluate.main([str(args.out / f"eval_{world}"), "--train", str(args.out / "train"),
                       "--out", str(args.out / f"report_{world}")])


if __name__ == "__main__":
    sys.exit(main())
