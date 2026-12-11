# XCS vs the PyPI xcs package

```
pip install xcs
python3 tools/xcs_vs_pypi.py --out results/xcs_check
```

Same parameters and inputs for both (N 400 for 6-mux, 800 for 11-mux, beta 0.2, theta_GA 25, chi 0.8, mu 0.04, P# 0.33, theta_del 20, no subsumption), alternating explore and exploit trials, 5 seeds each.

| problem | implementation | trials | final exploit accuracy | rules | seconds per run |
|---|---|---|---|---|---|
| 6-mux | ours | 10000 | 100.0% ± 0.0% | 105 | 1.2 |
| 6-mux | pypi | 10000 | 100.0% ± 0.1% | 109 | 2.2 |
| 11-mux | ours | 30000 | 100.0% ± 0.1% | 336 | 12.6 |
| 11-mux | pypi | 30000 | 100.0% ± 0.0% | 360 | 30.6 |

Both reach 100% with about the same number of rules, and the learning curves (`learning_curves.png`) are close the whole way. `runs.csv` has every run, `summary.md` is the table the script writes.
