"""Check our XCS against the PyPI xcs package on the boolean multiplexer.

    pip install xcs
    python3 tools/xcs_vs_pypi.py --out results/xcs_check

The multiplexer is the standard XCS benchmark: k address bits pick one of 2^k
data bits, and the right answer is that bit. Both implementations get the same
parameters and the same sequence of inputs, and alternate explore trials
(random answer, learn) with exploit trials (best answer, no learning), as in
Butz & Wilson. Exploit accuracy is the share of exploit trials answered right.

It lives in tools/ because the PyPI package is also called xcs: from here
`import xcs` finds the package, and ours is loaded from its file.
"""
import argparse
import csv
import importlib.util
import random
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORRECT = 1000.0
PROBLEMS = {"6-mux": (2, 10000), "11-mux": (3, 30000)}
# shared settings, in our names. Rewards are 1000/0 for ours and 1/0 for PyPI, so its error threshold is 10/1000
PARAMS = {"learning_rate": 0.2, "accuracy_alpha": 0.1, "accuracy_nu": 5.0, "error_threshold": 10.0,
          "ga_threshold": 25, "crossover_probability": 0.8, "mutation_probability": 0.04,
          "wildcard_probability": 0.33, "deletion_threshold": 20}
POPULATION = {"6-mux": 400, "11-mux": 800}


def load_ours():
    spec = importlib.util.spec_from_file_location("our_xcs", ROOT / "xcs.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.ACTIONS = ("0", "1")  # our XCS reads its action count from here, the multiplexer has 2
    return module


def answer(bits, address_size):
    return bits[address_size + int("".join(map(str, bits[:address_size])), 2)]


class Ours:
    def __init__(self, module, length, population, seed):
        self.agent = module.XCS(length, seed=seed, max_population=population, epsilon=0, gamma=0, **PARAMS)

    def explore(self, bits, action, reward):
        self.agent.update("".join(map(str, bits)), action, reward * CORRECT, None, True)

    def exploit(self, bits):
        return self.agent.select_action("".join(map(str, bits)), explore=False)

    def size(self):
        return len(self.agent.population)


class PyPI:
    def __init__(self, package, length, population, seed):
        random.seed(seed)  # the package uses the global random module
        algorithm = package.XCSAlgorithm()
        algorithm.max_population_size = population
        algorithm.learning_rate = PARAMS["learning_rate"]
        algorithm.accuracy_coefficient = PARAMS["accuracy_alpha"]
        algorithm.accuracy_power = PARAMS["accuracy_nu"]
        algorithm.error_threshold = PARAMS["error_threshold"] / CORRECT
        algorithm.ga_threshold = PARAMS["ga_threshold"]
        algorithm.crossover_probability = PARAMS["crossover_probability"]
        algorithm.mutation_probability = PARAMS["mutation_probability"]
        algorithm.wildcard_probability = PARAMS["wildcard_probability"]
        algorithm.deletion_threshold = PARAMS["deletion_threshold"]
        algorithm.do_ga_subsumption = algorithm.do_action_set_subsumption = False  # ours has no subsumption
        self.bitstring = package.bitstrings.BitString
        self.model = package.ClassifierSet(algorithm, (0, 1))

    def match(self, bits):
        # the package covers one action per match, standard XCS covers every missing one
        match_set = self.model.match(self.bitstring(bits))
        while len(match_set) < 2:
            match_set = self.model.match(self.bitstring(bits))
        return match_set

    def explore(self, bits, action, reward):
        match_set = self.match(bits)
        match_set.selected_action = action
        match_set.payoff = float(reward)
        match_set.apply_payoff()

    def exploit(self, bits):
        return random.choice(self.match(bits).best_actions)

    def size(self):
        return len(self.model)


def run(learner, address_size, trials, seed, window):
    rng = random.Random(seed)
    length = address_size + 2 ** address_size
    recent, curve = [], []
    for trial in range(trials):
        bits = [rng.randrange(2) for _ in range(length)]
        if trial % 2 == 0:
            action = rng.randrange(2)
            learner.explore(bits, action, action == answer(bits, address_size))
        else:
            recent.append(learner.exploit(bits) == answer(bits, address_size))
            recent = recent[-window:]
            curve.append((trial + 1, sum(recent) / len(recent)))
    return curve


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--seeds", type=int, default=5)
    parser.add_argument("--window", type=int, default=500, help="exploit trials in the rolling accuracy")
    parser.add_argument("--problems", nargs="+", default=list(PROBLEMS), choices=list(PROBLEMS))
    parser.add_argument("--out", type=Path, default=ROOT / "results" / "xcs_check")
    args = parser.parse_args(argv)
    try:
        import xcs as package
    except ImportError:
        raise SystemExit("the PyPI xcs package isn't installed (pip install xcs)")
    if Path(package.__file__).resolve() == ROOT / "xcs.py":
        raise SystemExit("imported our xcs.py instead of the package, run this from tools/")
    ours = load_ours()

    rows, curves = [], {}
    for problem in args.problems:
        address_size, trials = PROBLEMS[problem]
        length = address_size + 2 ** address_size
        for name, make in (("ours", lambda s: Ours(ours, length, POPULATION[problem], s)),
                           ("pypi", lambda s: PyPI(package, length, POPULATION[problem], s))):
            for seed in range(args.seeds):
                learner = make(seed)
                started = time.time()
                curve = run(learner, address_size, trials, seed, args.window)
                rows.append({"problem": problem, "implementation": name, "seed": seed, "trials": trials,
                             "final_accuracy": round(curve[-1][1], 4), "rules": learner.size(),
                             "seconds": round(time.time() - started, 1)})
                curves.setdefault((problem, name), []).append(curve)
                print(f"{problem} {name} seed {seed}: accuracy {curve[-1][1]:.1%}, {learner.size()} rules, "
                      f"{rows[-1]['seconds']}s", flush=True)

    args.out.mkdir(parents=True, exist_ok=True)
    with (args.out / "runs.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    lines = ["| problem | implementation | trials | final exploit accuracy | rules | seconds per run |", "|---|---|---|---|---|---|"]
    for (problem, name) in curves:
        group = [r for r in rows if r["problem"] == problem and r["implementation"] == name]
        accuracy = [r["final_accuracy"] for r in group]
        lines.append(f"| {problem} | {name} | {group[0]['trials']} | {statistics.fmean(accuracy):.1%} ± "
                     f"{statistics.pstdev(accuracy):.1%} | {statistics.fmean(r['rules'] for r in group):.0f} | "
                     f"{statistics.fmean(r['seconds'] for r in group):.1f} |")
    summary = "\n".join(lines) + f"\n\nMean ± std over {args.seeds} seeds, accuracy over the last {args.window} exploit trials.\n"
    (args.out / "summary.md").write_text(summary, encoding="utf-8")
    print("\n" + summary)
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return
    problems = list(dict.fromkeys(problem for problem, _ in curves))
    fig, axes = plt.subplots(1, len(problems), figsize=(5.5 * len(problems), 4), squeeze=False)
    for ax, problem in zip(axes[0], problems):
        for name, color in (("ours", "#264653"), ("pypi", "#e76f51")):
            runs = curves[(problem, name)]
            x = [t for t, _ in runs[0]]
            mean = [statistics.fmean(run[i][1] for run in runs) * 100 for i in range(len(x))]
            ax.plot(x, mean, color=color, label=name)
        ax.set_title(problem)
        ax.set_xlabel("trial")
        ax.set_ylabel(f"exploit accuracy, last {args.window} (%)")
        ax.set_ylim(40, 101)
        ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(args.out / "learning_curves.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    sys.exit(main())
