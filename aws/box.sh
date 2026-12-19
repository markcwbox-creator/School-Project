#!/bin/sh
# Runs one command inside the flow-simulation box. No internet inside. It can write only to this project folder.
cd "$(dirname "$0")/.."; HERE="$(pwd -W 2>/dev/null || pwd)"
MSYS_NO_PATHCONV=1 exec "${DOCKER:-docker}" run --rm --network none --cap-drop ALL --security-opt no-new-privileges --user "${BOX_USER:-$(id -u):$(id -g)}" -e HOME=/tmp -e OVERRIDE -v "$HERE:/study" school-su2:8.6.0 "$@"
