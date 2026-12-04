| mode | episodes | goal | collision | timeout | reward | time to goal (s) | path to goal (m) | switches |
|---|---|---|---|---|---|---|---|---|
| baseline | 50 | 48% [35%, 61%] | 0% [0%, 7%] | 52% [39%, 65%] | 656.0 ± 863.3 | 42.3 ± 32.4 | 6.99 ± 5.39 | 6.7 ± 4.8 |
| seeded_r0 | 50 | 14% [7%, 26%] | 0% [0%, 7%] | 86% [74%, 93%] | 263.1 ± 662.1 | 82.6 ± 42.3 | 13.49 ± 7.12 | 1.0 ± 0.0 |
| seeded_r1 | 50 | 14% [7%, 26%] | 0% [0%, 7%] | 86% [74%, 93%] | 263.1 ± 662.1 | 82.6 ± 42.3 | 13.49 ± 7.12 | 1.0 ± 0.0 |
| seeded_r2 | 50 | 4% [1%, 13%] | 0% [0%, 7%] | 96% [87%, 99%] | 14.6 ± 403.4 | 28.6 ± 3.0 | 4.86 ± 0.58 | 1.0 ± 0.0 |
| unseeded_r0 | 50 | 2% [0%, 10%] | 0% [0%, 7%] | 98% [90%, 100%] | -61.5 ± 265.4 | 26.4 ± 0.0 | 2.67 ± 0.00 | 16.2 ± 12.6 |
| unseeded_r1 | 50 | 14% [7%, 26%] | 0% [0%, 7%] | 86% [74%, 93%] | 263.1 ± 662.1 | 82.6 ± 42.3 | 13.49 ± 7.12 | 1.0 ± 0.0 |
| unseeded_r2 | 50 | 14% [7%, 26%] | 0% [0%, 7%] | 86% [74%, 93%] | 263.1 ± 662.1 | 82.6 ± 42.3 | 13.49 ± 7.12 | 1.0 ± 0.0 |

Rates are shown with a 95% Wilson interval. Time and path are for episodes that reached the goal.

Across training seeds (mean ± std):

| controller | training seeds | goal | collision | timeout | reward |
|---|---|---|---|---|---|
| seeded | 3 | 11% ± 6% | 0% ± 0% | 89% ± 6% | 180.2 ± 143.4 |
| unseeded | 3 | 10% ± 7% | 0% ± 0% | 90% ± 7% | 154.9 ± 187.4 |

- baseline vs seeded_r0 on 50 shared episodes: both reached the goal 4, only baseline 20, only seeded_r0 3, neither 23 (McNemar p = 0.000488)
- baseline vs seeded_r1 on 50 shared episodes: both reached the goal 4, only baseline 20, only seeded_r1 3, neither 23 (McNemar p = 0.000488)
- baseline vs seeded_r2 on 50 shared episodes: both reached the goal 2, only baseline 22, only seeded_r2 0, neither 26 (McNemar p = 4.77e-07)
- baseline vs unseeded_r0 on 50 shared episodes: both reached the goal 1, only baseline 23, only unseeded_r0 0, neither 26 (McNemar p = 2.38e-07)
- baseline vs unseeded_r1 on 50 shared episodes: both reached the goal 4, only baseline 20, only unseeded_r1 3, neither 23 (McNemar p = 0.000488)
- baseline vs unseeded_r2 on 50 shared episodes: both reached the goal 4, only baseline 20, only unseeded_r2 3, neither 23 (McNemar p = 0.000488)
- seeded_r0 vs seeded_r1 on 50 shared episodes: both reached the goal 7, only seeded_r0 0, only seeded_r1 0, neither 43 (McNemar p = 1)
- seeded_r0 vs seeded_r2 on 50 shared episodes: both reached the goal 0, only seeded_r0 7, only seeded_r2 2, neither 41 (McNemar p = 0.18)
- seeded_r0 vs unseeded_r0 on 50 shared episodes: both reached the goal 0, only seeded_r0 7, only unseeded_r0 1, neither 42 (McNemar p = 0.0703)
- seeded_r0 vs unseeded_r1 on 50 shared episodes: both reached the goal 7, only seeded_r0 0, only unseeded_r1 0, neither 43 (McNemar p = 1)
- seeded_r0 vs unseeded_r2 on 50 shared episodes: both reached the goal 7, only seeded_r0 0, only unseeded_r2 0, neither 43 (McNemar p = 1)
- seeded_r1 vs seeded_r2 on 50 shared episodes: both reached the goal 0, only seeded_r1 7, only seeded_r2 2, neither 41 (McNemar p = 0.18)
- seeded_r1 vs unseeded_r0 on 50 shared episodes: both reached the goal 0, only seeded_r1 7, only unseeded_r0 1, neither 42 (McNemar p = 0.0703)
- seeded_r1 vs unseeded_r1 on 50 shared episodes: both reached the goal 7, only seeded_r1 0, only unseeded_r1 0, neither 43 (McNemar p = 1)
- seeded_r1 vs unseeded_r2 on 50 shared episodes: both reached the goal 7, only seeded_r1 0, only unseeded_r2 0, neither 43 (McNemar p = 1)
- seeded_r2 vs unseeded_r0 on 50 shared episodes: both reached the goal 0, only seeded_r2 2, only unseeded_r0 1, neither 47 (McNemar p = 1)
- seeded_r2 vs unseeded_r1 on 50 shared episodes: both reached the goal 0, only seeded_r2 2, only unseeded_r1 7, neither 41 (McNemar p = 0.18)
- seeded_r2 vs unseeded_r2 on 50 shared episodes: both reached the goal 0, only seeded_r2 2, only unseeded_r2 7, neither 41 (McNemar p = 0.18)
- unseeded_r0 vs unseeded_r1 on 50 shared episodes: both reached the goal 0, only unseeded_r0 1, only unseeded_r1 7, neither 42 (McNemar p = 0.0703)
- unseeded_r0 vs unseeded_r2 on 50 shared episodes: both reached the goal 0, only unseeded_r0 1, only unseeded_r2 7, neither 42 (McNemar p = 0.0703)
- unseeded_r1 vs unseeded_r2 on 50 shared episodes: both reached the goal 7, only unseeded_r1 0, only unseeded_r2 0, neither 43 (McNemar p = 1)
