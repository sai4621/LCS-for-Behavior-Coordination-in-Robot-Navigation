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

--checkpoint N saves each population every N training episodes. Every copy then
runs --validation-episodes episodes in the training world on their own seed
(checkpoints.VALIDATION_SEED), and the best copy is the one evaluated, as
<out>/models/<name>_selected.json. <out>/validate/selected.csv says which copy
each run kept. --condense C makes the last C training episodes condensation.
--variants unseeded trains (and evaluates) only unseeded XCS.
"""
import argparse
import sys
from pathlib import Path

import checkpoints
import evaluate
import run_experiments as rx

ROOT = Path(__file__).resolve().parent
VARIANTS = ("unseeded", "seeded")
WORLDS = {"maze_a": ROOT / "worlds" / "maze_01.wbt", "maze_b": ROOT / "worlds" / "maze_02.wbt",
          "arena": ROOT / "worlds" / "open_arena.wbt", "traps": ROOT / "worlds" / "trap_arena.wbt"}


def trained_models(repeats, variants=VARIANTS):
    """(name, variant, training seed) for every population the protocol trains."""
    return [(f"{variant}_r{r}", variant, r) for variant in variants for r in range(repeats)]


def plan(repeats, train_episodes, eval_episodes, out, xcs="", train_world="maze_a", eval_worlds=("maze_a", "maze_b"),
         checkpoint=0, validation_episodes=20, condense=0, variants=VARIANTS):
    """Every run as (csv path, run_experiments args), in order: training, validation, evaluation."""
    runs = []
    models = trained_models(repeats, variants)
    for name, variant, r in models:
        args = ["xcs_train", "--episodes", str(train_episodes), "--seed", str(r), "--xcs-seed", str(r),
                "--model", str(out / "models" / f"{name}.json"), "--world", str(WORLDS[train_world]),
                "--out", str(out / "train"), "--name", name]
        args += ["--seeded"] if variant == "seeded" else []
        args += ["--checkpoint", str(checkpoint)] if checkpoint else []
        args += ["--condense", str(condense)] if condense else []
        runs.append((out / "train" / f"{name}.csv", args + (["--xcs", xcs] if xcs else [])))
    if checkpoint:
        folder = out / "validate"
        for name, _, _ in models:
            for episode, model in checkpoints.candidates(out / "models" / f"{name}.json", train_episodes, checkpoint):
                copy = f"{name}_ep{episode:04d}"
                runs.append((folder / f"{copy}.csv",
                             ["xcs_eval", "--episodes", str(validation_episodes),
                              "--seed", str(checkpoints.VALIDATION_SEED), "--world", str(WORLDS[train_world]),
                              "--out", str(folder), "--model", str(model), "--name", copy]))
    suffix = "_selected" if checkpoint else ""
    for world in eval_worlds:
        folder = out / f"eval_{world}"
        common = ["--episodes", str(eval_episodes), "--seed", str(rx.EVAL_SEED), "--world", str(WORLDS[world]),
                  "--out", str(folder)]
        runs.append((folder / "baseline.csv", ["baseline", *common]))
        for name, _, _ in models:
            runs.append((folder / f"{name}.csv",
                         ["xcs_eval", *common, "--model", str(out / "models" / f"{name}{suffix}.json"),
                          "--name", name]))
    return runs


def select(out, names, train_episodes, every):
    """Copy each run's best population on the validation episodes to <name>_selected.json."""
    lines = ["name,episode,goal,collision"]
    for name in names:
        model = out / "models" / f"{name}.json"
        results = []
        for episode, _ in checkpoints.candidates(model, train_episodes, every):
            rows = rx.read_rows(out / "validate" / f"{name}_ep{episode:04d}.csv")
            results.append((episode, rx.summarize(rows)))
        chosen = checkpoints.best(results)
        source = dict(checkpoints.candidates(model, train_episodes, every))[chosen]
        (out / "models" / f"{name}_selected.json").write_text(source.read_text(encoding="utf-8"), encoding="utf-8")
        summary = dict(results)[chosen]
        lines.append(f"{name},{chosen},{summary['goal']:.3f},{summary['collision']:.3f}")
        scores = ", ".join(f"{episode}: {s['goal']:.0%}" for episode, s in results)
        print(f"{name}: keeping episode {chosen} ({scores})", flush=True)
    (out / "validate" / "selected.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")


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
    parser.add_argument("--checkpoint", type=int, default=0,
                        help="save populations every N training episodes and evaluate the best on validation episodes")
    parser.add_argument("--validation-episodes", type=int, default=20)
    parser.add_argument("--condense", type=int, default=0, help="condense for the last N training episodes")
    parser.add_argument("--variants", nargs="+", choices=VARIANTS, default=list(VARIANTS),
                        help="which XCS variants to train, e.g. --variants unseeded")
    parser.add_argument("--dry-run", action="store_true", help="print the runs without starting them")
    args = parser.parse_args(argv)
    if args.repeats < 1:
        raise SystemExit("--repeats must be at least 1")

    if args.checkpoint < 0 or args.validation_episodes < 1:
        raise SystemExit("--checkpoint must be at least 0 and --validation-episodes at least 1")

    runs = plan(args.repeats, args.train_episodes, args.eval_episodes, args.out, args.xcs, args.train_world,
                args.eval_worlds, args.checkpoint, args.validation_episodes, args.condense, args.variants)
    selected = False
    for i, (csv_path, run_args) in enumerate(runs, 1):
        if args.checkpoint and run_args[0] == "baseline" and not selected and not args.dry_run:
            # every validation run is done; the evaluation runs below use the selected copies
            select(args.out, [name for name, _, _ in trained_models(args.repeats, args.variants)], args.train_episodes,
                   args.checkpoint)
            selected = True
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
