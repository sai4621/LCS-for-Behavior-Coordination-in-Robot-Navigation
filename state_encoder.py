"""15-bit XCS state encoding specified by the MSML642 project proposal.

Bit layout: F(2), FL(2), FR(2), L(2), R(2), goal bearing(2), stuck(1), active behavior(2).
The distance thresholds below are IMPLEMENTATION CHOICES, not values from the proposal.
Goal bearing is robot-relative in radians: positive left, negative right.
"""

import math

ACTIONS = (
    "GO_TO_GOAL",
    "AVOID_OBSTACLE",
    "FOLLOW_LEFT_WALL",
    "FOLLOW_RIGHT_WALL",
)

# Suggested starting thresholds (meters); coordinate with Sai and tune in Webots.
NEAR_LIMIT = 0.35
MEDIUM_LIMIT = 0.75
FAR_LIMIT = 1.50

DISTANCE_CODES = {
    "near": "00",
    "medium": "01",
    "far": "10",
    "clear": "11",
}

GOAL_CODES = {
    "ahead": "00",
    "left": "01",
    "right": "10",
    "behind": "11",
}


def encode_distance(distance):
    """Convert one LiDAR sector's distance (meters) into two bits."""
    if isinstance(distance, bool) or not isinstance(distance, (int, float)):
        raise ValueError("distance must be a number")
    if math.isnan(distance) or distance < 0:
        raise ValueError("distance must be nonnegative and not NaN")
    if distance < NEAR_LIMIT:
        return DISTANCE_CODES["near"]
    if distance < MEDIUM_LIMIT:
        return DISTANCE_CODES["medium"]
    if distance < FAR_LIMIT:
        return DISTANCE_CODES["far"]
    return DISTANCE_CODES["clear"]


def encode_goal_bearing(angle):
    """Return two bits for the goal direction relative to robot heading."""
    if isinstance(angle, bool) or not isinstance(angle, (int, float)) or not math.isfinite(angle):
        raise ValueError("goal bearing must be a finite angle in radians")
    angle = (angle + math.pi) % (2 * math.pi) - math.pi
    if -math.pi / 4 <= angle < math.pi / 4:
        return GOAL_CODES["ahead"]
    if math.pi / 4 <= angle < 3 * math.pi / 4:
        return GOAL_CODES["left"]
    if -3 * math.pi / 4 <= angle < -math.pi / 4:
        return GOAL_CODES["right"]
    return GOAL_CODES["behind"]


def encode_state(distances, goal_bearing, stuck, active_behavior):
    """Encode F, FL, FR, L, R distances + relative goal bearing + stuck + behavior.

    distances must be five values in the order FRONT, FRONT_LEFT, FRONT_RIGHT,
    LEFT, RIGHT. Missing/invalid LiDAR readings must be handled by the caller.
    stuck is True if no goal progress in the past five seconds.
    active_behavior is the behavior currently running (integer 0..3).
    """
    if len(distances) != 5:
        raise ValueError("distances must contain exactly five sector distances")
    if not isinstance(stuck, bool):
        raise ValueError("stuck must be True or False")
    if isinstance(active_behavior, bool) or not isinstance(active_behavior, int) or not 0 <= active_behavior < len(ACTIONS):
        raise ValueError("active_behavior must be an integer 0..3")

    lidar_bits = "".join(encode_distance(d) for d in distances)
    goal_bits = encode_goal_bearing(goal_bearing)
    stuck_bit = "1" if stuck else "0"
    active_bits = format(active_behavior, "02b")
    state = lidar_bits + goal_bits + stuck_bit + active_bits
    assert len(state) == 15
    return state
