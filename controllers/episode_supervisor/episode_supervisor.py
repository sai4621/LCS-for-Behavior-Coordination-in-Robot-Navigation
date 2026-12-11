"""Supervisor controller that manages episodes from outside the robot.

Finds the robot and goal pad, sends the robot the maze layout for the reward,
decides when an episode ends (goal, collision or timeout) from the robot's true
pose, and resets the robot after each episode, either to its start pose or to a
random reachable start/goal pair. With blocks=random the loose blocks also move
to new spots before every episode. With record=<path> it films the run from
above, leaving a trail behind the robot, for presentation demos.
"""
import math
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from controller import Supervisor  # noqa: E402

import supervisor_utils as su  # noqa: E402
from behaviors import CONFIG as BEHAVIOR_CONFIG  # noqa: E402
from start_goal import Box, FreeSpace, StartGoalSampler, group_parts, place_shapes  # noqa: E402


RESET_GRACE = 0.1  # s after a reset before contacts count, so the old pose's contacts are ignored
MOVIE_SIZE = 1080  # px, square to fit the arena
TRAIL_SPACING = 0.08  # m between trail dots
TRAIL_DOT = ("Pose {{ translation {x:.3f} {y:.3f} 0.003 children [ Shape {{ appearance PBRAppearance {{ "
             "baseColor 0.1 0.45 0.9 roughness 1 metalness 0 }} geometry Cylinder {{ height 0.002 radius 0.025 }} }} ] }}")
TOP_DOWN = [-0.5774, 0.5774, 0.5774, 2.0944]  # looking straight down, +x right and +y up on screen


