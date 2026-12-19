> **Superseded 2026-12-18 by the Materials section of [12_Full_Procedure.md](12_Full_Procedure.md).** Kept for its history.

# Materials list: all software and data used

This is the standing materials list for the report. Every tool is used **unmodified**, as officially released (project rule: no patching of downloaded software). Versions are the exact ones installed on the study PC, checked with `python setup/check_install.py` on 2026-12-16.

**Status key:**
- **Core:** produces study results.
- **Support:** used to view, check or document results.
- **Pending:** its role depends on an open question.

## 1. Computer

| Item | Value |
|---|---|
| Operating system | Windows 11 Pro (build 26300), 64-bit |
| Computer | One desktop PC; no cloud computing so far (Q11 is open) |

## 2. Software

| # | Software | Version | Role in study | Status | Licence | Download |
|---|---|---|---|---|---|---|
| 1 | Python | 3.13.13 | Runs the project scripts (meshing, run matrix, atmosphere, curve fits, checks) | Core | PSF | https://www.python.org/downloads/windows/ |
| 2 | Python (second install) | 3.7.9 | Was for SUAVE | **Not used** (superseded by RCAIDE, see doc 11) | PSF | https://www.python.org/downloads/release/python-379/ |
| 3 | OpenVSP (with VSPAERO) | 3.50.4 | Low-cost aerodynamic screening (VSPAERO vortex-lattice) | Core | NASA Open Source Agreement 1.3 | https://openvsp.org/download.php |
| 4 | SU2 (OpenMP build, `SU2_CFD.exe`) | 8.6.0 | CFD: Euler and RANS flow solutions | Core | LGPL-2.1 | https://github.com/su2code/SU2/releases/tag/v8.6.0 (file `SU2_v8.6.0_win64-omp.zip`) |
| 5 | Gmsh (Python package) | 4.15.2 | Turns the C608 STEP file into SU2 meshes at 3 refinement levels | Core | GPL-2.0-or-later | https://gmsh.info/ · https://pypi.org/project/gmsh/4.15.2/ |
| 6 | SUAVE | 2.5.2 (latest release, 17 Mar 2022) | Was the mission tool | **Not used** (superseded by RCAIDE, see doc 11) | LGPL-2.1 | https://github.com/suavecode/SUAVE/releases/tag/2.5.2 |
| 6b | RCAIDE-LEADS | 2.5.1 (16 Dec 2026, pure Python; wheel SHA-256 59ae3543…f3e9) | Mission, atmosphere, engine and fuel-burn calculation; lift and drag come from the SU2 table | Core, runs in Docker; native Windows blocked (doc 11 §6, §8) | AGPL-3.0 | https://pypi.org/project/RCAIDE-LEADS/2.5.1/ |
| 6c | Docker Desktop | 4.69.0 (engine 29.4.0) | Runs RCAIDE in a sealed Linux container, offline | Core | Docker Subscription Service Agreement (Docker Desktop itself is not open source) | https://www.docker.com/products/docker-desktop/ |
| 6d | Python Docker image (`python:3.13-slim`) | 3.13.18, pinned by fingerprint `168d3a5d…` | Base of the RCAIDE container | Core | PSF (plus Debian package licences) | https://hub.docker.com/_/python |
| 6e | RCAIDE's 60 supporting packages | Pinned in `setup/rcaide_linux.requirements.txt` | Needed for RCAIDE to start | Core | Listed in `setup/rcaide_linux.lock.csv` | Each link is in `docs/downloads_log.csv` |
| 7 | scikit-learn (for SUAVE) | 0.19.2 | Curve fit inside SUAVE's supersonic SU2 analysis (needs the `GaussianProcess` class, removed in 0.20) | **Not used** (blocked by Smart App Control; superseded) | BSD-3-Clause | https://pypi.org/project/scikit-learn/0.19.2/ |
| 8 | pyKriging (for SUAVE) | 0.2.0 | Imported by SUAVE's supersonic SU2 analysis | **Not used** (superseded) | MIT | https://pypi.org/project/pyKriging/0.2.0/ |
| 9 | NumPy | 2.5.1 | Arrays and maths for the project scripts | Core | BSD-3-Clause | https://pypi.org/project/numpy/ |
| 10 | SciPy | 1.18.0 | Interpolation and statistics | Core | BSD-3-Clause | https://pypi.org/project/scipy/ |
| 11 | pandas | 3.1.2 | Run matrix and results tables | Core | BSD-3-Clause | https://pypi.org/project/pandas/ |
| 12 | Matplotlib | 3.11.2 | Graphs (polars, violin plots) | Support | Matplotlib (PSF-based) | https://pypi.org/project/matplotlib/ |
| 13 | scikit-learn (project scripts) | 1.9.1 | General statistics utilities in Python 3.13 | Support | BSD-3-Clause | https://pypi.org/project/scikit-learn/ |
| 14 | pyCycle | 4.4.0 | Engine (turbofan) performance deck, no afterburner | Pending (Q7; RCAIDE's own turbofan/turbojet model is the alternative) | Apache-2.0 | https://github.com/OpenMDAO/pyCycle |
| 15 | OpenMDAO | 3.45.2 | Framework that pyCycle runs on | Pending (Q7) | Apache-2.0 | https://openmdao.org/ |
| 16 | JSBSim (Python package) | 1.3.3 | Optional flight-simulation cross-check of the mission | Pending (likely dropped now that RCAIDE flies the mission) | LGPL-2.1 | https://github.com/JSBSim-Team/jsbsim |
| 17 | ParaView | latest 6.x (not installed yet) | Viewing SU2 flow results | Support | BSD-3-Clause | https://www.paraview.org/download/ |
| 18 | Microsoft MPI | 10.x | Only for the SU2 MPI build (not needed by the OpenMP build in use) | Support, optional | MIT | https://learn.microsoft.com/en-us/message-passing-interface/microsoft-mpi |
| 19 | Git | 2.54.0 | Version control; the project is stored on GitHub | Support | GPL-2.0 | https://git-scm.com/downloads |
| 20 | pypdf | 6.10.2 | Joining the printable guide and the attached papers into one PDF | Support | BSD-3-Clause | https://pypi.org/project/pypdf/ |
| 21 | Microsoft Edge (headless print) | built into Windows | Converts the guide's HTML to PDF | Support | Proprietary (free) | Preinstalled |

## 3. Why there is a second, older Python

- **The bug is in the official release.** The latest official SUAVE (2.5.2) calls `sklearn.gaussian_process.GaussianProcess` in its supersonic SU2 analysis (`SU2_inviscid_Super.py`, lines 264–272). scikit-learn removed that class in version 0.20 (2018). This was checked against both official branches on GitHub, `master` and `develop`, on 2026-12-16, and the study copy matches them exactly.
- **The fix is the environment, not the code.** Rather than editing SUAVE, the study runs it unmodified with the last scikit-learn that still has the class (0.19.2).
- **Python 3.7 is needed.** scikit-learn 0.19.2 only publishes Windows builds up to Python 3.7, and SUAVE needs Python 3.6 or newer. 3.7.9 is the last Python 3.7 with an official Windows installer.

**Security check** (OSV.dev vulnerability database, queried 2026-12-16): scikit-learn 0.19.2 has three published advisories. Two are formally disputed, and none affects how this study uses it:

| Advisory | What it is | Applies here? |
|---|---|---|
| CVE-2020-13092 (disputed) | Loading an untrusted saved model with `joblib.load` can run code | No: the study never loads model files from anyone else |
| CVE-2020-28975 (disputed) | A crafted saved SVM model can crash the program | No: no SVM models are used or loaded |
| CVE-2024-5206 | The text-processing tool `TfidfVectorizer` stores extra training words | No: no text processing and no sensitive data |

Python 3.7 itself stopped getting security fixes in June 2023. The risk is limited because:
- the 3.7 environment is used only offline;
- it only reads this project's own SU2 result files;
- it is installed separately, so it does not replace Python 3.13.

## 4. Data

| Item | Version / date | Role | Source |
|---|---|---|---|
| C608 geometry (whole aircraft) | `c608_boomworkshop_v5_whole.stp`, 2 Aug 2019 | The single baseline geometry for meshing and all measured dimensions | https://lbpw-ftp.larc.nasa.gov/sbpw3/c608/geometry/ |
| C608 cruise conditions | 3rd AIAA Sonic Boom Prediction Workshop | Mach 1.4, 53,200 ft, US Std. Atmosphere 1976, half-model reference area 37.16 m² | https://lbpw.larc.nasa.gov/sbpw3/c608 |
| F-8 OWRA oblique-wing wind-tunnel reports | NASA TM-1999-209579, TM-102230, TM X-62,273 | Calibration against measured oblique-wing forces (see 09_Calibration_F8_OWRA.md) | https://ntrs.nasa.gov/citations/20050243387 · https://ntrs.nasa.gov/citations/19920022969 · https://ntrs.nasa.gov/citations/19730024241 |
| ONERA M6 wing mesh | SU2 tutorial | SU2 validation case | https://github.com/su2code/Tutorials |
| Atmosphere | U.S. Standard Atmosphere 1976 | Air properties at each altitude | NOAA/NASA/USAF (1976) |

Every downloaded file is logged with its URL, date and SHA-256 checksum in `docs/downloads_log.csv`. The rules for downloads and file handling are in [08_Security_and_Liability_Rules.md](08_Security_and_Liability_Rules.md).

## 5. Software references (APA)

- Economon, T. D., Palacios, F., Copeland, S. R., Lukaczyk, T. W., & Alonso, J. J. (2016). SU2: An open-source suite for multiphysics simulation and design. *AIAA Journal, 54*(3), 828–846. https://doi.org/10.2514/1.J053813
- Geuzaine, C., & Remacle, J.-F. (2009). Gmsh: A 3-D finite element mesh generator with built-in pre- and post-processing facilities. *International Journal for Numerical Methods in Engineering, 79*(11), 1309–1331. https://doi.org/10.1002/nme.2579
- Clarke, M. A., Guidotti, M., Shekar, S. S., Molloy, A., Boggan, C., & Guerrero, Y. N. (2026). RCAIDE: A multidisciplinary analysis toolbox for aircraft design and flight simulation. *Aerospace Science and Technology, 177*, 112328. https://doi.org/10.1016/j.ast.2026.112328
- Lukaczyk, T. W., Wendorff, A. D., Colonno, M., Economon, T. D., Alonso, J. J., Orra, T. H., & Ilario, C. (2015). SUAVE: An open-source environment for multi-fidelity conceptual vehicle design. *16th AIAA/ISSMO Multidisciplinary Analysis and Optimization Conference* (AIAA 2015-3087). https://doi.org/10.2514/6.2015-3087
- Pedregosa, F., Varoquaux, G., Gramfort, A., Michel, V., Thirion, B., Grisel, O., … Duchesnay, É. (2011). Scikit-learn: Machine learning in Python. *Journal of Machine Learning Research, 12*, 2825–2830.
- McDonald, R. A., & Gloudemans, J. R. (2022). Open Vehicle Sketch Pad: An open source parametric geometry and analysis tool for conceptual aircraft design. *AIAA SciTech 2022 Forum* (AIAA 2022-0004). https://doi.org/10.2514/6.2022-0004
- Hendricks, E. S., & Gray, J. S. (2019). pyCycle: A tool for efficient optimization of gas turbine engine cycles. *Aerospace, 6*(8), 87. https://doi.org/10.3390/aerospace6080087 (only if pyCycle is kept, Q7)
- Gray, J. S., Hwang, J. T., Martins, J. R. R. A., Moore, K. T., & Naylor, B. A. (2019). OpenMDAO: An open-source framework for multidisciplinary design, analysis, and optimization. *Structural and Multidisciplinary Optimization, 59*, 1075–1104. https://doi.org/10.1007/s00158-019-02211-z (only if pyCycle is kept, Q7)

Method papers (Karpuk et al., 2020; Zhang et al., 2018) are listed in the Project Guide, Part 14.
