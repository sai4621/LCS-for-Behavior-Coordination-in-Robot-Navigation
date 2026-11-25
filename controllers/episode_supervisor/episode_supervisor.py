"""Supervisor controller that manages episodes from outside the robot.

Finds the robot and goal pad, listens to the robot's messages, and resets the
robot to its start pose whenever an episode ends.
"""
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from controller import Supervisor  # noqa: E402

import supervisor_utils as su  # noqa: E402


class EpisodeSupervisor:

    def __init__(self, supervisor, episodes=0):
        self.supervisor = supervisor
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
        self.goal_translation = self.goal_node.getField("translation") if self.goal_node else None

        self.last_status = None
        self.episodes_seen = 0
        self.finished = False

    def robot_pose(self):
        x, y = self.robot_node.getPosition()[:2]
        return (x, y), su.yaw_from_orientation(self.robot_node.getOrientation())

    def goal_position(self):
        if self.goal_node is None:
            return None
        return tuple(self.goal_node.getPosition()[:2])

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

    def reset_episode(self, start=None, yaw=None, goal=None):
        start = self.start_position if start is None else start
        yaw = self.start_yaw if yaw is None else yaw
        self.place_robot(start, yaw)
        message = {"type": "reset"}
        if goal is not None:
            self.place_goal(goal)
            message["goal"] = list(goal)
        elif self.goal_node is not None:
            message["goal"] = list(self.goal_position())
        self.send(message)
        print(f"[sup] reset | robot at ({start[0]:.2f}, {start[1]:.2f}), heading "
              f"{math.degrees(yaw):.0f} deg, goal {message.get('goal')}", flush=True)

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
            self.episodes_seen += 1
            print(f"[sup] episode {message.get('episode')} ended: {message.get('outcome')} "
                  f"after {message.get('sim_time')}s", flush=True)
            if self.max_episodes and self.episodes_seen >= self.max_episodes:
                self.finish()
            else:
                self.reset_episode()

    def finish(self):
        self.finished = True
        print(f"[sup] done after {self.episodes_seen} episodes", flush=True)
        self.supervisor.simulationSetMode(self.supervisor.SIMULATION_MODE_PAUSE)

    def run(self):
        (x, y), yaw = self.start_position, self.start_yaw
        print(f"[sup] robot at ({x:.2f}, {y:.2f}), heading {math.degrees(yaw):.0f} deg, "
              f"goal pad {self.goal_position()}", flush=True)
        while self.supervisor.step(self.timestep) != -1:
            for message in self.receive():
                self.handle(message)


if __name__ == "__main__":
    cfg = su.parse_args(sys.argv[1:])
    EpisodeSupervisor(Supervisor(), episodes=cfg["episodes"]).run()
