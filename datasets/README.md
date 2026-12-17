# Datasets

One directory per training dataset. `tools/run.py --dataset <name>` takes the
directory name; adding a dataset needs no code change.

## What a dataset directory must contain

    datasets/<name>/
        dataset.toml      the manifest (below)
        data.csv          one labeled file: id,label,sequence
        provenance/       optional: the raw files it was built from, papers, etc.

That is the whole of it. You do not partition the data yourself: name the one
file and `tools/run.py` draws the train/validation split. A dataset that
arrived already partitioned can declare its own splits instead — see
"Bringing your own partition" below.

Split CSVs need a header line and three named columns:

    id,label,sequence
    AP00001,1,GLWSKIKEVGKEAAKAAAKAAGKAALGAVSEAV

- `id` — any unique string. Never compared against other datasets' ids; curation
  matches on sequence alone, because these sets use unrelated naming schemes.
- `label` — `1` for AMP (response `+1`), `0` for decoy (response `-1`).
- `sequence` — one-letter amino acids. Whitespace is stripped and the sequence
  upper-cased on load.

ROW ORDER MATTERS and is preserved. `filter_L1SVC.py` draws its CV folds with
`StratifiedShuffleSplit` over the rows as ordered, so reordering a split file
changes which descriptors are selected. A run is a function of the file as
written.

Rows propy cannot describe are dropped by the `curate` stage rather than
rejected here: a residue outside the 20 standard amino acids, or fewer than 8
residues (propy's PseAAC needs length > v_lambda = 7). `descripGen.py` calls
`sys.exit()` on the first such sequence, so they would otherwise abort
descriptor generation part-way.

## The manifest

```toml
name = "my_dataset"
data = "data.csv"               # the one labeled file
curate_against = "_holdout/sanity_test.csv"   # "" to disable curation

[labels]
"1" = "AMP"
"0" = "decoy"

[meta]                          # free-form; goes nowhere but the reader
notes = """..."""
```

That is enough. Everything about the partition has a default:

```toml
[split]                         # every key optional
train_fraction = 0.85           # the paper's 85/15
seed = 200184                   # the paper's seed
stratify = true                 # hold the AMP/decoy ratio in both parts
train_name = "train"            # what the two parts are called
eval_name = "validation"
```

### Which method draws it

`[split] method` picks between two draws. They land on different partitions;
the choice is about what you want to compare against.

| method | where it splits | stratified | use it when |
|---|---|---|---|
| `stratified` (default) | the sequences, before curation | yes | a new dataset |
| `subsetSplit` | the descriptor tables, after generation | no | reproducing a pre-port run |

`subsetSplit` hands the work to `pipeline/subsetSplit.py`, the original script,
called exactly as the old runbooks called it:

```toml
[split]
method = "subsetSplit"
train_percent = 85          # subsetSplit.py takes a percentage
seed = 200184
```

It concatenates the AMP descriptor table and the decoy table, in that order,
and shuffles the whole thing with Python 2.7's index arithmetic. So:

- **Not stratified.** A balanced input does not give balanced parts.
- **The parts are named `train` and `test`**, because the script writes
  `data_TRAIN.csv` / `data_TEST.csv`. `train_name`, `eval_name`,
  `train_fraction` and `stratify` are rejected with this method.
- **Row order inside each part is the shuffle's**, not the file's.
- **`data.csv` row order is load-bearing**: put the AMP rows first, then the
  decoys, each in the order of the original sequence files. That is the order
  the shuffle runs over, so changing it changes the partition.
- **Curation must be off** (`curate_against = ""`) to reproduce an uncurated
  run: removing a row changes the row count the shuffle runs over.

### How the stratified partition is drawn

- **Before curation**, so it is a function of the data file and the seed alone.
  Editing the holdout probe re-curates but never re-draws, and a row removed by
  curation does not pull a different row into training. The cost is that the
  realised fractions drift a little from `train_fraction`; the run prints what
  they came out as.
- **Stratified by class** unless you say otherwise, so the file's AMP/decoy
  ratio is held in both parts.
- **Row order inside each part follows the source file.** This is load-bearing,
  for the reason under ROW ORDER MATTERS above.
- **Recorded in `runs/<run>/run.toml` under `[split]`**, so a run directory
  always says which partition produced it.

Reproducing a run therefore takes the data file and the seed, and nothing else.
Change the seed and the same file gives a different partition: the cheap way to
see how much a result depends on which rows happened to land in training.

## Bringing your own partition

A dataset that arrived already split declares `[splits]` instead of `data`, and
those files are used exactly as given — nothing is drawn:

```toml
name = "expanded_combined"
train_split = "train"           # the split the filter trains on
eval_split = "validation"       # held-out split the model is scored on

[splits]                        # declaration order is preserved
train = "train.csv"
validation = "validation.csv"
test = "test.csv"
```

`eval_split` defaults to the first held-out split. Splits that are neither
`train_split` nor `eval_split` are never read by any stage — that is how a test
split stays untouched while you iterate on validation.

`data` and `[splits]` are mutually exclusive; a manifest with both is rejected.
`published_286` declares `[splits]` because its partition is the published one,
and redrawing it would stop it reproducing the paper.

## The holdout probe

`_holdout/sanity_test.csv` is 31 well-characterised peptides held out of every
dataset. `curate` removes from all splits any row repeating one of them:

| kind | rule |
|---|---|
| exact | identical sequence |
| fragment | one sequence is a contiguous substring of the other |
| variant | ≥90% similar by `difflib.SequenceMatcher` |

Fragments and variants go too: a truncation of, or a one- or two-residue
substitution in, a probe peptide still leaks it into training.

`R9` is exempt from *fragment* matching (exact and variant still apply). It is a
nine-residue poly-arginine control, so any arginine-rich designed peptide
contains it by construction and a substring hit says nothing about leakage.

Each run records what it dropped in `runs/<run>/curation/REMOVED_SEQUENCES.txt`.
