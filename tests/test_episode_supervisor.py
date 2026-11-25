"""EpisodeSupervisor against a fake Webots Supervisor (no Webots needed)."""

import importlib.util
import json
import math
import sys
import types
import unittest
from pathlib import Path

CONTROLLER = Path(__file__).resolve().parents[1] / "controllers" / "episode_supervisor" / "episode_supervisor.py"


class FakeNode:
    def __init__(self, position, yaw=0.0):
        self.position = list(position)
        c, s = math.cos(yaw), math.sin(yaw)
        self.orientation = [c, -s, 0.0, s, c, 0.0, 0.0, 0.0, 1.0]

    def getPosition(self):
        return self.position

    def getOrientation(self):
        return self.orientation


class FakeEmitter:
    def __init__(self):
        self.channel = None
        self.sent = []

    def setChannel(self, channel):
        self.channel = channel

    def send(self, data):
        self.sent.append(data)


class FakeReceiver:
    def __init__(self):
        self.channel = None
        self.period = None
        self.queue = []

    def setChannel(self, channel):
        self.channel = channel

    def enable(self, period):
        self.period = period

    def getQueueLength(self):
        return len(self.queue)

    def getString(self):
        return self.queue[0]

    def nextPacket(self):
        self.queue.pop(0)


class FakeSupervisor:
    def __init__(self, nodes):
        self.nodes = nodes
        self.devices = {"emitter": FakeEmitter(), "receiver": FakeReceiver()}

    def getBasicTimeStep(self):
        return 32.0

    def getFromDef(self, name):
        return self.nodes.get(name)

    def getDevice(self, name):
        return self.devices.get(name)


def load_module():
    sys.modules.setdefault("controller", types.SimpleNamespace(Supervisor=FakeSupervisor))
    spec = importlib.util.spec_from_file_location("episode_supervisor", CONTROLLER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class TestEpisodeSupervisor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mod = load_module()

    def make(self, with_goal=True):
        nodes = {"TURTLEBOT": FakeNode((-0.75, 1.59, 0.0), yaw=math.pi / 2)}
        if with_goal:
            nodes["GOAL"] = FakeNode((3.0, -3.08, 0.025))
        fake = FakeSupervisor(nodes)
        return self.mod.EpisodeSupervisor(fake), fake

    def test_channels_and_receiver(self):
        _, fake = self.make()
        self.assertEqual(fake.devices["emitter"].channel, 1)
        self.assertEqual(fake.devices["receiver"].channel, 2)
        self.assertEqual(fake.devices["receiver"].period, 32)

    def test_reads_robot_and_goal(self):
        sup, _ = self.make()
        (x, y), yaw = sup.robot_pose()
        self.assertAlmostEqual(x, -0.75)
        self.assertAlmostEqual(y, 1.59)
        self.assertAlmostEqual(yaw, math.pi / 2)
        self.assertEqual(sup.goal_position(), (3.0, -3.08))

    def test_goal_is_optional(self):
        sup, _ = self.make(with_goal=False)
        self.assertIsNone(sup.goal_position())

    def test_missing_robot_raises(self):
        with self.assertRaises(RuntimeError):
            self.mod.EpisodeSupervisor(FakeSupervisor({}))

    def test_send(self):
        sup, fake = self.make()
        sup.send({"type": "reset", "goal": [1.0, 2.0]})
        self.assertEqual(json.loads(fake.devices["emitter"].sent[0]), {"type": "reset", "goal": [1.0, 2.0]})

    def test_receive_and_handle(self):
        sup, fake = self.make()
        fake.devices["receiver"].queue = [
            json.dumps({"type": "status", "t": 1.0, "action": 0}),
            "garbage",
            json.dumps({"type": "episode_end", "episode": 1, "outcome": "goal", "sim_time": 12.5}),
        ]
        messages = sup.receive()
        self.assertEqual([m["type"] for m in messages], ["status", "episode_end"])
        self.assertEqual(fake.devices["receiver"].getQueueLength(), 0)
        for message in messages:
            sup.handle(message)
        self.assertEqual(sup.last_status["action"], 0)
        self.assertEqual(sup.episodes_seen, 1)


if __name__ == "__main__":
    unittest.main()
