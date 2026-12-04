# Report draft: simulation, reward and evaluation

Aaryan's sections of the Phase 2 report.

## Simulation environment

All experiments run in Webots R2025a with a TurtleBot3 Burger. The robot has an LDS-01 LiDAR, a GPS and an inertial unit. The GPS and IMU give the goal distance and bearing, and the LiDAR gives the five obstacle sectors used in the state. The simulation runs at the default 32 ms timestep. The controller picks a behavior every 0.5 s and runs it at every timestep in between.

XCS trains in Maze A (`worlds/maze_01.wbt`). It's an 8 × 8 m arena with 0.4 m walls and 13 box obstacles forming corridors, dead ends and free-standing blocks, so the robot has to choose between heading straight for the goal and following a wall around something. The goal is a flat 0.3 × 0.3 m pad with no collision geometry, so the robot can drive onto it.

Maze B (`worlds/maze_02.wbt`) is used only for evaluation, to test the learned rules on a layout they never saw. It's the same size, with the same robot, goal pad and supervisor. Two long walls split it into three corridors, six shorter walls make dead ends and pockets, and eight blocks stand in the open. Maze B is easier than Maze A: over 200 random layouts and start/goal pairs, the shortest path averages 1.7 times the straight-line distance in Maze B and 2.3 times in Maze A. So a controller doing worse in Maze B points to a real generalization problem, but doing better may only reflect the easier layout. The comparison between controllers within each maze is fair either way.

## Episode management

Episodes are run by a separate supervisor controller that has full access to the simulation. Moving this out of the robot's controller means the outcome of an episode is decided from ground truth, and it keeps the robot's controller the same for the baseline and for XCS. The two controllers talk over an emitter/receiver pair with JSON messages.

At every timestep the supervisor checks, from the robot's true pose in the simulator:

- **Collision:** any contact point between the robot and the world more than 5 mm above the floor. This catches the robot touching a wall or box anywhere on its body, while ignoring the wheels and caster on the floor.
- **Goal:** the robot's centre is within 0.15 m of the goal, as in the proposal. GO_TO_GOAL keeps driving until it's within 0.1 m, so it always gets inside that radius.
- **Timeout:** the episode's time limit has passed.

It then tells the robot the episode is over and what the outcome was. The robot applies the final reward, makes its last XCS update, writes a row to its episode log, and replies. The supervisor then moves the robot to the next start pose, places the goal, resets the robot's physics, and starts the next episode. Checks are skipped for the first 0.1 s after a reset so contacts from the old pose can't end the new episode.

### Problems found while building it

Three problems came up while getting this running, and each one would have quietly ruined the results:

1. **The goal couldn't be reached.** The original goal pad was a solid 1 × 1 m box, 5 cm tall. The TurtleBot can't climb 5 cm, so it stopped at the pad's edge about 0.55 m from the centre, outside the goal radius. No episode could ever succeed. Logging the supervisor's contact points showed the robot touching the pad's edge exactly. The pad is now flat (5 mm) and non-colliding.
2. **The LiDAR collision check was unreliable.** The first collision check ended an episode when any LiDAR reading was under 0.13 m. The LDS-01 can't see closer than 0.12 m, so it missed real contacts and also fired on close passes. In one test it called a collision when nothing was touching, and the same episode reached the goal once the supervisor's contact check was used instead.
3. **The saved world corrupted the IMU.** Webots saves the physics state of a robot's parts by index in the world file. Adding the LiDAR shifted those indexes, so a saved state landed on the IMU and the robot's heading came out wrong by a factor of about 2.5. It showed up as impossible path lengths (75 m in 120 s) and was confirmed by comparing the IMU heading with the supervisor's true pose. The saved state was removed from the world files.

## Random layouts, starts and goals

Training on one fixed start and goal would let XCS memorise a single route. Instead, every episode gets a new layout, start pose and goal, sampled so the goal is always reachable:

1. The supervisor reads the arena and every obstacle from the world, so any edit to the maze is picked up automatically. Walls stay where they are. The eight loose blocks (anything 0.25 m tall or less) move to new random spots and headings, each at least 0.5 m from the arena edge, the walls and the other blocks. The robot always fits around a block, so blocks never cut off part of the maze or leave a gap the robot can barely squeeze through.
2. It builds a 5 cm occupancy grid. A cell is free if the robot, with a 0.11 m radius, fits there without touching a wall or box. Free cells are grouped into connected regions.
3. A start and goal are drawn from cells at least 0.30 m from any obstacle, at least 2 m apart, and in the same region. The start heading is uniformly random.

