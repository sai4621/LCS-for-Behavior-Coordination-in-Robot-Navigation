import math
import unittest

import sensors
from sensors import (
    Observation,
    StuckDetector,
    beam_angle,
    goal_bearing,
    goal_distance,
    lidar_sectors,
    nearest_reading,
    sector_for_bearing,
)

N = 360
FOV = 2 * math.pi
MAX_R = 3.5


def scan_with(angle_deg, distance, width_deg=4):
    """Synthetic 360-beam scan (Webots ordering) with one obstacle at angle_deg (+ = left)."""
    ranges = [math.inf] * N
    for i in range(N):
        a = math.degrees(beam_angle(i, N, FOV))
        diff = (a - angle_deg + 180) % 360 - 180
        if abs(diff) <= width_deg / 2:
            ranges[i] = distance
    return ranges


class TestBeamAngles(unittest.TestCase):
    def test_full_circle_layout(self):
        # Webots orders beams left -> right: first beam is behind, centre is ahead.
        self.assertAlmostEqual(abs(beam_angle(0, N, FOV)), math.pi)
        self.assertAlmostEqual(beam_angle(N // 2, N, FOV), 0.0)
        self.assertAlmostEqual(beam_angle(N // 4, N, FOV), math.pi / 2)    # left
        self.assertAlmostEqual(beam_angle(3 * N // 4, N, FOV), -math.pi / 2)  # right

    def test_partial_fov(self):
        self.assertAlmostEqual(beam_angle(0, 5, math.pi), math.pi / 2)
        self.assertAlmostEqual(beam_angle(4, 5, math.pi), -math.pi / 2)


class TestLidarSectors(unittest.TestCase):
    def test_each_sector(self):
        for angle, index in ((0, 0), (40, 1), (-40, 2), (90, 3), (-90, 4)):
            sectors = lidar_sectors(scan_with(angle, 0.5), FOV, 0.12, MAX_R)
            self.assertAlmostEqual(sectors[index], 0.5, msg=f"angle {angle}")
            others = [d for i, d in enumerate(sectors) if i != index]
            self.assertTrue(all(d == MAX_R for d in others), msg=f"angle {angle}: {sectors}")

    def test_behind_is_ignored(self):
        self.assertEqual(lidar_sectors(scan_with(180, 0.3), FOV, 0.12, MAX_R), [MAX_R] * 5)

    def test_invalid_readings_ignored(self):
        ranges = [math.nan] * N
        ranges[N // 2] = 0.05            # below min range
        ranges[N // 2 + 1] = 10.0        # beyond max range
        ranges[N // 2 - 1] = 0.9         # valid, front
        sectors = lidar_sectors(ranges, FOV, 0.12, MAX_R)
        self.assertAlmostEqual(sectors[0], 0.9)
        self.assertEqual(sectors[1:], [MAX_R] * 4)

    def test_closest_reading_wins(self):
        ranges = scan_with(0, 1.0, width_deg=30)
        ranges[N // 2] = 0.4
        self.assertAlmostEqual(lidar_sectors(ranges, FOV, 0.12, MAX_R)[0], 0.4)

    def test_nearest_reading(self):
        distance, angle = nearest_reading(scan_with(90, 0.3, width_deg=1), FOV, 0.12, MAX_R)
        self.assertAlmostEqual(distance, 0.3)
        self.assertAlmostEqual(math.degrees(angle), 90, delta=1)
        self.assertEqual(nearest_reading([math.inf] * N, FOV, 0.12, MAX_R), (MAX_R, 0.0))

    def test_front_offset_calibration(self):
        raw_front = scan_with(0, 0.5)      # obstacle on the sensor's own forward beam
        old = sensors.CONFIG["lidar_front_offset"]
        try:
            # Sensor mounted rotated so its forward beam actually points to the robot's left.
            sensors.CONFIG["lidar_front_offset"] = math.pi / 2
            sectors = lidar_sectors(raw_front, FOV, 0.12, MAX_R)
            self.assertAlmostEqual(sectors[3], 0.5)
            self.assertEqual(sectors[0], MAX_R)
        finally:
            sensors.CONFIG["lidar_front_offset"] = old


class TestGoal(unittest.TestCase):
    def test_bearing_signs(self):
        self.assertAlmostEqual(goal_bearing((0, 0), 0.0, (1, 0)), 0.0)
        self.assertAlmostEqual(goal_bearing((0, 0), 0.0, (0, 1)), math.pi / 2)   # left
        self.assertAlmostEqual(goal_bearing((0, 0), 0.0, (0, -1)), -math.pi / 2)  # right
        self.assertAlmostEqual(goal_bearing((0, 0), math.pi / 2, (0, 1)), 0.0)

    def test_bearing_wraps(self):
        b = goal_bearing((0, 0), math.radians(170), (-1, -0.1))
        self.assertTrue(-math.pi <= b < math.pi)
        self.assertAlmostEqual(math.degrees(b), 15.7, delta=0.5)

    def test_distance(self):
        self.assertAlmostEqual(goal_distance((1, 1), (4, 5)), 5.0)

    def test_sector_for_bearing(self):
        self.assertEqual(sector_for_bearing(0.0), "F")
        self.assertEqual(sector_for_bearing(math.radians(45)), "FL")
        self.assertEqual(sector_for_bearing(math.radians(-100)), "R")
        self.assertIsNone(sector_for_bearing(math.pi))


class TestStuckDetector(unittest.TestCase):
    def test_not_stuck_without_full_window(self):
        detector = StuckDetector(window=5.0)
        self.assertFalse(detector.update(0.0, 2.0))
        self.assertFalse(detector.update(4.9, 2.0))

    def test_stuck_when_no_progress(self):
        detector = StuckDetector(window=5.0, min_progress=0.05)
        for t in range(0, 7):
            stuck = detector.update(float(t), 2.0)
        self.assertTrue(stuck)

    def test_not_stuck_when_progressing(self):
        detector = StuckDetector(window=5.0, min_progress=0.05)
        for t in range(0, 20):
            stuck = detector.update(t * 0.5, 5.0 - 0.05 * t)
        self.assertFalse(stuck)

    def test_reset(self):
        detector = StuckDetector(window=1.0)
        detector.update(0.0, 1.0)
        detector.update(2.0, 1.0)
        detector.reset()
        self.assertFalse(detector.update(3.0, 1.0))


class TestObservation(unittest.TestCase):
    def test_encode_matches_state_encoder(self):
        obs = Observation([0.2, 0.5, 1.0, 2.0, 0.2], math.pi / 2, 3.0, False, 3)
        self.assertEqual(obs.encode(), "000110110001011")

    def test_distance_toward_goal(self):
        obs = Observation([0.3, 0.6, 0.9, 1.2, 1.5], math.radians(-90), 3.0)
        self.assertAlmostEqual(obs.distance_toward_goal(), 1.5)
        obs.goal_bearing = math.pi
        self.assertEqual(obs.distance_toward_goal(), math.inf)


if __name__ == "__main__":
    unittest.main()
