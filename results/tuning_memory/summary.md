| setting | XCS | goal, 2nd half of training | eval goal | eval collision | switches / episode | go-to-goal share | sensible choices | behaviors chosen | all-# share |
|---|---|---|---|---|---|---|---|---|---|
| baseline | - | - | 30% | 0% | 6.9 | 11% | - | - | - |
| hold_small | unseeded | 18% | 20% | 0% | 1.0 | 0% | 3/7 | 1 | 6% |
| hold_small | seeded | 26% | 20% | 0% | 55.4 | 28% | 3/7 | 1 | 14% |
| hold_small_memory | unseeded | 24% | 10% | 0% | 44.7 | 16% | 2/9 | 3 | 3% |
| hold_small_memory | seeded | 6% | 20% | 0% | 1.0 | 0% | 4/9 | 1 | 9% |

Settings: hold_small = hold=2,goal_reward=100,collision_reward=-50; hold_small_memory = hold=2,goal_reward=100,collision_reward=-50,memory=1

Sensible choices: what the population picks in 7 situations with an obvious answer (2 more with the memory bit) (tools/inspect_population.py). Untrained seeded XCS gets all of them. A setting that works should keep most of them, choose 3-4 different behaviors, and not be mostly the all-# rule.
