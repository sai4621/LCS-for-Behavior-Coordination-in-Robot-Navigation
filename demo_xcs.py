"""Minimal standalone learning demonstration (not a Webots navigation test)."""
from xcs import ACTIONS, XCS

agent = XCS(state_length=5, seed=42, ga_threshold=10)
for episode in range(50):
    state = "01101"  # synthetic observation, NOT a real LiDAR reading
    action = agent.select_action(state)
    # Synthetic environment: action 1 is rewarded; this tests the learning pipeline.
    reward = 10.0 if action == 1 else -1.0
    agent.update(state, action, reward, next_state=None, done=True)

agent.save("xcs_demo_model.json")
print("Learned predictions:", agent.prediction_array(agent.get_match_set("01101")))
print("Selected greedy action:", ACTIONS[agent.select_action("01101", explore=False)])
print("Rules:", len(agent.population))
print("Saved xcs_demo_model.json")
