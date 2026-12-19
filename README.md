# Oblique-wing C608: fuel-use study (school research project)

Tests whether an oblique wing makes NASA's C608 (the X-59 design) burn measurably less fuel on an 800-mile flight with 200 kg of cargo. Everything is computer simulation: Gmsh makes the meshes, SU2 calculates the airflow, and RCAIDE flies the mission.

**Status:** the method is written and partly tested on a personal computer. **There are no results yet.** The real runs will be done on AWS, starting with a verification stage.

## Start here
| File | What it is |
|---|---|
| [docs/12_Full_Procedure.md](docs/12_Full_Procedure.md) | **The procedure**, ready to paste, with the full run matrix and sources ([web page](docs/print/Full_Procedure.html), [PDF](docs/print/Full_Procedure.pdf)) |
| [docs/16_Your_Decisions.md](docs/16_Your_Decisions.md) | Choices that are still open |
| [docs/18_Evidence.md](docs/18_Evidence.md) | Page, paragraph and quote behind each cited number |
| [docs/07_Materials_List.md](docs/07_Materials_List.md) | **Materials**, ready to paste ([web page](docs/print/Materials.html)) |
| [docs/17_Detailed_Method.md](docs/17_Detailed_Method.md) | Detailed explanations behind the procedure |
| [docs/14_Change_Log.md](docs/14_Change_Log.md) | **Change log:** every change with its date, time, reason and the results it affects, mistakes included |
| [docs/13_Before_You_Start.md](docs/13_Before_You_Start.md) | What works, what does not, and decisions still open |
| [docs/15_Preliminary_Tests.md](docs/15_Preliminary_Tests.md) | Tests on the personal computer. They are not results |
| [aws/README.md](aws/README.md) | How to run it on AWS, what to rent, what error messages mean |
| [docs/08_Security_and_Liability_Rules.md](docs/08_Security_and_Liability_Rules.md) | What must not be done (downloads, file types, no editing of software) |
| [docs/downloads_log.csv](docs/downloads_log.csv) | Every download: address, date, fingerprint, license |
| [runs/planned/experiment_matrix.csv](runs/planned/experiment_matrix.csv) | All 264 planned flow runs |

## Folders
```
aws/         scripts to run the study on AWS
config/      every setting that can be changed, in plain text
docs/        documents
geometry/    NASA's C608 shape file
meshes/      size and quality report of each mesh
results/     real results from AWS (empty until then)
results_pc/  tests from the personal computer, not results; superseded/ holds wrong ones, with the reason
runs/        run lists
scripts/     the project's own programs
validation/  published data used for checks
```

## Background and older documents
[Data flow](docs/02_Data_Flow.md), [meshing explained](docs/03_Meshing_Explained.md), [F-8 wind-tunnel data](docs/09_Calibration_F8_OWRA.md), [RCAIDE review](docs/11_RCAIDE_Review.md), [engine options](docs/04_Engine_Model_Options.md), [angles of attack](docs/06_AoA_Strategy.md).
Documents 01, 05, 07 and 10 and the two older PDFs (Project Brief, Project Guide) describe **earlier plans**. Where they differ from document 12, document 12 is right.

## Setup on a new PC
```powershell
powershell -ExecutionPolicy Bypass -File setup\setup_windows.ps1
python setup\check_install.py
```
SU2's OpenMP build runs on one PC without MPI:
```powershell
tools\SU2-omp\bin\SU2_CFD.exe -t 8 your_case.cfg
```
