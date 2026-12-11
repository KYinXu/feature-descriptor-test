# Selected descriptors across runs

Collated by `tools/compare.py` from each run's `selected_features.csv`.

| run | intersect_noflip |
|---|---:|
| `expanded_alpha_only__published-params` | 52 |
| `expanded_combined__published-params` | 38 |
| `published_286__published-params` | 12 |


## intersect_noflip

Pairwise overlap (descriptors in both):

```
  expanded_alpha_only__published-params      expanded_combined__published-params          19
  expanded_alpha_only__published-params      published_286__published-params               6
  expanded_combined__published-params        published_286__published-params               5
```

In **all 3** runs: 5 descriptors.

```
   QSO29_GRAR740104 netCharge pcMK tau2_GRAR740104 tau4_GRAR740104
```

Against the published 12-descriptor model:

| descriptor | expanded_alpha_only__published-params | expanded_combined__published-params | published_286__published-params |
|---|---|---|---|
| `netCharge` | yes | yes | yes |
| `FC` | no | no | yes |
| `LW` | yes | no | yes |
| `DP` | no | no | yes |
| `NK` | no | no | yes |
| `AE` | no | no | yes |
| `pcMK` | yes | yes | yes |
| `_SolventAccessibilityD1025` | no | no | yes |
| `tau2_GRAR740104` | yes | yes | yes |
| `tau4_GRAR740104` | yes | yes | yes |
| `QSO50_GRAR740104` | no | no | yes |
| `QSO29_GRAR740104` | yes | yes | yes |

- `expanded_alpha_only__published-params`: 52 descriptors, 32 of them in no other run.
- `expanded_combined__published-params`: 38 descriptors, 19 of them in no other run.
- `published_286__published-params`: 12 descriptors, 6 of them in no other run.

