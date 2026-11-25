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
    """episodes=N stops after N episodes (0 = keep going). SUP_EPISODES overrides it."""
    cfg = {"episodes": "0"}
    for arg in argv:
        if "=" in arg:
            key, value = arg.split("=", 1)
            cfg[key.strip().lower()] = value.strip()
    if os.environ.get("SUP_EPISODES"):
        cfg["episodes"] = os.environ["SUP_EPISODES"]
    episodes = int(cfg["episodes"])
    if episodes < 0:
        raise ValueError("episodes must be 0 or more")
    return {"episodes": episodes}


def yaw_to_rotation(yaw):
    return [0.0, 0.0, 1.0, float(yaw)]
