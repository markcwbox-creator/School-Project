# What feeds into what

This file maps every input, tool and output in the project. Each box is a file or a program. Arrows show where a file goes next.
Status tags: **CONFIRMED** = from your research doc. **PROPOSED** = my suggestion, waiting for your OK. **OPEN** = blocked on a question in [05_Open_Questions.md](05_Open_Questions.md).

## 1. The whole pipeline on one page

```mermaid
flowchart TD
  subgraph IN["Inputs (downloaded / chosen)"]
    A1["C608 geometry<br/>(workshop STEP or .vsp3) - OPEN Q1"]
    A2["ONERA M6 mesh + experimental Cp<br/>(SU2 tutorial / AGARD AR-138)"]
    A3["Oblique wing-body geometry + wind-tunnel data<br/>(NASA TM X-62,256)"]
    A4["config/study.json<br/>(every chosen number)"]
    A5["Engine data - OPEN Q7"]
    A6["Mission profile<br/>800 mi, 200 kg - OPEN Q4"]
  end

  A4 --> ISA["scripts/isa.py<br/>ISA atmosphere"]
  ISA --> FC["Flight conditions table<br/>T, p, rho, a, Re, y1"]
  A4 --> RM["scripts/run_matrix.py"]
  RM --> PL["runs/planned/*.csv<br/>every case_id"]

  A1 --> GEO["OpenVSP API<br/>build oblique variants"]
  A4 --> GEO
  GEO --> VSP3["geometry/*.vsp3<br/>one per AR x pivot"]
  GEO --> STEP["geometry/*.step<br/>wing + body CAD"]

  VSP3 --> T1["Tier 1: VSPAERO<br/>(low fidelity)"]
  PL --> T1
  FC --> T1
  T1 --> T1o["results/T1/*.polar<br/>CL, CDi, Cm vs alpha"]
  T1o --> PR1{"Promotion rule P1"}

  STEP --> MESH["Gmsh Python API<br/>surface + volume mesh"]
  FC --> MESH
  MESH --> SU2M["meshes/*.su2<br/>L1 / L2 / L3"]

  A2 --> G1{"Gate G1<br/>ONERA M6"}
  A3 --> G2{"Gate G2<br/>oblique wing-body"}
  SU2M --> G3{"Gate G3<br/>C608 mesh convergence"}

  PR1 --> T2["Tier 2: SU2 Euler<br/>(medium mesh L2)"]
  SU2M --> T2
  FC --> CFG["config/su2_*.cfg<br/>(template filled per case)"]
  CFG --> T2
  T2 --> T2o["results/T2/history.csv,<br/>surface_flow.csv, forces_breakdown.dat"]
  VSP3 --> FR["Friction-drag estimate<br/>(OpenVSP Parasite Drag tool)"]
  FC --> FR
  T2o --> DB["results/aero_database.csv<br/>CL, CD, Cm, Cl_roll, Cn<br/>vs Mach, alpha, sweep"]
  FR --> DB

  DB --> PR2{"Promotion rule P2"}
  PR2 --> T3["Tier 3: SU2 RANS-SA<br/>(spot checks, AWS)"]
  T3 --> G4{"Gate G4<br/>Euler+friction vs RANS"}
  G4 --> DB

  DB --> JT["JSBSim aircraft XML<br/>aero tables"]
  A5 --> ENG["Engine model<br/>thrust + fuel flow tables"]
  ENG --> JT
  A6 --> MS["Mission script<br/>(JSBSim script XML + autopilot)"]
  JT --> JS["JSBSim run"]
  MS --> JS
  DB --> PY["Python mission integrator<br/>(cross-check)"]
  ENG --> PY
  A6 --> PY
  JS --> FUEL["fuel burned per run (kg)"]
  PY --> FUEL
  FUEL --> MC["Monte Carlo uncertainty<br/>(n >= 1000 samples)"]
  MC --> OUT["Final results: fuel difference with 95% interval,<br/>violin plots, tables"]
```

> GitHub draws this diagram automatically. Paste it into https://mermaid.live to edit it.

## 2. Step by step: inputs, tool and outputs

