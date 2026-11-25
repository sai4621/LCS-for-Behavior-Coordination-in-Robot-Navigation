import json
import math
import unittest

from supervisor_utils import (
    FROM_ROBOT_CHANNEL,
    TO_ROBOT_CHANNEL,
    decode_message,
    encode_message,
    yaw_from_orientation,
)


def rotation_z(angle):
    """Row-major 3x3 rotation about +z, as Webots' getOrientation returns it."""
    c, s = math.cos(angle), math.sin(angle)
    return [c, -s, 0.0, s, c, 0.0, 0.0, 0.0, 1.0]


class TestChannels(unittest.TestCase):
    def test_match_robot_devices(self):
        # The robot's Receiver is on 1 and its Emitter on 2 (worlds/*.wbt).
        self.assertEqual(TO_ROBOT_CHANNEL, 1)
        self.assertEqual(FROM_ROBOT_CHANNEL, 2)


class TestMessages(unittest.TestCase):
    def test_round_trip(self):
        message = {"type": "reset", "goal": [3.0, -3.08]}
        self.assertEqual(decode_message(encode_message(message)), message)

    def test_decodes_bytes(self):
        raw = json.dumps({"type": "status", "action": 2}).encode("utf-8")
        self.assertEqual(decode_message(raw)["action"], 2)

    def test_rejects_malformed(self):
        for raw in ("not json", "[1, 2]", '{"no_type": 1}', '{"type": 5}', b"\xff\xfe", None):
            self.assertIsNone(decode_message(raw), raw)

    def test_encode_requires_type(self):
        with self.assertRaises(ValueError):
            encode_message({"goal": [0, 0]})


class TestYaw(unittest.TestCase):
    def test_cardinal_headings(self):
        for angle in (0.0, math.pi / 2, -math.pi / 2, 3.0, -3.0):
            self.assertAlmostEqual(yaw_from_orientation(rotation_z(angle)), angle)

    def test_rejects_wrong_size(self):
        with self.assertRaises(ValueError):
            yaw_from_orientation([1.0, 0.0, 0.0])


if __name__ == "__main__":
    unittest.main()
