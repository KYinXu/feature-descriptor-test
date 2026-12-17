#!/usr/bin/env python3
"""Score a run's trained classifier on the sanity probe.

    tools/sanity_check.py --run expanded_combined__published-params
    tools/sanity_check.py --run <run> --variant union_noflip
    tools/sanity_check.py --run <run> --peptides my_peptides.csv

datasets/_holdout/sanity_test.csv is 31 well-characterised peptides that
curation keeps out of every dataset that opts in. Nothing trains or scores on
them during a run, which is the point: they stay available as an independent
check afterwards. This is that check.

What it does, per variant:

  1. generates the 1588 descriptors for the peptides      (pipeline/descripGen.py)
  2. selects and Z-scores the ones the filter kept, using
     the run's own Z_score_mean_std file, then predicts    (pipeline/predictSVC.py)
  3. joins the predictions back to the peptide ids and prints the table

Output lands in runs/<run>/sanity/. Neither pipeline script is modified: both
are called exactly as every other stage calls them.

The probe is small and deliberately mixed -- AMPs, designed peptides that are
not membrane-active, and controls like poly-arginine. Read the result as a smoke
test of a model's behaviour, not as a benchmark.
"""

import argparse
import csv
import math
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PIPELINE = os.path.join(ROOT, "pipeline")
AAINDEX = os.path.join(PIPELINE, "aaindex") + os.sep
RUNS = os.path.join(ROOT, "runs")
PROBE = os.path.join(ROOT, "datasets", "_holdout", "sanity_test.csv")

VARIANTS = ("filterOnly", "union_noflip", "union_noflip_dummythresh",
            "intersect_noflip")
DEFAULT_VARIANT = "intersect_noflip"

STANDARD_AA = set("ACDEFGHIKLMNPQRSTVWY")
MIN_LENGTH = 8          # propy's PseAAC needs length > v_lambda = 7


def rel(path):
    return os.path.relpath(path, ROOT)


def run_script(script, args, cwd, log):
    cmd = [sys.executable, os.path.join(PIPELINE, script)] + [str(a) for a in args]
    logpath = os.path.join(cwd, log)
    with open(logpath, "w") as fh:
        proc = subprocess.run(cmd, cwd=cwd, stdout=fh, stderr=subprocess.STDOUT)
    if proc.returncode:
        tail = "".join(open(logpath, errors="replace").readlines()[-25:])
        sys.exit("%s failed (exit %d); tail of %s:\n%s"
                 % (script, proc.returncode, rel(logpath), tail))


def load_peptides(path):
    with open(path, newline="") as fh:
        rows = [r for r in csv.DictReader(fh) if r.get("sequence")]
    if not rows:
        sys.exit("%s holds no rows with a sequence" % rel(path))
    out = []
    for i, r in enumerate(rows, 1):
        for key in ("id", "label", "sequence"):
            if r.get(key) is None:
                sys.exit("%s row %d: missing '%s' column" % (rel(path), i, key))
        seq = r["sequence"].strip().upper()
        odd = sorted(set(seq) - STANDARD_AA)
        if odd:
            sys.exit("%s: %s holds non-standard residue(s) %s, which propy "
                     "cannot describe" % (rel(path), r["id"], ", ".join(odd)))
        if len(seq) < MIN_LENGTH:
            sys.exit("%s: %s is %d residues, shorter than the %d propy needs"
                     % (rel(path), r["id"], len(seq), MIN_LENGTH))
        out.append({"id": r["id"].strip(), "label": r["label"].strip(),
                    "sequence": seq})
    return out


def describe(peptides, workdir, force):
    """The descriptor table for the peptides; reused when unchanged."""
    seqs = os.path.join(workdir, "seqs.txt")
    text = "".join("%d %s\n" % (i, p["sequence"]) for i, p in enumerate(peptides, 1))
    desc = os.path.join(workdir, "descriptors.csv")
    used = os.path.join(workdir, "seqs.used.txt")
    if (not force and os.path.exists(desc) and os.path.exists(used)
            and open(used).read() == text):
        print("  descriptors    reusing %s (%d peptides, unchanged)"
              % (rel(desc), len(peptides)))
        return desc
    open(seqs, "w").write(text)
    print("  descriptors    generating for %d peptides ..." % len(peptides))
    for junk in ("descriptors.csv", "descriptors_headers.csv",
                 "descriptors_values.csv"):
        p = os.path.join(workdir, junk)
        if os.path.exists(p):
            os.remove(p)
    run_script("descripGen.py", [AAINDEX, seqs, 1, len(peptides)],
               cwd=workdir, log="descripGen.log")
    produced = os.path.join(workdir, "descriptors.csv")
    if not os.path.exists(produced):
        sys.exit("descripGen.py produced no descriptors.csv in %s" % rel(workdir))
    open(used, "w").write(text)
    return produced


