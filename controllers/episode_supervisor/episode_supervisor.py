"""Supervisor controller that manages episodes from outside the robot.

Finds the robot and goal pad, sends the robot the maze layout for the reward,
listens to the robot's messages, ends an episode when the robot touches a wall
or box, and resets the robot whenever an episode ends, either to its start pose
or to a random reachable start/goal pair.
"""
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from controller import Supervisor  # noqa: E402

import supervisor_utils as su  # noqa: E402
from behaviors import CONFIG as BEHAVIOR_CONFIG  # noqa: E402
from start_goal import Box, FreeSpace, StartGoalSampler  # noqa: E402


RESET_GRACE = 0.1  # s after a reset before contacts count, so the old pose's contacts are ignored


class EpisodeSupervisor:

    def __init__(self, supervisor, episodes=0, starts="world", seed=0, min_distance=2.0,
                 timeout_factor=2.0, min_timeout=30.0):
        self.supervisor = supervisor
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

        self.last_status = None
        self.episodes_seen = 0
        self.finished = False
        self.episode_running = True
        self.reset_time = 0.0
        self.collisions = 0

    def robot_pose(self):
        x, y = self.robot_node.getPosition()[:2]
        return (x, y), su.yaw_from_orientation(self.robot_node.getOrientation())

    def goal_position(self):
        if self.goal_node is None:
            return None
        return tuple(self.goal_node.getPosition()[:2])

    def free_space(self):
        arena_size, arena_center, boxes = None, (0.0, 0.0), []
        children = self.supervisor.getRoot().getField("children")
        for index in range(children.getCount()):
            node = children.getMFNode(index)
            kind = node.getTypeName()
            if kind == "RectangleArena":
                arena_size = tuple(node.getField("floorSize").getSFVec2f())
                arena_center = tuple(node.getField("translation").getSFVec3f()[:2])
            elif kind == "SolidBox" and node.getDef() != su.GOAL_DEF:
                x, y = node.getField("translation").getSFVec3f()[:2]
                size_x, size_y = node.getField("size").getSFVec3f()[:2]
                boxes.append(Box(x, y, su.yaw_from_orientation(node.getOrientation()), size_x, size_y))
        if arena_size is None:
            return None
        print(f"[sup] free space: {arena_size[0]}x{arena_size[1]} m arena, {len(boxes)} boxes", flush=True)
        return FreeSpace(arena_size, boxes, arena_center)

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
        message = {"type": "reset"}
        if goal is not None:
            self.place_goal(goal)
            message["goal"] = list(goal)
        elif self.goal_node is not None:
            message["goal"] = list(self.goal_position())
        if timeout is not None:
            message["timeout"] = timeout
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
            config = self.sampler.sample()
            timeout = su.episode_timeout(config["path_length"], BEHAVIOR_CONFIG["max_speed"],
                                         self.timeout_factor, self.min_timeout)
            self.reset_episode(config["start"], config["yaw"], config["goal"], timeout)

    def check_collision(self):
        if not self.episode_running or self.supervisor.getTime() - self.reset_time < RESET_GRACE:
            return False
        points = [contact.point for contact in self.robot_node.getContactPoints(True)]
        hits = su.obstacle_contacts(points)
        if not hits:
            return False
        self.episode_running = False
        self.collisions += 1
        x, y, z = hits[0]
        print(f"[sup] collision at ({x:.2f}, {y:.2f}, {z:.3f})", flush=True)
        self.send({"type": "reward", "done": True, "outcome": "collision"})
        return True

    def finish(self):
        self.finished = True
        print(f"[sup] done after {self.episodes_seen} episodes", flush=True)
        self.supervisor.simulationSetMode(self.supervisor.SIMULATION_MODE_PAUSE)

    def run(self):
        (x, y), yaw = self.start_position, self.start_yaw
        print(f"[sup] robot at ({x:.2f}, {y:.2f}), heading {math.degrees(yaw):.0f} deg, "
              f"goal pad {self.goal_position()}", flush=True)
        if self.space is not None:
            self.send({"type": "map", **self.space.to_message()})
        if self.sampler is not None:
            self.next_episode()
        while self.supervisor.step(self.timestep) != -1:
            for message in self.receive():
                self.handle(message)
            self.check_collision()


if __name__ == "__main__":
    cfg = su.parse_args(sys.argv[1:])
    EpisodeSupervisor(Supervisor(), episodes=cfg["episodes"], starts=cfg["starts"], seed=cfg["seed"],
                      min_distance=cfg["min_distance"], timeout_factor=cfg["timeout_factor"],
                      min_timeout=cfg["min_timeout"]).run()
