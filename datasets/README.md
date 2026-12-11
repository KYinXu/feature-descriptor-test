# Datasets

One directory per training dataset. `tools/run.py --dataset <name>` takes the
directory name; adding a dataset needs no code change.

## What a dataset directory must contain

    datasets/<name>/
        dataset.toml      the manifest (below)
        <split>.csv       one per split, each: id,label,sequence
        provenance/       optional: the raw files it was built from, papers, etc.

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
name = "expanded_combined"
train_split = "train"           # the split the filter trains on
eval_split = "validation"       # held-out split the model is scored on
curate_against = "_holdout/sanity_test.csv"   # "" to disable curation

[splits]                        # declaration order is preserved
train = "train.csv"
validation = "validation.csv"
test = "test.csv"

[labels]
"1" = "AMP"
"0" = "decoy"

[meta]                          # free-form; goes nowhere but the reader
notes = """..."""
```

`eval_split` defaults to the first held-out split. Splits that are neither
`train_split` nor `eval_split` are never read by any stage — that is how a test
split stays untouched while you iterate on validation.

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
