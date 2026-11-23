from xcs import XCS
from state_encoder import encode_state

agent = XCS(state_length=15)

state = encode_state(
    distances=[0.2, 0.5, 1.0, 2.0, 0.2],
    goal_bearing=1.57,
    stuck=False,
    active_behavior=0
)

print("Encoded state:", state)
print("State length:", len(state))
print("Selected action:", agent.select_action(state))