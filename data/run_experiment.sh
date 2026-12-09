#!/bin/bash
# Feature-descriptor experiment on one curated dataset.
#
#   conda activate amps-py3
#   bash data/run_experiment.sh alpha_only
#   bash data/run_experiment.sh combined
#
# RESUMABLE. Every stage checks for its own finished output first, so killing
# this at any point (or losing it to a reboot) costs at most the stage that was
# in flight -- rerun the same command and it picks up from there:
#
#   curate       always runs; cheap, and it only rewrites files whose content
#                actually changed, so the descriptor cache survives
#   descriptors  per split/class; reused when the sequence file is still
#                byte-identical to the copy the table was built from (.used.txt)
#   assemble     always runs; seconds
#   filter       skipped when all four Z_score_mean_std__*.csv already exist,
#                unless FORCE_FILTER=1
#   report       always runs; seconds
#
# Stages, for one dataset (~15 min descriptors + ~30-60 min filter):
#   1 curate   drop sequences repeating a sanity_test one, and ones propy
#              cannot describe
#   2 descriptors  full 1588-descriptor table per split per class
#   3 assemble data_TRAIN.csv (+ held-out splits), keeping the dataset's split
#   4 filter   L1-SVC feature selection on the train split
#   5 report   how many descriptors came out, and which
#
# Reports land next to the dataset, in data/<dataset dir>/:
#   REMOVED_SEQUENCES.txt   what curation dropped, and why
#   KEPT_DESCRIPTORS.txt    what the filter kept
# Bulky intermediates stay in data/_work*/ (gitignored).
set -euo pipefail

DATASET="${1:-alpha_only}"
case "$DATASET" in
  alpha_only) WORKDIR="_work" ;;
  combined)   WORKDIR="_work_combined" ;;
  *) echo "usage: $0 {alpha_only|combined}" >&2; exit 2 ;;
esac

DATA="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$DATA/.." && pwd)"
WORK="$DATA/$WORKDIR"
AAINDEX="$ROOT/2_descriptors/aaindex/"
FORCE_FILTER="${FORCE_FILTER:-0}"

echo "=============================================================="
echo "dataset $DATASET    work $WORKDIR    started $(date '+%F %T')"
echo "=============================================================="

echo
echo "### 1/5 curate"
python "$DATA/experiment.py" curate --dataset "$DATASET"

echo
echo "### 2/5 descriptors"
cd "$WORK"
for seqs in seqs_*.txt; do
  case "$seqs" in *_ids.csv) continue ;; esac
  stem="${seqs%.txt}"; stem="${stem#seqs_}"
  desc="descriptors_${stem}.csv"
  used="descriptors_${stem}.used.txt"
  n=$(wc -l < "$seqs" | tr -d ' ')
  if [ -f "$desc" ] && [ -f "$used" ] && cmp -s "$seqs" "$used"; then
    echo "--- $stem: $n sequences -- unchanged, reusing $desc"
    continue
  fi
  echo "--- $stem: $n sequences  ($(date '+%T'))"
  rm -f descriptors_headers.csv descriptors_values.csv
  python "$ROOT/2_descriptors/descripGen.py" "$AAINDEX" "$seqs" 1 "$n" | tail -2
  mv descriptors.csv "$desc"
  cp "$seqs" "$used"
done

echo
echo "### 3/5 assemble"
python "$DATA/experiment.py" assemble --dataset "$DATASET"

echo
echo "### 4/5 filter (L1-SVC feature selection)"
cd "$WORK"
missing=0
for v in filterOnly union_noflip union_noflip_dummythresh intersect_noflip; do
  [ -f "Z_score_mean_std__$v.csv" ] || missing=1
done
if [ "$missing" = "0" ] && [ "$FORCE_FILTER" != "1" ]; then
  echo "all four Z_score_mean_std__*.csv present -- skipping (FORCE_FILTER=1 to redo)"
else
  echo "starting $(date '+%T'); expect ~30-60 min on a few thousand sequences"
  python "$ROOT/4_filter_L1SVC/filter_L1SVC.py" \
    data_TRAIN.csv 200184 1.0 0.95 1E-4 1E6 15 0.2 1E-3 1E1 15 1E-2 10 \
    > filter.log 2>&1 || { echo "FILTER FAILED, tail of filter.log:"; tail -30 filter.log; exit 1; }
  grep -E "C_gsOpt|identified C_opt|Wrote" filter.log | tail -8
fi

echo
echo "### 5/5 report"
python "$DATA/experiment.py" report --dataset "$DATASET"

echo
echo "dataset $DATASET finished $(date '+%F %T')"
