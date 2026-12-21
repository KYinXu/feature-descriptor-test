#!/usr/bin/env python3
"""Find descriptors for a training dataset, end to end.

    tools/run.py all --dataset expanded_combined
    tools/run.py all --dataset published_286 --config published-params
    tools/run.py report --dataset expanded_combined      # one stage only

Six stages, in order. Each writes into runs/<dataset>__<config>/ and nothing
else; the pipeline/ scripts are never written to, and the dataset is read-only.

  curate       drop sequences that repeat the dataset's holdout probe, and ones
               propy cannot describe   -> curation/
  descriptors  the full 1588-descriptor table, per split per class
                                       -> descriptors/
  assemble     the splits in the format stages 4-6a expect, keeping the
               dataset's OWN partition -> assembled/
  filter       L1-SVC feature selection on the training split
                                       -> filter/
  model        train a classifier per surviving variant and score it on the
               evaluation split        -> model/<variant>/
  report       what came out, and which descriptors
                                       -> FEATURES.md, features/<variant>.csv,
                                          selected_features.csv

RESUMABLE. Every stage checks for its own finished output first, so killing a
run costs at most the stage in flight. Descriptor tables are reused while the
sequence file they were built from is byte-identical; the filter and the models
are skipped when their outputs exist. --force <stage> redoes one anyway.

A dataset is a directory under datasets/ holding a dataset.toml and one CSV per
split, each with an id,label,sequence header. Adding one needs no code change
here. A config is a parameter set under configs/.
"""

import argparse
import collections
import csv
import difflib
import math
import os
import random
import re
import shutil
import subprocess
import sys
import time
import tomllib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PIPELINE = os.path.join(ROOT, "pipeline")
DATASETS_DIR = os.path.join(ROOT, "datasets")
CONFIGS_DIR = os.path.join(ROOT, "configs")
RUNS_DIR = os.path.join(ROOT, "runs")
AAINDEX = os.path.join(PIPELINE, "aaindex") + os.sep

STAGES = ("curate", "descriptors", "assemble", "filter", "model", "report")

# ---- curation rules -------------------------------------------------------

NEAR_IDENTITY = 0.90
STANDARD_AA = set("ACDEFGHIKLMNPQRSTVWY")
MIN_LENGTH = 8          # propy's PseAAC needs length > v_lambda = 7

# Holdout entries exempt from FRAGMENT matching; exact and variant matching
# still apply to them. R9 is a nine-residue poly-arginine cell-penetrating
# control, so any arginine-rich designed peptide contains it by construction and
# a substring hit says nothing about leakage. The row this affects, AP05656
# (FFKLVFFRRRRRRRRR), is such a chimera rather than a truncation of R9.
FRAGMENT_EXEMPT_HOLDOUT_IDS = {"R9"}

CLASSES = (("AMP", "1", "+1"), ("decoy", "0", "-1"))

# ---- drawing a partition from a single labeled file -----------------------

# The paper split 85/15 with seed 200184 (pipeline/subsetSplit.py); a dataset
# that does not say otherwise gets the same, so a single-file dataset is
# comparable with published_286 by default.
DEFAULT_TRAIN_FRACTION = 0.85
DEFAULT_TRAIN_PERCENT = 85        # subsetSplit.py takes a percentage, not a fraction
DEFAULT_SPLIT_SEED = 200184

# "stratified": drawn here, over the sequences, before curation.
# "subsetSplit": pipeline/subsetSplit.py over the descriptor tables, after
# generation -- the legacy path, for reproducing a pre-port run.
SPLIT_METHODS = ("stratified", "subsetSplit")

# the pseudo-split curate and descriptors use when there is no partition yet
POOL = "all"

# ---- the filter's four selection variants ---------------------------------

VARIANTS = ("filterOnly", "union_noflip", "union_noflip_dummythresh", "intersect_noflip")
VARIANT_DOC = {
    "filterOnly": "survived the Mann-Whitney-U prefilter and collinearity pruning only "
                  "(no L1 sparsity applied)",
    "union_noflip": "selected by L1-SVC in >= 1 of the CV folds, sign-consistent",
    "union_noflip_dummythresh": "selected in more folds than the best of the random "
                                "dummy descriptors, sign-consistent",
    "intersect_noflip": "selected in ALL CV folds, sign-consistent -- the variant the "
                        "published model used",
}

PUBLISHED_12 = ["netCharge", "FC", "LW", "DP", "NK", "AE", "pcMK",
                "_SolventAccessibilityD1025", "tau2_GRAR740104", "tau4_GRAR740104",
                "QSO50_GRAR740104", "QSO29_GRAR740104"]

# argv order of the two pipeline scripts that take a parameter set
# seTol is last because filter_L1SVC.py takes it as an optional trailing arg:
# a config without it still produces the published invocation.
FILTER_ARGS = ("seed", "alpha_MWU", "rho_crit", "svc_tol", "svc_maxIter", "n_CV",
               "CVTestFraction", "Cmin", "Cmax", "nC", "optFtol", "nDummy",
               "seTol")
MODEL_ARGS = ("seed", "svc_tol", "svc_maxIter", "n_CV", "CVTestFraction",
              "Cmin", "Cmax", "nC", "optFtol")


# =========================================================================
# dataset, config, run
# =========================================================================

