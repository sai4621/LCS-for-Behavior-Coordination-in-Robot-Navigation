"""Sensor processing shared by the handwritten baseline and XCS controllers.

Pure Python (no Webots import) so it can be unit tested outside the simulator.

Conventions
-----------
* Angles are robot-relative radians: 0 = straight ahead, positive = LEFT,
  negative = RIGHT (same convention as ``state_encoder.encode_goal_bearing``).
* Sector order is FRONT, FRONT_LEFT, FRONT_RIGHT, LEFT, RIGHT, which is the
  order ``state_encoder.encode_state`` expects.
"""

from collections import deque
from dataclasses import dataclass
import math

from state_encoder import encode_state

SECTOR_NAMES = ("F", "FL", "FR", "L", "R")

CONFIG = {
    # Sector limits in degrees (robot-relative, + = left). Each is (low, high].
    "sectors_deg": {
        "F": (-20.0, 20.0),
        "FL": (20.0, 60.0),
        "FR": (-60.0, -20.0),
        "L": (60.0, 120.0),
        "R": (-120.0, -60.0),
    },
    # Calibration knobs: verify in Webots with a box placed beside the robot.
    # Webots orders a lidar range image left -> right, i.e. clockwise from above.
    "lidar_clockwise": True,
    # Added to every beam angle (radians) if the LiDAR is mounted rotated.
    "lidar_front_offset": 0.0,
}


def wrap_angle(angle):
    """Wrap an angle to [-pi, pi)."""
    return (angle + math.pi) % (2 * math.pi) - math.pi


def beam_angle(index, count, fov):
    """Robot-relative angle (radians, + = left) of LiDAR beam ``index``."""
    if count < 1:
        raise ValueError("count must be positive")
    full_circle = fov >= 2 * math.pi - 1e-6
    step = fov / count if full_circle else fov / max(count - 1, 1)
    offset_from_left = index * step
    angle = fov / 2 - offset_from_left
    if not CONFIG["lidar_clockwise"]:
        angle = -angle
    return wrap_angle(angle + CONFIG["lidar_front_offset"])


def _valid(distance, min_range, max_range):
    return (
        isinstance(distance, (int, float))
        and math.isfinite(distance)
        and min_range <= distance < max_range
    )


def lidar_sectors(ranges, fov, min_range, max_range):
    """Return the closest valid reading in each sector as [F, FL, FR, L, R].

    Invalid readings (inf, NaN, outside [min_range, max_range)) are ignored;
    a sector with no valid reading is reported as ``max_range`` (clear).
    """
    if not math.isfinite(max_range) or max_range <= 0:
        raise ValueError("max_range must be a positive finite number")
    limits = CONFIG["sectors_deg"]
    closest = {name: max_range for name in SECTOR_NAMES}
    count = len(ranges)
    for i, distance in enumerate(ranges):
        if not _valid(distance, min_range, max_range):
            continue
        degrees = math.degrees(beam_angle(i, count, fov))
        for name in SECTOR_NAMES:
            low, high = limits[name]
            if low < degrees <= high or (name == "F" and degrees == low):
                if distance < closest[name]:
                    closest[name] = distance
                break
    return [closest[name] for name in SECTOR_NAMES]


def nearest_reading(ranges, fov, min_range, max_range):
    """Return (distance, angle) of the closest valid reading in the full scan.

    Returns (max_range, 0.0) when no reading is valid. Used for collision
    checks and for the LiDAR orientation sanity print in the controller.
    """
    best = (max_range, 0.0)
    count = len(ranges)
    for i, distance in enumerate(ranges):
        if _valid(distance, min_range, max_range) and distance < best[0]:
            best = (distance, beam_angle(i, count, fov))
    return best


def goal_bearing(robot_xy, robot_yaw, goal_xy):
    """Angle from the robot heading to the goal (radians, + = goal on the left)."""
    dx = goal_xy[0] - robot_xy[0]
    dy = goal_xy[1] - robot_xy[1]
    return wrap_angle(math.atan2(dy, dx) - robot_yaw)


def goal_distance(robot_xy, goal_xy):
    return math.hypot(goal_xy[0] - robot_xy[0], goal_xy[1] - robot_xy[1])


def sector_for_bearing(bearing):
    """Name of the sector containing ``bearing``, or None if it is behind."""
    degrees = math.degrees(wrap_angle(bearing))
    for name in SECTOR_NAMES:
        low, high = CONFIG["sectors_deg"][name]
        if low < degrees <= high or (name == "F" and degrees == low):
            return name
    return None


class StuckDetector:
    """Flags 'stuck' when goal distance has not dropped enough within a window.

    ``update(t, distance)`` returns True if the distance at least ``window``
    seconds ago minus the current distance is below ``min_progress`` metres.
    It returns False until a full window of history exists.
    """

    def __init__(self, window=5.0, min_progress=0.05):
        if window <= 0:
            raise ValueError("window must be positive")
        self.window = float(window)
        self.min_progress = float(min_progress)
        self._history = deque()

    def reset(self):
        self._history.clear()

    def update(self, t, distance):
        self._history.append((t, distance))
        cutoff = t - self.window
        # Keep exactly one sample at or before the cutoff as the reference.
        while len(self._history) >= 2 and self._history[1][0] <= cutoff:
            self._history.popleft()
        ref_t, ref_distance = self._history[0]
        if ref_t > cutoff:
            return False
        return (ref_distance - distance) < self.min_progress


@dataclass
class Observation:
    """Everything a behavior or selector needs for one control step."""

    sectors: list          # [F, FL, FR, L, R] in metres
    goal_bearing: float    # radians, + = left
    goal_distance: float   # metres
    stuck: bool = False
    active_behavior: int = 0
    min_range: float = math.inf   # closest valid reading anywhere (collision check)
    position: tuple = None        # (x, y) world metres if known (baseline loop detection)

    @property
    def front(self):
        return self.sectors[0]

    @property
    def front_left(self):
        return self.sectors[1]

    @property
    def front_right(self):
        return self.sectors[2]

    @property
    def left(self):
        return self.sectors[3]

    @property
    def right(self):
        return self.sectors[4]

    def distance_toward_goal(self):
        """Obstacle distance in the sector the goal lies in (inf if goal is behind)."""
        name = sector_for_bearing(self.goal_bearing)
        if name is None:
            return math.inf
        return self.sectors[SECTOR_NAMES.index(name)]

    def encode(self):
        """15-bit XCS state string (delegates to the shared state encoder)."""
        return encode_state(
            list(self.sectors), self.goal_bearing, bool(self.stuck), int(self.active_behavior)
        )