def dataset_of(run_dir):
    """The dataset name a run recorded, or the one its directory name implies."""
    toml = os.path.join(run_dir, "run.toml")
    if os.path.exists(toml):
        for line in open(toml):
            if line.startswith("dataset = "):
                return line.split("=", 1)[1].strip().strip('"')
    base = os.path.basename(run_dir.rstrip(os.sep))
    return base.split("__")[0] if "__" in base else base


def runs_with_models():
    """Run directories that hold at least one trained variant."""
    if not os.path.isdir(RUNS):
        return []
    out = []
    for name in sorted(os.listdir(RUNS)):
        mdir = os.path.join(RUNS, name, "model")
        if not os.path.isdir(mdir):
            continue
        trained = [v for v in VARIANTS
                   if os.path.exists(os.path.join(mdir, v, "svc.pkl"))]
        if trained:
            out.append((name, trained))
    return out


def no_classifier_message(run_dir, variant, svc):
    """Say which of the several reasons there is no classifier here.

    They need different answers, and the difference is not obvious from the
    missing path alone: a run whose model stage never ran, a run from before
    this layout existed, and a variant that legitimately selected nothing.
    """
    dataset = dataset_of(run_dir)
    mdir = os.path.join(run_dir, "model")
    trained = [v for v in VARIANTS
               if os.path.exists(os.path.join(mdir, v, "svc.pkl"))]
    lines = ["no classifier at %s" % rel(svc), ""]

    if not os.path.isdir(mdir) or not os.listdir(mdir):
        lines += [
            "This run has no trained models at all. Either its model stage has",
            "not run, or the directory predates the current pipeline (the two",
            "expanded_* runs were produced by the previous codebase and hold",
            "only curation/ and a report).",
            "",
            "    tools/run.py all --dataset %s" % dataset,
        ]
    elif not trained:
        lines += ["Its model/ holds no svc.pkl: training did not finish.",
                  "",
                  "    tools/run.py model --dataset %s --force model" % dataset]
    else:
        zfile = os.path.join(run_dir, "filter",
                             "Z_score_mean_std__%s.csv" % variant)
        empty = (os.path.exists(zfile)
                 and not [n for n in next(csv.reader(open(zfile))) if n])
        if empty:
            lines += ["%s selected no descriptors in this run, so it was never"
                      % variant,
                      "trained. That is a real result, not a failure."]
        else:
            lines += ["%s is not among this run's trained variants." % variant]
        lines += ["", "  trained here: %s" % ", ".join(trained),
                  "", "    tools/sanity_check.py --run %s --variant %s"
                  % (os.path.basename(run_dir.rstrip(os.sep)), trained[0])]

    others = [(n, t) for n, t in runs_with_models()
              if n != os.path.basename(run_dir.rstrip(os.sep))]
    if others:
        lines += ["", "Runs that do have trained models:"]
        for name, trained in others:
            lines.append("  %-42s %s" % (name, ", ".join(trained)))
    return "\n".join(lines)


def predict(run_dir, variant, desc_csv, outdir):
    """Run the variant's classifier over the descriptor table."""
    vdir = os.path.join(run_dir, "model", variant)
    svc = os.path.join(vdir, "svc.pkl")
    zfile = os.path.join(vdir, "Z_score_mean_std__%s.csv" % variant)
    if not os.path.exists(svc):
        sys.exit(no_classifier_message(run_dir, variant, svc))
    if not os.path.exists(zfile):
        sys.exit("no %s beside the classifier" % rel(zfile))

    os.makedirs(outdir, exist_ok=True)
    local_desc = os.path.join(outdir, "descriptors.csv")
    shutil.copyfile(desc_csv, local_desc)
    shutil.copyfile(zfile, os.path.join(outdir, os.path.basename(zfile)))
    shutil.copyfile(svc, os.path.join(outdir, "svc.pkl"))
    run_script("predictSVC.py",
               ["descriptors.csv", os.path.basename(zfile), "svc.pkl"],
               cwd=outdir, log="predictSVC.log")

    path = os.path.join(outdir, "descriptors_PREDICTIONS_unsorted.csv")
    if not os.path.exists(path):
        sys.exit("predictSVC.py produced no predictions in %s" % rel(outdir))
    with open(path, newline="") as fh:
        return list(csv.DictReader(fh))


