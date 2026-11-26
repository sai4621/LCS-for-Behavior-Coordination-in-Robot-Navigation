# Report draft: simulation, reward and evaluation

Aaryan's sections of the Phase 2 report. Results are left until the full training run and the final evaluation are done.

## Simulation environment

All experiments run in Webots R2025a with a TurtleBot3 Burger. The robot has an LDS-01 LiDAR, a GPS and an inertial unit. The GPS and IMU give the goal distance and bearing, and the LiDAR gives the five obstacle sectors used in the state. The simulation runs at the default 32 ms timestep. The controller picks a behavior every 0.5 s and runs it at every timestep in between.

Training and evaluation use Maze A (`worlds/maze_01.wbt`). It's an 8 × 8 m arena with 0.4 m walls and 13 box obstacles forming corridors, dead ends and free-standing blocks, so the robot has to choose between heading straight for the goal and following a wall around something. The goal is a flat 0.5 × 0.5 m pad with no collision geometry, so the robot can drive onto it.

## Episode management

Episodes are run by a separate supervisor controller that has full access to the simulation. Moving this out of the robot's controller means the outcome of an episode is decided from ground truth, and it keeps the robot's controller the same for the baseline and for XCS. The two controllers talk over an emitter/receiver pair with JSON messages.

At every timestep the supervisor checks, from the robot's true pose in the simulator:

- **Collision:** any contact point between the robot and the world more than 5 mm above the floor. This catches the robot touching a wall or box anywhere on its body, while ignoring the wheels and caster on the floor.
- **Goal:** the robot's centre is within 0.25 m of the goal.
- **Timeout:** the episode's time limit has passed.

It then tells the robot the episode is over and what the outcome was. The robot applies the final reward, makes its last XCS update, writes a row to its episode log, and replies. The supervisor then moves the robot to the next start pose, places the goal, resets the robot's physics, and starts the next episode. Checks are skipped for the first 0.1 s after a reset so contacts from the old pose can't end the new episode.

### Problems found while building it

Three problems came up while getting this running, and each one would have quietly ruined the results:

1. **The goal couldn't be reached.** The original goal pad was a solid 1 × 1 m box, 5 cm tall. The TurtleBot can't climb 5 cm, so it stopped at the pad's edge about 0.55 m from the centre, outside the goal radius. No episode could ever succeed. Logging the supervisor's contact points showed the robot touching the pad's edge exactly. The pad is now flat (5 mm) and non-colliding.
2. **The LiDAR collision check was unreliable.** The first collision check ended an episode when any LiDAR reading was under 0.13 m. The LDS-01 can't see closer than 0.12 m, so it missed real contacts and also fired on close passes. In one test it called a collision when nothing was touching, and the same episode reached the goal once the supervisor's contact check was used instead.
3. **The saved world corrupted the IMU.** Webots saves the physics state of a robot's parts by index in the world file. Adding the LiDAR shifted those indexes, so a saved state landed on the IMU and the robot's heading came out wrong by a factor of about 2.5. It showed up as impossible path lengths (75 m in 120 s) and was confirmed by comparing the IMU heading with the supervisor's true pose. The saved state was removed from the world files.

## Start and goal positions

Training on one fixed start and goal would let XCS memorise a single route. Instead, every episode gets a new start pose and goal, sampled so the goal is always reachable:

1. The supervisor reads the arena and every obstacle from the world, so any edit to the maze is picked up automatically.
2. It builds a 5 cm occupancy grid. A cell is free if the robot, with a 0.11 m radius, fits there without touching a wall or box. Free cells are grouped into connected regions.
3. A start and goal are drawn from cells at least 0.30 m from any obstacle, at least 2 m apart, and in the same region. The start heading is uniformly random.

Each episode's time limit scales with how far the robot actually has to drive. The shortest path through the grid is found with Dijkstra's algorithm (8-connected, no cutting corners), and the timeout is

$$T = \max\left(30\ \text{s},\ 2 \times \frac{L_\text{path}}{0.18\ \text{m/s}}\right)$$

where 0.18 m/s is the robot's cruise speed. A distant goal behind several walls gets more time than a nearby one in open space, so a timeout means the same thing across episodes.

The sampler is seeded, so the same seed always gives the same sequence of episodes. This is what lets the baseline and XCS be compared on identical episodes.

## Reward

The baseline and XCS are both scored with the same reward function (`reward.py`), so total reward is comparable between them. It's used for learning only by XCS. Rewards are given per 0.5 s decision:

| Event | Reward |
|---|---|
| Goal reached | +100 |
| Collision | −100 |
| Timeout | −20 |
| Every other decision | 10 × (progress toward the goal, m) − 0.1 |
| Stuck (less than 5 cm of progress in 5 s) | −1 extra |

