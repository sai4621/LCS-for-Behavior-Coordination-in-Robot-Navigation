| mode | episodes | goal | collision | timeout | reward | time to goal (s) | path to goal (m) | switches |
|---|---|---|---|---|---|---|---|---|
| baseline | 150 | 84% [77%, 89%] | 0% [0%, 2%] | 16% [11%, 23%] | 1205.6 ± 504.7 | 37.2 ± 14.3 | 6.01 ± 2.33 | 6.9 ± 4.0 |
| seeded_r0 | 150 | 75% [67%, 81%] | 0% [0%, 2%] | 25% [19%, 33%] | 1107.5 ± 540.2 | 41.0 ± 17.3 | 6.01 ± 2.36 | 22.9 ± 13.0 |
| seeded_r1 | 150 | 73% [65%, 79%] | 1% [0%, 4%] | 27% [20%, 34%] | 1074.6 ± 559.6 | 41.9 ± 17.8 | 5.98 ± 2.32 | 23.8 ± 13.1 |
| seeded_r2 | 150 | 71% [63%, 77%] | 1% [0%, 4%] | 29% [22%, 36%] | 1051.7 ± 547.5 | 42.1 ± 17.5 | 6.11 ± 2.42 | 27.3 ± 12.1 |
| unseeded_r0 | 150 | 71% [63%, 77%] | 5% [2%, 9%] | 25% [18%, 32%] | 1035.1 ± 593.9 | 38.8 ± 16.3 | 5.31 ± 2.01 | 13.6 ± 10.2 |
| unseeded_r1 | 150 | 67% [59%, 74%] | 7% [4%, 13%] | 26% [20%, 34%] | 959.2 ± 668.5 | 42.0 ± 18.4 | 5.77 ± 2.36 | 10.3 ± 7.4 |
| unseeded_r2 | 150 | 77% [69%, 83%] | 3% [1%, 8%] | 20% [14%, 27%] | 1120.2 ± 556.3 | 40.0 ± 17.1 | 5.60 ± 2.14 | 12.9 ± 11.4 |

Rates are shown with a 95% Wilson interval. Time and path are for episodes that reached the goal.

Across training seeds (mean ± std):

| controller | training seeds | goal | collision | timeout | reward |
|---|---|---|---|---|---|
| seeded | 3 | 73% ± 2% | 0% ± 0% | 27% ± 2% | 1077.9 ± 28.0 |
| unseeded | 3 | 71% ± 5% | 5% ± 2% | 24% ± 3% | 1038.2 ± 80.5 |

- baseline vs seeded_r0 on 150 shared episodes: both reached the goal 97, only baseline 29, only seeded_r0 15, neither 9 (McNemar p = 0.0488)
- baseline vs seeded_r1 on 150 shared episodes: both reached the goal 89, only baseline 37, only seeded_r1 20, neither 4 (McNemar p = 0.0331)
- baseline vs seeded_r2 on 150 shared episodes: both reached the goal 88, only baseline 38, only seeded_r2 18, neither 6 (McNemar p = 0.0105)
- baseline vs unseeded_r0 on 150 shared episodes: both reached the goal 94, only baseline 32, only unseeded_r0 12, neither 12 (McNemar p = 0.00366)
- baseline vs unseeded_r1 on 150 shared episodes: both reached the goal 89, only baseline 37, only unseeded_r1 11, neither 13 (McNemar p = 0.000222)
- baseline vs unseeded_r2 on 150 shared episodes: both reached the goal 98, only baseline 28, only unseeded_r2 17, neither 7 (McNemar p = 0.135)
- seeded_r0 vs seeded_r1 on 150 shared episodes: both reached the goal 80, only seeded_r0 32, only seeded_r1 29, neither 9 (McNemar p = 0.798)
- seeded_r0 vs seeded_r2 on 150 shared episodes: both reached the goal 85, only seeded_r0 27, only seeded_r2 21, neither 17 (McNemar p = 0.471)
- seeded_r0 vs unseeded_r0 on 150 shared episodes: both reached the goal 93, only seeded_r0 19, only unseeded_r0 13, neither 25 (McNemar p = 0.377)
- seeded_r0 vs unseeded_r1 on 150 shared episodes: both reached the goal 75, only seeded_r0 37, only unseeded_r1 25, neither 13 (McNemar p = 0.162)
- seeded_r0 vs unseeded_r2 on 150 shared episodes: both reached the goal 91, only seeded_r0 21, only unseeded_r2 24, neither 14 (McNemar p = 0.766)
- seeded_r1 vs seeded_r2 on 150 shared episodes: both reached the goal 84, only seeded_r1 25, only seeded_r2 22, neither 19 (McNemar p = 0.771)
- seeded_r1 vs unseeded_r0 on 150 shared episodes: both reached the goal 75, only seeded_r1 34, only unseeded_r0 31, neither 10 (McNemar p = 0.804)
- seeded_r1 vs unseeded_r1 on 150 shared episodes: both reached the goal 81, only seeded_r1 28, only unseeded_r1 19, neither 22 (McNemar p = 0.243)
- seeded_r1 vs unseeded_r2 on 150 shared episodes: both reached the goal 93, only seeded_r1 16, only unseeded_r2 22, neither 19 (McNemar p = 0.418)
- seeded_r2 vs unseeded_r0 on 150 shared episodes: both reached the goal 80, only seeded_r2 26, only unseeded_r0 26, neither 18 (McNemar p = 1)
- seeded_r2 vs unseeded_r1 on 150 shared episodes: both reached the goal 79, only seeded_r2 27, only unseeded_r1 21, neither 23 (McNemar p = 0.471)
- seeded_r2 vs unseeded_r2 on 150 shared episodes: both reached the goal 87, only seeded_r2 19, only unseeded_r2 28, neither 16 (McNemar p = 0.243)
- unseeded_r0 vs unseeded_r1 on 150 shared episodes: both reached the goal 73, only unseeded_r0 33, only unseeded_r1 27, neither 17 (McNemar p = 0.519)
- unseeded_r0 vs unseeded_r2 on 150 shared episodes: both reached the goal 86, only unseeded_r0 20, only unseeded_r2 29, neither 15 (McNemar p = 0.253)
- unseeded_r1 vs unseeded_r2 on 150 shared episodes: both reached the goal 85, only unseeded_r1 15, only unseeded_r2 30, neither 20 (McNemar p = 0.0357)
