"""Main TurtleBot3 navigation controller (handwritten baseline or XCS).

Configure through the robot's ``controllerArgs`` in the .wbt file (or the
environment variables NAV_MODE / NAV_GOAL / ... which take precedence):

    mode=baseline | xcs_train | xcs_eval | force:<0..3>
    goal=<x>,<y>          goal position in world metres  (default 3.0,-3.08 = Maze A pad)
    model=<path>          XCS population file (default models/xcs_population.json)
    timeout=<seconds>     local episode timeout          (default 120)
    supervisor=0|1        1 = episodes/rewards come from the Supervisor (no local termination)
    collision=lidar|supervisor   who detects collisions; supervisor = the Supervisor's contact check
    progress=path|straight       reward progress along the shortest path (needs the Supervisor's map) or straight-line
    log=<path>            episode CSV                    (default logs/episodes.csv)
    seeded=0|1            a new XCS population starts from the hand-written rules in seed_rules.py
    checkpoint=<n>        xcs_train also saves the population every n episodes as <model>_ep<k>.json (0 = off)
    condense_after=<n>    xcs_train condenses after episode n: GA without crossover or mutation (0 = never)
    xcs=<name=value,...>  settings for a new XCS population, e.g. gamma=0.8,wildcard_probability=0.1,
                          plus hold, goal_reward and collision_reward (decisions.py)
                          (a loaded population keeps the settings it was saved with)

Every timestep: read LiDAR/GPS/IMU -> Observation -> run the active behavior.
Every DECISION_INTERVAL (0.5 s): choose a behavior (baseline or XCS) and, in
xcs_train, apply one XCS update for the previous decision. With hold > 0, XCS
keeps its behavior until the sensed state changes and hold seconds have passed,
and learns once per held behavior (decisions.py).

Supervisor message protocol (JSON strings; robot Receiver channel 1, Emitter channel 2):
  in : {"type": "reset", "goal": [x, y], "timeout": s}  start a new episode (goal, timeout optional)
       {"type": "map", "arena_size", "arena_center", "boxes"}  maze layout for path progress, sent again when it changes
       {"type": "reward", "reward": r, "done": bool, "outcome": "goal|collision|timeout"}
                                                     (no "reward" key = end the episode, keep the local reward)
  out: {"type": "status", "t", "action", "state", "goal_distance", "min_range"}  every decision
       {"type": "episode_start", "episode", "goal", "timeout"}                  every new episode
       {"type": "episode_end", "outcome", "time", ...}                          every finished episode
"""

import csv
import json
import math
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from controller import Robot  # noqa: E402  (Webots module)

import behaviors  # noqa: E402
import checkpoints  # noqa: E402
import decisions  # noqa: E402
import reward  # noqa: E402
import sensors  # noqa: E402
from baseline import Baseline  # noqa: E402
from seed_rules import SEED_RULES, SEED_RULES_MEMORY  # noqa: E402
from start_goal import FreeSpace, PathDistance  # noqa: E402
from xcs import ACTIONS, XCS  # noqa: E402

DECISION_INTERVAL = 0.5     # s, shared team agreement
GOAL_REACHED_DIST = 0.15    # m, local fallback goal check
COLLISION_DIST = 0.13       # m, LiDAR reading this close = collision (Burger radius ~0.09 m + margin)
STATE_LENGTH = 15


