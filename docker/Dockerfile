# Readable recipe for the RCAIDE box. Everything in it is named here or in the lock file.

# Official Python image, pinned by fingerprint so it can never silently change.
FROM python@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7

# Official Linux packages from PyPI. Each must match the SHA-256 in the lock file or the build stops.
COPY tools/downloads/rcaide_linux /wheels
COPY setup/rcaide_linux.requirements.txt /rcaide_linux.requirements.txt
RUN pip install --no-index --find-links /wheels --require-hashes --no-cache-dir -r /rcaide_linux.requirements.txt && rm -rf /wheels

# Run as an ordinary user, not administrator.
RUN useradd --create-home student
USER student
ENV MPLBACKEND=Agg MPLCONFIGDIR=/tmp/mpl NUMBA_CACHE_DIR=/tmp/numba PYTHONDONTWRITEBYTECODE=1
WORKDIR /study
