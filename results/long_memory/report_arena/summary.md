| mode | episodes | goal | collision | timeout | reward | time to goal (s) | path to goal (m) | switches |
|---|---|---|---|---|---|---|---|---|
| baseline | 150 | 84% [77%, 89%] | 0% [0%, 2%] | 16% [11%, 23%] | 1205.6 ± 504.7 | 37.2 ± 14.3 | 6.01 ± 2.33 | 6.9 ± 4.0 |
| unseeded_r0 | 150 | 84% [77%, 89%] | 1% [0%, 5%] | 15% [10%, 21%] | 1210.4 ± 472.8 | 39.9 ± 16.6 | 5.47 ± 2.20 | 8.3 ± 6.1 |
| unseeded_r1 | 150 | 75% [68%, 82%] | 9% [5%, 14%] | 16% [11%, 23%] | 1079.1 ± 600.6 | 39.3 ± 17.2 | 5.38 ± 2.21 | 11.3 ± 10.1 |
| unseeded_r2 | 150 | 75% [67%, 81%] | 6% [3%, 11%] | 19% [14%, 26%] | 1080.5 ± 599.3 | 40.0 ± 16.6 | 5.73 ± 2.25 | 10.9 ± 7.5 |

Rates are shown with a 95% Wilson interval. Time and path are for episodes that reached the goal.

Across training seeds (mean ± std):

| controller | training seeds | goal | collision | timeout | reward |
|---|---|---|---|---|---|
| unseeded | 3 | 78% ± 5% | 5% ± 4% | 17% ± 2% | 1123.3 ± 75.4 |

- baseline vs unseeded_r0 on 150 shared episodes: both reached the goal 107, only baseline 19, only unseeded_r0 19, neither 5 (McNemar p = 1)
- baseline vs unseeded_r1 on 150 shared episodes: both reached the goal 94, only baseline 32, only unseeded_r1 19, neither 5 (McNemar p = 0.0919)
- baseline vs unseeded_r2 on 150 shared episodes: both reached the goal 95, only baseline 31, only unseeded_r2 17, neither 7 (McNemar p = 0.0595)
- unseeded_r0 vs unseeded_r1 on 150 shared episodes: both reached the goal 98, only unseeded_r0 28, only unseeded_r1 15, neither 9 (McNemar p = 0.066)
- unseeded_r0 vs unseeded_r2 on 150 shared episodes: both reached the goal 104, only unseeded_r0 22, only unseeded_r2 8, neither 16 (McNemar p = 0.0161)
- unseeded_r1 vs unseeded_r2 on 150 shared episodes: both reached the goal 90, only unseeded_r1 23, only unseeded_r2 22, neither 15 (McNemar p = 1)
