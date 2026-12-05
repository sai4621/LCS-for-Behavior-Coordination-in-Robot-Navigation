| mode | episodes | goal | collision | timeout | reward | time to goal (s) | path to goal (m) | switches |
|---|---|---|---|---|---|---|---|---|
| baseline | 150 | 84% [77%, 89%] | 0% [0%, 2%] | 16% [11%, 23%] | 1205.6 ± 504.7 | 37.2 ± 14.3 | 6.01 ± 2.33 | 6.9 ± 4.0 |
| seeded_r0 | 150 | 59% [51%, 66%] | 0% [0%, 2%] | 41% [34%, 49%] | 919.7 ± 606.6 | 46.7 ± 19.0 | 7.14 ± 2.83 | 28.1 ± 12.7 |
| seeded_r1 | 150 | 69% [62%, 76%] | 0% [0%, 2%] | 31% [24%, 38%] | 1037.4 ± 569.1 | 40.9 ± 17.7 | 6.09 ± 2.53 | 18.8 ± 10.9 |
| seeded_r2 | 150 | 80% [73%, 86%] | 0% [0%, 2%] | 20% [14%, 27%] | 1164.2 ± 515.5 | 42.6 ± 17.0 | 6.25 ± 2.31 | 24.0 ± 10.4 |
| unseeded_r0 | 150 | 75% [68%, 82%] | 8% [5%, 13%] | 17% [12%, 23%] | 1079.9 ± 606.2 | 40.1 ± 17.0 | 5.17 ± 1.97 | 9.9 ± 8.8 |
| unseeded_r1 | 150 | 57% [49%, 65%] | 10% [6%, 16%] | 33% [26%, 41%] | 818.7 ± 685.4 | 37.2 ± 17.5 | 5.13 ± 2.22 | 10.9 ± 8.2 |
| unseeded_r2 | 150 | 73% [66%, 80%] | 7% [4%, 12%] | 20% [14%, 27%] | 1046.6 ± 620.0 | 39.6 ± 16.6 | 5.54 ± 2.22 | 12.8 ± 10.3 |

Rates are shown with a 95% Wilson interval. Time and path are for episodes that reached the goal.

Across training seeds (mean ± std):

| controller | training seeds | goal | collision | timeout | reward |
|---|---|---|---|---|---|
| seeded | 3 | 69% ± 11% | 0% ± 0% | 31% ± 11% | 1040.4 ± 122.3 |
| unseeded | 3 | 69% ± 10% | 8% ± 2% | 23% ± 8% | 981.7 ± 142.2 |

- baseline vs seeded_r0 on 150 shared episodes: both reached the goal 73, only baseline 53, only seeded_r0 15, neither 9 (McNemar p = 4.12e-06)
- baseline vs seeded_r1 on 150 shared episodes: both reached the goal 83, only baseline 43, only seeded_r1 21, neither 3 (McNemar p = 0.00815)
- baseline vs seeded_r2 on 150 shared episodes: both reached the goal 105, only baseline 21, only seeded_r2 15, neither 9 (McNemar p = 0.405)
- baseline vs unseeded_r0 on 150 shared episodes: both reached the goal 98, only baseline 28, only unseeded_r0 15, neither 9 (McNemar p = 0.066)
- baseline vs unseeded_r1 on 150 shared episodes: both reached the goal 77, only baseline 49, only unseeded_r1 9, neither 15 (McNemar p = 8.96e-08)
- baseline vs unseeded_r2 on 150 shared episodes: both reached the goal 97, only baseline 29, only unseeded_r2 13, neither 11 (McNemar p = 0.0195)
- seeded_r0 vs seeded_r1 on 150 shared episodes: both reached the goal 69, only seeded_r0 19, only seeded_r1 35, neither 27 (McNemar p = 0.0402)
- seeded_r0 vs seeded_r2 on 150 shared episodes: both reached the goal 71, only seeded_r0 17, only seeded_r2 49, neither 13 (McNemar p = 0.000101)
- seeded_r0 vs unseeded_r0 on 150 shared episodes: both reached the goal 70, only seeded_r0 18, only unseeded_r0 43, neither 19 (McNemar p = 0.00187)
- seeded_r0 vs unseeded_r1 on 150 shared episodes: both reached the goal 56, only seeded_r0 32, only unseeded_r1 30, neither 32 (McNemar p = 0.899)
- seeded_r0 vs unseeded_r2 on 150 shared episodes: both reached the goal 71, only seeded_r0 17, only unseeded_r2 39, neither 23 (McNemar p = 0.00456)
- seeded_r1 vs seeded_r2 on 150 shared episodes: both reached the goal 86, only seeded_r1 18, only seeded_r2 34, neither 12 (McNemar p = 0.0365)
- seeded_r1 vs unseeded_r0 on 150 shared episodes: both reached the goal 80, only seeded_r1 24, only unseeded_r0 33, neither 13 (McNemar p = 0.289)
- seeded_r1 vs unseeded_r1 on 150 shared episodes: both reached the goal 59, only seeded_r1 45, only unseeded_r1 27, neither 19 (McNemar p = 0.0444)
- seeded_r1 vs unseeded_r2 on 150 shared episodes: both reached the goal 84, only seeded_r1 20, only unseeded_r2 26, neither 20 (McNemar p = 0.461)
- seeded_r2 vs unseeded_r0 on 150 shared episodes: both reached the goal 95, only seeded_r2 25, only unseeded_r0 18, neither 12 (McNemar p = 0.36)
- seeded_r2 vs unseeded_r1 on 150 shared episodes: both reached the goal 82, only seeded_r2 38, only unseeded_r1 4, neither 26 (McNemar p = 5.65e-08)
- seeded_r2 vs unseeded_r2 on 150 shared episodes: both reached the goal 93, only seeded_r2 27, only unseeded_r2 17, neither 13 (McNemar p = 0.174)
- unseeded_r0 vs unseeded_r1 on 150 shared episodes: both reached the goal 73, only unseeded_r0 40, only unseeded_r1 13, neither 24 (McNemar p = 0.000269)
- unseeded_r0 vs unseeded_r2 on 150 shared episodes: both reached the goal 86, only unseeded_r0 27, only unseeded_r2 24, neither 13 (McNemar p = 0.78)
- unseeded_r1 vs unseeded_r2 on 150 shared episodes: both reached the goal 68, only unseeded_r1 18, only unseeded_r2 42, neither 22 (McNemar p = 0.00267)
