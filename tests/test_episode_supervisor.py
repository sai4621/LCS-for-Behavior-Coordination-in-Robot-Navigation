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
        self.value = value if isinstance(value, str) else list(value)

    def getSFString(self):
        return self.value

    def getSFVec3f(self):
        return self.value

    def getSFVec2f(self):
        return self.value

    def getCount(self):
        return len(self.value)

    def getMFNode(self, index):
        return self.value[index]

    def setSFVec3f(self, value):
        self.value = list(value)

    def setSFRotation(self, value):
        self.value = list(value)


class FakeNode:
    def __init__(self, position, yaw=0.0, type_name="Robot", def_name="", name="solid", **fields):
        self.fields = {"translation": FakeField(position), "rotation": FakeField([0, 0, 1, yaw]), "name": FakeField(name)}
        self.fields.update({name: FakeField(value) for name, value in fields.items()})
        self.type_name = type_name
        self.def_name = def_name
        self.physics_resets = 0
        self.contacts = []
        self.tracking = None

    def enableContactPointsTracking(self, period, include_descendants=False):
        self.tracking = (period, include_descendants)

    def getContactPoints(self, include_descendants=False):
        return [types.SimpleNamespace(point=list(point), node_id=0) for point in self.contacts]

    def getTypeName(self):
        return self.type_name

    def getDef(self):
        return self.def_name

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
        self.time = 0.0

    def getTime(self):
        return self.time

    def simulationQuit(self, status):
        self.quit_status = status

    def simulationSetMode(self, mode):
        self.mode = mode

    def getBasicTimeStep(self):
        return 32.0

    def getFromDef(self, name):
        return self.nodes.get(name)

    def step(self, timestep):
        return -1

    def getRoot(self):
        return FakeNode((0, 0, 0), children=list(self.nodes.values()))

    def getDevice(self, name):
        return self.devices[name]


sys.modules.setdefault("controller", types.SimpleNamespace(Supervisor=FakeSupervisor))
spec = importlib.util.spec_from_file_location("episode_supervisor", PATH)
episode_supervisor = importlib.util.module_from_spec(spec)
spec.loader.exec_module(episode_supervisor)


def make(goal=True, episodes=0, block=False, u_shape=False, **kwargs):
    nodes = {
        "TURTLEBOT": FakeNode((-0.75, 1.59, 0.01), yaw=math.pi / 2),
        "ARENA": FakeNode((0, 0, 0), type_name="RectangleArena", floorSize=[4.0, 4.0]),
        "WALL": FakeNode((0, 0, 0.15), type_name="SolidBox", size=[0.15, 4.0, 0.3]),
    }
    if block:
        nodes["BLOCK"] = FakeNode((1.0, 1.0, 0.125), type_name="SolidBox", size=[0.15, 0.25, 0.25])
    if u_shape:  # a small U (back and two arms) that fits beside the wall in the 4 x 4 m arena
        nodes["U1"] = FakeNode((-1.2, -1.0, 0.125), type_name="SolidBox", name="trap part(1)", size=[0.08, 0.5, 0.25])
        nodes["U2"] = FakeNode((-1.0, -0.8, 0.125), type_name="SolidBox", name="trap part(2)", size=[0.4, 0.08, 0.25])
        nodes["U3"] = FakeNode((-1.0, -1.2, 0.125), type_name="SolidBox", name="trap part(3)", size=[0.4, 0.08, 0.25])
    if goal:
        nodes["GOAL"] = FakeNode((3.0, -3.08, 0.025), type_name="SolidBox", def_name="GOAL", size=[1, 1, 0.05])
    fake = FakeSupervisor(nodes)
    return episode_supervisor.EpisodeSupervisor(fake, episodes=episodes, **kwargs), fake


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


class TestQuit(unittest.TestCase):
    def test_quits_instead_of_pausing(self):
        sup, fake = make(episodes=1, quit=True)
        sup.handle(end_message(1))
        self.assertEqual(fake.quit_status, 0)
        self.assertIsNone(fake.mode)


