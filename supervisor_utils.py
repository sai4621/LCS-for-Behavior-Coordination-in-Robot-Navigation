"""Webots-free helpers shared by the episode Supervisor and its tests.

The Supervisor and the navigation controller talk through JSON strings over an
Emitter/Receiver pair (protocol documented in docs/navigation.md):

    Supervisor Emitter  -> channel 1 -> robot Receiver
    robot Emitter       -> channel 2 -> Supervisor Receiver
"""

import json
import math

ROBOT_DEF = "TURTLEBOT"     # DEF name of the TurtleBot3Burger in every world
GOAL_DEF = "GOAL"           # DEF name of the goal pad (optional; not every world has one)

TO_ROBOT_CHANNEL = 1
FROM_ROBOT_CHANNEL = 2


def encode_message(message):
    """Serialize a protocol message. Every message is a dict with a "type"."""
    if not isinstance(message, dict) or not isinstance(message.get("type"), str):
        raise ValueError("message must be a dict with a string 'type'")
    return json.dumps(message)


def decode_message(raw):
    """Parse a received packet. Returns the message dict, or None if it is malformed.

    Accepts str (Receiver.getString) or bytes (Receiver.getData on older Webots).
    """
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
    """Heading (rad, CCW from +x) from Webots' row-major 3x3 orientation matrix.

    Matches the InertialUnit yaw the robot controller uses, so both sides agree
    on which way the robot faces.
    """
    if len(matrix) != 9:
        raise ValueError("orientation must be a 3x3 row-major matrix (9 values)")
    return math.atan2(matrix[3], matrix[0])
