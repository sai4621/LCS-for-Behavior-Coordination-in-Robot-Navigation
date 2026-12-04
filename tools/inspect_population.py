"""Look inside a trained XCS population.

    python3 tools/inspect_population.py results/final/models/seeded_r0.json

A goal rate alone doesn't show whether XCS learned to react to what it sees.
This asks the population what it would do in a few situations with an obvious
right answer, and how much of it is the all-# rule that matches every state.
If every situation gets the same behavior, XCS has learned one behavior for
everywhere, not when to switch.
"""
import argparse
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))  # ours, not the PyPI xcs package

from state_encoder import encode_state  # noqa: E402
from xcs import ACTIONS, XCS  # noqa: E402

NEAR, MEDIUM, FAR, CLEAR = 0.2, 0.5, 1.0, 3.0
AHEAD, LEFT, RIGHT = 0.0, math.pi / 2, -math.pi / 2
GO_TO_GOAL, AVOID, FOLLOW_LEFT, FOLLOW_RIGHT = range(4)

# name, sectors (F, FL, FR, L, R), goal bearing, stuck, active behavior, sensible choices[, memory bit]
# The memory bit (decisions.py) is 0 unless given; it only matters for 16-bit populations.
PROBES = [
    ("open, goal ahead", [CLEAR] * 5, AHEAD, False, GO_TO_GOAL, {GO_TO_GOAL}),
    ("wall close ahead, goal ahead", [NEAR, MEDIUM, MEDIUM, FAR, FAR], AHEAD, False, GO_TO_GOAL,
     {AVOID, FOLLOW_LEFT, FOLLOW_RIGHT}),
    ("goal left, wall on the left", [CLEAR, MEDIUM, CLEAR, MEDIUM, CLEAR], LEFT, False, GO_TO_GOAL, {FOLLOW_LEFT}),
    ("goal right, wall on the right", [CLEAR, CLEAR, MEDIUM, CLEAR, MEDIUM], RIGHT, False, GO_TO_GOAL, {FOLLOW_RIGHT}),
    ("following left wall, goal ahead and open", [CLEAR, CLEAR, CLEAR, MEDIUM, CLEAR], AHEAD, False, FOLLOW_LEFT,
     {GO_TO_GOAL}, "1"),
    ("following right wall, goal ahead and open", [CLEAR, CLEAR, CLEAR, CLEAR, MEDIUM], AHEAD, False, FOLLOW_RIGHT,
     {GO_TO_GOAL}, "1"),
    ("stuck facing a wall, goal ahead", [MEDIUM, MEDIUM, FAR, FAR, FAR], AHEAD, True, GO_TO_GOAL,
     {FOLLOW_LEFT, FOLLOW_RIGHT}),
]
# Only with the memory bit: goal ahead and open but no closer than where following started (Bug2: keep following)
MEMORY_PROBES = [
    ("following left wall, open, not closer yet", [CLEAR, CLEAR, CLEAR, MEDIUM, CLEAR], AHEAD, False, FOLLOW_LEFT,
     {FOLLOW_LEFT}, "0"),
    ("following right wall, open, not closer yet", [CLEAR, CLEAR, CLEAR, CLEAR, MEDIUM], AHEAD, False, FOLLOW_RIGHT,
     {FOLLOW_RIGHT}, "0"),
]


def inspect(agent):
    total = sum(rule.numerosity for rule in agent.population)
    general = sum(rule.numerosity for rule in agent.population if set(rule.condition) == {"#"})
    wildcards = sum(rule.condition.count("#") * rule.numerosity for rule in agent.population)
    probes = []
    memory = agent.state_length > 15
    for name, sectors, bearing, stuck, active, sensible, *bit in PROBES + (MEMORY_PROBES if memory else []):
        state = encode_state(sectors, bearing, stuck, active) + ((bit or ["0"])[0] if memory else "")
        predictions = agent.prediction_array(agent.get_match_set(state, cover=False))
        best = max(predictions, key=predictions.get) if predictions else None
        probes.append({"situation": name, "state": state, "choice": best, "sensible": best in sensible,
                       "predictions": {ACTIONS[a]: round(p, 1) for a, p in sorted(predictions.items())}})
    return {
        "rules": len(agent.population),
        "numerosity": total,
        "general_share": general / total if total else 0.0,
        "mean_wildcards": wildcards / total if total else 0.0,
        "sensible": sum(probe["sensible"] for probe in probes),
        "distinct_choices": len({probe["choice"] for probe in probes if probe["choice"] is not None}),
        "probes": probes,
    }


def report(result):
    lines = [f"{result['rules']} rules ({result['numerosity']} with copies), "
             f"{result['general_share']:.0%} of copies are the all-# rule, "
             f"{result['mean_wildcards']:.1f} of {len(result['probes'][0]['state'])} bits are # on average",
             f"sensible choice in {result['sensible']}/{len(result['probes'])} situations, "
             f"{result['distinct_choices']} different behaviors chosen", ""]
    for probe in result["probes"]:
        choice = "-" if probe["choice"] is None else ACTIONS[probe["choice"]]
        mark = "ok " if probe["sensible"] else "BAD"
        values = ", ".join(f"{name} {value:g}" for name, value in probe["predictions"].items())
        lines.append(f"{mark} {probe['situation']:<42} -> {choice:<18} ({values})")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("models", nargs="+", type=Path)
    parser.add_argument("--json", action="store_true", help="print the raw numbers instead")
    args = parser.parse_args(argv)
    for path in args.models:
        result = inspect(XCS.load(path))
        print(json.dumps(result, indent=2) if args.json else f"{path}\n{report(result)}\n")


if __name__ == "__main__":
    sys.exit(main())
