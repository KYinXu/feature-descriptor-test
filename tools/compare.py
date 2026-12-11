#!/usr/bin/env python3
"""Compare the descriptors selected across runs.

    tools/compare.py                       # every run under runs/
    tools/compare.py --variant union_noflip
    tools/compare.py --runs published_286__published-params expanded_combined__published-params

Reads each run's selected_features.csv (written by tools/run.py report) and
writes two files into results/:

    selected_features.csv   every run's selections in one long table, one row
                            per run x variant x descriptor -- so "which
                            descriptors survive on all three datasets" is a
                            groupby rather than a diff of three reports
    COMPARISON.md           the overlap tables, rendered

Nothing here recomputes anything; it only collates what the runs already said.
"""

import argparse
import collections
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RUNS_DIR = os.path.join(ROOT, "runs")
RESULTS_DIR = os.path.join(ROOT, "results")

VARIANTS = ("filterOnly", "union_noflip", "union_noflip_dummythresh", "intersect_noflip")
DEFAULT_VARIANT = "intersect_noflip"

PUBLISHED_12 = ["netCharge", "FC", "LW", "DP", "NK", "AE", "pcMK",
                "_SolventAccessibilityD1025", "tau2_GRAR740104", "tau4_GRAR740104",
                "QSO50_GRAR740104", "QSO29_GRAR740104"]


def rel(path):
    return os.path.relpath(path, ROOT)


def load_runs(only=None):
    """[(run_name, [row dicts])] for every run that has a report."""
    if not os.path.isdir(RUNS_DIR):
        sys.exit("no runs/ directory yet")
    out = []
    for name in sorted(os.listdir(RUNS_DIR)):
        if only and name not in only:
            continue
        path = os.path.join(RUNS_DIR, name, "selected_features.csv")
        if not os.path.exists(path):
            continue
        with open(path, newline="") as fh:
            rows = list(csv.DictReader(fh))
        if rows:
            out.append((name, rows))
    if only:
        missing = [n for n in only if n not in {r for r, _ in out}]
        if missing:
            sys.exit("no selected_features.csv for: %s\n(run tools/run.py report first)"
                     % ", ".join(missing))
    return out


def main():
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--variant", default=DEFAULT_VARIANT, choices=VARIANTS + ("all",),
                    help="which selection variant to tabulate (default: %s)" % DEFAULT_VARIANT)
    ap.add_argument("--runs", nargs="+", metavar="RUN",
                    help="limit to these run directory names")
    args = ap.parse_args()

    runs = load_runs(args.runs)
    if not runs:
        sys.exit("no runs with a selected_features.csv under %s" % rel(RUNS_DIR))
    os.makedirs(RESULTS_DIR, exist_ok=True)

    # ---- the long table, every run and variant together
    fields = ("run", "dataset", "config", "variant", "descriptor", "family", "mean", "std")
    combined = os.path.join(RESULTS_DIR, "selected_features.csv")
    with open(combined, "w", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        wr.writeheader()
        n = 0
        for _, rows in runs:
            for r in rows:
                wr.writerow(r)
                n += 1
    print("wrote %-40s %d rows from %d runs" % (rel(combined), n, len(runs)))

    variants = VARIANTS if args.variant == "all" else (args.variant,)
    out = []
    w = out.append
    w("# Selected descriptors across runs")
    w("")
    w("Collated by `tools/compare.py` from each run's `selected_features.csv`.")
    w("")
    w("| run | %s |" % " | ".join(variants))
    w("|---%s|" % ("|---:" * len(variants)))
    for name, rows in runs:
        counts = collections.Counter(r["variant"] for r in rows)
        w("| `%s` | %s |" % (name, " | ".join(str(counts.get(v, 0)) for v in variants)))
    w("")

    for variant in variants:
        sets = {name: {r["descriptor"] for r in rows if r["variant"] == variant}
                for name, rows in runs}
        sets = {k: v for k, v in sets.items() if v}
        if not sets:
            continue
        w("")
        w("## %s" % variant)
        w("")
        names = list(sets)
        if len(names) > 1:
            w("Pairwise overlap (descriptors in both):")
            w("")
            w("```")
            for i, a in enumerate(names):
                for b in names[i + 1:]:
                    inter = sets[a] & sets[b]
                    w("  %-42s %-42s %4d" % (a, b, len(inter)))
            w("```")
            w("")
            shared = set.intersection(*sets.values())
            w("In **all %d** runs: %d descriptors." % (len(names), len(shared)))
            if shared:
                w("")
                w("```")
                line = "  "
                for n in sorted(shared):
                    if len(line) + len(n) + 1 > 94:
                        w(line)
                        line = "  "
                    line += " %s" % n
                if line.strip():
                    w(line)
                w("```")
            w("")

        # how each run relates to the published 12
        w("Against the published 12-descriptor model:")
        w("")
        w("| descriptor | %s |" % " | ".join(names))
        w("|---%s|" % ("|---" * len(names)))
        for d in PUBLISHED_12:
            w("| `%s` | %s |" % (d, " | ".join("yes" if d in sets[n] else "no"
                                               for n in names)))
        w("")

        # descriptors unique to one run
        for n in names:
            others = set().union(*[sets[m] for m in names if m != n]) if len(names) > 1 else set()
            only = sets[n] - others
            w("- `%s`: %d descriptors, %d of them in no other run."
              % (n, len(sets[n]), len(only)))
        w("")

    path = os.path.join(RESULTS_DIR, "COMPARISON.md")
    with open(path, "w") as fh:
        fh.write("\n".join(out) + "\n")
    print("wrote %s" % rel(path))
    return 0


if __name__ == "__main__":
    sys.exit(main())
