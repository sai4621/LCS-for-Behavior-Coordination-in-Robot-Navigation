"""Helpers for the episode supervisor that don't need Webots."""
import json
import math
import os

ROBOT_DEF = "TURTLEBOT"
GOAL_DEF = "GOAL"
TO_ROBOT_CHANNEL = 1
FROM_ROBOT_CHANNEL = 2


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
    SUP_<KEY> environment variables override the controllerArgs.
    """
    cfg = {"episodes": "0", "starts": "world", "seed": "0", "min_distance": "2.0"}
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
    return {"episodes": episodes, "starts": cfg["starts"], "seed": int(cfg["seed"]),
            "min_distance": float(cfg["min_distance"])}


def yaw_to_rotation(yaw):
    return [0.0, 0.0, 1.0, float(yaw)]
