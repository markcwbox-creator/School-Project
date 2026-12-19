# Materials

## Computers

All results will come from one rented Amazon Web Services (AWS) computer, type c7i.16xlarge or c7a.16xlarge, with 64 virtual processors, 128 GB of memory and a 200 GB disk (https://aws.amazon.com/ec2/instance-types/c7i/). It will run Amazon Linux 2023 (https://aws.amazon.com/linux/amazon-linux-2023/). A personal computer with an 8-core Intel i9-10885H processor, 32 GB of memory and Windows 11 was used only to write and test the scripts. No reported result will come from it.

## Software

All outside software is free, open source, and used exactly as released. Docker keeps every program version the same on every computer (https://docs.docker.com/engine/install/). On AWS, Docker, Git and tmux are installed from Amazon's own package repository, so their versions are set by Amazon. The setup script records them in `results/versions.txt`. Git stores every version of the project with its date (https://git-scm.com/downloads), and tmux keeps long runs going if the connection drops.

Gmsh 4.15.2 builds the aircraft shapes and divides the air around them into small cells, called a mesh (Geuzaine & Remacle, 2009). It is downloaded from https://pypi.org/project/gmsh/4.15.2/ under the GPL-2.0-or-later license. SU2 8.6.0, OpenMP version for Linux, calculates how air flows through the mesh (Economon et al., 2016). It is downloaded from https://github.com/su2code/SU2/releases/tag/v8.6.0 as the file `SU2_v8.6.0_linux64-omp.zip`, under the LGPL-2.1 license. RCAIDE-LEADS 2.5.1 flies the 800-mile mission and adds up the fuel (Clarke et al., 2026). It is downloaded from https://pypi.org/project/RCAIDE-LEADS/2.5.1/ under the AGPL-3.0 license.

Python 3.13.18 runs the project's scripts. It comes from the official Python image at https://hub.docker.com/_/python, fixed to one exact copy by its digital fingerprint. The flow simulations use NumPy 2.5.1 (https://pypi.org/project/numpy/2.5.1/), SciPy 1.18.0 (https://pypi.org/project/scipy/1.18.0/) and Pillow 12.2.0 (https://pypi.org/project/pillow/12.2.0/). The mission calculations use NumPy 2.5.5 (https://pypi.org/project/numpy/2.5.5/), SciPy 1.18.1 (https://pypi.org/project/scipy/1.18.1/) and pandas 3.1.2 (https://pypi.org/project/pandas/3.1.2/). Graphs are drawn with Matplotlib 3.11.2 (https://pypi.org/project/matplotlib/3.11.2/). RCAIDE also needs smaller supporting packages from the same site. All of them are listed with exact versions and fingerprints in `setup/rcaide_linux.requirements.txt`.

The project's own scripts connect these programs. They were written for this study with the help of Claude, an AI assistant, and are plain text that anyone can read at https://github.com/markcwbox-creator/School-Project. The file `scripts/README.md` there says what each one does.

## Data

The original aircraft is NASA's C608 shape file, `c608_boomworkshop_v5_whole.stp`, from the Third AIAA Sonic Boom Prediction Workshop (Park & Carter, 2021). It is downloaded from https://lbpw-ftp.larc.nasa.gov/sbpw3/c608/geometry/c608_boomworkshop_v5_whole.stp. The same file, with its wing removed, is the body of the oblique-wing version.

Two sets of wind-tunnel data are used to test the simulation. The first is the ONERA M6 wing (Schmitt & Charpin, 1979). Its shape and measured pressures come from NASA Glenn Research Center (https://www.grc.nasa.gov/www/wind/valid/m6wing/foilmod.txt and https://www.grc.nasa.gov/www/wind/valid/m6wing/ONERAb114.tec). Its ready-made mesh and settings come from SU2's official tutorials (https://github.com/su2code/Tutorials/tree/d14f19f417fe9dd410c9f5322e440ca984adc1a0/compressible_flow/Inviscid_ONERAM6). The second is NASA's F-8 oblique-wing model (Kennelly et al., 1999), from https://ntrs.nasa.gov/citations/20050243387. This report also gives the outline, airfoils and twist of the oblique wing used in this study.

The engine table is built from NASA's published data for a 55-tonne supersonic concept aircraft (Berton et al., 2020), from https://ntrs.nasa.gov/citations/20200000513, and NASA gas properties (McBride et al., 2002). It is checked against an engine table from the Massachusetts Institute of Technology, under the MIT license (https://github.com/MIT-LAE/pyna/tree/7afcfd44eae98e26300ba32daa52bc779dc319be). The starting weight comes from Lockheed Martin's X-59 product card (https://www.lockheedmartin.com/content/dam/lockheed-martin/aero/documents/quietSuperSonic/P22-01661%20Product%20Card%20X-59.pdf). The automatic control script is tested with NASA's equations for the F-8 oblique-wing aircraft (Alag et al., 1986), from https://ntrs.nasa.gov/citations/19860020395. The control limits come from a published survey of handling standards (Peahl et al., 1986), from https://ntrs.nasa.gov/citations/19860021266, and from SAE standard AS94900.

## Download safety

Software and shape files come only from the official addresses above. The file `docs/downloads_log.csv` lists the address, date and digital fingerprint (SHA-256) of the downloaded data files. The setup script compares each simulation program, Python package and large data file with its recorded fingerprint, and stops if one does not match.