| # | Step | Inputs (comes from) | Tool | Outputs (goes to) |
|---|------|---------------------|------|-------------------|
| 1 | Pin down the study numbers | your research doc, answers to the open questions | text editor | `config/study.json` → read by steps 2, 3, 4, 6, 9, 13 |
| 2 | Atmosphere | `study.json` flight conditions | `scripts/isa.py` | T, p, ρ, a, μ, Re, first-cell height → steps 6, 8, 9, 11 |
| 3 | Run list | `study.json` | `scripts/run_matrix.py` | `runs/planned/T*.csv` (each case gets a `case_id`) → steps 7, 9, 12 |
| 4 | Baseline geometry | C608 file (OPEN Q1), reference area/chord (OPEN) | OpenVSP / FreeCAD | `geometry/C608_baseline.vsp3` + `.step`, and the wingless body `C608_body.step` → steps 5, 6, 7 |
| 5 | Oblique variants | body, AR list, pivot list, planform + airfoil (OPEN Q5), wing area = C608 | OpenVSP Python API | `geometry/OW_AR{ar}_P{piv}.vsp3` and `.step` (wing at 0° sweep) → steps 6, 7 |
| 6 | Meshing | `.step` files, sizing rules, y1 from step 2 | Gmsh Python API | `meshes/{case}_L1/L2/L3.su2` + `mesh_report.json` (cell counts, quality) → steps 8, 9, 11 |
| 7 | Tier 1 screening | `.vsp3`, T1 run list, flight conditions | VSPAERO (via the OpenVSP API) | `results/T1/*.polar`, `*.history` → `results/T1_summary.csv` → promotion rule P1 |
| 8 | Validation gates G1–G3 | ONERA M6 + test data, TM X-62,256 data (digitized with WebPlotDigitizer), C608 meshes | SU2 + Python | `results/validation/*.csv`, pass/fail log `results/gates.md` → go / no-go for step 9 |
| 9 | Tier 2 main dataset | L2 meshes, SU2 template + ISA values, T2 run list | SU2_CFD (MS-MPI on PC, Linux on Kaggle) | per case: `history.csv`, `surface_flow.csv`, `forces_breakdown.dat` → step 10 |
| 10 | Friction drag + database | Euler forces, wetted areas, Re from step 2 | OpenVSP Parasite Drag tool + Python | `results/aero_database.csv` (one row per Mach/α/sweep/config) → steps 11, 12, 13 |
| 11 | Tier 3 RANS checks | fine prism-layer meshes, RANS template | SU2 RANS-SA on AWS | RANS forces → gate G4 → correction factor (if needed) applied to `aero_database.csv` |
| 12 | Engine model | engine data (OPEN Q7) | pyCycle *or* textbook model (see doc 04) | `engine/engine_deck.csv` (thrust and fuel flow vs Mach, altitude, throttle) → step 13 |
| 12b | Reachability (no afterburner) | aero database (thrust required), engine deck (maximum dry thrust) | Python | `results/reachability.csv`: REACHABLE / UNREACHABLE_DRY per config and flight condition → steps 13, 14 |
| 13 | Mission fuel | aero database, engine deck, mission profile, weights | JSBSim (`jsbsim` Python) + a Python integrator as cross-check | `results/mission/*.csv` (time history, fuel used) → step 14 |
| 14 | Uncertainty + statistics | fuel results, mesh error (GCI), validation error, model spreads | Python (numpy, scipy, scikit-learn) | `results/final/` fuel difference ±95 % interval, violin plots |

## 3. What a single SU2 run takes in and puts out

```
INPUTS                                   OUTPUTS
meshes/OW_..._L2.su2  ──┐            ┌── history.csv          (residuals, CL, CD each iteration -> convergence check)
config/su2_euler.cfg  ──┼─ SU2_CFD ──┼── surface_flow.csv     (Cp on every surface point -> ParaView, validation plots)
  MACH_NUMBER  <- study.json         ├── forces_breakdown.dat (CL, CD, Cm per marker -> aero_database.csv)
  AOA          <- run list           ├── flow.vtu             (whole flow field -> ParaView pictures)
  FREESTREAM_PRESSURE/TEMPERATURE <- isa.py   └── restart_flow.dat     (start point for the next alpha -> faster runs)
  REF_AREA / REF_LENGTH <- study.json (same for EVERY configuration)
```

## 4. Software installed on this PC (15 Dec 2026)

| Software | Version | Where | Status |
|---|---|---|---|
| Python | 3.13.13 | system | ✅ |
| numpy, scipy, matplotlib, scikit-learn | already present | pip | ✅ |
| pandas | 3.1.2 | pip | ✅ installed |
| Gmsh (Python API) | 4.15.2 | pip `gmsh` | ✅ installed |
| JSBSim (Python) | 1.3.3 | pip `jsbsim` | ✅ installed |
| pyCycle (NASA engine cycle code) + OpenMDAO | 4.4.0 / 3.45.2 | pip `om-pycycle` | ✅ installed |
| OpenVSP + VSPAERO + Python API | 3.50.4 | your OpenVSP folder (pip editable install) | ✅ `import openvsp` works |
| SU2 | 8.6.0 win64-mpi | `tools/SU2/bin` (not in git) | ⚠️ downloaded, **won't start until MS-MPI is installed** |
| Microsoft MPI | 10.x | Microsoft | ❌ needs you: it has a license to accept (see README) |
| ParaView | latest | Kitware | ❌ needs you: same reason |
| WebPlotDigitizer | web app | automeris.io | runs in a browser, nothing to install |

> **OpenMPI on Windows:** OpenMPI no longer supports Windows, and the SU2 Windows build is compiled against **Microsoft MPI**. Use MS-MPI on your PC. OpenMPI is the right choice on Linux (Kaggle, AWS, or WSL2).