class Dataset(object):
    """A directory under datasets/ described by its dataset.toml."""

    def __init__(self, name):
        self.name = name
        self.dir = os.path.join(DATASETS_DIR, name)
        manifest = os.path.join(self.dir, "dataset.toml")
        if not os.path.exists(manifest):
            sys.exit("no such dataset: %s (expected %s)"
                     % (name, rel(manifest)))
        with open(manifest, "rb") as fh:
            self.meta = tomllib.load(fh)

        # Two ways to describe a dataset:
        #   data = "data.csv"   one labeled file; run.py draws the partition
        #   [splits]            the partition is the dataset's own, as given
        self.source_file = self.meta.get("data")
        self.derived_split = self.source_file is not None
        if self.derived_split and "splits" in self.meta:
            sys.exit("%s: declare either data = \"...\" (one file, partition "
                     "drawn here) or [splits] (your own partition), not both"
                     % name)
        if not self.derived_split and "splits" not in self.meta:
            sys.exit("%s: needs either data = \"...\" or a [splits] table" % name)

        if self.derived_split:
            self._init_derived()
        else:
            self._init_declared()

        self.held_out = [s for s in self.splits if s != self.train_split]
        # which held-out split the model is scored on; the rest stay untouched
        self.eval_split = self.meta.get("eval_split") or (
            self.held_out[0] if self.held_out else None)
        if self.eval_split and self.eval_split == self.train_split:
            sys.exit("%s: eval_split must not be the training split" % name)

        ca = self.meta.get("curate_against", "")
        self.curate_against = os.path.join(DATASETS_DIR, ca) if ca else None
        if self.curate_against and not os.path.exists(self.curate_against):
            sys.exit("%s: curate_against file not found: %s"
                     % (name, rel(self.curate_against)))

    def _init_derived(self):
        """data = "<file>" -- one labeled file, partitioned by this script."""
        name = self.name
        sp = self.meta.get("split", {})
        self.source_path = os.path.join(self.dir, self.source_file)
        if not os.path.exists(self.source_path):
            sys.exit("%s: data file not found: %s"
                     % (name, rel(self.source_path)))

        self.split_method = sp.get("method", "stratified")
        if self.split_method not in SPLIT_METHODS:
            sys.exit("%s: [split] method must be one of %s, got %r"
                     % (name, " / ".join(SPLIT_METHODS), self.split_method))
        self.split_seed = int(sp.get("seed", DEFAULT_SPLIT_SEED))

        if self.split_method == "subsetSplit":
            return self._init_subset_split(sp)

        self.train_fraction = float(sp.get("train_fraction", DEFAULT_TRAIN_FRACTION))
        if not 0.0 < self.train_fraction < 1.0:
            sys.exit("%s: [split] train_fraction must be between 0 and 1, got %s"
                     % (name, self.train_fraction))
        self.stratify = bool(sp.get("stratify", True))

        train_name = sp.get("train_name", "train")
        eval_name = sp.get("eval_name", "validation")
        if train_name == eval_name:
            sys.exit("%s: [split] train_name and eval_name must differ" % name)
        self.splits = [train_name, eval_name]
        self.split_files = {}                 # derived; nothing on disk
        self.train_split = train_name
        if self.meta.get("train_split", train_name) != train_name:
            sys.exit("%s: train_split is set by [split] train_name for a "
                     "single-file dataset" % name)
        if self.meta.get("eval_split", eval_name) != eval_name:
            sys.exit("%s: eval_split is set by [split] eval_name for a "
                     "single-file dataset" % name)
        self.meta["eval_split"] = eval_name

    def _init_subset_split(self, sp):
        """method = "subsetSplit" -- the legacy split, for reproducing old runs.

        pipeline/subsetSplit.py partitions the DESCRIPTOR TABLES, not the
        sequences, and does it after descriptor generation: it concatenates the
        AMP table then the decoy table and shuffles the whole thing with
        Python 2.7's index arithmetic. That is a different draw from the
        stratified sequence-level split, and the only way to land on the
        partition an old run used.

        Consequences, all of them inherited from the script:
          - NOT stratified. Class balance in each part is whatever the shuffle
            gave; a balanced input does not give balanced parts.
          - The parts are named train/test, because subsetSplit.py writes
            data_TRAIN.csv and data_TEST.csv and nothing downstream renames.
          - Row order inside each part is the shuffle's order, not the file's.
        """
        name = self.name
        self.train_percent = int(sp.get("train_percent", DEFAULT_TRAIN_PERCENT))
        if not 0 < self.train_percent < 100:
            sys.exit("%s: [split] train_percent must be between 1 and 99, got %s"
                     % (name, self.train_percent))
        self.train_fraction = self.train_percent / 100.0
        self.stratify = False

        for key in ("train_name", "eval_name", "train_fraction", "stratify"):
            if key in sp:
                sys.exit("%s: [split] %s does not apply to method = "
                         "\"subsetSplit\"; it fixes the names train/test and "
                         "takes train_percent" % (name, key))
        self.splits = ["train", "test"]
        self.split_files = {}
        self.train_split = "train"
        self.meta["eval_split"] = "test"

    @property
    def pooled(self):
        """True when the partition is drawn after descriptor generation.

        curate and descriptors then work over one pooled bucket (POOL), since
        there is nothing to split by yet, and assemble draws the partition.
        """
        return self.derived_split and self.split_method == "subsetSplit"

    @property
    def stage_splits(self):
        """The buckets curate and descriptors run over."""
        return [POOL] if self.pooled else self.splits

    def _init_declared(self):
        """[splits] -- the dataset's own partition, used as given."""
        name = self.name
        self.split_method = None
        self.splits = list(self.meta["splits"])           # declaration order
        self.split_files = dict(self.meta["splits"])
        self.train_split = self.meta.get("train_split", self.splits[0])
        if self.train_split not in self.splits:
            sys.exit("%s: train_split '%s' is not one of the splits (%s)"
                     % (name, self.train_split, ", ".join(self.splits)))

        for split, fn in self.meta["splits"].items():
            path = os.path.join(self.dir, fn)
            if not os.path.exists(path):
                sys.exit("%s: split '%s' missing its file %s"
                         % (name, split, rel(path)))

    def split_path(self, split):
        return os.path.join(self.dir, self.split_files[split])


def load_config(name):
    path = os.path.join(CONFIGS_DIR, name + ".toml")
    if not os.path.exists(path):
        have = sorted(f[:-5] for f in os.listdir(CONFIGS_DIR)
                      if f.endswith(".toml")) if os.path.isdir(CONFIGS_DIR) else []
        sys.exit("no such config: %s (have: %s)" % (name, ", ".join(have) or "none"))
    with open(path, "rb") as fh:
        cfg = tomllib.load(fh)
    for section, needed in (("filter", FILTER_ARGS), ("model", MODEL_ARGS)):
        missing = [k for k in needed if k not in cfg.get(section, {})]
        if missing:
            sys.exit("config %s: [%s] is missing %s"
                     % (name, section, ", ".join(missing)))
    return cfg


class Run(object):
    """runs/<dataset>__<config>/ -- everything this (dataset, config) produces."""

    def __init__(self, dataset, config_name):
        self.ds = dataset
        self.config_name = config_name
        self.cfg = load_config(config_name)
        self.dir = os.path.join(RUNS_DIR, "%s__%s" % (dataset.name, config_name))
        self.curation = os.path.join(self.dir, "curation")
        self.descriptors = os.path.join(self.dir, "descriptors")
        self.assembled = os.path.join(self.dir, "assembled")
        self.filter = os.path.join(self.dir, "filter")
        self.model = os.path.join(self.dir, "model")
        self.features = os.path.join(self.dir, "features")
        for d in (self.curation, self.descriptors, self.assembled,
                  self.filter, self.model):
            os.makedirs(d, exist_ok=True)

    # filenames shared between stages
    def seq_file(self, split, tag):
        return os.path.join(self.curation, "seqs_%s_%s.txt" % (split, tag))

    def ids_file(self, split, tag):
        return os.path.join(self.curation, "seqs_%s_%s_ids.csv" % (split, tag))

    def desc_file(self, split, tag):
        return os.path.join(self.descriptors, "descriptors_%s_%s.csv" % (split, tag))

    def used_file(self, split, tag):
        return os.path.join(self.descriptors, "descriptors_%s_%s.used.txt" % (split, tag))

    def curated_file(self, split):
        return os.path.join(self.curation, "%s_curated.csv" % split)

    def assembled_file(self, split):
        name = ("data_TRAIN.csv" if split == self.ds.train_split
                else "data_%s.csv" % split.upper())
        return os.path.join(self.assembled, name)

    def zscore_file(self, variant):
        return os.path.join(self.filter, "Z_score_mean_std__%s.csv" % variant)

    def filtered_train(self, variant):
        return os.path.join(self.filter, "data_TRAIN_FILTERandZ__%s.csv" % variant)


# =========================================================================
# helpers
# =========================================================================

def rel(path):
    return os.path.relpath(path, ROOT)


def load_rows(path):
    with open(path, newline="") as fh:
        rows = [r for r in csv.DictReader(fh) if r.get("sequence")]
    for i, r in enumerate(rows, 1):
        for key in ("sequence", "id"):
            if r.get(key) is None:
                sys.exit("%s row %d: missing '%s' column" % (rel(path), i, key))
        r["sequence"] = r["sequence"].strip().upper()
        r["id"] = r["id"].strip()
        r["label"] = (r.get("label") or "").strip()
    return rows


