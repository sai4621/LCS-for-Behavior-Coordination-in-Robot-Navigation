import math
import unittest

import random

from start_goal import Box, FreeSpace, StartGoalSampler, group_parts, place_blocks, place_shapes


def split_arena():
    # 4x4 arena with a wall all the way across x = 0
    return FreeSpace((4.0, 4.0), [Box(0.0, 0.0, 0.0, 0.15, 4.0)])


class TestBox(unittest.TestCase):
    def test_contains(self):
        box = Box(1.0, 1.0, 0.0, 0.2, 1.0)
        self.assertTrue(box.contains((1.0, 1.4)))
        self.assertFalse(box.contains((1.2, 1.0)))
        self.assertTrue(box.contains((1.2, 1.0), margin=0.11))

    def test_rotated(self):
        box = Box(0.0, 0.0, math.pi / 2, 0.2, 2.0)
        self.assertTrue(box.contains((0.9, 0.0)))
        self.assertFalse(box.contains((0.0, 0.9)))


class TestFreeSpace(unittest.TestCase):
    def test_open_arena_is_connected(self):
        space = FreeSpace((4.0, 4.0), [])
        self.assertTrue(space.connected((-1.5, -1.5), (1.5, 1.5)))

    def test_wall_splits_regions(self):
        space = split_arena()
        self.assertFalse(space.connected((-1.0, 0.0), (1.0, 0.0)))
        self.assertTrue(space.connected((-1.0, -1.5), (-1.0, 1.5)))

    def test_gap_reconnects(self):
        space = FreeSpace((4.0, 4.0), [Box(0.0, -1.0, 0.0, 0.15, 2.0), Box(0.0, 1.6, 0.0, 0.15, 0.8)])
        self.assertTrue(space.connected((-1.0, 0.0), (1.0, 0.0)))

    def test_walls_and_boxes_not_clear(self):
        space = split_arena()
        self.assertFalse(space.is_clear((1.95, 0.5), 0.11))
        self.assertFalse(space.is_clear((0.05, 0.5), 0.11))
        self.assertTrue(space.is_clear((1.0, 0.5), 0.11))

    def test_inside_box_not_connected(self):
        space = split_arena()
        self.assertFalse(space.connected((0.0, 0.0), (1.0, 0.0)))


class TestMapMessage(unittest.TestCase):
    def test_round_trip(self):
        space = FreeSpace((4.0, 4.0), [Box(0.5, 0.0, 0.3, 0.15, 2.0)], arena_center=(1.0, 0.0))
        copy = FreeSpace.from_message(space.to_message())
        self.assertEqual(copy.passable, space.passable)


class TestDistanceField(unittest.TestCase):
    def test_goal_is_zero(self):
        space = FreeSpace((4.0, 4.0), [])
        field = space.distance_field((1.0, 1.0))
        self.assertEqual(field[space.cell((1.0, 1.0))], 0.0)

    def test_only_reachable_cells(self):
        space = split_arena()
        field = space.distance_field((1.0, 0.0))
        self.assertIn(space.cell((1.0, 1.5)), field)
        self.assertNotIn(space.cell((-1.0, 0.0)), field)


class TestPathLength(unittest.TestCase):
    def test_straight_line(self):
        space = FreeSpace((4.0, 4.0), [])
        self.assertAlmostEqual(space.path_length((-1.0, 0.0), (1.0, 0.0)), 2.0, delta=0.06)

    def test_detour_around_wall(self):
        # wall with a gap at the top: the path has to go up and back down
        space = FreeSpace((4.0, 4.0), [Box(0.0, -0.5, 0.0, 0.15, 3.0)])
        length = space.path_length((-1.0, -1.5), (1.0, -1.5))
        self.assertGreater(length, 4.5)
        self.assertLess(length, 6.5)

    def test_no_path(self):
        space = split_arena()
        self.assertIsNone(space.path_length((-1.0, 0.0), (1.0, 0.0)))
        self.assertIsNone(space.path_length((0.0, 0.0), (1.0, 0.0)))


class TestSampler(unittest.TestCase):
    def test_pairs_are_valid(self):
        space = split_arena()
        sampler = StartGoalSampler(space, seed=1, min_distance=1.5)
        for _ in range(30):
            config = sampler.sample()
            self.assertGreaterEqual(math.dist(config["start"], config["goal"]), 1.5)
            self.assertTrue(space.connected(config["start"], config["goal"]))
            self.assertTrue(space.is_clear(config["start"], 0.29))
            self.assertTrue(space.is_clear(config["goal"], 0.29))
            self.assertLessEqual(abs(config["yaw"]), math.pi)
            self.assertGreaterEqual(config["path_length"], math.dist(config["start"], config["goal"]) - 0.1)

    def test_same_seed_same_pairs(self):
        a = StartGoalSampler(split_arena(), seed=7)
        b = StartGoalSampler(split_arena(), seed=7)
        self.assertEqual([a.sample() for _ in range(5)], [b.sample() for _ in range(5)])

    def test_different_seed(self):
        a = StartGoalSampler(split_arena(), seed=1)
        b = StartGoalSampler(split_arena(), seed=2)
        self.assertNotEqual([a.sample() for _ in range(5)], [b.sample() for _ in range(5)])

    def test_too_far_apart(self):
        sampler = StartGoalSampler(FreeSpace((2.0, 2.0), []), min_distance=10.0, max_tries=50)
        with self.assertRaises(RuntimeError):
            sampler.sample()

    def test_no_room(self):
        with self.assertRaises(ValueError):
            StartGoalSampler(FreeSpace((0.5, 0.5), []))

    def test_new_layout(self):
        sampler = StartGoalSampler(split_arena(), seed=1, min_distance=1.0)
        open_space = FreeSpace((4.0, 4.0), [])
        sampler.use_space(open_space)
        self.assertIs(sampler.space, open_space)
        crossings = 0
        for _ in range(30):
            config = sampler.sample()
            crossings += (config["start"][0] < 0) != (config["goal"][0] < 0)
        self.assertGreater(crossings, 0)


