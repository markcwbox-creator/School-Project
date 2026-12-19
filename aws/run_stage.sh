#!/bin/sh
# Runs one stage of docs/12_Full_Procedure.md and its checks:   sh aws/run_stage.sh 1
# Stages run one at a time on purpose: look at the result before starting the next one. Finished runs are skipped, so it is safe to repeat.
# Settings (optional):  JOBS = runs at the same time   THREADS = processor threads per run   MESH_JOBS = meshes built at the same time
set -eu
cd "$(dirname "$0")/.."; S="${1:?give a stage: 0 0B 1 2 3 3B 4 5 6 7}"; mkdir -p results
CPU=$(nproc); THREADS="${THREADS:-8}"; JOBS="${JOBS:-$((CPU / THREADS))}"; [ "$JOBS" -ge 1 ] || JOBS=1; MESH_JOBS="${MESH_JOBS:-$((CPU / 2))}"; [ "$MESH_JOBS" -ge 1 ] || MESH_JOBS=1
box() { sh aws/box.sh "$@"; }
cfd() { box python scripts/run_case.py --stage "$1" --threads "$THREADS" --jobs "$JOBS" --mesh-jobs "$MESH_JOBS" || echo "!! Some runs did not finish normally. They are listed above."; }
MEM=$(awk '/MemTotal/ {print int($2 / 1000000)}' /proc/meminfo); FINE_JOBS=$((MEM / 32)); [ "$FINE_JOBS" -ge 1 ] || FINE_JOBS=1; [ "$FINE_JOBS" -le "$JOBS" ] || FINE_JOBS=$JOBS
# Large runs go first and a few at a time, or the machine runs out of memory: a fine C608 run needs about 28 GB, and a friction run may need 100 GB, so friction runs go one by one on all threads.
heavy() { box python scripts/run_case.py --stage "$1" --mesh-level fine --threads "$THREADS" --jobs "$FINE_JOBS" --mesh-jobs "$FINE_JOBS" || true; box python scripts/run_case.py --stage "$1" --mesh-level rans --threads "$CPU" --jobs 1 --mesh-jobs 1 || true; }
# Validation stages go from the cheapest mesh to the most expensive, and stop at the first level with a run that cannot be used.
steps() { st="$1"; shift; for l in "$@"; do case "$l" in rans) t=$CPU; j=1;; fine|extrafine) t=$THREADS; j=$FINE_JOBS;; *) t=$THREADS; j=$JOBS;; esac
  box python scripts/run_case.py --stage "$st" --mesh-level "$l" --threads "$t" --jobs "$j" --mesh-jobs "$j" || { echo "STOPPED at the $l mesh, before the more expensive runs. Read results/runs/*/summary.json, fix the cause, log it, and run this stage again."; exit 1; }; done; }
box python scripts/gate.py "$S"                      # no stage starts until the validation before it has passed
case "$S" in
  0) box python scripts/friction.py; box python scripts/engine_table.py; box python scripts/su2_example.py "$THREADS"; sh scripts/mission/first_test.sh;;
  0B) box python scripts/run_case.py 1_ONERA_M0.84_A+3.06_coarse --threads "$THREADS"; cfd P; box python scripts/verify_setup.py;;
  1) steps 1 tutorial coarse medium fine extrafine rans; box python scripts/compare_onera.py; box python scripts/friction_check.py || true;;
  2) steps 2 coarse medium fine rans; box python scripts/compare_f8.py; box python scripts/friction_check.py || true;;
  3) cfd 3A0; for n in 1 2 3 4; do cfd "3A$n"; box python scripts/pick_wing.py "shape$n"; done; cfd 3; box python scripts/pick_wing.py ratio; cfd 3T; cfd 3P; box python scripts/pick_wing.py final;;
  3B) heavy 3B; cfd 3B; box python scripts/intake_check.py;;
  4) cfd 4; box python scripts/control_design.py; box python scripts/control.py || true; box python scripts/aero_tables.py; box python scripts/repeat_check.py;;
  5) heavy 5; cfd 5; box python scripts/mesh_check.py || true; box python scripts/friction_check.py || true; box python scripts/intake_check.py;;
  6) box python scripts/engine_table.py; sh scripts/mission/box.sh fly.py results/mission; box python scripts/check_mission.py results/mission;;
  7) box python scripts/measured_errors.py; N="${SAMPLES:-2000}"; i=1; while [ "$i" -le "$CPU" ]; do sh scripts/mission/box.sh fly.py results/mission --monte-carlo "$N" --part "$i/$CPU" > "results/monte_carlo_$i.log" 2>&1 & i=$((i + 1)); done; wait; box python scripts/uncertainty.py results/mission;;
  *) echo "unknown stage $S"; exit 1;;
esac
