| mode | episodes | goal | collision | timeout | reward | time to goal (s) | path to goal (m) | switches |
|---|---|---|---|---|---|---|---|---|
| baseline | 150 | 82% [75%, 87%] | 0% [0%, 2%] | 18% [13%, 25%] | 1170.3 ± 566.1 | 37.1 ± 16.6 | 6.01 ± 2.63 | 6.4 ± 4.5 |
| seeded_r0 | 150 | 73% [66%, 80%] | 2% [1%, 6%] | 25% [18%, 32%] | 1045.7 ± 604.6 | 38.8 ± 16.4 | 5.72 ± 2.24 | 22.8 ± 13.7 |
| seeded_r1 | 150 | 61% [53%, 69%] | 1% [0%, 4%] | 38% [31%, 46%] | 914.4 ± 645.7 | 39.5 ± 17.1 | 5.77 ± 2.34 | 25.6 ± 16.6 |
| seeded_r2 | 150 | 71% [63%, 77%] | 0% [0%, 2%] | 29% [23%, 37%] | 1037.8 ± 593.7 | 42.7 ± 16.4 | 6.32 ± 2.27 | 26.4 ± 11.5 |
| unseeded_r0 | 150 | 76% [69%, 82%] | 6% [3%, 11%] | 18% [13%, 25%] | 1077.6 ± 604.5 | 37.3 ± 16.5 | 5.20 ± 2.06 | 11.7 ± 10.8 |
| unseeded_r1 | 150 | 72% [64%, 79%] | 7% [4%, 12%] | 21% [16%, 29%] | 1017.3 ± 664.5 | 39.7 ± 17.5 | 5.67 ± 2.34 | 9.5 ± 7.2 |
| unseeded_r2 | 150 | 81% [74%, 87%] | 1% [0%, 5%] | 17% [12%, 24%] | 1160.7 ± 547.0 | 37.7 ± 16.6 | 5.40 ± 2.17 | 13.3 ± 16.1 |

Rates are shown with a 95% Wilson interval. Time and path are for episodes that reached the goal.

Across training seeds (mean ± std):

| controller | training seeds | goal | collision | timeout | reward |
|---|---|---|---|---|---|
| seeded | 3 | 68% ± 6% | 1% ± 1% | 31% ± 7% | 999.3 ± 73.6 |
| unseeded | 3 | 76% ± 5% | 5% ± 3% | 19% ± 2% | 1085.2 ± 72.0 |

- baseline vs seeded_r0 on 150 shared episodes: both reached the goal 92, only baseline 31, only seeded_r0 18, neither 9 (McNemar p = 0.0854)
- baseline vs seeded_r1 on 150 shared episodes: both reached the goal 76, only baseline 47, only seeded_r1 16, neither 11 (McNemar p = 0.000117)
- baseline vs seeded_r2 on 150 shared episodes: both reached the goal 96, only baseline 27, only seeded_r2 10, neither 17 (McNemar p = 0.00763)
- baseline vs unseeded_r0 on 150 shared episodes: both reached the goal 100, only baseline 23, only unseeded_r0 14, neither 13 (McNemar p = 0.188)
- baseline vs unseeded_r1 on 150 shared episodes: both reached the goal 93, only baseline 30, only unseeded_r1 15, neither 12 (McNemar p = 0.0357)
- baseline vs unseeded_r2 on 150 shared episodes: both reached the goal 102, only baseline 21, only unseeded_r2 20, neither 7 (McNemar p = 1)
- seeded_r0 vs seeded_r1 on 150 shared episodes: both reached the goal 79, only seeded_r0 31, only seeded_r1 13, neither 27 (McNemar p = 0.00956)
- seeded_r0 vs seeded_r2 on 150 shared episodes: both reached the goal 88, only seeded_r0 22, only seeded_r2 18, neither 22 (McNemar p = 0.636)
- seeded_r0 vs unseeded_r0 on 150 shared episodes: both reached the goal 92, only seeded_r0 18, only unseeded_r0 22, neither 18 (McNemar p = 0.636)
- seeded_r0 vs unseeded_r1 on 150 shared episodes: both reached the goal 88, only seeded_r0 22, only unseeded_r1 20, neither 20 (McNemar p = 0.878)
- seeded_r0 vs unseeded_r2 on 150 shared episodes: both reached the goal 100, only seeded_r0 10, only unseeded_r2 22, neither 18 (McNemar p = 0.0501)
- seeded_r1 vs seeded_r2 on 150 shared episodes: both reached the goal 73, only seeded_r1 19, only seeded_r2 33, neither 25 (McNemar p = 0.0704)
- seeded_r1 vs unseeded_r0 on 150 shared episodes: both reached the goal 70, only seeded_r1 22, only unseeded_r0 44, neither 14 (McNemar p = 0.00921)
- seeded_r1 vs unseeded_r1 on 150 shared episodes: both reached the goal 78, only seeded_r1 14, only unseeded_r1 30, neither 28 (McNemar p = 0.0226)
- seeded_r1 vs unseeded_r2 on 150 shared episodes: both reached the goal 84, only seeded_r1 8, only unseeded_r2 38, neither 20 (McNemar p = 9.25e-06)
- seeded_r2 vs unseeded_r0 on 150 shared episodes: both reached the goal 91, only seeded_r2 15, only unseeded_r0 23, neither 21 (McNemar p = 0.256)
- seeded_r2 vs unseeded_r1 on 150 shared episodes: both reached the goal 91, only seeded_r2 15, only unseeded_r1 17, neither 27 (McNemar p = 0.86)
- seeded_r2 vs unseeded_r2 on 150 shared episodes: both reached the goal 97, only seeded_r2 9, only unseeded_r2 25, neither 19 (McNemar p = 0.00904)
- unseeded_r0 vs unseeded_r1 on 150 shared episodes: both reached the goal 89, only unseeded_r0 25, only unseeded_r1 19, neither 17 (McNemar p = 0.451)
- unseeded_r0 vs unseeded_r2 on 150 shared episodes: both reached the goal 100, only unseeded_r0 14, only unseeded_r2 22, neither 14 (McNemar p = 0.243)
- unseeded_r1 vs unseeded_r2 on 150 shared episodes: both reached the goal 94, only unseeded_r1 14, only unseeded_r2 28, neither 14 (McNemar p = 0.0436)
