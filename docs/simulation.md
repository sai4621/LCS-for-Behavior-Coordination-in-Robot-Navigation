# Simulation, Supervisor and evaluation

Owner: Aaryan. Covers the experiment infrastructure: the episode Supervisor,
resets, rewards, episode termination and evaluation. Sections are added as each
piece lands.

## Episode Supervisor

| File | Role | Webots needed? |
|---|---|---|
| `controllers/episode_supervisor/episode_supervisor.py` | Supervisor controller: reads the world, talks to the robot | Yes |
| `supervisor_utils.py` | DEF names, channels, message encode/decode, yaw from orientation | No |

### World setup

Every world has three things the Supervisor relies on:

- **`DEF TURTLEBOT`** on the `TurtleBot3Burger` node. Required: the Supervisor
  looks the robot up by this name to read and later move it.
- **`DEF GOAL`** on the goal pad (`maze_01.wbt` only). Optional: without it the
  Supervisor just won't move a pad. `navigation_arena.wbt` has no pad.
- **A separate Supervisor robot** at the end of the file:

```
Robot {
  name "episode_supervisor"
  controller "episode_supervisor"
  supervisor TRUE
  children [
    Emitter { channel 1 }     # -> robot Receiver
    Receiver { channel 2 }    # <- robot Emitter
  ]
}
```

It is a separate node (rather than making the TurtleBot a Supervisor) so the
robot controller only uses what a real robot would have, and the experiment
logic can't leak into it.

### What it does now

- On start, prints the robot's true pose and the goal pad position.
- Drains the Receiver every timestep. `status` messages update `last_status`;
  `episode_end` messages (episodes the robot ended itself) are printed.
- Helpers for later steps: `robot_pose()`, `goal_position()`, `send(message)`.

The message format is the one in [navigation.md](navigation.md#supervisor-message-protocol-for-aaryan).
The robot still ends its own episodes (`supervisor=0`) until the Supervisor
sends `done`.

### Not yet implemented

Resets, start/goal generation, collision detection, the shared reward,
Supervisor-side timeouts, the batch runner and `evaluate.py`.

## Tests

`tests/test_supervisor_utils.py` covers the protocol helpers;
`tests/test_episode_supervisor.py` runs the controller against a fake Webots
Supervisor, so both run without Webots:

```
python3 -m unittest discover -s tests
```