Each episode's time limit scales with how far the robot actually has to drive. The shortest path through the grid is found with Dijkstra's algorithm (8-connected, no cutting corners), and the timeout is

$$T = \max\left(30\ \text{s},\ 2 \times \frac{L_\text{path}}{0.18\ \text{m/s}}\right)$$

where 0.18 m/s is the robot's cruise speed. A distant goal behind several walls gets more time than a nearby one in open space, so a timeout means the same thing across episodes.

The sampler is seeded, so the same seed always gives the same sequence of layouts and episodes. This is what lets the baseline and XCS be compared on identical episodes. After moving the blocks the supervisor sends the robot the new layout, so the path-distance reward below always matches the maze the robot is in.

## Reward

The baseline and XCS are both scored with the same reward function (`reward.py`), so total reward is comparable between them. It's used for learning only by XCS. Rewards are given per 0.5 s decision:

| Event | Reward |
|---|---|
| Goal reached | +1000 |
| Collision | −500 |
| Timeout | 0 (the episode just ends) |
| Every other decision | 100 × (progress toward the goal, m) − 1 |

These are the values from the proposal: +1000 for the goal, −500 for a collision, −1 per decision so the robot knows it's on a time crunch, and a smaller positive reward for distance gained. The proposal didn't size the progress term. 100 per metre gives up to about 9 per decision at cruise speed, more than the step cost but small next to the goal reward. Summed over an episode it comes to 100 × (starting path distance − final path distance), which can be as large as the goal reward itself, but it depends only on where the robot starts and ends, not on the route, so it doesn't favor one route over another. A loss of distance counts as negative progress. Rewarding only gains would let the robot earn reward by moving back and forth.

**Progress along the shortest path.** The obvious progress measure is the change in straight-line distance to the goal. In a maze that measure is misleading. When a wall is between the robot and the goal, driving into the wall reduces the straight-line distance and gets rewarded, while following the wall around it increases the distance and gets punished. That is the opposite of what XCS needs to learn, and it hits exactly the situations where the wall-following behaviors matter.

So progress is measured as the change in **path distance**: the length of the shortest collision-free path from the robot to the goal. At startup, and again whenever the blocks move, the supervisor sends the robot the maze layout. Whenever the goal changes, the robot computes the path distance from every grid cell to the goal in one Dijkstra pass, about 0.05 s. During the episode, the robot's path distance is the smallest value over nearby cells plus the straight-line distance to that cell, so it changes smoothly instead of in 5 cm steps. Progress is capped at 0.2 m per decision (the robot can only drive about 0.09 m in 0.5 s), so a bad reading can't produce a huge reward. A unit test confirms that in the wall case above, straight-line progress gives a positive reward and path progress gives a negative one.

The map is used **only to compute the reward**. The robot's state, and so XCS's decisions, still come only from its own sensors. Only the training signal uses privileged information.

**Shaping.** The progress term is a form of potential-based reward shaping, with potential Φ(s) = −d_path(s). Shaping of the form γΦ(s′) − Φ(s) is known not to change which policy is optimal (Ng, Harada and Russell, 1999). We don't discount the next state's potential. Compared with exact potential-based shaping, that adds a per-step cost of 100 × (1 − γ) × d_path, which with γ = 0.95 is 5 per metre of remaining path. The effect is a mild extra push toward the goal; strictly, the guarantee no longer holds exactly. A straight-line version (`progress=straight`) is kept so the two can be compared.

## Seeded XCS

The proposal compares XCS starting from nothing with XCS starting from our hand-written rules. For the seeded version, `seed_rules.py` writes the baseline's rules as 19 XCS classifiers in the 15-bit state:

1. Front sector near → AVOID_OBSTACLE.
2. Wall-following, and the goal direction is far or clear → GO_TO_GOAL.
3. Wall-following otherwise → keep following the same wall.
4. Goal direction near or medium, or stuck with something ahead → follow the wall on that side (either side if neither is near).
5. Otherwise → GO_TO_GOAL.

These only approximate the baseline. The baseline remembers where wall-following started and how long it has gone on, and compares left and right distances directly. The state has none of that. It also has no band finer than "under 0.35 m", while the baseline avoids at 0.21 m ahead and 0.15 m on the diagonals.

The rules overlap, so each rule's starting prediction is set by its priority (400 for avoidance down to 50 for the default, on the same scale as the +1000 goal reward), and the higher-priority behavior wins until learning changes it. XCS averages the predictions of overlapping rules that propose the *same* behavior, so those were written not to overlap. Seeded rules also start with full fitness, so the new rules XCS creates for unfamiliar states don't average their predictions away. Their experience starts at 5, so the first reward updates their predictions gradually instead of replacing them.