def draw_partition(ds, rows):
    """Split one labeled file into ds.splits. Deterministic in the seed.

    Drawn BEFORE curation, so the partition is a function of the data file and
    the seed alone: editing the holdout probe re-curates but never re-draws,
    and a row removed by curation does not pull a different row into training.
    The cost is that the realised fractions drift from train_fraction by
    however unevenly curation removed rows -- the report prints what they came
    out as.

    Class balance is held by drawing within each label separately
    (stratify = true, the default).

    ROW ORDER inside each part follows the source file. filter_L1SVC.py takes
    its CV folds with StratifiedShuffleSplit over the rows as ordered, so this
    is load-bearing: emitting all AMPs then all decoys would select different
    descriptors than the interleaved order the file declares.
    """
    train_name, eval_name = ds.splits
    rng = random.Random(ds.split_seed)

    if ds.stratify:
        groups = [[i for i, r in enumerate(rows) if r["label"] == label]
                  for _, label, _ in CLASSES]
        placed = set(i for g in groups for i in g)
        stray = [rows[i] for i in range(len(rows)) if i not in placed]
        if stray:
            labels = sorted(set(r["label"] for r in stray))
            sys.exit("%s: %d row(s) carry a label that is neither 1 nor 0 (%s), "
                     "e.g. id %s"
                     % (rel(ds.source_path), len(stray),
                        ", ".join(repr(l) for l in labels), stray[0]["id"]))
    else:
        groups = [list(range(len(rows)))]

    train_idx = set()
    for g in groups:
        order = list(g)
        rng.shuffle(order)
        train_idx.update(order[:int(round(ds.train_fraction * len(g)))])

    parts = collections.OrderedDict((s, []) for s in ds.splits)
    for i, r in enumerate(rows):
        parts[train_name if i in train_idx else eval_name].append(r)

    for name, part in parts.items():
        if not part:
            sys.exit("%s: the %s part came out empty -- %d rows split %g/%g is "
                     "too few; lower [split] train_fraction or add data"
                     % (rel(ds.source_path), name, len(rows),
                        ds.train_fraction, 1 - ds.train_fraction))
    return parts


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


def run_script(script, args, cwd, log=None):
    """Run a pipeline script with cwd as its working directory.

    Every pipeline/ script reads its inputs from argv and writes fixed
    filenames into the current directory, so the working directory IS the
    output directory. That is why they are never modified here.
    """
    cmd = [sys.executable, os.path.join(PIPELINE, script)] + [str(a) for a in args]
    if log is None:
        proc = subprocess.run(cmd, cwd=cwd)
        if proc.returncode:
            sys.exit("%s failed (exit %d)" % (script, proc.returncode))
        return
    logpath = os.path.join(cwd, log)
    with open(logpath, "w") as fh:
        proc = subprocess.run(cmd, cwd=cwd, stdout=fh, stderr=subprocess.STDOUT)
    if proc.returncode:
        tail = "".join(open(logpath, errors="replace").readlines()[-30:])
        sys.exit("%s failed (exit %d); tail of %s:\n%s"
                 % (script, proc.returncode, rel(logpath), tail))


def grep_log(path, pattern):
    if not os.path.exists(path):
        return None
    hits = [m.group(1) for line in open(path, errors="replace")
            for m in [re.search(pattern, line)] if m]
    return hits[-1] if hits else None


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


def read_variant(run, variant):
    """(names, means, stds) for one variant, or None when it was not produced.

    filter_L1SVC.py writes the Z-score file even when a variant selects
    nothing, so an empty file means zero descriptors survived, not a failed
    run. It happens to union_noflip_dummythresh whenever one of the random
    dummy descriptors is itself selected in all n_CV folds: the threshold
    becomes n_CV and "more folds than the best dummy" is then unsatisfiable.
    """
    path = run.zscore_file(variant)
    if not os.path.exists(path):
        return None
    rows = read_csv(path)
    if not rows or not [n for n in rows[0] if n]:
        return ([], [], [])
    names = [n for n in rows[0] if n]
    return (names,
            [float(x) for x in rows[1][:len(names)]],
            [float(x) for x in rows[2][:len(names)]])


def git_sha():
    try:
        out = subprocess.run(["git", "-C", ROOT, "rev-parse", "--short", "HEAD"],
                             capture_output=True, text=True, timeout=10)
        sha = out.stdout.strip()
        dirty = subprocess.run(["git", "-C", ROOT, "status", "--porcelain"],
                               capture_output=True, text=True, timeout=10).stdout.strip()
        return sha + ("-dirty" if dirty else "") if sha else "unknown"
    except Exception:
        return "unknown"


def write_run_toml(run, stage):
    """Record what produced this run, so a stale directory is never a mystery."""
    path = os.path.join(run.dir, "run.toml")
    prior = {}
    if os.path.exists(path):
        with open(path, "rb") as fh:
            try:
                prior = tomllib.load(fh)
            except tomllib.TOMLDecodeError:
                prior = {}
    done = [s for s in STAGES
            if s in set(prior.get("run", {}).get("stages_done", [])) | {stage}]
    lines = ["# Written by tools/run.py; edit nothing here, rerun instead.", "",
             "[run]",
             'dataset = "%s"' % run.ds.name,
             'config = "%s"' % run.config_name,
             'train_split = "%s"' % run.ds.train_split,
             'eval_split = "%s"' % (run.ds.eval_split or ""),
             'held_out = [%s]' % ", ".join('"%s"' % s for s in run.ds.held_out),
             'curated_against = "%s"'
             % (rel(run.ds.curate_against) if run.ds.curate_against else ""),
             'stages_done = [%s]' % ", ".join('"%s"' % s for s in done),
             'last_stage = "%s"' % stage,
             'last_run_utc = "%s"' % time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
             'code_sha = "%s"' % git_sha(),
             'python = "%s"' % sys.version.split()[0],
             ""]
    if run.ds.pooled:
        lines += ["[split]",
                  '# pipeline/subsetSplit.py over the descriptor tables, as the',
                  '# pre-port runs drew it: AMP table then decoy, py2 shuffle',
                  'method = "subsetSplit"',
                  'source = "%s"' % run.ds.source_file,
                  "train_percent = %d" % run.ds.train_percent,
                  "seed = %d" % run.ds.split_seed,
                  "stratify = false",
                  ""]
    elif run.ds.derived_split:
        # a partition drawn here is only reproducible if its terms are recorded
        lines += ["[split]",
                  '# drawn by tools/run.py from one labeled file, before curation',
                  'method = "stratified"',
                  'source = "%s"' % run.ds.source_file,
                  "train_fraction = %g" % run.ds.train_fraction,
                  "seed = %d" % run.ds.split_seed,
                  "stratify = %s" % ("true" if run.ds.stratify else "false"),
                  ""]
    for section, keys in (("filter", FILTER_ARGS), ("model", MODEL_ARGS)):
        lines.append("[%s]" % section)
        for k in keys:
            v = run.cfg[section][k]
            lines.append('%s = %s' % (k, '"%s"' % v if isinstance(v, str) else v))
        lines.append("")
    with open(path, "w") as fh:
        fh.write("\n".join(lines))


