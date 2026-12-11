#!/usr/bin/env python3
"""Regression test for the Python 3 port of the descriptor generators.

Regenerates descriptors with the current code and compares them against the
descriptor tables produced by the original Python 2 pipeline and committed to
this repository:

  descripGen.py     ->  reference/published/descriptors/descriptors_{AMP,decoy}.csv
                                                               (1588 descriptors)
  descripGen_12.py  ->  reference/published/predict/AMPs/descriptors.csv
                                                               (12 descriptors)

Values are compared BY DESCRIPTOR NAME, not by column position: Python 3
preserves dict insertion order where Python 2 used hash order, so the column
order of the 1588-descriptor table differs from the committed files. Every
consumer downstream (applyFilter.py, predictSVC.py) looks descriptors up by
name, so the order is immaterial -- but the values must match exactly.

Usage:
    tools/validate_port.py           # all 286 sequences (~3 min)
    tools/validate_port.py --n 20    # first 20 sequences only (quick)
    tools/validate_port.py --n 20 --no-decoy

Exits 0 if every value matches, 1 otherwise.
"""

import argparse
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PIPELINE = os.path.join(ROOT, "pipeline")
REFERENCE = os.path.join(ROOT, "reference", "published")
SEQS = os.path.join(ROOT, "datasets", "published_286", "provenance")
AAINDEX = os.path.join(PIPELINE, "aaindex") + os.sep


def load_csv(path):
    with open(path) as fh:
        rows = [line.rstrip("\n").split(",") for line in fh if line.strip()]
    return rows[0], rows[1:]


def compare_by_name(ref_path, new_path, limit):
    """Return (n_fields, n_text_diff, n_numeric_diff, worst) comparing by name."""
    ref_hdr, ref_rows = load_csv(ref_path)
    new_hdr, new_rows = load_csv(new_path)
    ref_rows = ref_rows[:limit]

    missing = set(ref_hdr) - set(new_hdr)
    extra = set(new_hdr) - set(ref_hdr)
    if missing or extra:
        print("    descriptor NAMES differ!")
        if missing:
            print("      missing from new output: %s" % sorted(missing)[:10])
        if extra:
            print("      unexpected in new output: %s" % sorted(extra)[:10])
        return None

    col = {name: i for i, name in enumerate(new_hdr)}
    fields = text = numeric = 0
    worst = (0.0, None)
    for r, ref_row in enumerate(ref_rows):
        if ref_row[0] != new_rows[r][col["seqIndex"]]:
            print("    seqIndex mismatch on row %d" % (r + 1))
            return None
        for i, name in enumerate(ref_hdr):
            a, b = ref_row[i], new_rows[r][col[name]]
            fields += 1
            if a == b:
                continue
            text += 1
            fa, fb = float(a), float(b)
            if fa != fb:
                numeric += 1
                delta = abs(fa - fb)
                if delta > worst[0]:
                    worst = (delta, (r + 1, name, a, b))
    return fields, text, numeric, worst


def run(script, seqfile, workdir, n, output_folder_arg):
    cmd = [sys.executable, os.path.join(PIPELINE, script), AAINDEX, seqfile]
    if output_folder_arg:
        cmd.append("./")
    cmd += ["1", str(n)]
    proc = subprocess.run(cmd, cwd=workdir, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, text=True)
    if proc.returncode != 0:
        print(proc.stdout[-2000:])
        sys.exit("    %s failed (exit %d)" % (script, proc.returncode))
    return os.path.join(workdir, "descriptors.csv")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=286, help="sequences to test (default: all 286)")
    ap.add_argument("--no-decoy", action="store_true", help="skip the decoy table")
    args = ap.parse_args()

    checks = [
        ("descripGen.py", "seqs_AMP.txt",
         os.path.join(REFERENCE, "descriptors", "descriptors_AMP.csv"), False),
        ("descripGen_12.py", "seqs_AMP.txt",
         os.path.join(REFERENCE, "predict", "AMPs", "descriptors.csv"), True),
    ]
    if not args.no_decoy:
        checks.insert(1, ("descripGen.py", "seqs_decoy.txt",
                          os.path.join(REFERENCE, "descriptors",
                                       "descriptors_decoy.csv"), False))

    failures = 0
    work = tempfile.mkdtemp(prefix="validate_port.")
    try:
        for script, seqs, reference, needs_outdir in checks:
            shutil.copy(os.path.join(SEQS, seqs), work)
            print("%s on %s  (%d sequences)" % (script, seqs, args.n))
            out = run(script, seqs, work, args.n, needs_outdir)
            result = compare_by_name(reference, out, args.n)
            os.remove(out)
            if result is None:
                failures += 1
                continue
            fields, text, numeric, worst = result
            ncols = len(load_csv(reference)[0]) - 1
            print("    vs %s" % os.path.relpath(reference, ROOT))
            print("    %d descriptors x %d sequences = %d fields compared"
                  % (ncols, args.n, fields))
            if numeric:
                failures += 1
                print("    FAIL: %d values differ numerically (worst: row %d, %s, "
                      "reference=%s new=%s)" % ((numeric,) + worst[1]))
            elif text:
                print("    PASS: all values numerically identical "
                      "(%d fields differ only as 0.0 vs -0.0)" % text)
            else:
                print("    PASS: byte-for-byte identical")
    finally:
        shutil.rmtree(work, ignore_errors=True)

    print("\n%s" % ("FAILED" if failures else "ALL CHECKS PASSED"))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
