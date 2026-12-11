#!/usr/bin/env python3
"""End-to-end regression test for the Python 3 port of stages 3-6a.

Runs the modelling pipeline in a scratch directory with the parameters from
README.md and checks the result against the artefacts committed from the
original Python 2 run:

  split      data_ALL/TRAIN/TEST.csv          byte-identical
  filter     Z_score_mean_std__*.csv          descriptor names selected
  filterApply data_TEST_appliedFILTERandZ.csv Z-scored test values
  model      training_weights.csv             SVM weights
             sorted_test_instances.csv        per-instance predictions
             threshold_metrics.csv            accuracy / MCC vs threshold

The reference artefacts live under reference/published/; the code under
pipeline/. This checks the PORT, not a dataset: it drives subsetSplit.py over
the committed descriptor tables, exactly as the paper did. To run the published
data through the current dataset-driven path instead, use
    tools/run.py all --dataset published_286

Numeric comparisons use a tolerance of 1e-9: the committed files were written
by Python 2's str(), which truncates to 12 significant digits, so agreement
closer than that cannot be demonstrated from them.

Stage 4 performs 15-fold CV over a 15-point C grid plus a Powell optimisation
on 1588 features, so a full run takes a few minutes.

Usage:
    tools/validate_pipeline.py              # stages 3,4,5,6a (several minutes)
    tools/validate_pipeline.py --stages 3   # just the split (seconds)
    tools/validate_pipeline.py --keep       # leave the scratch directory behind

Exits 0 if every check passes, 1 otherwise.
"""

import argparse
import csv
import math
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PIPELINE = os.path.join(ROOT, "pipeline")
REFERENCE = os.path.join(ROOT, "reference", "published")
PY = sys.executable
TOL = 1e-9

# parameters from README.md
SPLIT_ARGS = ["200184", "85", "descriptors_AMP.csv", "1", "descriptors_decoy.csv", "-1"]
FILTER_ARGS = ["200184", "1.0", "0.95", "1E-4", "1E6", "15", "0.2",
               "1E-3", "1E1", "15", "1E-2", "10"]
SVC_ARGS = ["200184", "1E-4", "1E7", "15", "0.2", "1E-4", "1E3", "20", "1E-2"]

VARIANT = "intersect_noflip"   # the published model

results = []


def record(name, ok, detail=""):
    results.append((name, ok, detail))
    print("    %-46s %s%s" % (name, "PASS" if ok else "FAIL",
                              ("  " + detail) if detail else ""))


def run(script, args, cwd, log):
    cmd = [PY, os.path.join(PIPELINE, script)] + args
    with open(os.path.join(cwd, log), "w") as fh:
        proc = subprocess.run(cmd, cwd=cwd, stdout=fh, stderr=subprocess.STDOUT)
    if proc.returncode != 0:
        print(open(os.path.join(cwd, log)).read()[-1500:])
        sys.exit("    %s failed (exit %d)" % (script, proc.returncode))


def rows(path):
    with open(path) as fh:
        return list(csv.reader(fh))


def cmp_bytes(name, a, b):
    with open(a, "rb") as fa, open(b, "rb") as fb:
        record(name, fa.read() == fb.read(), "byte-identical")


PROB_TOL = 2e-2   # see cmp_numeric()