class TestRandomStarts(unittest.TestCase):
    def test_reads_world(self):
        sup, _ = make(starts="random")
        space = sup.sampler.space
        self.assertEqual(space.arena_size, (4.0, 4.0))
        self.assertEqual(len(space.boxes), 1)
        self.assertFalse(space.connected((-1.0, 0.0), (1.0, 0.0)))

    def test_reset_uses_sampled_pair(self):
        sup, fake = make(starts="random", seed=3, min_distance=1.0)
        sup.handle(end_message(1))
        message = sent(fake)[-1]
        x, y = fake.nodes["TURTLEBOT"].fields["translation"].value[:2]
        self.assertTrue(sup.sampler.space.connected((x, y), message["goal"]))
        self.assertEqual(fake.nodes["GOAL"].fields["translation"].value[:2], message["goal"])

    def test_timeout_from_path_length(self):
        sup, fake = make(starts="random", seed=3, min_distance=1.0, timeout_factor=3.0, min_timeout=1.0)
        sup.handle(end_message(1))
        message = sent(fake)[-1]
        x, y = fake.nodes["TURTLEBOT"].fields["translation"].value[:2]
        expected = 3.0 * sup.sampler.space.path_length((x, y), message["goal"]) / 0.18
        self.assertAlmostEqual(message["timeout"], expected, delta=0.1)

    def test_world_mode_sends_no_timeout(self):
        sup, fake = make()
        sup.handle(end_message(1))
        self.assertNotIn("timeout", sent(fake)[-1])

    def test_same_seed_same_episodes(self):
        goals = []
        for _ in range(2):
            sup, fake = make(starts="random", seed=5, min_distance=1.0)
            for episode in range(3):
                sup.handle(end_message(episode + 1))
            goals.append([m["goal"] for m in sent(fake)])
        self.assertEqual(goals[0], goals[1])

    def test_world_mode_has_no_sampler(self):
        sup, _ = make()
        self.assertIsNone(sup.sampler)


class TestMap(unittest.TestCase):
    def test_map_sent_first(self):
        sup, fake = make()
        sup.run()
        message = sent(fake)[0]
        self.assertEqual(message["type"], "map")
        self.assertEqual(message["arena_size"], [4.0, 4.0])
        self.assertEqual(len(message["boxes"]), 1)

    def test_no_arena_no_map(self):
        sup, fake = make()
        del fake.nodes["ARENA"]
        sup.space = sup.free_space()
        sup.run()
        self.assertEqual(sent(fake), [])

    def test_random_needs_arena(self):
        sup, fake = make()
        del fake.nodes["ARENA"]
        with self.assertRaises(RuntimeError):
            episode_supervisor.EpisodeSupervisor(fake, starts="random")


class TestRandomBlocks(unittest.TestCase):
    def test_walls_and_blocks(self):
        sup, _ = make(block=True)
        self.assertEqual(len(sup.walls), 1)
        self.assertEqual([node for node, _ in sup.blocks], [sup.supervisor.nodes["BLOCK"]])
        self.assertEqual(len(sup.space.boxes), 2)

    def test_fixed_blocks_stay(self):
        sup, fake = make(block=True, starts="random", seed=2, min_distance=1.0)
        sup.handle(end_message(1))
        self.assertEqual(fake.nodes["BLOCK"].fields["translation"].value, [1.0, 1.0, 0.125])

    def test_blocks_move_before_each_episode(self):
        sup, fake = make(block=True, starts="random", blocks="random", seed=2, min_distance=1.0)
        block = fake.nodes["BLOCK"]
        spots = []
        for episode in range(3):
            sup.handle(end_message(episode + 1))
            spots.append(block.fields["translation"].value)
            mapped, reset = sent(fake)[-2:]
            self.assertEqual((mapped["type"], reset["type"]), ("map", "reset"))
            x, y, z = spots[-1]
            self.assertEqual(z, 0.125)
            self.assertIn([x, y], [box[:2] for box in mapped["boxes"]])
            self.assertIs(sup.sampler.space, sup.space)
            self.assertTrue(sup.space.connected(fake.nodes["TURTLEBOT"].fields["translation"].value[:2], reset["goal"]))
        self.assertEqual(block.physics_resets, 3)
        self.assertEqual(len({tuple(spot) for spot in spots}), 3)

    def test_shape_moves_as_one(self):
        sup, fake = make(u_shape=True, starts="random", blocks="random", seed=3, min_distance=0.5)
        self.assertEqual(len(sup.shapes), 1)

        def corners():
            return [fake.nodes[f"U{i}"].fields["translation"].value[:2] for i in (1, 2, 3)]

        before = corners()
        sup.handle(end_message(1))
        after = corners()
        self.assertNotEqual(before, after)
        # rigid: the distances between the parts don't change
        for i in range(3):
            for j in range(i + 1, 3):
                self.assertAlmostEqual(math.dist(before[i], before[j]), math.dist(after[i], after[j]), places=2)

    def test_same_seed_same_layouts(self):
        layouts = []
        for _ in range(2):
            sup, fake = make(block=True, starts="random", blocks="random", seed=5, min_distance=1.0)
            for episode in range(3):
                sup.handle(end_message(episode + 1))
            layouts.append([m for m in sent(fake) if m["type"] in ("map", "reset")])
        self.assertEqual(layouts[0], layouts[1])

    def test_needs_random_starts(self):
        with self.assertRaises(RuntimeError):
            make(block=True, blocks="random")


