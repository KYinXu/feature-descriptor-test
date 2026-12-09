#!/usr/bin/env python3
"""Feature-descriptor experiment on the expanded AMP datasets.

Three steps, driven in order by run_experiment.sh:

  curate    Remove from every split the sequences that repeat a sanity_test
            sequence (so the sanity set stays a genuine held-out probe) and the
            sequences propy cannot describe. Writes the curated splits, the
            descriptor-generator inputs, and REMOVED_SEQUENCES.txt next to the
            dataset.

  assemble  Build data_TRAIN.csv and one data_<SPLIT>.csv per held-out split
            from the generated descriptor tables, keeping each dataset's own
            split rather than drawing a fresh one the way
            3_split/subsetSplit.py does.

  report    Summarise which descriptors the L1-SVC filter kept, into
            KEPT_DESCRIPTORS.txt next to the dataset.

Two datasets are registered; pass --dataset to choose (default alpha_only).

Repeats are judged on the amino-acid sequence (whitespace stripped,
upper-cased) and never on the id -- the sanity set and the AMP databases use
unrelated naming schemes (common names vs APxxxxx) and no id collides. Three
kinds count as a repeat:

  exact     identical sequence
  fragment  one sequence is a contiguous substring of the other
  variant   >= NEAR_IDENTITY similar by difflib.SequenceMatcher

Fragments and variants are removed because a truncation of, or a one- or
two-residue substitution in, a sanity-test peptide still leaks that peptide
into training.
"""

import argparse
import collections
import csv
import difflib
import os
import re
import sys

DATA = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(DATA)

# Dataset registry. "splits" lists every split file; the FIRST is the one the
# L1-SVC filter trains on, the rest are held out and never seen by the filter.
DATASETS = {
    "alpha_only": {
        "dir": os.path.join(DATA, "expanded_alpha_only"),
        "work": os.path.join(DATA, "_work"),
        "splits": [("train", "AMPs_alpha_train.csv"),
                   ("validation", "AMPs_alpha_validation.csv")],
    },
    "combined": {
        "dir": os.path.join(DATA, "expanded_combined"),
        "work": os.path.join(DATA, "_work_combined"),
        # expanded_filtered_* are a clean 3-way partition of
        # "alpha_and_beta_combined (1).csv". The only rows the partition drops
        # are 4 all-selenocysteine (poly-U) rows -- that is what "filtered"
        # referred to; it is NOT sanity-test curation, and 21 sanity repeats
        # remain in the three files (19 train, 1 validation, 1 test).
        "splits": [("train", "expanded_filtered_train.csv"),
                   ("validation", "expanded_filtered_validation.csv"),
                   ("test", "expanded_filtered_test.csv")],
    },
}

NEAR_IDENTITY = 0.90
STANDARD_AA = set("ACDEFGHIKLMNPQRSTVWY")
MIN_LENGTH = 8          # propy's PseAAC needs length > v_lambda = 7

# Sanity-test entries exempt from FRAGMENT matching; exact and variant matching
# still apply to them. R9 is a nine-residue poly-arginine cell-penetrating
# control, so any arginine-rich designed peptide contains it by construction and
# a substring hit says nothing about leakage. The row this affects, AP05656
# (FFKLVFFRRRRRRRRR), is such a chimera rather than a truncation of R9.
FRAGMENT_EXEMPT_SANITY_IDS = {"R9"}

CLASSES = (("AMP", "1", "+1"), ("decoy", "0", "-1"))

PUBLISHED_12 = ["netCharge", "FC", "LW", "DP", "NK", "AE", "pcMK",
                "_SolventAccessibilityD1025", "tau2_GRAR740104", "tau4_GRAR740104",
                "QSO50_GRAR740104", "QSO29_GRAR740104"]

VARIANTS = ("filterOnly", "union_noflip", "union_noflip_dummythresh", "intersect_noflip")
VARIANT_DOC = {
    "filterOnly": "survived the Mann-Whitney-U prefilter and collinearity pruning only "
                  "(no L1 sparsity applied)",
    "union_noflip": "selected by L1-SVC in >= 1 of the 15 CV folds, sign-consistent",
    "union_noflip_dummythresh": "selected in more folds than the best of the 10 random "
                                "dummy descriptors, sign-consistent",
    "intersect_noflip": "selected in ALL 15 CV folds, sign-consistent -- the variant the "
                        "published model used",
}