def cmp_numeric(name, ref, new, skip_cols=0, key_cols=0, loose_cols=()):
    """Compare two CSVs: identical headers, identical key columns, |delta| <= TOL.

    Columns named in loose_cols are held to PROB_TOL instead. That is for the
    Platt-scaled class probabilities: SVC(probability=True) fits them with
    libsvm's own internal 5-fold cross-validation, whose fold assignment is
    not reproducible across the libsvm revisions bundled with scikit-learn
    0.19 and 1.x. The decision function itself, and therefore every predicted
    class and every threshold metric, is unaffected.
    """
    a, b = rows(ref), rows(new)
    if a[0] != b[0]:
        record(name, False, "headers differ")
        return
    if len(a) != len(b):
        record(name, False, "%d vs %d rows" % (len(a) - 1, len(b) - 1))
        return
    if key_cols and [r[:key_cols] for r in a[1:]] != [r[:key_cols] for r in b[1:]]:
        record(name, False, "row identity/order differs")
        return
    worst = 0.0
    worst_loose = 0.0
    for ra, rb in zip(a[1:], b[1:]):
        for idx, (x, y) in list(enumerate(zip(ra, rb)))[skip_cols:]:
            try:
                fx, fy = float(x), float(y)
            except ValueError:
                if x != y:
                    record(name, False, "non-numeric field %r vs %r" % (x, y))
                    return
                continue
            if math.isnan(fx) and math.isnan(fy):
                continue
            delta = abs(fx - fy)
            if a[0][idx] in loose_cols:
                worst_loose = max(worst_loose, delta)
            else:
                worst = max(worst, delta)
    detail = "max |delta| = %.2e" % worst
    if loose_cols:
        detail += "; %s <= %.2e" % ("/".join(loose_cols), worst_loose)
    record(name, worst <= TOL and worst_loose <= PROB_TOL, detail)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stages", default="3,4,5,6a",
                    help="comma-separated subset of 3,4,5,6a (default: all)")
    ap.add_argument("--keep", action="store_true", help="keep the scratch directory")
    args = ap.parse_args()
    stages = [s.strip() for s in args.stages.split(",")]

    work = tempfile.mkdtemp(prefix="validate_pipeline.")
    print("scratch directory: %s\n" % work)
    try:
        # ---------------- stage 3: split ----------------
        d3 = os.path.join(work, "3_split")
        os.makedirs(d3)
        for f in ("descriptors_AMP.csv", "descriptors_decoy.csv"):
            shutil.copy(os.path.join(REFERENCE, "descriptors", f), d3)
        if "3" in stages:
            print("3_split/subsetSplit.py")
            run("subsetSplit.py", SPLIT_ARGS, d3, "stage3.log")
            for f in ("data_ALL.csv", "data_TRAIN.csv", "data_TEST.csv"):
                cmp_bytes("split/" + f, os.path.join(REFERENCE, "split", f),
                          os.path.join(d3, f))
        else:   # downstream stages still need the split
            run("subsetSplit.py", SPLIT_ARGS, d3, "stage3.log")

        # ---------------- stage 4: L1-SVC filter ----------------
        d4 = os.path.join(work, "4_filter_L1SVC")
        os.makedirs(d4)
        shutil.copy(os.path.join(d3, "data_TRAIN.csv"), d4)
        if "4" in stages:
            print("4_filter_L1SVC/filter_L1SVC.py  (several minutes)")
            run("filter_L1SVC.py", ["data_TRAIN.csv"] + FILTER_ARGS,
                d4, "stage4.log")
            for variant in ("filterOnly", "union_noflip", VARIANT,
                            "union_noflip_dummythresh"):
                f = "Z_score_mean_std__%s.csv" % variant
                ref = [n for n in rows(os.path.join(REFERENCE, "filter", f))[0] if n]
                new = [n for n in rows(os.path.join(d4, f))[0] if n]
                if variant in ("filterOnly", VARIANT, "union_noflip_dummythresh"):
                    record("4_filter/%s descriptors selected" % variant,
                           ref == new, "%d selected, names and order match" % len(new)
                           if ref == new else "py2 %d vs py3 %d" % (len(ref), len(new)))
                else:
                    # union_noflip collects anything selected in >=1 of 15 folds, so it
                    # tracks the liblinear solution at large C and is not expected to
                    # match exactly; report it without failing the run.
                    print("    %-46s INFO  py2 %d vs py3 %d descriptors"
                          % ("4_filter/union_noflip (informational)", len(ref), len(new)))

        # ---------------- stage 5: apply filter to test set ----------------
        d5 = os.path.join(work, "5_filterApply", VARIANT)
        os.makedirs(d5)
        shutil.copy(os.path.join(d3, "data_TEST.csv"), d5)
        zsrc = d4 if "4" in stages else os.path.join(REFERENCE, "filter")
        shutil.copy(os.path.join(zsrc, "Z_score_mean_std__%s.csv" % VARIANT), d5)
        if "5" in stages or "6a" in stages:
            print("5_filterApply/applyFilter.py")
            run("applyFilter.py",
                ["data_TEST.csv", "Z_score_mean_std__%s.csv" % VARIANT], d5, "stage5.log")
            if "5" in stages:
                cmp_numeric("5_filterApply/data_TEST_appliedFILTERandZ.csv",
                            os.path.join(REFERENCE, "model", VARIANT,
                                         "data_TEST_appliedFILTERandZ.csv"),
                            os.path.join(d5, "data_TEST_appliedFILTERandZ.csv"),
                            skip_cols=3, key_cols=3)

        # ---------------- stage 6a: linear SVC ----------------
        if "6a" in stages:
            d6 = os.path.join(work, "6a_linearSVC", VARIANT)
            os.makedirs(d6)
            train = "data_TRAIN_FILTERandZ__%s.csv" % VARIANT
            shutil.copy(os.path.join(zsrc, train), d6)
            shutil.copy(os.path.join(d5, "data_TEST_appliedFILTERandZ.csv"), d6)
            print("6a_linearSVC/linearSVC.py")
            run("linearSVC.py",
                [train, "data_TEST_appliedFILTERandZ.csv"] + SVC_ARGS, d6, "stage6a.log")
            ref6 = os.path.join(REFERENCE, "model", VARIANT)
            cmp_numeric("6a_linearSVC/training_weights.csv",
                        os.path.join(ref6, "training_weights.csv"),
                        os.path.join(d6, "training_weights.csv"))
            cmp_numeric("6a_linearSVC/sorted_test_instances.csv",
                        os.path.join(ref6, "sorted_test_instances.csv"),
                        os.path.join(d6, "sorted_test_instances.csv"),
                        skip_cols=3, key_cols=3, loose_cols=("P(-1)", "P(+1)"))
            cmp_numeric("6a_linearSVC/threshold_metrics.csv",
                        os.path.join(ref6, "threshold_metrics.csv"),
                        os.path.join(d6, "threshold_metrics.csv"))
    finally:
        if args.keep:
            print("\nscratch directory kept: %s" % work)
        else:
            shutil.rmtree(work, ignore_errors=True)

    failed = [n for n, ok, _ in results if not ok]
    print("\n%d checks, %d failed" % (len(results), len(failed)))
    print("ALL CHECKS PASSED" if not failed else "FAILED: " + ", ".join(failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
