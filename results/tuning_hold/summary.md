| setting | XCS | goal, 2nd half of training | eval goal | eval collision | switches / episode | go-to-goal share | sensible choices | behaviors chosen | all-# share |
|---|---|---|---|---|---|---|---|---|---|
| baseline | - | - | 30% | 0% | 6.9 | 11% | - | - | - |
| hold_2 | unseeded | 18% | 20% | 0% | 1.1 | 0% | 3/7 | 1 | 4% |
| hold_2 | seeded | 8% | 20% | 0% | 2.3 | 1% | 3/7 | 1 | 10% |
| small_rewards | unseeded | 18% | 15% | 0% | 10.0 | 0% | 3/7 | 1 | 38% |
| small_rewards | seeded | 16% | 20% | 0% | 1.0 | 0% | 3/7 | 1 | 31% |
| hold_2_small_rewards | unseeded | 18% | 20% | 0% | 1.0 | 0% | 3/7 | 1 | 6% |
| hold_2_small_rewards | seeded | 26% | 20% | 0% | 55.4 | 28% | 3/7 | 1 | 14% |
| hold_2_small_rewards_specific | unseeded | 10% | 10% | 0% | 51.0 | 22% | 1/7 | 1 | 0% |
| hold_2_small_rewards_specific | seeded | 14% | 25% | 0% | 48.1 | 61% | 4/7 | 2 | 10% |

Settings: hold_2 = hold=2; small_rewards = goal_reward=100,collision_reward=-50; hold_2_small_rewards = hold=2,goal_reward=100,collision_reward=-50; hold_2_small_rewards_specific = hold=2,goal_reward=100,collision_reward=-50,wildcard_probability=0.1,mutation_probability=0.01

Sensible choices: what the population picks in 7 situations with an obvious answer (tools/inspect_population.py). Untrained seeded XCS gets all of them. A setting that works should keep most of them, choose 3-4 different behaviors, and not be mostly the all-# rule.