# ---------------------------------------------------------------- configuration
def parse_args(argv):
    cfg = {
        "mode": "baseline",
        "goal": "3.0,-3.08",
        "model": str(ROOT / "models" / "xcs_population.json"),
        "timeout": "120",
        "supervisor": "0",
        "log": str(ROOT / "logs" / "episodes.csv"),
        "seed": "42",
        "collision": "lidar",
        "progress": "path",
        "seeded": "0",
        "xcs": "",
        "checkpoint": "0",
        "condense_after": "0",
    }
    for arg in argv:
        if "=" in arg:
            key, value = arg.split("=", 1)
            cfg[key.strip().lower()] = value.strip()
    for key in list(cfg):
        env = os.environ.get("NAV_" + key.upper())
        if env:
            cfg[key] = env
    goal = tuple(float(v) for v in cfg["goal"].split(","))
    if len(goal) != 2:
        raise ValueError("goal must be 'x,y'")
    mode = cfg["mode"]
    forced = None
    if mode.startswith("force:"):
        forced = int(mode.split(":", 1)[1])
        behaviors.command(forced, sensors.Observation([9] * 5, 0.0, 9.0))  # validates the ID
    elif mode not in ("baseline", "xcs_train", "xcs_eval"):
        raise ValueError(f"unknown mode {mode!r}")
    if cfg["collision"] not in ("lidar", "supervisor"):
        raise ValueError("collision must be 'lidar' or 'supervisor'")
    if cfg["progress"] not in ("path", "straight"):
        raise ValueError("progress must be 'path' or 'straight'")
    return {
        "mode": mode,
        "forced": forced,
        "goal": goal,
        "model": Path(cfg["model"]),
        "timeout": float(cfg["timeout"]),
        "supervisor": cfg["supervisor"] in ("1", "true", "yes"),
        "log": Path(cfg["log"]),
        "seed": int(cfg["seed"]),
        "collision": cfg["collision"],
        "progress": cfg["progress"],
        "seeded": cfg["seeded"] in ("1", "true", "yes"),
        "xcs": decisions.parse_settings(cfg["xcs"]),
        "checkpoint": int(cfg["checkpoint"]),
        "condense_after": int(cfg["condense_after"]),
    }


