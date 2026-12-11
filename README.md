# LCS for Behavior Coordination in Robot Navigation

MSML642 group project: Aaryan Jadhav, Sai Malkireddy, Abhiram Metuku.

A TurtleBot3 in Webots has four behaviors (go to goal, avoid obstacle, follow left wall, follow right wall). An XCS learning classifier system learns which one to run from a 15-bit sensed state, and is compared with a hand-written Bug2-style controller that uses exact sensor readings.

## Demo

Trap arena (not seen in training), test episode 38, 2× speed. Left: hand-written baseline. Right: unseeded XCS after 600 training episodes.

[![Baseline vs XCS](videos/side_by_side.gif)](videos/side_by_side.mp4)

Videos: [side by side](videos/side_by_side.mp4) · [baseline](videos/baseline.mp4) · [XCS](videos/xcs_unseeded_600.mp4)

## Results

Goal % / collision %, pooled over 3 training runs.

| Controller | Maze A (trained) | Maze B (unseen) | Open arena (trained) | Trap arena (unseen) |
|---|---|---|---|---|
| Hand-written baseline | 46 / 0 | 48 / 0 | 84 / 0 | 82 / 0 |
| Seeded XCS, 300 episodes | 14 / 0 | 11 / 0 | 69 / 0 | 69 / 0 |
| Seeded XCS, 300 episodes + memory | | | 73 / <1 | 68 / 1 |
| Unseeded XCS, 300 episodes | 9 / 0 | 10 / 0 | 69 / 8 | 72 / 5 |
| Unseeded XCS, 300 episodes + memory | | | 71 / 5 | 76 / 5 |
| **Unseeded XCS, 600 episodes** | | | **82 / 5** | **80 / 2** |
| Unseeded XCS, 600 episodes + memory | | | 78 / 5 | 81 / 4 |

Graphs, episode logs and trained rule sets for each experiment are in `results/`:

| Experiment | Folder |
|---|---|
| 1. Mazes, proposal settings | `results/final` |
| 2. Arenas, held behaviors + smaller rewards + checkpoint selection | `results/arena_selected` |
| 3. Experiment 2 + memory bit | `results/arena_memory` |
| 4. 600 episodes, unseeded only | `results/long_nomemory`, `results/long_memory` |

## Running it

Needs Webots R2025a, Python 3 and matplotlib. Each command trains XCS on 3 seeds, evaluates it with the baseline on the same test episodes, and writes the graphs.

```
# Experiment 1: Maze A (train) and Maze B (unseen)
python3 run_protocol.py --repeats 3 --train-episodes 300 --eval-episodes 50 --out results/final

# Experiment 2
python3 run_protocol.py --repeats 3 --train-episodes 300 --eval-episodes 150 \
    --train-world arena --eval-worlds arena traps --checkpoint 50 --condense 50 \
    --xcs hold=2,goal_reward=100,collision_reward=-50 --out results/arena_selected

# Experiment 3
python3 run_protocol.py --repeats 3 --train-episodes 300 --eval-episodes 150 \
    --train-world arena --eval-worlds arena traps --checkpoint 50 --condense 50 \
    --xcs hold=2,goal_reward=100,collision_reward=-50,memory=1 --out results/arena_memory

# Experiment 4 (drop memory=1 for results/long_nomemory)
python3 run_protocol.py --repeats 3 --variants unseeded --train-episodes 600 --eval-episodes 150 \
    --train-world arena --eval-worlds arena traps --checkpoint 50 --condense 50 \
    --xcs hold=2,goal_reward=100,collision_reward=-50,memory=1 --out results/long_memory
```

Record a demo episode (trap-arena test episode 38):

```
SUP_SKIP=37 SUP_RECORD=$PWD/videos/xcs.mp4 python3 run_experiments.py xcs_eval --episodes 1 --seed 1000 \
    --world worlds/trap_arena.wbt --out videos/runs --name xcs \
    --model results/long_nomemory/models/unseeded_r2_selected.json
```

Tests (no Webots needed):

```
python3 -m unittest discover -s tests
```
