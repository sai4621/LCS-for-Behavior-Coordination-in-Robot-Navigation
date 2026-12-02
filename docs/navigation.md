# Navigation behaviors, sensor processing and handwritten baseline

Owner: Sai. Covers Phase 2 Tasks 1–4 on the navigation side, plus the interfaces
Abhiram (XCS) and Aaryan (Supervisor/evaluation) plug into.

## Module overview

| File | Role | Webots needed? |
|---|---|---|
| `sensors.py` | LiDAR → 5 sector distances, goal bearing and distance, stuck detector, `Observation` | No |
| `behaviors.py` | The 4 behaviors → `(v, ω)` → wheel velocities | No |
| `baseline.py` | Handwritten IF–THEN behavior selector | No |
| `controllers/navigation_controller/navigation_controller.py` | Webots loop, mode switch, logging, Supervisor messages | Yes |

The controller adds the repo root to `sys.path`, so it imports the shared root
modules (`xcs.py`, `state_encoder.py`, ...) directly. Don't put copies in the
controller folder: a file there with the same name would shadow the real one.

## Sensor processing (`sensors.py`)

Angles are robot-relative: 0 = ahead, **positive = left**. This matches
`state_encoder.encode_goal_bearing`.

| Sector | Angle range | Encoder bits |
|---|---|---|
| F  | −20° … +20° | 0–1 |
| FL | +20° … +60° | 2–3 |
| FR | −60° … −20° | 4–5 |
| L  | +60° … +120° | 6–7 |
| R  | −120° … −60° | 8–9 |

- Each sector reports the **closest valid reading**. Readings that are inf, NaN or
  outside `[minRange, maxRange)` are ignored. A sector with nothing valid reports
  `maxRange` (clear).
- The rear 120° is ignored.
- `goal_bearing` and `goal_distance` come from the robot's GPS and InertialUnit yaw.
  Both devices are in the TurtleBot's `extensionSlot` in both worlds.
- `StuckDetector`: stuck = goal distance dropped by less than 5 cm over the last 5 s.
  This is the encoder's "stuck" bit.
- `Observation.encode()` returns the 15-bit XCS state through `state_encoder.encode_state`.

**LiDAR orientation check (do once in Webots).** The code assumes Webots' range-image
order (left → right, so the centre beam points forward). Run `mode=force:1`, put a box
on the robot's left, and watch the status line: `L` should drop and `nearest … @ +90 deg`
should appear. If the sides come out swapped, set `sensors.CONFIG["lidar_clockwise"] = False`.
If they're rotated, set `lidar_front_offset`.

## Behaviors (`behaviors.py`)

Each behavior maps an `Observation` to `(v, ω)`. `to_wheels` converts that to wheel
speeds: wheel radius 0.033 m, axle 0.160 m, capped at ±6.67 rad/s with the turn ratio
preserved. All behaviors are **stateless**, so any behavior can be selected at any
0.5 s decision. All gains are in `behaviors.CONFIG`.

| ID | Behavior | Control law |
|---|---|---|
| 0 | GO_TO_GOAL | ω = 1.5·bearing (clamped ±2 rad/s). v = 0.18·max(0, cos bearing), slowed near the goal and when something is ahead (0 at 0.15 m, full speed from 0.5 m). Stops inside 0.1 m of the goal, so it always gets inside the 0.15 m goal radius. |
| 1 | AVOID_OBSTACLE | Turn toward the side with more space: ω = 1.5·(min(FL,L) − min(FR,R)), at least ±1 rad/s when facing something. Back up at 0.05 m/s if F < 0.20 m, rotate in place if F < 0.35 m, otherwise creep at half speed. |
| 2 | FOLLOW_LEFT_WALL | Wall distance = min(L, 0.7·FL). P-control to 0.35 m (kp = 3). If F < 0.40 m (inside corner), rotate right in place. If the wall is > 1.0 m away (outside corner or lost), curve left to find it. |
| 3 | FOLLOW_RIGHT_WALL | Mirror image of 2. |

Run one behavior on its own with `mode=force:<id>`.

## Handwritten baseline (`baseline.py`)

The baseline uses the same observations and behavior library as XCS, and the same
`select_action(obs) -> action_id` interface. The thresholds come from `state_encoder`
(NEAR 0.35 m, MEDIUM 0.75 m, FAR 1.5 m). The rules are a Bug2-style controller:

1. **Emergency.** If F < 0.21 m or FL/FR < 0.15 m → AVOID. Keep avoiding until F > 0.35 m.
2. **While wall-following:**
   - Leave → GO_TO_GOAL when all three hold: followed for at least 2 s, the goal
     direction is clear (> 0.75 m), and the robot is ≥ 0.10 m closer to the goal than
     where following started.
   - Also leave when the goal is clear after 120 s of following.
   - Switch to the other wall if the robot loops back to where following started
     (circling a free-standing box), or after 60 s of continuous no-progress.
3. **Start wall-following** when the goal direction is blocked (< 0.75 m), or when
   stuck with an obstacle within 1.5 m toward the goal. Follow the wall on the side
   with the nearer obstacle. If both sides are equally close, keep the obstacle on
   the side away from the goal.
