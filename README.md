# LCS for Behavior Coordination in Robot Navigation

MSML642 group project: Aaryan Jadhav, Sai Malkireddy, Abhiram Metuku.

A TurtleBot3 in Webots has four behaviors (go to goal, avoid obstacle, follow left wall, follow right wall). An XCS learning classifier system learns which one to run from a 15-bit sensed state, and is compared with a hand-written Bug2-style controller that uses exact sensor readings.

## Demo

Trap arena (not seen in training), test episode 38, 2× speed. Left: hand-written baseline. Right: unseeded XCS after 600 training episodes.

[![Baseline vs XCS](videos/side_by_side.gif)](videos/side_by_side.mp4)

Videos: [side by side](videos/side_by_side.mp4) · [baseline](videos/baseline.mp4) · [XCS](videos/xcs_unseeded_600.mp4)

## Results

Goal % / collision % in test episodes, pooled over 3 training runs.

| Controller | Maze A (trained) | Maze B (unseen) | Open arena (trained) | Trap arena (unseen) |
|---|---|---|---|---|
| Hand-written baseline | 46 / 0 | 48 / 0 | 84 / 0 | 82 / 0 |
| Seeded XCS, 300 episodes | 14 / 0 | 11 / 0 | 69 / 0 | 69 / 0 |
| Seeded XCS, 300 episodes + memory | | | 73 / <1 | 68 / 1 |
| Unseeded XCS, 300 episodes | 9 / 0 | 10 / 0 | 69 / 8 | 72 / 5 |
| Unseeded XCS, 300 episodes + memory | | | 71 / 5 | 76 / 5 |
| **Unseeded XCS, 600 episodes** | | | **82 / 5** | **80 / 2** |
| Unseeded XCS, 600 episodes + memory | | | 78 / 5 | 81 / 4 |

![Test goal rates](results/figures/fig_progression.png)

## Setup

