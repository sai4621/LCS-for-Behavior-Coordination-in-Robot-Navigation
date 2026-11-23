import math
import unittest
from state_encoder import encode_distance, encode_goal_bearing, encode_state


class TestStateEncoder(unittest.TestCase):
    def test_distance_buckets(self):
        self.assertEqual([encode_distance(d) for d in (0.2, 0.5, 1.0, 2.0)], ["00", "01", "10", "11"])

    def test_distance_boundaries(self):
        self.assertEqual(encode_distance(0.35), "01")
        self.assertEqual(encode_distance(0.75), "10")
        self.assertEqual(encode_distance(1.5), "11")

    def test_goal_directions(self):
        for angle, expected in ((0, "00"), (math.pi / 2, "01"), (-math.pi / 2, "10"), (math.pi, "11")):
            self.assertEqual(encode_goal_bearing(angle), expected)

    def test_full_encoding(self):
        state = encode_state([0.2, 0.5, 1.0, 2.0, 0.2], math.pi / 2, False, 3)
        self.assertEqual(state, "000110110001011")
        self.assertEqual(len(state), 15)

    def test_stuck_and_action(self):
        self.assertTrue(encode_state([2] * 5, 0, True, 2).endswith("110"))

    def test_bad_inputs(self):
        for d in (-1, float('nan'), None, '0.4'):
            with self.assertRaises(ValueError):
                encode_distance(d)
        with self.assertRaises(ValueError):
            encode_goal_bearing(float('inf'))
        with self.assertRaises(ValueError):
            encode_state([1] * 4, 0, False, 0)
        with self.assertRaises(ValueError):
            encode_state([1] * 5, 0, False, 4)
        with self.assertRaises(ValueError):
            encode_state([1] * 5, 0, 0, 1)


if __name__ == '__main__':
    unittest.main()
