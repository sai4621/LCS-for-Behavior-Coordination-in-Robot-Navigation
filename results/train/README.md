# First XCS training run (preliminary)

300 episodes of `xcs_train` on Maze A, start/goal seed 0, XCS defaults (population 400). Took 31 minutes.

```
python3 run_experiments.py xcs_train --episodes 300 --seed 0 --out results/train
python3 evaluate.py results/train --train results/train/xcs_train.csv --out results/train/report
```

**XCS didn't learn in this run.** Goal rate stayed around 12% the whole way (see `report/learning_curve.png`). The population in `xcs_population.json` has 376 rules after 68,255 updates, 225 of them never updated and only 4 updated 10+ times, so rules are being deleted before they learn anything. To be redone once the XCS population/deletion fixes are in.

| Episodes | Goal | Collision | Mean reward | Switches / episode |
|---|---|---|---|---|
| 1-50 | 14% | 6% | -121 | 163 |
| 51-100 | 18% | 0% | -88 | 139 |
| 101-150 | 8% | 4% | -143 | 179 |
| 151-200 | 14% | 2% | -119 | 160 |
| 201-250 | 8% | 2% | -116 | 147 |
| 251-300 | 8% | 4% | -126 | 165 |

- `xcs_train.csv`: one row per episode
- `xcs_population.json`: the population at the end
- `report/`: summary and graphs from `evaluate.py`

The Webots log (11 MB) isn't committed.
