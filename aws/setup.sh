#!/bin/sh
# Run once on a new AWS machine, from the project folder. Needs docker, curl and python3. Uses no passwords or AWS keys.
set -eu
cd "$(dirname "$0")/.."
command -v docker >/dev/null || { echo "Install Docker first (see aws/README.md)"; exit 1; }
docker buildx version >/dev/null 2>&1 || { echo "Docker is missing its 'buildx' part, which checks the fingerprints. Install it from Amazon's packages or docs.docker.com/build, then run this again."; exit 1; }
mkdir -p results; { date; . /etc/os-release; echo "$PRETTY_NAME"; uname -srm; nproc; docker --version; docker buildx version; git --version; git rev-parse HEAD; } > results/versions.txt; cat results/versions.txt      # the exact versions on this machine, for the Materials section
docker build -f aws/Dockerfile -t school-su2:8.6.0 .
docker run --rm --user "$(id -u):$(id -g)" -e HOME=/tmp -v "$PWD:/study" school-su2:8.6.0 python scripts/get_files.py geometry/ validation/onera_m6/su2_tutorial_euler/ tools/downloads/rcaide_tutorial_tree/      # checks every fingerprint
mkdir -p tools/downloads/rcaide_linux
docker run --rm --user "$(id -u):$(id -g)" -e HOME=/tmp -v "$PWD:/study" school-su2:8.6.0 pip download --no-deps --only-binary :all: --require-hashes -r setup/rcaide_linux.requirements.txt -d tools/downloads/rcaide_linux
docker build -f docker/Dockerfile -t school-rcaide:2.5.1 .
sh aws/box.sh python scripts/c608_geometry.py        # removes the wing to make the body for the oblique aircraft
sh aws/box.sh python scripts/friction.py
echo "READY"
