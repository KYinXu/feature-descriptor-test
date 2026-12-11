# reference/published/

The artefacts committed from the **original Python 2 run** of the PNAS 2016
pipeline. These are the ground truth `tools/validate_pipeline.py` and
`tools/validate_port.py` check the Python 3 port against. Treat them as
read-only: regenerating them would destroy the thing being validated.

    descriptors/   descriptors_AMP.csv, descriptors_decoy.csv   (286 + 286 x 1588)
    split/         data_TRAIN.csv (486 rows), data_TEST.csv (86 rows)
    filter/        Z_score_mean_std__*.csv, CValGridSearch.csv/.png,
                   data_TRAIN_FILTERandZ__*.csv
    filterApply/   per variant: the Z-scored test data
    model/         per variant: svc.pkl, training_weights.csv,
                   sorted_test_instances.csv, threshold_metrics.csv, figures
    predict/       stage 7 examples: AMPs/ and timing/

The published model is the `intersect_noflip` variant: 12 descriptors, accuracy
0.941860, MCC 0.885880, AUROC 0.981. `model/intersect_noflip_2/` is a second
run of the same variant that was committed alongside it.

`split/data_TRAIN.csv` is also where `datasets/published_286/{train,test}.csv`
came from: its `descFile`/`seqIndex` columns were joined back to the sequence
files to recover the published partition at sequence level. All 572 rows agree
with `descriptors/` on both `length` and `netCharge`.

Two things in here do not reproduce exactly, neither a port defect — the Platt
scaling probabilities in `sorted_test_instances.csv` (libsvm's internal CV fold
assignment is not stable across versions) and `union_noflip`'s descriptor count
(the L1 solution at large C differs between liblinear versions). See
`docs/PORT_NOTES.md`.
