"""The four navigation behaviors shared by the baseline and XCS controllers.

Each behavior maps an ``sensors.Observation`` to a body command (v, w):
linear speed v in m/s and angular speed w in rad/s (+ = turn left).
``step(action_id, obs)`` converts that to (left, right) wheel velocities in
rad/s for the TurtleBot3 Burger.

Behaviors are stateless, so switching between them every 0.5 s decision is
safe and the XCS can pick any behavior at any time.

Action IDs (shared team interface, defined in xcs.ACTIONS):
    0 GO_TO_GOAL, 1 AVOID_OBSTACLE, 2 FOLLOW_LEFT_WALL, 3 FOLLOW_RIGHT_WALL
"""

import math

from xcs import ACTIONS

GO_TO_GOAL, AVOID_OBSTACLE, FOLLOW_LEFT_WALL, FOLLOW_RIGHT_WALL = range(4)

# TurtleBot3 Burger geometry (ROBOTIS spec / Webots proto).
WHEEL_RADIUS = 0.033      # m
AXLE_LENGTH = 0.160       # m
MAX_WHEEL_SPEED = 6.67    # rad/s (~0.22 m/s linear)

CONFIG = {
    "max_speed": 0.18,        # m/s cruise speed (below the 0.22 m/s hardware limit)
    "max_turn": 2.0,          # rad/s
    # Slow down linearly when something is ahead: 0 at stop_dist, full at slow_dist.
    "stop_dist": 0.15,
    "slow_dist": 0.50,
    # GO_TO_GOAL
    "goal_kp": 1.5,           # w = kp * bearing
    "goal_radius": 0.10,      # stop inside this distance, inside the 0.15 m goal radius
    "goal_slow_dist": 0.40,   # slow down when closer than this
    # AVOID_OBSTACLE
    "avoid_kp": 1.5,          # w = kp * (left_space - right_space)
    "avoid_backup_dist": 0.20,
    "avoid_backup_speed": -0.05,
    "avoid_creep_dist": 0.35,
    # Wall following
    "wall_target": 0.35,      # desired distance to the followed wall
    "wall_kp": 3.0,
    "wall_front_block": 0.40, # turn away from the wall if the front is closer than this
    "wall_lost": 1.00,        # wall considered lost beyond this; curve back toward it
    "wall_search_turn": 0.8,  # rad/s while searching for a lost wall
    "diag_factor": 0.7,       # diagonal sector reading * this ~ perpendicular distance
}


def _clamp(value, low, high):
    return max(low, min(high, value))


def _front_scale(obs):
    """Speed multiplier in [0, 1] based on the closest obstacle ahead."""
    ahead = min(obs.front, obs.front_left * 1.2, obs.front_right * 1.2)
    stop, slow = CONFIG["stop_dist"], CONFIG["slow_dist"]
    return _clamp((ahead - stop) / (slow - stop), 0.0, 1.0)


def to_wheels(v, w):
    """Differential-drive inverse kinematics with proportional saturation."""
    left = (v - w * AXLE_LENGTH / 2) / WHEEL_RADIUS
    right = (v + w * AXLE_LENGTH / 2) / WHEEL_RADIUS
    peak = max(abs(left), abs(right))
    if peak > MAX_WHEEL_SPEED:
        scale = MAX_WHEEL_SPEED / peak
        left, right = left * scale, right * scale
    return left, right


def go_to_goal(obs):
    """Turn toward the goal and drive forward; stop inside the goal radius."""
    if obs.goal_distance <= CONFIG["goal_radius"]:
        return 0.0, 0.0
    bearing = obs.goal_bearing
    w = _clamp(CONFIG["goal_kp"] * bearing, -CONFIG["max_turn"], CONFIG["max_turn"])
    heading_factor = max(0.0, math.cos(bearing))          # 0 when goal is sideways/behind
    near_goal = min(1.0, obs.goal_distance / CONFIG["goal_slow_dist"])
    v = CONFIG["max_speed"] * heading_factor * max(near_goal, 0.3) * _front_scale(obs)
    return v, w


def avoid_obstacle(obs):
    """Turn toward the side with more free space; back up if very close ahead."""
    left_space = min(obs.front_left, obs.left)
    right_space = min(obs.front_right, obs.right)
    w = CONFIG["avoid_kp"] * (left_space - right_space)
    if abs(w) < 1.0 and obs.front < CONFIG["slow_dist"]:
        # Symmetric blockage (e.g. facing a flat wall): commit to a turn direction.
        w = 1.0 if left_space >= right_space else -1.0
    w = _clamp(w, -CONFIG["max_turn"], CONFIG["max_turn"])
    if obs.front < CONFIG["avoid_backup_dist"]:
        v = CONFIG["avoid_backup_speed"]
    elif obs.front < CONFIG["avoid_creep_dist"]:
        v = 0.0
    else:
        v = 0.5 * CONFIG["max_speed"] * _front_scale(obs)
    return v, w


def _follow_wall(obs, side):
    """side = +1 follows a wall on the LEFT, -1 follows a wall on the RIGHT."""
    if side == 1:
        wall = min(obs.left, obs.front_left * CONFIG["diag_factor"])
    else:
        wall = min(obs.right, obs.front_right * CONFIG["diag_factor"])

    if obs.front < CONFIG["wall_front_block"]:
        # Inside corner / obstacle ahead: rotate away from the wall in place (no creeping).
        return 0.0, -side * CONFIG["max_turn"]
    if wall > CONFIG["wall_lost"]:
        # Outside corner / no wall: curve toward the wall side to find it again.
        return 0.6 * CONFIG["max_speed"], side * CONFIG["wall_search_turn"]
    error = wall - CONFIG["wall_target"]       # + = too far from the wall
    w = side * _clamp(CONFIG["wall_kp"] * error, -CONFIG["max_turn"], CONFIG["max_turn"])
    v = CONFIG["max_speed"] * max(_front_scale(obs), 0.3)
    return v, w


def follow_left_wall(obs):
    return _follow_wall(obs, side=1)


def follow_right_wall(obs):
    return _follow_wall(obs, side=-1)


BEHAVIORS = (go_to_goal, avoid_obstacle, follow_left_wall, follow_right_wall)
assert len(BEHAVIORS) == len(ACTIONS)


def command(action_id, obs):
    """Body command (v, w) for the given behavior ID."""
    if isinstance(action_id, bool) or not isinstance(action_id, int) or not 0 <= action_id < len(BEHAVIORS):
        raise ValueError(f"action_id must be an integer 0..{len(BEHAVIORS) - 1}")
    return BEHAVIORS[action_id](obs)


def step(action_id, obs):
    """Wheel velocities (left, right) in rad/s for the given behavior ID."""
    return to_wheels(*command(action_id, obs))