4. Otherwise → GO_TO_GOAL.

### Failure cases seen so far (2D kinematic stand-in for Webots, not Webots itself)

Tuning was done against a rough 2D simulation of `maze_01` (raycast LiDAR, ideal
differential drive). **These results need re-checking in Webots.**

| Scenario (start → goal) | Result |
|---|---|
| Open corridor (−0.2,−2.6) → (3,−3.08) | goal, 18 s |
| Corridor 1 → 2, one turn | goal, 59 s |
| Corridor 2 → 3, one turn | goal, 45 s |
| Box in corridor 2 (−1,−0.2) → (1.5,−0.2) | timeout |
| Corridor 3 → 4 / corridor 3 → goal | near-collision / timeout |
| Full maze from the `.wbt` start | timeout (600 s) |

Problems found and fixed along the way:
- **Side-switching on "stuck" made the robot oscillate in dead ends.** In a maze the
  robot must move away from the goal for long periods, so the switch threshold is now
  60 s instead of 5 s.
- **Circling a free-standing box ("island") forever.** Fixed with loop detection.
- **AVOID and wall-follow alternating every 0.5 s in tight spots.** Fixed with
  hysteresis on AVOID and an in-place corner turn.

Known limitations:
- Narrow gaps (≈0.3–0.4 m) between the small boxes and the corridor walls. The
  0.35 m wall-follow target and the avoidance thresholds are too large for them. The
  stray box at (0.3, 0), left over from the arena world, causes this in corridor 2.
- Bug2-style leave rules don't solve serpentine mazes reliably: the goal is "blocked"
  through every corridor wall.
- **LiDAR-based collision detection is approximate.** The LDS-01 doesn't report
  readings below 0.12 m, so actual contact may be invisible to it. The Supervisor
  should own collision detection (contact points or a bounding check).

## Controller (`navigation_controller.py`)

Options go in `controllerArgs` in the `.wbt` file (or environment variables `NAV_<KEY>`):

| Arg | Values | Default |
|---|---|---|
| `mode` | `baseline`, `xcs_train`, `xcs_eval`, `force:0..3` | `baseline` |
| `goal` | `x,y` (m) | `3.0,-3.08` (Maze A goal pad) |
| `model` | XCS population JSON | `models/xcs_population.json` |
| `timeout` | seconds | `120` |
| `supervisor` | `1` = the Supervisor decides episode end and reward | `0` |
| `log` | episode CSV | `logs/episodes.csv` |
| `seed` | XCS RNG seed | `42` |
| `collision` | `lidar` (LiDAR reading < 0.13 m) or `supervisor` (the Supervisor's contact check) | `lidar` |
| `progress` | `path` (progress along the shortest path, needs the Supervisor's map) or `straight` | `path` |

Each timestep:
1. Sense and build the `Observation`.
2. Every **0.5 s**: encode the state, choose a behavior (baseline or XCS), and in
   `xcs_train` call `XCS.update(prev_state, prev_action, reward, state, done)`.
3. Apply the chosen behavior's wheel speeds.

Without a Supervisor (`supervisor=0`), the controller ends the episode itself:
- **goal**: within 0.15 m of the goal
- **collision**: LiDAR reading < 0.13 m
- **timeout**

It then stops the robot, appends a row to the CSV and, in `xcs_train`, saves the
population.

CSV columns: `wall_time, mode, episode, goal_x, goal_y, outcome, sim_time, decisions,
behavior_switches, path_length, final_goal_distance, total_reward, n_GO_TO_GOAL,
n_AVOID_OBSTACLE, n_FOLLOW_LEFT_WALL, n_FOLLOW_RIGHT_WALL`.

Rewards come from the shared `reward.py` (see [simulation.md](simulation.md#reward)). The
baseline is scored with the same function, so `total_reward` compares the two.

### Supervisor message protocol (for Aaryan)

JSON strings. The robot's Receiver listens on channel 1 and its Emitter sends on
channel 2.

**Supervisor → robot:**
- `{"type": "reset", "goal": [x, y], "timeout": s}`: start a new episode (goal and timeout optional; timeout falls back to the `timeout` arg). The
  Supervisor moves the robot itself; the controller clears all episode state.
- `{"type": "map", "arena_size", "arena_center", "boxes"}`: the maze layout, sent once at startup.
  The controller uses it for path progress in the reward.
- `{"type": "reward", "reward": r, "done": false, "outcome": null}`: added to the
  reward for the current decision. `done: true` ends the episode, and `outcome` is
  logged.

**Robot → Supervisor:**
- `{"type": "status", "t", "action", "state", "goal_distance", "min_range"}`: sent
  at every decision.
- `{"type": "episode_start", "episode", "goal", "timeout"}`: sent at the start of every episode.
- `{"type": "episode_end", ...CSV row...}`: sent when an episode ends, however it ended.

Both worlds use `supervisor=1`: the Supervisor sends `done` for goal, collision and timeout, so the two never both end an episode.