# ---------------------------------------------------------------- controller
class NavigationController:
    def __init__(self, robot, cfg):
        self.robot = robot
        self.cfg = cfg
        self.timestep = int(robot.getBasicTimeStep())
        self.goal = cfg["goal"]

        self.lidar = robot.getDevice("LDS-01")
        self.lidar.enable(self.timestep)
        self.gps = self._optional_device("gps")
        self.imu = self._optional_device("inertial unit")
        self.receiver = self._optional_device("receiver")
        self.emitter = self._optional_device("emitter")
        if self.receiver is not None:
            self.receiver.enable(self.timestep)

        self.left_motor = robot.getDevice("left wheel motor")
        self.right_motor = robot.getDevice("right wheel motor")
        for motor in (self.left_motor, self.right_motor):
            motor.setPosition(float("inf"))
            motor.setVelocity(0.0)

        self.baseline = Baseline()
        self.agent = None
        self.training = decisions.with_defaults({})
        if cfg["mode"] in ("xcs_train", "xcs_eval"):
            self.agent = self._load_agent()
            self.training = decisions.with_defaults(self.agent.training)
        # The rewards only change learning; other modes log the proposal's rewards.
        self.outcome_rewards = None
        if cfg["mode"] == "xcs_train":
            self.outcome_rewards = {"goal": self.training["goal_reward"], "collision": self.training["collision_reward"]}

        self.stuck_detector = sensors.StuckDetector()
        self.space = None
        self.path_distance = None
        self.calibration_printed = False
        self.episode_index = 0
        self.running = False
        self.start_episode()

    # ----------------------------------------------------------- helpers
    def _optional_device(self, name):
        try:
            device = self.robot.getDevice(name)
        except Exception:  # older Webots versions raise instead of returning None
            device = None
        if device is None:
            print(f"[nav] WARNING: device '{name}' not found", flush=True)
        elif hasattr(device, "enable") and name not in ("receiver", "emitter"):
            device.enable(self.timestep)
        return device

    def _load_agent(self):
        path = self.cfg["model"]
        if path.exists():
            agent = XCS.load(path, seed=self.cfg["seed"])
            print(f"[nav] loading XCS population from {path} (trained with {agent.training or 'defaults'})",
                  flush=True)
            return agent
        if self.cfg["mode"] == "xcs_eval":
            raise FileNotFoundError(f"xcs_eval needs a trained population at {path}")
        parameters, training = self.cfg["xcs"]
        agent = XCS(STATE_LENGTH + training.get("memory", 0), seed=self.cfg["seed"], **parameters)
        agent.training = training
        if parameters or training:
            print(f"[nav] XCS settings: {parameters | training}", flush=True)
        if self.cfg["seeded"]:
            # the priorities are on the +1000 goal scale; keep them on the scale XCS will learn
            scale = training.get("goal_reward", reward.GOAL_REWARD) / reward.GOAL_REWARD
            rules = SEED_RULES_MEMORY if training.get("memory") else SEED_RULES
            agent.seed([(condition, action, priority * scale) for condition, action, priority in rules])
            print(f"[nav] starting a new XCS population from {len(SEED_RULES)} hand-written rules", flush=True)
        else:
            print("[nav] starting a new XCS population", flush=True)
        return agent

    def _save_agent(self):
        if self.agent is not None and self.cfg["mode"] == "xcs_train":
            self.cfg["model"].parent.mkdir(parents=True, exist_ok=True)
            self.agent.save(self.cfg["model"])

    def _save_checkpoint(self):
        every = self.cfg["checkpoint"]
        if self.agent is not None and self.cfg["mode"] == "xcs_train" and every > 0 \
                and self.episode_index % every == 0:
            self.agent.save(checkpoints.path(self.cfg["model"], self.episode_index))

    def _pose(self):
        if self.gps is None or self.imu is None:
            return None
        x, y = self.gps.getValues()[:2]
        yaw = self.imu.getRollPitchYaw()[2]
        if not all(math.isfinite(v) for v in (x, y, yaw)):
            return None
        return (x, y), yaw

    def _send(self, message):
        if self.emitter is not None:
            self.emitter.send(json.dumps(message))

    # ----------------------------------------------------------- episodes
    def start_episode(self, goal=None, timeout=None):
        if goal is not None:
            self.goal = (float(goal[0]), float(goal[1]))
        self.timeout = float(timeout) if timeout is not None else self.cfg["timeout"]
        self.episode_index += 1
        self.running = True
        condense_after = self.cfg["condense_after"]
        if (self.agent is not None and self.cfg["mode"] == "xcs_train" and condense_after > 0
                and self.episode_index > condense_after and not self.agent.condensing):
            self.agent.condensing = True
            print(f"[nav] condensing from episode {self.episode_index}: GA without crossover or mutation",
                  flush=True)
        self.start_time = self.robot.getTime()
        self.next_decision = self.start_time
        self.action = behaviors.GO_TO_GOAL
        self.baseline.reset()
        self.stuck_detector.reset()
        self.prev_state = None
        self.prev_action = None
        self.prev_progress_distance = None
        self.chosen_time = None
        self.held_reward = None
        self.wall_memory = decisions.WallMemory()
        self.pending_reward = 0.0
        self.pending_done = False
        self.pending_outcome = None
        self.reward_received = False
        self.total_reward = 0.0
        self.decisions = 0
        self.switches = 0
        self.behavior_counts = [0] * len(ACTIONS)
        self.path_length = 0.0
        self.last_xy = None
        self.last_obs = None
        self.update_path_distance()
        self._send({"type": "episode_start", "episode": self.episode_index, "goal": list(self.goal),
                    "timeout": self.timeout})
        print(f"[nav] episode {self.episode_index} start | mode={self.cfg['mode']} goal={self.goal} "
              f"timeout={self.timeout:g}s", flush=True)

    def end_episode(self, outcome, obs):
        self.running = False
        self.stop_motors()
        duration = self.robot.getTime() - self.start_time
        pop = self.agent.stats() if self.agent is not None else {}
        row = {
            "wall_time": time.strftime("%Y-%m-%d %H:%M:%S"),
            "mode": self.cfg["mode"],
            "episode": self.episode_index,
            "goal_x": self.goal[0],
            "goal_y": self.goal[1],
            "outcome": outcome,
            "sim_time": round(duration, 2),
            "decisions": self.decisions,
            "behavior_switches": self.switches,
            "path_length": round(self.path_length, 3),
            "final_goal_distance": round(obs.goal_distance, 3) if obs else "",
            "total_reward": round(self.total_reward, 3),
            **{f"n_{name}": count for name, count in zip(ACTIONS, self.behavior_counts)},
            "pop_rules": pop.get("rules", ""),
            "pop_mean_experience": round(pop["mean_experience"], 2) if pop else "",
            "pop_experienced": pop.get("experienced", ""),
        }
        self._append_log(row)
        self._save_agent()
        self._save_checkpoint()
        self._send({"type": "episode_end", **row})
        print(f"[nav] episode {self.episode_index} end | {outcome} after {duration:.1f}s, "
              f"path {self.path_length:.2f} m, reward {self.total_reward:.1f}", flush=True)
        if pop:
            print(f"[nav] population: {pop['rules']} rules ({pop['numerosity']} with copies), "
                  f"mean experience {pop['mean_experience']:.1f}, {pop['experienced']} experienced", flush=True)

    def _append_log(self, row):
        path = self.cfg["log"]
        path.parent.mkdir(parents=True, exist_ok=True)
        new_file = not path.exists()
        with path.open("a", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(row))
            if new_file:
                writer.writeheader()
            writer.writerow(row)

    def stop_motors(self):
        self.left_motor.setVelocity(0.0)
        self.right_motor.setVelocity(0.0)

    # ----------------------------------------------------------- messages
    def handle_messages(self):
        if self.receiver is None:
            return
        while self.receiver.getQueueLength() > 0:
            raw = self.receiver.getString() if hasattr(self.receiver, "getString") else self.receiver.getData()
            self.receiver.nextPacket()
            try:
                message = json.loads(raw if isinstance(raw, str) else raw.decode("utf-8"))
            except (ValueError, UnicodeDecodeError):
                print(f"[nav] ignoring malformed message: {raw!r}", flush=True)
                continue
            kind = message.get("type")
            if kind == "reset":
                if self.running:
                    # the supervisor cut this episode short (e.g. to move the robot before the
                    # first real one), so it isn't logged or counted
                    print(f"[nav] episode {self.episode_index} abandoned by reset", flush=True)
                    self.stop_motors()
                    self.episode_index -= 1
                self.start_episode(message.get("goal"), message.get("timeout"))
            elif kind == "map":
                self.space = FreeSpace.from_message(message)
                self.path_distance = None
                self.update_path_distance()
            elif kind == "reward":
                if "reward" in message:
                    self.pending_reward += float(message["reward"])
                    self.reward_received = True
                self.pending_done = self.pending_done or bool(message.get("done", False))
                self.pending_outcome = message.get("outcome") or self.pending_outcome

    # ----------------------------------------------------------- sensing
    def observe(self, t):
        ranges = self.lidar.getRangeImage()
        fov = self.lidar.getFov()
        min_r, max_r = self.lidar.getMinRange(), self.lidar.getMaxRange()
        sectors_m = sensors.lidar_sectors(ranges, fov, min_r, max_r)
        nearest, nearest_angle = sensors.nearest_reading(ranges, fov, min_r, max_r)

        pose = self._pose()
        xy = None
        if pose is None:
            bearing, distance = 0.0, math.inf
        else:
            xy, yaw = pose
            bearing = sensors.goal_bearing(xy, yaw, self.goal)
            distance = sensors.goal_distance(xy, self.goal)
            if self.last_xy is not None:
                self.path_length += math.dist(xy, self.last_xy)
            self.last_xy = xy

        stuck = self.stuck_detector.update(t, distance) if math.isfinite(distance) else False
        obs = sensors.Observation(sectors_m, bearing, distance, stuck, self.action, nearest, xy)

        if not self.calibration_printed:
            self.calibration_printed = True
            print(f"[nav] LiDAR: {len(ranges)} beams, fov {math.degrees(fov):.0f} deg, "
                  f"range [{min_r:.2f}, {max_r:.2f}] m. Check: place a box on the robot's LEFT; "
                  f"'nearest' should report a positive angle and L should drop.", flush=True)
        self.nearest_angle = nearest_angle
        self.last_obs = obs
        return obs

    def local_outcome(self, obs, t):
        if self.cfg["supervisor"]:
            return None
        if obs.goal_distance <= GOAL_REACHED_DIST:
            return "goal"
        if self.cfg["collision"] == "lidar" and obs.min_range < COLLISION_DIST:
            return "collision"
        if t - self.start_time >= self.timeout:
            return "timeout"
        return None

    def update_path_distance(self):
        if self.space is None or self.cfg["progress"] != "path":
            return
        if self.path_distance is None or self.path_distance.goal != self.goal:
            self.path_distance = PathDistance(self.space, self.goal)
            print(f"[nav] path distance ready for goal {self.goal}", flush=True)

    def progress_distance(self, obs):
        """Goal distance the reward measures progress with."""
        if self.path_distance is None:
            return obs.goal_distance
        if obs.position is None:
            return None
        return self.path_distance(obs.position)

    # ----------------------------------------------------------- decisions
    def choose_action(self, obs, state):
        mode = self.cfg["mode"]
        if self.cfg["forced"] is not None:
            return self.cfg["forced"]
        if mode == "baseline":
            return self.baseline.select_action(obs)
        return self.agent.select_action(state, explore=(mode == "xcs_train"))

    def collect_reward(self, obs, outcome):
        """Reward for the last 0.5 s step, added to the held behavior's discounted reward."""
        if self.reward_received:
            r = self.pending_reward
        else:
            r = reward.step_reward(self.prev_progress_distance, self.progress_distance(obs), outcome,
                                   self.outcome_rewards)
        self.total_reward += r
        if self.held_reward is not None:
            self.held_reward.add(r)
        self.pending_reward = 0.0
        self.reward_received = False

    def learn(self, state, done):
        """One XCS update for the behavior chosen in prev_state (xcs_train only)."""
        if self.agent is not None and self.cfg["mode"] == "xcs_train":
            self.agent.update(self.prev_state, self.prev_action, self.held_reward.reward, None if done else state,
                              done, discount=self.held_reward.discount)

    def decide(self, obs, t, outcome):
        state = obs.encode()
        if self.training["memory"]:
            state += self.wall_memory.bit(self.action, obs.goal_distance)
        if self.prev_state is not None:
            self.collect_reward(obs, outcome)
        if outcome is not None:
            if self.prev_state is not None:
                self.learn(state, done=True)
            self.end_episode(outcome, obs)
            return
        self.prev_progress_distance = self.progress_distance(obs)
        held = self.prev_state is not None and self.cfg["forced"] is None and self.cfg["mode"] != "baseline" \
            and decisions.keep_behavior(state, self.prev_state, t - self.chosen_time, self.training["hold"])
        if not held:
            if self.prev_state is not None:
                self.learn(state, done=False)
            action = self.choose_action(obs, state)
            self.wall_memory.chosen(self.action, action, obs.goal_distance)
            if action != self.action:
                self.switches += 1
            self.action = action
            self.decisions += 1
            self.prev_state, self.prev_action, self.chosen_time = state, action, t
            if self.agent is not None:
                self.held_reward = decisions.HeldReward(self.agent.gamma)
        action = self.action
        self.behavior_counts[action] += 1
        self._send({"type": "status", "t": round(t, 3), "action": action, "state": state,
                    "goal_distance": obs.goal_distance, "min_range": obs.min_range})
        print(f"[nav] t={t:6.1f} F={obs.front:.2f} FL={obs.front_left:.2f} FR={obs.front_right:.2f} "
              f"L={obs.left:.2f} R={obs.right:.2f} | goal {obs.goal_distance:.2f} m "
              f"@ {math.degrees(obs.goal_bearing):+4.0f} deg | nearest {obs.min_range:.2f} m "
              f"@ {math.degrees(self.nearest_angle):+4.0f} deg | stuck={int(obs.stuck)} "
              f"| {state} -> {ACTIONS[action]}", flush=True)

    def run(self):
        while self.robot.step(self.timestep) != -1:
            self.handle_messages()
            if not self.running:
                continue
            t = self.robot.getTime()
            obs = self.observe(t)
            outcome = self.local_outcome(obs, t)
            if self.pending_done:
                outcome = self.pending_outcome or "done"
                self.pending_done = False
            if outcome is not None or t >= self.next_decision:
                self.next_decision = t + DECISION_INTERVAL
                self.decide(obs, t, outcome)
                if not self.running:
                    continue
            left, right = behaviors.step(self.action, obs)
            self.left_motor.setVelocity(left)
            self.right_motor.setVelocity(right)
        self._save_agent()


def main():
    cfg = parse_args(sys.argv[1:])
    NavigationController(Robot(), cfg).run()


if __name__ == "__main__":
    main()
