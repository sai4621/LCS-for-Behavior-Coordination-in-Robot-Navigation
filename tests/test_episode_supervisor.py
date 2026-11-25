import importlib.util
import json
import math
import sys
import types
import unittest
from pathlib import Path

PATH = Path(__file__).resolve().parents[1] / "controllers" / "episode_supervisor" / "episode_supervisor.py"


class FakeNode:
    def __init__(self, position, yaw=0.0):
        self.position = list(position)
        c, s = math.cos(yaw), math.sin(yaw)
        self.orientation = [c, -s, 0, s, c, 0, 0, 0, 1]

    def getPosition(self):
        return self.position

    def getOrientation(self):
        return self.orientation


class FakeDevice:
    def __init__(self):
        self.channel = None
        self.period = None
        self.sent = []
        self.queue = []

    def setChannel(self, channel):
        self.channel = channel

    def enable(self, period):
        self.period = period

    def send(self, data):
        self.sent.append(data)

    def getQueueLength(self):
        return len(self.queue)

    def getString(self):
        return self.queue[0]

    def nextPacket(self):
        self.queue.pop(0)


class FakeSupervisor:
    def __init__(self, nodes):
        self.nodes = nodes
        self.devices = {"emitter": FakeDevice(), "receiver": FakeDevice()}

    def getBasicTimeStep(self):
        return 32.0

    def getFromDef(self, name):
        return self.nodes.get(name)

    def getDevice(self, name):
        return self.devices[name]


sys.modules.setdefault("controller", types.SimpleNamespace(Supervisor=FakeSupervisor))
spec = importlib.util.spec_from_file_location("episode_supervisor", PATH)
episode_supervisor = importlib.util.module_from_spec(spec)
spec.loader.exec_module(episode_supervisor)


def make(goal=True):
    nodes = {"TURTLEBOT": FakeNode((-0.75, 1.59, 0), yaw=math.pi / 2)}
    if goal:
        nodes["GOAL"] = FakeNode((3.0, -3.08, 0.025))
    fake = FakeSupervisor(nodes)
    return episode_supervisor.EpisodeSupervisor(fake), fake


class TestEpisodeSupervisor(unittest.TestCase):
    def test_channels(self):
        _, fake = make()
        self.assertEqual(fake.devices["emitter"].channel, 1)
        self.assertEqual(fake.devices["receiver"].channel, 2)
        self.assertEqual(fake.devices["receiver"].period, 32)

    def test_robot_and_goal(self):
        sup, _ = make()
        (x, y), yaw = sup.robot_pose()
        self.assertAlmostEqual(x, -0.75)
        self.assertAlmostEqual(y, 1.59)
        self.assertAlmostEqual(yaw, math.pi / 2)
        self.assertEqual(sup.goal_position(), (3.0, -3.08))

    def test_no_goal_pad(self):
        sup, _ = make(goal=False)
        self.assertIsNone(sup.goal_position())

    def test_no_robot(self):
        with self.assertRaises(RuntimeError):
            episode_supervisor.EpisodeSupervisor(FakeSupervisor({}))

    def test_send(self):
        sup, fake = make()
        sup.send({"type": "reset", "goal": [1.0, 2.0]})
        self.assertEqual(json.loads(fake.devices["emitter"].sent[0])["goal"], [1.0, 2.0])

    def test_receive(self):
        sup, fake = make()
        fake.devices["receiver"].queue = [
            json.dumps({"type": "status", "action": 0}),
            "garbage",
            json.dumps({"type": "episode_end", "episode": 1, "outcome": "goal", "sim_time": 12.5}),
        ]
        for message in sup.receive():
            sup.handle(message)
        self.assertEqual(fake.devices["receiver"].getQueueLength(), 0)
        self.assertEqual(sup.last_status["action"], 0)
        self.assertEqual(sup.episodes_seen, 1)


if __name__ == "__main__":
    unittest.main()
