#!/bin/sh
# Run once on a new PC, in Git Bash, from the project folder:   sh pc/setup.sh
# Needs Windows 11, Python 3.13 (python.org), Git for Windows (git-scm.com) and Docker Desktop (docker.com), installed by you and running. Uses no passwords.
# Every download comes from its official address and must match its fingerprint, or the setup stops.
set -eu
cd "$(dirname "$0")/.."; mkdir -p tools/downloads/rcaide_linux results
python -c "import sys; sys.exit(sys.version_info[:2] != (3, 13))" || { echo "Python 3.13 is needed. 'python --version' says: $(python --version 2>&1)"; exit 1; }
docker info >/dev/null 2>&1 || { echo "Start Docker Desktop, wait until it says it is running, then run this again."; exit 1; }
python -m pip install --only-binary :all: --require-hashes -r pc/requirements.txt
GB=$(( $(docker info --format '{{.MemTotal}}') / 1000000000 )); [ "$GB" -ge 23 ] || { echo "Docker may use only $GB GB of memory. The flow runs need 24 GB. Set it as step 4 of the procedure says, then run this again."; exit 1; }
docker build -f aws/Dockerfile -t school-su2:8.6.0 .      # SU2 8.6.0 and Gmsh 4.15.2, the same sealed Linux box as on AWS. It checks SU2's fingerprint
python scripts/get_files.py geometry/ validation/onera_m6/su2_tutorial_euler/ tools/downloads/rcaide_tutorial_tree/
# RCAIDE runs in a sealed Linux box, so its packages are the Linux ones
MSYS_NO_PATHCONV=1 docker run --rm -v "$(pwd -W 2>/dev/null || pwd):/study" -w /study python@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7 pip download --no-deps --only-binary :all: --require-hashes -r setup/rcaide_linux.requirements.txt -d tools/downloads/rcaide_linux
docker build -f docker/Dockerfile -t school-rcaide:2.5.1 .
python scripts/c608_geometry.py                      # removes the wing to make the body for the oblique aircraft
python scripts/experiment_matrix.py
{ date; uname -srm; python --version; docker --version; git --version; git rev-parse HEAD; python -m pip list --format=freeze | grep -iE "^(gmsh|numpy|scipy|pillow|matplotlib|pandas)="; docker image inspect --format "school-su2:8.6.0 {{.Id}}" school-su2:8.6.0; } > results/versions_pc.txt; cat results/versions_pc.txt
echo "READY"