# filled in by configure()
CFG = None
DATASET_NAME = None
EXPANDED = None
WORK = None
SPLITS = None
SPLIT_FILES = None


def configure(name):
    global CFG, DATASET_NAME, EXPANDED, WORK, SPLITS, SPLIT_FILES
    DATASET_NAME = name
    CFG = DATASETS[name]
    EXPANDED = CFG["dir"]
    WORK = CFG["work"]
    SPLITS = [s for s, _ in CFG["splits"]]
    SPLIT_FILES = dict(CFG["splits"])


def find_sanity_csv():
    """Locate the sanity-test CSV without depending on its exact filename.

    It has arrived as both "sequences (1).csv" and "sequences.csv"; prefer the
    tidy name, else take the only CSV in the directory.
    """
    folder = os.path.join(DATA, "sanity_test")
    preferred = os.path.join(folder, "sequences.csv")
    if os.path.exists(preferred):
        return preferred
    found = sorted(f for f in os.listdir(folder) if f.lower().endswith(".csv"))
    if len(found) != 1:
        sys.exit("expected exactly one CSV in %s, found %d: %s"
                 % (folder, len(found), ", ".join(found) or "none"))
    return os.path.join(folder, found[0])


# --------------------------------------------------------------------------- io

def load_rows(path):
    with open(path, newline="") as fh:
        rows = [r for r in csv.DictReader(fh) if r.get("sequence")]
    for r in rows:
        r["sequence"] = r["sequence"].strip().upper()
        r["id"] = r["id"].strip()
    return rows


def read_csv(path):
    with open(path, newline="") as fh:
        return list(csv.reader(fh))


def write_if_changed(path, text):
    """Write only when the content differs.

    Descriptor tables are cached against the sequence file they were built
    from, and rewriting such a file while a generator is reading it is not a
    risk worth taking for no change in content.
    """
    if os.path.exists(path):
        with open(path) as fh:
            if fh.read() == text:
                return False
    with open(path, "w") as fh:
        fh.write(text)
    return True


def curated_name(source_filename):
    stem, ext = os.path.splitext(source_filename)
    return "%s_curated%s" % (stem, ext)


# ----------------------------------------------------------------------- curate

