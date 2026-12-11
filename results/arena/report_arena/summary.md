| mode | episodes | goal | collision | timeout | reward | time to goal (s) | path to goal (m) | switches |
|---|---|---|---|---|---|---|---|---|
| baseline | 50 | 72% [58%, 83%] | 0% [0%, 7%] | 28% [17%, 42%] | 1058.5 ± 605.3 | 38.6 ± 14.6 | 6.29 ± 2.36 | 7.2 ± 4.2 |
| seeded_r0 | 50 | 84% [71%, 92%] | 0% [0%, 7%] | 16% [8%, 29%] | 1219.0 ± 457.6 | 41.9 ± 17.4 | 6.07 ± 2.33 | 23.5 ± 10.9 |
| seeded_r1 | 50 | 78% [65%, 87%] | 2% [0%, 10%] | 20% [11%, 33%] | 1137.0 ± 531.5 | 42.1 ± 18.1 | 6.06 ± 2.33 | 19.1 ± 10.3 |
| seeded_r2 | 50 | 16% [8%, 29%] | 18% [10%, 31%] | 66% [52%, 78%] | 172.2 ± 525.2 | 21.4 ± 13.4 | 3.09 ± 1.37 | 4.0 ± 9.2 |
| unseeded_r0 | 50 | 32% [21%, 46%] | 24% [14%, 37%] | 44% [31%, 58%] | 437.6 ± 668.3 | 33.5 ± 17.2 | 4.17 ± 1.65 | 5.9 ± 5.9 |
| unseeded_r1 | 50 | 16% [8%, 29%] | 20% [11%, 33%] | 64% [50%, 76%] | 168.1 ± 530.2 | 21.5 ± 13.4 | 3.09 ± 1.37 | 0.9 ± 2.6 |
| unseeded_r2 | 50 | 62% [48%, 74%] | 8% [3%, 19%] | 30% [19%, 44%] | 891.9 ± 658.6 | 38.9 ± 20.0 | 5.03 ± 2.30 | 12.4 ± 10.6 |

Rates are shown with a 95% Wilson interval. Time and path are for episodes that reached the goal.

Across training seeds (mean ± std):

| controller | training seeds | goal | collision | timeout | reward |
|---|---|---|---|---|---|
| seeded | 3 | 59% ± 38% | 7% ± 10% | 34% ± 28% | 842.7 ± 582.2 |
| unseeded | 3 | 37% ± 23% | 17% ± 8% | 46% ± 17% | 499.2 ± 365.8 |

- baseline vs seeded_r0 on 50 shared episodes: both reached the goal 30, only baseline 6, only seeded_r0 12, neither 2 (McNemar p = 0.238)
- baseline vs seeded_r1 on 50 shared episodes: both reached the goal 29, only baseline 7, only seeded_r1 10, neither 4 (McNemar p = 0.629)
- baseline vs seeded_r2 on 50 shared episodes: both reached the goal 6, only baseline 30, only seeded_r2 2, neither 12 (McNemar p = 2.46e-07)
- baseline vs unseeded_r0 on 50 shared episodes: both reached the goal 12, only baseline 24, only unseeded_r0 4, neither 10 (McNemar p = 0.00018)
- baseline vs unseeded_r1 on 50 shared episodes: both reached the goal 6, only baseline 30, only unseeded_r1 2, neither 12 (McNemar p = 2.46e-07)
- baseline vs unseeded_r2 on 50 shared episodes: both reached the goal 23, only baseline 13, only unseeded_r2 8, neither 6 (McNemar p = 0.383)
- seeded_r0 vs seeded_r1 on 50 shared episodes: both reached the goal 36, only seeded_r0 6, only seeded_r1 3, neither 5 (McNemar p = 0.508)
- seeded_r0 vs seeded_r2 on 50 shared episodes: both reached the goal 8, only seeded_r0 34, only seeded_r2 0, neither 8 (McNemar p = 1.16e-10)
- seeded_r0 vs unseeded_r0 on 50 shared episodes: both reached the goal 15, only seeded_r0 27, only unseeded_r0 1, neither 7 (McNemar p = 2.16e-07)
- seeded_r0 vs unseeded_r1 on 50 shared episodes: both reached the goal 8, only seeded_r0 34, only unseeded_r1 0, neither 8 (McNemar p = 1.16e-10)
- seeded_r0 vs unseeded_r2 on 50 shared episodes: both reached the goal 27, only seeded_r0 15, only unseeded_r2 4, neither 4 (McNemar p = 0.0192)
- seeded_r1 vs seeded_r2 on 50 shared episodes: both reached the goal 8, only seeded_r1 31, only seeded_r2 0, neither 11 (McNemar p = 9.31e-10)
- seeded_r1 vs unseeded_r0 on 50 shared episodes: both reached the goal 14, only seeded_r1 25, only unseeded_r0 2, neither 9 (McNemar p = 5.65e-06)
- seeded_r1 vs unseeded_r1 on 50 shared episodes: both reached the goal 8, only seeded_r1 31, only unseeded_r1 0, neither 11 (McNemar p = 9.31e-10)
- seeded_r1 vs unseeded_r2 on 50 shared episodes: both reached the goal 25, only seeded_r1 14, only unseeded_r2 6, neither 5 (McNemar p = 0.115)
- seeded_r2 vs unseeded_r0 on 50 shared episodes: both reached the goal 8, only seeded_r2 0, only unseeded_r0 8, neither 34 (McNemar p = 0.00781)
- seeded_r2 vs unseeded_r1 on 50 shared episodes: both reached the goal 8, only seeded_r2 0, only unseeded_r1 0, neither 42 (McNemar p = 1)
- seeded_r2 vs unseeded_r2 on 50 shared episodes: both reached the goal 8, only seeded_r2 0, only unseeded_r2 23, neither 19 (McNemar p = 2.38e-07)
- unseeded_r0 vs unseeded_r1 on 50 shared episodes: both reached the goal 8, only unseeded_r0 8, only unseeded_r1 0, neither 34 (McNemar p = 0.00781)
- unseeded_r0 vs unseeded_r2 on 50 shared episodes: both reached the goal 13, only unseeded_r0 3, only unseeded_r2 18, neither 16 (McNemar p = 0.00149)
- unseeded_r1 vs unseeded_r2 on 50 shared episodes: both reached the goal 8, only unseeded_r1 0, only unseeded_r2 23, neither 19 (McNemar p = 2.38e-07)
