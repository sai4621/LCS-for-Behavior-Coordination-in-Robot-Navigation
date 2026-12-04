import unittest

from decisions import HeldReward, WallMemory, keep_behavior, parse_settings, with_defaults

#        F  FL FR L  R  goal stuck active
OPEN = "11" "11" "11" "11" "11" "00" "0" "00"
TURNED = "11" "11" "11" "11" "11" "01" "0" "00"   # goal now to the left
WALL_AHEAD = "00" "11" "11" "11" "11" "00" "0" "00"
OPEN_FOLLOWING = OPEN[:13] + "10"                   # same sensed state, another active behavior


class TestParseSettings(unittest.TestCase):
    def test_split(self):
        self.assertEqual(parse_settings("gamma=0.8, hold=2,goal_reward=100,collision_reward=-50"),
                         ({"gamma": 0.8}, {"hold": 2.0, "goal_reward": 100.0, "collision_reward": -50.0}))
        self.assertEqual(parse_settings(""), ({}, {}))

    def test_bad(self):
        for text in ("hold", "speed=2", "hold=-1", "hold=soon", "memory=2"):
            with self.assertRaises(ValueError):
                parse_settings(text)

    def test_defaults_are_the_proposal(self):
        self.assertEqual(with_defaults({}), {"hold": 0.0, "goal_reward": 1000.0, "collision_reward": -500.0,
                                             "memory": 0})
        self.assertEqual(with_defaults({"hold": 2.0})["hold"], 2.0)


class TestKeepBehavior(unittest.TestCase):
    def test_no_hold_decides_every_step(self):
        self.assertFalse(keep_behavior(OPEN, OPEN, 0.5, 0.0))

    def test_holds_for_the_minimum_time(self):
        self.assertTrue(keep_behavior(TURNED, OPEN, 1.5, 2.0))
        self.assertFalse(keep_behavior(TURNED, OPEN, 2.0, 2.0))

    def test_holds_while_nothing_changes(self):
        self.assertTrue(keep_behavior(OPEN, OPEN, 30.0, 2.0))
        self.assertTrue(keep_behavior(OPEN_FOLLOWING, OPEN, 30.0, 2.0))

    def test_obstacle_ahead_ends_the_hold(self):
        self.assertFalse(keep_behavior(WALL_AHEAD, OPEN, 0.5, 2.0))
        # already near when the behavior was chosen: no new reason to decide
        self.assertTrue(keep_behavior(WALL_AHEAD, WALL_AHEAD, 0.5, 2.0))


    def test_memory_bit_change_ends_the_hold(self):
        self.assertFalse(keep_behavior(OPEN + "1", OPEN + "0", 5.0, 2.0))
        self.assertTrue(keep_behavior(OPEN + "0", OPEN + "0", 5.0, 2.0))


class TestWallMemory(unittest.TestCase):
    GO, AVOID, LEFT, RIGHT = range(4)

    def test_closer_than_where_following_started(self):
        memory = WallMemory()
        memory.chosen(self.GO, self.LEFT, 5.0)
        self.assertEqual(memory.bit(self.LEFT, 5.2), "0")
        self.assertEqual(memory.bit(self.LEFT, 4.95), "0")  # within the 0.1 m margin
        self.assertEqual(memory.bit(self.LEFT, 4.8), "1")
        memory.chosen(self.LEFT, self.LEFT, 4.8)              # keeping the same wall keeps the start
        self.assertEqual(memory.bit(self.LEFT, 4.8), "1")

    def test_resets(self):
        memory = WallMemory()
        memory.chosen(self.GO, self.LEFT, 5.0)
        memory.chosen(self.LEFT, self.RIGHT, 4.0)             # other wall: starts again
        self.assertEqual(memory.bit(self.RIGHT, 3.95), "0")
        memory.chosen(self.RIGHT, self.GO, 3.0)
        self.assertEqual(memory.bit(self.GO, 1.0), "0")       # not following
        self.assertIsNone(memory.start_distance)


class TestHeldReward(unittest.TestCase):
    def test_one_step_is_the_usual_update(self):
        held = HeldReward(0.9)
        held.add(5.0)
        self.assertEqual((held.reward, held.discount), (5.0, 0.9))

    def test_discounted_per_step(self):
        held = HeldReward(0.5)
        for r in (4.0, 4.0, 4.0):
            held.add(r)
        self.assertAlmostEqual(held.reward, 4 + 2 + 1)
        self.assertAlmostEqual(held.discount, 0.125)


if __name__ == "__main__":
    unittest.main()
