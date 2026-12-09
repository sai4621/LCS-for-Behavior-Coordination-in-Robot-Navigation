| mode | episodes | goal | collision | timeout | reward | time to goal (s) | path to goal (m) | switches |
|---|---|---|---|---|---|---|---|---|
| baseline | 150 | 84% [77%, 89%] | 0% [0%, 2%] | 16% [11%, 23%] | 1205.6 ± 504.7 | 37.2 ± 14.3 | 6.01 ± 2.33 | 6.9 ± 4.0 |
| unseeded_r0 | 150 | 80% [73%, 86%] | 4% [2%, 8%] | 16% [11%, 23%] | 1153.0 ± 529.1 | 39.0 ± 15.9 | 5.51 ± 2.23 | 12.5 ± 9.2 |
| unseeded_r1 | 150 | 80% [73%, 86%] | 2% [1%, 6%] | 18% [13%, 25%] | 1162.3 ± 510.4 | 40.7 ± 17.6 | 5.81 ± 2.37 | 11.7 ± 8.1 |
| unseeded_r2 | 150 | 86% [80%, 91%] | 8% [5%, 13%] | 6% [3%, 11%] | 1203.1 ± 528.1 | 40.2 ± 16.8 | 5.36 ± 2.03 | 10.4 ± 7.6 |

Rates are shown with a 95% Wilson interval. Time and path are for episodes that reached the goal.

Across training seeds (mean ± std):

| controller | training seeds | goal | collision | timeout | reward |
|---|---|---|---|---|---|
| unseeded | 3 | 82% ± 3% | 5% ± 3% | 13% ± 6% | 1172.8 ± 26.7 |

- baseline vs unseeded_r0 on 150 shared episodes: both reached the goal 106, only baseline 20, only unseeded_r0 14, neither 10 (McNemar p = 0.392)
- baseline vs unseeded_r1 on 150 shared episodes: both reached the goal 103, only baseline 23, only unseeded_r1 17, neither 7 (McNemar p = 0.43)
- baseline vs unseeded_r2 on 150 shared episodes: both reached the goal 111, only baseline 15, only unseeded_r2 18, neither 6 (McNemar p = 0.728)
- unseeded_r0 vs unseeded_r1 on 150 shared episodes: both reached the goal 98, only unseeded_r0 22, only unseeded_r1 22, neither 8 (McNemar p = 1)
- unseeded_r0 vs unseeded_r2 on 150 shared episodes: both reached the goal 107, only unseeded_r0 13, only unseeded_r2 22, neither 8 (McNemar p = 0.175)
- unseeded_r1 vs unseeded_r2 on 150 shared episodes: both reached the goal 103, only unseeded_r1 17, only unseeded_r2 26, neither 4 (McNemar p = 0.222)
