# The flow-simulation box for the PC, AWS and the extra computers: SU2 8.6.0, Gmsh 4.15.2 and the project's own scripts.
# Every download is from its official site and must match the fingerprint below, or the build stops.

# Official Python image, pinned by fingerprint (the same one as docker/Dockerfile)
FROM python@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7

# Debian's own display libraries. Gmsh will not start without them, even though no window is opened.
RUN apt-get update && apt-get install -y --no-install-recommends libglu1-mesa libgl1 libxrender1 libxcursor1 libxft2 libxinerama1 libxi6 libgomp1 unzip && rm -rf /var/lib/apt/lists/*

# SU2 8.6.0, official Linux release (LGPL-2.1)
ADD --checksum=sha256:b306dcb7e76caec54e376542916aae14a32abd6c2f6fa8b871ec10ffe80b41ac https://github.com/su2code/SU2/releases/download/v8.6.0/SU2_v8.6.0_linux64-omp.zip /tmp/su2.zip
RUN mkdir -p /opt/su2 && unzip -q /tmp/su2.zip -d /opt/su2 && rm /tmp/su2.zip && chmod -R a+rX /opt/su2 && chmod a+x /opt/su2/bin/*

# Official PyPI packages
COPY aws/requirements.txt /requirements.txt
RUN pip install --no-cache-dir --only-binary :all: --require-hashes -r /requirements.txt

RUN useradd --create-home --uid 1000 student
USER student
ENV PYTHONDONTWRITEBYTECODE=1 SU2_CFD=/opt/su2/bin/SU2_CFD
WORKDIR /study
