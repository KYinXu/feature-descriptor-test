#!/bin/bash
# Queue both feature-descriptor experiments, back to back, unattended.
#
#   conda activate amps-py3
#   nohup bash data/queue_overnight.sh > data/_work/queue.log 2>&1 &
#
# Waits for any descriptor/filter job already running to finish, then runs
# alpha_only and combined in series (never in parallel -- they would contend
# for the same cores and both get slower).
#
# WHAT SURVIVES WHAT
#   closing the terminal, ending the Claude session   survives (nohup)
#   display sleep                                     survives
#   system sleep                                      pauses, resumes on wake
#   reboot, shutdown, battery death                   job dies
#
# A dead job is cheap to recover from: every stage is resumable, so just rerun
#   bash data/run_experiment.sh alpha_only && bash data/run_experiment.sh combined
# and finished descriptor tables and filter outputs are reused rather than
# recomputed.
#
# caffeinate keeps the machine from idle-sleeping while this runs, so an
# unattended overnight run actually finishes. It does NOT stop a lid close on
# battery, and it does hold the machine awake -- mains power recommended.
set -uo pipefail

DATA="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
mkdir -p "$DATA/_work"

echo "queue started $(date '+%F %T')"

# ---- wait for anything already in flight
#
# WAIT_FOR_PID, if given, is the pid of a run already going (its stages come and
# go as separate processes, so watching for descripGen/filter_L1SVC alone has a
# race: between two descriptor invocations nothing matches for a moment). Wait
# on that pid first, then require several consecutive idle checks before
# starting, so a gap between stages is never mistaken for the end of a run.
WAIT_FOR_PID="${WAIT_FOR_PID:-}"
if [ -n "$WAIT_FOR_PID" ]; then
  while kill -0 "$WAIT_FOR_PID" 2>/dev/null; do
    echo "$(date '+%T')  waiting for pid $WAIT_FOR_PID (run already in flight)"
    sleep 60
  done
  echo "$(date '+%T')  pid $WAIT_FOR_PID has exited"
fi

idle=0
while [ "$idle" -lt 3 ]; do
  if pgrep -qf "descripGen.py|filter_L1SVC.py|run_experiment.sh"; then
    echo "$(date '+%T')  a descriptor/filter job is running; waiting"
    idle=0
    sleep 60
  else
    idle=$((idle + 1))
    [ "$idle" -lt 3 ] && sleep 20
  fi
done
echo "$(date '+%T')  nothing in flight; starting"

status=0
for dataset in alpha_only combined; do
  echo
  echo "##############################################################"
  echo "# $dataset   $(date '+%F %T')"
  echo "##############################################################"
  if caffeinate -i bash "$DATA/run_experiment.sh" "$dataset"; then
    echo "$dataset OK $(date '+%F %T')"
  else
    # keep going: a failure on one dataset should not cost you the other
    echo "$dataset FAILED $(date '+%F %T')"
    status=1
  fi
done

echo
echo "=============================================================="
echo "queue finished $(date '+%F %T')  (exit $status)"
echo "reports:"
for f in "$DATA"/expanded_alpha_only/KEPT_DESCRIPTORS.txt \
         "$DATA"/expanded_alpha_only/REMOVED_SEQUENCES.txt \
         "$DATA"/expanded_combined/KEPT_DESCRIPTORS.txt \
         "$DATA"/expanded_combined/REMOVED_SEQUENCES.txt; do
  [ -f "$f" ] && echo "  $f"
done
echo "=============================================================="
exit $status
