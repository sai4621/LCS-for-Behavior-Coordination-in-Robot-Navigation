"""Helpers for the episode supervisor that don't need Webots."""
import json
import math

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
