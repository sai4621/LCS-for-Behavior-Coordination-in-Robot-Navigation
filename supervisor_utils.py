"""Helpers for the episode supervisor that don't need Webots."""
import json
import math
import os

ROBOT_DEF = "TURTLEBOT"
GOAL_DEF = "GOAL"
TO_ROBOT_CHANNEL = 1
FROM_ROBOT_CHANNEL = 2
FLOOR_HEIGHT = 0.0
CONTACT_TOLERANCE = 0.005
GOAL_RADIUS = 0.15
BLOCK_HEIGHT = 0.25  # SolidBoxes this tall or shorter are loose blocks, walls are taller


def block_group(name, index):
    """Blocks named "<shape> part(<n>)" move together as one shape (an L or a U); others move alone."""
    shape, sep, _ = name.rpartition(" part(")
    return shape if sep else f"block {index}"


def encode_message(message):
    if not isinstance(message, dict) or not isinstance(message.get("type"), str):
        raise ValueError("message must be a dict with a 'type'")
    return json.dumps(message)


def decode_message(raw):
    """Returns the message dict, or None if the packet can't be parsed."""
    if isinstance(raw, (bytes, bytearray)):
        try:
            raw = raw.decode("utf-8")
        except UnicodeDecodeError:
            return None
    if not isinstance(raw, str):
        return None
    try:
        message = json.loads(raw)
    except ValueError:
        return None
    if not isinstance(message, dict) or not isinstance(message.get("type"), str):
        return None
    return message


def yaw_from_orientation(matrix):
    if len(matrix) != 9:
        raise ValueError("orientation must be a 3x3 matrix")
    return math.atan2(matrix[3], matrix[0])


def parse_args(argv):
    """episodes=N stops after N episodes (0 = keep going).
    starts=world uses the world's start pose and goal pad, starts=random samples reachable pairs.
    With random pairs each episode's timeout is timeout_factor x (shortest path / cruise speed),
    and never less than min_timeout seconds.
    quit=1 closes Webots after the last episode instead of pausing (for batch runs).
    blocks=random moves the loose blocks to new random spots every episode (needs starts=random).
    skip=N draws and throws away the first N random episodes, so episode N+1 of a seeded run can be replayed alone.
    record=<path> films the run top-down to a movie file (needs rendering, so not with --no-rendering).
    SUP_<KEY> environment variables override the controllerArgs.
    """
    cfg = {"episodes": "0", "starts": "world", "seed": "0", "min_distance": "2.0",
           "timeout_factor": "2.0", "min_timeout": "30", "quit": "0", "blocks": "fixed",
           "skip": "0", "record": ""}
    for arg in argv:
        if "=" in arg:
            key, value = arg.split("=", 1)
            cfg[key.strip().lower()] = value.strip()
    for key in list(cfg):
        if os.environ.get("SUP_" + key.upper()):
            cfg[key] = os.environ["SUP_" + key.upper()]
    episodes = int(cfg["episodes"])
    if episodes < 0:
        raise ValueError("episodes must be 0 or more")
    if cfg["starts"] not in ("world", "random"):
        raise ValueError("starts must be 'world' or 'random'")
    if cfg["blocks"] not in ("fixed", "random"):
        raise ValueError("blocks must be 'fixed' or 'random'")
    if cfg["blocks"] == "random" and cfg["starts"] != "random":
        raise ValueError("blocks=random needs starts=random")
    skip = int(cfg["skip"])
    if skip < 0:
        raise ValueError("skip must be 0 or more")
    if skip and cfg["starts"] != "random":
        raise ValueError("skip needs starts=random")
    timeout_factor, min_timeout = float(cfg["timeout_factor"]), float(cfg["min_timeout"])
    if timeout_factor <= 0 or min_timeout <= 0:
        raise ValueError("timeout_factor and min_timeout must be positive")
    return {"episodes": episodes, "starts": cfg["starts"], "seed": int(cfg["seed"]),
            "min_distance": float(cfg["min_distance"]), "timeout_factor": timeout_factor,
            "min_timeout": min_timeout, "quit": cfg["quit"].lower() in ("1", "true", "yes"),
            "blocks": cfg["blocks"], "skip": skip, "record": cfg["record"]}


def yaw_to_rotation(yaw):
    return [0.0, 0.0, 1.0, float(yaw)]


def episode_timeout(path_length, speed, factor, minimum):
    return round(max(minimum, factor * path_length / speed), 1)


def obstacle_contacts(points, floor_height=FLOOR_HEIGHT, tolerance=CONTACT_TOLERANCE):
    """Contact points that aren't the wheels or caster touching the floor."""
    return [point for point in points if point[2] > floor_height + tolerance]
