| setting | XCS | goal, 2nd half of training | eval goal | eval collision | switches / episode | go-to-goal share | sensible choices | behaviors chosen | all-# share |
|---|---|---|---|---|---|---|---|---|---|
| baseline | - | - | 75% | 0% | 8.3 | 45% | - | - | - |
| hold_small | unseeded | 52% | 60% | 0% | 21.8 | 47% | 4/7 | 2 | 1% |
| hold_small | seeded | 52% | 25% | 15% | 15.8 | 75% | 3/7 | 1 | 0% |
| hold_small_memory | unseeded | 50% | 40% | 10% | 7.0 | 88% | 4/9 | 2 | 1% |
| hold_small_memory | seeded | 38% | 65% | 0% | 30.6 | 44% | 5/9 | 4 | 3% |

Settings: hold_small = hold=2,goal_reward=100,collision_reward=-50; hold_small_memory = hold=2,goal_reward=100,collision_reward=-50,memory=1

Sensible choices: what the population picks in 7 situations with an obvious answer (2 more with the memory bit) (tools/inspect_population.py). Untrained seeded XCS gets all of them. A setting that works should keep most of them, choose 3-4 different behaviors, and not be mostly the all-# rule.