class EpisodeSupervisor:

    def __init__(self, supervisor, episodes=0, starts="world", seed=0, min_distance=2.0,
                 timeout_factor=2.0, min_timeout=30.0, quit=False, blocks="fixed", skip=0, record=""):
        self.supervisor = supervisor
        self.quit = quit
        self.skip = skip
        self.record = record
        self.last_dot = None
        self.timeout_factor = timeout_factor
        self.min_timeout = min_timeout
        self.timestep = int(supervisor.getBasicTimeStep())
        self.max_episodes = episodes
        self.robot_node = supervisor.getFromDef(su.ROBOT_DEF)
        if self.robot_node is None:
            raise RuntimeError(f"couldn't find DEF {su.ROBOT_DEF} in the world")
        self.goal_node = supervisor.getFromDef(su.GOAL_DEF)
        self.emitter = supervisor.getDevice("emitter")
        self.receiver = supervisor.getDevice("receiver")
        self.emitter.setChannel(su.TO_ROBOT_CHANNEL)
        self.receiver.setChannel(su.FROM_ROBOT_CHANNEL)
        self.receiver.enable(self.timestep)

        self.robot_translation = self.robot_node.getField("translation")
        self.robot_rotation = self.robot_node.getField("rotation")
        self.start_position, self.start_yaw = self.robot_pose()
        self.robot_height = self.robot_translation.getSFVec3f()[2]
        self.robot_node.enableContactPointsTracking(self.timestep, True)
        self.goal_translation = self.goal_node.getField("translation") if self.goal_node else None
        self.space = self.free_space()
        self.sampler = None
        if starts == "random":
            if self.space is None:
                raise RuntimeError("starts=random needs a RectangleArena in the world")
            self.sampler = StartGoalSampler(self.space, seed=seed, min_distance=min_distance)
        self.block_rng = None
        if blocks == "random":
            if self.sampler is None:
                raise RuntimeError("blocks=random needs starts=random")
            self.block_rng = random.Random(f"blocks{seed}")

        self.last_status = None
        self.episodes_seen = 0
        self.finished = False
        self.episode_running = True
        self.reset_time = 0.0
        self.goal = self.goal_position()
        self.timeout = None
        self.outcomes = {"goal": 0, "collision": 0, "timeout": 0}

    def robot_pose(self):
        x, y = self.robot_node.getPosition()[:2]
        return (x, y), su.yaw_from_orientation(self.robot_node.getOrientation())

    def goal_position(self):
        if self.goal_node is None:
            return None
        return tuple(self.goal_node.getPosition()[:2])

    def free_space(self):
        self.arena_size, self.arena_center, self.walls, self.blocks = None, (0.0, 0.0), [], []
        self.shapes = []
        children = self.supervisor.getRoot().getField("children")
        for index in range(children.getCount()):
            node = children.getMFNode(index)
            kind = node.getTypeName()
            if kind == "RectangleArena":
                self.arena_size = tuple(node.getField("floorSize").getSFVec2f())
                self.arena_center = tuple(node.getField("translation").getSFVec3f()[:2])
            elif kind == "SolidBox" and node.getDef() != su.GOAL_DEF:
                x, y = node.getField("translation").getSFVec3f()[:2]
                size_x, size_y, size_z = node.getField("size").getSFVec3f()
                box = Box(x, y, su.yaw_from_orientation(node.getOrientation()), size_x, size_y)
                if size_z <= su.BLOCK_HEIGHT:
                    self.blocks.append((node, box))
                else:
                    self.walls.append(box)
        if self.arena_size is None:
            return None
        keys = [su.block_group(node.getField("name").getSFString(), i) for i, (node, _) in enumerate(self.blocks)]
        self.shapes = group_parts([box for _, box in self.blocks], keys)
        print(f"[sup] free space: {self.arena_size[0]}x{self.arena_size[1]} m arena, {len(self.walls)} walls, "
              f"{len(self.blocks)} blocks in {len(self.shapes)} shapes", flush=True)
        return FreeSpace(self.arena_size, self.walls + [box for _, box in self.blocks], self.arena_center)

    def move_blocks(self):
        """New random spots for the blocks, then a new free space and map to match."""
        nodes = [node for node, _ in self.blocks]
        boxes = [None] * len(nodes)
        placed = place_shapes([parts for _, parts in self.shapes], self.walls, self.arena_size, self.arena_center,
                              self.block_rng)
        for (indices, _), parts in zip(self.shapes, placed):
            for i, box in zip(indices, parts):
                boxes[i] = box
        for node, box in zip(nodes, boxes):
            translation = node.getField("translation")
            translation.setSFVec3f([box.x, box.y, translation.getSFVec3f()[2]])
            node.getField("rotation").setSFRotation(su.yaw_to_rotation(box.yaw))
            node.resetPhysics()
        self.blocks = list(zip(nodes, boxes))
        self.space = FreeSpace(self.arena_size, self.walls + boxes, self.arena_center)
        self.sampler.use_space(self.space)
        self.send({"type": "map", **self.space.to_message()})

    def place_robot(self, position, yaw):
        x, y = position
        self.robot_translation.setSFVec3f([x, y, self.robot_height])
        self.robot_rotation.setSFRotation(su.yaw_to_rotation(yaw))
        self.robot_node.resetPhysics()

    def place_goal(self, position):
        if self.goal_translation is None:
            return
        x, y = position
        z = self.goal_translation.getSFVec3f()[2]
        self.goal_translation.setSFVec3f([x, y, z])

    def reset_episode(self, start=None, yaw=None, goal=None, timeout=None):
        start = self.start_position if start is None else start
        yaw = self.start_yaw if yaw is None else yaw
        self.place_robot(start, yaw)
        self.episode_running = True
        self.reset_time = self.supervisor.getTime()
        self.timeout = timeout
        message = {"type": "reset"}
        if goal is not None:
            self.place_goal(goal)
            message["goal"] = list(goal)
        elif self.goal_node is not None:
            message["goal"] = list(self.goal_position())
        if timeout is not None:
            message["timeout"] = timeout
        self.goal = tuple(message["goal"]) if "goal" in message else None
        self.send(message)
        print(f"[sup] reset | robot at ({start[0]:.2f}, {start[1]:.2f}), heading "
              f"{math.degrees(yaw):.0f} deg, goal {message.get('goal')}, timeout {message.get('timeout')}", flush=True)

    def send(self, message):
        self.emitter.send(su.encode_message(message))

    def receive(self):
        messages = []
        while self.receiver.getQueueLength() > 0:
            raw = self.receiver.getString() if hasattr(self.receiver, "getString") else self.receiver.getData()
            self.receiver.nextPacket()
            message = su.decode_message(raw)
            if message is None:
                print(f"[sup] ignoring bad message: {raw!r}", flush=True)
            else:
                messages.append(message)
        return messages

    def handle(self, message):
        if message["type"] == "status":
            self.last_status = message
        elif message["type"] == "episode_start":
            # fills in whatever the supervisor didn't set itself, e.g. the robot's own goal arg
            if self.goal is None and message.get("goal") is not None:
                self.goal = tuple(message["goal"])
            if self.timeout is None and message.get("timeout") is not None:
                self.timeout = float(message["timeout"])
        elif message["type"] == "episode_end":
            self.episode_running = False
            self.episodes_seen += 1
            print(f"[sup] episode {message.get('episode')} ended: {message.get('outcome')} "
                  f"after {message.get('sim_time')}s", flush=True)
            if self.max_episodes and self.episodes_seen >= self.max_episodes:
                self.finish()
            else:
                self.next_episode()

    def next_episode(self):
        if self.sampler is None:
            self.reset_episode()
        else:
            if self.block_rng is not None:
                self.move_blocks()
            config = self.sampler.sample()
            timeout = su.episode_timeout(config["path_length"], BEHAVIOR_CONFIG["max_speed"],
                                         self.timeout_factor, self.min_timeout)
            self.reset_episode(config["start"], config["yaw"], config["goal"], timeout)

    def skip_episodes(self):
        """Draw the first `skip` episodes exactly as a full run would, without running them."""
        for _ in range(self.skip):
            if self.block_rng is not None:
                self.move_blocks()
            self.sampler.sample()

    def start_movie(self):
        size = self.arena_size or (8.0, 8.0)
        for i in range(self.supervisor.getRoot().getField("children").getCount()):
            node = self.supervisor.getRoot().getField("children").getMFNode(i)
            if node.getTypeName() == "Viewpoint":
                height = (max(size) / 2 + 0.2) / math.tan(node.getField("fieldOfView").getSFFloat() / 2)
                node.getField("position").setSFVec3f([self.arena_center[0], self.arena_center[1], height])
                node.getField("orientation").setSFRotation(TOP_DOWN)
                node.getField("follow").setSFString("")
        self.supervisor.movieStartRecording(str(self.record), MOVIE_SIZE, MOVIE_SIZE, 0, 100, 1, False)
        print(f"[sup] recording to {self.record}", flush=True)

    def drop_trail(self):
        if not self.episode_running:
            return
        position, _ = self.robot_pose()
        if self.last_dot is not None and math.dist(position, self.last_dot) < TRAIL_SPACING:
            return
        self.last_dot = position
        self.supervisor.getRoot().getField("children").importMFNodeFromString(
            -1, TRAIL_DOT.format(x=position[0], y=position[1]))

    def stop_movie(self):
        self.supervisor.movieStopRecording()
        while not self.supervisor.movieIsReady() and self.supervisor.step(self.timestep) != -1:
            pass
        print(f"[sup] movie {'failed' if self.supervisor.movieFailed() else 'saved'}: {self.record}", flush=True)

    def in_grace(self):
        return not self.episode_running or self.supervisor.getTime() - self.reset_time < RESET_GRACE

    def end_episode(self, outcome):
        self.episode_running = False
        self.outcomes[outcome] += 1
        self.send({"type": "reward", "done": True, "outcome": outcome})

    def check_collision(self):
        if self.in_grace():
            return False
        points = [contact.point for contact in self.robot_node.getContactPoints(True)]
        hits = su.obstacle_contacts(points)
        if not hits:
            return False
        x, y, z = hits[0]
        print(f"[sup] collision at ({x:.2f}, {y:.2f}, {z:.3f})", flush=True)
        self.end_episode("collision")
        return True

    def check_goal(self):
        if self.in_grace() or self.goal is None:
            return False
        position, _ = self.robot_pose()
        if math.dist(position, self.goal) > su.GOAL_RADIUS:
            return False
        print(f"[sup] goal reached at ({position[0]:.2f}, {position[1]:.2f})", flush=True)
        self.end_episode("goal")
        return True

    def check_timeout(self):
        if self.in_grace() or self.timeout is None:
            return False
        if self.supervisor.getTime() - self.reset_time < self.timeout:
            return False
        print(f"[sup] timeout after {self.timeout:g}s", flush=True)
        self.end_episode("timeout")
        return True

    def finish(self):
        self.finished = True
        counts = ", ".join(f"{count} {outcome}" for outcome, count in self.outcomes.items())
        print(f"[sup] done after {self.episodes_seen} episodes: {counts}", flush=True)
        if self.record:
            self.stop_movie()
        if self.quit:
            self.supervisor.simulationQuit(0)
        else:
            self.supervisor.simulationSetMode(self.supervisor.SIMULATION_MODE_PAUSE)

    def run(self):
        (x, y), yaw = self.start_position, self.start_yaw
        print(f"[sup] robot at ({x:.2f}, {y:.2f}), heading {math.degrees(yaw):.0f} deg, "
              f"goal pad {self.goal_position()}", flush=True)
        if self.space is not None:
            self.send({"type": "map", **self.space.to_message()})
        if self.record:
            self.start_movie()
        if self.sampler is not None:
            self.skip_episodes()
            self.next_episode()
        while self.supervisor.step(self.timestep) != -1:
            for message in self.receive():
                self.handle(message)
            self.check_collision() or self.check_goal() or self.check_timeout()
            if self.record:
                self.drop_trail()


if __name__ == "__main__":
    cfg = su.parse_args(sys.argv[1:])
    EpisodeSupervisor(Supervisor(), episodes=cfg["episodes"], starts=cfg["starts"], seed=cfg["seed"],
                      min_distance=cfg["min_distance"], timeout_factor=cfg["timeout_factor"],
                      min_timeout=cfg["min_timeout"], quit=cfg["quit"], blocks=cfg["blocks"], skip=cfg["skip"],
                      record=cfg["record"]).run()
