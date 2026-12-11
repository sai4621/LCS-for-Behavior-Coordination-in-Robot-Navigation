| setting | XCS | goal, 2nd half of training | eval goal | eval collision | switches / episode | go-to-goal share | sensible choices | behaviors chosen | all-# share |
|---|---|---|---|---|---|---|---|---|---|
| baseline | - | - | 30% | 0% | 6.9 | 11% | - | - | - |
| default | unseeded | 16% | 5% | 0% | 189.7 | 0% | 2/7 | 3 | 37% |
| default | seeded | 6% | 20% | 0% | 1.0 | 0% | 3/7 | 1 | 33% |
| specific | unseeded | 14% | 20% | 0% | 161.5 | 20% | 1/7 | 1 | 0% |
| specific | seeded | 14% | 20% | 0% | 3.0 | 0% | 3/7 | 1 | 64% |
| gamma_0.8 | unseeded | 12% | 15% | 15% | 0.0 | 100% | 3/7 | 1 | 27% |
| gamma_0.8 | seeded | 16% | 15% | 15% | 0.6 | 100% | 2/7 | 2 | 24% |
| specific_gamma_0.8 | unseeded | 12% | 25% | 0% | 141.1 | 22% | 1/7 | 2 | 0% |
| specific_gamma_0.8 | seeded | 8% | 15% | 15% | 0.0 | 100% | 3/7 | 1 | 40% |

Settings: default = defaults; specific = wildcard_probability=0.1,mutation_probability=0.01; gamma_0.8 = gamma=0.8; specific_gamma_0.8 = wildcard_probability=0.1,mutation_probability=0.01,gamma=0.8

Sensible choices: what the population picks in 7 situations with an obvious answer (tools/inspect_population.py). Untrained seeded XCS gets all of them. A setting that works should keep most of them, choose 3-4 different behaviors, and not be mostly the all-# rule.
