| mode | episodes | goal | collision | timeout | reward | time to goal (s) | path to goal (m) | switches |
|---|---|---|---|---|---|---|---|---|
| baseline | 150 | 82% [75%, 87%] | 0% [0%, 2%] | 18% [13%, 25%] | 1170.3 ± 566.1 | 37.1 ± 16.6 | 6.01 ± 2.63 | 6.4 ± 4.5 |
| unseeded_r0 | 150 | 84% [77%, 89%] | 1% [0%, 5%] | 15% [10%, 21%] | 1188.1 ± 523.4 | 38.0 ± 17.1 | 5.22 ± 2.07 | 8.6 ± 10.9 |
| unseeded_r1 | 150 | 75% [68%, 82%] | 7% [4%, 13%] | 17% [12%, 24%] | 1065.0 ± 625.4 | 37.3 ± 16.5 | 5.22 ± 2.12 | 11.2 ± 11.2 |
| unseeded_r2 | 150 | 83% [77%, 88%] | 2% [1%, 6%] | 15% [10%, 21%] | 1176.1 ± 554.3 | 38.9 ± 17.4 | 5.58 ± 2.31 | 12.6 ± 18.8 |

Rates are shown with a 95% Wilson interval. Time and path are for episodes that reached the goal.

Across training seeds (mean ± std):

| controller | training seeds | goal | collision | timeout | reward |
|---|---|---|---|---|---|
| unseeded | 3 | 81% ± 5% | 4% ± 3% | 16% ± 2% | 1143.1 ± 67.9 |

- baseline vs unseeded_r0 on 150 shared episodes: both reached the goal 108, only baseline 15, only unseeded_r0 18, neither 9 (McNemar p = 0.728)
- baseline vs unseeded_r1 on 150 shared episodes: both reached the goal 97, only baseline 26, only unseeded_r1 16, neither 11 (McNemar p = 0.164)
- baseline vs unseeded_r2 on 150 shared episodes: both reached the goal 108, only baseline 15, only unseeded_r2 17, neither 10 (McNemar p = 0.86)
- unseeded_r0 vs unseeded_r1 on 150 shared episodes: both reached the goal 106, only unseeded_r0 20, only unseeded_r1 7, neither 17 (McNemar p = 0.0192)
- unseeded_r0 vs unseeded_r2 on 150 shared episodes: both reached the goal 109, only unseeded_r0 17, only unseeded_r2 16, neither 8 (McNemar p = 1)
- unseeded_r1 vs unseeded_r2 on 150 shared episodes: both reached the goal 100, only unseeded_r1 13, only unseeded_r2 25, neither 12 (McNemar p = 0.073)
