# Simulation and evaluation

Owner: Aaryan.

## Episode supervisor

`controllers/episode_supervisor/episode_supervisor.py` runs on a separate supervisor robot in each world. It can see and move everything, so it will handle resets, collisions, rewards and ending episodes. Right now it finds the robot and goal pad, listens to the robot's messages, and resets the robot after each episode. Helpers that don't need Webots are in `supervisor_utils.py`.

World setup:
- The TurtleBot is `DEF TURTLEBOT` (required).
- The Maze A goal pad is `DEF GOAL`. `navigation_arena.wbt` doesn't have one.
- The supervisor node is at the bottom of each world file. Its emitter is on channel 1 (robot receiver) and its receiver is on channel 2 (robot emitter), using the message format in [navigation.md](navigation.md).

The robot still ends its own episodes (`supervisor=0`) until the supervisor sends `done`.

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

The supervisor resets the robot once before the first episode so episode 1 also uses a sampled pair. The robot controller doesn't log or count an episode that a reset cuts short.

```
SUP_STARTS=random SUP_SEED=1 SUP_EPISODES=5 webots --batch --mode=fast --no-rendering --stdout --stderr worlds/maze_01.wbt
```

| Arg | Default | |
|---|---|---|
| `episodes` | `0` | pause after this many episodes (0 = never) |
| `starts` | `world` | `world` or `random` |
| `seed` | `0` | seed for random pairs |
| `min_distance` | `2.0` | minimum start-goal distance (m) |
| `timeout_factor` | `2.0` | episode timeout = factor x shortest path / cruise speed |
| `min_timeout` | `30` | shortest timeout an episode gets (s) |

Don't commit the `hidden ...` lines Webots adds to the TurtleBot when you save a world. They store the physics state of the robot's parts by index, and adding the LiDAR shifted those indexes, so the saved state ended up on the IMU and its heading was wrong.

Tests run without Webots:
```
python3 -m unittest discover -s tests
```