With no training at all, the seeded rules reached the goal in 1 of 6 Maze A episodes (the baseline also 1 of 6) and 3 of 6 Maze B episodes (baseline 5 of 6), but collided in 2 of 6 Maze A episodes where the baseline didn't. The missing 0.15 m diagonal check is the likely cause. That matters when reading the seeded results: XCS starts from a rough copy of the baseline, not the baseline itself.

## Experimental setup

Experiments run headless. Webots runs in fast mode with no rendering, at roughly 15–20× real time on a laptop. Each run is a separate Webots process, and Webots closes itself after the last episode. One command runs the whole experiment:

```
python3 run_protocol.py --repeats 3 --train-episodes 300 --eval-episodes 50 --out results/final
```

- **Controllers.** The hand-written baseline, unseeded XCS and seeded XCS. All three use the same behaviors, sensing, decision interval and time limits.
- **Training.** Each XCS variant trains three times in Maze A, on training seeds 0, 1 and 2. Training seed r sets both the start/goal sequence and XCS's own random seed, and all are below 1000. The population is saved after every episode.
- **Evaluation.** The baseline and every trained population (`xcs_eval`, no exploration and no learning) run the same 50 episodes from seed 1000 in Maze A and again in Maze B. XCS never trained on these layouts or start/goal pairs, or on Maze B's walls at all.
- **Reproducibility.** Running the same mode twice from the same seed gives identical episode logs.

### Metrics and statistics

`evaluate.py` computes these for each controller:

- Goal, collision and timeout rates, each with a 95% Wilson score interval. The Wilson interval stays sensible near 0% and 100%, where the usual normal approximation fails, and early results are close to those extremes.
- Mean ± standard deviation of total reward and of the number of behavior switches per episode.
- Time to goal and path length, for successful episodes only.
- The share of decisions spent in each behavior.
- For each XCS variant, the mean ± standard deviation of these rates over its three training seeds. This shows how much the result depends on the particular training run.

Both controllers face exactly the same episodes, so they are compared episode by episode rather than by their overall rates. Each episode falls into one of four groups: both reached the goal, only the baseline did, only XCS did, or neither did. An exact McNemar test on the two "only one did" counts tests whether one controller succeeds more often. Pairing removes the variation between easy and hard episodes, so it detects a real difference with far fewer episodes than comparing two independent rates.

Graphs: outcome rates per controller, behavior usage, time to goal, and a learning curve for each training run (rolling goal rate, collision rate and reward over training).

## Checking the XCS implementation

We wrote XCS ourselves, so `tools/xcs_vs_pypi.py` checks it against the PyPI `xcs` package on the boolean multiplexer, the standard XCS benchmark. Both get the same parameters and inputs and alternate explore and exploit trials as in Butz & Wilson. Subsumption is turned off in the package, since ours doesn't have it.

| Problem | Implementation | Trials | Final exploit accuracy | Rules at the end |
|---|---|---|---|---|
| 6-bit multiplexer | ours | 10,000 | 100.0% ± 0.0% | 105 |
| 6-bit multiplexer | PyPI `xcs` | 10,000 | 100.0% ± 0.1% | 109 |
| 11-bit multiplexer | ours | 30,000 | 100.0% ± 0.1% | 336 |
| 11-bit multiplexer | PyPI `xcs` | 30,000 | 100.0% ± 0.0% | 360 |

Mean ± standard deviation over 5 seeds. Accuracy is over the last 500 exploit trials.

Both solve both problems with about the same number of rules, and their learning curves stay close throughout (`results/xcs_check/learning_curves.png`). So our XCS learns like the reference implementation, and a poor result in the maze points to the task or the state encoding, not to a bug in XCS. Ours is also about twice as fast. Before the deletion fix, our first 300-episode maze run kept almost none of what it learned. That bug didn't show up in the unit tests, which is why the benchmark is worth having.

## Changes from the proposal

