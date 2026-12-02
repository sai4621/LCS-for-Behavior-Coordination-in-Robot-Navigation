"""Stats and graphs from the episode CSVs that run_experiments.py writes.

    python3 evaluate.py results/eval --train results/train/xcs_train.csv --out results/report

Takes CSV files or folders of them (one run per file, named after the file).
Prints a summary table, compares every pair of runs on the episodes they share,
averages runs named <name>_r<N> (the same controller trained on different seeds),
and writes summary.csv, summary.md and the graphs to --out. Graphs need matplotlib.
"""
import argparse
import csv
import math
import re
import statistics
import sys
from pathlib import Path

OUTCOMES = ("goal", "collision", "timeout")
BEHAVIORS = ("GO_TO_GOAL", "AVOID_OBSTACLE", "FOLLOW_LEFT_WALL", "FOLLOW_RIGHT_WALL")
COLORS = {"goal": "#2a9d8f", "collision": "#e76f51", "timeout": "#adb5bd"}
Z95 = 1.96
REPEAT = re.compile(r"^(.+)_r\d+$")


def load(paths):
    """{name: rows} from CSV files and folders of CSVs, named after the file."""
    files = []
    for path in map(Path, paths):
        files.extend(sorted(path.glob("*.csv")) if path.is_dir() else [path])
    runs = {}
    for path in files:
        with path.open(newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        if not rows or "outcome" not in rows[0]:
            continue
        mode = path.stem
        if mode in runs:
            mode = f"{mode} ({path.parent.name}/{path.stem})"
        runs[mode] = rows
    return runs


def wilson(successes, n, z=Z95):
    """95% confidence interval for a rate. Still sensible at 0% or 100%, unlike the normal one."""
    if n == 0:
        return 0.0, 0.0
    p = successes / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return max(0.0, centre - half), min(1.0, centre + half)


def mean_std(values):
    if not values:
        return None, None
    return statistics.fmean(values), statistics.stdev(values) if len(values) > 1 else 0.0


def summarize(rows):
    n = len(rows)
    summary = {"episodes": n}
    for outcome in OUTCOMES:
        count = sum(row["outcome"] == outcome for row in rows)
        low, high = wilson(count, n)
        summary[outcome] = {"count": count, "rate": count / n if n else 0.0, "low": low, "high": high}
    summary["reward"] = mean_std([float(row["total_reward"]) for row in rows])
    summary["goal_time"] = mean_std([float(row["sim_time"]) for row in rows if row["outcome"] == "goal"])
    summary["path_length"] = mean_std([float(row["path_length"]) for row in rows if row["outcome"] == "goal"])
    summary["switches"] = mean_std([float(row["behavior_switches"]) for row in rows])
    counts = [sum(float(row.get(f"n_{name}") or 0) for row in rows) for name in BEHAVIORS]
    total = sum(counts)
    summary["behaviors"] = {name: count / total if total else 0.0 for name, count in zip(BEHAVIORS, counts)}
    return summary


def episode_key(row):
    return int(row["episode"]), round(float(row["goal_x"]), 3), round(float(row["goal_y"]), 3)


def mcnemar(only_a, only_b):
    """Exact two-sided p-value that A and B succeed equally often, from the episodes where they disagree."""
    n = only_a + only_b
    if n == 0:
        return 1.0
    k = min(only_a, only_b)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def compare(rows_a, rows_b):
    """Pairs episodes by number and goal, so it only counts episodes both modes ran."""
    a = {episode_key(row): row["outcome"] == "goal" for row in rows_a}
    b = {episode_key(row): row["outcome"] == "goal" for row in rows_b}
    shared = sorted(set(a) & set(b))
    result = {"shared": len(shared),
              "both": sum(a[k] and b[k] for k in shared),
              "only_a": sum(a[k] and not b[k] for k in shared),
              "only_b": sum(b[k] and not a[k] for k in shared),
              "neither": sum(not a[k] and not b[k] for k in shared)}
    result["p"] = mcnemar(result["only_a"], result["only_b"])
    return result


def rolling(values, window):
    out = []
    for i in range(len(values)):
        chunk = values[max(0, i - window + 1):i + 1]
        out.append(sum(chunk) / len(chunk))
    return out


def fmt_rate(stat):
    return f"{stat['rate']:.0%} [{stat['low']:.0%}, {stat['high']:.0%}]"


def fmt_mean(pair, digits=1):
    mean, std = pair
    return "-" if mean is None else f"{mean:.{digits}f} ± {std:.{digits}f}"


def table(summaries):
    header = ["mode", "episodes", "goal", "collision", "timeout", "reward", "time to goal (s)",
              "path to goal (m)", "switches"]
    lines = [header]
    for mode, s in summaries.items():
        lines.append([mode, str(s["episodes"]), fmt_rate(s["goal"]), fmt_rate(s["collision"]),
                      fmt_rate(s["timeout"]), fmt_mean(s["reward"]), fmt_mean(s["goal_time"]),
                      fmt_mean(s["path_length"], 2), fmt_mean(s["switches"])])
    return lines


def markdown(lines):
    out = ["| " + " | ".join(lines[0]) + " |", "|" + "---|" * len(lines[0])]
    out += ["| " + " | ".join(line) + " |" for line in lines[1:]]
    return "\n".join(out)


def plain(lines):
    widths = [max(len(line[i]) for line in lines) for i in range(len(lines[0]))]
    return "\n".join("  ".join(cell.ljust(w) for cell, w in zip(line, widths)) for line in lines)


def comparison_lines(runs):
    modes = list(runs)
    lines = []
    for i, a in enumerate(modes):
        for b in modes[i + 1:]:
            c = compare(runs[a], runs[b])
            if c["shared"] == 0:
                lines.append(f"{a} vs {b}: no shared episodes (different seeds?)")
                continue
            lines.append(f"{a} vs {b} on {c['shared']} shared episodes: both reached the goal {c['both']}, "
                         f"only {a} {c['only_a']}, only {b} {c['only_b']}, neither {c['neither']} "
                         f"(McNemar p = {c['p']:.3g})")
    return lines


def across_repeats(summaries):
    """Mean ± std over training seeds for every <name>_r<N> group."""
    groups = {}
    for mode, s in summaries.items():
        match = REPEAT.match(mode)
        if match:
            groups.setdefault(match.group(1), []).append(s)
    return {name: {"repeats": len(group), **{o: mean_std([s[o]["rate"] for s in group]) for o in OUTCOMES},
                   "reward": mean_std([s["reward"][0] for s in group])}
            for name, group in groups.items()}


def repeat_table(groups):
    lines = [["controller", "training seeds", "goal", "collision", "timeout", "reward"]]
    for name, g in groups.items():
        lines.append([name, str(g["repeats"])] + [f"{g[o][0]:.0%} ± {g[o][1]:.0%}" for o in OUTCOMES]
                     + [fmt_mean(g["reward"])])
    return lines


def plot_outcomes(summaries, path, plt):
    fig, ax = plt.subplots(figsize=(1.6 * len(summaries) + 2.5, 4))
    modes = list(summaries)
    bottom = [0.0] * len(modes)
    for outcome in OUTCOMES:
        rates = [summaries[m][outcome]["rate"] * 100 for m in modes]
        ax.bar(modes, rates, bottom=bottom, color=COLORS[outcome], label=outcome, width=0.6)
        bottom = [b + r for b, r in zip(bottom, rates)]
    for x, mode in enumerate(modes):
        s = summaries[mode]["goal"]
        ax.errorbar(x, s["rate"] * 100, yerr=[[(s["rate"] - s["low"]) * 100], [(s["high"] - s["rate"]) * 100]],
                    color="black", capsize=4, linewidth=1)
    ax.set_ylabel("% of episodes")
    ax.set_ylim(0, 100)
    ax.set_title("Episode outcomes (bars: 95% CI on goal rate)")
    ax.legend(loc="upper left", bbox_to_anchor=(1, 1), frameon=False)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_behaviors(summaries, path, plt):
    fig, ax = plt.subplots(figsize=(7, 4))
    modes = list(summaries)
    width = 0.8 / len(modes)
    for i, mode in enumerate(modes):
        shares = [summaries[mode]["behaviors"][name] * 100 for name in BEHAVIORS]
        ax.bar([x + i * width - 0.4 + width / 2 for x in range(len(BEHAVIORS))], shares, width, label=mode)
    ax.set_xticks(range(len(BEHAVIORS)))
    ax.set_xticklabels([name.replace("_", " ").title() for name in BEHAVIORS], fontsize=8)
    ax.set_ylabel("% of decisions")
    ax.set_title("Behavior usage")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_goal_times(runs, path, plt):
    data = {mode: [float(r["sim_time"]) for r in rows if r["outcome"] == "goal"] for mode, rows in runs.items()}
    data = {mode: times for mode, times in data.items() if times}
    if not data:
        return False
    fig, ax = plt.subplots(figsize=(1.6 * len(data) + 2.5, 4))
    ax.boxplot(list(data.values()), tick_labels=list(data))
    ax.set_ylabel("seconds")
    ax.set_title("Time to reach the goal (successful episodes)")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return True


def plot_learning_curve(rows, path, plt, window):
    episodes = list(range(1, len(rows) + 1))
    success = rolling([100.0 * (r["outcome"] == "goal") for r in rows], window)
    collision = rolling([100.0 * (r["outcome"] == "collision") for r in rows], window)
    reward = rolling([float(r["total_reward"]) for r in rows], window)
    fig, (top, bottom) = plt.subplots(2, 1, figsize=(7, 5.5), sharex=True)
    top.plot(episodes, success, color=COLORS["goal"], label="goal")
    top.plot(episodes, collision, color=COLORS["collision"], label="collision")
    top.set_ylabel(f"% over last {window}")
    top.set_ylim(0, 100)
    top.legend(frameon=False)
    top.set_title("XCS training")
    bottom.plot(episodes, reward, color="#264653")
    bottom.set_ylabel(f"reward (mean of last {window})")
    bottom.set_xlabel("episode")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def write_summary_csv(summaries, path):
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["mode", "episodes"] + [f"{o}_{k}" for o in OUTCOMES for k in ("rate", "low", "high")]
                        + ["reward_mean", "reward_std", "goal_time_mean", "goal_time_std", "path_mean",
                           "switches_mean"] + [f"share_{b}" for b in BEHAVIORS])
        for mode, s in summaries.items():
            writer.writerow([mode, s["episodes"]]
                            + [round(s[o][k], 4) for o in OUTCOMES for k in ("rate", "low", "high")]
                            + [s["reward"][0], s["reward"][1], s["goal_time"][0], s["goal_time"][1],
                               s["path_length"][0], s["switches"][0]]
                            + [round(s["behaviors"][b], 4) for b in BEHAVIORS])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("results", nargs="+", help="episode CSVs or folders of them")
    parser.add_argument("--train", nargs="+", help="xcs_train CSVs or folders of them for learning curves")
    parser.add_argument("--out", type=Path, default=Path("results") / "report")
    parser.add_argument("--window", type=int, default=20, help="rolling window for the learning curve")
    parser.add_argument("--no-plots", action="store_true")
    args = parser.parse_args(argv)

    runs = load(args.results)
    if not runs:
        raise SystemExit("no episode CSVs found")
    summaries = {mode: summarize(rows) for mode, rows in runs.items()}
    lines = table(summaries)
    comparisons = comparison_lines(runs)
    groups = across_repeats(summaries)
    print(plain(lines))
    print("rates are [95% CI], times and paths are for episodes that reached the goal\n")
    if groups:
        print(plain(repeat_table(groups)))
        print("mean ± std over training seeds\n")
    for line in comparisons:
        print(line)

    args.out.mkdir(parents=True, exist_ok=True)
    write_summary_csv(summaries, args.out / "summary.csv")
    with (args.out / "summary.md").open("w", encoding="utf-8") as handle:
        handle.write(markdown(lines) + "\n\nRates are shown with a 95% Wilson interval. Time and path are for "
                     "episodes that reached the goal.\n\n")
        if groups:
            handle.write("Across training seeds (mean ± std):\n\n" + markdown(repeat_table(groups)) + "\n\n")
        handle.write("\n".join(f"- {line}" for line in comparisons) + "\n")
    if args.no_plots:
        return
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib isn't installed, skipping graphs (pip install matplotlib)")
        return
    plot_outcomes(summaries, args.out / "outcomes.png", plt)
    plot_behaviors(summaries, args.out / "behaviors.png", plt)
    plot_goal_times(runs, args.out / "goal_times.png", plt)
    train = load(args.train) if args.train else {}
    for name, rows in train.items():
        filename = "learning_curve.png" if len(train) == 1 else f"learning_curve_{name}.png"
        plot_learning_curve(rows, args.out / filename, plt, args.window)
    print(f"\nwrote {args.out}")


if __name__ == "__main__":
    sys.exit(main())
