"""Episode Supervisor: the experiment's view of the world from outside the robot.

Runs on the separate `Robot { supervisor TRUE }` node in each world. It can read
and move any node, so it owns what the robot cannot see for itself: the robot's
true pose, the goal pad, and (in later steps) resets, collisions, rewards and
episode termination.

This step sets up the plumbing only:
- finds the robot (DEF TURTLEBOT) and the goal pad (DEF GOAL, optional),
- opens the message link to the navigation controller (send on channel 1,
  receive on channel 2),
- tracks the robot's latest status message and logs episodes it ends itself.

The robot keeps ending its own episodes (controllerArgs supervisor=0) until the
Supervisor sends `done`.
"""

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from controller import Supervisor  # noqa: E402  (Webots module)

import supervisor_utils as su  # noqa: E402


class EpisodeSupervisor:
    def __init__(self, supervisor):
        self.supervisor = supervisor
        self.timestep = int(supervisor.getBasicTimeStep())

        self.robot_node = supervisor.getFromDef(su.ROBOT_DEF)
        if self.robot_node is None:
            raise RuntimeError(f"no node with DEF {su.ROBOT_DEF} in the world; "
                               f"add 'DEF {su.ROBOT_DEF}' before TurtleBot3Burger")
        self.goal_node = supervisor.getFromDef(su.GOAL_DEF)
        if self.goal_node is None:
            print(f"[sup] no DEF {su.GOAL_DEF} node: goal pad will not be moved", flush=True)

        self.emitter = supervisor.getDevice("emitter")
        self.receiver = supervisor.getDevice("receiver")
        if self.emitter is None or self.receiver is None:
            raise RuntimeError("Supervisor node needs an Emitter (channel 1) and a Receiver (channel 2)")
        self.emitter.setChannel(su.TO_ROBOT_CHANNEL)
        self.receiver.setChannel(su.FROM_ROBOT_CHANNEL)
        self.receiver.enable(self.timestep)

        self.last_status = None
        self.episodes_seen = 0

    # ----------------------------------------------------------- world state
    def robot_pose(self):
        """((x, y), yaw) of the robot in world coordinates, from the simulator itself."""
        x, y = self.robot_node.getPosition()[:2]
        return (x, y), su.yaw_from_orientation(self.robot_node.getOrientation())

    def goal_position(self):
        """(x, y) of the goal pad, or None if the world has none."""
        if self.goal_node is None:
            return None
        return tuple(self.goal_node.getPosition()[:2])

    # ----------------------------------------------------------- messages
    def send(self, message):
        self.emitter.send(su.encode_message(message))

    def receive(self):
        """Drain the Receiver queue and return the decoded messages."""
        messages = []
        while self.receiver.getQueueLength() > 0:
            if hasattr(self.receiver, "getString"):
                raw = self.receiver.getString()
            else:
                raw = self.receiver.getData()
            self.receiver.nextPacket()
            message = su.decode_message(raw)
            if message is None:
                print(f"[sup] ignoring malformed message: {raw!r}", flush=True)
                continue
            messages.append(message)
        return messages

    def handle(self, message):
        kind = message["type"]
        if kind == "status":
            self.last_status = message
        elif kind == "episode_end":
            self.episodes_seen += 1
            print(f"[sup] robot ended episode {message.get('episode')}: "
                  f"{message.get('outcome')} after {message.get('sim_time')} s", flush=True)

    # ----------------------------------------------------------- main loop
    def run(self):
        (x, y), yaw = self.robot_pose()
        print(f"[sup] ready | robot at ({x:.2f}, {y:.2f}) heading {math.degrees(yaw):.0f} deg | "
              f"goal pad {self.goal_position()}", flush=True)
        while self.supervisor.step(self.timestep) != -1:
            for message in self.receive():
                self.handle(message)


def main():
    EpisodeSupervisor(Supervisor()).run()


if __name__ == "__main__":
    main()
