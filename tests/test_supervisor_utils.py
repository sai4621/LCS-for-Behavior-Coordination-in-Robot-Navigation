import json
import math
import unittest

import os
from unittest import mock

from supervisor_utils import (
    decode_message,
    encode_message,
    episode_timeout,
    obstacle_contacts,
    parse_args,
    yaw_from_orientation,
    yaw_to_rotation,
)


def rotation_z(angle):
    c, s = math.cos(angle), math.sin(angle)
    return [c, -s, 0, s, c, 0, 0, 0, 1]


class TestMessages(unittest.TestCase):
    def test_round_trip(self):
        message = {"type": "reset", "goal": [3.0, -3.08]}
        self.assertEqual(decode_message(encode_message(message)), message)

    def test_bytes(self):
        raw = json.dumps({"type": "status", "action": 2}).encode()
        self.assertEqual(decode_message(raw)["action"], 2)

    def test_bad_messages(self):
        for raw in ("not json", "[1, 2]", '{"x": 1}', '{"type": 5}', b"\xff\xfe", None):
            self.assertIsNone(decode_message(raw))

    def test_encode_needs_type(self):
        with self.assertRaises(ValueError):
            encode_message({"goal": [0, 0]})


class TestYaw(unittest.TestCase):
    def test_yaw(self):
        for angle in (0.0, math.pi / 2, -math.pi / 2, 3.0, -3.0):
            self.assertAlmostEqual(yaw_from_orientation(rotation_z(angle)), angle)

    def test_wrong_size(self):
        with self.assertRaises(ValueError):
            yaw_from_orientation([1, 0, 0])


class TestArgs(unittest.TestCase):
    def test_default(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual(parse_args([]), {"episodes": 0, "starts": "world", "seed": 0, "min_distance": 2.0,
                                              "timeout_factor": 2.0, "min_timeout": 30.0, "quit": False,
                                              "blocks": "fixed", "skip": 0, "record": ""})

    def test_quit(self):
        with mock.patch.dict(os.environ, {"SUP_QUIT": "1"}, clear=True):
            self.assertTrue(parse_args([])["quit"])

    def test_random_starts(self):
        with mock.patch.dict(os.environ, {"SUP_SEED": "4"}, clear=True):
            cfg = parse_args(["starts=random", "seed=1", "min_distance=3"])
        self.assertEqual((cfg["starts"], cfg["seed"], cfg["min_distance"]), ("random", 4, 3.0))

    def test_bad_starts(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(ValueError):
                parse_args(["starts=somewhere"])

    def test_random_blocks(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual(parse_args(["starts=random", "blocks=random"])["blocks"], "random")
            with self.assertRaises(ValueError):
                parse_args(["starts=random", "blocks=shuffled"])
            with self.assertRaises(ValueError):
                parse_args(["blocks=random"])

    def test_skip(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual(parse_args(["starts=random", "skip=89"])["skip"], 89)
            with self.assertRaises(ValueError):
                parse_args(["skip=3"])
            with self.assertRaises(ValueError):
                parse_args(["starts=random", "skip=-1"])

    def test_episodes(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual(parse_args(["episodes=5"])["episodes"], 5)

    def test_env_wins(self):
        with mock.patch.dict(os.environ, {"SUP_EPISODES": "3"}):
            self.assertEqual(parse_args(["episodes=5"])["episodes"], 3)

    def test_negative(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(ValueError):
                parse_args(["episodes=-1"])

    def test_yaw_round_trip(self):
        rotation = yaw_to_rotation(1.2)
        c, s = math.cos(rotation[3]), math.sin(rotation[3])
        self.assertAlmostEqual(yaw_from_orientation([c, -s, 0, s, c, 0, 0, 0, 1]), 1.2)


class TestTimeout(unittest.TestCase):
    def test_scales_with_path(self):
        self.assertEqual(episode_timeout(9.0, 0.18, 2.0, 30.0), 100.0)

    def test_minimum(self):
        self.assertEqual(episode_timeout(1.0, 0.18, 2.0, 30.0), 30.0)

    def test_bad_args(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(ValueError):
                parse_args(["timeout_factor=0"])


class TestContacts(unittest.TestCase):
    def test_floor_filtered(self):
        points = [(0, 0, 0.0), (0, 0, 0.004), (0, 0, 0.006), (0, 0, 0.1)]
        self.assertEqual(obstacle_contacts(points), [(0, 0, 0.006), (0, 0, 0.1)])


if __name__ == "__main__":
    unittest.main()