1. Install [Webots R2025a](https://github.com/cyberbotics/webots/releases/tag/R2025a). On macOS it is found at `/Applications/Webots.app`; elsewhere put `webots` on your `PATH` or set `WEBOTS=/path/to/webots`. The worlds load the TurtleBot3 and other models from the Webots R2025a GitHub release, so the first run needs internet.
2. Install Python 3.13 and the dependencies:
   ```
   pip install -r requirements.txt
   ```
3. Check the install (no Webots needed):
   ```
   python3 -m unittest discover -s tests
   ```

All runs are headless. Add `--gui` to a `run_experiments.py` command to watch one.

## Repository layout

| Path | Contents |
|---|---|
| `behaviors.py`, `sensors.py`, `baseline.py` | The four behaviors, LiDAR processing, the hand-written baseline |
| `xcs.py`, `state_encoder.py`, `decisions.py`, `seed_rules.py` | XCS, the 15-bit state, held behaviors and the memory bit, the seeded starting rules |
| `reward.py`, `start_goal.py`, `supervisor_utils.py`, `checkpoints.py` | Reward, random start/goal pairs, supervisor settings, checkpoint selection |
| `controllers/` | Webots controllers: the robot (`navigation_controller`) and the episode supervisor |
| `worlds/` | `maze_01.wbt` (Maze A), `maze_02.wbt` (Maze B), `open_arena.wbt`, `trap_arena.wbt` |
| `run_experiments.py`, `run_protocol.py`, `run_tuning.py` | Run episodes, run a full experiment, run short tuning comparisons |
| `evaluate.py`, `tools/` | Statistics and graphs, report figures, population inspection, the PyPI XCS check |
| `results/` | Episode logs, trained models, graphs and summary tables for every result in the report |
| `videos/` | Demo videos |

## Reproducing the experiments

Each command trains seeded and unseeded XCS on 3 training seeds, evaluates every population and the baseline on the same test episodes, and writes `train/`, `models/`, `eval_<world>/` and `report_<world>/` (summary tables and graphs) into `--out`. Finished runs are skipped, so a command can be stopped and restarted.

```
# Experiment 1: mazes, proposal settings
python3 run_protocol.py --repeats 3 --train-episodes 300 --eval-episodes 50 --out results/final

# Experiment 2: open arena, held behaviors, smaller rewards, checkpoint selection
python3 run_protocol.py --repeats 3 --train-episodes 300 --eval-episodes 150 \
    --train-world arena --eval-worlds arena traps --checkpoint 50 --condense 50 \
    --xcs hold=2,goal_reward=100,collision_reward=-50 --out results/arena_selected

# Experiment 3: Experiment 2 + memory bit
python3 run_protocol.py --repeats 3 --train-episodes 300 --eval-episodes 150 \
    --train-world arena --eval-worlds arena traps --checkpoint 50 --condense 50 \
    --xcs hold=2,goal_reward=100,collision_reward=-50,memory=1 --out results/arena_memory

# Experiment 4: 600 training episodes, unseeded only, without and with the memory bit
python3 run_protocol.py --repeats 3 --variants unseeded --train-episodes 600 --eval-episodes 150 \
    --train-world arena --eval-worlds arena traps --checkpoint 50 --condense 50 \
    --xcs hold=2,goal_reward=100,collision_reward=-50 --out results/long_nomemory
python3 run_protocol.py --repeats 3 --variants unseeded --train-episodes 600 --eval-episodes 150 \
    --train-world arena --eval-worlds arena traps --checkpoint 50 --condense 50 \
    --xcs hold=2,goal_reward=100,collision_reward=-50,memory=1 --out results/long_memory
```

Supporting runs cited in the report:

```
# Tuning between Experiments 1 and 2 (100 training, 20 test episodes each)
python3 run_tuning.py --out results/tuning --setting default "" \
    --setting specific "wildcard_probability=0.1,mutation_probability=0.01" \
    --setting gamma_0.8 "gamma=0.8" \
    --setting specific_gamma_0.8 "wildcard_probability=0.1,mutation_probability=0.01,gamma=0.8"
python3 run_tuning.py --out results/tuning_hold
python3 run_tuning.py --memory --out results/tuning_memory
python3 run_tuning.py --memory --world worlds/open_arena.wbt --out results/tuning_arena

# First full open-arena and trap-arena runs, before checkpoint selection
python3 run_protocol.py --repeats 3 --train-world arena --eval-worlds arena \
    --xcs hold=2,goal_reward=100,collision_reward=-50 --out results/arena
python3 run_protocol.py --repeats 3 --train-world traps --eval-worlds traps \
    --xcs hold=2,goal_reward=100,collision_reward=-50 --out results/traps

# Our XCS against the PyPI xcs package on the 6- and 11-bit multiplexer
python3 tools/xcs_vs_pypi.py --out results/xcs_check
```

## Reproducing the tables and figures from the saved results

All training and evaluation logs used in the report are in `results/`. These commands regenerate the evaluation tables, statistical comparisons and plots from the saved episode logs without retraining. Webots is not needed; matplotlib is. Output goes to `reproduced/`, so the original results are not overwritten.

Maze experiments (Experiment 1):

```
python3 evaluate.py results/final/eval_maze_a --train results/final/train --out reproduced/maze_a
python3 evaluate.py results/final/eval_maze_b --train results/final/train --out reproduced/maze_b
```

Arena experiments (Experiments 2-4):

```
for exp in arena_selected arena_memory long_nomemory long_memory
do
    for env in arena traps
    do
        python3 evaluate.py results/$exp/eval_$env --train results/$exp/train --out reproduced/$exp/$env
    done
done
```

Each output folder has:

- `summary.csv`: numerical evaluation results
- `summary.md`: results table with 95% Wilson intervals and paired McNemar tests
- `outcomes.png`: goal, collision and timeout rates
- `behaviors.png`: behavior usage
- `goal_times.png`: time to reach the goal
- `learning_curve_*.png`: training learning curves

The report's two summary figures (training goal rate, and test goal rate of every variant):

```
python3 tools/report_figures.py --out reproduced/figures
```

What a trained population learned:

```
python3 tools/inspect_population.py results/long_nomemory/models/unseeded_r2_selected.json
```

## Trained models

Every trained population is in `results/<experiment>/models/`. Experiment 1 evaluated `<variant>_r<seed>.json`; Experiments 2–4 evaluated the checkpoint picked on validation episodes, `<variant>_r<seed>_selected.json` (which one was picked is in `validate/selected.csv`). To evaluate a saved model without training:

```
python3 run_experiments.py baseline xcs_eval --episodes 150 --seed 1000 --world worlds/trap_arena.wbt \
    --model results/long_nomemory/models/unseeded_r2_selected.json --out results/my_eval
```

## Seeds and parameters

| | Value |
|---|---|
| Training seeds | 0, 1, 2 (run r uses start/goal seed r and XCS seed r) |
| Test episodes | seed 1000: 50 per maze, 150 per arena, the same episodes for every controller |
| Validation episodes | seed 2000, 20 per checkpoint, a checkpoint every 50 training episodes |
| Condensation | last 50 training episodes (Experiments 2–4) |
| Decision step | 0.5 s. From Experiment 2 on, XCS holds a behavior until the state changes and at least 2 s have passed |
| Rewards | Goal +1000, collision −500, timeout 0, each step 100 × progress along the shortest path (m) − 1. From Experiment 2 on, training uses goal +100 and collision −50 |
| Episode time limit | 2 × shortest-path length / cruise speed, at least 30 s |
| XCS | N = 2000, β = 0.2, ε = 0.1 (training only), γ = 0.95, P# = 0.33, θGA = 25, χ = 0.8, μ = 0.04, ε0 = 10, α = 0.1, ν = 5, θdel = 20 |

## Recording a demo video

Plays one test episode and films it from above (trap-arena test episode 38, as in the videos above). Keep the Webots window uncovered while it records.

```
SUP_SKIP=37 SUP_RECORD=$PWD/videos/xcs.mp4 python3 run_experiments.py xcs_eval --episodes 1 --seed 1000 \
    --world worlds/trap_arena.wbt --out videos/runs --name xcs \
    --model results/long_nomemory/models/unseeded_r2_selected.json
```
