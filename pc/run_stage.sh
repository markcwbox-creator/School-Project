#!/bin/sh
# Runs one stage of docs/12_Full_Procedure.md on the PC, in Git Bash:   sh pc/run_stage.sh 1
# Finished runs are skipped, so it is safe to stop (Ctrl+C) and start the same stage again. A run that was stopped halfway starts over.
# "check 1", "check 2B" and so on compare results without flying anything. Do them after copying the AWS results to this PC.
# Settings (optional):  THREADS = processor threads per run    SHARE=1/4 = only the 1st of 4 parts, when extra computers share the stage
set -eu
cd "$(dirname "$0")/.."; S="${1:?give a stage: 0 0B 1 2 2B 3 4 5 6 7, or: check 0B, check 1, check 2, check 2B, check 5, or: meshes 2B, meshes 4}"; T="${THREADS:-8}"; mkdir -p results
fly() { sh aws/box.sh python "$@"; }      # Gmsh and SU2 run in the same sealed Linux box as on AWS and the extra computers (decided 31 December). Everything else runs in the PC's own Python
cfd() { fly scripts/run_case.py --stage "$1" --computer PC --threads "$T" --jobs 1 --mesh-jobs "${MESH_JOBS:-2}" --accept-copied || echo "!! Some runs did not finish normally. They are listed above."; }
# The validation stages go from the cheapest mesh to the most expensive, and stop at the first level with a run that cannot be used.
steps() { st="$1"; shift; for l in "$@"; do fly scripts/run_case.py --stage "$st" --computer PC --mesh-level "$l" --threads "$T" --jobs 1 --mesh-jobs 1 || { echo "STOPPED at the $l mesh. Read results/runs/*/summary.json, fix the cause, log it, and run this stage again."; exit 1; }; done; }
if [ "$S" = check ]; then
  bad=0; case "${2:?check which stage: 0B 1 2 2B 5}" in
    0B) python scripts/verify_setup.py --compare || bad=1;;
    1) python scripts/compare_onera.py || bad=1; python scripts/friction_check.py || bad=1;;
    2) python scripts/compare_f8.py || bad=1; python scripts/friction_check.py || bad=1;;
    2B) python scripts/mesh_check.py 2B || bad=1; python scripts/friction_check.py || bad=1; python scripts/qualify.py 2B || bad=1; python scripts/gate.py 3 || bad=1;;
    2BX) python scripts/friction_check.py || bad=1; python scripts/qualify.py 2BX || bad=1; python scripts/gate.py 3 || bad=1;;
    5) python scripts/mesh_check.py 5 || bad=1; python scripts/friction_check.py || bad=1; python scripts/qualify.py 5 || bad=1;;
    *) echo "no check for $2"; exit 1;;
  esac; exit $bad
fi
if [ "$S" = meshes ]; then       # meshes 2B or meshes 4: with extra computers, the PC builds these meshes first, and everybody flies on copies of them
  case "${2:?which stage: 2B or 4}" in 2B|4) ;; *) echo "Only for Stages 2B and 4."; exit 1;; esac
  python scripts/gate.py "$2"; fly scripts/run_case.py --stage "$2" --computer PC --mesh-jobs "${MESH_JOBS:-2}" --meshes-only; exit
fi
case "$S" in 3A[1-4]|3P|3AR) G=3;; *) G="$S";; esac
python scripts/gate.py "$G"                          # no stage starts until everything before it has passed
if [ -n "${SHARE:-}" ]; then      # SHARE=1/4 : with extra computers, fly only this PC's part of the stage and choose nothing yet
  case "$S" in 2B|3A[1-4]|3P|3AR|4) ;; *) echo "Stage $S is not shared."; exit 1;; esac
  if [ "$S" = 3AR ]; then L="3 3T"; else L="$S"; fi
  for s in $L; do fly scripts/run_case.py --stage "$s" --computer PC --share "$SHARE" --threads "$T" --jobs 1 --mesh-jobs 1 || echo "!! Some runs did not finish normally. They are listed above."; done; exit 0
fi
case "$S" in
  0) rm -f results/stage0_checks.csv; python scripts/mesh_error.py; python scripts/friction.py; python scripts/engine_table.py; fly scripts/su2_example.py "$T"; sh scripts/mission/first_test.sh
     printf 'check,value,result\nall Stage 0 tests finished without a failure,%s,PASS\n' "$(date '+%Y-%m-%d %H:%M')" > results/stage0_checks.csv;;      # only reached if every test above passed
  0B) fly scripts/run_case.py 1_ONERA_M0.84_A+3.06_coarse --threads "$T"; fly scripts/run_case.py --stage P --threads "$T"; fly scripts/verify_setup.py --pc;;
  1) steps 1 tutorial coarse medium semifine fine;;
  2) steps 2 coarse between medium;;
  2B|2BX) cfd "$S";;
  3) for n in 1 2 3 4; do cfd "3A$n"; python scripts/pick_wing.py "shape$n"; done; cfd 3P; python scripts/pick_wing.py mount; cfd 3; cfd 3T; python scripts/pick_wing.py final;;
  3A[1-4]) cfd "$S"; python scripts/pick_wing.py "shape${S#3A}";;                    # one step of Stage 3 at a time, when extra computers share the runs
  3P) cfd 3P; python scripts/pick_wing.py mount;;
  3AR) cfd 3; cfd 3T; python scripts/pick_wing.py final;;
  4) cfd 4; python scripts/control_design.py; python scripts/control.py; python scripts/aero_tables.py; python scripts/repeat_check.py;;
  5) cfd 5;;
  6) python scripts/engine_table.py; sh scripts/mission/box.sh fly.py results/mission; python scripts/check_mission.py results/mission;;
  7) python scripts/measured_errors.py; sh scripts/mission/box.sh fly.py results/mission --sensitivity > results/sensitivity.log 2>&1; python scripts/uncertainty.py results/mission;;
  *) echo "unknown stage $S"; exit 1;;
esac
