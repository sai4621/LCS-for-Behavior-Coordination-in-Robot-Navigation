"""Shared reward for XCS training.

The baseline gets scored with the same function, so total_reward in the logs
can be compared between the two. Progress is measured with whatever goal
distance the caller passes in: straight-line, or along the shortest path
through the maze (see start_goal.PathDistance).

Values are the proposal's: +1000 for the goal, -500 for a collision, -1 per
decision, and a smaller positive reward for distance gained toward the goal.
A timeout ends the episode with no extra reward.
"""
import math

GOAL_REWARD = 1000.0
COLLISION_REWARD = -500.0
TIMEOUT_REWARD = 0.0
PROGRESS_SCALE = 100.0  # per m, up to ~9 per decision at cruise speed
STEP_COST = 1.0
MAX_PROGRESS = 0.2  # m per decision, the robot can only drive ~0.09 m in 0.5 s

OUTCOME_REWARDS = {"goal": GOAL_REWARD, "collision": COLLISION_REWARD, "timeout": TIMEOUT_REWARD}


def step_reward(prev_distance, distance, outcome=None, outcome_rewards=None):
    """Reward for one 0.5 s decision. outcome_rewards replaces some of OUTCOME_REWARDS, e.g. {"goal": 100.0}."""
    rewards = {**OUTCOME_REWARDS, **(outcome_rewards or {})}
    if outcome in rewards:
        return rewards[outcome]
    progress = 0.0
    if prev_distance is not None and distance is not None and math.isfinite(prev_distance) and math.isfinite(distance):
        progress = max(-MAX_PROGRESS, min(MAX_PROGRESS, prev_distance - distance))
    return PROGRESS_SCALE * progress - STEP_COST
