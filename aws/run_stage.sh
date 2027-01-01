#!/bin/sh
# Runs the high-resolution (AWS) part of one stage of docs/12_Full_Procedure.md:   sh aws/run_stage.sh 1
# The low-resolution part, every comparison and every decision happen on the PC (pc/run_stage.sh). Finished runs are skipped, so it is safe to repeat.
# Settings (optional):  THREADS = processor threads for each friction run (default: all)    STOP_WHEN_DONE=1 = shut down when finished
#                       MAX_HOURS=20 = shut the machine down after 20 hours, whatever it is doing (spending limit, step 7). Finished runs are kept
set -eu
cd "$(dirname "$0")/.."; S="${1:?give a stage: 0 0B 1 2 2B 5 (and 2BX, 4H after a swap)}"; mkdir -p results
if [ -n "${MAX_HOURS:-}" ]; then sudo shutdown -h "+$((MAX_HOURS * 60))"; echo "This machine shuts down in $MAX_HOURS hours, at the latest. To cancel: sudo shutdown -c"; fi
CPU=$(nproc); T="${THREADS:-$CPU}"; MEM=$(awk '/MemTotal/ {print int($2 / 1000000)}' /proc/meminfo); J=$((MEM / 32)); [ "$J" -ge 1 ] || J=1; [ "$J" -le $((CPU / 8)) ] || J=$((CPU / 8)); [ "$J" -ge 1 ] || J=1
box() { sh aws/box.sh "$@"; }
# Fine friction-free runs: a few at a time on 8 threads each. Friction (RANS) runs: one by one on all threads, because one may fill the memory.
high() { box python scripts/run_case.py --stage "$1" --computer AWS --mesh-level fine --threads 8 --jobs "$J" --mesh-jobs "$J" || echo "!! Some fine runs did not finish normally. They are listed above."
         box python scripts/run_case.py --stage "$1" --computer AWS --mesh-level extrafine --threads "$T" --jobs 1 --mesh-jobs 1 || echo "!! The extra-fine run did not finish normally. It is listed above."
         for l in rans_coarse rans_between rans rans_fine; do      # cheapest mesh first. ONERA and F-8: "rans" is the main one, the others are its mesh test (D15). C608: only rans_coarse
           box python scripts/run_case.py --stage "$1" --computer AWS --mesh-level "$l" --threads "$T" --jobs 1 --mesh-jobs 1 || echo "!! Some $l runs did not finish normally. They are listed above."; done; }
case "$S" in
  0) box python scripts/friction.py; box python scripts/su2_example.py 8;;
  0B) box python scripts/run_case.py 1_ONERA_M0.84_A+3.06_coarse --threads 8; box python scripts/run_case.py --stage P --threads 8 --jobs "$J" --mesh-jobs "$J" || true; box python scripts/verify_setup.py;;
  1|2|2B) high "$S";;
  2BX|4H) [ -f runs/planned/swap_runs.csv ] || { echo "Nothing was swapped. Run python scripts/swap_speed.py --accept on the PC first, and copy runs/planned/swap_runs.csv and config/*.json here."; exit 1; }; high "$S";;
  5) [ -f config/winning_wing.json ] || { echo "Copy config/wing_shape.json, config/mounting_point.json and config/winning_wing.json from the PC first. Stage 5 flies the wing that Stage 3 chose."; exit 1; }; high 5;;
  *) echo "Stage $S runs on the PC: sh pc/run_stage.sh $S"; exit 1;;
esac
echo "Now pack the results, copy them to the PC, and stop the machine:   sh aws/box.sh python scripts/pack_results.py"
# STOP_WHEN_DONE=1 packs the results and shuts the machine down by itself, so it does not cost money while nobody is watching.
# A stopped machine still keeps (and charges for) its disk until it is terminated in the AWS console.
if [ "${STOP_WHEN_DONE:-0}" = 1 ]; then box python scripts/pack_results.py && sudo shutdown -h +2; fi
