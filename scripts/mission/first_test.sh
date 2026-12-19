#!/bin/sh
# Stage 0: RCAIDE's own Concorde example and this study's 11 checks, in the offline box.   sh scripts/mission/first_test.sh
set -eu
DOCKER="${DOCKER:-docker}"; cd "$(dirname "$0")/../.."; HERE="$(pwd -W 2>/dev/null || pwd)"; OUT=results/first_test; mkdir -p "$OUT"
MSYS_NO_PATHCONV=1 "$DOCKER" run --rm --network none --read-only --cap-drop ALL --tmpfs /tmp --user "${BOX_USER:-$(id -u):$(id -g)}" -e HOME=/tmp \
  -v "$HERE:/study:ro" -v "$HERE/tools/downloads/rcaide_tutorial_tree/Tutorials:/tutorials:ro" -v "$HERE/$OUT:/out" school-rcaide:2.5.1 sh /study/scripts/rcaide_su2/run_in_container.sh
tail -n 1 "$OUT/A_tutorial_log.txt"; cat "$OUT/summary.csv"
[ "$(grep -c ',PASS,' "$OUT/summary.csv")" -eq 11 ] && grep -q "exit code 0" "$OUT/A_tutorial_log.txt" && echo "RCAIDE TEST: PASS" || { echo "RCAIDE TEST: FAIL"; exit 1; }
