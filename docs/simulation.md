# Simulation and evaluation

Owner: Aaryan.

## Episode supervisor

`controllers/episode_supervisor/episode_supervisor.py` runs on a separate supervisor robot in each world. It can see and move everything, so it will handle resets, collisions, rewards and ending episodes. Right now it only finds the robot and goal pad and listens to the robot's messages. Helpers that don't need Webots are in `supervisor_utils.py`.

World setup:
- The TurtleBot is `DEF TURTLEBOT` (required).
- The Maze A goal pad is `DEF GOAL`. `navigation_arena.wbt` doesn't have one.
- The supervisor node is at the bottom of each world file. Its emitter is on channel 1 (robot receiver) and its receiver is on channel 2 (robot emitter), using the message format in [navigation.md](navigation.md).

The robot still ends its own episodes (`supervisor=0`) until the supervisor sends `done`.

Tests run without Webots:
```
python3 -m unittest discover -s tests
```