def mcc(tp, tn, fp, fn):
    den = math.sqrt((tp + fp) * (tp + fn) * (tn + fp) * (tn + fn))
    return ((tp * tn - fp * fn) / den) if den else None


def report(peptides, preds, variant, n_desc):
    """Print the per-peptide table and the totals."""
    by_index = {p["seqIndex"]: p for p in preds}
    print("")
    print("  %-14s %-5s %-6s %-11s %-9s %s"
          % ("peptide", "label", "pred", "dist", "P(AMP)", ""))
    print("  " + "-" * 62)
    tp = tn = fp = fn = 0
    for i, pep in enumerate(peptides, 1):
        row = by_index.get(str(i))
        if row is None:
            print("  %-14s  no prediction returned" % pep["id"])
            continue
        pred = int(row["prediction"])
        truth = 1 if pep["label"] == "1" else -1
        hit = (pred == truth)
        if truth > 0:
            tp += hit
            fn += not hit
        else:
            tn += hit
            fp += not hit
        print("  %-14s %-5s %-6s %-11.4f %-9.4f %s"
              % (pep["id"], "AMP" if truth > 0 else "decoy",
                 "AMP" if pred > 0 else "decoy",
                 float(row["distToMargin"]), float(row["P(+1)"]),
                 "" if hit else "<- miss"))
    n = tp + tn + fp + fn
    print("  " + "-" * 62)
    if not n:
        print("  nothing scored")
        return
    m = mcc(tp, tn, fp, fn)
    print("  %s, %d descriptors" % (variant, n_desc))
    print("  accuracy  %.4f  (%d of %d)" % ((tp + tn) / n, tp + tn, n))
    print("  MCC       %s" % ("%.4f" % m if m is not None else
                              "undefined (one class predicted throughout)"))
    print("  AMP       %d of %d called AMP" % (tp, tp + fn))
    print("  decoy     %d of %d called decoy" % (tn, tn + fp))


def main():
    ap = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", required=True,
                    help="run directory name under runs/, or a path to one")
    ap.add_argument("--variant", default=DEFAULT_VARIANT, choices=VARIANTS,
                    help="which trained variant to use (default %s)" % DEFAULT_VARIANT)
    ap.add_argument("--peptides", default=PROBE,
                    help="an id,label,sequence CSV to score (default the sanity probe)")
    ap.add_argument("--force", action="store_true",
                    help="regenerate descriptors even if they are cached")
    args = ap.parse_args()

    run_dir = args.run if os.path.isdir(args.run) else os.path.join(RUNS, args.run)
    if not os.path.isdir(run_dir):
        have = sorted(os.listdir(RUNS)) if os.path.isdir(RUNS) else []
        sys.exit("no such run: %s\nhave: %s" % (args.run, ", ".join(have) or "none"))
    if not os.path.exists(args.peptides):
        sys.exit("no such peptides file: %s" % args.peptides)

    peptides = load_peptides(args.peptides)
    print("=" * 66)
    print("sanity check  %s" % rel(run_dir))
    print("  peptides     %s (%d)" % (rel(args.peptides), len(peptides)))
    print("  variant      %s" % args.variant)
    print("=" * 66)

    # check the classifier before generating descriptors: the descriptor stage
    # is the slow one, and there is no point paying for it to then find there
    # is nothing to predict with
    svc = os.path.join(run_dir, "model", args.variant, "svc.pkl")
    if not os.path.exists(svc):
        sys.exit(no_classifier_message(run_dir, args.variant, svc))

    workdir = os.path.join(run_dir, "sanity")
    os.makedirs(workdir, exist_ok=True)
    desc_csv = describe(peptides, workdir, args.force)

    outdir = os.path.join(workdir, args.variant)
    preds = predict(run_dir, args.variant, desc_csv, outdir)

    zfile = os.path.join(run_dir, "model", args.variant,
                         "Z_score_mean_std__%s.csv" % args.variant)
    n_desc = len([n for n in next(csv.reader(open(zfile))) if n])
    report(peptides, preds, args.variant, n_desc)
    print("")
    print("  wrote %s" % rel(outdir))


if __name__ == "__main__":
    sys.exit(main())