# =========================================================================
# stage 1: curate
# =========================================================================

def stage_curate(run, force=False):
    ds = run.ds
    if ds.pooled:
        # the partition comes later, from subsetSplit.py in the assemble stage
        splits = {POOL: load_rows(ds.source_path)}
        print("  %s: %d rows, pooled; %s draws the partition in assemble"
              % (rel(ds.source_path), len(splits[POOL]), "subsetSplit.py"))
    elif ds.derived_split:
        source = load_rows(ds.source_path)
        splits = draw_partition(ds, source)
        print("  %s: %d rows -> %s (seed %d, train_fraction %g%s)"
              % (rel(ds.source_path), len(source),
                 ", ".join("%d %s" % (len(splits[s]), s) for s in ds.splits),
                 ds.split_seed, ds.train_fraction,
                 ", stratified" if ds.stratify else ""))
    else:
        splits = {s: load_rows(ds.split_path(s)) for s in ds.splits}

    holdout, holdout_by_seq = [], collections.OrderedDict()
    if ds.curate_against:
        holdout = load_rows(ds.curate_against)
        for r in holdout:
            holdout_by_seq.setdefault(r["sequence"], []).append(r)

    def classify(query):
        """Return (kind, holdout_ids, detail) for the strongest repeat, else None."""
        best = None
        for seq, srows in holdout_by_seq.items():
            ids = [x["id"] for x in srows]
            sid = "/".join(ids)
            if query == seq:
                return ("exact", sid, "identical")
            exempt = any(i in FRAGMENT_EXEMPT_HOLDOUT_IDS for i in ids)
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
                # the first one it meets, so they go regardless of the holdout
                r["_kind"], r["_holdout"], r["_detail"] = (
                    "undescribable", "-", "non-standard residue(s): %s" % ", ".join(odd))
                removed[name].append(r)
                continue
            if len(seq) < MIN_LENGTH:
                r["_kind"], r["_holdout"], r["_detail"] = (
                    "undescribable", "-",
                    "%d residues, shorter than %d" % (len(seq), MIN_LENGTH))
                removed[name].append(r)
                continue
            verdict = classify(seq) if holdout_by_seq else None
            if verdict is None:
                kept[name].append(r)
            else:
                r["_kind"], r["_holdout"], r["_detail"] = verdict
                removed[name].append(r)

    _write_curation_report(run, splits, removed, kept, holdout, holdout_by_seq)

    for name in ds.stage_splits:
        lines = ["id,label,sequence"]
        lines += ["%s,%s,%s" % (r["id"], r["label"], r["sequence"]) for r in kept[name]]
        write_if_changed(run.curated_file(name), "\n".join(lines) + "\n")
        print("  %-54s %4d rows" % (rel(run.curated_file(name)), len(kept[name])))

        for tag, label, _ in CLASSES:
            rows = [r for r in kept[name] if r["label"] == label]
            changed = write_if_changed(
                run.seq_file(name, tag),
                "".join("%d %s\n" % (i, r["sequence"]) for i, r in enumerate(rows, 1)))
            write_if_changed(
                run.ids_file(name, tag),
                "seqIndex,id,label,sequence\n" +
                "".join("%d,%s,%s,%s\n" % (i, r["id"], r["label"], r["sequence"])
                        for i, r in enumerate(rows, 1)))
            print("  %-54s %4d sequences%s"
                  % (rel(run.seq_file(name, tag)), len(rows),
                     "" if changed else "  (unchanged)"))

    total = sum(len(removed[n]) for n in ds.stage_splits)
    if ds.curate_against:
        print("  removed %d rows in total: %s"
              % (total, ", ".join("%d from %s" % (len(removed[n]), n)
                                  for n in ds.stage_splits)))
    else:
        print("  no holdout set for this dataset; removed %d undescribable rows" % total)
    write_run_toml(run, "curate")


