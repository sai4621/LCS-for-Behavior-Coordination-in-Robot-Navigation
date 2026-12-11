"""Draw the report's two summary figures from the saved results.

    python3 tools/report_figures.py --out results/figures

Figure 1 (fig_training.png): training goal rate per 50 episodes, mean and
range over the 3 training seeds. Figure 2 (fig_progression.png): test goal
rate of every XCS variant in both arenas, pooled (dot) and range over the 3
training seeds (line), against the baseline.
"""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

RESULTS = Path(__file__).resolve().parent.parent / "results"
BLUE, ORANGE, GREEN, INK, MUTED = "#0072B2", "#E69F00", "#009E73", "#22292D", "#66717A"
# label -> (results folder, variant)
VARIANTS = {"Seeded, 300": ("arena_selected", "seeded"), "Seeded, 300 + memory": ("arena_memory", "seeded"),
            "Unseeded, 300": ("arena_selected", "unseeded"), "Unseeded, 300 + memory": ("arena_memory", "unseeded"),
            "Unseeded, 600": ("long_nomemory", "unseeded"), "Unseeded, 600 + memory": ("long_memory", "unseeded")}
ARENAS = {"Open arena (trained)": "eval_arena", "Trap arena (unseen)": "eval_traps"}


def outcomes(path):
    with open(path, newline="", encoding="utf-8") as handle:
        return [row["outcome"] for row in csv.DictReader(handle)]


def goal_rate(rows):
    return 100 * sum(o == "goal" for o in rows) / len(rows)


def training_curve(path, episodes):
    rows = outcomes(path)[:episodes]
    return [goal_rate(rows[i:i + 50]) for i in range(0, episodes, 50)]


def style(ax):
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)


def figure_training(out):
    fig, ax = plt.subplots(figsize=(6.5, 3.4), dpi=200)
    series = [("long_nomemory", "unseeded", 600, BLUE, "o", "-", "Unseeded XCS"),
              ("long_memory", "unseeded", 600, ORANGE, "s", "--", "Unseeded XCS + memory"),
              ("arena_selected", "seeded", 300, GREEN, "^", ":", "Seeded XCS (300 episodes)")]
    for folder, variant, episodes, color, marker, line, label in series:
        runs = [training_curve(RESULTS / folder / "train" / f"{variant}_r{r}.csv", episodes) for r in range(3)]
        x = [50 * (i + 1) for i in range(episodes // 50)]
        ax.fill_between(x, [min(v) for v in zip(*runs)], [max(v) for v in zip(*runs)], color=color, alpha=0.12, lw=0)
        ax.plot(x, [sum(v) / 3 for v in zip(*runs)], color=color, marker=marker, ms=4, lw=2, ls=line, label=label)
    ax.axvline(300, color=MUTED, lw=1, ls=(0, (4, 3)))
    ax.text(305, 22, "Experiments 2–3\nstopped here", color=MUTED, fontsize=8.5, va="bottom")
    ax.set_xlim(40, 610)
    ax.set_ylim(20, 95)
    ax.set_xlabel("Training episode")
    ax.set_ylabel("Goal rate in training (%)")
    ax.grid(axis="y", color="#E3E6E4", lw=0.8)
    style(ax)
    ax.legend(frameon=False, fontsize=8.5, loc="lower right")
    fig.tight_layout()
    fig.savefig(out / "fig_training.png")


def figure_progression(out):
    labels = list(VARIANTS)
    fig, axes = plt.subplots(1, 2, figsize=(6.5, 3.0), dpi=200, sharey=True)
    for ax, (title, folder) in zip(axes, ARENAS.items()):
        base = round(goal_rate(outcomes(RESULTS / "arena_selected" / folder / "baseline.csv")))
        for y, label in zip(range(len(labels) - 1, -1, -1), labels):
            name, variant = VARIANTS[label]
            per_run = [goal_rate(outcomes(RESULTS / name / folder / f"{variant}_r{r}.csv")) for r in range(3)]
            pooled = round(sum(per_run) / 3)
            color = BLUE if label.startswith("Unseeded, 600") else MUTED
            ax.plot([min(per_run), max(per_run)], [y, y], color=color, lw=2, alpha=0.5, solid_capstyle="round")
            ax.plot(pooled, y, "o", color=color, ms=7, mec="white", mew=1.2)
            ax.text(pooled, y + 0.28, f"{pooled}", ha="center", fontsize=8, color=INK)
        ax.axvline(base, color=INK, lw=1.2, ls="--")
        ax.text(base + 0.8, -0.75, f"baseline {base}%", fontsize=8, color=INK)
        ax.set_title(title, fontsize=10, color=INK)
        ax.set_xlim(50, 92)
        ax.set_ylim(-1, len(labels) - 0.4)
        ax.set_xlabel("Goal rate in test episodes (%)")
        ax.grid(axis="x", color="#E3E6E4", lw=0.8)
        style(ax)
        ax.spines["left"].set_visible(False)
        ax.tick_params(axis="y", length=0)
    axes[0].set_yticks(range(len(labels) - 1, -1, -1))
    axes[0].set_yticklabels(labels)
    fig.tight_layout()
    fig.savefig(out / "fig_progression.png")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, default=RESULTS / "figures")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": MUTED,
                         "axes.labelcolor": INK, "xtick.color": MUTED, "ytick.color": MUTED})
    figure_training(args.out)
    figure_progression(args.out)
    print(f"wrote {args.out / 'fig_training.png'} and {args.out / 'fig_progression.png'}")


if __name__ == "__main__":
    main()
