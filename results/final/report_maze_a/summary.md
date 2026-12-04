| mode | episodes | goal | collision | timeout | reward | time to goal (s) | path to goal (m) | switches |
|---|---|---|---|---|---|---|---|---|
| baseline | 50 | 46% [33%, 60%] | 0% [0%, 7%] | 54% [40%, 67%] | 695.5 ± 1166.1 | 75.0 ± 56.4 | 12.37 ± 9.34 | 7.7 ± 5.3 |
| seeded_r0 | 50 | 14% [7%, 26%] | 0% [0%, 7%] | 86% [74%, 93%] | 283.7 ± 766.0 | 59.2 ± 44.9 | 9.71 ± 7.80 | 1.0 ± 0.0 |
| seeded_r1 | 50 | 14% [7%, 26%] | 0% [0%, 7%] | 86% [74%, 93%] | 281.8 ± 767.2 | 59.2 ± 44.9 | 9.71 ± 7.80 | 1.0 ± 0.0 |
| seeded_r2 | 50 | 14% [7%, 26%] | 0% [0%, 7%] | 86% [74%, 93%] | 265.9 ± 938.1 | 80.9 ± 58.4 | 13.62 ± 9.94 | 1.0 ± 0.0 |
| unseeded_r0 | 50 | 0% [0%, 7%] | 0% [0%, 7%] | 100% [93%, 100%] | -105.1 ± 312.0 | - | - | 18.9 ± 11.4 |
| unseeded_r1 | 50 | 14% [7%, 26%] | 0% [0%, 7%] | 86% [74%, 93%] | 281.8 ± 767.2 | 59.2 ± 44.9 | 9.71 ± 7.80 | 1.0 ± 0.0 |
| unseeded_r2 | 50 | 14% [7%, 26%] | 0% [0%, 7%] | 86% [74%, 93%] | 281.8 ± 767.2 | 59.2 ± 44.9 | 9.71 ± 7.80 | 1.0 ± 0.0 |

Rates are shown with a 95% Wilson interval. Time and path are for episodes that reached the goal.

Across training seeds (mean ± std):

| controller | training seeds | goal | collision | timeout | reward |
|---|---|---|---|---|---|
| seeded | 3 | 14% ± 0% | 0% ± 0% | 86% ± 0% | 277.2 ± 9.8 |
| unseeded | 3 | 9% ± 8% | 0% ± 0% | 91% ± 8% | 152.9 ± 223.4 |

- baseline vs seeded_r0 on 50 shared episodes: both reached the goal 5, only baseline 18, only seeded_r0 2, neither 25 (McNemar p = 0.000402)
- baseline vs seeded_r1 on 50 shared episodes: both reached the goal 5, only baseline 18, only seeded_r1 2, neither 25 (McNemar p = 0.000402)
- baseline vs seeded_r2 on 50 shared episodes: both reached the goal 5, only baseline 18, only seeded_r2 2, neither 25 (McNemar p = 0.000402)
- baseline vs unseeded_r0 on 50 shared episodes: both reached the goal 0, only baseline 23, only unseeded_r0 0, neither 27 (McNemar p = 2.38e-07)
- baseline vs unseeded_r1 on 50 shared episodes: both reached the goal 5, only baseline 18, only unseeded_r1 2, neither 25 (McNemar p = 0.000402)
- baseline vs unseeded_r2 on 50 shared episodes: both reached the goal 5, only baseline 18, only unseeded_r2 2, neither 25 (McNemar p = 0.000402)
- seeded_r0 vs seeded_r1 on 50 shared episodes: both reached the goal 7, only seeded_r0 0, only seeded_r1 0, neither 43 (McNemar p = 1)
- seeded_r0 vs seeded_r2 on 50 shared episodes: both reached the goal 1, only seeded_r0 6, only seeded_r2 6, neither 37 (McNemar p = 1)
- seeded_r0 vs unseeded_r0 on 50 shared episodes: both reached the goal 0, only seeded_r0 7, only unseeded_r0 0, neither 43 (McNemar p = 0.0156)
- seeded_r0 vs unseeded_r1 on 50 shared episodes: both reached the goal 7, only seeded_r0 0, only unseeded_r1 0, neither 43 (McNemar p = 1)
- seeded_r0 vs unseeded_r2 on 50 shared episodes: both reached the goal 7, only seeded_r0 0, only unseeded_r2 0, neither 43 (McNemar p = 1)
- seeded_r1 vs seeded_r2 on 50 shared episodes: both reached the goal 1, only seeded_r1 6, only seeded_r2 6, neither 37 (McNemar p = 1)
- seeded_r1 vs unseeded_r0 on 50 shared episodes: both reached the goal 0, only seeded_r1 7, only unseeded_r0 0, neither 43 (McNemar p = 0.0156)
- seeded_r1 vs unseeded_r1 on 50 shared episodes: both reached the goal 7, only seeded_r1 0, only unseeded_r1 0, neither 43 (McNemar p = 1)
- seeded_r1 vs unseeded_r2 on 50 shared episodes: both reached the goal 7, only seeded_r1 0, only unseeded_r2 0, neither 43 (McNemar p = 1)
- seeded_r2 vs unseeded_r0 on 50 shared episodes: both reached the goal 0, only seeded_r2 7, only unseeded_r0 0, neither 43 (McNemar p = 0.0156)
- seeded_r2 vs unseeded_r1 on 50 shared episodes: both reached the goal 1, only seeded_r2 6, only unseeded_r1 6, neither 37 (McNemar p = 1)
- seeded_r2 vs unseeded_r2 on 50 shared episodes: both reached the goal 1, only seeded_r2 6, only unseeded_r2 6, neither 37 (McNemar p = 1)
- unseeded_r0 vs unseeded_r1 on 50 shared episodes: both reached the goal 0, only unseeded_r0 0, only unseeded_r1 7, neither 43 (McNemar p = 0.0156)
- unseeded_r0 vs unseeded_r2 on 50 shared episodes: both reached the goal 0, only unseeded_r0 0, only unseeded_r2 7, neither 43 (McNemar p = 0.0156)
- unseeded_r1 vs unseeded_r2 on 50 shared episodes: both reached the goal 7, only unseeded_r1 0, only unseeded_r2 0, neither 43 (McNemar p = 1)
