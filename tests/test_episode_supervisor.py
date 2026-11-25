import importlib.util
import json
import math
import sys
import types
import unittest
from pathlib import Path

PATH = Path(__file__).resolve().parents[1] / "controllers" / "episode_supervisor" / "episode_supervisor.py"


class FakeField:
    def __init__(self, value):
        self.value = list(value)

    def getSFVec3f(self):
        return self.value

    def setSFVec3f(self, value):
        self.value = list(value)

    def setSFRotation(self, value):
        self.value = list(value)


class FakeNode:
    def __init__(self, position, yaw=0.0):
        self.fields = {"translation": FakeField(position), "rotation": FakeField([0, 0, 1, yaw])}
        self.physics_resets = 0

    def getField(self, name):
        return self.fields[name]

    def getPosition(self):
        return self.fields["translation"].value

    def getOrientation(self):
        yaw = self.fields["rotation"].value[3]
        c, s = math.cos(yaw), math.sin(yaw)
        return [c, -s, 0, s, c, 0, 0, 0, 1]

    def resetPhysics(self):
        self.physics_resets += 1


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
    SIMULATION_MODE_PAUSE = 0

    def __init__(self, nodes):
        self.nodes = nodes
        self.devices = {"emitter": FakeDevice(), "receiver": FakeDevice()}
        self.mode = None

    def simulationSetMode(self, mode):
        self.mode = mode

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


def make(goal=True, episodes=0):
    nodes = {"TURTLEBOT": FakeNode((-0.75, 1.59, 0.01), yaw=math.pi / 2)}
    if goal:
        nodes["GOAL"] = FakeNode((3.0, -3.08, 0.025))
    fake = FakeSupervisor(nodes)
    return episode_supervisor.EpisodeSupervisor(fake, episodes=episodes), fake


def sent(fake):
    return [json.loads(data) for data in fake.devices["emitter"].sent]


def end_message(episode):
    return {"type": "episode_end", "episode": episode, "outcome": "timeout", "sim_time": 120.0}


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


class TestResets(unittest.TestCase):
    def test_reset_to_start(self):
        sup, fake = make()
        robot = fake.nodes["TURTLEBOT"]
        robot.fields["translation"].value = [2.0, -1.0, 0.01]
        robot.fields["rotation"].value = [0, 0, 1, 0.3]
        sup.reset_episode()
        self.assertEqual(robot.fields["translation"].value, [-0.75, 1.59, 0.01])
        self.assertAlmostEqual(robot.fields["rotation"].value[3], math.pi / 2)
        self.assertEqual(robot.physics_resets, 1)
        self.assertEqual(sent(fake)[-1], {"type": "reset", "goal": [3.0, -3.08]})

    def test_reset_to_new_pose_and_goal(self):
        sup, fake = make()
        sup.reset_episode(start=(1.0, 2.0), yaw=-1.0, goal=(0.5, 0.5))
        self.assertEqual(fake.nodes["TURTLEBOT"].fields["translation"].value, [1.0, 2.0, 0.01])
        self.assertEqual(fake.nodes["TURTLEBOT"].fields["rotation"].value, [0, 0, 1, -1.0])
        self.assertEqual(fake.nodes["GOAL"].fields["translation"].value, [0.5, 0.5, 0.025])
        self.assertEqual(sent(fake)[-1]["goal"], [0.5, 0.5])

    def test_reset_without_goal_pad(self):
        sup, fake = make(goal=False)
        sup.reset_episode()
        self.assertEqual(sent(fake)[-1], {"type": "reset"})

    def test_episode_end_triggers_reset(self):
        sup, fake = make()
        sup.handle(end_message(1))
        self.assertEqual(sent(fake)[-1]["type"], "reset")
        self.assertFalse(sup.finished)

    def test_stops_after_episode_limit(self):
        sup, fake = make(episodes=2)
        sup.handle(end_message(1))
        sup.handle(end_message(2))
        self.assertEqual([m["type"] for m in sent(fake)], ["reset"])
        self.assertTrue(sup.finished)
        self.assertEqual(fake.mode, FakeSupervisor.SIMULATION_MODE_PAUSE)


if __name__ == "__main__":
    unittest.main()