The terminal rewards make reaching the goal and avoiding collisions the main objective. The −0.1 per decision rewards getting there sooner. A timeout is punished less than a collision, so exploring safely is better than crashing.

**Progress along the shortest path.** The obvious progress measure is the change in straight-line distance to the goal. In a maze that measure is misleading. When a wall is between the robot and the goal, driving into the wall reduces the straight-line distance and gets rewarded, while following the wall around it increases the distance and gets punished. That is the opposite of what XCS needs to learn, and it hits exactly the situations where the wall-following behaviors matter.

So progress is measured as the change in **path distance**: the length of the shortest collision-free path from the robot to the goal. At startup the supervisor sends the robot the maze layout. Whenever the goal changes, the robot computes the path distance from every grid cell to the goal in one Dijkstra pass, about 0.05 s. During the episode, the robot's path distance is the smallest value over nearby cells plus the straight-line distance to that cell, so it changes smoothly instead of in 5 cm steps. Progress is capped at 0.2 m per decision (the robot can only drive about 0.09 m in 0.5 s), so a bad reading can't produce a huge reward. A unit test confirms that in the wall case above, straight-line progress gives a positive reward and path progress gives a negative one.

The map is used **only to compute the reward**. The robot's state, and so XCS's decisions, still come only from its own sensors. Only the training signal uses privileged information.

**Shaping.** The progress term is a form of potential-based reward shaping, with potential Φ(s) = −d_path(s). Shaping of the form γΦ(s′) − Φ(s) is known not to change which policy is optimal (Ng, Harada and Russell, 1999). We don't discount the next state's potential. Compared with exact potential-based shaping, that adds a per-step cost of 10 × (1 − γ) × d_path, which with γ = 0.95 is 0.5 per metre of remaining path. The effect is a mild extra push toward the goal; strictly, the guarantee no longer holds exactly. A straight-line version (`progress=straight`) is kept so the two can be compared.

## Experimental setup

Experiments run headless through `run_experiments.py`. Webots runs in fast mode with no rendering, at roughly 15–20× real time on a laptop. Each mode is a separate Webots run, and Webots closes itself after the last episode.

- **Training.** XCS trains in `xcs_train` mode for N episodes on start/goal seeds below 1000. The population is saved after every episode.
- **Evaluation.** The baseline and the trained XCS (`xcs_eval`, no exploration and no learning) each run the same N evaluation episodes from seed 1000. XCS never trained on these start/goal pairs.
- **Reproducibility.** Running the same mode twice from the same seed gives identical episode logs.

### Metrics and statistics

`evaluate.py` computes these for each controller:

- Goal, collision and timeout rates, each with a 95% Wilson score interval. The Wilson interval stays sensible near 0% and 100%, where the usual normal approximation fails, and early results are close to those extremes.
- Mean ± standard deviation of total reward and of the number of behavior switches per episode.
- Time to goal and path length, for successful episodes only.
- The share of decisions spent in each behavior.

Both controllers face exactly the same episodes, so they are compared episode by episode rather than by their overall rates. Each episode falls into one of four groups: both reached the goal, only the baseline did, only XCS did, or neither did. An exact McNemar test on the two "only one did" counts tests whether one controller succeeds more often. Pairing removes the variation between easy and hard episodes, so it detects a real difference with far fewer episodes than comparing two independent rates.

Graphs: outcome rates per controller, behavior usage, time to goal, and the XCS learning curve (rolling goal rate, collision rate and reward over training).

## Results

*To be written after the full training run and evaluation.*

```
python3 run_experiments.py xcs_train --episodes 300 --seed 0 --out results/train
python3 run_experiments.py baseline xcs_eval --episodes 50 --out results/eval
python3 evaluate.py results/eval --train results/train/xcs_train.csv --out results/report
```

## Limitations

- **Perceptual aliasing.** The XCS state is 15 bits: five distance sectors with four levels each, goal bearing in four directions, a stuck bit and the active behavior. Very different places in the maze can map to the same state. For example, a corridor heading toward the goal and a dead end facing it can look identical, while the right behavior is different. XCS can only learn one action per state, so this limits how well any learned policy can do, whatever the training time.
- **Episodes aren't fully independent.** A reset moves the robot and clears its physics, but the LiDAR turret and wheel joints keep some state, so each episode depends slightly on the ones before it. Results are still exactly reproducible for the same seed and number of episodes, which is why both controllers are always evaluated on the same sequence.
- **One environment.** Training and evaluation both use Maze A, with different start/goal pairs. This tests generalization to new routes but not to a new layout. A second maze would be needed to answer the "unseen environments" part of the research question.
- **Single training run.** Each result comes from one XCS training seed. Variation between training runs isn't measured unless several seeds are trained.
