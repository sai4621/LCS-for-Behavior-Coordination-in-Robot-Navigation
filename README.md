# LCS for Behavior Coordination in Robot Navigation

## Overview
MSML642 Robot Learning group project.

This project investigates whether a Learning Classifier System (XCS) can improve robot navigation compared with a hand-written rule-based controller.

## Research Question
Can a learned rule set achieve higher goal-reaching success and fewer collisions than a hand-written rule-based navigation system in trained and unseen environments?

## Simulation
- Simulator: Webots
- Robot: TurtleBot3 Burger
- Sensor: LDS-01 LiDAR
- Language: Python

## Methodology
1. Implement a hand-written navigation baseline.
2. Implement an XCS-based navigation controller.
3. Train in the designated training environment.
4. Evaluate in both familiar and unseen environments.
5. Compare success rates, collisions, and navigation efficiency.

## Project Status
- Phase 1: Webots simulation and initial controller setup
- Phase 2: XCS implementation and evaluation in progress

## Running the Simulation
1. Open `worlds/maze_01.wbt` (Maze A, training), `worlds/maze_02.wbt` (Maze B, unseen layout for evaluation) or `worlds/navigation_arena.wbt` in Webots R2025a.
2. Select the TurtleBot3Burger and set its `controllerArgs`:
   - `mode=baseline`: handwritten controller
   - `mode=xcs_train` / `mode=xcs_eval`: XCS learning / evaluation (population in `models/`)
   - `mode=force:0..3`: run a single behavior (for testing)
   - `goal=x,y`, `timeout=120`, `supervisor=0|1`
3. Run the simulation. Episode results are appended to `logs/episodes.csv`.

Details: [docs/navigation.md](docs/navigation.md).

Supervisor setup: [docs/simulation.md](docs/simulation.md).

## Batch Runs
Train and evaluate headless (Webots R2025a must be installed):
```
python3 run_experiments.py xcs_train --episodes 300 --seed 0 --out results/train
python3 run_experiments.py baseline xcs_eval --episodes 50 --out results/eval
python3 run_experiments.py baseline xcs_eval --episodes 50 --world worlds/maze_02.wbt --out results/eval_maze_b
python3 evaluate.py results/eval --train results/train/xcs_train.csv --out results/report
```
The whole experiment from the proposal (unseeded and seeded XCS on several training seeds, evaluated with the baseline on Maze A and Maze B) is one command. It skips runs that already finished, so it can be stopped and restarted:
```
python3 run_protocol.py --repeats 3 --train-episodes 300 --eval-episodes 50 --out results/final
```
Details: [docs/simulation.md](docs/simulation.md#batch-runs).

Short runs to compare XCS settings, and a look inside a trained population:
```
python3 run_tuning.py --out results/tuning
python3 tools/inspect_population.py results/tuning/default/models/seeded.json
```

Report draft (simulation, reward, evaluation): [docs/report-simulation-evaluation.md](docs/report-simulation-evaluation.md).

## XCS check
`tools/xcs_vs_pypi.py` checks our XCS against the PyPI `xcs` package on the 6- and 11-bit multiplexer (`pip install xcs`, then `python3 tools/xcs_vs_pypi.py`). Results are in `results/xcs_check/`.

## Tests
```
python3 -m unittest discover -s tests
python3 -m unittest test_state_encoder
```

## Team
Add team members and contributions here.
