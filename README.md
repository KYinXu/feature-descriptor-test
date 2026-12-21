# AMP feature-descriptor selection

Find which of 1588 sequence descriptors matter for telling antimicrobial
peptides from decoys — on any training dataset you can put in a CSV.

The method and the original code are from Lee, Fulan, Wong & Ferguson,
*Mapping membrane activity in undiscovered peptide sequence space using machine
learning*, **PNAS** 113(48):13588–13593 (2016),
[doi:10.1073/pnas.1609893113](https://doi.org/10.1073/pnas.1609893113). The
science is theirs. This repository ports it to Python 3 and makes the dataset a
parameter instead of a fixture.

## Use

    conda env create -f environment.yml
    conda activate amps-py3

    tools/run.py all --dataset published_286        # the paper's own data
    tools/run.py all --dataset expanded_combined
    tools/compare.py                                # collate across runs

One command, six stages, all output under `runs/<dataset>__<config>/`:

| stage | does | writes |
|---|---|---|
| `curate` | drop sequences repeating the holdout probe, and ones propy cannot describe | `curation/` |
| `descriptors` | the 1588-descriptor table, per split per class | `descriptors/` |
| `assemble` | the splits in the format the filter expects, keeping the dataset's own partition | `assembled/` |
| `filter` | L1-SVC feature selection on the training split | `filter/` |
| `model` | train a classifier per surviving variant, score it on the held-out split | `model/<variant>/` |
| `report` | what came out, and which descriptors | `FEATURES.md`, `features/<variant>.csv`, `selected_features.csv` |

Resumable: each stage checks for its own finished output, so an interrupted run
costs at most the stage in flight. `--force <stage>` redoes one anyway. Run a
single stage by naming it instead of `all`.

## Layout

    pipeline/     the stage scripts, propy3, aaindex. CODE ONLY -- never written to
    datasets/     one directory per training dataset, each with a dataset.toml
    configs/      parameter sets; published-params.toml is the paper's
    runs/         one directory per dataset x config. All output lands here
    results/      cross-run comparison, written by tools/compare.py
    reference/    the committed Python 2 artefacts the port is validated against
    tools/        run.py, compare.py, sanity_check.py, and the validators
    docs/         port notes, the original stage-by-stage workflow, propy papers
    legacy/       unported Python 2 / MATLAB stages (see legacy/README.md)

Every pipeline script reads its inputs from `argv` and writes fixed filenames
into the current directory, so **the working directory is the output
directory**. `tools/run.py` exploits that: it `cd`s into a run directory and
leaves the scripts themselves untouched, which is what keeps the port's
verified numerics intact. Do not add `--outdir` options to them.

## Adding a dataset

Drop a directory under `datasets/` — one labeled CSV and a manifest, no
code change needed:

    datasets/my_dataset/
        dataset.toml
        data.csv             id,label,sequence   (label 1 = AMP, 0 = decoy)

```toml
name = "my_dataset"
data = "data.csv"
curate_against = "_holdout/sanity_test.csv"

[labels]
"1" = "AMP"
"0" = "decoy"
```

Then `tools/run.py all --dataset my_dataset`. You do not partition the data:
`run.py` draws the train/validation split itself — 85/15, stratified by class,
seed 200184, the paper's — before curation, and records it in the run's
`run.toml`. Override any of that under `[split]`:

```toml
[split]
train_fraction = 0.7
seed = 12345
```

A dataset that arrived already partitioned declares `[splits]` instead and its
files are used as given; that is what `published_286` does, because its
partition is the published one. See `datasets/README.md` for the contract in
full.

## Datasets here

| dataset | rows | partition | curated against holdout |
|---|---:|---|---|
| `published_286` | 572 | its own, the published one | no — see below |
| `balanced_947` | 1894 | 85/15 stratified, seed 200184, now pinned as rows | yes |
| `balanced_1011` | 2022 | 85/15 stratified, seed 200184, now pinned as rows | yes |
| `retrain_947_archivesplit` | 1894 | the archived Python 2.7 partition | no |
| `retrain_1011_archivesplit` | 2022 | the archived Python 2.7 partition | no |
| `expanded_alpha_only` | 2957 | its own | yes |
| `expanded_combined` | 3332 | its own, 3-way | yes |

`balanced_947` and `retrain_947_archivesplit` are the **same 1894 peptides under
two different partitions**, and likewise for the 1011 pair. That is deliberate:
it is the comparison that isolates how much a result depends on which rows
landed in training. They are not interchangeable, though — the `retrain_*` sets
declare `curate_against = ""`, so they keep the sanity-probe overlaps the
`balanced_*` sets drop (16 rows for 947, 22 for 1011).

The `balanced_*` sets declare `[splits]` rather than a single `data.csv`, but
their partition *was* drawn by `draw_partition()` from
`provenance/<n>x<n>data.csv` with the defaults above. Pinning it as rows means
reproducing it no longer depends on reproducing Python's `random.Random()`
shuffle.

`published_286` declares no holdout deliberately. Its `train.csv` / `test.csv`
reproduce the **published partition**, recovered from
`reference/published/split/data_{TRAIN,TEST}.csv` by joining the
`descFile`/`seqIndex` columns back to the original sequence files; curating it
would change that partition and it would stop reproducing the paper. It is the
control: the same code path over the paper's own data.

## How the filter chooses C

The filter stage fits an L1-penalised linear SVC, which minimises
`‖w‖₁ + C·Σ loss`. Because C multiplies the *loss*, the effective penalty
weight is `1/C`: **higher C means weaker regularisation and more descriptors**.
This is the opposite of the lasso convention, where `λ` multiplies the penalty.
A descriptor is "selected" when its weight is exactly zero — the `‖w‖₁` corner
puts a dead zone at the origin, so selection is a structural property, not a
small-number test.

C is chosen by cross-validation over a log-spaced grid (`Cmin`, `Cmax`, `nC`).
Two rules are available, set by `[filter] seTol`:

| `seTol` | rule |
|---:|---|
| `0` | **the published rule.** C is the `argmax` of mean CV accuracy, then refined by Powell. This is what `published-params.toml` uses and what reproduces the paper. |
| `> 0` | **the one-standard-error rule** (Breiman, Friedman, Olshen & Stone 1984; `glmnet`'s `lambda.1se`). Among grid points whose mean CV accuracy is within `seTol` standard errors of the best, take the **most regularised** — the smallest C the cross-validation cannot distinguish from the peak. |

Why the second rule exists: L1 support grows steeply with C while CV accuracy
plateaus, so `argmax` compares statistically tied points and lands wherever fold
noise puts it inside the plateau — and the plateau extends toward large C. On
these datasets that means ~160 of 1350 descriptors selected per fold, most of
them marginal, and two partitions of the same peptides then agree on only a
third of the selected set (Jaccard 0.327 for 947, 0.487 for 1011). The tie-break
is what makes selection reproducible. The standard error is `std/sqrt(n_CV)`;
note the `n_CV` resamples **overlap**, so that understates the true error and
`seTol = 1` is a tight band — `seTol = sqrt(n_CV)` recovers the full across-fold SD.

**Powell refinement is skipped whenever `seTol > 0`.** Powell's method is a
derivative-free local optimiser: it minimises by successive line searches,
building its own direction set, needing no gradient — which is why it suits an
objective like CV accuracy that has no usable derivative in C. But it minimises
`-mean CV accuracy`, so refining from the 1-SE rule's C walks straight back to
the peak and undoes the tie-break; the grid search and the refinement would be
optimising different things. With the rule active the grid sets the resolution
instead, so `nC` must be raised: at `nC = 15` over four decades consecutive C
values differ by a factor of 1.93 — one grid step takes the support from 82 to
155 descriptors — and the rule has nowhere to land between them. `optFtol` is
unused while the rule is on.

Configs differing only in this rule are directly comparable:

    configs/published-params.toml   seTol = 0.0,  nC = 15   the paper's
    configs/onese-params.toml       seTol = 1.0,  nC = 40   1-SE, finer grid

## Two different questions

- **Does the port still compute the published answer?**
  `tools/validate_pipeline.py` — drives `subsetSplit.py` over the committed
  descriptor tables exactly as the paper did, and compares against
  `reference/published/`. This is the byte-level guarantee.
- **What descriptors does this dataset select?**
  `tools/run.py` — the dataset-driven path, on any data you give it.

They are not the same test, and `published_286` is where they meet.

## Credit and provenance

Original method and code: Lee *et al.*, PNAS 2016 (above). The vendored
descriptor library is propy (Cao *et al.*, *Bioinformatics* 29(7):960, 2013),
with two corrections the original authors made to its CTD groups — a missing
`C` in van der Waals group 1, and `_Polarity` groups 2 and 3 mistranscribed
from `_Polarizability` — traceable to Table 2 of Li *et al.*, *PROFEAT*,
*Nucleic Acids Research* 34:W32–W37 (2006). Both are already applied in
`pipeline/propy3/`.

See `docs/PORT_NOTES.md` for the Python 3 port and its verification, and
`docs/ORIGINAL_WORKFLOW.md` for the original stage-by-stage commands.