class TestGoalAndTimeout(unittest.TestCase):
    def setUp(self):
        self.sup, self.fake = make()
        self.robot = self.fake.nodes["TURTLEBOT"]
        self.fake.time = 5.0

    def move_robot(self, x, y):
        self.robot.fields["translation"].value = [x, y, 0.01]

    def test_goal_reached(self):
        self.move_robot(3.1, -3.0)  # 0.13 m away
        self.assertTrue(self.sup.check_goal())
        self.assertEqual(sent(self.fake)[-1], {"type": "reward", "done": True, "outcome": "goal"})
        self.assertEqual(self.sup.outcomes["goal"], 1)

    def test_goal_not_reached(self):
        self.move_robot(3.0, -2.7)
        self.assertFalse(self.sup.check_goal())
        self.move_robot(3.0, -2.9)  # 0.18 m, inside the old 0.25 m radius
        self.assertFalse(self.sup.check_goal())

    def test_goal_reported_once(self):
        self.move_robot(3.0, -3.08)
        self.sup.check_goal()
        self.assertFalse(self.sup.check_goal())

    def test_goal_follows_reset(self):
        self.sup.reset_episode((0.0, 0.0), 0.0, (1.0, 1.0), timeout=50.0)
        self.fake.time += 1.0
        self.move_robot(1.1, 1.0)
        self.assertTrue(self.sup.check_goal())

    def test_no_goal_until_robot_says(self):
        sup, fake = make(goal=False)
        fake.time = 5.0
        fake.nodes["TURTLEBOT"].fields["translation"].value = [0.35, 0.35, 0.01]
        self.assertFalse(sup.check_goal())
        sup.handle({"type": "episode_start", "episode": 1, "goal": [0.35, 0.35], "timeout": 120})
        self.assertTrue(sup.check_goal())

    def test_robot_goal_doesnt_override_supervisor(self):
        self.sup.handle({"type": "episode_start", "episode": 1, "goal": [0.0, 0.0], "timeout": 120})
        self.assertEqual(self.sup.goal, (3.0, -3.08))

    def test_timeout_from_robot(self):
        self.sup.handle({"type": "episode_start", "episode": 1, "goal": [3.0, -3.08], "timeout": 120})
        self.fake.time = 119.0
        self.assertFalse(self.sup.check_timeout())
        self.fake.time = 120.0
        self.assertTrue(self.sup.check_timeout())
        self.assertEqual(sent(self.fake)[-1]["outcome"], "timeout")

    def test_timeout_from_reset(self):
        self.sup.reset_episode((0.0, 0.0), 0.0, (1.0, 1.0), timeout=30.0)
        self.fake.time += 29.0
        self.assertFalse(self.sup.check_timeout())
        self.fake.time += 1.0
        self.assertTrue(self.sup.check_timeout())

    def test_nothing_after_episode_over(self):
        self.sup.handle({"type": "episode_start", "episode": 1, "goal": [3.0, -3.08], "timeout": 1})
        self.sup.check_timeout()
        self.move_robot(3.0, -3.08)
        self.assertFalse(self.sup.check_goal())

    def test_summary_counts(self):
        sup, fake = make(episodes=1)
        fake.time = 5.0
        fake.nodes["TURTLEBOT"].fields["translation"].value = [3.0, -3.08, 0.01]
        sup.check_goal()
        sup.handle(end_message(1))
        self.assertTrue(sup.finished)
        self.assertEqual(sup.outcomes, {"goal": 1, "collision": 0, "timeout": 0})


class TestCollisions(unittest.TestCase):
    def setUp(self):
        self.sup, self.fake = make()
        self.robot = self.fake.nodes["TURTLEBOT"]
        self.fake.time = 5.0

    def test_tracking_enabled(self):
        self.assertEqual(self.robot.tracking, (32, True))

    def test_floor_contacts_ignored(self):
        self.robot.contacts = [(0.1, 0.2, 0.0), (0.1, 0.3, 0.001)]
        self.assertFalse(self.sup.check_collision())
        self.assertEqual(sent(self.fake), [])

    def test_wall_contact_ends_episode(self):
        self.robot.contacts = [(0.1, 0.2, 0.0), (0.3, 0.2, 0.04)]
        self.assertTrue(self.sup.check_collision())
        self.assertEqual(sent(self.fake)[-1], {"type": "reward", "done": True, "outcome": "collision"})
        self.assertEqual(self.sup.outcomes["collision"], 1)

    def test_reported_once(self):
        self.robot.contacts = [(0.3, 0.2, 0.04)]
        self.sup.check_collision()
        self.assertFalse(self.sup.check_collision())
        self.assertEqual(len(sent(self.fake)), 1)

    def test_ignored_right_after_reset(self):
        self.sup.reset_episode()
        self.robot.contacts = [(0.3, 0.2, 0.04)]
        self.assertFalse(self.sup.check_collision())
        self.fake.time += 0.2
        self.assertTrue(self.sup.check_collision())

    def test_ignored_between_episodes(self):
        self.sup.episode_running = False
        self.robot.contacts = [(0.3, 0.2, 0.04)]
        self.assertFalse(self.sup.check_collision())


if __name__ == "__main__":
    unittest.main()
