
from dataclasses import dataclass

ACTIONS = (
    "GO_TO_GOAL",
    "AVOID_OBSTACLE",
    "FOLLOW_LEFT_WALL",
    "FOLLOW_RIGHT_WALL",
)

@dataclass
class Classifier:
    condition: str
    action: int
    prediction: float = 0.0
    error: float = 0.0
    fitness: float = 0.01

    def matches(self, state: str) -> bool:
        if len(self.condition) != len(state):
            return False

        return all(
            rule_bit == "#" or rule_bit == state_bit
            for rule_bit, state_bit in zip(self.condition, state)
        )