| | Proposal | What we did | Why |
|---|---|---|---|
| Time limit | 300 s fixed | max(30 s, 2 × shortest path / 0.18 m/s) | A fixed limit is generous for close goals and tight for far ones. Scaling by the real path keeps a timeout meaning the same thing in every episode. |
| Progress | Distance gained toward the goal | Distance gained along the shortest path, 100 per metre | Straight-line progress rewards driving into walls in a maze (see Reward). |
| Localization | Wheel odometry | GPS and inertial unit, no noise | The robot gets its exact pose, which the proposal also assumed ("the robot knows its own pose"). Odometry drifts with distance and would add the same noise to the goal bearing and stuck flag of every controller, which isn't what we're testing. GPS doesn't work indoors, so this is a simulation shortcut. |
| Map | No map | No map in the robot's decisions. The supervisor's map is used only to compute the reward. | Path-distance progress needs it. |
| Random layouts | Random obstacles | Two mazes with fixed walls. The eight blocks move to random spots every episode, with random start/goal pairs. | Fully random walls could produce mazes that are trivial or impossible. Fixed walls keep each maze's difficulty steady, and the blocks still give a new layout every episode. Maze B's walls are the unseen layout. Layouts come from the seed, so every controller faces the same ones. |
| XCS | NumPy | Pure Python | Fast enough: one decision takes about 2 ms with 2000 rules. |

## Results

These are the results of the full experiment with the proposal's design and the default XCS settings:

```
python3 run_protocol.py --repeats 3 --train-episodes 300 --eval-episodes 50 --out results/final
```

The full tables, paired tests and graphs are in `results/final/report_maze_a/` and `results/final/report_maze_b/`, and the trained populations in `results/final/models/`.

### Goal rates

Every controller ran the same 50 evaluation episodes (seed 1000) in each maze.

| Controller | Training seed | Maze A (trained) | Maze B (unseen) | Collisions | Behaviors used in evaluation |
|---|---|---|---|---|---|
| Baseline | – | **46%** [33%, 60%] | **48%** [35%, 61%] | 0% | Go to goal 13%, follow left 48%, follow right 39% |
| Seeded XCS | 0 | 14% [7%, 26%] | 14% [7%, 26%] | 0% | Follow right wall 100% |
| Seeded XCS | 1 | 14% [7%, 26%] | 14% [7%, 26%] | 0% | Follow right wall 100% |
| Seeded XCS | 2 | 14% [7%, 26%] | 4% [1%, 13%] | 0% | Follow left wall 100% |
| Unseeded XCS | 0 | 0% [0%, 7%] | 2% [0%, 10%] | 0% | Avoid obstacle 93%, follow right 7% |
| Unseeded XCS | 1 | 14% [7%, 26%] | 14% [7%, 26%] | 0% | Follow right wall 100% |
| Unseeded XCS | 2 | 14% [7%, 26%] | 14% [7%, 26%] | 0% | Follow right wall 100% |

Rates have a 95% Wilson interval; behaviors are the share of decisions in Maze A. Maze B is similar: the XCS populations use the same single behavior, and the baseline goes to goal 20%, follows left 50% and right 30%. Over the three training seeds, seeded XCS reached the goal in 14% ± 0% of Maze A episodes and 11% ± 6% of Maze B episodes, and unseeded XCS in 9% ± 8% and 10% ± 7%.

**XCS is clearly worse than the baseline.** In the paired comparison the baseline wins in all 12 cases (6 populations × 2 mazes), each with McNemar p < 0.001. For example, in Maze A against seeded XCS (seed 0), only the baseline reached the goal in 18 episodes and only XCS in 2.

**Seeding made no difference.** Four of the six populations (seeded 0 and 1, unseeded 1 and 2) end up following the right wall in every decision and reach the goal on exactly the same episodes. A 14% goal rate is simply what following one wall achieves, which is also why it doesn't change in the unseen maze.

**No collisions** in evaluation, for any controller. For XCS this comes from following walls, not from learning to avoid them.

### What XCS learned

`tools/inspect_population.py` checks what a population chooses in 7 situations with an obvious answer (for example, open space with the goal ahead should be go to goal). The seed rules alone choose sensibly in all 7.

| Population | Sensible choices | Different behaviors chosen | Copies that are the all-# rule | Average # per rule |
|---|---|---|---|---|
| Seeded, seeds 0–2 | 3, 3, 3 of 7 | 1 | 38%, 37%, 40% | 13.9 of 15 |
| Unseeded, seeds 0–2 | 2, 3, 3 of 7 | 2, 1, 1 | 46%, 46%, 50% | 13.9 of 15 |

The predictions XCS uses to choose barely depend on the situation. In seeded XCS (seed 0), follow right wall is predicted between 5.2 and 6.2 in all 7 situations, and every other behavior between 3.2 and 4.9. So XCS learned which behavior is best *on average* and uses it everywhere. It never learned *when* to switch, which is the whole task. The 3 "sensible" answers are just the situations where following the right wall happens to be acceptable. Training also erased the seed rules: the seeded populations went from 7 of 7 to 3 of 7.

More training didn't help. The goal rate during training was flat or falling in all six runs:

