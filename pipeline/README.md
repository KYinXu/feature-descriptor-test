# pipeline/

The stage scripts, in the order they run. **Code only — nothing here is ever
written to at runtime.**

| script | stage | in | out (into the working directory) |
|---|---|---|---|
| `descripGen.py` | 2 | aaindex dir, seq file, start, stop | `descriptors.csv` (1588 descriptors) |
| `descripGen_12.py` | 2 | + output folder | `descriptors.csv` (the published 12) |
| `descripGen_14.py`, `descripGen_15.py` | 2 | variants, 14 and 15 descriptors | |
| `subsetSplit.py` | 3 | seed, % train, descriptor tables + responses | `data_{ALL,TRAIN,TEST}.csv` |
| `filter_L1SVC.py` | 4 | `data_TRAIN.csv` + 12 parameters, optionally 13 | `Z_score_mean_std__<variant>.csv`, `data_TRAIN_FILTERandZ__<variant>.csv`, `CValGridSearch.csv` |
| `applyFilter.py` | 5 | a data file, a Z-score file | `<stem>_appliedFILTERandZ.csv` |
| `linearSVC.py` | 6a | train file, test file + 9 parameters | `svc.pkl`, `training_weights.csv`, `sorted_test_instances.csv`, `threshold_metrics.csv`, figures |
| `predictSVC.py` | 7 | descriptors, Z-score file, `svc.pkl` | `descriptors_PREDICTIONS.csv` |

`tools/run.py` drives all of these except `subsetSplit.py`, which it
deliberately skips: each dataset brings its own partition, so no fresh split is
drawn. `subsetSplit.py` is still used by `tools/validate_pipeline.py` to
reproduce the published split.

## Two conventions to know

**Every script writes fixed filenames into the current directory.** There are no
output-path arguments. That is why `tools/run.py` `cd`s into a run directory
instead of passing paths, and why the scripts take no `--outdir`: adding one
would mean editing code whose numerics are verified against the published run.

**`Cmin`/`Cmax` are literal C values**, despite the docstrings saying
`log10(C)`. The code does `np.logspace(log10(Cmin), log10(Cmax), nC)`, so
`1E-3 1E1` means the range 10⁻³ to 10¹.

**`filter_L1SVC.py` takes one optional 13th parameter, `seTol`**, and is the
only script here that has gained an argument since the port. Omitted — as
`tools/validate_pipeline.py` omits it — it defaults to `0.0`, which is the
published behaviour exactly: C is the `argmax` of mean CV accuracy, then refined
by Powell. Above `0.0` it switches to the one-standard-error rule and skips the
Powell refinement, which would otherwise walk C back to the accuracy peak and
undo the rule. See "How the filter chooses C" in the root README. The argument
is last and optional precisely so every pre-existing invocation still produces
the published numbers.

## propy

`propy3/` is propy 1.0 ported to Python 3, with the two CTD group corrections
already applied and a `_py2compat.py` shim restoring Python 2's
round-half-away-from-zero (propy rounds every descriptor, and composition
descriptors are ratios of small integers × 100, so exact midpoints are common).
`descripGen.py` adds `propy3/` to `sys.path` itself; no installation is needed.

`propy-1.0.tar.gz` is the original Python 2 distribution, kept only for the
unported `legacy/` stages. If you extract it you must apply the two CTD patches
by hand — see `docs/ORIGINAL_WORKFLOW.md`.

`aaindex/` is the single canonical copy of the AAindex database. The legacy
stages each expect their own copy; `.gitignore` keeps only this one.
