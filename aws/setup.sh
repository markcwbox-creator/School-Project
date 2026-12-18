#!/bin/sh
# Run once on a new AWS machine, from the project folder. Needs docker, curl and python3. Uses no passwords or AWS keys.
set -eu
cd "$(dirname "$0")/.."
command -v docker >/dev/null || { echo "Install Docker first (see aws/README.md)"; exit 1; }
F=geometry/c608_boomworkshop_v5_whole.stp
[ -f "$F" ] || curl -fL --retry 5 -o "$F" https://lbpw-ftp.larc.nasa.gov/sbpw3/c608/geometry/c608_boomworkshop_v5_whole.stp
echo "6c7eaed9321a60b59c134c29be76824910038a2fc8dd2b629d77831faf084202  $F" | sha256sum -c -
docker build -f aws/Dockerfile -t school-su2:8.6.0 .
mkdir -p tools/downloads/rcaide_linux
docker run --rm --user "$(id -u):$(id -g)" -e HOME=/tmp -v "$PWD:/study" school-su2:8.6.0 pip download --no-deps --only-binary :all: --require-hashes -r setup/rcaide_linux.requirements.txt -d tools/downloads/rcaide_linux
docker build -f docker/Dockerfile -t school-rcaide:2.5.1 .
sh aws/box.sh python scripts/c608_geometry.py        # removes the wing to make the body for the oblique aircraft
sh aws/box.sh python scripts/friction.py
echo "READY"
