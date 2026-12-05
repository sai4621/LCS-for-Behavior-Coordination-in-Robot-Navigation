| mode | episodes | goal | collision | timeout | reward | time to goal (s) | path to goal (m) | switches |
|---|---|---|---|---|---|---|---|---|
| baseline | 50 | 80% [67%, 89%] | 0% [0%, 7%] | 20% [11%, 33%] | 1113.9 ± 598.4 | 34.4 ± 15.6 | 5.58 ± 2.41 | 6.0 ± 4.0 |
| seeded_r0 | 50 | 50% [37%, 63%] | 0% [0%, 7%] | 50% [37%, 63%] | 739.9 ± 649.7 | 41.4 ± 17.9 | 6.34 ± 2.83 | 19.5 ± 7.9 |
| seeded_r1 | 50 | 68% [54%, 79%] | 2% [0%, 10%] | 30% [19%, 44%] | 953.5 ± 622.9 | 31.9 ± 14.6 | 4.53 ± 1.83 | 11.5 ± 12.3 |
| seeded_r2 | 50 | 26% [16%, 40%] | 10% [4%, 21%] | 64% [50%, 76%] | 347.7 ± 635.5 | 27.3 ± 12.0 | 4.20 ± 1.76 | 0.8 ± 1.3 |
| unseeded_r0 | 50 | 82% [69%, 90%] | 2% [0%, 10%] | 16% [8%, 29%] | 1143.8 ± 519.4 | 32.0 ± 11.4 | 4.46 ± 1.58 | 6.3 ± 6.0 |
| unseeded_r1 | 50 | 56% [42%, 69%] | 12% [6%, 24%] | 32% [21%, 46%] | 778.6 ± 737.5 | 36.0 ± 15.7 | 4.90 ± 2.03 | 6.2 ± 5.6 |
| unseeded_r2 | 50 | 64% [50%, 76%] | 4% [1%, 13%] | 32% [21%, 46%] | 879.0 ± 680.6 | 29.3 ± 12.5 | 4.32 ± 1.68 | 5.4 ± 4.2 |

Rates are shown with a 95% Wilson interval. Time and path are for episodes that reached the goal.

Across training seeds (mean ± std):

| controller | training seeds | goal | collision | timeout | reward |
|---|---|---|---|---|---|
| seeded | 3 | 48% ± 21% | 4% ± 5% | 48% ± 17% | 680.4 ± 307.3 |
| unseeded | 3 | 67% ± 13% | 6% ± 5% | 27% ± 9% | 933.8 ± 188.7 |

- baseline vs seeded_r0 on 50 shared episodes: both reached the goal 20, only baseline 20, only seeded_r0 5, neither 5 (McNemar p = 0.00408)
- baseline vs seeded_r1 on 50 shared episodes: both reached the goal 28, only baseline 12, only seeded_r1 6, neither 4 (McNemar p = 0.238)
- baseline vs seeded_r2 on 50 shared episodes: both reached the goal 12, only baseline 28, only seeded_r2 1, neither 9 (McNemar p = 1.12e-07)
- baseline vs unseeded_r0 on 50 shared episodes: both reached the goal 33, only baseline 7, only unseeded_r0 8, neither 2 (McNemar p = 1)
- baseline vs unseeded_r1 on 50 shared episodes: both reached the goal 25, only baseline 15, only unseeded_r1 3, neither 7 (McNemar p = 0.00754)
- baseline vs unseeded_r2 on 50 shared episodes: both reached the goal 27, only baseline 13, only unseeded_r2 5, neither 5 (McNemar p = 0.0963)
- seeded_r0 vs seeded_r1 on 50 shared episodes: both reached the goal 20, only seeded_r0 5, only seeded_r1 14, neither 11 (McNemar p = 0.0636)
- seeded_r0 vs seeded_r2 on 50 shared episodes: both reached the goal 9, only seeded_r0 16, only seeded_r2 4, neither 21 (McNemar p = 0.0118)
- seeded_r0 vs unseeded_r0 on 50 shared episodes: both reached the goal 23, only seeded_r0 2, only unseeded_r0 18, neither 7 (McNemar p = 0.000402)
- seeded_r0 vs unseeded_r1 on 50 shared episodes: both reached the goal 16, only seeded_r0 9, only unseeded_r1 12, neither 13 (McNemar p = 0.664)
- seeded_r0 vs unseeded_r2 on 50 shared episodes: both reached the goal 20, only seeded_r0 5, only unseeded_r2 12, neither 13 (McNemar p = 0.143)
- seeded_r1 vs seeded_r2 on 50 shared episodes: both reached the goal 12, only seeded_r1 22, only seeded_r2 1, neither 15 (McNemar p = 5.72e-06)
- seeded_r1 vs unseeded_r0 on 50 shared episodes: both reached the goal 29, only seeded_r1 5, only unseeded_r0 12, neither 4 (McNemar p = 0.143)
- seeded_r1 vs unseeded_r1 on 50 shared episodes: both reached the goal 19, only seeded_r1 15, only unseeded_r1 9, neither 7 (McNemar p = 0.307)
- seeded_r1 vs unseeded_r2 on 50 shared episodes: both reached the goal 26, only seeded_r1 8, only unseeded_r2 6, neither 10 (McNemar p = 0.791)
- seeded_r2 vs unseeded_r0 on 50 shared episodes: both reached the goal 13, only seeded_r2 0, only unseeded_r0 28, neither 9 (McNemar p = 7.45e-09)
- seeded_r2 vs unseeded_r1 on 50 shared episodes: both reached the goal 13, only seeded_r2 0, only unseeded_r1 15, neither 22 (McNemar p = 6.1e-05)
- seeded_r2 vs unseeded_r2 on 50 shared episodes: both reached the goal 13, only seeded_r2 0, only unseeded_r2 19, neither 18 (McNemar p = 3.81e-06)
- unseeded_r0 vs unseeded_r1 on 50 shared episodes: both reached the goal 27, only unseeded_r0 14, only unseeded_r1 1, neither 8 (McNemar p = 0.000977)
- unseeded_r0 vs unseeded_r2 on 50 shared episodes: both reached the goal 29, only unseeded_r0 12, only unseeded_r2 3, neither 6 (McNemar p = 0.0352)
- unseeded_r1 vs unseeded_r2 on 50 shared episodes: both reached the goal 22, only unseeded_r1 6, only unseeded_r2 10, neither 12 (McNemar p = 0.454)
