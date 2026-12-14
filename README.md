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
    tools/        run.py, compare.py, and the two validators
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

| dataset | train | splits | curated against holdout |
|---|---:|---|---|
| `published_286` | 486 | train, test | no — see below |
| `expanded_alpha_only` | 2658 | train, validation | yes |
| `expanded_combined` | 2700 | train, validation, test | yes |

`datasets/_holdout/sanity_test.csv` is a 31-sequence probe held out of
everything. Curation removes from every split any row that repeats one of its
sequences — exact, fragment (substring), or ≥90% variant — judged on the
sequence and never on the id. Without it the probe is not a probe: the
`expanded_combined` files arrived with 21 repeats, 5 of them exact, spread
across all three splits.

`published_286` declares no holdout deliberately. Its `train.csv` / `test.csv`
reproduce the **published partition**, recovered from
`reference/published/split/data_{TRAIN,TEST}.csv` by joining the
`descFile`/`seqIndex` columns back to the original sequence files; curating it
would change that partition and it would stop reproducing the paper. It is the
control: the same code path over the paper's own data.

## Two different questions

- **Does the port still compute the published answer?**
  `tools/validate_pipeline.py` — drives `subsetSplit.py` over the committed
  descriptor tables exactly as the paper did, and compares against
  `reference/published/`. This is the byte-level guarantee.
- **What descriptors does this dataset select?**
  `tools/run.py` — the dataset-driven path, with the partition taken from the
  dataset rather than drawn fresh.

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
