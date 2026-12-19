#!/bin/sh
# Runs a mission script inside the offline RCAIDE container: sh scripts/mission/box.sh engine_table.py results/engine
# The study folder is read-only inside the box; only the output folder can be written.
set -e
DOCKER="${DOCKER:-docker}"; HERE="$(cd "$(dirname "$0")/../.." && (pwd -W 2>/dev/null || pwd))"; SCRIPT="$1"; OUT="$2"; shift 2
mkdir -p "$OUT"; OUTABS="$(cd "$OUT" && (pwd -W 2>/dev/null || pwd))"
MSYS_NO_PATHCONV=1 "$DOCKER" run --rm --network none --read-only --cap-drop ALL --tmpfs /tmp --user "${BOX_USER:-$(id -u):$(id -g)}" -e HOME=/tmp \
  -v "$HERE:/study:ro" -v "$OUTABS:/out" school-rcaide:2.5.1 python "/study/scripts/mission/$SCRIPT" /study /out "$@"
