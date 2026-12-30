#!/bin/sh
# Flies one computer's share of the low-resolution runs, on an extra (borrowed) Linux computer:   sh extra/run_stage.sh lab1 3AR 2/4
#   lab1 = this computer's name (small letters and digits)    3AR = the stage    2/4 = this is the 2nd of 4 computers
# First:  sh aws/setup.sh   and then   sh extra/run_stage.sh lab1 0B    (the setup check; no share).
# Everything runs in the same sealed box as on AWS. Every comparison and every decision happens on the PC. Finished runs are skipped, so it is safe to repeat.
# Settings (optional):  THREADS = processor threads per run (default 8)
set -eu
cd "$(dirname "$0")/.."; N="${1:?give this computer a name, for example lab1}"; S="${2:?give a stage: 0B 2B 3A1 3A2 3A3 3A4 3P 3AR 4}"; T="${THREADS:-8}"; mkdir -p results
case "$N" in pc|aws|both|*[!a-z0-9]*) echo "Use another name: small letters and digits, not pc, aws or both."; exit 1;; esac
box() { sh aws/box.sh "$@"; }
case "$S" in
  0B) box python scripts/run_case.py 1_ONERA_M0.84_A+3.06_coarse --threads "$T"; box python scripts/run_case.py --stage P --threads "$T" || true; box python scripts/verify_setup.py --name "$N";;
  2B|3A[1-4]|3P|3AR|4) K="${3:?give the share, for example 2/4: the 2nd of 4 computers}"
     if [ "$S" = 3AR ]; then L="3 3T"; else L="$S"; fi; case "$S" in 2B|4) N0=--no-build;; *) N0="";; esac      # Stages 2B and 4 fly on meshes copied from the PC. In Stage 3 a wing stays whole on one computer, which builds its mesh
     for s in $L; do box python scripts/run_case.py --stage "$s" --computer PC --share "$K" --threads "$T" --jobs 1 --mesh-jobs 1 $N0 || echo "!! Some runs did not finish normally. They are listed above."; done;;
  *) echo "Stage $S does not run here."; exit 1;;
esac
box python scripts/pack_results.py "$N"; echo "Copy from_$N.tgz to the PC's project folder. On the PC:   tar -xzf from_$N.tgz"
