# Simulation and evaluation

Owner: Aaryan.

## Episode supervisor

`controllers/episode_supervisor/episode_supervisor.py` runs on a separate supervisor robot in each world. It can see and move everything, so it decides when every episode ends (goal, collision or timeout), resets the robot, and sends the robot the maze layout for the reward. Helpers that don't need Webots are in `supervisor_utils.py`.

World setup:
- The TurtleBot is `DEF TURTLEBOT` (required).
- The goal pad is `DEF GOAL` in both mazes. `navigation_arena.wbt` doesn't have one.
- The supervisor node is at the bottom of each world file. Its emitter is on channel 1 (robot receiver) and its receiver is on channel 2 (robot emitter), using the message format in [navigation.md](navigation.md).

## Ending episodes

Both worlds set `supervisor=1` on the robot, so the robot never ends an episode on its own. The supervisor checks every timestep, using the robot's true pose from Webots:

- **collision**: see [Collisions](#collisions)
- **goal**: robot centre within 0.15 m of the goal (the proposal's radius)
- **timeout**: the episode's timeout has passed since the reset

It sends `{"type": "reward", "done": true, "outcome": ...}`. The robot gives the matching reward from `reward.py`, logs the episode and sends `episode_end`, and the supervisor then resets for the next one. Nothing is checked in the first 0.1 s after a reset.

The supervisor uses the goal and timeout it put in the last `reset`. When it didn't set one (the first episode, or a world with no goal pad like `navigation_arena.wbt`), it uses the goal and timeout the robot reports in its `episode_start` message, which come from the robot's own `goal` and `timeout` args.

When `episodes=N` is set, the supervisor prints a summary when it stops, e.g. `[sup] done after 5 episodes: 3 goal, 0 collision, 2 timeout`.

## Resets

When the robot sends `episode_end`, the supervisor puts the robot back at its start pose (the pose it had when the world loaded), resets its physics, and sends `{"type": "reset", "goal": [x, y]}` so the controller starts a new episode. `reset_episode(start, yaw, goal)` can also place the robot and goal pad somewhere else, which the start/goal generator will use.

Set `episodes=N` in the supervisor's `controllerArgs` (or `SUP_EPISODES=N`) to pause after N episodes. The default `0` keeps going.

Quick headless run of 3 short episodes:
```
NAV_TIMEOUT=30 SUP_EPISODES=3 webots --batch --mode=fast --no-rendering --stdout --stderr worlds/maze_01.wbt
```

## Random start/goal pairs

With `starts=random` (or `SUP_STARTS=random`) the supervisor gives every episode a new start pose and goal instead of the world's own. `start_goal.py` does the work:

- It reads the `RectangleArena` and every `SolidBox` except the goal pad from the world, so it follows any maze edit automatically.
- It builds a 5 cm grid of cells the robot fits in (11 cm robot radius from walls and boxes) and groups the cells into connected regions.
- A pair is only used if both ends are at least 0.30 m from any obstacle, at least `min_distance` apart (default 2 m), and in the same region, so the goal is always reachable.
- The start heading is random.
- Each episode's timeout comes from the shortest driving path through the grid: `timeout_factor` x path / cruise speed (0.18 m/s), and at least `min_timeout`. It goes to the robot in the `reset` message, so far goals get more time and near ones less.
- The same `seed` always gives the same sequence of pairs, so the baseline and XCS can be run on identical episodes.
- With `blocks=random` (or `SUP_BLOCKS=random`) the loose blocks also move before every episode. Walls stay put. A `SolidBox` 0.25 m tall or less counts as a block, anything taller is a wall. Each block gets a random spot and heading at least 0.5 m from the arena edge, the walls and the other blocks, so it can't cut off part of the maze. The supervisor then rebuilds the grid, samples the pair from it, and sends the robot the new map. Blocks follow their own seeded sequence, so the same `seed` also gives the same layouts.

The supervisor resets the robot once before the first episode so episode 1 also uses a sampled pair. The robot controller doesn't log or count an episode that a reset cuts short.

```
SUP_STARTS=random SUP_SEED=1 SUP_EPISODES=5 webots --batch --mode=fast --no-rendering --stdout --stderr worlds/maze_01.wbt
```

| Arg | Default | |
|---|---|---|
| `episodes` | `0` | pause after this many episodes (0 = never) |
| `starts` | `world` | `world` or `random` |
| `seed` | `0` | seed for random pairs and block layouts |
| `min_distance` | `2.0` | minimum start-goal distance (m) |
| `timeout_factor` | `2.0` | episode timeout = factor x shortest path / cruise speed |
| `min_timeout` | `30` | shortest timeout an episode gets (s) |
| `quit` | `0` | `1` = close Webots after the last episode instead of pausing |
| `blocks` | `fixed` | `random` = move the loose blocks every episode (needs `starts=random`) |

## Collisions

The supervisor tracks the robot's contact points (including its wheels and LiDAR) every timestep. A contact more than 5 mm above the floor means the robot touched a wall or box, so it ends the episode as a collision. Contacts in the first 0.1 s after a reset are ignored, so the old pose can't trigger one.

Both worlds set `collision=supervisor` on the robot, which turns off the controller's LiDAR guess (a reading under 0.13 m). The LiDAR can't see anything closer than 0.12 m, so the guess both missed real contacts and flagged close passes: in one test it ended an episode as a collision with no contact at all, and the same episode reached the goal once the supervisor decided.

The goal pad is now 0.3 x 0.3 m (the size of the 0.15 m goal radius), 5 mm tall, and has no bounding object. Before, it was a solid 1 m box 5 cm tall that the robot couldn't climb, so it stopped at the edge about 0.55 m from the goal and could never finish an episode.

## Mazes

| World | Use | Layout |
|---|---|---|
| `maze_01.wbt` (Maze A) | training, and evaluation on new start/goal pairs | serpentine: one long vertical wall and four horizontal walls, 8 small boxes |
| `maze_02.wbt` (Maze B) | evaluation only, never trained on | two long vertical walls dividing the arena into three corridors, 6 shorter walls making dead ends and pockets, 8 blocks |

Both are 8 x 8 m with the same wall height, robot and supervisor setup. On 200 random block layouts and start/goal pairs the shortest path is on average 2.3x the straight-line distance in Maze A and 1.7x in Maze B, so Maze B is a new layout but an easier one. Keep that in mind when comparing results between them.

## Batch runs

`run_experiments.py` runs whole batches of episodes headless and fast, one Webots run per mode, all on the same seeded block layouts and start/goal pairs:

```
python3 run_experiments.py xcs_train --episodes 300 --seed 0 --out results/train
python3 run_experiments.py baseline xcs_eval --episodes 50 --out results/eval
```

- Each mode writes `<out>/<mode>.csv` (one row per episode, the controller's log format) and `<out>/<mode>.log` (everything Webots printed), then prints success, collision and timeout rates, mean reward and mean time to goal.
- Seeds 1000 and up are the evaluation set (the default seed is 1000). Train on seeds below 1000 so XCS is never evaluated on pairs it trained on.
- `xcs_train` won't touch an existing `--model` unless you pass `--resume`, so a fresh training run can't accidentally continue an old one. `xcs_eval` needs a trained model.
- It won't overwrite CSVs in `--out` unless you pass `--overwrite`.
- `--world worlds/maze_02.wbt` runs on Maze B instead of Maze A.
- The blocks move every episode (`SUP_BLOCKS=random`). `--fixed-blocks` leaves them where the world puts them.
- `--gui` runs it in real time with the 3D view, for watching a batch.
- Webots is found at `/Applications/Webots.app` on a Mac, on `PATH`, or from `WEBOTS=/path/to/webots`. Any other `NAV_` / `SUP_` variable you set (e.g. `SUP_MIN_DISTANCE=3`) is passed through.

`--name` names the CSV and log after something other than the mode (`--name seeded_r0` writes `seeded_r0.csv`), and `--xcs-seed` sets XCS's own random seed. `--xcs gamma=0.8,wildcard_probability=0.1` changes XCS settings for a new population (any `XCS(...)` argument, plus `hold`, `goal_reward` and `collision_reward`, see below). The settings are saved with the population, so evaluating or resuming it uses them too.

`run_protocol.py` runs the whole experiment with those:

1. Trains unseeded and seeded XCS on Maze A once per training seed. Repeat r uses start/goal seed r and XCS seed r, and is saved as `<out>/models/<variant>_r<r>.json`.
2. Evaluates the baseline and every trained population on seed 1000 in Maze A and Maze B.
3. Runs `evaluate.py` on each maze into `<out>/report_maze_a/` and `<out>/report_maze_b/`.

With `--repeats 3`, 300 training episodes and 50 evaluation episodes that's 6 training runs and 14 evaluation runs. Runs that already finished are skipped, and an unfinished one starts over, so it can be stopped and started again. `--dry-run` prints the runs without starting them.

`run_protocol.py --xcs ...` trains every population with those settings.

### Choosing XCS settings

A 50-episode run ended with the all-# rule (it matches every state) holding about a quarter of each population and leading every action. XCS predicted nearly the same value for every behavior in every state, so in evaluation seeded XCS followed the right wall the whole time and unseeded XCS never chose GO_TO_GOAL.

`tools/inspect_population.py <model.json>` shows this directly. It asks the population what it would do in 7 situations with an obvious answer (open with the goal ahead, wall close ahead, following a wall with the goal now open, stuck, ...), and reports how many choices are sensible, how many different behaviors it picks, and how much of it is the all-# rule. The 19 seed rules on their own get 7/7 with 4 behaviors. The 50-episode populations got 3/7 (one behavior) and 2/7.

`run_tuning.py` compares settings on short runs: for each one it trains unseeded and seeded XCS for 100 episodes on Maze A, evaluates them and the baseline on the same 20 episodes, inspects each population, and writes `<out>/summary.md`. `--setting NAME "name=value,..."` tries others, `--jobs` sets how many Webots runs go at once (default 2), and finished runs are skipped. It takes about an hour with the defaults.

Changing XCS's own parameters didn't fix it (fewer `#` in new rules, less mutation, `gamma=0.8`; see the report's Results). The cause is the task setup: a 0.5 s decision barely changes what happens next, and the +1000 goal reward makes the value XCS learns very noisy. So the default settings now tried change how XCS is trained (`decisions.py`):

- `hold=S` keeps the chosen behavior until the sensed state changes and at least S seconds have passed. A front sector becoming near ends the hold early. XCS learns once per held behavior, from its steps' rewards discounted step by step, and γ^steps on the next state's value. `hold=0` (the default) decides every 0.5 s as before. The baseline always decides every 0.5 s.
- `goal_reward` and `collision_reward` replace the +1000 and −500 during training only. Evaluation logs the proposal's rewards, so total reward stays comparable with the baseline.

The four settings tried are `hold=2`, smaller rewards (`goal_reward=100,collision_reward=-50`), both, and both with more specific new rules.

Holding fixed the all-# takeover, but most populations still followed one wall everywhere. The 15-bit state can't tell whether leaving a wall is progress: "following a wall, goal ahead and open" looks the same at a dead end as past the obstacle. The baseline knows the difference from memory (Bug2: leave once closer to the goal than where following started). So:

- `memory=1` adds that fact as a 16th state bit: 1 while following a wall once the goal is at least 0.1 m closer than when following started. It uses the robot's own goal distance, not the map. With `--seeded`, the three "leave the wall" seed rules require the bit, as the baseline's rule does. The bit changing also ends a hold. `tools/inspect_population.py` adds two situations for 16-bit populations (following a wall with the goal open but not yet closer: keep following).
- `worlds/open_arena.wbt` is Maze A's arena with no inner walls and 18 blocks (8 small, 6 × 1.0 m, 4 × 1.6 m) that move every episode. It is closer to the proposal's "random obstacles". The baseline reaches the goal in 75% of 20 episodes there, using go to goal 45% of the time.

`worlds/trap_arena.wbt` sits between the open arena and the mazes: the same arena with 2 U-shaped and 2 L-shaped obstacles (arms 0.9–1.2 m) and 12 blocks (8 small, 4 × 1.0 m). A U is 0.9 m wide inside, so the robot can drive in and has to back out of it, the dead-end case the open arena lacks. SolidBoxes named `<shape> part(<n>)` move together as one rigid shape; all other blocks move alone, so Maze A, Maze B and the open arena get exactly the same layouts as before. The baseline reaches the goal in 70% of 20 episodes (seed 1000).

In the open arena (300 training episodes, 50 evaluation episodes), 3 of 6 populations matched or beat the baseline (84%, 78% and 62% against 72%), but 2 ended on "always go to goal" and reached the goal in only 16%, although both had reached it in 56–60% of their training episodes. Which population training ends on is luck, so the protocol can now keep the best one instead (`checkpoints.py`):

- `--checkpoint N` saves each population every N training episodes. Every copy runs `--validation-episodes` (default 20) episodes in the training world on seed 2000, which neither training nor evaluation uses, and the copy with the most goals (then fewest collisions, then the latest) is evaluated. `<out>/validate/selected.csv` lists which copy each run kept.
- `--condense C` makes the last C training episodes condensation (Wilson 1998): the GA keeps copying the fittest rules but without crossover or mutation, so the population stops drifting before training ends.

`results/arena_memory` repeats that run with `memory=1`, on the same evaluation episodes (its `baseline.csv` files are copied from `results/arena_selected`). The memory bit made the training seeds agree more but didn't raise the mean: 72% of goals in the arena (67–77% across seeds) against 69% (57–80%) without it, and 72% (61–81%) against 70% (55–81%) in the trap arena. It helped the weakest population (seeded_r0, 59% → 75%, McNemar p = 0.004) and hurt the best (seeded_r2, 80% → 71%). No population beat the baseline (84% and 82%); the best tied it (77%, p = 0.14, and 81%, p = 1).

Unseeded XCS was still improving at episode 300 (seeded was flat), so `results/long_nomemory` and `results/long_memory` train only unseeded XCS (`--variants unseeded`) for 600 episodes, on the same evaluation episodes (`baseline.csv` copied from `results/arena_selected`). Training goals climbed until about episode 400 and then held at 70–88% per 50 episodes. Without memory, the arena mean rose from 69% (57–75%) to 82% (80–86%) and the trap arena from 72% (62–77%) to 80% (77–85%). With memory, 71% (67–77%) to 78% (75–84%) and 76% (72–81%) to 81% (75–84%). 5 of the 12 seed-and-world pairs improved significantly (McNemar p < 0.05) and one dropped slightly (memory r2 in the arena, 77% → 75%). After 600 episodes no population is significantly worse than the baseline (smallest p = 0.06), but XCS still collides in 2–5% of episodes against 0%, and memory no longer helps.

```
caffeinate -i python3 run_protocol.py --repeats 3 --train-episodes 300 --eval-episodes 150 \
    --train-world arena --eval-worlds arena traps --checkpoint 50 --condense 50 \
    --xcs hold=2,goal_reward=100,collision_reward=-50 --out results/arena_selected
caffeinate -i python3 run_protocol.py --repeats 3 --train-episodes 300 --eval-episodes 150 \
    --train-world arena --eval-worlds arena traps --checkpoint 50 --condense 50 \
    --xcs hold=2,goal_reward=100,collision_reward=-50,memory=1 --out results/arena_memory
caffeinate -i python3 run_protocol.py --repeats 3 --variants unseeded --train-episodes 600 --eval-episodes 150 \
    --train-world arena --eval-worlds arena traps --checkpoint 50 --condense 50 \
    --xcs hold=2,goal_reward=100,collision_reward=-50 --out results/long_nomemory
caffeinate -i python3 run_protocol.py --repeats 3 --variants unseeded --train-episodes 600 --eval-episodes 150 \
    --train-world arena --eval-worlds arena traps --checkpoint 50 --condense 50 \
    --xcs hold=2,goal_reward=100,collision_reward=-50,memory=1 --out results/long_memory
caffeinate -i python3 run_tuning.py --memory --world worlds/open_arena.wbt --out results/tuning_arena
caffeinate -i python3 run_tuning.py --memory --out results/tuning_memory
```

`evaluate.py` labels each run by its file name, and averages runs named `<name>_r<N>` into a mean ± std over training seeds. `--train` takes several training CSVs or a folder and draws a learning curve for each.

The same seed gives exactly the same results run to run (checked by running the baseline twice and comparing the CSVs). Each episode does depend a little on the ones before it, because the LiDAR turret and wheel joints keep their state across resets, so compare modes over the same number of episodes from the same seed.

## Evaluation

`evaluate.py` turns the runner's CSVs into numbers and graphs for the report:

```
python3 evaluate.py results/eval --train results/train/xcs_train.csv --out results/report
```

It takes CSV files or folders of them, one mode per file, and gives for each mode:

- goal, collision and timeout rates with a 95% Wilson interval (it stays sensible at 0% and 100%, unlike the usual normal one)
- mean ± std of total reward and behavior switches, and of time and path length for episodes that reached the goal
- how often each behavior was chosen

It also compares every pair of modes on the episodes they share (same episode number and goal, so the same seed): how many both solved, only one solved, or neither, with an exact McNemar test on success. Pairing like this is a lot more sensitive than comparing two rates, because both controllers face exactly the same episodes.

It writes to `--out`:

| File | |
|---|---|
| `summary.md` | the table and the comparisons, ready to paste into the report |
| `summary.csv` | the same numbers as plain values |
| `outcomes.png` | outcome rates per mode, with the CI on the goal rate |
| `behaviors.png` | share of decisions per behavior per mode |
| `goal_times.png` | time to goal for successful episodes |
| `learning_curve.png` | rolling goal and collision rate and reward over training (`--train`, window `--window`, default 20) |

The graphs need matplotlib (`pip install matplotlib`). `--no-plots` skips them.

## Demo videos

The supervisor can replay one test episode on its own and film it from above, leaving a trail of dots behind the robot. `SUP_SKIP=N` draws and throws away the first N random episodes, so `--episodes 1` then runs episode N+1 of that seed, and `SUP_RECORD` names the movie file. With `SUP_RECORD` set the runner keeps rendering on (fast mode), and the movie runs on simulated time. Trap-arena test episode 38, used in the presentation:

```
SUP_SKIP=37 SUP_RECORD=$PWD/demo/baseline.mp4 python3 run_experiments.py baseline --episodes 1 --seed 1000 \
    --world worlds/trap_arena.wbt --out demo/runs
SUP_SKIP=37 SUP_RECORD=$PWD/demo/xcs.mp4 python3 run_experiments.py xcs_eval --episodes 1 --seed 1000 \
    --world worlds/trap_arena.wbt --out demo/runs --name xcs --model results/long_nomemory/models/unseeded_r2_selected.json
```

The baseline replays its logged episode almost exactly (goal in 57.5 s against 57.54 s on episode 90). XCS reaches the same outcome but can take a slightly different path (69.3 s against 64.6 s on episode 38), because its random tie-breaks no longer follow 37 earlier episodes. Keep the Webots window uncovered and don't click in it while it records: macOS stops drawing a covered window, which leaves black frames, and a click selects an object and films its move handles.

## Reward

`reward.py` is the one reward function for XCS training. The baseline gets scored with it too, so `total_reward` in the logs is comparable between them. Per 0.5 s decision:

| Event | Reward |
|---|---|
| Goal | +1000 |
| Collision | −500 |
| Timeout | 0 |
| Otherwise | 100 x (progress toward the goal in m) − 1 |

These are the proposal's values. The proposal doesn't size the progress term; 100 per metre is up to about 9 per decision at cruise speed.

Progress is measured along the shortest path through the maze, not in a straight line. With straight-line progress, driving into a wall that's between the robot and the goal scores well and following the wall around it scores badly, which is the opposite of what XCS needs to learn. Path progress rewards the detour.

How it works:
- At startup, and again whenever the blocks move, the supervisor sends `{"type": "map", ...}` with the arena and boxes. The robot builds the same 5 cm grid as the start/goal sampler.
- At each new goal the robot fills a distance field (shortest path from every cell to the goal, about 0.05 s). A lookup takes the best nearby cell plus the straight bit to it, so the distance changes smoothly instead of in 5 cm steps.
- Progress is capped at 0.2 m per decision so a bad reading can't give a huge reward. The robot can only drive about 0.09 m in 0.5 s.
- `progress=straight` on the robot uses straight-line distance instead, and so does a world with no map. This is useful for comparing the two in the report.

The progress term is potential-based shaping (the potential is the negative path distance), so it shouldn't change which policy is best, only how fast XCS finds it. Strictly, that guarantee needs the next state's potential discounted by gamma (0.95). We don't discount it, which works out the same as an extra per-step cost of 100 x (1 − gamma) x the remaining path distance, so being far from the goal costs a bit more.

Don't commit the `hidden ...` lines Webots adds to the TurtleBot when you save a world. They store the physics state of the robot's parts by index, and adding the LiDAR shifted those indexes, so the saved state ended up on the IMU and its heading was wrong.

Tests run without Webots:
```
python3 -m unittest discover -s tests
```
