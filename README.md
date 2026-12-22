# Oblique-wing C608: fuel-use study (school research project)

Tests whether an oblique wing makes NASA's C608 (the X-59 design) burn measurably less fuel on an 800-mile flight with 200 kg of cargo. Everything is computer simulation: Gmsh makes the meshes, SU2 calculates the airflow, and RCAIDE flies the mission.

**Status:** the method is written and partly tested on a personal computer. **There are no results yet.** The low-resolution runs will be done on the PC. A few high-resolution runs on AWS check them.

## Start here
| File | What it is |
|---|---|
| [docs/12_Full_Procedure.md](docs/12_Full_Procedure.md) | **The procedure**, ready to paste, with the full run matrix and sources ([web page](docs/print/Full_Procedure.html), [PDF](docs/print/Full_Procedure.pdf)) |
| [docs/17_Reasons_Behind_the_Procedure.md](docs/17_Reasons_Behind_the_Procedure.md) | Reasons and explanations taken out of the procedure, for the paper |
| [docs/16_Your_Decisions.md](docs/16_Your_Decisions.md) | Choices that are still open |
| [docs/18_Evidence.md](docs/18_Evidence.md) | Page, paragraph and quote behind each cited number |
| [docs/07_Materials_List.md](docs/07_Materials_List.md) | **Materials**, ready to paste ([web page](docs/print/Materials.html)) |
| [docs/14_Change_Log.md](docs/14_Change_Log.md) | **Change log:** every change with its date, time, reason and the results it affects, mistakes included |
| [docs/13_Before_You_Start.md](docs/13_Before_You_Start.md) | What works, what does not, and decisions still open |
| [docs/15_Preliminary_Tests.md](docs/15_Preliminary_Tests.md) | Tests on the personal computer. They are not results |
| [aws/README.md](aws/README.md) | How to run the high-resolution part on AWS, what to rent, what error messages mean |
| [docs/08_Security_and_Liability_Rules.md](docs/08_Security_and_Liability_Rules.md) | What must not be done (downloads, file types, no editing of software) |
| [docs/downloads_log.csv](docs/downloads_log.csv) | Every download: address, date, fingerprint, license |
| [runs/planned/experiment_matrix.csv](runs/planned/experiment_matrix.csv) | All 488 planned flow runs (447 PC, 41 AWS) |

## Folders
```
pc/          scripts to set up and run the PC part
aws/         scripts to set up and run the AWS part
config/      every setting that can be changed, in plain text
docs/        documents
geometry/    NASA's C608 shape file
meshes/      size and quality report of each mesh
results/     real results (empty until then)
results_pc/  tests from the personal computer, not results; superseded/ holds wrong ones, with the reason
runs/        run lists
scripts/     the project's own programs
validation/  published data used for checks
```

## Background and older documents
[Data flow](docs/02_Data_Flow.md), [meshing explained](docs/03_Meshing_Explained.md), [F-8 wind-tunnel data](docs/09_Calibration_F8_OWRA.md), [RCAIDE review](docs/11_RCAIDE_Review.md), [engine options](docs/04_Engine_Model_Options.md), [angles of attack](docs/06_AoA_Strategy.md).
Documents 01, 05, 07 and 10 and the two older PDFs (Project Brief, Project Guide) describe **earlier plans**. Where they differ from document 12, document 12 is right.

## Setup on a new PC
Install Python 3.13, Git for Windows and Docker Desktop, start Docker Desktop, and type in Git Bash:
```
git clone https://github.com/markcwbox-creator/School-Project.git && cd School-Project
sh pc/setup.sh
sh pc/run_stage.sh 0
```
The procedure explains every step after that.
