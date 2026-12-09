| mode | episodes | goal | collision | timeout | reward | time to goal (s) | path to goal (m) | switches |
|---|---|---|---|---|---|---|---|---|
| baseline | 150 | 82% [75%, 87%] | 0% [0%, 2%] | 18% [13%, 25%] | 1170.3 ± 566.1 | 37.1 ± 16.6 | 6.01 ± 2.63 | 6.4 ± 4.5 |
| unseeded_r0 | 150 | 80% [73%, 86%] | 3% [1%, 7%] | 17% [12%, 24%] | 1139.8 ± 566.3 | 37.1 ± 16.8 | 5.35 ± 2.24 | 13.9 ± 15.6 |
| unseeded_r1 | 150 | 77% [69%, 83%] | 1% [0%, 4%] | 23% [17%, 30%] | 1106.4 ± 572.8 | 39.2 ± 17.4 | 5.71 ± 2.42 | 13.6 ± 12.6 |
| unseeded_r2 | 150 | 85% [78%, 90%] | 1% [0%, 5%] | 14% [9%, 20%] | 1212.3 ± 509.7 | 38.6 ± 15.7 | 5.32 ± 2.01 | 9.8 ± 9.8 |

Rates are shown with a 95% Wilson interval. Time and path are for episodes that reached the goal.

Across training seeds (mean ± std):

| controller | training seeds | goal | collision | timeout | reward |
|---|---|---|---|---|---|
| unseeded | 3 | 80% ± 4% | 2% ± 1% | 18% ± 4% | 1152.8 ± 54.2 |

- baseline vs unseeded_r0 on 150 shared episodes: both reached the goal 105, only baseline 18, only unseeded_r0 15, neither 12 (McNemar p = 0.728)
- baseline vs unseeded_r1 on 150 shared episodes: both reached the goal 100, only baseline 23, only unseeded_r1 15, neither 12 (McNemar p = 0.256)
- baseline vs unseeded_r2 on 150 shared episodes: both reached the goal 108, only baseline 15, only unseeded_r2 19, neither 8 (McNemar p = 0.608)
- unseeded_r0 vs unseeded_r1 on 150 shared episodes: both reached the goal 97, only unseeded_r0 23, only unseeded_r1 18, neither 12 (McNemar p = 0.533)
- unseeded_r0 vs unseeded_r2 on 150 shared episodes: both reached the goal 105, only unseeded_r0 15, only unseeded_r2 22, neither 8 (McNemar p = 0.324)
- unseeded_r1 vs unseeded_r2 on 150 shared episodes: both reached the goal 107, only unseeded_r1 8, only unseeded_r2 20, neither 15 (McNemar p = 0.0357)
