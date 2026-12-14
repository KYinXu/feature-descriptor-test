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
