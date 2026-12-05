| mode | episodes | goal | collision | timeout | reward | time to goal (s) | path to goal (m) | switches |
|---|---|---|---|---|---|---|---|---|
| baseline | 150 | 82% [75%, 87%] | 0% [0%, 2%] | 18% [13%, 25%] | 1170.3 ± 566.1 | 37.1 ± 16.6 | 6.01 ± 2.63 | 6.4 ± 4.5 |
| seeded_r0 | 150 | 55% [47%, 63%] | 0% [0%, 2%] | 45% [37%, 53%] | 840.4 ± 627.7 | 43.9 ± 18.3 | 6.70 ± 2.72 | 28.7 ± 12.1 |
| seeded_r1 | 150 | 72% [64%, 79%] | 0% [0%, 2%] | 28% [21%, 36%] | 1044.8 ± 598.7 | 41.0 ± 17.2 | 6.19 ± 2.46 | 18.7 ± 11.4 |
| seeded_r2 | 150 | 81% [74%, 86%] | 0% [0%, 2%] | 19% [14%, 26%] | 1146.1 ± 535.3 | 39.3 ± 15.0 | 5.85 ± 2.14 | 23.7 ± 12.6 |
| unseeded_r0 | 150 | 75% [68%, 82%] | 4% [2%, 8%] | 21% [15%, 28%] | 1068.7 ± 620.6 | 38.3 ± 17.2 | 5.00 ± 1.94 | 9.2 ± 12.0 |
| unseeded_r1 | 150 | 62% [54%, 69%] | 7% [4%, 13%] | 31% [24%, 38%] | 872.3 ± 677.1 | 34.7 ± 16.2 | 4.87 ± 2.04 | 9.8 ± 9.0 |
| unseeded_r2 | 150 | 77% [70%, 83%] | 3% [1%, 7%] | 20% [14%, 27%] | 1110.9 ± 580.5 | 38.0 ± 16.4 | 5.42 ± 2.18 | 12.8 ± 11.9 |

Rates are shown with a 95% Wilson interval. Time and path are for episodes that reached the goal.

Across training seeds (mean ± std):

| controller | training seeds | goal | collision | timeout | reward |
|---|---|---|---|---|---|
| seeded | 3 | 69% ± 13% | 0% ± 0% | 31% ± 13% | 1010.5 ± 155.7 |
| unseeded | 3 | 72% ± 8% | 5% ± 2% | 24% ± 6% | 1017.3 ± 127.3 |

- baseline vs seeded_r0 on 150 shared episodes: both reached the goal 69, only baseline 54, only seeded_r0 14, neither 13 (McNemar p = 1.11e-06)
- baseline vs seeded_r1 on 150 shared episodes: both reached the goal 95, only baseline 28, only seeded_r1 13, neither 14 (McNemar p = 0.0275)
- baseline vs seeded_r2 on 150 shared episodes: both reached the goal 104, only baseline 19, only seeded_r2 17, neither 10 (McNemar p = 0.868)
- baseline vs unseeded_r0 on 150 shared episodes: both reached the goal 97, only baseline 26, only unseeded_r0 16, neither 11 (McNemar p = 0.164)
- baseline vs unseeded_r1 on 150 shared episodes: both reached the goal 82, only baseline 41, only unseeded_r1 11, neither 16 (McNemar p = 3.59e-05)
- baseline vs unseeded_r2 on 150 shared episodes: both reached the goal 101, only baseline 22, only unseeded_r2 15, neither 12 (McNemar p = 0.324)
- seeded_r0 vs seeded_r1 on 150 shared episodes: both reached the goal 69, only seeded_r0 14, only seeded_r1 39, neither 28 (McNemar p = 0.000802)
- seeded_r0 vs seeded_r2 on 150 shared episodes: both reached the goal 70, only seeded_r0 13, only seeded_r2 51, neither 16 (McNemar p = 1.88e-06)
- seeded_r0 vs unseeded_r0 on 150 shared episodes: both reached the goal 70, only seeded_r0 13, only unseeded_r0 43, neither 24 (McNemar p = 7.33e-05)
- seeded_r0 vs unseeded_r1 on 150 shared episodes: both reached the goal 59, only seeded_r0 24, only unseeded_r1 34, neither 33 (McNemar p = 0.237)
- seeded_r0 vs unseeded_r2 on 150 shared episodes: both reached the goal 70, only seeded_r0 13, only unseeded_r2 46, neither 21 (McNemar p = 1.92e-05)
- seeded_r1 vs seeded_r2 on 150 shared episodes: both reached the goal 90, only seeded_r1 18, only seeded_r2 31, neither 11 (McNemar p = 0.0854)
- seeded_r1 vs unseeded_r0 on 150 shared episodes: both reached the goal 90, only seeded_r1 18, only unseeded_r0 23, neither 19 (McNemar p = 0.533)
- seeded_r1 vs unseeded_r1 on 150 shared episodes: both reached the goal 72, only seeded_r1 36, only unseeded_r1 21, neither 21 (McNemar p = 0.0627)
- seeded_r1 vs unseeded_r2 on 150 shared episodes: both reached the goal 98, only seeded_r1 10, only unseeded_r2 18, neither 24 (McNemar p = 0.185)
- seeded_r2 vs unseeded_r0 on 150 shared episodes: both reached the goal 96, only seeded_r2 25, only unseeded_r0 17, neither 12 (McNemar p = 0.28)
- seeded_r2 vs unseeded_r1 on 150 shared episodes: both reached the goal 89, only seeded_r2 32, only unseeded_r1 4, neither 25 (McNemar p = 1.94e-06)
- seeded_r2 vs unseeded_r2 on 150 shared episodes: both reached the goal 96, only seeded_r2 25, only unseeded_r2 20, neither 9 (McNemar p = 0.551)
- unseeded_r0 vs unseeded_r1 on 150 shared episodes: both reached the goal 83, only unseeded_r0 30, only unseeded_r1 10, neither 27 (McNemar p = 0.00222)
- unseeded_r0 vs unseeded_r2 on 150 shared episodes: both reached the goal 100, only unseeded_r0 13, only unseeded_r2 16, neither 21 (McNemar p = 0.711)
- unseeded_r1 vs unseeded_r2 on 150 shared episodes: both reached the goal 79, only unseeded_r1 14, only unseeded_r2 37, neither 20 (McNemar p = 0.00177)
