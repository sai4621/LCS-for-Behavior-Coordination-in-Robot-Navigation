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

Don't commit the `hidden ...` lines Webots adds to the TurtleBot when you save a world. They store the physics state of the robot's parts by index, and adding the LiDAR shifted those indexes, so the saved state ended up on the IMU and its heading was wrong.

Tests run without Webots:
```
python3 -m unittest discover -s tests
```
