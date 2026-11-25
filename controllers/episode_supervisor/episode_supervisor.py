"""Supervisor controller that manages episodes from outside the robot.

For now it just finds the robot and goal pad and listens to the robot's messages.
Resets, rewards and termination get added on top of this.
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

    def __init__(self, supervisor):
        self.supervisor = supervisor
        self.timestep = int(supervisor.getBasicTimeStep())
        self.robot_node = supervisor.getFromDef(su.ROBOT_DEF)
        if self.robot_node is None:
            raise RuntimeError(f"couldn't find DEF {su.ROBOT_DEF} in the world")
        self.goal_node = supervisor.getFromDef(su.GOAL_DEF)
        self.emitter = supervisor.getDevice("emitter")
        self.receiver = supervisor.getDevice("receiver")
        self.emitter.setChannel(su.TO_ROBOT_CHANNEL)
        self.receiver.setChannel(su.FROM_ROBOT_CHANNEL)
        self.receiver.enable(self.timestep)
        self.last_status = None
        self.episodes_seen = 0

    def robot_pose(self):
        x, y = self.robot_node.getPosition()[:2]
        return (x, y), su.yaw_from_orientation(self.robot_node.getOrientation())

    def goal_position(self):
        if self.goal_node is None:
            return None
        return tuple(self.goal_node.getPosition()[:2])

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

    def run(self):
        (x, y), yaw = self.robot_pose()
        print(f"[sup] robot at ({x:.2f}, {y:.2f}), heading {math.degrees(yaw):.0f} deg, "
              f"goal pad {self.goal_position()}", flush=True)
        while self.supervisor.step(self.timestep) != -1:
            for message in self.receive():
                self.handle(message)


if __name__ == "__main__":
    EpisodeSupervisor(Supervisor()).run()