def curate():
    sanity_csv = find_sanity_csv()
    sanity = load_rows(sanity_csv)
    splits = {name: load_rows(os.path.join(EXPANDED, fn)) for name, fn in CFG["splits"]}

    sanity_by_seq = collections.OrderedDict()
    for r in sanity:
        sanity_by_seq.setdefault(r["sequence"], []).append(r)

    def classify(query):
        """Return (kind, sanity_ids, detail) for the strongest repeat, else None."""
        best = None
        for seq, srows in sanity_by_seq.items():
            ids = [x["id"] for x in srows]
            sid = "/".join(ids)
            if query == seq:
                return ("exact", sid, "identical")
            exempt = any(i in FRAGMENT_EXEMPT_SANITY_IDS for i in ids)
            if (query in seq or seq in query) and not exempt:
                longer, shorter = (seq, query) if query in seq else (query, seq)
                cand = ("fragment", sid, "%d of %d residues" % (len(shorter), len(longer)))
            else:
                ratio = difflib.SequenceMatcher(None, query, seq).ratio()
                if ratio < NEAR_IDENTITY:
                    continue
                cand = ("variant", sid, "%.0f%% identical" % (ratio * 100))
            if best is None or (cand[0] == "fragment" and best[0] == "variant"):
                best = cand
        return best

    removed, kept = {}, {}
    for name, rows in splits.items():
        removed[name], kept[name] = [], []
        for r in rows:
            seq = r["sequence"]
            odd = sorted(set(seq) - STANDARD_AA)
            if odd:
                # propy's ProteinCheck rejects these and descripGen.py exits on
                # the first one it meets, so they go regardless of the sanity set
                r["_kind"], r["_sanity"], r["_detail"] = (
                    "undescribable", "-", "non-standard residue(s): %s" % ", ".join(odd))
                removed[name].append(r)
                continue
            if len(seq) < MIN_LENGTH:
                r["_kind"], r["_sanity"], r["_detail"] = (
                    "undescribable", "-",
                    "%d residues, shorter than %d" % (len(seq), MIN_LENGTH))
                removed[name].append(r)
                continue
            verdict = classify(seq)
            if verdict is None:
                kept[name].append(r)
            else:
                r["_kind"], r["_sanity"], r["_detail"] = verdict
                removed[name].append(r)

    # ---- the report
    out = []
    w = out.append
    title = "SEQUENCES REMOVED FROM %s" % os.path.basename(EXPANDED)
    w(title)
    w("=" * len(title))
    w("")
    w("Generated by data/experiment.py curate --dataset %s" % DATASET_NAME)
    w("")
    w("Sources")
    for name, fn in CFG["splits"]:
        w("  %-11s %s" % (name, os.path.relpath(os.path.join(EXPANDED, fn), ROOT)))
    w("  %-11s %s" % ("sanity", os.path.relpath(sanity_csv, ROOT)))
    w("")
    w("The filter trains on the '%s' split; %s %s held out and never seen by it."
      % (SPLITS[0], " and ".join("'%s'" % s for s in SPLITS[1:]),
         "is" if len(SPLITS) == 2 else "are"))
    w("")
    w("A row is removed for either of two reasons.")
    w("")
    w("1. It repeats a sanity-test sequence, in any of three ways (whitespace")
    w("   stripped, upper-cased; ids are never compared -- the sets use unrelated")
    w("   naming schemes and no id collides):")
    w("")
    w("     exact     identical sequence")
    w("     fragment  one sequence is a contiguous substring of the other")
    w("     variant   >= %d%% similar by difflib.SequenceMatcher" % int(NEAR_IDENTITY * 100))
    w("")
    w("   Fragments and variants go too, not just exact matches: a truncation of,")
    w("   or a one- or two-residue substitution in, a sanity-test peptide still")
    w("   leaks that peptide into training.")
    if FRAGMENT_EXEMPT_SANITY_IDS:
        w("")
        w("   Exempt from FRAGMENT matching (exact and variant still apply): %s."
          % ", ".join(sorted(FRAGMENT_EXEMPT_SANITY_IDS)))
        w("   R9 is a nine-residue poly-arginine control that any arginine-rich")
        w("   designed peptide contains by construction, so a substring hit there")
        w("   says nothing about leakage.")
    w("")
    w("2. propy cannot describe it ('undescribable'): it holds a residue outside the")
    w("   20 standard amino acids, or is shorter than %d residues. propy's" % MIN_LENGTH)
    w("   ProteinCheck rejects both and descripGen.py calls sys.exit() on the first")
    w("   one it meets, so these would abort descriptor generation part-way.")
    w("")
    w("The sanity set holds %d rows / %d unique sequences (RTD-1 and BTD-7 are listed"
      % (len(sanity), len(sanity_by_seq)))
    w("separately but share the sequence GICRCICGRGICRCICGR).")

    kinds = ("exact", "fragment", "variant", "undescribable")
    for name in SPLITS:
        rows = splits[name]
        w("")
        w("")
        header = ("%s: %d rows in, %d removed, %d kept"
                  % (name.upper(), len(rows), len(removed[name]), len(kept[name])))
        w(header)
        w("=" * 72)
        if not removed[name]:
            w("")
            w("  (nothing removed)")
        for kind in kinds:
            group = [r for r in removed[name] if r["_kind"] == kind]
            if not group:
                continue
            w("")
            w("  %s (%d)" % (kind.upper(), len(group)))
            for r in group:
                if kind == "undescribable":
                    w("    %-13s label=%s  %s" % (r["id"], r["label"], r["_detail"]))
                else:
                    w("    %-13s label=%s  %-8s of sanity %-12s (%s)"
                      % (r["id"], r["label"], kind, r["_sanity"], r["_detail"]))
                w("        %s" % r["sequence"])
        pos_in = sum(1 for r in rows if r["label"] == "1")
        pos_out = sum(1 for r in kept[name] if r["label"] == "1")
        w("")
        w("  label balance  before: %d positive / %d negative" % (pos_in, len(rows) - pos_in))
        w("                 after:  %d positive / %d negative"
          % (pos_out, len(kept[name]) - pos_out))

    w("")
    w("")
    w("SUMMARY")
    w("=======")
    w("")
    w("  %-12s %6s %7s %9s %8s %14s %7s"
      % ("split", "in", "exact", "fragment", "variant", "undescribable", "kept"))
    for name in SPLITS:
        c = collections.Counter(r["_kind"] for r in removed[name])
        w("  %-12s %6d %7d %9d %8d %14d %7d"
          % (name, len(splits[name]), c["exact"], c["fragment"], c["variant"],
             c["undescribable"], len(kept[name])))
    w("")
    w("")
    w("OTHER CHECKS ON THE CURATED SPLITS")
    w("==================================")
    w("")
    for name in SPLITS:
        counts = collections.Counter(r["sequence"] for r in kept[name])
        dups = {k: v for k, v in counts.items() if v > 1}
        w("  duplicate sequences within %-11s : %d" % (name, len(dups)))
    for i, a in enumerate(SPLITS):
        for b in SPLITS[i + 1:]:
            sa = {r["sequence"] for r in kept[a]}
            shared = [r["id"] for r in kept[b] if r["sequence"] in sa]
            w("  sequences shared by %-11s and %-11s : %d%s"
              % (a, b, len(shared), (" (" + ", ".join(shared[:6]) + ")") if shared else ""))
    for name in SPLITS:
        lens = sorted(len(r["sequence"]) for r in kept[name])
        w("  %-11s length min/median/max        : %d / %d / %d"
          % (name, lens[0], lens[len(lens) // 2], lens[-1]))
    w("")

    note = os.path.join(EXPANDED, "REMOVED_SEQUENCES.txt")
    with open(note, "w") as fh:
        fh.write("\n".join(out) + "\n")
    print("wrote %s" % os.path.relpath(note, ROOT))

    # ---- curated splits and descriptor-generator inputs
    os.makedirs(WORK, exist_ok=True)
    for name in SPLITS:
        path = os.path.join(EXPANDED, curated_name(SPLIT_FILES[name]))
        lines = ["id,label,sequence"]
        lines += ["%s,%s,%s" % (r["id"], r["label"], r["sequence"]) for r in kept[name]]
        write_if_changed(path, "\n".join(lines) + "\n")
        print("wrote %-62s %4d rows" % (os.path.relpath(path, ROOT), len(kept[name])))

        for tag, label, _ in CLASSES:
            rows = [r for r in kept[name] if r["label"] == label]
            stem = "seqs_%s_%s" % (name, tag)
            changed = write_if_changed(
                os.path.join(WORK, stem + ".txt"),
                "".join("%d %s\n" % (i, r["sequence"]) for i, r in enumerate(rows, 1)))
            write_if_changed(
                os.path.join(WORK, stem + "_ids.csv"),
                "seqIndex,id,label,sequence\n" +
                "".join("%d,%s,%s,%s\n" % (i, r["id"], r["label"], r["sequence"])
                        for i, r in enumerate(rows, 1)))
            print("wrote %-62s %4d sequences%s"
                  % (os.path.relpath(os.path.join(WORK, stem + ".txt"), ROOT),
                     len(rows), "" if changed else "  (unchanged)"))

    total = sum(len(removed[n]) for n in SPLITS)
    print("\nremoved %d rows in total: %s"
          % (total, ", ".join("%d from %s" % (len(removed[n]), n) for n in SPLITS)))


# --------------------------------------------------------------------- assemble

def assemble():
    """Descriptor tables -> data_TRAIN.csv plus one data_<SPLIT>.csv per held-out split.

    Format matches 3_split/subsetSplit.py, which stages 4-6a expect: col 1 =
    source descriptor file, col 2 = seqIndex, col 3 = response, col 4+ =
    descriptors. Label 1 (AMP) maps to response +1 and label 0 (decoy) to -1.
    seqIndex is the per-file index descripGen.py wrote, so each row maps back to
    its id through <work>/seqs_<split>_<class>_ids.csv.
    """
    header = None
    for split in SPLITS:
        outname = "data_TRAIN.csv" if split == SPLITS[0] else "data_%s.csv" % split.upper()
        out_rows, counts = [], {}
        for tag, _, response in CLASSES:
            src = "descriptors_%s_%s.csv" % (split, tag)
            path = os.path.join(WORK, src)
            if not os.path.exists(path):
                sys.exit("missing %s -- run the descriptor step first" % src)
            rows = read_csv(path)
            this_header, body = rows[0], [r for r in rows[1:] if r]
            # filter_L1SVC.py requires identical headers across its inputs
            if header is None:
                header = this_header
            elif this_header != header:
                sys.exit("descriptor header of %s differs from the first file" % src)
            counts[tag] = len(body)
            for row in body:
                out_rows.append([src, row[0], response] + row[1:])

        path = os.path.join(WORK, outname)
        with open(path, "w", newline="") as fh:
            wr = csv.writer(fh)
            wr.writerow(["descFile", "seqIndex", "response"] + header[1:])
            wr.writerows(out_rows)
        print("wrote %-46s %4d rows (%d AMP / %d decoy), %d descriptors"
              % (os.path.relpath(path, ROOT), len(out_rows),
                 counts["AMP"], counts["decoy"], len(header) - 1))


# ----------------------------------------------------------------------- report

def family(name):
    if name in ("length", "netCharge", "meanEisenbergHydrophobicity", "meanVdWVolume"):
        return "trivial physicochemical"
    if re.fullmatch(r"[ACDEFGHIKLMNPQRSTVWY]", name):
        return "amino-acid composition"
    if re.fullmatch(r"[ACDEFGHIKLMNPQRSTVWY]{2}", name):
        return "dipeptide composition"
    if name.startswith("pc"):
        return "pairwise composition N(i)/(N(i)+N(j))"
    if name.startswith("_"):
        return "CTD (composition/transition/distribution)"
    if name.startswith("tau"):
        return "sequence-order coupling number"
    if name.startswith("QSO"):
        return "quasi-sequence-order"
    if name.startswith(("PAAC", "APAAC")):
        return "pseudo amino-acid composition"
    for kind in ("MoreauBroto", "Moran", "Geary"):
        if kind in name:
            return "%s autocorrelation" % kind
    return "other"


def grep_log(path, pattern):
    if not os.path.exists(path):
        return None
    hits = [m.group(1) for line in open(path, errors="replace")
            for m in [re.search(pattern, line)] if m]
    return hits[-1] if hits else None


def report():
    log = os.path.join(WORK, "filter.log")
    train_rows = read_csv(os.path.join(WORK, "data_TRAIN.csv"))
    n_train = len(train_rows) - 1
    n_pos = sum(1 for r in train_rows[1:] if r[2] == "+1")
    n_desc_in = len(train_rows[0]) - 3

    out = []
    w = out.append
    w("DESCRIPTORS KEPT BY THE L1-SVC FILTER")
    w("=====================================")
    w("")
    w("Generated by data/experiment.py report --dataset %s" % DATASET_NAME)
    w("")
    w("Dataset    %s, curated against data/sanity_test" % os.path.basename(EXPANDED))
    w("           (see REMOVED_SEQUENCES.txt in this directory)")
    w("Training   the dataset's own '%s' split: %d sequences (%d AMP / %d decoy),"
      % (SPLITS[0], n_train, n_pos, n_train - n_pos))
    w("           %d descriptors in" % n_desc_in)
    w("Held out   %s -- the filter never sees %s"
      % (", ".join(SPLITS[1:]), "it" if len(SPLITS) == 2 else "them"))
    w("Filter     4_filter_L1SVC/filter_L1SVC.py with the README parameters:")
    w("           seed=200184 alpha_MWU=1.0 rho_crit=0.95 tol=1e-4 maxIter=1e6")
    w("           n_CV=15 CVTestFraction=0.2 C in [1e-3, 1e1] over 15 points")
    w("           optFtol=1e-2 nDummy=10")
    w("")

    c_gs = grep_log(log, r"grid search C_gsOpt = (\S+)")
    c_opt = grep_log(log, r"identified C_opt = (\S+)")
    if c_gs or c_opt:
        w("L1-SVC regularisation strength")
        if c_gs:
            w("  best C from the grid search  %s" % c_gs)
        if c_opt:
            w("  C after Powell refinement    %s" % c_opt)
        w("")

    w("")
    w("HOW MANY DESCRIPTORS CAME OUT")
    w("-----------------------------")
    w("")
    w("  %d descriptors in" % n_desc_in)
    w("")
    w("  %-26s %6s   %s" % ("variant", "kept", "meaning"))
    present = []
    for v in VARIANTS:
        path = os.path.join(WORK, "Z_score_mean_std__%s.csv" % v)
        if not os.path.exists(path):
            w("  %-26s %6s   %s" % (v, "-", "not produced"))
            continue
        rows = read_csv(path)
        if not rows or not [n for n in rows[0] if n]:
            # filter_L1SVC.py writes the file even when a variant selects
            # nothing, so an empty file means zero descriptors survived, not a
            # failed run. It happens to union_noflip_dummythresh whenever one of
            # the random dummy descriptors is itself selected in all n_CV folds:
            # the threshold becomes n_CV and "more folds than the best dummy" is
            # then unsatisfiable.
            present.append((v, [], [], []))
            w("  %-26s %6d   %s" % (v, 0, VARIANT_DOC[v]))
            continue
        names = [n for n in rows[0] if n]
        means = [float(x) for x in rows[1][:len(names)]]
        stds = [float(x) for x in rows[2][:len(names)]]
        present.append((v, names, means, stds))
        w("  %-26s %6d   %s" % (v, len(names), VARIANT_DOC[v]))
    w("")

    for v, names, means, stds in present:
        w("")
        w("")
        head = "%s -- %d of %d descriptors kept" % (v.upper(), len(names), n_desc_in)
        w(head)
        w("=" * 72)
        w("")
        w("  %s" % VARIANT_DOC[v])
        w("")
        if not names:
            w("  NOTHING SURVIVED THIS CRITERION.")
            w("")
            dummy = grep_log(log, r"random variable was selected within the \d+ CV folds = (\d+)")
            if dummy:
                w("  The filter log reports that the best of the 10 Gaussian random dummy")
                w("  descriptors was itself selected in %s of the 15 CV folds. This criterion" % dummy)
                w("  keeps only descriptors selected in MORE folds than that best dummy, so")
                w("  with the dummy at the maximum the condition cannot be met by anything.")
                w("")
                w("  Read it as a warning about the regularisation strength rather than about")
                w("  the descriptors: at this C the L1-SVC is sparse enough to keep hundreds of")
                w("  features per fold, and pure noise is then selected every time. Lowering C")
                w("  (a stronger L1 penalty) is what would make this criterion discriminating")
                w("  again. intersect_noflip is unaffected and is the variant to use here.")
                w("")
            continue
        fams = {}
        for n in names:
            fams.setdefault(family(n), []).append(n)
        w("  by descriptor family:")
        for f in sorted(fams, key=lambda k: (-len(fams[k]), k)):
            w("    %-44s %5d" % (f, len(fams[f])))
        w("")
        if len(names) <= 60:
            w("  descriptors, with the Z-scoring statistics from the training split:")
            w("")
            w("    %-34s %16s %16s" % ("descriptor", "mean", "std"))
            for n, m, s in zip(names, means, stds):
                w("    %-34s %16.8g %16.8g" % (n, m, s))
        else:
            w("  full list (%d names):" % len(names))
            w("")
            line = "   "
            for n in names:
                if len(line) + len(n) + 1 > 96:
                    w(line)
                    line = "   "
                line += " %s" % n
            if line.strip():
                w(line)
        w("")

    w("")
    w("")
    w("COMPARISON WITH THE PUBLISHED 12-DESCRIPTOR MODEL")
    w("=================================================")
    w("")
    w("The published model (286 AMP + 286 decoy, intersect_noflip) kept these 12.")
    w("'yes'/'no' is whether this run's variant kept the same descriptor:")
    w("")
    sel = {v: set(n) for v, n, _, _ in present}
    labels = [v.replace("_noflip", "") for v, _, _, _ in present]
    w("  %-34s %s" % ("descriptor", "  ".join("%-10s" % l for l in labels)))
    for n in PUBLISHED_12:
        marks = ["%-10s" % ("yes" if n in sel[v] else "no") for v, _, _, _ in present]
        w("  %-34s %s" % (n, "  ".join(marks)))
    w("")
    for v, names, _, _ in present:
        if v == "filterOnly":
            continue
        if not names:
            w("  %-26s selected nothing" % v)
            continue
        overlap = [n for n in PUBLISHED_12 if n in set(names)]
        w("  %-26s retains %2d of the published 12, and adds %d that the"
          % (v, len(overlap), len(names) - len(overlap)))
        w("  %-26s published model did not use" % "")
    w("")

    path = os.path.join(EXPANDED, "KEPT_DESCRIPTORS.txt")
    with open(path, "w") as fh:
        fh.write("\n".join(out) + "\n")
    print("wrote %s" % os.path.relpath(path, ROOT))
    print("  %d descriptors in" % n_desc_in)
    for v, names, _, _ in present:
        print("  %-26s %5d descriptors kept" % (v, len(names)))


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("step", choices=("curate", "assemble", "report"))
    ap.add_argument("--dataset", choices=sorted(DATASETS), default="alpha_only")
    args = ap.parse_args()
    configure(args.dataset)
    {"curate": curate, "assemble": assemble, "report": report}[args.step]()
    return 0


if __name__ == "__main__":
    sys.exit(main())