def _write_curation_report(run, splits, removed, kept, holdout, holdout_by_seq):
    ds = run.ds
    out = []
    w = out.append
    title = "SEQUENCES REMOVED FROM %s" % ds.name
    w(title)
    w("=" * len(title))
    w("")
    w("Generated by tools/run.py curate --dataset %s --config %s"
      % (ds.name, run.config_name))
    w("")
    w("Sources")
    if ds.pooled:
        w("  %-11s %s" % ("data", rel(ds.source_path)))
        w("  %-11s pipeline/subsetSplit.py, %d%% train, seed %d, over the"
          % ("partition", ds.train_percent, ds.split_seed))
        w("  %-11s descriptor tables in the assemble stage -- not stratified"
          % "")
        w("  %-11s %s" % ("parts", ", ".join(ds.splits)))
    elif ds.derived_split:
        w("  %-11s %s" % ("data", rel(ds.source_path)))
        w("  %-11s drawn from it before curation: %g / %g, seed %d%s"
          % ("partition", ds.train_fraction, 1 - ds.train_fraction,
             ds.split_seed, ", stratified by class" if ds.stratify else ""))
        w("  %-11s %s" % ("parts", ", ".join(ds.splits)))
    else:
        for name in ds.splits:
            w("  %-11s %s" % (name, rel(ds.split_path(name))))
    w("  %-11s %s" % ("holdout", rel(ds.curate_against) if ds.curate_against else "(none)"))
    w("")
    w("The filter trains on the '%s' split." % ds.train_split)
    if ds.held_out:
        w("Held out from it: %s. The model is scored on '%s'."
          % (", ".join(ds.held_out), ds.eval_split))
    w("")
    if not ds.curate_against:
        w("This dataset declares no holdout set to curate against, so rows go only")
        w("when propy cannot describe them (reason 2 below). For published_286 that")
        w("is deliberate: curating it would change the published partition and it")
        w("would stop reproducing the paper.")
        w("")
    else:
        w("A row is removed for either of two reasons.")
        w("")
        w("1. It repeats a holdout sequence, in any of three ways (whitespace")
        w("   stripped, upper-cased; ids are never compared -- the sets use unrelated")
        w("   naming schemes and no id collides):")
        w("")
        w("     exact     identical sequence")
        w("     fragment  one sequence is a contiguous substring of the other")
        w("     variant   >= %d%% similar by difflib.SequenceMatcher" % int(NEAR_IDENTITY * 100))
        w("")
        w("   Fragments and variants go too, not just exact matches: a truncation of,")
        w("   or a one- or two-residue substitution in, a holdout peptide still leaks")
        w("   that peptide into training.")
        if FRAGMENT_EXEMPT_HOLDOUT_IDS:
            w("")
            w("   Exempt from FRAGMENT matching (exact and variant still apply): %s."
              % ", ".join(sorted(FRAGMENT_EXEMPT_HOLDOUT_IDS)))
            w("   R9 is a nine-residue poly-arginine control that any arginine-rich")
            w("   designed peptide contains by construction, so a substring hit there")
            w("   says nothing about leakage.")
        w("")
    w("2. propy cannot describe it ('undescribable'): it holds a residue outside the")
    w("   20 standard amino acids, or is shorter than %d residues. propy's" % MIN_LENGTH)
    w("   ProteinCheck rejects both and descripGen.py calls sys.exit() on the first")
    w("   one it meets, so these would abort descriptor generation part-way.")
    w("")
    if holdout:
        uniq = len(holdout_by_seq)
        w("The holdout set holds %d rows / %d unique sequences." % (len(holdout), uniq))
        if uniq < len(holdout):
            w("(Rows sharing a sequence are listed separately but matched once.)")
        w("")

    kinds = ("exact", "fragment", "variant", "undescribable")
    for name in ds.stage_splits:
        rows = splits[name]
        w("")
        w("")
        w("%s: %d rows in, %d removed, %d kept"
          % (name.upper(), len(rows), len(removed[name]), len(kept[name])))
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
                    w("    %-13s label=%s  %-8s of holdout %-12s (%s)"
                      % (r["id"], r["label"], kind, r["_holdout"], r["_detail"]))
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
    for name in ds.stage_splits:
        c = collections.Counter(r["_kind"] for r in removed[name])
        w("  %-12s %6d %7d %9d %8d %14d %7d"
          % (name, len(splits[name]), c["exact"], c["fragment"], c["variant"],
             c["undescribable"], len(kept[name])))
    w("")
    w("")
    w("OTHER CHECKS ON THE CURATED SPLITS")
    w("==================================")
    w("")
    for name in ds.stage_splits:
        counts = collections.Counter(r["sequence"] for r in kept[name])
        dups = {k: v for k, v in counts.items() if v > 1}
        w("  duplicate sequences within %-11s : %d" % (name, len(dups)))
    for i, a in enumerate(ds.stage_splits):
        for b in ds.stage_splits[i + 1:]:
            sa = {r["sequence"] for r in kept[a]}
            shared = [r["id"] for r in kept[b] if r["sequence"] in sa]
            w("  sequences shared by %-11s and %-11s : %d%s"
              % (a, b, len(shared), (" (" + ", ".join(shared[:6]) + ")") if shared else ""))
    for name in ds.stage_splits:
        lens = sorted(len(r["sequence"]) for r in kept[name])
        if lens:
            w("  %-11s length min/median/max        : %d / %d / %d"
              % (name, lens[0], lens[len(lens) // 2], lens[-1]))
    w("")

    note = os.path.join(run.curation, "REMOVED_SEQUENCES.txt")
    with open(note, "w") as fh:
        fh.write("\n".join(out) + "\n")
    print("  %s" % rel(note))


# =========================================================================
# stage 2: descriptors
# =========================================================================

def stage_descriptors(run, force=False):
    for split in run.ds.stage_splits:
        for tag, _, _ in CLASSES:
            seqs = run.seq_file(split, tag)
            if not os.path.exists(seqs):
                sys.exit("missing %s -- run the curate stage first" % rel(seqs))
            n = sum(1 for line in open(seqs) if line.strip())
            if n == 0:
                print("  %-28s no sequences, skipped" % ("%s/%s" % (split, tag)))
                continue
            desc, used = run.desc_file(split, tag), run.used_file(split, tag)
            if (not force and os.path.exists(desc) and os.path.exists(used)
                    and open(used).read() == open(seqs).read()):
                print("  %-28s %4d sequences -- unchanged, reusing %s"
                      % ("%s/%s" % (split, tag), n, os.path.basename(desc)))
                continue
            print("  %-28s %4d sequences  (%s)"
                  % ("%s/%s" % (split, tag), n, time.strftime("%H:%M:%S")))
            # descripGen.py writes descriptors.csv into cwd and renames any
            # existing one out of the way; clear its scratch files first
            for junk in ("descriptors.csv", "descriptors_headers.csv",
                         "descriptors_values.csv"):
                p = os.path.join(run.descriptors, junk)
                if os.path.exists(p):
                    os.remove(p)
            run_script("descripGen.py", [AAINDEX, seqs, 1, n], cwd=run.descriptors)
            produced = os.path.join(run.descriptors, "descriptors.csv")
            if not os.path.exists(produced):
                sys.exit("descripGen.py produced no descriptors.csv in %s"
                         % rel(run.descriptors))
            os.replace(produced, desc)
            shutil.copyfile(seqs, used)
    write_run_toml(run, "descriptors")


# =========================================================================
# stage 3: assemble
# =========================================================================

def stage_assemble(run, force=False):
    """Descriptor tables -> one data_<SPLIT>.csv per split.

    Format matches pipeline/subsetSplit.py, which stages 4-6a expect: col 1 =
    source descriptor file, col 2 = seqIndex, col 3 = response, col 4+ =
    descriptors. Label 1 (AMP) maps to response +1 and label 0 (decoy) to -1.
    seqIndex is the per-file index descripGen.py wrote, so each row maps back to
    its id through curation/seqs_<split>_<class>_ids.csv.

    The dataset's OWN partition is kept -- subsetSplit.py is not called, and no
    fresh split is drawn.

    ROW ORDER follows the dataset's split CSV, not the per-class descriptor
    tables. That matters: filter_L1SVC.py draws its CV folds with
    StratifiedShuffleSplit over the rows as ordered, so emitting all AMPs then
    all decoys would give different folds -- and so different selected
    descriptors -- than the interleaved order the dataset declares. Keeping the
    CSV's order makes a run a function of the dataset file, and lets
    published_286 reproduce the published folds.
    """
    if run.ds.pooled:
        return _assemble_subset_split(run)

    header = None
    for split in run.ds.splits:
        out_rows, counts = [], {}
        # descriptors, keyed by (class, seqIndex) so rows can be emitted in
        # whatever order the curated split CSV declares
        by_key, response_of = {}, {}
        for tag, _, response in CLASSES:
            response_of[tag] = response
            path = run.desc_file(split, tag)
            if not os.path.exists(path):
                if not os.path.exists(run.seq_file(split, tag)):
                    continue
                if sum(1 for line in open(run.seq_file(split, tag)) if line.strip()) == 0:
                    counts[tag] = 0
                    continue
                sys.exit("missing %s -- run the descriptors stage first" % rel(path))
            rows = read_csv(path)
            this_header, body = rows[0], [r for r in rows[1:] if r]
            # filter_L1SVC.py requires identical headers across its inputs
            if header is None:
                header = this_header
            elif this_header != header:
                sys.exit("descriptor header of %s differs from the first table" % rel(path))
            counts[tag] = len(body)
            src = os.path.basename(path)
            for row in body:
                by_key[(tag, row[0])] = (src, row)

        # the curated CSV's order, mapped back through the id files
        order = []
        for tag, label, _ in CLASSES:
            ids_path = run.ids_file(split, tag)
            if not os.path.exists(ids_path):
                continue
            for r in csv.DictReader(open(ids_path, newline="")):
                order.append((r["id"], tag, r["seqIndex"]))
        key_of_id = {i: (tag, idx) for i, tag, idx in order}
        for r in load_rows(run.curated_file(split)):
            key = key_of_id.get(r["id"])
            if key is None or key not in by_key:
                sys.exit("%s: no descriptors for id %s" % (split, r["id"]))
            tag, _ = key
            src, row = by_key[key]
            out_rows.append([src, row[0], response_of[tag]] + row[1:])

        path = run.assembled_file(split)
        with open(path, "w", newline="") as fh:
            wr = csv.writer(fh)
            wr.writerow(["descFile", "seqIndex", "response"] + header[1:])
            wr.writerows(out_rows)
        print("  %-54s %4d rows (%d AMP / %d decoy), %d descriptors"
              % (rel(path), len(out_rows), counts.get("AMP", 0),
                 counts.get("decoy", 0), len(header) - 1))
    write_run_toml(run, "assemble")


def _assemble_subset_split(run):
    """Draw the partition with pipeline/subsetSplit.py, as the old runs did.

    The script is called exactly as the original runbook and the pre-port
    shell scripts called it:

        subsetSplit.py <seed> <percent> descriptors_AMP.csv 1 descriptors_decoy.csv -1

    AMP table first, decoy table second, because the shuffle runs over the two
    concatenated in that order -- swapping them is a different partition. The
    script writes data_TRAIN.csv and data_TEST.csv into the working directory,
    which is where assembled/ wants them, and data_ALL.csv alongside.

    Responses are written as "1"/"-1" rather than the "+1"/"-1" the other
    assemble path uses, because that is what the old runs passed. Nothing reads
    them as strings: filter_L1SVC.py and linearSVC.py both int() the column.
    """
    ds = run.ds
    srcs = []
    for tag, _, _ in CLASSES:
        path = run.desc_file(POOL, tag)
        if not os.path.exists(path):
            sys.exit("missing %s -- run the descriptors stage first" % rel(path))
        local = "descriptors_%s.csv" % tag
        shutil.copyfile(path, os.path.join(run.assembled, local))
        srcs.append(local)

    args = [ds.split_seed, ds.train_percent,
            srcs[0], "1",          # AMP    -> response +1
            srcs[1], "-1"]         # decoy  -> response -1
    run_script("subsetSplit.py", args, cwd=run.assembled, log="subsetSplit.log")

    for split in ds.splits:
        path = run.assembled_file(split)
        if not os.path.exists(path):
            sys.exit("subsetSplit.py produced no %s in %s"
                     % (os.path.basename(path), rel(run.assembled)))
        rows = read_csv(path)
        body = [r for r in rows[1:] if r]
        pos = sum(1 for r in body if int(r[2]) > 0)
        print("  %-54s %4d rows (%d AMP / %d decoy), %d descriptors"
              % (rel(path), len(body), pos, len(body) - pos, len(rows[0]) - 3))
    write_run_toml(run, "assemble")


# =========================================================================
# stage 4: filter
# =========================================================================

def stage_filter(run, force=False):
    have = [os.path.exists(run.zscore_file(v)) for v in VARIANTS]
    if all(have) and not force:
        print("  all %d Z_score_mean_std__*.csv present -- skipped"
              " (--force filter to redo)" % len(VARIANTS))
        return
    train = run.assembled_file(run.ds.train_split)
    if not os.path.exists(train):
        sys.exit("missing %s -- run the assemble stage first" % rel(train))
    shutil.copyfile(train, os.path.join(run.filter, "data_TRAIN.csv"))
    args = ["data_TRAIN.csv"] + [run.cfg["filter"][k] for k in FILTER_ARGS]
    print("  filter_L1SVC.py starting %s; this is the slow stage"
          % time.strftime("%H:%M:%S"))
    run_script("filter_L1SVC.py", args, cwd=run.filter, log="filter.log")
    log = os.path.join(run.filter, "filter.log")
    for key, pat in (("grid search C", r"grid search C_gsOpt = (\S+)"),
                     ("refined C_opt", r"identified C_opt = (\S+)")):
        val = grep_log(log, pat)
        if val:
            print("  %-14s %s" % (key, val))
    for v in VARIANTS:
        got = read_variant(run, v)
        print("  %-26s %s" % (v, "%d descriptors" % len(got[0]) if got else "not produced"))
    write_run_toml(run, "filter")


# =========================================================================
# stage 5: model
# =========================================================================

def stage_model(run, force=False):
    """Train a classifier per surviving variant and score it on the eval split.

    This is what makes two feature sets comparable: without it a run says how
    many descriptors came out but not whether they predict anything.
    """
    ds = run.ds
    if not ds.eval_split:
        print("  dataset has no held-out split to score on; skipped")
        return
    evaluated = run.assembled_file(ds.eval_split)
    if not os.path.exists(evaluated):
        sys.exit("missing %s -- run the assemble stage first" % rel(evaluated))

    for variant in VARIANTS:
        got = read_variant(run, variant)
        if got is None:
            print("  %-26s no Z-score file; filter not run?" % variant)
            continue
        names = got[0]
        if not names:
            print("  %-26s selected nothing, nothing to train" % variant)
            continue
        train = run.filtered_train(variant)
        if not os.path.exists(train):
            print("  %-26s %s missing, skipped" % (variant, os.path.basename(train)))
            continue

        vdir = os.path.join(run.model, variant)
        os.makedirs(vdir, exist_ok=True)
        done = os.path.join(vdir, "threshold_metrics.csv")
        if os.path.exists(done) and not force:
            print("  %-26s already trained -- skipped (--force model to redo)" % variant)
            continue

        # apply the filter's descriptor selection and Z-scoring to the eval split
        evalname = "data_%s.csv" % ds.eval_split.upper()
        shutil.copyfile(evaluated, os.path.join(vdir, evalname))
        shutil.copyfile(run.zscore_file(variant),
                        os.path.join(vdir, os.path.basename(run.zscore_file(variant))))
        run_script("applyFilter.py",
                   [evalname, os.path.basename(run.zscore_file(variant))],
                   cwd=vdir, log="applyFilter.log")
        applied = evalname[:-4] + "_appliedFILTERandZ.csv"
        if not os.path.exists(os.path.join(vdir, applied)):
            sys.exit("applyFilter.py produced no %s in %s" % (applied, rel(vdir)))

        shutil.copyfile(train, os.path.join(vdir, os.path.basename(train)))
        args = [os.path.basename(train), applied] + [run.cfg["model"][k] for k in MODEL_ARGS]
        print("  %-26s %d descriptors, training (%s)"
              % (variant, len(names), time.strftime("%H:%M:%S")))
        run_script("linearSVC.py", args, cwd=vdir, log="linearSVC.log")
        acc, mcc = read_metrics(vdir)
        print("  %-26s %s" % ("", fmt_metrics(acc, mcc)))
    write_run_toml(run, "model")


def read_metrics(vdir):
    """(accuracy, MCC) at threshold 0 -- the classifier's own decision boundary.

    linearSVC.py sweeps 101 thresholds and writes a row per threshold. Threshold
    0 is row 51, the midpoint of the sweep: it is where `score >= 0` decides the
    class, so it is what svc.predict() returns and what the `prediction` column
    of sorted_test_instances.csv holds. Both metrics come from that ONE row, so
    they share an operating point rather than each being its own maximum.

    This is the PNAS 2016 convention. SI Table S3 gives the 12-descriptor
    linear model as accuracy 0.919 / MCC 0.837, which is this repo's
    published_286 intersect_noflip at threshold 0 (0.9186 / 0.8374, TP 39 FP 3
    TN 40 FN 4). SI Table S8 confirms the cutoff is untuned: a control peptide
    at sigma = -0.06 is still reported as negatively classified. The paper
    sweeps the threshold only to draw the ROC and PR curves of Figure S2.

    Reporting the peak-accuracy row instead would be selecting the operating
    point on the held-out split itself, which inflates the score (by up to 0.023
    accuracy / 0.049 MCC across the runs in this repo) and makes the number
    incomparable with the Python 2 pipeline's model_metrics_*.csv, which counts
    the `prediction` column and is therefore at threshold 0 too.

    MCC is NaN at thresholds where a confusion-matrix row or column is empty.
    Threshold 0 is interior to the sweep so it is normally defined, but it is
    checked rather than assumed.

    Column names are matched on a substring: linearSVC.py spells them out, e.g.
    "Matthews correlation coefficient (MCC)".
    """
    path = os.path.join(vdir, "threshold_metrics.csv")
    if not os.path.exists(path):
        return (None, None)
    rows = read_csv(path)
    if len(rows) < 2:
        return (None, None)
    hdr = [h.strip() for h in rows[0]]

    def column(*candidates):
        for name in candidates:
            hits = [j for j, h in enumerate(hdr) if h == name] or \
                   [j for j, h in enumerate(hdr) if name.lower() in h.lower()]
            if hits:
                return hits[0]
        return None

    i_acc, i_mcc = column("accuracy"), column("MCC")
    i_thr = column("threshold")
    if i_acc is None or i_thr is None:
        return (None, None)

    def num(row, i):
        if i is None or len(row) <= i:
            return float("nan")
        try:
            return float(row[i])
        except ValueError:
            return float("nan")

    usable = [r for r in rows[1:]
              if r and not math.isnan(num(r, i_acc)) and not math.isnan(num(r, i_thr))]
    if not usable:
        return (None, None)
    at_zero = min(usable, key=lambda r: abs(num(r, i_thr)))
    mcc = num(at_zero, i_mcc)
    return (num(at_zero, i_acc), None if math.isnan(mcc) else mcc)


def fmt_metrics(acc, mcc):
    if acc is None:
        return "no threshold_metrics.csv"
    return "accuracy %.6f, MCC %s  (at threshold 0)" % (
        acc, "%.6f" % mcc if mcc is not None else "n/a")


# =========================================================================
# stage 6: report
# =========================================================================

# the variant whose weights descriptors_weights.csv reports: the published model
WEIGHTS_VARIANT = "intersect_noflip"


def write_descriptors_weights(run_dir, variant=WEIGHTS_VARIANT):
    """Write descriptors_weights.csv: the selected descriptors and their weights.

    model/<variant>/training_weights.csv is the shape linearSVC.py has always
    written, and the shape legacy/1001_pareto/*.m reads positionally: two rows,
    names then coefficients.  That file is left exactly as it is.  This writes
    the same numbers as two columns at the run root --

        descriptor,weight
        netCharge,1.034444483099557
        tau4_GRAR740104,-0.5077628238386062

    -- ordered by |weight| descending, so the weights can be joined against
    features/<variant>.csv and selected_features.csv on `descriptor`.

    The weights are the refit over the whole training set at the MODEL stage's
    optimal C, which is not the filter stage's C, and the signs are relative to
    the Z-scored descriptor: comparable within a run, not across runs.

    Returns the path written, or None when the model stage has not run.
    """
    src_path = os.path.join(run_dir, "model", variant, "training_weights.csv")
    if not os.path.exists(src_path):
        return None
    got = read_csv(src_path)
    if len(got) < 2 or not got[0]:
        return None
    names, weights = got[0], [float(x) for x in got[1]]
    if len(names) != len(weights):
        sys.exit("%s: %d names but %d weights"
                 % (rel(src_path), len(names), len(weights)))
    path = os.path.join(run_dir, "descriptors_weights.csv")
    with open(path, "w", newline="") as fh:
        out = csv.writer(fh)
        out.writerow(("descriptor", "weight"))
        out.writerows(sorted(zip(names, weights), key=lambda nw: -abs(nw[1])))
    return path


def stage_report(run, force=False):
    ds = run.ds
    train_path = run.assembled_file(ds.train_split)
    if not os.path.exists(train_path):
        sys.exit("missing %s -- run the assemble stage first" % rel(train_path))
    train_rows = read_csv(train_path)
    n_train = len(train_rows) - 1
    n_pos = sum(1 for r in train_rows[1:] if r and int(r[2]) > 0)
    n_desc_in = len(train_rows[0]) - 3
    log = os.path.join(run.filter, "filter.log")

    present = []
    for v in VARIANTS:
        got = read_variant(run, v)
        if got is not None:
            present.append((v,) + got)

    out = []
    w = out.append
    w("# Descriptors kept by the L1-SVC filter")
    w("")
    w("    dataset    %s" % ds.name)
    w("    config     %s" % run.config_name)
    w("    run        %s" % rel(run.dir))
    w("")
    w("```")
    if ds.pooled:
        w("Partition  pipeline/subsetSplit.py over the descriptor tables:")
        w("           %d%% train, seed %d, NOT stratified -- the legacy draw,"
          % (ds.train_percent, ds.split_seed))
        w("           so this run is comparable with a pre-port run of %s"
          % ds.source_file)
        w("Training   the 'train' part: %d sequences (%d AMP / %d decoy),"
          % (n_train, n_pos, n_train - n_pos))
    elif ds.derived_split:
        w("Partition  drawn here from %s: %g train / %g %s,"
          % (ds.source_file, ds.train_fraction, 1 - ds.train_fraction,
             ds.eval_split))
        w("           seed %d%s, drawn before curation"
          % (ds.split_seed, ", stratified by class" if ds.stratify else ""))
        w("Training   the '%s' part: %d sequences (%d AMP / %d decoy),"
          % (ds.train_split, n_train, n_pos, n_train - n_pos))
    else:
        w("Training   the dataset's own '%s' split: %d sequences (%d AMP / %d decoy),"
          % (ds.train_split, n_train, n_pos, n_train - n_pos))
    w("           %d descriptors in" % n_desc_in)
    if ds.curate_against:
        w("Curation   against %s" % rel(ds.curate_against))
        w("           (see curation/REMOVED_SEQUENCES.txt in this run)")
    else:
        w("Curation   none declared; every row of the input is used")
    if ds.held_out:
        w("Held out   %s -- the filter never sees %s"
          % (", ".join(ds.held_out), "it" if len(ds.held_out) == 1 else "them"))
        w("Scored on  %s" % ds.eval_split)
        w("Metrics    accuracy reported at threshold 0 (SVC decision boundary),")
        w("           the convention of the PNAS 2016 paper and of the Python 2")
        w("           pipeline's model_metrics_*.csv. The full 101-threshold")
        w("           sweep is in each variant's threshold_metrics.csv.")
    w("Filter     pipeline/filter_L1SVC.py, config %s:" % run.config_name)
    f = run.cfg["filter"]
    w("           seed=%s alpha_MWU=%s rho_crit=%s tol=%s maxIter=%s"
      % (f["seed"], f["alpha_MWU"], f["rho_crit"], f["svc_tol"], f["svc_maxIter"]))
    w("           n_CV=%s CVTestFraction=%s C in [%s, %s] over %s points"
      % (f["n_CV"], f["CVTestFraction"], f["Cmin"], f["Cmax"], f["nC"]))
    w("           optFtol=%s nDummy=%s" % (f["optFtol"], f["nDummy"]))
    w("```")
    w("")

    c_gs = grep_log(log, r"grid search C_gsOpt = (\S+)")
    c_opt = grep_log(log, r"identified C_opt = (\S+)")
    if c_gs or c_opt:
        w("## L1-SVC regularisation strength")
        w("")
        if c_gs:
            w("    best C from the grid search  %s" % c_gs)
        if c_opt:
            w("    C after Powell refinement    %s" % c_opt)
        w("")

    w("## How many descriptors came out")
    w("")
    w("%d descriptors in." % n_desc_in)
    w("")
    w("| variant | kept | held-out score (threshold 0) | meaning |")
    w("|---|---:|---|---|")
    for v, names, _, _ in present:
        acc, mcc = read_metrics(os.path.join(run.model, v))
        score = ("acc %.4f / MCC %.4f" % (acc, mcc)) if acc is not None and mcc is not None \
            else "not trained"
        w("| %s | %d | %s | %s |" % (v, len(names), score, VARIANT_DOC[v]))
    for v in VARIANTS:
        if v not in [p[0] for p in present]:
            w("| %s | - | - | not produced |" % v)
    w("")

    for v, names, means, stds in present:
        w("")
        w("## %s -- %d of %d descriptors kept" % (v, len(names), n_desc_in))
        w("")
        w("%s" % VARIANT_DOC[v])
        w("")
        if not names:
            w("**Nothing survived this criterion.**")
            w("")
            dummy = grep_log(log, r"random variable was selected within the \d+ CV folds = (\d+)")
            if dummy:
                w("The filter log reports that the best of the %s Gaussian random dummy"
                  % run.cfg["filter"]["nDummy"])
                w("descriptors was itself selected in %s of the %s CV folds. This criterion"
                  % (dummy, run.cfg["filter"]["n_CV"]))
                w("keeps only descriptors selected in MORE folds than that best dummy, so")
                w("with the dummy at the maximum the condition cannot be met by anything.")
                w("")
                w("Read it as a warning about the regularisation strength rather than about")
                w("the descriptors: at this C the L1-SVC keeps hundreds of features per")
                w("fold, and pure noise is then selected every time. Lowering C (a stronger")
                w("L1 penalty) is what would make this criterion discriminating again.")
                w("intersect_noflip is unaffected and is the variant to use here.")
                w("")
            continue
        fams = {}
        for n in names:
            fams.setdefault(family(n), []).append(n)
        w("By descriptor family:")
        w("")
        w("```")
        for fam in sorted(fams, key=lambda k: (-len(fams[k]), k)):
            w("  %-44s %5d" % (fam, len(fams[fam])))
        w("```")
        w("")
        if len(names) <= 60:
            w("Descriptors, with the Z-scoring statistics from the training split:")
            w("")
            w("```")
            w("  %-34s %16s %16s" % ("descriptor", "mean", "std"))
            for n, m, s in zip(names, means, stds):
                w("  %-34s %16.8g %16.8g" % (n, m, s))
            w("```")
        else:
            w("Full list (%d names):" % len(names))
            w("")
            w("```")
            line = "  "
            for n in names:
                if len(line) + len(n) + 1 > 96:
                    w(line)
                    line = "  "
                line += " %s" % n
            if line.strip():
                w(line)
            w("```")
        w("")

    w("")
    w("## Comparison with the published 12-descriptor model")
    w("")
    w("The published model (286 AMP + 286 decoy, intersect_noflip) kept these 12.")
    w("A tick is this run's variant keeping the same descriptor.")
    w("")
    sel = {v: set(n) for v, n, _, _ in present}
    w("| descriptor | %s |" % " | ".join(v.replace("_noflip", "") for v, _, _, _ in present))
    w("|---%s|" % ("|---" * len(present)))
    for n in PUBLISHED_12:
        w("| %s | %s |" % (n, " | ".join("yes" if n in sel[v] else "no"
                                         for v, _, _, _ in present)))
    w("")
    for v, names, _, _ in present:
        if v == "filterOnly" or not names:
            continue
        overlap = [n for n in PUBLISHED_12 if n in set(names)]
        w("- `%s` retains %d of the published 12 and adds %d the published model did not use."
          % (v, len(overlap), len(names) - len(overlap)))
    w("")

    path = os.path.join(run.dir, "FEATURES.md")
    with open(path, "w") as fh:
        fh.write("\n".join(out) + "\n")
    print("  %s" % rel(path))

    # one file per variant: the selected descriptors, on their own
    os.makedirs(run.features, exist_ok=True)
    for v, names, means, stds in present:
        vrows = [("descriptor", "family", "mean", "std")]
        for n, m, s in zip(names, means, stds):
            vrows.append((n, family(n), repr(m), repr(s)))
        vpath = os.path.join(run.features, "%s.csv" % v)
        with open(vpath, "w", newline="") as fh:
            csv.writer(fh).writerows(vrows)
        print("  %-54s %d descriptors" % (rel(vpath), len(vrows) - 1))

    # machine-readable, for tools/compare.py
    rows = [("run", "dataset", "config", "variant", "descriptor", "family",
             "mean", "std")]
    for v, names, means, stds in present:
        for n, m, s in zip(names, means, stds):
            rows.append((os.path.basename(run.dir), ds.name, run.config_name,
                         v, n, family(n), repr(m), repr(s)))
    csv_path = os.path.join(run.dir, "selected_features.csv")
    with open(csv_path, "w", newline="") as fh:
        csv.writer(fh).writerows(rows)
    print("  %-54s %d rows" % (rel(csv_path), len(rows) - 1))
    print("  %d descriptors in" % n_desc_in)
    for v, names, _, _ in present:
        print("  %-26s %5d kept" % (v, len(names)))
    wpath = write_descriptors_weights(run.dir)
    if wpath is not None:
        print("  %-54s %d weights (%s)"
              % (rel(wpath), len(read_csv(wpath)) - 1, WEIGHTS_VARIANT))

    write_run_toml(run, "report")


# =========================================================================
# main
# =========================================================================

STAGE_FN = {
    "curate": stage_curate,
    "descriptors": stage_descriptors,
    "assemble": stage_assemble,
    "filter": stage_filter,
    "model": stage_model,
    "report": stage_report,
}


def available_datasets():
    if not os.path.isdir(DATASETS_DIR):
        return []
    return sorted(d for d in os.listdir(DATASETS_DIR)
                  if os.path.exists(os.path.join(DATASETS_DIR, d, "dataset.toml")))


def main():
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stage", choices=("all",) + STAGES,
                    help="'all' runs every stage in order")
    ap.add_argument("--dataset", required=True, metavar="NAME",
                    help="a directory under datasets/ (have: %s)"
                         % ", ".join(available_datasets()))
    ap.add_argument("--config", default="published-params", metavar="NAME",
                    help="a parameter set under configs/ (default: published-params)")
    ap.add_argument("--force", action="append", default=[], metavar="STAGE",
                    choices=STAGES + ("all",),
                    help="redo a stage that would otherwise be skipped; repeatable")
    args = ap.parse_args()

    ds = Dataset(args.dataset)
    run = Run(ds, args.config)
    stages = STAGES if args.stage == "all" else (args.stage,)
    forced = set(args.force)

    print("=" * 70)
    print("dataset %s   config %s" % (ds.name, run.config_name))
    print("run     %s" % rel(run.dir))
    print("started %s" % time.strftime("%F %T"))
    print("=" * 70)
    for i, stage in enumerate(stages, 1):
        print("\n### %d/%d %s" % (i, len(stages), stage))
        STAGE_FN[stage](run, force=("all" in forced or stage in forced))
    print("\nfinished %s" % time.strftime("%F %T"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