| Training run | Goal, episodes 1–100 | 101–200 | 201–300 |
|---|---|---|---|
| Seeded, seed 0 | 16% | 18% | 14% |
| Seeded, seed 1 | 13% | 10% | 8% |
| Seeded, seed 2 | 18% | 9% | 13% |
| Unseeded, seed 0 | 17% | 18% | 15% |
| Unseeded, seed 1 | 12% | 13% | 10% |
| Unseeded, seed 2 | 16% | 15% | 10% |

The share of the population held by the all-# rule also grew with training: about 25% after 50 episodes in an earlier short run, 33–37% after 100, and 37–50% after 300.

### Tuning XCS didn't fix it

Before the full run, `run_tuning.py` tried four XCS settings, each trained for 100 episodes in Maze A and evaluated on 20 Maze A episodes. The baseline reached the goal in 30% of those 20.

| Setting | XCS | Evaluation goal | Collisions | Switches per episode | Sensible choices | Behaviors chosen | All-# share |
|---|---|---|---|---|---|---|---|
| Default | unseeded | 5% | 0% | 190 | 2/7 | 3 | 37% |
| Default | seeded | 20% | 0% | 1 | 3/7 | 1 | 33% |
| More specific rules¹ | unseeded | 20% | 0% | 162 | 1/7 | 1 | 0% |
| More specific rules¹ | seeded | 20% | 0% | 3 | 3/7 | 1 | 64% |
| γ = 0.8 | unseeded | 15% | 15% | 0 | 3/7 | 1 | 27% |
| γ = 0.8 | seeded | 15% | 15% | 0.6 | 2/7 | 2 | 24% |
| Both | unseeded | 25% | 0% | 141 | 1/7 | 2 | 0% |
| Both | seeded | 15% | 15% | 0 | 3/7 | 1 | 40% |

¹ Wildcard probability 0.1 (default 0.33) and mutation probability 0.01 (default 0.04), so new rules start more specific. Full results in `results/tuning/summary.md`.

No setting kept more than 3 of 7 sensible choices. γ = 0.8 collapsed to always go to goal, with 15% collisions. Without the all-# rule, unseeded XCS switched behavior on almost every decision, which is no better. The best goal rate (25%) is within the noise of 20 episodes and comes from a population that chooses sensibly in only 1 of 7 situations.

### Why it fails

The problem is in how the task is set up for learning, not in XCS's settings:

1. **One decision barely matters.** The controller decides every 0.5 s, and in 0.5 s the robot moves about 9 cm. Whichever behavior it picks, it ends up in almost the same place, so the true values of the four behaviors in a given state differ by only a few points.
2. **The value XCS learns from is very noisy.** An episode ends with +1000 at the goal or 0 at a timeout, and which one happens depends on the layout and on hundreds of later decisions, not on this one. The error of every rule stays far above the accuracy threshold ε0 = 10.
3. **XCS then prefers general rules.** When specific rules are no more accurate than general ones, fitness is shared by numerosity, and general rules take part in more action sets and reproduce more often. The all-# rule for each behavior takes over, and its prediction is just that behavior's average value over every state.

Raising ε0 wouldn't help: more rules would count as accurate, and numerosity would again decide. Scaling every reward down by the same factor is equivalent to raising ε0. The sensed state isn't the problem either: it changes on average every 1.6 decisions, so consecutive decisions do see different states.

A fix that targets the first two causes is being tested: keep a behavior running until the sensed state changes (or for a minimum time) instead of re-deciding every 0.5 s, and shrink the goal and collision rewards relative to the progress reward. Its results will be added here.

## Limitations

- **Perceptual aliasing.** The XCS state is 15 bits: five distance sectors with four levels each, goal bearing in four directions, a stuck bit and the active behavior. Very different places in the maze can map to the same state. For example, a corridor heading toward the goal and a dead end facing it can look identical, while the right behavior is different. XCS can only learn one action per state, so this limits how well any learned policy can do, whatever the training time.
- **Episodes aren't fully independent.** A reset moves the robot and clears its physics, but the LiDAR turret and wheel joints keep some state, so each episode depends slightly on the ones before it. Results are still exactly reproducible for the same seed and number of episodes, which is why both controllers are always evaluated on the same sequence.
- **One unseen wall layout, and an easier one.** The blocks change every episode, but generalization to new walls is tested on a single new maze, Maze B, which is easier than Maze A (see Simulation environment).
- **Three training seeds.** Each XCS variant is trained three times, enough to see whether results hold across runs but not to measure the spread precisely.
- **Seeded rules are approximate.** The seeded rules are a rough copy of the baseline (see Seeded XCS), so "seeded vs unseeded" measures the value of *these* starting rules, not of the baseline's full logic.
