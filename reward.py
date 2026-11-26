"""Shared reward for XCS training.

The baseline gets scored with the same function, so total_reward in the logs
can be compared between the two. Progress is measured with whatever goal
distance the caller passes in: straight-line, or along the shortest path
through the maze (see start_goal.PathDistance).
"""
import math

GOAL_REWARD = 100.0
COLLISION_REWARD = -100.0
TIMEOUT_REWARD = -20.0
PROGRESS_SCALE = 10.0
STEP_COST = 0.1
STUCK_PENALTY = 1.0
MAX_PROGRESS = 0.2  # m per decision, the robot can only drive ~0.09 m in 0.5 s

OUTCOME_REWARDS = {"goal": GOAL_REWARD, "collision": COLLISION_REWARD, "timeout": TIMEOUT_REWARD}


def step_reward(prev_distance, distance, stuck=False, outcome=None):
    """Reward for one 0.5 s decision."""
    if outcome in OUTCOME_REWARDS:
        return OUTCOME_REWARDS[outcome]
    progress = 0.0
    if prev_distance is not None and distance is not None and math.isfinite(prev_distance) and math.isfinite(distance):
        progress = max(-MAX_PROGRESS, min(MAX_PROGRESS, prev_distance - distance))
    reward = PROGRESS_SCALE * progress - STEP_COST
    if stuck:
        reward -= STUCK_PENALTY
    return reward
