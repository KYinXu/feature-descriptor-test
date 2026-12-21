# runs/

One directory per `(dataset, config)` pair, named `<dataset>__<config>`.
Everything `tools/run.py` produces lands here; nothing else is written to.

    runs/expanded_combined__published-params/
        run.toml                 what produced this run: params, code SHA, stages done
        FEATURES.md              which descriptors came out  <- read this
        features/<variant>.csv   the selected descriptors, one file per variant
        selected_features.csv    all four variants in one table, for tools/compare.py
        curation/                REMOVED_SEQUENCES.txt, curated splits, seq files
        descriptors/             the 1588-descriptor tables        (regenerable)
        assembled/               the splits as stages 4-6a want them (regenerable)
        filter/                  Z_score_mean_std__*.csv, CValGridSearch.*, filter.log
        model/<variant>/         svc.pkl, weights, metrics, ROC and PR figures

Tracked in git: `run.toml`, `FEATURES.md`, `features/`, `selected_features.csv`, `curation/`,
the filter's Z-score files and grid search, and the per-variant model outputs.
Not tracked: `descriptors/`, `assembled/`, the two bulky filter variants, and
logs — a rerun regenerates them from the dataset.

`run.toml` exists so a stale directory is never a mystery: it records the
dataset, config, resolved parameters, which stages have completed, the
repository SHA at the time (with `-dirty` if the tree had uncommitted changes)
and the Python version.

To compare runs, use `tools/compare.py`, which writes `results/`.

## Grouping runs into subdirectories

`tools/run.py` always writes to `runs/<dataset>__<config>/` — it has no output
option, and should not grow one (see the note on working directories in the root
README). Finished runs are moved into subdirectories by hand afterwards, which
nothing in the pipeline reads:

    runs/Kyle/                                   runs kept by their author
    runs/Kyle/regularization_comp_experiment/    the 1-SE comparison, below
    runs/legacy/                                 runs from the pre-run.toml architecture

A run directory is self-describing wherever it sits — `run.toml` records the
dataset, config and resolved parameters — so moving one loses nothing. But a
rerun of the same `(dataset, config)` pair writes to `runs/<dataset>__<config>/`
again, **not** to wherever the previous one was moved, so the move has to be
repeated or the two will diverge silently.

## The regularization comparison experiment

`runs/Kyle/regularization_comp_experiment/` holds four runs under
`configs/onese-params.toml`:

    balanced_947__onese-params/             retrain_947_archivesplit__onese-params/
    balanced_1011__onese-params/            retrain_1011_archivesplit__onese-params/

Each is the twin of a `published-params` run on the same dataset, differing only
in how the filter picks C — `seTol = 1.0` (the one-standard-error rule) and
`nC = 40` instead of `seTol = 0.0`, `nC = 15`. Seeds, folds, prefilter
thresholds and the entire model stage are identical, so any difference in the
selected descriptors is attributable to the C rule alone. See "How the filter
chooses C" in the root README.

The question it answers: at the published C each fold selects ~160 of 1350
descriptors, and two partitions of the same peptides agree on only a third of
the result. A C chosen for parsimony rather than peak accuracy should agree far
more — at the cost of some accuracy. These four runs measure both halves of that
trade.

Descriptor tables in these runs were copied from the `published-params` twins
rather than regenerated, after verifying the curated inputs were byte-identical;
`descriptors/` is untracked and regenerable either way.