class TestBlocks(unittest.TestCase):
    WALL = Box(0.0, 0.0, 0.0, 0.15, 4.0)

    def place(self, seed=0, sizes=((0.15, 0.25),) * 4):
        return place_blocks(list(sizes), [self.WALL], (4.0, 4.0), rng=random.Random(seed))

    def test_blocks_keep_their_gap(self):
        for seed in range(20):
            blocks = self.place(seed)
            self.assertEqual([(b.size_x, b.size_y) for b in blocks], [(0.15, 0.25)] * 4)
            for i, block in enumerate(blocks):
                margin = math.hypot(0.15, 0.25) / 2 + 0.5
                self.assertLessEqual(abs(block.x), 2.0 - margin)
                self.assertLessEqual(abs(block.y), 2.0 - margin)
                self.assertFalse(self.WALL.contains((block.x, block.y), margin))
                self.assertFalse(any(other.contains((block.x, block.y), margin) for other in blocks[:i]))

    def test_same_seed_same_layout(self):
        self.assertEqual(self.place(3), self.place(3))
        self.assertNotEqual(self.place(3), self.place(4))

    def test_blocks_never_cut_off_space(self):
        for seed in range(10):
            space = FreeSpace((4.0, 4.0), [self.WALL] + self.place(seed))
            self.assertEqual(len(set(space.region.values())), 2)  # still just the two sides of the wall

    def test_largest_first_keeps_input_order(self):
        sizes = [(0.15, 0.25)] * 3 + [(0.15, 1.6)] * 2
        for seed in range(20):
            blocks = place_blocks(sizes, [], (6.0, 6.0), rng=random.Random(seed))
            self.assertEqual([(b.size_x, b.size_y) for b in blocks], sizes)

    def test_open_arena_always_fits(self):
        sizes = [(0.15, 0.25)] * 8 + [(0.15, 1.0)] * 6 + [(0.15, 1.6)] * 4  # worlds/open_arena.wbt
        for seed in range(50):
            place_blocks(sizes, [], (8.0, 8.0), rng=random.Random(seed))

    def test_shapes_stay_rigid_and_apart(self):
        u_shape = [Box(-0.45, 0.0, 0.0, 0.15, 1.2), Box(0.0, 0.525, 0.0, 0.9, 0.15), Box(0.0, -0.525, 0.0, 0.9, 0.15)]
        for seed in range(20):
            shapes = place_shapes([u_shape, u_shape] + [[Box(0, 0, 0, 0.15, 0.25)]] * 6, [], (8.0, 8.0),
                                  rng=random.Random(seed))
            for placed in shapes[:2]:
                for i in range(3):
                    for j in range(i + 1, 3):
                        self.assertAlmostEqual(math.dist((placed[i].x, placed[i].y), (placed[j].x, placed[j].y)),
                                               math.dist((u_shape[i].x, u_shape[i].y), (u_shape[j].x, u_shape[j].y)),
                                               places=2)
            space = FreeSpace((8.0, 8.0), [part for parts in shapes for part in parts])
            self.assertEqual(len(set(space.region.values())), 1)  # nothing cut off, the U's inside included

    def test_group_parts(self):
        boxes = [Box(1.0, 1.0, 0.3, 0.15, 0.25), Box(2.0, 0.0, 0.0, 0.15, 1.0), Box(2.0, 1.0, 1.57, 0.15, 1.0)]
        shapes = group_parts(boxes, ["a", "u", "u"])
        self.assertEqual([indices for indices, _ in shapes], [[0], [1, 2]])
        self.assertEqual(shapes[0][1], [Box(0.0, 0.0, 0.0, 0.15, 0.25)])
        self.assertEqual([(part.x, part.y, part.yaw) for part in shapes[1][1]], [(0.0, -0.5, 0.0), (0.0, 0.5, 1.57)])

    def test_no_room(self):
        with self.assertRaises(RuntimeError):
            place_blocks([(0.4, 0.4)] * 20, [self.WALL], (4.0, 4.0), rng=random.Random(0), max_tries=50)


if __name__ == "__main__":
    unittest.main()
