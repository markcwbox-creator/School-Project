# Procedure

Every decision in this procedure has been made by the student (decision list: document 16). Highlighted text marks numbers still being measured.

## The question and the plan

Does an oblique wing make NASA's C608 (the X-59 design) burn less fuel over 800 statute miles with 200 kg of cargo, not counting takeoff and landing?

- **Original C608:** NASA's shape, unchanged.
- **Oblique C608:** the same body and tail, with one straight wing that turns on a pivot. One side points forward and the other points back.
- **Low resolution:** SU2 without friction (Euler) on the medium mesh, plus friction from a formula. Runs on a personal computer (PC).
- **High resolution:** SU2 with a full boundary layer (RANS, Spalart-Allmaras). Runs on a rented computer (AWS).

| Part | Question | If the answer is no |
|---|---|---|
| A. Validate (Stages 0 to 2) | Do both resolutions match real wind-tunnel tests? | Fix the setup. Nothing else starts |
| B. Qualify (Stage 2B) | On the C608, does the low resolution agree with the high one? | Low resolution is not used where it failed |
| C. Experiment (Stages 3 to 4B) | Which oblique wing is best, and how do both aircraft perform over the whole flight? | Report it |
| D. Confirm and answer (Stages 5 to 7) | Does the chosen wing hold up at high resolution? How much fuel does each aircraft burn? | Report it |

The procedure assumes that Part B passes. Stage 2B says exactly what counts as a failure and what to do then.

## Summary of stages

| Stage | What it does | Optimizing for | Software | PC runs | AWS runs | Flow runs |
|---|---|---|---|---|---|---|
| 0 | Install and test the software | Nothing (pass or fail) | Docker, SU2, RCAIDE, Python | 1 example | 1 example | – |
| 0B | Verify the setup | Nothing (pass or fail) | Gmsh, SU2 | 8 checks | 8 checks | – |
| 1 | Validate on the ONERA M6 wing | Accuracy | Gmsh, SU2 | 6 | 4 | 10 |
| 2 | Validate on the F-8 oblique-wing aircraft | Accuracy | Gmsh, SU2 | 11 | 7 | 18 |
| 2B | Qualify the low resolution on the C608 | Finding where it fails | Gmsh, SU2, Python | 57 | 26 | 83 |
| 3 | Shape and choose the oblique wing | Lowest drag at cruise lift | Gmsh, SU2, Python | 204 | 0 | 204 |
| 4 | Main test of both aircraft | Nothing (equal treatment) | Gmsh, SU2 | 165 | 0 | 165 |
| 4B | Balance and control | Smallest control movement | Python | 0 | 0 | 0 |
| 5 | Check the chosen wing at high resolution | Smallest known error | Gmsh, SU2 | 4 | 4 | 8 |
| 6 | Turn drag into fuel burned | Nothing new (uses the sweeps from 4B) | RCAIDE, Python | 0 | 0 | 0 |
| 7 | Uncertainty | Confidence in the fuel difference | RCAIDE, Python | 0 (26 flights) | 0 | 0 |
| **Total** | | | | **447** | **41** | **488** (454 Euler, 34 RANS) |

- **Replication approach: an iterative workflow with benchmarks**, not 30 repeats. SU2 gives the same answer every time it runs the same case, so repeats add nothing (one repeat in Stage 4 only checks this). Instead each stage is checked against a benchmark before the next one starts: the ONERA M6 and F-8 wind-tunnel tests (Stages 1 and 2), the high resolution on the C608 itself (Stage 2B), the chosen wing at high resolution (Stage 5), and published NASA engine data (Stage 0). A failed check sends the work back to fix the setup.
- 8 of the PC runs are copies of earlier ones, so 439 fly. Estimated PC time is 30 to 49 days without stopping ==(with the old mesh rule. The NASA-guideline meshes will be larger, so this will go up)==, plus about 1 day to build the meshes. It comes from measured mesh sizes and speeds: 4.0 to 4.75 seconds per step for every million cells, and 390 to 540 steps per run.
- AWS time is not measured yet. Stage 0B measures it before anything expensive starts.

## How the software fits together

Each program hands a file to the next one. No number is copied by hand.

```
NASA shape files, airfoils, wing dimensions
   |
   v
Gmsh: builds the shape and the mesh ........... meshes/<name>.su2, <name>.json
   |
   v
SU2: calculates the airflow ................... results/runs/<run ID>/summary.json, surface_flow
   |                                 \
   |                                  +--> Python: compares with wind tunnels and with
   |                                       high resolution. PASS opens the next stage (gate.py)
   v
Python: adds friction drag and balance drag ... results/aero/Baseline.csv, Oblique.csv
   |
   |      NASA engine data --> Python: engine table ... results/engine/engine_table.csv
   |                              |
   v                              v
RCAIDE: flies the 800 miles, adds up the fuel . results/mission/missions.csv
   |
   v
Python: uncertainty of the fuel difference .... results/mission/conclusion.json  = THE ANSWER
```

| Program | Goes in | What it works out | Comes out | Used by |
|---|---|---|---|---|
| Gmsh 4.15.2 (`shapes.py`, `make_mesh.py`) | Shape files; sweep, aspect ratio, pivot; cell sizes in `config/design.json` | The solid shape, and the cells that fill the air around it | Mesh (`.su2`) and mesh report (`.json`) | SU2 |
| SU2 8.6.0 (`run_case.py`) | Mesh; one row of the run matrix; the settings template | Air pressure and speed at every mesh point, repeated until they stop changing | Lift, drag and turning coefficients; skin pressures | Friction, control and every comparison |
| `friction.py` | Skin area, part lengths, Mach, altitude | Friction drag (Van Driest II) | A drag coefficient added to each Euler run | `aero_tables.py`, comparisons |
| `control.py`, `control_design.py` | Skin pressures; weight; control limits | Smallest surface movements that balance the aircraft, and an automatic control | Balance drag; control checks | `pick_wing.py`, `aero_tables.py` |
| `pick_wing.py` | Stage 3 runs | The wing with the lowest drag at the lift needed for level flight | `config/winning_wing.json` | Stages 4 and 5 |
| `aero_tables.py` | Stage 4 runs, friction drag, balance drag | Smooth curves through the 4 angles, and the best sweep at each Mach number | One lift and drag table per aircraft | RCAIDE |
| `engine_table.py` | NASA engine data; gas properties; C608 intake loss | Thrust and fuel flow by Mach, altitude and throttle | `engine_table.csv` | RCAIDE |
| RCAIDE 2.5.1 (`fly.py`) | Aero tables, engine table, weight, flight path | Angle, throttle and fuel flow at every point of the flight | Fuel burned (kg) and flight records | Uncertainty |
| `uncertainty.py` | Fuel from the nudged flights; measured errors | The fuel difference and its 95% interval | `conclusion.json` | The answer |

### Every stage at a glance

If a stage fails, the stages that depend on it stay closed: `gate.py` checks the saved results before every PC stage. Three exceptions: check Stage 0 yourself before Stage 0B, because it stops with an error but locks nothing. Stage 4B only reports its control checks. In Stage 3, failing removes a wing from the choice.

| Stage | Goes in | Passes if | Comes out | Used by |
|---|---|---|---|---|
| 0 | Official downloads | Fingerprints match; SU2's example falls 6 orders; 11 of 11 RCAIDE checks; friction within 3%; engine fuel within 5% and thrust within 10% | Working software; engine table | All stages |
| 0B | ONERA wing; both C608 versions | All rules of Stage 0B; last line `SETUP VERIFIED` | `results/verification/pc.csv`, `aws.csv` | 1, 2 |
| 1 | ONERA M6 shape and measured pressures | Simulated and measured pressure ranges overlap at every point away from the shock; low and high resolution overlap in lift and drag; y+ is 1 or less | `results/validation/onera_m6`; ONERA mesh error | 2B |
| 2 | F-8 model shape and measured forces | Lift and drag ranges overlap the tunnel's; rolls the right way; low and high resolution overlap; y+ is 1 or less | `results/validation/f8_owra`; F-8 errors | 2B, 7 |
| 2B | Both C608 versions | Low and high resolution overlap in drag and lift; the gap between the aircraft is inside its range; y+ is 1 or less | `results/qualification/checks.csv`, `mesh_error.csv`; balance point | 3, 4, 7 |
| 3 | C608 body; wing options | Level flight inside the tested angles, with 20° of control or less. Then the lowest drag wins | `config/winning_wing.json` | 4, 5 |
| 4 | Both aircraft, final wing | The repeated run agrees within 0.1% | `results/runs` | 4B |
| 4B | Skin pressures from Stage 4 | The control limits of Stage 4B. A failure is reported, and does not stop the fuel stages | `results/control`, `results/aero` | 6 |
| 5 | Chosen wing | The same rules as Stage 2B | `results/stage5` | 6, 7 |
| 6 | Aero tables, engine table | Thrust and fuel flow within 2%, and fuel within 0.5%, of a calculation without RCAIDE | `results/mission/missions.csv` | 7 |
| 7 | Measured errors; the Stage 6 setup | Every flight flies normally. The answer is clear if the 95% interval leaves out zero | `results/mission/conclusion.json` | The report |

## Words used

| Word | Meaning |
|---|---|
| Mach | Speed divided by the speed of sound |
| Angle of attack | Angle between the body and the oncoming air, nose-up positive |
| Sideslip | Angle of air arriving from the side |
| Sweep | How far the oblique wing is turned. 0° is straight across. The right side moves forward |
| Aspect ratio | Wingspan² ÷ wing area, with the wing at 0° sweep |
| Chord | Front-to-back length of the wing |
| Pivot (%) | Position of the pivot on the center chord, measured from the back edge |
| Lift or drag coefficient | Force ÷ (air density × speed² ÷ 2 × reference area) |
| Mesh | The small cells that fill the air around the aircraft |
| Boundary layer | The thin layer of slow air next to the skin, caused by friction |
| y+ | Height of the first cell above the skin, in boundary-layer units. RANS needs about 1 |
| Orders | Factors of ten. 2.7 orders is 500 times |

# Part A: Validate the software

## Stage 0: Install and test the software

- **Optimizing for:** nothing. Pass or fail
- **Goes in:** the official downloads in the materials list, and NASA's and MIT's engine data
- **Software:** SU2 8.6.0, Gmsh 4.15.2, RCAIDE-LEADS 2.5.1, Python 3.13, NumPy, SciPy, pandas, Matplotlib, Pillow, Docker, Git

**On the PC** (Windows 11, 8 processor cores, 32 GB of memory, 200 GB of free disk):

1. Install Python 3.13 (python.org), Git for Windows (git-scm.com) and Docker Desktop (docker.com). Start Docker Desktop.
2. Open Git Bash and type:
   - `git clone https://github.com/markcwbox-creator/School-Project.git && cd School-Project`
   - `sh pc/setup.sh`
   - **Comes out:** SU2, the Python packages, NASA's C608 file, the C608 body without its wing, the run list, and the exact versions (`results/versions_pc.txt`).
   - **Pass:** SU2, the RCAIDE packages and the data files match their recorded SHA-256 fingerprints, and the last line is `READY`.
3. Type `sh pc/run_stage.sh 0`.
   - **SU2** runs its own ONERA M6 example, unchanged. **Pass:** the density error falls by 6 orders or more.
   - **RCAIDE** runs its own Concorde example and 11 checks. **Pass:** all 11 pass.
   - **Friction formula** (Van Driest II) is compared with a second formula. **Pass:** within 3% from Mach 0 to 1.40.
   - **Engine table** is made. **Pass:** fuel use is within 5% of NASA's two sea-level values and of the MIT table on average, and thrust within 10% of NASA's sea-level values.

**On AWS** (type `c7i.16xlarge` or `c7a.16xlarge`: 64 virtual processors, 128 GB of memory, 200 GB disk, Amazon Linux 2023):

4. Type these lines:
   - `sudo dnf install -y docker git tmux && sudo systemctl start docker && sudo usermod -aG docker $USER`
   - Log out and back in, and type `tmux`, so that work continues if the connection drops.
   - `git clone https://github.com/markcwbox-creator/School-Project.git && cd School-Project`
   - `sh aws/setup.sh`, then `sh aws/run_stage.sh 0`. This repeats the SU2 and friction tests.
5. On both computers, write down the project version: `git rev-parse HEAD`. It must be the same.
6. **If it fails:** find the cause, log it, and repeat Stage 0. Do not change the downloaded software.
7. **Saved:** `results/benchmark`, `results/first_test`, `results/engine`.
8. **Used by:** every later stage.

- **Sources:** Economon et al. (2016); Clarke et al. (2026); Geuzaine & Remacle (2009); Harris et al. (2020); Virtanen et al. (2020); McKinney (2010); Hunter (2007); Clark et al. (n.d.); Python Software Foundation (n.d.); Docker, Inc. (n.d.); Anthropic (2026); NASA Glenn Research Center (n.d.-b); Koenig & Fishbach (1972); Liew et al. (2005); Pantalone et al. (2016); General Electric Company (1983); Gallagher et al. (2025); Berton et al. (2020); MIT Laboratory for Aviation and the Environment (2025); Hopkins (1972); Mason (n.d.)

## How to work with the two computers

1. The PC runs `sh pc/run_stage.sh STAGE` in Git Bash. AWS runs `sh aws/run_stage.sh STAGE`. Each computer picks only its own runs.
2. Finished runs are skipped, so any stage can be stopped with Ctrl+C and started again. A run stopped halfway starts over.
3. After each AWS stage, pack the results (`tar -czf from_aws.tgz results meshes/*.json`), copy the file into the project folder on the PC, unpack it (`tar -xzf from_aws.tgz`), and stop the AWS machine.
4. Then type `sh pc/run_stage.sh check STAGE` on the PC. It compares the results and prints PASS or FAIL for every rule.
5. `gate.py` runs before every PC stage. A stage does not start until every check before it has passed. Going past a failed check needs a written reason: `OVERRIDE="reason" sh pc/run_stage.sh 3`. The reason is saved in `results/gate_overrides.csv` and reported.
6. Start an AWS stage only after the checks of the stage before it have passed on the PC.
7. Keep the PC plugged in, set it never to sleep, and pause automatic restarts. SU2 runs at lower priority, so other programs go first, but using the PC makes the runs slower.

## Stage 0B: Verify the setup

- **Optimizing for:** nothing. Pass or fail
- **Software:** Gmsh, SU2, Python (`verify_setup.py`)
- **Goes in:** the ONERA M6 wing and both C608 versions, on small meshes

1. Run `sh pc/run_stage.sh 0B` on the PC and `sh aws/run_stage.sh 0B` on AWS. Each makes 8 runs:
   - ONERA M6 wing on the coarse mesh: 1 Euler run
   - ONERA M6 wing on the boundary-layer mesh: 1 RANS run
   - Each C608 version at Mach 1.40 on the coarse mesh, at 0°, at +2°, and at +2° with 2° of sideslip: 6 Euler runs. The oblique wing has aspect ratio 8, pivot 50% and sweep 60°
2. Check every pass rule:
   - ONERA lift is ==0.2843== and drag is ==0.01069==, each within 0.5%, on both computers. ==These two values are from the old mesh rule. They will be measured again on the final mesh.==
   - Skin pressures added up separately match SU2's lift (within 0.005) and drag (within 0.002).
   - Side force on a symmetric shape is 1% of lift or less.
   - Lift rises with angle of attack, and drag rises with lift.
   - Sideslip pushes the aircraft in the correct direction.
   - Air at the engine fan is at Mach 0.40 ± 0.05.
   - Average y+ of the RANS run is 1 or less, and 95% of the skin is at 2 or less.
   - RANS drag is within 10% of Euler plus friction.
3. Continue only if the last line is `SETUP VERIFIED`. If not, fix the cause, log it, and repeat Stage 0B.
4. **Saved:** `results/verification/pc.csv` and `results/verification/aws.csv`, including the memory and time of each run.
5. **Used by:** `gate.py`. Stages 1 and 2 stay closed until the PC has passed, and Stage 2B until AWS has passed too.

## Exact settings for every flow run

**Decided: follow the NASA-hosted meshing guidelines (decision D16, 20 December).** ==The cell counts, memory and times below are still from the old rule, and will be replaced once the new meshes are measured.== Design tests on 20 December showed that cells at the sharp back edges of the wings are too big. Published guidelines ask for about 0.1% of the local chord at the front and back edges, and an outer boundary about 100 chords away (AIAA CFD Drag Prediction Workshop, 2008; AIAA CFD High Lift Prediction Workshop, 2009).

**Resolution.** Every cell size below is multiplied by 1.4 for the coarse mesh, 1.2 for between, 1 for medium, 1 ÷ 1.4 for fine and 1 ÷ 1.96 for extra-fine. Both C608 versions use the same numbers.

| Setting (medium mesh) | ONERA M6 | F-8 model | C608, both versions |
|---|---|---|---|
| Largest cell on the skin | 11.8 mm | 6.4 mm | 80 mm |
| Cells along the main wing's front and back edges, root and tips (0.1% of its mean chord or half-span, whichever is smaller) | 0.65 mm | 0.14 mm | Original 4.5 mm. Oblique: calculated for each wing the same way |
| Smallest cell anywhere | 0.65 mm | 0.14 mm | The edge size above, or 8 mm if that is smaller |
| Cells around a full circle, where the skin curves | Not used | 21 | 25 |
| Growth: extra cell size for each meter away from the skin | 0.18 m | 0.128 m | 0.095 m |
| Distance to the outer edge of the air | 100 mean chords (64.6 m) | 20 body lengths (28.3 m, which is 199 mean chords) | 100 mean chords (642 m) |
| Model | Half wing, 1.196 m | Whole, body 1.414 m | Whole, body 28.6 m |

| Mesh | ONERA M6 | F-8 model | C608, both versions | Used for |
|---|---|---|---|---|
| Target: coarse | 0.20 million cells (measured 0.204) | 1.0 million (0.931) | 1.3 million (original 1.06, oblique 1.26 to 1.49) | Mesh error, setup checks |
| Target: between | 0.32 million (0.314) | – | 2.0 million | Mesh error |
| **Target: medium** | 0.55 million (0.523) | 2.7 million | **3.3 million (original 2.55, oblique 3.95)** | **Low resolution** |
| Target: fine | 1.50 million (1.380) | 7.4 million | 7.9 million | Mesh error |
| Target: extra-fine | 3.75 million | – | – | Mesh error |
| Boundary layer | 2.37 million cells, 1.08 million points | Medium skin, not built yet. On the coarse skin: 8.08 million cells, 3.53 million points | Medium skin, not built yet. On the coarse skin: 4.3 million points | **High resolution** |

- Memory: about 2.5 GB for each million cells without friction (9.3 GB for the medium oblique mesh), and 7.4 GB for each million points with friction.
- Gmsh decides the real cell count. Each mesh report records it.
- Two thin places on the C608's nozzle get smaller cells: 14 mm at the bypass slot and 25 mm at the nozzle lip.
- **Boundary-layer meshes:** the triangles of the medium skin, plus up to 45 thin layers. The first layer is thin enough for y+ = 1. Each layer is at most 1.25 times as thick as the last. The rest of the air is filled with ordinary cells.
- **A mesh passes if:** skin area and volume are within 0.5% of the shape; no cell is inverted; fewer than 0.1% of cells are poor (Gmsh quality below 0.1); the skin faces left and right equally within 0.1%.

**SU2 settings.** The complete files are `config/su2_euler_template.cfg` and `config/su2_rans_template.cfg`. Most values come from SU2's official ONERA M6 examples.

| Setting | Low resolution (Euler) | High resolution (RANS) |
|---|---|---|
| Friction | Added afterward with the Van Driest II formula | Full boundary layer |
| Turbulence model | None | Spalart-Allmaras, scalar upwind, first order |
| Viscosity | None | Sutherland |
| Flow scheme | JST, sensor values 0.5 and 0.02 | The same |
| Gradients | Weighted least squares | The same |
| Time stepping | Implicit Euler | The same |
| Step size (CFL number) | Starts at 25 (C608: 10, at most 50) | Starts at 5, at most 100 |
| Linear solver | FGMRES with ILU, error 0.000001, at most 10 steps | The same |
| Multigrid | 3 levels, W cycle | None |
| Most steps | 3,000 | 20,000 |

- **Air:** 1976 U.S. Standard Atmosphere at the altitude in the run matrix. Wind-tunnel cases use the tunnel's Mach number and Reynolds number.
- **Reference area:** 74.32 m². **Reference length:** 27.432 m (both from NASA).
- **Engine in every C608 run:** air flows through it. The fan face is at Mach 0.40. At Mach 1.40, the main exhaust has 10 times the pressure and 7 times the temperature of the outside air, and the bypass exhaust has 2.4 and 2.0 times (total values, from NASA). At other speeds, they keep the same ratio to the oncoming air's total pressure and temperature.
- **A run counts if:**
  - SU2's own test: over the last 100 steps (C608 Euler runs: 200; RANS: 500), the average change per step in lift and in drag, divided by the value itself or by 0.1 if the value is smaller, is below 0.000001. This is the value in SU2's own turbulent ONERA M6 tutorial (SU2 Foundation, n.d.). The definition is in SU2's source code (`COutput.cpp`, version 8.6.0).
  - The density error has fallen by 6 orders (ONERA and F-8 Euler runs) or 4 orders (RANS).
  - For C608 Euler runs, the density error has fallen at least 500 times (2.7 orders) from its highest value. This is below the usual 3 to 4 orders in NASA's guide, so lift and drag must also stay steady for 200 steps, which the same guide accepts (NPARC Alliance, 2021).
- **If a run does not count:** mark it, report it, and do not use it. Never delete it.
- **Saved for every run** in `results/runs/<run ID>`: `run.cfg` (settings), `history.csv` (every step), `summary.json` (results, time, memory, fingerprints) and `surface_flow.csv` (skin pressures). The mesh report is in `meshes`.
- **Sources:** Economon et al. (2016); Geuzaine & Remacle (2009); Jameson et al. (1981); NPARC Alliance (2021); SU2 Foundation (n.d.); Spalart & Allmaras (1992); National Oceanic and Atmospheric Administration et al. (1976); Park & Carter (2021); Hopkins (1972)

**The pass rule (D9, decided 21 December).** Every comparison in Stages 1, 2, 2B and 5 uses one rule from NASA's standard for models and simulations: the comparison is favorable only if the uncertainty ranges of the two values overlap, "at a minimum" (NASA, 2024, Appendix E.3.4):

- |simulated value − compared value| ≤ uncertainty of the simulation + uncertainty of the compared value
- **Uncertainty of a simulation:** its mesh error (95%), from four or more meshes (Eça & Hoekstra, 2014). It is measured once for each aircraft and resolution, at one condition, and then used as a fraction of the value at the other conditions. That is an assumption, and is reported.
- **Uncertainty of a wind tunnel:** the accuracy its report states (`config/validation_uncertainty.json`). ONERA M6: pressure ±0.02 at Mach 0.84 (Schmitt & Charpin, 1979, section 6.1.1). F-8: the report says "no formal analysis of the accuracy or precision" was made (Kennelly et al., 1999, p. 11), so 0 is used. That makes the F-8 checks harder to pass, never easier.
- **Why a large mesh error cannot hide a problem:** it makes a comparison easier to pass, but the same mesh error goes into Stage 7 and widens the final fuel interval. A sloppy simulation ends as "no clear difference", not as a false answer.
- The scripts are `overlap.py` (the rule), `mesh_error.py` (the mesh error) and the comparison scripts of each stage.

## Stage 1: Validate on the ONERA M6 wing

- **Optimizing for:** accuracy against wind-tunnel pressures
- **Software:** Gmsh, SU2, Python (`compare_onera.py`, `mesh_error.py`, `friction_check.py`)
- **Goes in:** ONERA M6 shape; measured pressures at 7 positions along the wing
- **Runs:** 10 (6 PC, 4 AWS)

1. **Low resolution:** run `sh pc/run_stage.sh 1`. SU2 flies Mach 0.8395 and 3.06° without friction on six meshes, cheapest first: SU2's own, coarse, between, medium, fine and extra-fine.
2. **High resolution:** run `sh aws/run_stage.sh 1`. SU2 flies the same condition with a boundary layer on four meshes, grown from the coarse, between, medium and fine skins, so the high resolution gets its own mesh error (decision D15).
3. Copy the AWS results to the PC and run `sh pc/run_stage.sh check 1`:
   - `compare_onera.py` subtracts the measured pressure from the simulated pressure at every measured point.
   - `mesh_error.py` calculates the mesh error from our five meshes with the method below.
   - `friction_check.py` compares the high-resolution drag with low-resolution drag plus friction.
4. **Pass if** (the rule above):
   - **Pressure, low resolution (medium mesh):** at every measured point away from the shock, the simulated and measured pressure ranges overlap. The simulation's range at each point is its mesh error at that point, from the five Euler meshes.
   - **Pressure, high resolution:** the same, with the mesh error from the four boundary-layer meshes.
   - **Low against high:** low-resolution drag plus friction, and the high-resolution drag, have overlapping ranges, and so do their lifts.
   - Lift and drag mesh errors are reported. They are not judged on their own, but they are the ranges used here and in Stage 7.
5. **Mesh error, step by step** (Eça & Hoekstra, 2014, Appendix A). It needs 4 or more meshes. The cell size h is 1 ÷ the cube root of the cell count.
   - Fit result = exact + a × h^p by least squares, once with equal weights and once with more weight on fine meshes. Keep the fit with the smallest standard deviation s.
   - If p is above 2, fit h and h² instead. If p is below 0.5 or cannot be found, fit h, h², and both together. Again keep the smallest s.
   - Data range D = (largest result − smallest result) ÷ (number of meshes − 1).
   - Safety factor F = 1.25 if p is from 0.5 to 2.1 and s is smaller than D. Otherwise F = 3.
   - Uncertainty = F × fitted error + s + distance from the fit. If s is D or larger: 3 × (s ÷ D) × (fitted error + s + distance from the fit).
   - The exact answer should be inside result ± uncertainty in 95% of cases.
6. **If it fails:** if finer meshes get closer to the tunnel, use a finer mesh. If not, check the settings. Repeat before Stage 2.
7. **Saved:** `results/validation/onera_m6`, `results/friction_runs`.
8. **Used by:** the gate before Stage 2B.

- **Sources:** Schmitt & Charpin (1979); Eça & Hoekstra (2014); Diskin et al. (2015); AIAA CFD Drag Prediction Workshop (2008); AIAA CFD High Lift Prediction Workshop (2009)

## Stage 2: Validate on the F-8 oblique-wing aircraft

- **Optimizing for:** accuracy against wind-tunnel forces, on a real oblique wing
- **Software:** Gmsh, SU2, Python (`compare_f8.py`, `friction.py`, `friction_check.py`)
- **Goes in:** dimensions and airfoils of NASA's F-8 model (wingspan 1.49 m); NASA's measured lift, drag, pitching and rolling
- **Runs:** 18 (11 PC, 7 AWS)

1. **Low resolution:** run `sh pc/run_stage.sh 2`. SU2 first flies Mach 1.40 at 1.99° on the coarse mesh. Then it flies 9 cases on the medium mesh, at angles the tunnel measured:
   - Mach 1.40, 60° sweep: 0.06°, 1.99°, 4.06°
   - Mach 1.20, 45° sweep: −0.04°, 2.00°, 3.85°
   - Mach 0.80, 30° sweep: −1.92°, 0.11°, 2.33°
2. **High resolution:** run `sh aws/run_stage.sh 2`. SU2 flies one case at each speed with a boundary layer: 1.99° at Mach 1.40, 2.00° at Mach 1.20 and 2.33° at Mach 0.80. It also flies Mach 1.40 at 1.99° on the fine mesh without friction, and with a boundary layer on three more meshes (coarse, between and fine skins), so the high resolution gets its own mesh error (decision D15). The PC also flies the between mesh, so the low resolution has four meshes.
3. Copy the AWS results to the PC and run `sh pc/run_stage.sh check 2`. `friction.py` adds friction drag to each low-resolution run, and `compare_f8.py` compares every run with the wind tunnel.
4. **Pass if** (the rule above):
   - Both resolutions: the lift ranges overlap, and the drag ranges overlap at the same lift.
   - Low resolution: the lift slope differs from the tunnel's by no more than the lift mesh error, as a fraction (the same fraction is assumed to apply to the slope).
   - Both resolutions: rolling is in the correct direction.
   - The pitching slope is reported, not judged: nothing measures its uncertainty.
5. **If it fails:**

| What failed | What it means | Do this |
|---|---|---|
| Low fails, high passes | The missing boundary layer or the mesh is the cause | Compare the coarse, medium and fine runs. If finer is better, use a finer mesh. If not, the boundary layer is the cause, and Stage 2B decides where low resolution can still be used |
| Both fail | The shape, angle or reference values are wrong | Correct the setup and repeat |
| High fails, low passes | The low resolution may be right by luck | Check the boundary-layer mesh and settings. Do not continue |

6. **Saved:** `results/validation/f8_owra`, `results/friction_runs`.
7. **Used by:** the gate before Stage 2B, and Stage 7 (the F-8 errors become part of the final uncertainty).

- **Sources:** Kennelly et al. (1999); Loftin (1948); Hopkins (1972); Mason (n.d.)

# Part B: Qualify the low resolution on the C608

## Stage 2B: Low against high resolution

- **Optimizing for:** finding where the low resolution is wrong, before a month of runs depends on it
- **Software:** Gmsh, SU2, Python (`mesh_check.py`, `qualify.py`, `friction_check.py`)
- **Goes in:** the original C608, and the oblique C608 with the starting wing of Stage 3 (aspect ratio 10, pivot 60%), because no wing has been chosen yet
- **Runs:** 83 (57 PC, 26 AWS)

1. **Low resolution:** run `sh pc/run_stage.sh 2B`.
   - The original flies −2°, 0°, +2° and +4° at Mach 0.50, 0.80, 0.90, 1.05, 1.20 and 1.40. Stage 4 uses these runs again.
   - The oblique aircraft flies 0°, +2° and +4° at the same speeds, and also −2° at Mach 1.40.
   - Wings with aspect ratios 1 and 20 fly 0°, +2° and +4° at Mach 1.40.
   - Both aircraft fly +2° at Mach 0.90 and 1.40 on the coarse and between meshes.
2. **High resolution:** run `sh aws/run_stage.sh 2B`. Both aircraft fly +2° at Mach 0.90 and 1.40 on the fine mesh without friction (4 runs). Then the boundary-layer runs follow, cheapest mesh first:

| Group | Case | Why | Runs |
|---|---|---|---|
| Hard | Mach 1.05, +2°, both aircraft | Shock waves are hard to predict near the speed of sound | 2 |
| Hard | Mach 1.40, +4°, both aircraft | At larger angles, the boundary layer may leave the skin | 2 |
| Hard | Mach 1.40, +2°, aspect ratios 1 and 20 | Near both ends of the range that Stage 3 tests | 2 |
| Regular flight | Mach 0.50, 0.80, 0.90, 1.20 and 1.40, +2°, both aircraft | The speeds of the 800-mile flight | 10 |
| Mesh test | Mach 1.40, +2°, both aircraft, boundary-layer meshes from the coarse, between and fine skins | The high resolution's own mesh error (decision D15) | 6 |

3. Copy the AWS results to the PC and run `sh pc/run_stage.sh check 2B`.
   - `mesh_check.py` calculates the mesh error of the medium mesh from coarse, between, medium and fine, with the same method as Stage 1.
   - `qualify.py` draws a smooth curve through the low-resolution angles and adds friction. It reads the drag at the same lift as each high-resolution run.
4. **The low resolution qualifies if every line passes** (the rule before Stage 1). Comparing a fast model with a slower, more detailed model is allowed by NASA's simulation standard: the thing a model is compared with "can be the results obtained from a higher-fidelity" model (NASA, 2024, Appendix E.3.4).

| Check | Limit | If it fails |
|---|---|---|
| Mesh tests of both resolutions on both aircraft | Finished (four meshes each) | No check can be judged. Finish them first |
| Gap: the oblique aircraft's drag error minus the original's | Zero lies inside the sum of the drag ranges of both resolutions on both aircraft | See the next table. This is the most important check, because the study compares the two aircraft |
| Drag at the same lift, low against high | Ranges overlap | See the next table |
| Lift at the same angle, low minus high | Ranges overlap | If drag at the same lift passes, fuel is hardly affected. Report it, and continue with a written reason |
| y+ of every boundary-layer run | Average 1 or less, and 2 or less on 95% of the skin | That run does not count. Make the first layer thinner and repeat |

| Where drag or the gap fails | What it means | Do this |
|---|---|---|
| Regular flight at Mach 0.90 or 1.40 | **The low resolution has failed.** Every wing is chosen at these speeds | Stop. Do not start Stage 3. Find the cause, or fly Stages 3 and 4 at high resolution |
| Regular flight at Mach 0.50, 0.80 or 1.20 | It fails at that speed only | Fly that speed in Stage 4 at high resolution |
| Mach 1.05 | It fails near the speed of sound | Fly Mach 0.95, 1.05 and 1.10 in Stage 4 at high resolution |
| +4° | It fails at large angles | Do not use +4° results. A wing that needs more than +2° for level flight gets no result |
| Aspect ratio 1 or 20 | It fails for very short or very long wings | Fly aspect ratio 5 or 13 at high resolution. Choose only wings between aspect ratios that passed |

5. **What the low resolution is compared with.** No wind-tunnel drag of the C608 is used in this study, so the comparison has two links:
   - **Link 1, high resolution against reality:** Stages 1 and 2 compare it with wind-tunnel measurements of the ONERA M6 wing and the F-8 oblique-wing aircraft. If it fails there, it cannot judge anything, and Stage 2B does not start.
   - **Link 2, low against high resolution:** this stage, on the C608 itself, at the same speed, lift, sweep and wing.
   - **Limit of this method:** it shows that the two resolutions agree on the C608. It does not prove that either one matches a real C608. Report this. The high resolution's own mesh error is measured at Mach 1.40 only, and used as a fraction elsewhere.
6. **If a check in the second table fails, swap in high-resolution runs:**
   - Type `python scripts/swap_speed.py`. It reads the failed checks and prints the action in the table. It changes nothing.
   - Type `python scripts/swap_speed.py --accept`. **Comes out:** `config/high_resolution.json` and the extra run list `runs/planned/swap_runs.csv`.
   - If aspect ratio 1 or 20 failed: run `sh pc/run_stage.sh 2BX` and `sh aws/run_stage.sh 2BX`, then `sh pc/run_stage.sh check 2BX`.
   - If a speed failed: after Stage 3, copy the files in `config` and `runs/planned` to AWS, and run `sh aws/run_stage.sh 4H`. It repeats every Stage 4 condition at that speed at high resolution: both aircraft, every sweep and every angle.
   - **Never mix the two resolutions at one speed.** Otherwise, a difference between the aircraft could be a difference between the methods. `aero_tables.py` refuses to make the tables while a swapped run is missing.

The number of extra runs for each failure is in the Full run matrix, "Runs added only if a check fails".

7. **Time check.** Multiply the average time of the 57 PC runs by the number of runs in Matrix C. If that is more than 30 days, remove runs in this order and report it: Mach 0.40 (17 runs, used by no fuel result), then aspect ratios 0.5, 1, 16, 18 and 20 at Mach 0.90 (20 runs).
8. **Saved:** `results/qualification`, `results/friction_runs`.
9. **Used by:** the gate before Stage 3, Stage 4 (the original's runs and the balance point), and Stage 7 (mesh error and low-against-high error).

- **Sources:** Eça & Hoekstra (2014); Spalart & Allmaras (1992); Park & Carter (2021); National Aeronautics and Space Administration (2024)

# Part C: The experiment

## Stage 3: Shape and choose the oblique wing

- **Optimizing for:** lowest drag at the lift needed for level flight
- **Software:** Gmsh, SU2, Python (`wing_design.py`, `shapes.py`, `friction.py`, `control.py`, `pick_wing.py`)
- **Goes in:** NASA's C608 shape file; published oblique-wing shapes; 22 aspect ratios; 3 pivots
- **Runs:** 204 on the PC, all at low resolution. The starting wing's 4 runs already exist from Stage 2B

1. Gmsh removes the original wing from NASA's C608 file, 0.52 m from the centerline on each side.
2. Gmsh builds each oblique wing:
   - Size: the skin touching air is always 92.4 m², the same as the original wing
   - Place: the pivot is 20.68 m from the nose, below the body. The gap is 5% of the center chord, up to 0.20 m
   - Sweep: 0° is straight. The right side moves forward as the sweep increases
3. Run `sh pc/run_stage.sh 3`. It does steps 4 to 11 in order. Every wing flies −2°, 0°, +2° and +4°.
4. The original C608 at Mach 1.40, already flown in Stage 2B, gives the balance point.
5. **Shape the wing.** Start from NASA's F-8 oblique wing, at aspect ratio 10 with the pivot at 60%. Change one part at a time, at Mach 1.40 and 60° sweep. After each step, `pick_wing.py` keeps the option with the least drag:

| Step | Part | Options | Source of the options | Runs |
|---|---|---|---|---|
| 5a | Airfoil and thickness | NASA OW 70-10: 14% thick at the center, 12% outside | Kennelly et al. (1999), p. 3 | 4 |
| | | NASA SC(2)-0714, thinned to 12% at the center, 10% halfway, 8% at the tips | Kennelly et al. (1990), pp. 13–15; Liu et al. (2026), Section 2 | 4 |
| 5b | Outline | Straight taper with a break at 85% (already run in 5a) | Kennelly et al. (1999), p. 3 | 0 |
| | | Ellipse with a straight quarter-chord line | Graham et al. (1973), p. 4 | 4 |
| 5c | Twist | Both tips 2° nose-down (already run) | Kennelly et al. (1999), p. 3 | 0 |
| | | None | Kennelly et al. (1990), p. 4 | 4 |
| | | From −2° at the forward tip to +1° at the rear tip | Liu et al. (2026), Section 2 | 4 |
| 5d | Angle of the wing on the body | 0° (already run) | Graham et al. (1973), p. 8; Kennelly et al. (1999), p. 4 | 0 |
| | | 2° and 4° nose-up | No source. Tested because the C608 has a different body | 8 |

6. **Choose one mounting point and keep it.** SU2 flies the shaped wing with its pivot at 50% and 75% of the center chord, at Mach 1.40 and 60° sweep (8 runs). 60% is already done. It is the same as 40% from the front, the pivot of both the 1973 and 1999 NASA F-8 oblique wings (Graham et al., 1973; Kennelly et al., 1999). The point with the least drag is used for every later run.
7. **Aspect ratio, supersonic.** SU2 flies the shaped wing at Mach 1.40 and 60° sweep with aspect ratios 0.5, 1, 2, 3, 4, 5, 6, 7, 8, 8.5, 9, 9.5, 10, 10.5, 11, 11.5, 12, 13, 14, 16, 18 and 20. Number 10 is already done (21 × 4 = 84 runs).
8. **Aspect ratio, subsonic.** SU2 flies all 22 again at Mach 0.90 and 30° sweep, where induced drag is a larger part of the total (22 × 4 = 88 runs).
   - `pick_wing.py` reports how fast each wing's pressure drag grows with lift. This is K in CD = CDmin + K × (CL − CL0)², fitted to the four angles. Longer wings should have a smaller K (NASA Glenn Research Center, n.d.-a). At Mach 1.40, K includes wave drag from lift, so it is not induced drag alone.
9. In every step, `friction.py` adds friction drag, and `control.py` adds the drag of the control surfaces that stop rolling and pitching.
10. `pick_wing.py` finds each wing's drag at the lift needed for level flight:
    - Lift coefficient = weight ÷ (0.7 × air pressure × Mach² × 74.32 m²)
11. **A wing can be chosen only if:**
    - It can fly level inside the tested angles.
    - It can be balanced with 20° of control movement or less.
    - Any of the 22 aspect ratios may win. **Simplification:** every wing has the same structural weight, although a longer wing would really be heavier. This shows the largest possible benefit of longer wings. Report it as a limitation.
    - It has the lowest drag at Mach 1.40. If wings are within 2%, the one with the least drag at Mach 0.90 wins. (2% is the spread of total drag between CFD codes on fine meshes in NASA's statistics of the Drag Prediction Workshop: Morrison & Hemsch (2007), p. 55-14.)
12. A wing that cannot fly or gives no usable result is reported, not hidden.
13. **Comes out:** one wing, with its airfoil, outline, twist, mounting angle, mounting point and aspect ratio.
14. **Saved:** `results/stage3/` (a table for every step), `config/wing_shape.json`, `config/mounting_point.json`, `config/winning_wing.json`.
15. **Used by:** Stages 4 and 5, which fly this wing.

- **Sources:** Graham et al. (1973); Kennelly et al. (1990, 1999); Liu et al. (2026); Park & Carter (2021); NASA Glenn Research Center (n.d.-a); Hopkins (1972); Mason (n.d.)

## Stage 4: Test both aircraft

- **Optimizing for:** nothing. Both aircraft are treated the same
- **Software:** Gmsh, SU2
- **Goes in:** original C608; oblique C608 with the chosen wing; conditions below
- **Runs:** 165 on the PC, all at low resolution. 8 of them are copied from Stage 3, so 157 fly. Another 24 already exist from Stage 2B

1. Run `sh pc/run_stage.sh 4`. Mach 0.40 flies last, because no fuel result uses it.
2. SU2 runs both aircraft at −2°, 0°, +2° and +4° at every condition:

Nothing faster than Mach 1.40 is flown (decision D17). The X-59's maximum is Mach 1.6, but above Mach 1.4 the engine model has no NASA data (Berton et al., 2020), the C608 intake loses pressure quickly (Castner et al., 2018), and the real X-59 needs its afterburner. Fuel results there would be extrapolated.

| Phase | Mach | Altitude (m) | Oblique sweep (°) | Original runs | Oblique runs |
|---|---|---|---|---|---|
| Approach | 0.40 | 3,000 | 0, 15, 30 | 4 | 12 |
| Initial climb | 0.50 | 3,000 | 0, 15, 30 | 4 | 12 |
| Climb and descent | 0.80 | 6,000 | 0, 15, 30, 45 | 4 | 16 |
| Subsonic cruise | 0.90 | 11,000 | 0, 15, 30, 45, 60 | 4 | 20 |
| Transonic | 0.95 | 11,000 | 0, 30, 45, 60 | 4 | 16 |
| Transonic | 1.05 | 11,000 | 0, 30, 45, 60 | 4 | 16 |
| Transonic | 1.10 | 11,000 | 0, 30, 45, 60 | 4 | 16 |
| Supersonic acceleration | 1.20 | 13,700 | 0, 30, 45, 60 | 4 | 16 |
| Supersonic cruise | 1.40 | 16,215 | 0, 30, 45, 60 | 4 | 16 |
| **Total** | | | | **36** | **140** |

3. SU2 runs 12 sideslip cases (air 2° from the side) at +2°:
   - Original: all 9 Mach numbers
   - Oblique: Mach 0.50 and 0.90 at 30° sweep, and Mach 1.40 at 60° sweep
4. **Replication:** SU2 repeats the original at Mach 1.40 and 0° once (2 runs of the same condition).
   - **Pass:** lift and drag agree within 0.1%.
   - SU2 has no random part, so the repeat only checks that the setup is consistent.
5. The Mach 0.40 runs (approach) are reported but not used for fuel, because the flight leaves out takeoff and landing. It starts and ends at Mach 0.50.
6. Never estimate a value outside the tested angles. If an aircraft needs a larger angle, add one run 2° further.
7. **Comes out:** lift, drag, side force and turning effects for every condition.
8. **If it fails:** a run that does not count is left out and listed in `results/aero/left_out.csv`. If the repeat differs by more than 0.1%, find the cause and fly both again. Stage 6 stays closed until it passes.
9. **Saved:** `results/runs/<run ID>`, `results/stage4/repeat_check.csv`.
10. **Used by:** Stage 4B.

- **Sources:** Park & Carter (2021); National Oceanic and Atmospheric Administration et al. (1976); Berton et al. (2020); Castner et al. (2018)

## Stage 4B: Balance and control

- **Optimizing for:** smallest movement of the control surfaces that keeps the aircraft balanced
- **Software:** Python (`control.py`, `control_design.py`, `aero_tables.py`). Runs as part of Stage 4
- **Goes in:** skin pressures from Stage 4; weight; control limits
- **Runs:** 0 new flow runs

1. Use the same balance point, surfaces, method and limits for both aircraft:
   - Balance point: where the original C608 balances by itself at Mach 1.40
   - Surfaces: two tail halves, ailerons with 25% of the chord, rudder with 30%
   - Limits: 20° of movement and 60° per second
2. `control.py` adds up the skin pressures to get rolling, pitching and yawing.
3. `control.py` finds the smallest surface movements that cancel them, and the drag they add.
4. `control_design.py` designs the automatic control: linear-quadratic regulator (LQR) with integral action.
5. First test the control script on NASA's F-8 oblique-wing equations. **Pass:** within 10% of NASA's published response.
6. Test both aircraft at Mach 0.50, 0.90 and 1.40. **Pass if:**
   - Gain margin is 6 dB or more, and phase margin is 45° or more. (Military rule, MIL-F-9490D, as stated by Mansur et al. (2009). NASA's civil supersonic transport program used the same 6 dB requirement: Nagaraja et al. (1998). No civil or NASA source for 45° was found.)
   - Pitch damping is 0.30 to 2.00.
   - Side-to-side damping is 0.08 or more, damping × frequency 0.15 or more, and frequency 0.4 rad/s or more.
   - Roll response time is 1.4 s or less.
   - (The damping, frequency and roll-time limits are MIL-F-8785C, Level 1, cruise. The FAA's transport rules give no numbers (14 CFR 25.181). NASA tested military flying-qualities criteria against SR-71, XB-70 and YF-12 supersonic flight data and found the criteria used for its civil supersonic transport design conservative: Cox & Jackson (1997).)
   - It stays stable in 100 random cases with every estimate wrong by up to 20%, with at least 3 dB and 22.5° of margin.
   - Balance uses 50% of any control's limit or less. **Stated assumption that needs more evidence:** no published number was found. The only one found is from a military draft standard (up to 75% of roll control in sideslip), and military standards are not civilian ones. The FAA's transport rules require that the aircraft can be trimmed and stays controllable when out of trim, including the largest mistrim the autopilot can hold in high-speed cruise (14 CFR 25.161 and 25.255(a)(2)), but they give no share of control. The FAA's flight test guide asks for roll rates adequate for safety "without excessive control force or travel", also with no number (Federal Aviation Administration (2018), AC 25-7D, pp. 5-20 and 5-23).
   - During the 2° pitch command of the surface-limit test, bank changes by 5° or less. In NASA's piloted F-8 oblique-wing simulation, pitch pulses that changed bank by 4° to 5° caused only minor handling problems (Kempel et al. (1988), pp. 10–11). That study had pilots; this one has automatic control.
   - **Also measured, no pass/fail rule:** the largest change in sideways push felt at the centre of gravity (in g) during the same 2° pitch command. In NASA's piloted simulation of the F-8 oblique wing, "all participating pilots objected to the high levels of lateral acceleration encountered in pitch maneuvers", caused mainly by side force changing with angle of attack (Kempel et al. (1988), abstract). No published limit was found, so it is reported for both aircraft, not judged.
7. `aero_tables.py` adds the three kinds of drag: pressure (SU2), friction (formula) and balance.
8. `aero_tables.py` draws a curve through the 4 angles and saves lift and drag tables by Mach number and angle of attack.
9. `aero_tables.py` picks the sweep with the lowest drag at each Mach number, at the lift needed for level flight.
10. **If it fails:** a sweep that needs more than 20° of control movement is marked `CANNOT BALANCE` and is never chosen. Any other failed control rule is reported with the answer. It does not change the fuel numbers, because they use only the balance drag.
11. **Saved:** `results/control`, `results/aero`.
12. **Used by:** Stage 6 (`Baseline.csv` and `Oblique.csv` are RCAIDE's lift and drag tables).

- **Sources:** Alag et al. (1986); Glauert (1927); Tucker (1948); U.S. Department of Defense (1980); Peahl et al. (1986); Mansur et al. (2009); Nagaraja et al. (1998); Cox & Jackson (1997)

# Part D: Confirm, and answer the question

## Stage 5: Check the chosen wing at high resolution

- **Optimizing for:** smallest known error in Stage 4
- **Software:** Gmsh, SU2, Python (`mesh_check.py`, `qualify.py`, `friction_check.py`)
- **Goes in:** the oblique C608 with the chosen wing, at +2°, Mach 0.90 (30° sweep) and Mach 1.40 (60° sweep). The original's runs already exist from Stage 2B
- **Runs:** 8 (4 PC, 4 AWS)

1. Run `sh pc/run_stage.sh 5` (2 runs on the coarse mesh and 2 on the between mesh).
2. Copy `config/wing_shape.json`, `config/mounting_point.json` and `config/winning_wing.json` to AWS. Run `sh aws/run_stage.sh 5` (2 runs on the fine mesh, then 2 with a boundary layer).
3. Copy the AWS results to the PC and run `sh pc/run_stage.sh check 5`.
4. **Pass if** the drag, gap and lift checks of Stage 2B also pass for the chosen wing, with its own low-resolution mesh error and the high-resolution mesh error of Stage 2B.
5. **If it fails:** the choice was made with results that are not accurate enough for this wing. Report it. Then check the second-best wing of Stage 3 in the same way, or fly Stage 4 again at high resolution. Stage 6 stays closed after a failure. Going on needs a written reason, which is reported.
6. **Saved:** `results/stage5`, `results/qualification`.
7. **Used by:** the gate before Stage 6, and Stage 7 (the chosen wing's errors).

- **Sources:** Eça & Hoekstra (2014); Spalart & Allmaras (1992)

## Stage 6: Turn drag into fuel burned

- **Optimizing for:** nothing new. The oblique aircraft flies the lowest-drag sweep at each Mach number, chosen in Stage 4B
- **Software:** RCAIDE, Python (`engine_table.py`, `fly.py`, `check_mission.py`)
- **Goes in:** lift and drag tables; engine table; weight; flight path
- **Runs:** 6 flights

1. Set the aircraft:
   - Starting weight: 11,340 kg, including 200 kg of cargo
   - Oblique wing: 250 kg heavier, for the pivot
   - Fuel limit: 3,946 kg
2. Set the engine, the same for both aircraft:
   - NASA's concept engine for a 55-tonne supersonic aircraft, with no afterburner
   - Intake loss: NASA's wind-tunnel measurement of the real C608 intake (Castner et al., 2018). It keeps 98.5% of the pressure at Mach 0.9, 98% at Mach 1.08 and about 94% at Mach 1.40 (`config/engine.json`, `c608_intake`). The standard military formula (97.8% at Mach 1.40) is used only to check the engine model against NASA's and MIT's engines, which were not behind this intake
   - Sized so the original cruises at Mach 1.40 with 85% of full thrust
3. Set the flight path, 800 statute miles (1,287 km), without takeoff and landing:

| Leg | Mach | Altitude (m) | Rate (m/s) |
|---|---|---|---|
| Climb 1 | 0.50 to 0.80 | 3,000 to 6,000 | 12 |
| Climb 2 | 0.80 to 0.90 | 6,000 to 11,000 | 8 |
| Climb 3 | 0.90 to 1.20 | 11,000 to 13,700 | 8 |
| Climb 4 | 1.20 to 1.40 | 13,700 to 16,215 | 8 |
| Cruise | 1.40 | 16,215 | Level, until the flight totals 800 miles |
| Descent 1 | 1.40 to 1.20 | 16,215 to 13,700 | 8 |
| Descent 2 | 1.20 to 0.90 | 13,700 to 11,000 | 8 |
| Descent 3 | 0.90 to 0.80 | 11,000 to 6,000 | 8 |
| Descent 4 | 0.80 to 0.50 | 6,000 to 3,000 | 8 |

4. Run `sh pc/run_stage.sh 6`.
5. At every point of the flight, RCAIDE:
   - finds the angle of attack where lift balances weight;
   - reads the drag from the table;
   - sets thrust equal to drag plus what climbing and speeding up need;
   - reads the fuel flow for that thrust from the engine table;
   - subtracts the fuel burned from the weight.
6. **No afterburner, and the engine is never made larger to rescue a flight (decision D8).** If full thrust is not enough at Mach 1.40, the aircraft is marked **CANNOT REACH MACH 1.40**, and it flies again at 1.35, 1.30 and so on, down to 0.90. `missions.csv` reports how close it came:
   - the fastest cruise it could hold
   - how much more thrust the Mach 1.40 flight needed (for example "needs 6% more thrust")
   - where it first ran short: the part of the flight, Mach number and altitude
   - how much of the flight was short of thrust
   - the fuel of the slower flight that worked
   - If only one aircraft can reach Mach 1.40, the comparison is not like-for-like, and the report says so.
7. Fly the oblique version again with pivot weights of 0, 125, 375 and 500 kg.
8. `check_mission.py` repeats the fuel calculation without RCAIDE. **Pass:** thrust and fuel flow within 2%, and fuel within 0.5% of the weight lost.
9. **Comes out:** fuel burned (kg), fuel per mile, flight time, thrust, and a record of the whole flight.
10. **If it fails:** Stage 7 stays closed. Find out whether the engine table or the flight is wrong, fix it, and fly Stage 6 again.
11. **Saved:** `results/mission/missions.csv`, `results/mission/independent_checks.csv`, and one file for each flight.
12. **Used by:** Stage 7.

- **Sources:** Clarke et al. (2026); Berton et al. (2020); McBride et al. (2002); Lockheed Martin (n.d.)

## Stage 7: Uncertainty

- **Optimizing for:** confidence in the fuel difference
- **Software:** RCAIDE, Python (`measured_errors.py`, `fly.py`, `uncertainty.py`)
- **Goes in:** errors measured in Stages 1, 2, 2B and 5; everything from Stage 6
- **Runs:** 17 flight cases (26 flights, about 5 to 10 minutes), no new flow runs
- **Method:** the law of propagation of uncertainty of the National Institute of Standards and Technology (Taylor & Kuyatt, 1994, section 5.1 and Appendix A, Eq. A-3)

**Why not 2,000 random flights (Monte Carlo):** a Monte Carlo study would fly both aircraft 2,000 times, 4,000 flights. One flight took 12 to 23 seconds in the rehearsal of 18 December, so that is about 13 to 26 hours on the PC, against 26 flights here. **Measured again on 21 December** (design test, made-up lift and drag tables): the 26 flights of this method, plus 3 flown again at a slower speed, took 375 seconds, about 13 seconds each. 4,000 flights would take about 15 hours, more if many need a slower speed. The solver's time hardly depends on the table values, so this is a fair estimate. NIST's guidelines give the root-sum-of-squares method as the usual way to combine uncertainties, and allow other documented methods as equivalents (Taylor & Kuyatt, 1994, section 5.1). The method here also shows, input by input, how much each error moves the answer, which can be checked by hand. Its limit: it assumes the answer changes in a straight line with each error (section 5.4), so step 5 checks this.

1. Run `sh pc/run_stage.sh 7`.
2. `measured_errors.py` turns the measured errors into one standard deviation each (8 inputs):
   - Shared by both aircraft (they move together): engine fuel flow, weight, F-8 lift error, F-8 and low-against-high drag error
   - Separate for each aircraft: its own lift error and its own drag error (mesh error and low-against-high difference)
   - Fuel flow 1.8%: this study's engine table against MIT's published table (Stage 0). Weight 4%: NASA's weight method was within 4% of a real Boeing 737-200 (Horvath & Wells, 2018)
3. `fly.py --sensitivity` flies:
   - both aircraft once with every input at its normal value
   - then each input moved by +1 and by −1 standard deviation, all others normal. A shared input re-flies both aircraft; an own input re-flies only that aircraft
4. `uncertainty.py` calculates:
   - the difference y = (oblique fuel − original fuel) ÷ original fuel × 100%, from the normal flights
   - each input's share = (y at +1 − y at −1) ÷ 2 (sensitivity coefficient × standard deviation, Eq. A-3)
   - combined standard uncertainty u_c = square root of the sum of the squared shares (section 5.1)
   - expanded uncertainty U = 2 × u_c, about 95% (section 6.5, coverage factor 2). The 95% interval is y − U to y + U
5. **Straight-line check:** for every input, the rise (y at +1 − y) and the fall (y − y at −1) are listed in `uncertainty_shares.csv`. If they differ a lot, report it: the interval is then less reliable. If a nudged input changes the cruise speed of either aircraft (for example, the original can no longer hold Mach 1.40), the straight-line assumption fails: `uncertainty.py` lists those cases and says so in the conclusion.
6. **Read the result:**
   - The whole interval is below zero: the oblique wing burns less fuel.
   - The interval includes zero: no clear difference.
   - The whole interval is above zero: the oblique wing burns more fuel.
   - The two aircraft cruise at different speeds: report it as not a like-for-like comparison.
   - Any flight that does not fly normally: give no conclusion, and report which input caused it.
7. **Saved:** `results/mission/sensitivity.csv`, `results/mission/conclusion.json`, `results/mission/uncertainty_shares.csv`, `results/stage7/error_sources.csv`.
8. **Used by:** the report. `conclusion.json` is the answer to the question.
9. Upload all results to GitHub. Check that no AWS machine is still running.

- **Sources:** Taylor & Kuyatt (1994); Horvath & Wells (2018)

# Every variable recorded

Everything below is saved by the scripts, in plain text (CSV or JSON). Nothing is typed in by hand. The rule is to save more rather than less: a number that is cheap to save is saved even when no pass rule uses it.

## What changes, what is measured, what is held fixed

| Kind | Variables |
|---|---|
| **Changed on purpose (independent)** | Aircraft (original C608 or oblique wing); Mach number; angle of attack; sideslip angle (sideways runs only); oblique wing: sweep angle, aspect ratio, pivot point, airfoil, outline, twist, mounting angle; mesh level; resolution (low: Euler + friction formula; high: RANS) |
| **Measured (dependent)** | Main answer: fuel burned on the 800-mile mission (kg) by each aircraft, and the difference with its 95% interval. Also every aerodynamic, control, engine and mission number listed below |
| **Held fixed (controlled)** | Mission: 800 statute miles, 200 kg cargo, takeoff and landing left out, cruise altitude 16,215 m; the same engine (never enlarged, no afterburner); the same body, tails and intake (NASA's C608 shape); the same software versions and settings (Stage 0); the same mesh rules; the same convergence rules; the same air model (1976 Standard Atmosphere); the same friction formula |

## Every run of the flow solver (`results/runs/<run ID>/`)

| File | Variables |
|---|---|
| `summary.json` | Run ID; computer; status (`CONVERGED`, `NOT_CONVERGED`, `CRASHED`, `INTAKE_WRONG`, `NOT_SYMMETRIC`, `TEST_ONLY`); exit code; steps; density error drop and drop below its peak; lift (CL), drag (CD), side force (CY); rolling, pitching and yawing moments; minutes; threads; peak memory (GB); SU2 version; Python version; mesh file name and SHA-256; settings file SHA-256; the full planned row (aircraft, Mach, angle of attack, sideslip, sweep, aspect ratio, pivot, mesh level, solver, stage) |
| `summary.json`, C608 runs only | Fan face: Mach number, mean total pressure, unevenness, flow through the face |
| `history.csv` | Every step: residuals (absolute and relative) and the six force and moment coefficients |
| `surface_flow.csv` | Every skin point: position, pressure, pressure coefficient (high resolution also skin friction and y+) |
| `run.cfg`, `run.log` | The exact settings and SU2's full screen output |
| High resolution only | Surface and volume flow files for ParaView (positions, solution, pressure, Mach, eddy viscosity, y+) |

## Every mesh (`meshes/<name>.json`)

Gmsh version; build time (minutes); cells; target cells and difference; skin triangles; skin area and its error; enclosed volume and its error; worst cell quality; inverted cells; share of poor cells; faces; left-right skin balance; size factor; edge rule (mm); mean chord; semispan; farfield distance; wing outline lines and length; sharp edges and their cell size; pass or fail of each mesh check.

## Stage by stage

| Stage | File | Variables |
|---|---|---|
| 0 | `results/engine/engine_table.csv`, `engine_checks.csv` | Thrust and fuel flow against Mach, altitude and power; inlet, compressor and turbine temperatures; pressure ratios (nozzle, fan, overall); bypass ratio; airflow; each check against NASA's published engine |
| 0B | `results/verification/pc.csv`, `aws.csv` | Each verification run's lift, drag, time and memory, against the known values |
| 1 | `results/validation/onera_m6/` | At every pressure tap: station, span position, chord position, upper or lower side, tunnel and simulated pressure coefficient and their difference; summary checks |
| 2 | `results/validation/f8_owra/comparison.csv`, `checks.csv` | Per run: Mach, sweep, mesh, angle of attack; lift, drag (pressure, friction, total), pitching and rolling moment, each beside the tunnel value and the difference |
| 1, 2, 2B, 5 | mesh error files | For each quantity: mesh error (95%), order of accuracy, fitted value on an infinitely fine mesh, scatter of the fit |
| 1, 2, 2B, 5 | `results/friction_runs/checks.csv` | Average y+ and the y+ that 95% of the skin stays under, for every RANS run |
| 2B, 5 | `results/qualification/checks.csv` | Low against high resolution: lift, drag (pressure, friction), the difference and whether the ranges overlap |
| 3 | `results/stage3/`, `config/wing_shape.json`, `mounting_point.json`, `winning_wing.json` | Every candidate wing's drag at each step, and the chosen airfoil, outline, twist, mounting angle, pivot, aspect ratio |
| 4 | `results/stage4/repeat_check.csv` | Repeat run against the first: lift and drag difference |
| 4B | `results/control/control_checks.csv` | For each aircraft, Mach and sweep: rolling, pitching and yawing before balancing; angle of attack for level flight; every surface position; bank needed to cancel side force; largest balance deflection as a share of its limit; drag added by balancing; static margin; weathercock stability; roll against sideslip; how fast the uncontrolled aircraft drifts; stability with control; pitch damping; side-motion damping, frequency and their product; roll response time; gain and phase margin; the same in 100 cases with wrong estimates; bank, pitch and sideslip caused by each command; the 20° bank and 2° pitch tests with surface limits: angle reached, largest surface position, largest bank change, largest change in sideways push (g) |
| 4B | `results/aero/` | Lift and drag tables (pressure, friction, balance and total drag) by Mach and angle of attack; for each Mach: lift needed, angle, drag, lift-to-drag ratio, largest surface share, `NO TRIM` or `CANNOT BALANCE`, the chosen sweep |
| 6 | `results/mission/missions.csv` | For each flight: result flag, top Mach, fuel burned (kg), minutes, miles, cruise altitude, highest throttle, lowest and highest angle of attack, energy balance error; when the engine falls short: by how much, where it starts (leg, Mach, altitude) and the share of the flight |
| 6 | one file for each flight | Every time point: leg, time, distance, altitude, Mach, speed, dynamic pressure, angle of attack, lift, drag, mass, throttle, lowest allowed throttle, thrust, fuel flow, whether the solver converged |
| 6 | `results/mission/independent_checks.csv` | Each flight against the hand calculation: difference, limit, pass or fail |
| 7 | `results/mission/sensitivity.csv`, `uncertainty_shares.csv`, `conclusion.json`, `results/stage7/error_sources.csv` | Every nudged flight; each input's share of the uncertainty, its rise and fall; whether a nudge changed cruise speed; the error sizes used and where each came from; the final fuel difference with its 95% interval and the conclusion |

## Kept for auditing

Every planned run (`runs/planned/`), every downloaded file with its SHA-256 (`docs/downloads_log.csv`), every change with its time and reason (`docs/14_Change_Log.md`), and the gate results that allowed each stage to start.

# Full run matrix

## The design

**Question:** does the oblique C608 burn less fuel than the original on the 800-mile flight? **Measured result:** fuel difference in % (Stages 6 and 7).

| Factor | Levels | Where |
|---|---|---|
| Aircraft | Original C608; oblique C608 | Every stage on the C608 |
| Mach number (with its altitude) | 0.40 (3,000 m); 0.50 (3,000 m); 0.80 (6,000 m); 0.90 (11,000 m); 0.95 (11,000 m); 1.05 (11,000 m); 1.10 (11,000 m); 1.20 (13,700 m); 1.40 (16,215 m) | Stage 4 |
| Oblique sweep (°) | 0, 15, 30, 45, 60, depending on speed (see the grid) | Stage 4 |
| Angle of attack (°) | −2, 0, +2, +4 | Every condition of Stages 3 and 4 |
| Sideslip (°) | 0; 2 at +2° for the balance check | Stage 4 |
| Aspect ratio | 0.5, 1, 2, 3, 4, 5, 6, 7, 8, 8.5, 9, 9.5, 10, 10.5, 11, 11.5, 12, 13, 14, 16, 18, 20 | Stage 3 |
| Pivot (% of the center chord) | 50, 60, 75 | Stage 3 |
| Wing shape | airfoil, outline, twist, mounting angle | Stage 3 |
| Resolution | low (Euler + friction formula, PC); high (RANS with boundary layer, AWS) | Stages 1, 2, 2B, 5 |
| Mesh | coarse, between, medium, fine (extra-fine on the ONERA wing); four boundary-layer meshes for the high resolution | Mesh tests |

**Controlled (the same for both aircraft):** engine, start weight 11,340 kg, 200 kg cargo, 800 statute miles, flight path and climb rates, balance point, control surfaces and limits, mesh rules, SU2 settings, finishing rule.

**Fixed by Stage 3, not a factor in Stage 4:** the oblique wing's aspect ratio, pivot and shape. Stage 3 chooses one wing ("Chosen" in the tables below); every Stage 4 and 5 run of the oblique C608 uses it.

### Main grid, Stage 4 (low resolution, runs per cell = angles of attack)

| Phase | Mach | Altitude (m) | Original C608 | Oblique, 0° sweep | Oblique, 15° sweep | Oblique, 30° sweep | Oblique, 45° sweep | Oblique, 60° sweep |
|---|---|---|---|---|---|---|---|---|
| Approach (reported only) | 0.40 | 3,000 | 4 | 4 | 4 | 4 | – | – |
| Initial climb | 0.50 | 3,000 | 4 | 4 | 4 | 4 | – | – |
| Climb and descent | 0.80 | 6,000 | 4 | 4 | 4 | 4 | 4 | – |
| Subsonic cruise | 0.90 | 11,000 | 4 | 4 | 4 | 4 | 4 | 4 |
| Transonic | 0.95 | 11,000 | 4 | 4 | – | 4 | 4 | 4 |
| Transonic | 1.05 | 11,000 | 4 | 4 | – | 4 | 4 | 4 |
| Transonic | 1.10 | 11,000 | 4 | 4 | – | 4 | 4 | 4 |
| Supersonic acceleration | 1.20 | 13,700 | 4 | 4 | – | 4 | 4 | 4 |
| Supersonic cruise | 1.40 | 16,215 | 4 | 4 | – | 4 | 4 | 4 |

176 runs in this grid (the original C608 runs come from Stage 2B where it already flies them). "–" = that sweep is not flown at that speed (decision D3: every sweep from the draft plus the added ones). Sideslip and repeat runs are in Matrices B and C.

### Runs per resolution

| Stage | Low (Euler, PC) | Euler mesh check (AWS) | High (RANS, AWS) | Total |
|---|---|---|---|---|
| 1 | 6 | 0 | 4 | 10 |
| 2 | 11 | 1 | 6 | 18 |
| 2B | 57 | 4 | 22 | 83 |
| 3 | 204 | 0 | 0 | 204 |
| 4 | 157 | 0 | 0 | 157 |
| 5 | 4 | 2 | 2 | 8 |
| **Total** | **439** | **7** | **34** | **480** |

Copies (the same run used twice, flown once): 8.

### Runs added only if a check fails (Stage 2B swap)

| If this happens | Extra runs (PC) | Extra runs (AWS) |
|---|---|---|
| Mach 0.50 fails in Stage 2B | 0 | 18 |
| Mach 0.80 fails | 0 | 21 |
| Mach 1.20 fails | 0 | 21 |
| Mach 1.05 fails (0.95, 1.05 and 1.10 are swapped together) | 0 | 63 |
| Aspect ratio 1 fails | 3 | 1 |
| Aspect ratio 20 fails | 3 | 1 |

If Mach 0.90 or 1.40 fails, the low resolution has failed for the whole study: Stages 3 and 4 stop (Stage 2B, step 4).

Each row is one condition. Runs = wings × angles × repeats. The number in brackets is the step of Stage 3. "Copied" means the same run was already flown in Stage 3, so it takes no time. The same list, with one row for each run, is in `runs/planned/experiment_matrix.csv`.

## Matrix A: Does the software match real measurements? (Stages 1 and 2)

Every condition was measured in a wind tunnel.

| Run in stage | Computer | Aircraft | Resolution | Mesh | Mach | Altitude (m) | Sweep (°) | Angles of attack (°) | Sideslip (°) | Wing shape | Aspect ratio | Pivot (%) | Runs |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | PC | ONERA M6 wing | Low (Euler) | SU2's own | 0.8395 | Wind tunnel | 30 (fixed) | +3.06 | 0 | – | – | – | 1 |
| 1 | PC | ONERA M6 wing | Low (Euler) | Coarse | 0.8395 | Wind tunnel | 30 (fixed) | +3.06 | 0 | – | – | – | 1 |
| 1 | PC | ONERA M6 wing | Low (Euler) | Between | 0.8395 | Wind tunnel | 30 (fixed) | +3.06 | 0 | – | – | – | 1 |
| 1 | PC | ONERA M6 wing | Low (Euler) | Medium | 0.8395 | Wind tunnel | 30 (fixed) | +3.06 | 0 | – | – | – | 1 |
| 1 | PC | ONERA M6 wing | Low (Euler) | Fine | 0.8395 | Wind tunnel | 30 (fixed) | +3.06 | 0 | – | – | – | 1 |
| 1 | PC | ONERA M6 wing | Low (Euler) | Extra-fine | 0.8395 | Wind tunnel | 30 (fixed) | +3.06 | 0 | – | – | – | 1 |
| 1 | AWS | ONERA M6 wing | High (RANS) | Boundary layer, coarse skin | 0.8395 | Wind tunnel | 30 (fixed) | +3.06 | 0 | – | – | – | 1 |
| 1 | AWS | ONERA M6 wing | High (RANS) | Boundary layer, between skin | 0.8395 | Wind tunnel | 30 (fixed) | +3.06 | 0 | – | – | – | 1 |
| 1 | AWS | ONERA M6 wing | High (RANS) | Boundary layer | 0.8395 | Wind tunnel | 30 (fixed) | +3.06 | 0 | – | – | – | 1 |
| 1 | AWS | ONERA M6 wing | High (RANS) | Boundary layer, fine skin | 0.8395 | Wind tunnel | 30 (fixed) | +3.06 | 0 | – | – | – | 1 |
| 2 | PC | F-8 model | Low (Euler) | Medium | 1.40 | Wind tunnel | 60 | +0.06, +1.99, +4.06 | 0 | – | – | – | 3 |
| 2 | PC | F-8 model | Low (Euler) | Medium | 1.20 | Wind tunnel | 45 | −0.04, +2, +3.85 | 0 | – | – | – | 3 |
| 2 | PC | F-8 model | Low (Euler) | Medium | 0.80 | Wind tunnel | 30 | −1.92, +0.11, +2.33 | 0 | – | – | – | 3 |
| 2 | PC | F-8 model | Low (Euler) | Coarse | 1.40 | Wind tunnel | 60 | +1.99 | 0 | – | – | – | 1 |
| 2 | PC | F-8 model | Low (Euler) | Between | 1.40 | Wind tunnel | 60 | +1.99 | 0 | – | – | – | 1 |
| 2 | AWS | F-8 model | Euler, mesh check | Fine | 1.40 | Wind tunnel | 60 | +1.99 | 0 | – | – | – | 1 |
| 2 | AWS | F-8 model | High (RANS) | Boundary layer | 1.40 | Wind tunnel | 60 | +1.99 | 0 | – | – | – | 1 |
| 2 | AWS | F-8 model | High (RANS) | Boundary layer | 1.20 | Wind tunnel | 45 | +2 | 0 | – | – | – | 1 |
| 2 | AWS | F-8 model | High (RANS) | Boundary layer | 0.80 | Wind tunnel | 30 | +2.33 | 0 | – | – | – | 1 |
| 2 | AWS | F-8 model | High (RANS) | Boundary layer, coarse skin | 1.40 | Wind tunnel | 60 | +1.99 | 0 | – | – | – | 1 |
| 2 | AWS | F-8 model | High (RANS) | Boundary layer, between skin | 1.40 | Wind tunnel | 60 | +1.99 | 0 | – | – | – | 1 |
| 2 | AWS | F-8 model | High (RANS) | Boundary layer, fine skin | 1.40 | Wind tunnel | 60 | +1.99 | 0 | – | – | – | 1 |
| **Total** | | | | | | | | | | | | | **28** |

## Matrix B: Is the low resolution good enough on this aircraft? (Stage 2B)

Low and high resolution fly the same conditions. The hard cases are Mach 1.05, +4°, and aspect ratios 1 and 20. The rest is regular flight.

| Run in stage | Computer | Aircraft | Resolution | Mesh | Mach | Altitude (m) | Sweep (°) | Angles of attack (°) | Sideslip (°) | Wing shape | Aspect ratio | Pivot (%) | Runs |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2B | PC | Oblique C608 | Low (Euler) | Medium | 1.05 | 11,000 | 45 | 0, +2, +4 | 0 | Starting wing | 10 | 60 | 3 |
| 2B | PC | Oblique C608 | Low (Euler) | Medium | 1.20 | 13,700 | 45 | 0, +2, +4 | 0 | Starting wing | 10 | 60 | 3 |
| 2B | PC | Oblique C608 | Low (Euler) | Medium | 0.90 | 11,000 | 30 | 0, +2, +4 | 0 | Starting wing | 10 | 60 | 3 |
| 2B | PC | Oblique C608 | Low (Euler) | Medium | 0.80 | 6,000 | 30 | 0, +2, +4 | 0 | Starting wing | 10 | 60 | 3 |
| 2B | PC | Oblique C608 | Low (Euler) | Medium | 0.50 | 3,000 | 0 | 0, +2, +4 | 0 | Starting wing | 10 | 60 | 3 |
| 2B | PC | Oblique C608 | Low (Euler) | Medium | 1.40 | 16,215 | 60 | 0, +2, +4 | 0 | Starting wing | 1 | 60 | 3 |
| 2B | PC | Oblique C608 | Low (Euler) | Medium | 1.40 | 16,215 | 60 | 0, +2, +4 | 0 | Starting wing | 20 | 60 | 3 |
| 2B | PC | Original C608 | Low (Euler) | Coarse | 0.90 | 11,000 | Fixed | +2 | 0 | – | – | – | 1 |
| 2B | PC | Original C608 | Low (Euler) | Between | 0.90 | 11,000 | Fixed | +2 | 0 | – | – | – | 1 |
| 2B | AWS | Original C608 | Euler, mesh check | Fine | 0.90 | 11,000 | Fixed | +2 | 0 | – | – | – | 1 |
| 2B | PC | Oblique C608 | Low (Euler) | Coarse | 0.90 | 11,000 | 30 | +2 | 0 | Starting wing | 10 | 60 | 1 |
| 2B | PC | Oblique C608 | Low (Euler) | Between | 0.90 | 11,000 | 30 | +2 | 0 | Starting wing | 10 | 60 | 1 |
| 2B | AWS | Oblique C608 | Euler, mesh check | Fine | 0.90 | 11,000 | 30 | +2 | 0 | Starting wing | 10 | 60 | 1 |
| 2B | PC | Original C608 | Low (Euler) | Coarse | 1.40 | 16,215 | Fixed | +2 | 0 | – | – | – | 1 |
| 2B | PC | Original C608 | Low (Euler) | Between | 1.40 | 16,215 | Fixed | +2 | 0 | – | – | – | 1 |
| 2B | AWS | Original C608 | Euler, mesh check | Fine | 1.40 | 16,215 | Fixed | +2 | 0 | – | – | – | 1 |
| 2B | PC | Oblique C608 | Low (Euler) | Coarse | 1.40 | 16,215 | 60 | +2 | 0 | Starting wing | 10 | 60 | 1 |
| 2B | PC | Oblique C608 | Low (Euler) | Between | 1.40 | 16,215 | 60 | +2 | 0 | Starting wing | 10 | 60 | 1 |
| 2B | AWS | Oblique C608 | Euler, mesh check | Fine | 1.40 | 16,215 | 60 | +2 | 0 | Starting wing | 10 | 60 | 1 |
| 2B | AWS | Original C608 | High (RANS) | Boundary layer | 1.05 | 11,000 | Fixed | +2 | 0 | – | – | – | 1 |
| 2B | AWS | Oblique C608 | High (RANS) | Boundary layer | 1.05 | 11,000 | 45 | +2 | 0 | Starting wing | 10 | 60 | 1 |
| 2B | AWS | Original C608 | High (RANS) | Boundary layer | 1.40 | 16,215 | Fixed | +4, +2 | 0 | – | – | – | 2 |
| 2B | AWS | Oblique C608 | High (RANS) | Boundary layer | 1.40 | 16,215 | 60 | +4, +2 | 0 | Starting wing | 10 | 60 | 2 |
| 2B | AWS | Oblique C608 | High (RANS) | Boundary layer | 1.40 | 16,215 | 60 | +2 | 0 | Starting wing | 1 | 60 | 1 |
| 2B | AWS | Oblique C608 | High (RANS) | Boundary layer | 1.40 | 16,215 | 60 | +2 | 0 | Starting wing | 20 | 60 | 1 |
| 2B | AWS | Original C608 | High (RANS) | Boundary layer | 1.20 | 13,700 | Fixed | +2 | 0 | – | – | – | 1 |
| 2B | AWS | Oblique C608 | High (RANS) | Boundary layer | 1.20 | 13,700 | 45 | +2 | 0 | Starting wing | 10 | 60 | 1 |
| 2B | AWS | Original C608 | High (RANS) | Boundary layer | 0.90 | 11,000 | Fixed | +2 | 0 | – | – | – | 1 |
| 2B | AWS | Oblique C608 | High (RANS) | Boundary layer | 0.90 | 11,000 | 30 | +2 | 0 | Starting wing | 10 | 60 | 1 |
| 2B | AWS | Original C608 | High (RANS) | Boundary layer | 0.80 | 6,000 | Fixed | +2 | 0 | – | – | – | 1 |
| 2B | AWS | Oblique C608 | High (RANS) | Boundary layer | 0.80 | 6,000 | 30 | +2 | 0 | Starting wing | 10 | 60 | 1 |
| 2B | AWS | Original C608 | High (RANS) | Boundary layer | 0.50 | 3,000 | Fixed | +2 | 0 | – | – | – | 1 |
| 2B | AWS | Oblique C608 | High (RANS) | Boundary layer | 0.50 | 3,000 | 0 | +2 | 0 | Starting wing | 10 | 60 | 1 |
| 2B | AWS | Original C608 | High (RANS) | Boundary layer, coarse skin | 1.40 | 16,215 | Fixed | +2 | 0 | – | – | – | 1 |
| 2B | AWS | Original C608 | High (RANS) | Boundary layer, between skin | 1.40 | 16,215 | Fixed | +2 | 0 | – | – | – | 1 |
| 2B | AWS | Original C608 | High (RANS) | Boundary layer, fine skin | 1.40 | 16,215 | Fixed | +2 | 0 | – | – | – | 1 |
| 2B | AWS | Oblique C608 | High (RANS) | Boundary layer, coarse skin | 1.40 | 16,215 | 60 | +2 | 0 | Starting wing | 10 | 60 | 1 |
| 2B | AWS | Oblique C608 | High (RANS) | Boundary layer, between skin | 1.40 | 16,215 | 60 | +2 | 0 | Starting wing | 10 | 60 | 1 |
| 2B | AWS | Oblique C608 | High (RANS) | Boundary layer, fine skin | 1.40 | 16,215 | 60 | +2 | 0 | Starting wing | 10 | 60 | 1 |
| 2B | PC | Oblique C608 | Low (Euler) | Medium | 1.40 | 16,215 | 60 | −2, 0, +2, +4 | 0 | Starting wing | 10 | 60 | 4 |
| 2B | PC | Original C608 | Low (Euler) | Medium | 0.50 | 3,000 | Fixed | −2, 0, +2, +4 | 0 | – | – | – | 4 |
| 2B | PC | Original C608 | Low (Euler) | Medium | 0.80 | 6,000 | Fixed | −2, 0, +2, +4 | 0 | – | – | – | 4 |
| 2B | PC | Original C608 | Low (Euler) | Medium | 0.90 | 11,000 | Fixed | −2, 0, +2, +4 | 0 | – | – | – | 4 |
| 2B | PC | Original C608 | Low (Euler) | Medium | 1.05 | 11,000 | Fixed | −2, 0, +2, +4 | 0 | – | – | – | 4 |
| 2B | PC | Original C608 | Low (Euler) | Medium | 1.20 | 13,700 | Fixed | −2, 0, +2, +4 | 0 | – | – | – | 4 |
| 2B | PC | Original C608 | Low (Euler) | Medium | 1.40 | 16,215 | Fixed | −2, 0, +2, +4 | 0 | – | – | – | 4 |
| **Total** | | | | | | | | | | | | | **83** |

## Matrix C: The experiment (Stages 3 and 4)

All at low resolution, on the PC. The original C608 at Mach 0.50, 0.80, 0.90, 1.05, 1.20 and 1.40 is in Matrix B, because Stage 2B already flies it.

| Run in stage | Computer | Aircraft | Resolution | Mesh | Mach | Altitude (m) | Sweep (°) | Angles of attack (°) | Sideslip (°) | Wing shape | Aspect ratio | Pivot (%) | Runs |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 3 (5a) | PC | Oblique C608 | Low (Euler) | Medium | 1.40 | 16,215 | 60 | −2, 0, +2, +4 | 0 | Airfoil SC(2) | 10 | 60 | 4 |
| 3 (5b) | PC | Oblique C608 | Low (Euler) | Medium | 1.40 | 16,215 | 60 | −2, 0, +2, +4 | 0 | Ellipse | 10 | 60 | 4 |
| 3 (5c) | PC | Oblique C608 | Low (Euler) | Medium | 1.40 | 16,215 | 60 | −2, 0, +2, +4 | 0 | No twist | 10 | 60 | 4 |
| 3 (5c) | PC | Oblique C608 | Low (Euler) | Medium | 1.40 | 16,215 | 60 | −2, 0, +2, +4 | 0 | Twist −2° to +1° | 10 | 60 | 4 |
| 3 (5d) | PC | Oblique C608 | Low (Euler) | Medium | 1.40 | 16,215 | 60 | −2, 0, +2, +4 | 0 | Mounted at 2° | 10 | 60 | 4 |
| 3 (5d) | PC | Oblique C608 | Low (Euler) | Medium | 1.40 | 16,215 | 60 | −2, 0, +2, +4 | 0 | Mounted at 4° | 10 | 60 | 4 |
| 3 (6) | PC | Oblique C608 | Low (Euler) | Medium | 1.40 | 16,215 | 60 | −2, 0, +2, +4 | 0 | Shaped wing | 10 | 50 | 4 |
| 3 (6) | PC | Oblique C608 | Low (Euler) | Medium | 1.40 | 16,215 | 60 | −2, 0, +2, +4 | 0 | Shaped wing | 10 | 75 | 4 |
| 3 (7) | PC | Oblique C608 | Low (Euler) | Medium | 1.40 | 16,215 | 60 | −2, 0, +2, +4 | 0 | Shaped wing | 0.5, 1, 2, 3, 4, 5, 6, 7, 8, 8.5, 9, 9.5, 10.5, 11, 11.5, 12, 13, 14, 16, 18, 20 | Chosen | 84 |
| 3 (8) | PC | Oblique C608 | Low (Euler) | Medium | 0.90 | 11,000 | 30 | −2, 0, +2, +4 | 0 | Shaped wing | 0.5, 1, 2, 3, 4, 5, 6, 7, 8, 8.5, 9, 9.5, 10, 10.5, 11, 11.5, 12, 13, 14, 16, 18, 20 | Chosen | 88 |
| 4 | PC | Oblique C608 | Low (Euler) | Medium | 0.50 | 3,000 | 0 | −2, 0, +2, +4 | 0 | Chosen | Chosen | Chosen | 4 |
| 4 | PC | Oblique C608 | Low (Euler) | Medium | 0.50 | 3,000 | 15 | −2, 0, +2, +4 | 0 | Chosen | Chosen | Chosen | 4 |
| 4 | PC | Oblique C608 | Low (Euler) | Medium | 0.50 | 3,000 | 30 | −2, 0, +2, +4 | 0 | Chosen | Chosen | Chosen | 4 |
| 4 | PC | Original C608 | Low (Euler) | Medium | 0.50 | 3,000 | Fixed | +2 | 2 | – | – | – | 1 |
| 4 | PC | Oblique C608 | Low (Euler) | Medium | 0.80 | 6,000 | 0 | −2, 0, +2, +4 | 0 | Chosen | Chosen | Chosen | 4 |
| 4 | PC | Oblique C608 | Low (Euler) | Medium | 0.80 | 6,000 | 15 | −2, 0, +2, +4 | 0 | Chosen | Chosen | Chosen | 4 |
| 4 | PC | Oblique C608 | Low (Euler) | Medium | 0.80 | 6,000 | 30 | −2, 0, +2, +4 | 0 | Chosen | Chosen | Chosen | 4 |
| 4 | PC | Oblique C608 | Low (Euler) | Medium | 0.80 | 6,000 | 45 | −2, 0, +2, +4 | 0 | Chosen | Chosen | Chosen | 4 |
| 4 | PC | Original C608 | Low (Euler) | Medium | 0.80 | 6,000 | Fixed | +2 | 2 | – | – | – | 1 |
| 4 | PC | Oblique C608 | Low (Euler) | Medium | 0.90 | 11,000 | 0 | −2, 0, +2, +4 | 0 | Chosen | Chosen | Chosen | 4 |
| 4 | PC | Oblique C608 | Low (Euler) | Medium | 0.90 | 11,000 | 15 | −2, 0, +2, +4 | 0 | Chosen | Chosen | Chosen | 4 |
| 4 | PC | Oblique C608 | Low (Euler) | Medium | 0.90 | 11,000 | 30 | −2, 0, +2, +4 | 0 | Chosen | Chosen | Chosen | 4 (copied) |
| 4 | PC | Oblique C608 | Low (Euler) | Medium | 0.90 | 11,000 | 45 | −2, 0, +2, +4 | 0 | Chosen | Chosen | Chosen | 4 |
| 4 | PC | Oblique C608 | Low (Euler) | Medium | 0.90 | 11,000 | 60 | −2, 0, +2, +4 | 0 | Chosen | Chosen | Chosen | 4 |
| 4 | PC | Original C608 | Low (Euler) | Medium | 0.90 | 11,000 | Fixed | +2 | 2 | – | – | – | 1 |
| 4 | PC | Original C608 | Low (Euler) | Medium | 0.95 | 11,000 | Fixed | −2, 0, +2, +4 | 0 | – | – | – | 4 |
| 4 | PC | Oblique C608 | Low (Euler) | Medium | 0.95 | 11,000 | 0 | −2, 0, +2, +4 | 0 | Chosen | Chosen | Chosen | 4 |
| 4 | PC | Oblique C608 | Low (Euler) | Medium | 0.95 | 11,000 | 30 | −2, 0, +2, +4 | 0 | Chosen | Chosen | Chosen | 4 |
| 4 | PC | Oblique C608 | Low (Euler) | Medium | 0.95 | 11,000 | 45 | −2, 0, +2, +4 | 0 | Chosen | Chosen | Chosen | 4 |
| 4 | PC | Oblique C608 | Low (Euler) | Medium | 0.95 | 11,000 | 60 | −2, 0, +2, +4 | 0 | Chosen | Chosen | Chosen | 4 |
| 4 | PC | Original C608 | Low (Euler) | Medium | 0.95 | 11,000 | Fixed | +2 | 2 | – | – | – | 1 |
| 4 | PC | Oblique C608 | Low (Euler) | Medium | 1.05 | 11,000 | 0 | −2, 0, +2, +4 | 0 | Chosen | Chosen | Chosen | 4 |
| 4 | PC | Oblique C608 | Low (Euler) | Medium | 1.05 | 11,000 | 30 | −2, 0, +2, +4 | 0 | Chosen | Chosen | Chosen | 4 |
| 4 | PC | Oblique C608 | Low (Euler) | Medium | 1.05 | 11,000 | 45 | −2, 0, +2, +4 | 0 | Chosen | Chosen | Chosen | 4 |
| 4 | PC | Oblique C608 | Low (Euler) | Medium | 1.05 | 11,000 | 60 | −2, 0, +2, +4 | 0 | Chosen | Chosen | Chosen | 4 |
| 4 | PC | Original C608 | Low (Euler) | Medium | 1.05 | 11,000 | Fixed | +2 | 2 | – | – | – | 1 |
| 4 | PC | Original C608 | Low (Euler) | Medium | 1.10 | 11,000 | Fixed | −2, 0, +2, +4 | 0 | – | – | – | 4 |
| 4 | PC | Oblique C608 | Low (Euler) | Medium | 1.10 | 11,000 | 0 | −2, 0, +2, +4 | 0 | Chosen | Chosen | Chosen | 4 |
| 4 | PC | Oblique C608 | Low (Euler) | Medium | 1.10 | 11,000 | 30 | −2, 0, +2, +4 | 0 | Chosen | Chosen | Chosen | 4 |
| 4 | PC | Oblique C608 | Low (Euler) | Medium | 1.10 | 11,000 | 45 | −2, 0, +2, +4 | 0 | Chosen | Chosen | Chosen | 4 |
| 4 | PC | Oblique C608 | Low (Euler) | Medium | 1.10 | 11,000 | 60 | −2, 0, +2, +4 | 0 | Chosen | Chosen | Chosen | 4 |
| 4 | PC | Original C608 | Low (Euler) | Medium | 1.10 | 11,000 | Fixed | +2 | 2 | – | – | – | 1 |
| 4 | PC | Oblique C608 | Low (Euler) | Medium | 1.20 | 13,700 | 0 | −2, 0, +2, +4 | 0 | Chosen | Chosen | Chosen | 4 |
| 4 | PC | Oblique C608 | Low (Euler) | Medium | 1.20 | 13,700 | 30 | −2, 0, +2, +4 | 0 | Chosen | Chosen | Chosen | 4 |
| 4 | PC | Oblique C608 | Low (Euler) | Medium | 1.20 | 13,700 | 45 | −2, 0, +2, +4 | 0 | Chosen | Chosen | Chosen | 4 |
| 4 | PC | Oblique C608 | Low (Euler) | Medium | 1.20 | 13,700 | 60 | −2, 0, +2, +4 | 0 | Chosen | Chosen | Chosen | 4 |
| 4 | PC | Original C608 | Low (Euler) | Medium | 1.20 | 13,700 | Fixed | +2 | 2 | – | – | – | 1 |
| 4 | PC | Oblique C608 | Low (Euler) | Medium | 1.40 | 16,215 | 0 | −2, 0, +2, +4 | 0 | Chosen | Chosen | Chosen | 4 |
| 4 | PC | Oblique C608 | Low (Euler) | Medium | 1.40 | 16,215 | 30 | −2, 0, +2, +4 | 0 | Chosen | Chosen | Chosen | 4 |
| 4 | PC | Oblique C608 | Low (Euler) | Medium | 1.40 | 16,215 | 45 | −2, 0, +2, +4 | 0 | Chosen | Chosen | Chosen | 4 |
| 4 | PC | Oblique C608 | Low (Euler) | Medium | 1.40 | 16,215 | 60 | −2, 0, +2, +4 | 0 | Chosen | Chosen | Chosen | 4 (copied) |
| 4 | PC | Original C608 | Low (Euler) | Medium | 1.40 | 16,215 | Fixed | +2 | 2 | – | – | – | 1 |
| 4 | PC | Original C608 | Low (Euler) | Medium | 0.40 | 3,000 | Fixed | −2, 0, +2, +4 | 0 | – | – | – | 4 |
| 4 | PC | Oblique C608 | Low (Euler) | Medium | 0.40 | 3,000 | 0 | −2, 0, +2, +4 | 0 | Chosen | Chosen | Chosen | 4 |
| 4 | PC | Oblique C608 | Low (Euler) | Medium | 0.40 | 3,000 | 15 | −2, 0, +2, +4 | 0 | Chosen | Chosen | Chosen | 4 |
| 4 | PC | Oblique C608 | Low (Euler) | Medium | 0.40 | 3,000 | 30 | −2, 0, +2, +4 | 0 | Chosen | Chosen | Chosen | 4 |
| 4 | PC | Original C608 | Low (Euler) | Medium | 0.40 | 3,000 | Fixed | +2 | 2 | – | – | – | 1 |
| 4 | PC | Oblique C608 | Low (Euler) | Medium | 0.50 | 3,000 | 30 | +2 | 2 | Chosen | Chosen | Chosen | 1 |
| 4 | PC | Oblique C608 | Low (Euler) | Medium | 0.90 | 11,000 | 30 | +2 | 2 | Chosen | Chosen | Chosen | 1 |
| 4 | PC | Oblique C608 | Low (Euler) | Medium | 1.40 | 16,215 | 60 | +2 | 2 | Chosen | Chosen | Chosen | 1 |
| 4 | PC | Original C608, 2 repeats | Low (Euler) | Medium | 1.40 | 16,215 | Fixed | 0 | 0 | – | – | – | 1 |
| **Total** | | | | | | | | | | | | | **361** |

## Matrix D: High-resolution check of the chosen wing (Stage 5)

The original C608 was already flown at high resolution in Stage 2B.

| Run in stage | Computer | Aircraft | Resolution | Mesh | Mach | Altitude (m) | Sweep (°) | Angles of attack (°) | Sideslip (°) | Wing shape | Aspect ratio | Pivot (%) | Runs |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 5 | PC | Oblique C608 | Low (Euler) | Coarse | 0.90 | 11,000 | 30 | +2 | 0 | Chosen | Chosen | Chosen | 1 |
| 5 | PC | Oblique C608 | Low (Euler) | Between | 0.90 | 11,000 | 30 | +2 | 0 | Chosen | Chosen | Chosen | 1 |
| 5 | AWS | Oblique C608 | Euler, mesh check | Fine | 0.90 | 11,000 | 30 | +2 | 0 | Chosen | Chosen | Chosen | 1 |
| 5 | AWS | Oblique C608 | High (RANS) | Boundary layer | 0.90 | 11,000 | 30 | +2 | 0 | Chosen | Chosen | Chosen | 1 |
| 5 | PC | Oblique C608 | Low (Euler) | Coarse | 1.40 | 16,215 | 60 | +2 | 0 | Chosen | Chosen | Chosen | 1 |
| 5 | PC | Oblique C608 | Low (Euler) | Between | 1.40 | 16,215 | 60 | +2 | 0 | Chosen | Chosen | Chosen | 1 |
| 5 | AWS | Oblique C608 | Euler, mesh check | Fine | 1.40 | 16,215 | 60 | +2 | 0 | Chosen | Chosen | Chosen | 1 |
| 5 | AWS | Oblique C608 | High (RANS) | Boundary layer | 1.40 | 16,215 | 60 | +2 | 0 | Chosen | Chosen | Chosen | 1 |
| **Total** | | | | | | | | | | | | | **8** |

## Every run, one row each

Numbered in the order the stages run. The run ID is the folder name in `results/runs`.

| # | Run ID | Stage | Computer | Aircraft | Solver | Mesh | Mach | Sweep (°) | Angle (°) | Sideslip (°) | Aspect ratio | Pivot (%) | Copy of |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 1\_ONERA\_M0.84\_A+3.06\_tutorial | 1 | PC | ONERA M6 wing | Euler | SU2's own | 0.8395 | – | +3.06 | 0 | – | – | – |
| 2 | 1\_ONERA\_M0.84\_A+3.06\_coarse | 1 | PC | ONERA M6 wing | Euler | Coarse | 0.8395 | – | +3.06 | 0 | – | – | – |
| 3 | 1\_ONERA\_M0.84\_A+3.06\_between | 1 | PC | ONERA M6 wing | Euler | Between | 0.8395 | – | +3.06 | 0 | – | – | – |
| 4 | 1\_ONERA\_M0.84\_A+3.06\_medium | 1 | PC | ONERA M6 wing | Euler | Medium | 0.8395 | – | +3.06 | 0 | – | – | – |
| 5 | 1\_ONERA\_M0.84\_A+3.06\_fine | 1 | PC | ONERA M6 wing | Euler | Fine | 0.8395 | – | +3.06 | 0 | – | – | – |
| 6 | 1\_ONERA\_M0.84\_A+3.06\_extrafine | 1 | PC | ONERA M6 wing | Euler | Extra-fine | 0.8395 | – | +3.06 | 0 | – | – | – |
| 7 | 1\_ONERA\_M0.84\_A+3.06\_rans\_coarse | 1 | AWS | ONERA M6 wing | RANS | Boundary layer, coarse skin | 0.8395 | – | +3.06 | 0 | – | – | – |
| 8 | 1\_ONERA\_M0.84\_A+3.06\_rans\_between | 1 | AWS | ONERA M6 wing | RANS | Boundary layer, between skin | 0.8395 | – | +3.06 | 0 | – | – | – |
| 9 | 1\_ONERA\_M0.84\_A+3.06\_rans | 1 | AWS | ONERA M6 wing | RANS | Boundary layer | 0.8395 | – | +3.06 | 0 | – | – | – |
| 10 | 1\_ONERA\_M0.84\_A+3.06\_rans\_fine | 1 | AWS | ONERA M6 wing | RANS | Boundary layer, fine skin | 0.8395 | – | +3.06 | 0 | – | – | – |
| 11 | 2\_F8\_S60\_M1.40\_A+0.06\_medium | 2 | PC | F-8 model | Euler | Medium | 1.4 | 60 | +0.06 | 0 | – | – | – |
| 12 | 2\_F8\_S60\_M1.40\_A+1.99\_medium | 2 | PC | F-8 model | Euler | Medium | 1.4 | 60 | +1.99 | 0 | – | – | – |
| 13 | 2\_F8\_S60\_M1.40\_A+4.06\_medium | 2 | PC | F-8 model | Euler | Medium | 1.4 | 60 | +4.06 | 0 | – | – | – |
| 14 | 2\_F8\_S45\_M1.20\_A-0.04\_medium | 2 | PC | F-8 model | Euler | Medium | 1.2 | 45 | −0.04 | 0 | – | – | – |
| 15 | 2\_F8\_S45\_M1.20\_A+2\_medium | 2 | PC | F-8 model | Euler | Medium | 1.2 | 45 | +2 | 0 | – | – | – |
| 16 | 2\_F8\_S45\_M1.20\_A+3.85\_medium | 2 | PC | F-8 model | Euler | Medium | 1.2 | 45 | +3.85 | 0 | – | – | – |
| 17 | 2\_F8\_S30\_M0.80\_A-1.92\_medium | 2 | PC | F-8 model | Euler | Medium | 0.8 | 30 | −1.92 | 0 | – | – | – |
| 18 | 2\_F8\_S30\_M0.80\_A+0.11\_medium | 2 | PC | F-8 model | Euler | Medium | 0.8 | 30 | +0.11 | 0 | – | – | – |
| 19 | 2\_F8\_S30\_M0.80\_A+2.33\_medium | 2 | PC | F-8 model | Euler | Medium | 0.8 | 30 | +2.33 | 0 | – | – | – |
| 20 | 2\_F8\_S60\_M1.40\_A+1.99\_coarse | 2 | PC | F-8 model | Euler | Coarse | 1.4 | 60 | +1.99 | 0 | – | – | – |
| 21 | 2\_F8\_S60\_M1.40\_A+1.99\_between | 2 | PC | F-8 model | Euler | Between | 1.4 | 60 | +1.99 | 0 | – | – | – |
| 22 | 2\_F8\_S60\_M1.40\_A+1.99\_fine | 2 | AWS | F-8 model | Euler | Fine | 1.4 | 60 | +1.99 | 0 | – | – | – |
| 23 | 2\_F8\_S60\_M1.40\_A+1.99\_rans | 2 | AWS | F-8 model | RANS | Boundary layer | 1.4 | 60 | +1.99 | 0 | – | – | – |
| 24 | 2\_F8\_S45\_M1.20\_A+2\_rans | 2 | AWS | F-8 model | RANS | Boundary layer | 1.2 | 45 | +2 | 0 | – | – | – |
| 25 | 2\_F8\_S30\_M0.80\_A+2.33\_rans | 2 | AWS | F-8 model | RANS | Boundary layer | 0.8 | 30 | +2.33 | 0 | – | – | – |
| 26 | 2\_F8\_S60\_M1.40\_A+1.99\_rans\_coarse | 2 | AWS | F-8 model | RANS | Boundary layer, coarse skin | 1.4 | 60 | +1.99 | 0 | – | – | – |
| 27 | 2\_F8\_S60\_M1.40\_A+1.99\_rans\_between | 2 | AWS | F-8 model | RANS | Boundary layer, between skin | 1.4 | 60 | +1.99 | 0 | – | – | – |
| 28 | 2\_F8\_S60\_M1.40\_A+1.99\_rans\_fine | 2 | AWS | F-8 model | RANS | Boundary layer, fine skin | 1.4 | 60 | +1.99 | 0 | – | – | – |
| 29 | 2B\_Oblique\_AR10\_P60\_S45\_M1.05\_A+0\_medium | 2B | PC | Oblique C608 | Euler | Medium | 1.05 | 45 | 0 | 0 | 10 | 60 | – |
| 30 | 2B\_Oblique\_AR10\_P60\_S45\_M1.05\_A+2\_medium | 2B | PC | Oblique C608 | Euler | Medium | 1.05 | 45 | +2 | 0 | 10 | 60 | – |
| 31 | 2B\_Oblique\_AR10\_P60\_S45\_M1.05\_A+4\_medium | 2B | PC | Oblique C608 | Euler | Medium | 1.05 | 45 | +4 | 0 | 10 | 60 | – |
| 32 | 2B\_Oblique\_AR10\_P60\_S45\_M1.20\_A+0\_medium | 2B | PC | Oblique C608 | Euler | Medium | 1.2 | 45 | 0 | 0 | 10 | 60 | – |
| 33 | 2B\_Oblique\_AR10\_P60\_S45\_M1.20\_A+2\_medium | 2B | PC | Oblique C608 | Euler | Medium | 1.2 | 45 | +2 | 0 | 10 | 60 | – |
| 34 | 2B\_Oblique\_AR10\_P60\_S45\_M1.20\_A+4\_medium | 2B | PC | Oblique C608 | Euler | Medium | 1.2 | 45 | +4 | 0 | 10 | 60 | – |
| 35 | 2B\_Oblique\_AR10\_P60\_S30\_M0.90\_A+0\_medium | 2B | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | 0 | 0 | 10 | 60 | – |
| 36 | 2B\_Oblique\_AR10\_P60\_S30\_M0.90\_A+2\_medium | 2B | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | +2 | 0 | 10 | 60 | – |
| 37 | 2B\_Oblique\_AR10\_P60\_S30\_M0.90\_A+4\_medium | 2B | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | +4 | 0 | 10 | 60 | – |
| 38 | 2B\_Oblique\_AR10\_P60\_S30\_M0.80\_A+0\_medium | 2B | PC | Oblique C608 | Euler | Medium | 0.8 | 30 | 0 | 0 | 10 | 60 | – |
| 39 | 2B\_Oblique\_AR10\_P60\_S30\_M0.80\_A+2\_medium | 2B | PC | Oblique C608 | Euler | Medium | 0.8 | 30 | +2 | 0 | 10 | 60 | – |
| 40 | 2B\_Oblique\_AR10\_P60\_S30\_M0.80\_A+4\_medium | 2B | PC | Oblique C608 | Euler | Medium | 0.8 | 30 | +4 | 0 | 10 | 60 | – |
| 41 | 2B\_Oblique\_AR10\_P60\_S0\_M0.50\_A+0\_medium | 2B | PC | Oblique C608 | Euler | Medium | 0.5 | 0 | 0 | 0 | 10 | 60 | – |
| 42 | 2B\_Oblique\_AR10\_P60\_S0\_M0.50\_A+2\_medium | 2B | PC | Oblique C608 | Euler | Medium | 0.5 | 0 | +2 | 0 | 10 | 60 | – |
| 43 | 2B\_Oblique\_AR10\_P60\_S0\_M0.50\_A+4\_medium | 2B | PC | Oblique C608 | Euler | Medium | 0.5 | 0 | +4 | 0 | 10 | 60 | – |
| 44 | 2B\_Oblique\_AR1\_P60\_S60\_M1.40\_A+0\_medium | 2B | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | 0 | 0 | 1 | 60 | – |
| 45 | 2B\_Oblique\_AR1\_P60\_S60\_M1.40\_A+2\_medium | 2B | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +2 | 0 | 1 | 60 | – |
| 46 | 2B\_Oblique\_AR1\_P60\_S60\_M1.40\_A+4\_medium | 2B | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +4 | 0 | 1 | 60 | – |
| 47 | 2B\_Oblique\_AR20\_P60\_S60\_M1.40\_A+0\_medium | 2B | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | 0 | 0 | 20 | 60 | – |
| 48 | 2B\_Oblique\_AR20\_P60\_S60\_M1.40\_A+2\_medium | 2B | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +2 | 0 | 20 | 60 | – |
| 49 | 2B\_Oblique\_AR20\_P60\_S60\_M1.40\_A+4\_medium | 2B | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +4 | 0 | 20 | 60 | – |
| 50 | 2B\_Baseline\_M0.90\_A+2\_coarse | 2B | PC | Original C608 | Euler | Coarse | 0.9 | – | +2 | 0 | – | – | – |
| 51 | 2B\_Baseline\_M0.90\_A+2\_between | 2B | PC | Original C608 | Euler | Between | 0.9 | – | +2 | 0 | – | – | – |
| 52 | 2B\_Baseline\_M0.90\_A+2\_fine | 2B | AWS | Original C608 | Euler | Fine | 0.9 | – | +2 | 0 | – | – | – |
| 53 | 2B\_Oblique\_AR10\_P60\_S30\_M0.90\_A+2\_coarse | 2B | PC | Oblique C608 | Euler | Coarse | 0.9 | 30 | +2 | 0 | 10 | 60 | – |
| 54 | 2B\_Oblique\_AR10\_P60\_S30\_M0.90\_A+2\_between | 2B | PC | Oblique C608 | Euler | Between | 0.9 | 30 | +2 | 0 | 10 | 60 | – |
| 55 | 2B\_Oblique\_AR10\_P60\_S30\_M0.90\_A+2\_fine | 2B | AWS | Oblique C608 | Euler | Fine | 0.9 | 30 | +2 | 0 | 10 | 60 | – |
| 56 | 2B\_Baseline\_M1.40\_A+2\_coarse | 2B | PC | Original C608 | Euler | Coarse | 1.4 | – | +2 | 0 | – | – | – |
| 57 | 2B\_Baseline\_M1.40\_A+2\_between | 2B | PC | Original C608 | Euler | Between | 1.4 | – | +2 | 0 | – | – | – |
| 58 | 2B\_Baseline\_M1.40\_A+2\_fine | 2B | AWS | Original C608 | Euler | Fine | 1.4 | – | +2 | 0 | – | – | – |
| 59 | 2B\_Oblique\_AR10\_P60\_S60\_M1.40\_A+2\_coarse | 2B | PC | Oblique C608 | Euler | Coarse | 1.4 | 60 | +2 | 0 | 10 | 60 | – |
| 60 | 2B\_Oblique\_AR10\_P60\_S60\_M1.40\_A+2\_between | 2B | PC | Oblique C608 | Euler | Between | 1.4 | 60 | +2 | 0 | 10 | 60 | – |
| 61 | 2B\_Oblique\_AR10\_P60\_S60\_M1.40\_A+2\_fine | 2B | AWS | Oblique C608 | Euler | Fine | 1.4 | 60 | +2 | 0 | 10 | 60 | – |
| 62 | 2B\_Baseline\_M1.05\_A+2\_rans\_hard | 2B | AWS | Original C608 | RANS | Boundary layer | 1.05 | – | +2 | 0 | – | – | – |
| 63 | 2B\_Oblique\_AR10\_P60\_S45\_M1.05\_A+2\_rans\_hard | 2B | AWS | Oblique C608 | RANS | Boundary layer | 1.05 | 45 | +2 | 0 | 10 | 60 | – |
| 64 | 2B\_Baseline\_M1.40\_A+4\_rans\_hard | 2B | AWS | Original C608 | RANS | Boundary layer | 1.4 | – | +4 | 0 | – | – | – |
| 65 | 2B\_Oblique\_AR10\_P60\_S60\_M1.40\_A+4\_rans\_hard | 2B | AWS | Oblique C608 | RANS | Boundary layer | 1.4 | 60 | +4 | 0 | 10 | 60 | – |
| 66 | 2B\_Oblique\_AR1\_P60\_S60\_M1.40\_A+2\_rans\_hard | 2B | AWS | Oblique C608 | RANS | Boundary layer | 1.4 | 60 | +2 | 0 | 1 | 60 | – |
| 67 | 2B\_Oblique\_AR20\_P60\_S60\_M1.40\_A+2\_rans\_hard | 2B | AWS | Oblique C608 | RANS | Boundary layer | 1.4 | 60 | +2 | 0 | 20 | 60 | – |
| 68 | 2B\_Baseline\_M1.40\_A+2\_rans\_regular | 2B | AWS | Original C608 | RANS | Boundary layer | 1.4 | – | +2 | 0 | – | – | – |
| 69 | 2B\_Oblique\_AR10\_P60\_S60\_M1.40\_A+2\_rans\_regular | 2B | AWS | Oblique C608 | RANS | Boundary layer | 1.4 | 60 | +2 | 0 | 10 | 60 | – |
| 70 | 2B\_Baseline\_M1.20\_A+2\_rans\_regular | 2B | AWS | Original C608 | RANS | Boundary layer | 1.2 | – | +2 | 0 | – | – | – |
| 71 | 2B\_Oblique\_AR10\_P60\_S45\_M1.20\_A+2\_rans\_regular | 2B | AWS | Oblique C608 | RANS | Boundary layer | 1.2 | 45 | +2 | 0 | 10 | 60 | – |
| 72 | 2B\_Baseline\_M0.90\_A+2\_rans\_regular | 2B | AWS | Original C608 | RANS | Boundary layer | 0.9 | – | +2 | 0 | – | – | – |
| 73 | 2B\_Oblique\_AR10\_P60\_S30\_M0.90\_A+2\_rans\_regular | 2B | AWS | Oblique C608 | RANS | Boundary layer | 0.9 | 30 | +2 | 0 | 10 | 60 | – |
| 74 | 2B\_Baseline\_M0.80\_A+2\_rans\_regular | 2B | AWS | Original C608 | RANS | Boundary layer | 0.8 | – | +2 | 0 | – | – | – |
| 75 | 2B\_Oblique\_AR10\_P60\_S30\_M0.80\_A+2\_rans\_regular | 2B | AWS | Oblique C608 | RANS | Boundary layer | 0.8 | 30 | +2 | 0 | 10 | 60 | – |
| 76 | 2B\_Baseline\_M0.50\_A+2\_rans\_regular | 2B | AWS | Original C608 | RANS | Boundary layer | 0.5 | – | +2 | 0 | – | – | – |
| 77 | 2B\_Oblique\_AR10\_P60\_S0\_M0.50\_A+2\_rans\_regular | 2B | AWS | Oblique C608 | RANS | Boundary layer | 0.5 | 0 | +2 | 0 | 10 | 60 | – |
| 78 | 2B\_Baseline\_M1.40\_A+2\_rans\_coarse\_mesh test | 2B | AWS | Original C608 | RANS | Boundary layer, coarse skin | 1.4 | – | +2 | 0 | – | – | – |
| 79 | 2B\_Baseline\_M1.40\_A+2\_rans\_between\_mesh test | 2B | AWS | Original C608 | RANS | Boundary layer, between skin | 1.4 | – | +2 | 0 | – | – | – |
| 80 | 2B\_Baseline\_M1.40\_A+2\_rans\_fine\_mesh test | 2B | AWS | Original C608 | RANS | Boundary layer, fine skin | 1.4 | – | +2 | 0 | – | – | – |
| 81 | 2B\_Oblique\_AR10\_P60\_S60\_M1.40\_A+2\_rans\_coarse\_mesh test | 2B | AWS | Oblique C608 | RANS | Boundary layer, coarse skin | 1.4 | 60 | +2 | 0 | 10 | 60 | – |
| 82 | 2B\_Oblique\_AR10\_P60\_S60\_M1.40\_A+2\_rans\_between\_mesh test | 2B | AWS | Oblique C608 | RANS | Boundary layer, between skin | 1.4 | 60 | +2 | 0 | 10 | 60 | – |
| 83 | 2B\_Oblique\_AR10\_P60\_S60\_M1.40\_A+2\_rans\_fine\_mesh test | 2B | AWS | Oblique C608 | RANS | Boundary layer, fine skin | 1.4 | 60 | +2 | 0 | 10 | 60 | – |
| 84 | 3A1\_Oblique\_AR10\_P60\_S60\_M1.40\_A-2\_medium\_OW | 2B | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | −2 | 0 | 10 | 60 | – |
| 85 | 3A1\_Oblique\_AR10\_P60\_S60\_M1.40\_A+0\_medium\_OW | 2B | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | 0 | 0 | 10 | 60 | – |
| 86 | 3A1\_Oblique\_AR10\_P60\_S60\_M1.40\_A+2\_medium\_OW | 2B | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +2 | 0 | 10 | 60 | – |
| 87 | 3A1\_Oblique\_AR10\_P60\_S60\_M1.40\_A+4\_medium\_OW | 2B | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +4 | 0 | 10 | 60 | – |
| 88 | 3A1\_Oblique\_AR10\_P60\_S60\_M1.40\_A-2\_medium\_SC | 3A1 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | −2 | 0 | 10 | 60 | – |
| 89 | 3A1\_Oblique\_AR10\_P60\_S60\_M1.40\_A+0\_medium\_SC | 3A1 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | 0 | 0 | 10 | 60 | – |
| 90 | 3A1\_Oblique\_AR10\_P60\_S60\_M1.40\_A+2\_medium\_SC | 3A1 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +2 | 0 | 10 | 60 | – |
| 91 | 3A1\_Oblique\_AR10\_P60\_S60\_M1.40\_A+4\_medium\_SC | 3A1 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +4 | 0 | 10 | 60 | – |
| 92 | 3A2\_Oblique\_AR10\_P60\_S60\_M1.40\_A-2\_medium\_ellipse | 3A2 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | −2 | 0 | 10 | 60 | – |
| 93 | 3A2\_Oblique\_AR10\_P60\_S60\_M1.40\_A+0\_medium\_ellipse | 3A2 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | 0 | 0 | 10 | 60 | – |
| 94 | 3A2\_Oblique\_AR10\_P60\_S60\_M1.40\_A+2\_medium\_ellipse | 3A2 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +2 | 0 | 10 | 60 | – |
| 95 | 3A2\_Oblique\_AR10\_P60\_S60\_M1.40\_A+4\_medium\_ellipse | 3A2 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +4 | 0 | 10 | 60 | – |
| 96 | 3A3\_Oblique\_AR10\_P60\_S60\_M1.40\_A-2\_medium\_twist0 | 3A3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | −2 | 0 | 10 | 60 | – |
| 97 | 3A3\_Oblique\_AR10\_P60\_S60\_M1.40\_A+0\_medium\_twist0 | 3A3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | 0 | 0 | 10 | 60 | – |
| 98 | 3A3\_Oblique\_AR10\_P60\_S60\_M1.40\_A+2\_medium\_twist0 | 3A3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +2 | 0 | 10 | 60 | – |
| 99 | 3A3\_Oblique\_AR10\_P60\_S60\_M1.40\_A+4\_medium\_twist0 | 3A3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +4 | 0 | 10 | 60 | – |
| 100 | 3A3\_Oblique\_AR10\_P60\_S60\_M1.40\_A-2\_medium\_twistF | 3A3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | −2 | 0 | 10 | 60 | – |
| 101 | 3A3\_Oblique\_AR10\_P60\_S60\_M1.40\_A+0\_medium\_twistF | 3A3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | 0 | 0 | 10 | 60 | – |
| 102 | 3A3\_Oblique\_AR10\_P60\_S60\_M1.40\_A+2\_medium\_twistF | 3A3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +2 | 0 | 10 | 60 | – |
| 103 | 3A3\_Oblique\_AR10\_P60\_S60\_M1.40\_A+4\_medium\_twistF | 3A3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +4 | 0 | 10 | 60 | – |
| 104 | 3A4\_Oblique\_AR10\_P60\_S60\_M1.40\_A-2\_medium\_mount2 | 3A4 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | −2 | 0 | 10 | 60 | – |
| 105 | 3A4\_Oblique\_AR10\_P60\_S60\_M1.40\_A+0\_medium\_mount2 | 3A4 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | 0 | 0 | 10 | 60 | – |
| 106 | 3A4\_Oblique\_AR10\_P60\_S60\_M1.40\_A+2\_medium\_mount2 | 3A4 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +2 | 0 | 10 | 60 | – |
| 107 | 3A4\_Oblique\_AR10\_P60\_S60\_M1.40\_A+4\_medium\_mount2 | 3A4 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +4 | 0 | 10 | 60 | – |
| 108 | 3A4\_Oblique\_AR10\_P60\_S60\_M1.40\_A-2\_medium\_mount4 | 3A4 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | −2 | 0 | 10 | 60 | – |
| 109 | 3A4\_Oblique\_AR10\_P60\_S60\_M1.40\_A+0\_medium\_mount4 | 3A4 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | 0 | 0 | 10 | 60 | – |
| 110 | 3A4\_Oblique\_AR10\_P60\_S60\_M1.40\_A+2\_medium\_mount4 | 3A4 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +2 | 0 | 10 | 60 | – |
| 111 | 3A4\_Oblique\_AR10\_P60\_S60\_M1.40\_A+4\_medium\_mount4 | 3A4 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +4 | 0 | 10 | 60 | – |
| 112 | 3P\_Oblique\_AR10\_P50\_S60\_M1.40\_A-2\_medium | 3P | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | −2 | 0 | 10 | 50 | – |
| 113 | 3P\_Oblique\_AR10\_P50\_S60\_M1.40\_A+0\_medium | 3P | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | 0 | 0 | 10 | 50 | – |
| 114 | 3P\_Oblique\_AR10\_P50\_S60\_M1.40\_A+2\_medium | 3P | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +2 | 0 | 10 | 50 | – |
| 115 | 3P\_Oblique\_AR10\_P50\_S60\_M1.40\_A+4\_medium | 3P | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +4 | 0 | 10 | 50 | – |
| 116 | 3P\_Oblique\_AR10\_P75\_S60\_M1.40\_A-2\_medium | 3P | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | −2 | 0 | 10 | 75 | – |
| 117 | 3P\_Oblique\_AR10\_P75\_S60\_M1.40\_A+0\_medium | 3P | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | 0 | 0 | 10 | 75 | – |
| 118 | 3P\_Oblique\_AR10\_P75\_S60\_M1.40\_A+2\_medium | 3P | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +2 | 0 | 10 | 75 | – |
| 119 | 3P\_Oblique\_AR10\_P75\_S60\_M1.40\_A+4\_medium | 3P | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +4 | 0 | 10 | 75 | – |
| 120 | 3\_Oblique\_AR0.5\_PTOP\_S60\_M1.40\_A-2\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | −2 | 0 | 0.5 | Chosen | – |
| 121 | 3\_Oblique\_AR0.5\_PTOP\_S60\_M1.40\_A+0\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | 0 | 0 | 0.5 | Chosen | – |
| 122 | 3\_Oblique\_AR0.5\_PTOP\_S60\_M1.40\_A+2\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +2 | 0 | 0.5 | Chosen | – |
| 123 | 3\_Oblique\_AR0.5\_PTOP\_S60\_M1.40\_A+4\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +4 | 0 | 0.5 | Chosen | – |
| 124 | 3\_Oblique\_AR1\_PTOP\_S60\_M1.40\_A-2\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | −2 | 0 | 1 | Chosen | – |
| 125 | 3\_Oblique\_AR1\_PTOP\_S60\_M1.40\_A+0\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | 0 | 0 | 1 | Chosen | – |
| 126 | 3\_Oblique\_AR1\_PTOP\_S60\_M1.40\_A+2\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +2 | 0 | 1 | Chosen | – |
| 127 | 3\_Oblique\_AR1\_PTOP\_S60\_M1.40\_A+4\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +4 | 0 | 1 | Chosen | – |
| 128 | 3\_Oblique\_AR2\_PTOP\_S60\_M1.40\_A-2\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | −2 | 0 | 2 | Chosen | – |
| 129 | 3\_Oblique\_AR2\_PTOP\_S60\_M1.40\_A+0\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | 0 | 0 | 2 | Chosen | – |
| 130 | 3\_Oblique\_AR2\_PTOP\_S60\_M1.40\_A+2\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +2 | 0 | 2 | Chosen | – |
| 131 | 3\_Oblique\_AR2\_PTOP\_S60\_M1.40\_A+4\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +4 | 0 | 2 | Chosen | – |
| 132 | 3\_Oblique\_AR3\_PTOP\_S60\_M1.40\_A-2\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | −2 | 0 | 3 | Chosen | – |
| 133 | 3\_Oblique\_AR3\_PTOP\_S60\_M1.40\_A+0\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | 0 | 0 | 3 | Chosen | – |
| 134 | 3\_Oblique\_AR3\_PTOP\_S60\_M1.40\_A+2\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +2 | 0 | 3 | Chosen | – |
| 135 | 3\_Oblique\_AR3\_PTOP\_S60\_M1.40\_A+4\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +4 | 0 | 3 | Chosen | – |
| 136 | 3\_Oblique\_AR4\_PTOP\_S60\_M1.40\_A-2\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | −2 | 0 | 4 | Chosen | – |
| 137 | 3\_Oblique\_AR4\_PTOP\_S60\_M1.40\_A+0\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | 0 | 0 | 4 | Chosen | – |
| 138 | 3\_Oblique\_AR4\_PTOP\_S60\_M1.40\_A+2\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +2 | 0 | 4 | Chosen | – |
| 139 | 3\_Oblique\_AR4\_PTOP\_S60\_M1.40\_A+4\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +4 | 0 | 4 | Chosen | – |
| 140 | 3\_Oblique\_AR5\_PTOP\_S60\_M1.40\_A-2\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | −2 | 0 | 5 | Chosen | – |
| 141 | 3\_Oblique\_AR5\_PTOP\_S60\_M1.40\_A+0\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | 0 | 0 | 5 | Chosen | – |
| 142 | 3\_Oblique\_AR5\_PTOP\_S60\_M1.40\_A+2\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +2 | 0 | 5 | Chosen | – |
| 143 | 3\_Oblique\_AR5\_PTOP\_S60\_M1.40\_A+4\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +4 | 0 | 5 | Chosen | – |
| 144 | 3\_Oblique\_AR6\_PTOP\_S60\_M1.40\_A-2\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | −2 | 0 | 6 | Chosen | – |
| 145 | 3\_Oblique\_AR6\_PTOP\_S60\_M1.40\_A+0\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | 0 | 0 | 6 | Chosen | – |
| 146 | 3\_Oblique\_AR6\_PTOP\_S60\_M1.40\_A+2\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +2 | 0 | 6 | Chosen | – |
| 147 | 3\_Oblique\_AR6\_PTOP\_S60\_M1.40\_A+4\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +4 | 0 | 6 | Chosen | – |
| 148 | 3\_Oblique\_AR7\_PTOP\_S60\_M1.40\_A-2\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | −2 | 0 | 7 | Chosen | – |
| 149 | 3\_Oblique\_AR7\_PTOP\_S60\_M1.40\_A+0\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | 0 | 0 | 7 | Chosen | – |
| 150 | 3\_Oblique\_AR7\_PTOP\_S60\_M1.40\_A+2\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +2 | 0 | 7 | Chosen | – |
| 151 | 3\_Oblique\_AR7\_PTOP\_S60\_M1.40\_A+4\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +4 | 0 | 7 | Chosen | – |
| 152 | 3\_Oblique\_AR8\_PTOP\_S60\_M1.40\_A-2\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | −2 | 0 | 8 | Chosen | – |
| 153 | 3\_Oblique\_AR8\_PTOP\_S60\_M1.40\_A+0\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | 0 | 0 | 8 | Chosen | – |
| 154 | 3\_Oblique\_AR8\_PTOP\_S60\_M1.40\_A+2\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +2 | 0 | 8 | Chosen | – |
| 155 | 3\_Oblique\_AR8\_PTOP\_S60\_M1.40\_A+4\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +4 | 0 | 8 | Chosen | – |
| 156 | 3\_Oblique\_AR8.5\_PTOP\_S60\_M1.40\_A-2\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | −2 | 0 | 8.5 | Chosen | – |
| 157 | 3\_Oblique\_AR8.5\_PTOP\_S60\_M1.40\_A+0\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | 0 | 0 | 8.5 | Chosen | – |
| 158 | 3\_Oblique\_AR8.5\_PTOP\_S60\_M1.40\_A+2\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +2 | 0 | 8.5 | Chosen | – |
| 159 | 3\_Oblique\_AR8.5\_PTOP\_S60\_M1.40\_A+4\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +4 | 0 | 8.5 | Chosen | – |
| 160 | 3\_Oblique\_AR9\_PTOP\_S60\_M1.40\_A-2\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | −2 | 0 | 9 | Chosen | – |
| 161 | 3\_Oblique\_AR9\_PTOP\_S60\_M1.40\_A+0\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | 0 | 0 | 9 | Chosen | – |
| 162 | 3\_Oblique\_AR9\_PTOP\_S60\_M1.40\_A+2\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +2 | 0 | 9 | Chosen | – |
| 163 | 3\_Oblique\_AR9\_PTOP\_S60\_M1.40\_A+4\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +4 | 0 | 9 | Chosen | – |
| 164 | 3\_Oblique\_AR9.5\_PTOP\_S60\_M1.40\_A-2\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | −2 | 0 | 9.5 | Chosen | – |
| 165 | 3\_Oblique\_AR9.5\_PTOP\_S60\_M1.40\_A+0\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | 0 | 0 | 9.5 | Chosen | – |
| 166 | 3\_Oblique\_AR9.5\_PTOP\_S60\_M1.40\_A+2\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +2 | 0 | 9.5 | Chosen | – |
| 167 | 3\_Oblique\_AR9.5\_PTOP\_S60\_M1.40\_A+4\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +4 | 0 | 9.5 | Chosen | – |
| 168 | 3\_Oblique\_AR10.5\_PTOP\_S60\_M1.40\_A-2\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | −2 | 0 | 10.5 | Chosen | – |
| 169 | 3\_Oblique\_AR10.5\_PTOP\_S60\_M1.40\_A+0\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | 0 | 0 | 10.5 | Chosen | – |
| 170 | 3\_Oblique\_AR10.5\_PTOP\_S60\_M1.40\_A+2\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +2 | 0 | 10.5 | Chosen | – |
| 171 | 3\_Oblique\_AR10.5\_PTOP\_S60\_M1.40\_A+4\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +4 | 0 | 10.5 | Chosen | – |
| 172 | 3\_Oblique\_AR11\_PTOP\_S60\_M1.40\_A-2\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | −2 | 0 | 11 | Chosen | – |
| 173 | 3\_Oblique\_AR11\_PTOP\_S60\_M1.40\_A+0\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | 0 | 0 | 11 | Chosen | – |
| 174 | 3\_Oblique\_AR11\_PTOP\_S60\_M1.40\_A+2\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +2 | 0 | 11 | Chosen | – |
| 175 | 3\_Oblique\_AR11\_PTOP\_S60\_M1.40\_A+4\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +4 | 0 | 11 | Chosen | – |
| 176 | 3\_Oblique\_AR11.5\_PTOP\_S60\_M1.40\_A-2\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | −2 | 0 | 11.5 | Chosen | – |
| 177 | 3\_Oblique\_AR11.5\_PTOP\_S60\_M1.40\_A+0\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | 0 | 0 | 11.5 | Chosen | – |
| 178 | 3\_Oblique\_AR11.5\_PTOP\_S60\_M1.40\_A+2\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +2 | 0 | 11.5 | Chosen | – |
| 179 | 3\_Oblique\_AR11.5\_PTOP\_S60\_M1.40\_A+4\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +4 | 0 | 11.5 | Chosen | – |
| 180 | 3\_Oblique\_AR12\_PTOP\_S60\_M1.40\_A-2\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | −2 | 0 | 12 | Chosen | – |
| 181 | 3\_Oblique\_AR12\_PTOP\_S60\_M1.40\_A+0\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | 0 | 0 | 12 | Chosen | – |
| 182 | 3\_Oblique\_AR12\_PTOP\_S60\_M1.40\_A+2\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +2 | 0 | 12 | Chosen | – |
| 183 | 3\_Oblique\_AR12\_PTOP\_S60\_M1.40\_A+4\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +4 | 0 | 12 | Chosen | – |
| 184 | 3\_Oblique\_AR13\_PTOP\_S60\_M1.40\_A-2\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | −2 | 0 | 13 | Chosen | – |
| 185 | 3\_Oblique\_AR13\_PTOP\_S60\_M1.40\_A+0\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | 0 | 0 | 13 | Chosen | – |
| 186 | 3\_Oblique\_AR13\_PTOP\_S60\_M1.40\_A+2\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +2 | 0 | 13 | Chosen | – |
| 187 | 3\_Oblique\_AR13\_PTOP\_S60\_M1.40\_A+4\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +4 | 0 | 13 | Chosen | – |
| 188 | 3\_Oblique\_AR14\_PTOP\_S60\_M1.40\_A-2\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | −2 | 0 | 14 | Chosen | – |
| 189 | 3\_Oblique\_AR14\_PTOP\_S60\_M1.40\_A+0\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | 0 | 0 | 14 | Chosen | – |
| 190 | 3\_Oblique\_AR14\_PTOP\_S60\_M1.40\_A+2\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +2 | 0 | 14 | Chosen | – |
| 191 | 3\_Oblique\_AR14\_PTOP\_S60\_M1.40\_A+4\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +4 | 0 | 14 | Chosen | – |
| 192 | 3\_Oblique\_AR16\_PTOP\_S60\_M1.40\_A-2\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | −2 | 0 | 16 | Chosen | – |
| 193 | 3\_Oblique\_AR16\_PTOP\_S60\_M1.40\_A+0\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | 0 | 0 | 16 | Chosen | – |
| 194 | 3\_Oblique\_AR16\_PTOP\_S60\_M1.40\_A+2\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +2 | 0 | 16 | Chosen | – |
| 195 | 3\_Oblique\_AR16\_PTOP\_S60\_M1.40\_A+4\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +4 | 0 | 16 | Chosen | – |
| 196 | 3\_Oblique\_AR18\_PTOP\_S60\_M1.40\_A-2\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | −2 | 0 | 18 | Chosen | – |
| 197 | 3\_Oblique\_AR18\_PTOP\_S60\_M1.40\_A+0\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | 0 | 0 | 18 | Chosen | – |
| 198 | 3\_Oblique\_AR18\_PTOP\_S60\_M1.40\_A+2\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +2 | 0 | 18 | Chosen | – |
| 199 | 3\_Oblique\_AR18\_PTOP\_S60\_M1.40\_A+4\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +4 | 0 | 18 | Chosen | – |
| 200 | 3\_Oblique\_AR20\_PTOP\_S60\_M1.40\_A-2\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | −2 | 0 | 20 | Chosen | – |
| 201 | 3\_Oblique\_AR20\_PTOP\_S60\_M1.40\_A+0\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | 0 | 0 | 20 | Chosen | – |
| 202 | 3\_Oblique\_AR20\_PTOP\_S60\_M1.40\_A+2\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +2 | 0 | 20 | Chosen | – |
| 203 | 3\_Oblique\_AR20\_PTOP\_S60\_M1.40\_A+4\_medium | 3 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +4 | 0 | 20 | Chosen | – |
| 204 | 3T\_Oblique\_AR0.5\_PTOP\_S30\_M0.90\_A-2\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | −2 | 0 | 0.5 | Chosen | – |
| 205 | 3T\_Oblique\_AR0.5\_PTOP\_S30\_M0.90\_A+0\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | 0 | 0 | 0.5 | Chosen | – |
| 206 | 3T\_Oblique\_AR0.5\_PTOP\_S30\_M0.90\_A+2\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | +2 | 0 | 0.5 | Chosen | – |
| 207 | 3T\_Oblique\_AR0.5\_PTOP\_S30\_M0.90\_A+4\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | +4 | 0 | 0.5 | Chosen | – |
| 208 | 3T\_Oblique\_AR1\_PTOP\_S30\_M0.90\_A-2\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | −2 | 0 | 1 | Chosen | – |
| 209 | 3T\_Oblique\_AR1\_PTOP\_S30\_M0.90\_A+0\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | 0 | 0 | 1 | Chosen | – |
| 210 | 3T\_Oblique\_AR1\_PTOP\_S30\_M0.90\_A+2\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | +2 | 0 | 1 | Chosen | – |
| 211 | 3T\_Oblique\_AR1\_PTOP\_S30\_M0.90\_A+4\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | +4 | 0 | 1 | Chosen | – |
| 212 | 3T\_Oblique\_AR2\_PTOP\_S30\_M0.90\_A-2\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | −2 | 0 | 2 | Chosen | – |
| 213 | 3T\_Oblique\_AR2\_PTOP\_S30\_M0.90\_A+0\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | 0 | 0 | 2 | Chosen | – |
| 214 | 3T\_Oblique\_AR2\_PTOP\_S30\_M0.90\_A+2\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | +2 | 0 | 2 | Chosen | – |
| 215 | 3T\_Oblique\_AR2\_PTOP\_S30\_M0.90\_A+4\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | +4 | 0 | 2 | Chosen | – |
| 216 | 3T\_Oblique\_AR3\_PTOP\_S30\_M0.90\_A-2\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | −2 | 0 | 3 | Chosen | – |
| 217 | 3T\_Oblique\_AR3\_PTOP\_S30\_M0.90\_A+0\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | 0 | 0 | 3 | Chosen | – |
| 218 | 3T\_Oblique\_AR3\_PTOP\_S30\_M0.90\_A+2\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | +2 | 0 | 3 | Chosen | – |
| 219 | 3T\_Oblique\_AR3\_PTOP\_S30\_M0.90\_A+4\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | +4 | 0 | 3 | Chosen | – |
| 220 | 3T\_Oblique\_AR4\_PTOP\_S30\_M0.90\_A-2\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | −2 | 0 | 4 | Chosen | – |
| 221 | 3T\_Oblique\_AR4\_PTOP\_S30\_M0.90\_A+0\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | 0 | 0 | 4 | Chosen | – |
| 222 | 3T\_Oblique\_AR4\_PTOP\_S30\_M0.90\_A+2\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | +2 | 0 | 4 | Chosen | – |
| 223 | 3T\_Oblique\_AR4\_PTOP\_S30\_M0.90\_A+4\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | +4 | 0 | 4 | Chosen | – |
| 224 | 3T\_Oblique\_AR5\_PTOP\_S30\_M0.90\_A-2\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | −2 | 0 | 5 | Chosen | – |
| 225 | 3T\_Oblique\_AR5\_PTOP\_S30\_M0.90\_A+0\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | 0 | 0 | 5 | Chosen | – |
| 226 | 3T\_Oblique\_AR5\_PTOP\_S30\_M0.90\_A+2\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | +2 | 0 | 5 | Chosen | – |
| 227 | 3T\_Oblique\_AR5\_PTOP\_S30\_M0.90\_A+4\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | +4 | 0 | 5 | Chosen | – |
| 228 | 3T\_Oblique\_AR6\_PTOP\_S30\_M0.90\_A-2\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | −2 | 0 | 6 | Chosen | – |
| 229 | 3T\_Oblique\_AR6\_PTOP\_S30\_M0.90\_A+0\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | 0 | 0 | 6 | Chosen | – |
| 230 | 3T\_Oblique\_AR6\_PTOP\_S30\_M0.90\_A+2\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | +2 | 0 | 6 | Chosen | – |
| 231 | 3T\_Oblique\_AR6\_PTOP\_S30\_M0.90\_A+4\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | +4 | 0 | 6 | Chosen | – |
| 232 | 3T\_Oblique\_AR7\_PTOP\_S30\_M0.90\_A-2\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | −2 | 0 | 7 | Chosen | – |
| 233 | 3T\_Oblique\_AR7\_PTOP\_S30\_M0.90\_A+0\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | 0 | 0 | 7 | Chosen | – |
| 234 | 3T\_Oblique\_AR7\_PTOP\_S30\_M0.90\_A+2\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | +2 | 0 | 7 | Chosen | – |
| 235 | 3T\_Oblique\_AR7\_PTOP\_S30\_M0.90\_A+4\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | +4 | 0 | 7 | Chosen | – |
| 236 | 3T\_Oblique\_AR8\_PTOP\_S30\_M0.90\_A-2\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | −2 | 0 | 8 | Chosen | – |
| 237 | 3T\_Oblique\_AR8\_PTOP\_S30\_M0.90\_A+0\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | 0 | 0 | 8 | Chosen | – |
| 238 | 3T\_Oblique\_AR8\_PTOP\_S30\_M0.90\_A+2\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | +2 | 0 | 8 | Chosen | – |
| 239 | 3T\_Oblique\_AR8\_PTOP\_S30\_M0.90\_A+4\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | +4 | 0 | 8 | Chosen | – |
| 240 | 3T\_Oblique\_AR8.5\_PTOP\_S30\_M0.90\_A-2\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | −2 | 0 | 8.5 | Chosen | – |
| 241 | 3T\_Oblique\_AR8.5\_PTOP\_S30\_M0.90\_A+0\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | 0 | 0 | 8.5 | Chosen | – |
| 242 | 3T\_Oblique\_AR8.5\_PTOP\_S30\_M0.90\_A+2\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | +2 | 0 | 8.5 | Chosen | – |
| 243 | 3T\_Oblique\_AR8.5\_PTOP\_S30\_M0.90\_A+4\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | +4 | 0 | 8.5 | Chosen | – |
| 244 | 3T\_Oblique\_AR9\_PTOP\_S30\_M0.90\_A-2\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | −2 | 0 | 9 | Chosen | – |
| 245 | 3T\_Oblique\_AR9\_PTOP\_S30\_M0.90\_A+0\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | 0 | 0 | 9 | Chosen | – |
| 246 | 3T\_Oblique\_AR9\_PTOP\_S30\_M0.90\_A+2\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | +2 | 0 | 9 | Chosen | – |
| 247 | 3T\_Oblique\_AR9\_PTOP\_S30\_M0.90\_A+4\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | +4 | 0 | 9 | Chosen | – |
| 248 | 3T\_Oblique\_AR9.5\_PTOP\_S30\_M0.90\_A-2\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | −2 | 0 | 9.5 | Chosen | – |
| 249 | 3T\_Oblique\_AR9.5\_PTOP\_S30\_M0.90\_A+0\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | 0 | 0 | 9.5 | Chosen | – |
| 250 | 3T\_Oblique\_AR9.5\_PTOP\_S30\_M0.90\_A+2\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | +2 | 0 | 9.5 | Chosen | – |
| 251 | 3T\_Oblique\_AR9.5\_PTOP\_S30\_M0.90\_A+4\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | +4 | 0 | 9.5 | Chosen | – |
| 252 | 3T\_Oblique\_AR10\_PTOP\_S30\_M0.90\_A-2\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | −2 | 0 | 10 | Chosen | – |
| 253 | 3T\_Oblique\_AR10\_PTOP\_S30\_M0.90\_A+0\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | 0 | 0 | 10 | Chosen | – |
| 254 | 3T\_Oblique\_AR10\_PTOP\_S30\_M0.90\_A+2\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | +2 | 0 | 10 | Chosen | – |
| 255 | 3T\_Oblique\_AR10\_PTOP\_S30\_M0.90\_A+4\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | +4 | 0 | 10 | Chosen | – |
| 256 | 3T\_Oblique\_AR10.5\_PTOP\_S30\_M0.90\_A-2\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | −2 | 0 | 10.5 | Chosen | – |
| 257 | 3T\_Oblique\_AR10.5\_PTOP\_S30\_M0.90\_A+0\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | 0 | 0 | 10.5 | Chosen | – |
| 258 | 3T\_Oblique\_AR10.5\_PTOP\_S30\_M0.90\_A+2\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | +2 | 0 | 10.5 | Chosen | – |
| 259 | 3T\_Oblique\_AR10.5\_PTOP\_S30\_M0.90\_A+4\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | +4 | 0 | 10.5 | Chosen | – |
| 260 | 3T\_Oblique\_AR11\_PTOP\_S30\_M0.90\_A-2\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | −2 | 0 | 11 | Chosen | – |
| 261 | 3T\_Oblique\_AR11\_PTOP\_S30\_M0.90\_A+0\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | 0 | 0 | 11 | Chosen | – |
| 262 | 3T\_Oblique\_AR11\_PTOP\_S30\_M0.90\_A+2\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | +2 | 0 | 11 | Chosen | – |
| 263 | 3T\_Oblique\_AR11\_PTOP\_S30\_M0.90\_A+4\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | +4 | 0 | 11 | Chosen | – |
| 264 | 3T\_Oblique\_AR11.5\_PTOP\_S30\_M0.90\_A-2\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | −2 | 0 | 11.5 | Chosen | – |
| 265 | 3T\_Oblique\_AR11.5\_PTOP\_S30\_M0.90\_A+0\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | 0 | 0 | 11.5 | Chosen | – |
| 266 | 3T\_Oblique\_AR11.5\_PTOP\_S30\_M0.90\_A+2\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | +2 | 0 | 11.5 | Chosen | – |
| 267 | 3T\_Oblique\_AR11.5\_PTOP\_S30\_M0.90\_A+4\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | +4 | 0 | 11.5 | Chosen | – |
| 268 | 3T\_Oblique\_AR12\_PTOP\_S30\_M0.90\_A-2\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | −2 | 0 | 12 | Chosen | – |
| 269 | 3T\_Oblique\_AR12\_PTOP\_S30\_M0.90\_A+0\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | 0 | 0 | 12 | Chosen | – |
| 270 | 3T\_Oblique\_AR12\_PTOP\_S30\_M0.90\_A+2\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | +2 | 0 | 12 | Chosen | – |
| 271 | 3T\_Oblique\_AR12\_PTOP\_S30\_M0.90\_A+4\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | +4 | 0 | 12 | Chosen | – |
| 272 | 3T\_Oblique\_AR13\_PTOP\_S30\_M0.90\_A-2\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | −2 | 0 | 13 | Chosen | – |
| 273 | 3T\_Oblique\_AR13\_PTOP\_S30\_M0.90\_A+0\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | 0 | 0 | 13 | Chosen | – |
| 274 | 3T\_Oblique\_AR13\_PTOP\_S30\_M0.90\_A+2\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | +2 | 0 | 13 | Chosen | – |
| 275 | 3T\_Oblique\_AR13\_PTOP\_S30\_M0.90\_A+4\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | +4 | 0 | 13 | Chosen | – |
| 276 | 3T\_Oblique\_AR14\_PTOP\_S30\_M0.90\_A-2\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | −2 | 0 | 14 | Chosen | – |
| 277 | 3T\_Oblique\_AR14\_PTOP\_S30\_M0.90\_A+0\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | 0 | 0 | 14 | Chosen | – |
| 278 | 3T\_Oblique\_AR14\_PTOP\_S30\_M0.90\_A+2\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | +2 | 0 | 14 | Chosen | – |
| 279 | 3T\_Oblique\_AR14\_PTOP\_S30\_M0.90\_A+4\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | +4 | 0 | 14 | Chosen | – |
| 280 | 3T\_Oblique\_AR16\_PTOP\_S30\_M0.90\_A-2\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | −2 | 0 | 16 | Chosen | – |
| 281 | 3T\_Oblique\_AR16\_PTOP\_S30\_M0.90\_A+0\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | 0 | 0 | 16 | Chosen | – |
| 282 | 3T\_Oblique\_AR16\_PTOP\_S30\_M0.90\_A+2\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | +2 | 0 | 16 | Chosen | – |
| 283 | 3T\_Oblique\_AR16\_PTOP\_S30\_M0.90\_A+4\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | +4 | 0 | 16 | Chosen | – |
| 284 | 3T\_Oblique\_AR18\_PTOP\_S30\_M0.90\_A-2\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | −2 | 0 | 18 | Chosen | – |
| 285 | 3T\_Oblique\_AR18\_PTOP\_S30\_M0.90\_A+0\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | 0 | 0 | 18 | Chosen | – |
| 286 | 3T\_Oblique\_AR18\_PTOP\_S30\_M0.90\_A+2\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | +2 | 0 | 18 | Chosen | – |
| 287 | 3T\_Oblique\_AR18\_PTOP\_S30\_M0.90\_A+4\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | +4 | 0 | 18 | Chosen | – |
| 288 | 3T\_Oblique\_AR20\_PTOP\_S30\_M0.90\_A-2\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | −2 | 0 | 20 | Chosen | – |
| 289 | 3T\_Oblique\_AR20\_PTOP\_S30\_M0.90\_A+0\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | 0 | 0 | 20 | Chosen | – |
| 290 | 3T\_Oblique\_AR20\_PTOP\_S30\_M0.90\_A+2\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | +2 | 0 | 20 | Chosen | – |
| 291 | 3T\_Oblique\_AR20\_PTOP\_S30\_M0.90\_A+4\_medium | 3T | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | +4 | 0 | 20 | Chosen | – |
| 292 | 4\_Baseline\_M0.50\_A-2\_medium | 2B | PC | Original C608 | Euler | Medium | 0.5 | – | −2 | 0 | – | – | – |
| 293 | 4\_Baseline\_M0.50\_A+0\_medium | 2B | PC | Original C608 | Euler | Medium | 0.5 | – | 0 | 0 | – | – | – |
| 294 | 4\_Baseline\_M0.50\_A+2\_medium | 2B | PC | Original C608 | Euler | Medium | 0.5 | – | +2 | 0 | – | – | – |
| 295 | 4\_Baseline\_M0.50\_A+4\_medium | 2B | PC | Original C608 | Euler | Medium | 0.5 | – | +4 | 0 | – | – | – |
| 296 | 4\_Oblique\_ARWIN\_PWIN\_S0\_M0.50\_A-2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.5 | 0 | −2 | 0 | Chosen | Chosen | – |
| 297 | 4\_Oblique\_ARWIN\_PWIN\_S0\_M0.50\_A+0\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.5 | 0 | 0 | 0 | Chosen | Chosen | – |
| 298 | 4\_Oblique\_ARWIN\_PWIN\_S0\_M0.50\_A+2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.5 | 0 | +2 | 0 | Chosen | Chosen | – |
| 299 | 4\_Oblique\_ARWIN\_PWIN\_S0\_M0.50\_A+4\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.5 | 0 | +4 | 0 | Chosen | Chosen | – |
| 300 | 4\_Oblique\_ARWIN\_PWIN\_S15\_M0.50\_A-2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.5 | 15 | −2 | 0 | Chosen | Chosen | – |
| 301 | 4\_Oblique\_ARWIN\_PWIN\_S15\_M0.50\_A+0\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.5 | 15 | 0 | 0 | Chosen | Chosen | – |
| 302 | 4\_Oblique\_ARWIN\_PWIN\_S15\_M0.50\_A+2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.5 | 15 | +2 | 0 | Chosen | Chosen | – |
| 303 | 4\_Oblique\_ARWIN\_PWIN\_S15\_M0.50\_A+4\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.5 | 15 | +4 | 0 | Chosen | Chosen | – |
| 304 | 4\_Oblique\_ARWIN\_PWIN\_S30\_M0.50\_A-2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.5 | 30 | −2 | 0 | Chosen | Chosen | – |
| 305 | 4\_Oblique\_ARWIN\_PWIN\_S30\_M0.50\_A+0\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.5 | 30 | 0 | 0 | Chosen | Chosen | – |
| 306 | 4\_Oblique\_ARWIN\_PWIN\_S30\_M0.50\_A+2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.5 | 30 | +2 | 0 | Chosen | Chosen | – |
| 307 | 4\_Oblique\_ARWIN\_PWIN\_S30\_M0.50\_A+4\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.5 | 30 | +4 | 0 | Chosen | Chosen | – |
| 308 | 4\_Baseline\_M0.50\_A+2\_B+2\_medium | 4 | PC | Original C608 | Euler | Medium | 0.5 | – | +2 | 2 | – | – | – |
| 309 | 4\_Baseline\_M0.80\_A-2\_medium | 2B | PC | Original C608 | Euler | Medium | 0.8 | – | −2 | 0 | – | – | – |
| 310 | 4\_Baseline\_M0.80\_A+0\_medium | 2B | PC | Original C608 | Euler | Medium | 0.8 | – | 0 | 0 | – | – | – |
| 311 | 4\_Baseline\_M0.80\_A+2\_medium | 2B | PC | Original C608 | Euler | Medium | 0.8 | – | +2 | 0 | – | – | – |
| 312 | 4\_Baseline\_M0.80\_A+4\_medium | 2B | PC | Original C608 | Euler | Medium | 0.8 | – | +4 | 0 | – | – | – |
| 313 | 4\_Oblique\_ARWIN\_PWIN\_S0\_M0.80\_A-2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.8 | 0 | −2 | 0 | Chosen | Chosen | – |
| 314 | 4\_Oblique\_ARWIN\_PWIN\_S0\_M0.80\_A+0\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.8 | 0 | 0 | 0 | Chosen | Chosen | – |
| 315 | 4\_Oblique\_ARWIN\_PWIN\_S0\_M0.80\_A+2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.8 | 0 | +2 | 0 | Chosen | Chosen | – |
| 316 | 4\_Oblique\_ARWIN\_PWIN\_S0\_M0.80\_A+4\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.8 | 0 | +4 | 0 | Chosen | Chosen | – |
| 317 | 4\_Oblique\_ARWIN\_PWIN\_S15\_M0.80\_A-2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.8 | 15 | −2 | 0 | Chosen | Chosen | – |
| 318 | 4\_Oblique\_ARWIN\_PWIN\_S15\_M0.80\_A+0\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.8 | 15 | 0 | 0 | Chosen | Chosen | – |
| 319 | 4\_Oblique\_ARWIN\_PWIN\_S15\_M0.80\_A+2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.8 | 15 | +2 | 0 | Chosen | Chosen | – |
| 320 | 4\_Oblique\_ARWIN\_PWIN\_S15\_M0.80\_A+4\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.8 | 15 | +4 | 0 | Chosen | Chosen | – |
| 321 | 4\_Oblique\_ARWIN\_PWIN\_S30\_M0.80\_A-2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.8 | 30 | −2 | 0 | Chosen | Chosen | – |
| 322 | 4\_Oblique\_ARWIN\_PWIN\_S30\_M0.80\_A+0\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.8 | 30 | 0 | 0 | Chosen | Chosen | – |
| 323 | 4\_Oblique\_ARWIN\_PWIN\_S30\_M0.80\_A+2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.8 | 30 | +2 | 0 | Chosen | Chosen | – |
| 324 | 4\_Oblique\_ARWIN\_PWIN\_S30\_M0.80\_A+4\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.8 | 30 | +4 | 0 | Chosen | Chosen | – |
| 325 | 4\_Oblique\_ARWIN\_PWIN\_S45\_M0.80\_A-2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.8 | 45 | −2 | 0 | Chosen | Chosen | – |
| 326 | 4\_Oblique\_ARWIN\_PWIN\_S45\_M0.80\_A+0\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.8 | 45 | 0 | 0 | Chosen | Chosen | – |
| 327 | 4\_Oblique\_ARWIN\_PWIN\_S45\_M0.80\_A+2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.8 | 45 | +2 | 0 | Chosen | Chosen | – |
| 328 | 4\_Oblique\_ARWIN\_PWIN\_S45\_M0.80\_A+4\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.8 | 45 | +4 | 0 | Chosen | Chosen | – |
| 329 | 4\_Baseline\_M0.80\_A+2\_B+2\_medium | 4 | PC | Original C608 | Euler | Medium | 0.8 | – | +2 | 2 | – | – | – |
| 330 | 4\_Baseline\_M0.90\_A-2\_medium | 2B | PC | Original C608 | Euler | Medium | 0.9 | – | −2 | 0 | – | – | – |
| 331 | 4\_Baseline\_M0.90\_A+0\_medium | 2B | PC | Original C608 | Euler | Medium | 0.9 | – | 0 | 0 | – | – | – |
| 332 | 4\_Baseline\_M0.90\_A+2\_medium | 2B | PC | Original C608 | Euler | Medium | 0.9 | – | +2 | 0 | – | – | – |
| 333 | 4\_Baseline\_M0.90\_A+4\_medium | 2B | PC | Original C608 | Euler | Medium | 0.9 | – | +4 | 0 | – | – | – |
| 334 | 4\_Oblique\_ARWIN\_PWIN\_S0\_M0.90\_A-2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.9 | 0 | −2 | 0 | Chosen | Chosen | – |
| 335 | 4\_Oblique\_ARWIN\_PWIN\_S0\_M0.90\_A+0\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.9 | 0 | 0 | 0 | Chosen | Chosen | – |
| 336 | 4\_Oblique\_ARWIN\_PWIN\_S0\_M0.90\_A+2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.9 | 0 | +2 | 0 | Chosen | Chosen | – |
| 337 | 4\_Oblique\_ARWIN\_PWIN\_S0\_M0.90\_A+4\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.9 | 0 | +4 | 0 | Chosen | Chosen | – |
| 338 | 4\_Oblique\_ARWIN\_PWIN\_S15\_M0.90\_A-2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.9 | 15 | −2 | 0 | Chosen | Chosen | – |
| 339 | 4\_Oblique\_ARWIN\_PWIN\_S15\_M0.90\_A+0\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.9 | 15 | 0 | 0 | Chosen | Chosen | – |
| 340 | 4\_Oblique\_ARWIN\_PWIN\_S15\_M0.90\_A+2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.9 | 15 | +2 | 0 | Chosen | Chosen | – |
| 341 | 4\_Oblique\_ARWIN\_PWIN\_S15\_M0.90\_A+4\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.9 | 15 | +4 | 0 | Chosen | Chosen | – |
| 342 | 4\_Oblique\_ARWIN\_PWIN\_S30\_M0.90\_A-2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | −2 | 0 | Chosen | Chosen | yes |
| 343 | 4\_Oblique\_ARWIN\_PWIN\_S30\_M0.90\_A+0\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | 0 | 0 | Chosen | Chosen | yes |
| 344 | 4\_Oblique\_ARWIN\_PWIN\_S30\_M0.90\_A+2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | +2 | 0 | Chosen | Chosen | yes |
| 345 | 4\_Oblique\_ARWIN\_PWIN\_S30\_M0.90\_A+4\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | +4 | 0 | Chosen | Chosen | yes |
| 346 | 4\_Oblique\_ARWIN\_PWIN\_S45\_M0.90\_A-2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.9 | 45 | −2 | 0 | Chosen | Chosen | – |
| 347 | 4\_Oblique\_ARWIN\_PWIN\_S45\_M0.90\_A+0\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.9 | 45 | 0 | 0 | Chosen | Chosen | – |
| 348 | 4\_Oblique\_ARWIN\_PWIN\_S45\_M0.90\_A+2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.9 | 45 | +2 | 0 | Chosen | Chosen | – |
| 349 | 4\_Oblique\_ARWIN\_PWIN\_S45\_M0.90\_A+4\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.9 | 45 | +4 | 0 | Chosen | Chosen | – |
| 350 | 4\_Oblique\_ARWIN\_PWIN\_S60\_M0.90\_A-2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.9 | 60 | −2 | 0 | Chosen | Chosen | – |
| 351 | 4\_Oblique\_ARWIN\_PWIN\_S60\_M0.90\_A+0\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.9 | 60 | 0 | 0 | Chosen | Chosen | – |
| 352 | 4\_Oblique\_ARWIN\_PWIN\_S60\_M0.90\_A+2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.9 | 60 | +2 | 0 | Chosen | Chosen | – |
| 353 | 4\_Oblique\_ARWIN\_PWIN\_S60\_M0.90\_A+4\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.9 | 60 | +4 | 0 | Chosen | Chosen | – |
| 354 | 4\_Baseline\_M0.90\_A+2\_B+2\_medium | 4 | PC | Original C608 | Euler | Medium | 0.9 | – | +2 | 2 | – | – | – |
| 355 | 4\_Baseline\_M0.95\_A-2\_medium | 4 | PC | Original C608 | Euler | Medium | 0.95 | – | −2 | 0 | – | – | – |
| 356 | 4\_Baseline\_M0.95\_A+0\_medium | 4 | PC | Original C608 | Euler | Medium | 0.95 | – | 0 | 0 | – | – | – |
| 357 | 4\_Baseline\_M0.95\_A+2\_medium | 4 | PC | Original C608 | Euler | Medium | 0.95 | – | +2 | 0 | – | – | – |
| 358 | 4\_Baseline\_M0.95\_A+4\_medium | 4 | PC | Original C608 | Euler | Medium | 0.95 | – | +4 | 0 | – | – | – |
| 359 | 4\_Oblique\_ARWIN\_PWIN\_S0\_M0.95\_A-2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.95 | 0 | −2 | 0 | Chosen | Chosen | – |
| 360 | 4\_Oblique\_ARWIN\_PWIN\_S0\_M0.95\_A+0\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.95 | 0 | 0 | 0 | Chosen | Chosen | – |
| 361 | 4\_Oblique\_ARWIN\_PWIN\_S0\_M0.95\_A+2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.95 | 0 | +2 | 0 | Chosen | Chosen | – |
| 362 | 4\_Oblique\_ARWIN\_PWIN\_S0\_M0.95\_A+4\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.95 | 0 | +4 | 0 | Chosen | Chosen | – |
| 363 | 4\_Oblique\_ARWIN\_PWIN\_S30\_M0.95\_A-2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.95 | 30 | −2 | 0 | Chosen | Chosen | – |
| 364 | 4\_Oblique\_ARWIN\_PWIN\_S30\_M0.95\_A+0\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.95 | 30 | 0 | 0 | Chosen | Chosen | – |
| 365 | 4\_Oblique\_ARWIN\_PWIN\_S30\_M0.95\_A+2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.95 | 30 | +2 | 0 | Chosen | Chosen | – |
| 366 | 4\_Oblique\_ARWIN\_PWIN\_S30\_M0.95\_A+4\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.95 | 30 | +4 | 0 | Chosen | Chosen | – |
| 367 | 4\_Oblique\_ARWIN\_PWIN\_S45\_M0.95\_A-2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.95 | 45 | −2 | 0 | Chosen | Chosen | – |
| 368 | 4\_Oblique\_ARWIN\_PWIN\_S45\_M0.95\_A+0\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.95 | 45 | 0 | 0 | Chosen | Chosen | – |
| 369 | 4\_Oblique\_ARWIN\_PWIN\_S45\_M0.95\_A+2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.95 | 45 | +2 | 0 | Chosen | Chosen | – |
| 370 | 4\_Oblique\_ARWIN\_PWIN\_S45\_M0.95\_A+4\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.95 | 45 | +4 | 0 | Chosen | Chosen | – |
| 371 | 4\_Oblique\_ARWIN\_PWIN\_S60\_M0.95\_A-2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.95 | 60 | −2 | 0 | Chosen | Chosen | – |
| 372 | 4\_Oblique\_ARWIN\_PWIN\_S60\_M0.95\_A+0\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.95 | 60 | 0 | 0 | Chosen | Chosen | – |
| 373 | 4\_Oblique\_ARWIN\_PWIN\_S60\_M0.95\_A+2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.95 | 60 | +2 | 0 | Chosen | Chosen | – |
| 374 | 4\_Oblique\_ARWIN\_PWIN\_S60\_M0.95\_A+4\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.95 | 60 | +4 | 0 | Chosen | Chosen | – |
| 375 | 4\_Baseline\_M0.95\_A+2\_B+2\_medium | 4 | PC | Original C608 | Euler | Medium | 0.95 | – | +2 | 2 | – | – | – |
| 376 | 4\_Baseline\_M1.05\_A-2\_medium | 2B | PC | Original C608 | Euler | Medium | 1.05 | – | −2 | 0 | – | – | – |
| 377 | 4\_Baseline\_M1.05\_A+0\_medium | 2B | PC | Original C608 | Euler | Medium | 1.05 | – | 0 | 0 | – | – | – |
| 378 | 4\_Baseline\_M1.05\_A+2\_medium | 2B | PC | Original C608 | Euler | Medium | 1.05 | – | +2 | 0 | – | – | – |
| 379 | 4\_Baseline\_M1.05\_A+4\_medium | 2B | PC | Original C608 | Euler | Medium | 1.05 | – | +4 | 0 | – | – | – |
| 380 | 4\_Oblique\_ARWIN\_PWIN\_S0\_M1.05\_A-2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.05 | 0 | −2 | 0 | Chosen | Chosen | – |
| 381 | 4\_Oblique\_ARWIN\_PWIN\_S0\_M1.05\_A+0\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.05 | 0 | 0 | 0 | Chosen | Chosen | – |
| 382 | 4\_Oblique\_ARWIN\_PWIN\_S0\_M1.05\_A+2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.05 | 0 | +2 | 0 | Chosen | Chosen | – |
| 383 | 4\_Oblique\_ARWIN\_PWIN\_S0\_M1.05\_A+4\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.05 | 0 | +4 | 0 | Chosen | Chosen | – |
| 384 | 4\_Oblique\_ARWIN\_PWIN\_S30\_M1.05\_A-2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.05 | 30 | −2 | 0 | Chosen | Chosen | – |
| 385 | 4\_Oblique\_ARWIN\_PWIN\_S30\_M1.05\_A+0\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.05 | 30 | 0 | 0 | Chosen | Chosen | – |
| 386 | 4\_Oblique\_ARWIN\_PWIN\_S30\_M1.05\_A+2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.05 | 30 | +2 | 0 | Chosen | Chosen | – |
| 387 | 4\_Oblique\_ARWIN\_PWIN\_S30\_M1.05\_A+4\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.05 | 30 | +4 | 0 | Chosen | Chosen | – |
| 388 | 4\_Oblique\_ARWIN\_PWIN\_S45\_M1.05\_A-2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.05 | 45 | −2 | 0 | Chosen | Chosen | – |
| 389 | 4\_Oblique\_ARWIN\_PWIN\_S45\_M1.05\_A+0\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.05 | 45 | 0 | 0 | Chosen | Chosen | – |
| 390 | 4\_Oblique\_ARWIN\_PWIN\_S45\_M1.05\_A+2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.05 | 45 | +2 | 0 | Chosen | Chosen | – |
| 391 | 4\_Oblique\_ARWIN\_PWIN\_S45\_M1.05\_A+4\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.05 | 45 | +4 | 0 | Chosen | Chosen | – |
| 392 | 4\_Oblique\_ARWIN\_PWIN\_S60\_M1.05\_A-2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.05 | 60 | −2 | 0 | Chosen | Chosen | – |
| 393 | 4\_Oblique\_ARWIN\_PWIN\_S60\_M1.05\_A+0\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.05 | 60 | 0 | 0 | Chosen | Chosen | – |
| 394 | 4\_Oblique\_ARWIN\_PWIN\_S60\_M1.05\_A+2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.05 | 60 | +2 | 0 | Chosen | Chosen | – |
| 395 | 4\_Oblique\_ARWIN\_PWIN\_S60\_M1.05\_A+4\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.05 | 60 | +4 | 0 | Chosen | Chosen | – |
| 396 | 4\_Baseline\_M1.05\_A+2\_B+2\_medium | 4 | PC | Original C608 | Euler | Medium | 1.05 | – | +2 | 2 | – | – | – |
| 397 | 4\_Baseline\_M1.10\_A-2\_medium | 4 | PC | Original C608 | Euler | Medium | 1.1 | – | −2 | 0 | – | – | – |
| 398 | 4\_Baseline\_M1.10\_A+0\_medium | 4 | PC | Original C608 | Euler | Medium | 1.1 | – | 0 | 0 | – | – | – |
| 399 | 4\_Baseline\_M1.10\_A+2\_medium | 4 | PC | Original C608 | Euler | Medium | 1.1 | – | +2 | 0 | – | – | – |
| 400 | 4\_Baseline\_M1.10\_A+4\_medium | 4 | PC | Original C608 | Euler | Medium | 1.1 | – | +4 | 0 | – | – | – |
| 401 | 4\_Oblique\_ARWIN\_PWIN\_S0\_M1.10\_A-2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.1 | 0 | −2 | 0 | Chosen | Chosen | – |
| 402 | 4\_Oblique\_ARWIN\_PWIN\_S0\_M1.10\_A+0\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.1 | 0 | 0 | 0 | Chosen | Chosen | – |
| 403 | 4\_Oblique\_ARWIN\_PWIN\_S0\_M1.10\_A+2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.1 | 0 | +2 | 0 | Chosen | Chosen | – |
| 404 | 4\_Oblique\_ARWIN\_PWIN\_S0\_M1.10\_A+4\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.1 | 0 | +4 | 0 | Chosen | Chosen | – |
| 405 | 4\_Oblique\_ARWIN\_PWIN\_S30\_M1.10\_A-2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.1 | 30 | −2 | 0 | Chosen | Chosen | – |
| 406 | 4\_Oblique\_ARWIN\_PWIN\_S30\_M1.10\_A+0\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.1 | 30 | 0 | 0 | Chosen | Chosen | – |
| 407 | 4\_Oblique\_ARWIN\_PWIN\_S30\_M1.10\_A+2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.1 | 30 | +2 | 0 | Chosen | Chosen | – |
| 408 | 4\_Oblique\_ARWIN\_PWIN\_S30\_M1.10\_A+4\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.1 | 30 | +4 | 0 | Chosen | Chosen | – |
| 409 | 4\_Oblique\_ARWIN\_PWIN\_S45\_M1.10\_A-2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.1 | 45 | −2 | 0 | Chosen | Chosen | – |
| 410 | 4\_Oblique\_ARWIN\_PWIN\_S45\_M1.10\_A+0\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.1 | 45 | 0 | 0 | Chosen | Chosen | – |
| 411 | 4\_Oblique\_ARWIN\_PWIN\_S45\_M1.10\_A+2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.1 | 45 | +2 | 0 | Chosen | Chosen | – |
| 412 | 4\_Oblique\_ARWIN\_PWIN\_S45\_M1.10\_A+4\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.1 | 45 | +4 | 0 | Chosen | Chosen | – |
| 413 | 4\_Oblique\_ARWIN\_PWIN\_S60\_M1.10\_A-2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.1 | 60 | −2 | 0 | Chosen | Chosen | – |
| 414 | 4\_Oblique\_ARWIN\_PWIN\_S60\_M1.10\_A+0\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.1 | 60 | 0 | 0 | Chosen | Chosen | – |
| 415 | 4\_Oblique\_ARWIN\_PWIN\_S60\_M1.10\_A+2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.1 | 60 | +2 | 0 | Chosen | Chosen | – |
| 416 | 4\_Oblique\_ARWIN\_PWIN\_S60\_M1.10\_A+4\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.1 | 60 | +4 | 0 | Chosen | Chosen | – |
| 417 | 4\_Baseline\_M1.10\_A+2\_B+2\_medium | 4 | PC | Original C608 | Euler | Medium | 1.1 | – | +2 | 2 | – | – | – |
| 418 | 4\_Baseline\_M1.20\_A-2\_medium | 2B | PC | Original C608 | Euler | Medium | 1.2 | – | −2 | 0 | – | – | – |
| 419 | 4\_Baseline\_M1.20\_A+0\_medium | 2B | PC | Original C608 | Euler | Medium | 1.2 | – | 0 | 0 | – | – | – |
| 420 | 4\_Baseline\_M1.20\_A+2\_medium | 2B | PC | Original C608 | Euler | Medium | 1.2 | – | +2 | 0 | – | – | – |
| 421 | 4\_Baseline\_M1.20\_A+4\_medium | 2B | PC | Original C608 | Euler | Medium | 1.2 | – | +4 | 0 | – | – | – |
| 422 | 4\_Oblique\_ARWIN\_PWIN\_S0\_M1.20\_A-2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.2 | 0 | −2 | 0 | Chosen | Chosen | – |
| 423 | 4\_Oblique\_ARWIN\_PWIN\_S0\_M1.20\_A+0\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.2 | 0 | 0 | 0 | Chosen | Chosen | – |
| 424 | 4\_Oblique\_ARWIN\_PWIN\_S0\_M1.20\_A+2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.2 | 0 | +2 | 0 | Chosen | Chosen | – |
| 425 | 4\_Oblique\_ARWIN\_PWIN\_S0\_M1.20\_A+4\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.2 | 0 | +4 | 0 | Chosen | Chosen | – |
| 426 | 4\_Oblique\_ARWIN\_PWIN\_S30\_M1.20\_A-2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.2 | 30 | −2 | 0 | Chosen | Chosen | – |
| 427 | 4\_Oblique\_ARWIN\_PWIN\_S30\_M1.20\_A+0\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.2 | 30 | 0 | 0 | Chosen | Chosen | – |
| 428 | 4\_Oblique\_ARWIN\_PWIN\_S30\_M1.20\_A+2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.2 | 30 | +2 | 0 | Chosen | Chosen | – |
| 429 | 4\_Oblique\_ARWIN\_PWIN\_S30\_M1.20\_A+4\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.2 | 30 | +4 | 0 | Chosen | Chosen | – |
| 430 | 4\_Oblique\_ARWIN\_PWIN\_S45\_M1.20\_A-2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.2 | 45 | −2 | 0 | Chosen | Chosen | – |
| 431 | 4\_Oblique\_ARWIN\_PWIN\_S45\_M1.20\_A+0\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.2 | 45 | 0 | 0 | Chosen | Chosen | – |
| 432 | 4\_Oblique\_ARWIN\_PWIN\_S45\_M1.20\_A+2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.2 | 45 | +2 | 0 | Chosen | Chosen | – |
| 433 | 4\_Oblique\_ARWIN\_PWIN\_S45\_M1.20\_A+4\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.2 | 45 | +4 | 0 | Chosen | Chosen | – |
| 434 | 4\_Oblique\_ARWIN\_PWIN\_S60\_M1.20\_A-2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.2 | 60 | −2 | 0 | Chosen | Chosen | – |
| 435 | 4\_Oblique\_ARWIN\_PWIN\_S60\_M1.20\_A+0\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.2 | 60 | 0 | 0 | Chosen | Chosen | – |
| 436 | 4\_Oblique\_ARWIN\_PWIN\_S60\_M1.20\_A+2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.2 | 60 | +2 | 0 | Chosen | Chosen | – |
| 437 | 4\_Oblique\_ARWIN\_PWIN\_S60\_M1.20\_A+4\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.2 | 60 | +4 | 0 | Chosen | Chosen | – |
| 438 | 4\_Baseline\_M1.20\_A+2\_B+2\_medium | 4 | PC | Original C608 | Euler | Medium | 1.2 | – | +2 | 2 | – | – | – |
| 439 | 4\_Baseline\_M1.40\_A-2\_medium | 2B | PC | Original C608 | Euler | Medium | 1.4 | – | −2 | 0 | – | – | – |
| 440 | 4\_Baseline\_M1.40\_A+0\_medium | 2B | PC | Original C608 | Euler | Medium | 1.4 | – | 0 | 0 | – | – | – |
| 441 | 4\_Baseline\_M1.40\_A+2\_medium | 2B | PC | Original C608 | Euler | Medium | 1.4 | – | +2 | 0 | – | – | – |
| 442 | 4\_Baseline\_M1.40\_A+4\_medium | 2B | PC | Original C608 | Euler | Medium | 1.4 | – | +4 | 0 | – | – | – |
| 443 | 4\_Oblique\_ARWIN\_PWIN\_S0\_M1.40\_A-2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.4 | 0 | −2 | 0 | Chosen | Chosen | – |
| 444 | 4\_Oblique\_ARWIN\_PWIN\_S0\_M1.40\_A+0\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.4 | 0 | 0 | 0 | Chosen | Chosen | – |
| 445 | 4\_Oblique\_ARWIN\_PWIN\_S0\_M1.40\_A+2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.4 | 0 | +2 | 0 | Chosen | Chosen | – |
| 446 | 4\_Oblique\_ARWIN\_PWIN\_S0\_M1.40\_A+4\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.4 | 0 | +4 | 0 | Chosen | Chosen | – |
| 447 | 4\_Oblique\_ARWIN\_PWIN\_S30\_M1.40\_A-2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.4 | 30 | −2 | 0 | Chosen | Chosen | – |
| 448 | 4\_Oblique\_ARWIN\_PWIN\_S30\_M1.40\_A+0\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.4 | 30 | 0 | 0 | Chosen | Chosen | – |
| 449 | 4\_Oblique\_ARWIN\_PWIN\_S30\_M1.40\_A+2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.4 | 30 | +2 | 0 | Chosen | Chosen | – |
| 450 | 4\_Oblique\_ARWIN\_PWIN\_S30\_M1.40\_A+4\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.4 | 30 | +4 | 0 | Chosen | Chosen | – |
| 451 | 4\_Oblique\_ARWIN\_PWIN\_S45\_M1.40\_A-2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.4 | 45 | −2 | 0 | Chosen | Chosen | – |
| 452 | 4\_Oblique\_ARWIN\_PWIN\_S45\_M1.40\_A+0\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.4 | 45 | 0 | 0 | Chosen | Chosen | – |
| 453 | 4\_Oblique\_ARWIN\_PWIN\_S45\_M1.40\_A+2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.4 | 45 | +2 | 0 | Chosen | Chosen | – |
| 454 | 4\_Oblique\_ARWIN\_PWIN\_S45\_M1.40\_A+4\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.4 | 45 | +4 | 0 | Chosen | Chosen | – |
| 455 | 4\_Oblique\_ARWIN\_PWIN\_S60\_M1.40\_A-2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | −2 | 0 | Chosen | Chosen | yes |
| 456 | 4\_Oblique\_ARWIN\_PWIN\_S60\_M1.40\_A+0\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | 0 | 0 | Chosen | Chosen | yes |
| 457 | 4\_Oblique\_ARWIN\_PWIN\_S60\_M1.40\_A+2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +2 | 0 | Chosen | Chosen | yes |
| 458 | 4\_Oblique\_ARWIN\_PWIN\_S60\_M1.40\_A+4\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +4 | 0 | Chosen | Chosen | yes |
| 459 | 4\_Baseline\_M1.40\_A+2\_B+2\_medium | 4 | PC | Original C608 | Euler | Medium | 1.4 | – | +2 | 2 | – | – | – |
| 460 | 4\_Baseline\_M0.40\_A-2\_medium | 4 | PC | Original C608 | Euler | Medium | 0.4 | – | −2 | 0 | – | – | – |
| 461 | 4\_Baseline\_M0.40\_A+0\_medium | 4 | PC | Original C608 | Euler | Medium | 0.4 | – | 0 | 0 | – | – | – |
| 462 | 4\_Baseline\_M0.40\_A+2\_medium | 4 | PC | Original C608 | Euler | Medium | 0.4 | – | +2 | 0 | – | – | – |
| 463 | 4\_Baseline\_M0.40\_A+4\_medium | 4 | PC | Original C608 | Euler | Medium | 0.4 | – | +4 | 0 | – | – | – |
| 464 | 4\_Oblique\_ARWIN\_PWIN\_S0\_M0.40\_A-2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.4 | 0 | −2 | 0 | Chosen | Chosen | – |
| 465 | 4\_Oblique\_ARWIN\_PWIN\_S0\_M0.40\_A+0\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.4 | 0 | 0 | 0 | Chosen | Chosen | – |
| 466 | 4\_Oblique\_ARWIN\_PWIN\_S0\_M0.40\_A+2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.4 | 0 | +2 | 0 | Chosen | Chosen | – |
| 467 | 4\_Oblique\_ARWIN\_PWIN\_S0\_M0.40\_A+4\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.4 | 0 | +4 | 0 | Chosen | Chosen | – |
| 468 | 4\_Oblique\_ARWIN\_PWIN\_S15\_M0.40\_A-2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.4 | 15 | −2 | 0 | Chosen | Chosen | – |
| 469 | 4\_Oblique\_ARWIN\_PWIN\_S15\_M0.40\_A+0\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.4 | 15 | 0 | 0 | Chosen | Chosen | – |
| 470 | 4\_Oblique\_ARWIN\_PWIN\_S15\_M0.40\_A+2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.4 | 15 | +2 | 0 | Chosen | Chosen | – |
| 471 | 4\_Oblique\_ARWIN\_PWIN\_S15\_M0.40\_A+4\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.4 | 15 | +4 | 0 | Chosen | Chosen | – |
| 472 | 4\_Oblique\_ARWIN\_PWIN\_S30\_M0.40\_A-2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.4 | 30 | −2 | 0 | Chosen | Chosen | – |
| 473 | 4\_Oblique\_ARWIN\_PWIN\_S30\_M0.40\_A+0\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.4 | 30 | 0 | 0 | Chosen | Chosen | – |
| 474 | 4\_Oblique\_ARWIN\_PWIN\_S30\_M0.40\_A+2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.4 | 30 | +2 | 0 | Chosen | Chosen | – |
| 475 | 4\_Oblique\_ARWIN\_PWIN\_S30\_M0.40\_A+4\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.4 | 30 | +4 | 0 | Chosen | Chosen | – |
| 476 | 4\_Baseline\_M0.40\_A+2\_B+2\_medium | 4 | PC | Original C608 | Euler | Medium | 0.4 | – | +2 | 2 | – | – | – |
| 477 | 4\_Oblique\_ARWIN\_PWIN\_S30\_M0.50\_A+2\_B+2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.5 | 30 | +2 | 2 | Chosen | Chosen | – |
| 478 | 4\_Oblique\_ARWIN\_PWIN\_S30\_M0.90\_A+2\_B+2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 0.9 | 30 | +2 | 2 | Chosen | Chosen | – |
| 479 | 4\_Oblique\_ARWIN\_PWIN\_S60\_M1.40\_A+2\_B+2\_medium | 4 | PC | Oblique C608 | Euler | Medium | 1.4 | 60 | +2 | 2 | Chosen | Chosen | – |
| 480 | 4\_Baseline\_M1.40\_A+0\_medium\_repeat1 | 4 | PC | Original C608 | Euler | Medium | 1.4 | – | 0 | 0 | – | – | – |
| 481 | 5\_Oblique\_ARWIN\_PWIN\_S30\_M0.90\_A+2\_coarse | 5 | PC | Oblique C608 | Euler | Coarse | 0.9 | 30 | +2 | 0 | Chosen | Chosen | – |
| 482 | 5\_Oblique\_ARWIN\_PWIN\_S30\_M0.90\_A+2\_between | 5 | PC | Oblique C608 | Euler | Between | 0.9 | 30 | +2 | 0 | Chosen | Chosen | – |
| 483 | 5\_Oblique\_ARWIN\_PWIN\_S30\_M0.90\_A+2\_fine | 5 | AWS | Oblique C608 | Euler | Fine | 0.9 | 30 | +2 | 0 | Chosen | Chosen | – |
| 484 | 5\_Oblique\_ARWIN\_PWIN\_S30\_M0.90\_A+2\_rans\_regular | 5 | AWS | Oblique C608 | RANS | Boundary layer | 0.9 | 30 | +2 | 0 | Chosen | Chosen | – |
| 485 | 5\_Oblique\_ARWIN\_PWIN\_S60\_M1.40\_A+2\_coarse | 5 | PC | Oblique C608 | Euler | Coarse | 1.4 | 60 | +2 | 0 | Chosen | Chosen | – |
| 486 | 5\_Oblique\_ARWIN\_PWIN\_S60\_M1.40\_A+2\_between | 5 | PC | Oblique C608 | Euler | Between | 1.4 | 60 | +2 | 0 | Chosen | Chosen | – |
| 487 | 5\_Oblique\_ARWIN\_PWIN\_S60\_M1.40\_A+2\_fine | 5 | AWS | Oblique C608 | Euler | Fine | 1.4 | 60 | +2 | 0 | Chosen | Chosen | – |
| 488 | 5\_Oblique\_ARWIN\_PWIN\_S60\_M1.40\_A+2\_rans\_regular | 5 | AWS | Oblique C608 | RANS | Boundary layer | 1.4 | 60 | +2 | 0 | Chosen | Chosen | – |

# Sources (APA 7)

Alag, G. S., Kempel, R. W., Pahle, J. W., Bresina, J. J., & Bartoli, F. (1986). *Model-following control for an oblique-wing aircraft* (NASA TM-88269). National Aeronautics and Space Administration. https://ntrs.nasa.gov/citations/19860020395

Anthropic. (2026). *Claude* (Opus 5.5) [Large language model]. https://claude.ai

Berton, J. J., Huff, D. L., Geiselhart, K., & Seidel, J. (2020). *Supersonic technology concept aeroplanes for environmental studies* (AIAA 2020-0263). AIAA Scitech 2020 Forum. https://doi.org/10.2514/6.2020-0263

Castner, R., Simerly, S., & Rankin, M. (2018). *Supersonic inlet test for a quiet supersonic transport technology demonstrator in the NASA Glenn 8- by 6-foot supersonic wind tunnel* (NASA/TM-2018-219956). National Aeronautics and Space Administration. https://ntrs.nasa.gov/citations/20180006432

Clark, J. A., & contributors. (n.d.). *Pillow* (Version 12.2.0) [Computer software]. https://pypi.org/project/pillow/12.2.0/

Clarke, M. A., Guidotti, M., Sankalp Shekar, S., Molloy, A., Boggan, C., & Guerrero, Y. N. (2026). RCAIDE: A multidisciplinary analysis toolbox for aircraft design and flight simulation. *Aerospace Science and Technology, 177*, Article 112328. https://doi.org/10.1016/j.ast.2026.112328

Cox, T. H., & Jackson, D. W. (1997). *Evaluation of high-speed civil transport handling qualities criteria with supersonic flight data* (NASA TM-4791). NASA. https://ntrs.nasa.gov/citations/19970014738

Docker, Inc. (n.d.). *Docker Engine* [Computer software]. https://docs.docker.com/engine/

AIAA CFD Drag Prediction Workshop. (2008, November 3). *4th AIAA CFD Drag Prediction Workshop: Gridding guidelines*. NASA Langley Research Center. Retrieved December 20, 2026, from the Internet Archive copy of 1 June 2025: https://web.archive.org/web/20250601025014/https://aiaa-dpw.larc.nasa.gov/Workshop4/gridding_guidelines_4.html

AIAA CFD High Lift Prediction Workshop. (2009, June 11). *1st AIAA CFD High Lift Prediction Workshop: Gridding guidelines*. NASA Langley Research Center. Retrieved December 20, 2026, from the Internet Archive copy of 2 June 2025: https://web.archive.org/web/20250602171805/https://hiliftpw.larc.nasa.gov/Workshop1/GriddingGuidelinesHiLiftPW1-11JUN09.pdf

Diskin, B., Thomas, J. L., Rumsey, C. L., & Schwöppe, A. (2015, January 5–9). *Grid convergence for turbulent flows* (AIAA Paper 2015-1746) [Conference paper]. 53rd AIAA Aerospace Sciences Meeting, Kissimmee, FL, United States. https://doi.org/10.2514/6.2015-1746

Eça, L., & Hoekstra, M. (2014). A procedure for the estimation of the numerical uncertainty of CFD calculations based on grid refinement studies. *Journal of Computational Physics, 262*, 104–130. https://doi.org/10.1016/j.jcp.2014.01.006

Economon, T. D., Palacios, F., Copeland, S. R., Lukaczyk, T. W., & Alonso, J. J. (2016). SU2: An open-source suite for multiphysics simulation and design. *AIAA Journal, 54*(3), 828–846. https://doi.org/10.2514/1.J053813

Gallagher, C., Stuart, C., & Spence, S. (2025). Liquid hydrogen and synthetic sustainable aviation fuel: A European airline case study. *Journal of the Global Power and Propulsion Society, 9*, 192–212. https://doi.org/10.33737/jgpps/204054

General Electric Company. (1983). *Energy Efficient Engine: Flight propulsion system final design and analysis* (NASA CR-168219). National Aeronautics and Space Administration. https://ntrs.nasa.gov/citations/19900019242

Geuzaine, C., & Remacle, J.-F. (2009). Gmsh: A 3-D finite element mesh generator with built-in pre- and post-processing facilities. *International Journal for Numerical Methods in Engineering, 79*(11), 1309–1331. https://doi.org/10.1002/nme.2579

Federal Aviation Administration. (2018). *Flight test guide for certification of transport category airplanes* (Advisory Circular 25-7D). U.S. Department of Transportation. https://www.faa.gov/documentLibrary/media/Advisory_Circular/AC_25-7D.pdf

Glauert, H. (1927). *Theoretical relationships for an aerofoil with hinged flap* (ARC R&M 1095). Aeronautical Research Committee. https://reports.aerade.cranfield.ac.uk/handle/1826.2/1412

Graham, L. A., Jones, R. T., & Summers, J. L. (1973). *Wind tunnel tests of an F-8 airplane model equipped with an oblique wing* (NASA TM X-62,273). National Aeronautics and Space Administration. https://ntrs.nasa.gov/citations/19730024241

Harris, C. R., Millman, K. J., van der Walt, S. J., Gommers, R., Virtanen, P., Cournapeau, D., Wieser, E., Taylor, J., Berg, S., Smith, N. J., Kern, R., Picus, M., Hoyer, S., van Kerkwijk, M. H., Brett, M., Haldane, A., del Río, J. F., Wiebe, M., Peterson, P., . . . Oliphant, T. E. (2020). Array programming with NumPy. *Nature, 585*(7825), 357–362. https://doi.org/10.1038/s41586-020-2649-2

Hopkins, E. J. (1972). *Charts for predicting turbulent skin friction from the Van Driest method (II)* (NASA TN D-6945). National Aeronautics and Space Administration. https://ntrs.nasa.gov/citations/19730001588

Horvath, B. L., & Wells, D. P. (2018). Comparison of aircraft conceptual design weight estimation methods to the Flight Optimization System. In *2018 AIAA Aerospace Sciences Meeting* (AIAA 2018-2032). American Institute of Aeronautics and Astronautics. https://ntrs.nasa.gov/citations/20190000431

Hunter, J. D. (2007). Matplotlib: A 2D graphics environment. *Computing in Science & Engineering, 9*(3), 90–95. https://doi.org/10.1109/MCSE.2007.55

Jameson, A., Schmidt, W., & Turkel, E. (1981). *Numerical solution of the Euler equations by finite volume methods using Runge Kutta time stepping schemes* (AIAA 81-1259). AIAA 14th Fluid and Plasma Dynamics Conference. https://doi.org/10.2514/6.1981-1259

Kennelly, R. A., Jr., Carmichael, R. L., Smith, S. C., Strong, J. M., & Kroo, I. M. (1999). *Experimental aerodynamic characteristics of an oblique wing for the F-8 OWRA* (NASA/TM-1999-209579). National Aeronautics and Space Administration. https://ntrs.nasa.gov/citations/20050243387

Kennelly, R. A., Jr., Kroo, I. M., Strong, J. M., & Carmichael, R. L. (1990). *Transonic wind tunnel test of a 14 percent thick oblique wing* (NASA TM-102230). National Aeronautics and Space Administration. https://ntrs.nasa.gov/citations/19920022969


Koenig, R. W., & Fishbach, L. H. (1972). *GENENG: A program for calculating design and off-design performance for turbojet and turbofan engines* (NASA TN D-6552). National Aeronautics and Space Administration. https://ntrs.nasa.gov/citations/19720011133

Liew, K. H., Urip, E., & Yang, S. L. (2005). *Performance (off-design) cycle analysis for a turbofan engine with interstage turbine burner* (NASA/TM-2005-213659). National Aeronautics and Space Administration. https://ntrs.nasa.gov/citations/20050207438

Liu, Z., Sun, H., Zhang, H., Li, J., & Fu, W. (2026). Aerodynamic effects of the oblique angle and the asymmetric leading-edge sweep on an oblique-wing aircraft. *Aerospace, 13*(1), Article 91. https://doi.org/10.3390/aerospace13010091

Lockheed Martin. (n.d.). *X-59 quiet supersonic technology X-plane* [Product card]. https://www.lockheedmartin.com/content/dam/lockheed-martin/aero/documents/quietSuperSonic/P22-01661%20Product%20Card%20X-59.pdf

Loftin, L. K., Jr. (1948). *Theoretical and experimental data for a number of NACA 6A-series airfoil sections* (NACA Report 903). National Advisory Committee for Aeronautics. https://ntrs.nasa.gov/citations/19930091970

Kempel, R. W., McNeill, W. E., Gilyard, G. B., & Maine, T. A. (1988). *A piloted evaluation of an oblique-wing research aircraft motion simulation with decoupling control laws* (NASA TP-2874). NASA. https://ntrs.nasa.gov/citations/19890006559

Mansur, M. H., Lusardi, J. A., Tischler, M. B., & Berger, T. (2009, May 27–29). *Achieving the best compromise between stability margins and disturbance rejection performance* [Paper presentation]. American Helicopter Society 65th Annual Forum, Grapevine, TX, United States. https://gcp-web.sjsu.edu/researchfoundation/docs/AHS_2009_Mansur.pdf

Mason, W. H. (n.d.). Appendix D: Programs. In *Applied computational aerodynamics*. Virginia Tech. https://archive.aoe.vt.edu/mason/Mason_f/CAtxtAppD5.pdf

McBride, B. J., Zehe, M. J., & Gordon, S. (2002). *NASA Glenn coefficients for calculating thermodynamic properties of individual species* (NASA/TP-2002-211556). National Aeronautics and Space Administration.

McKinney, W. (2010). Data structures for statistical computing in Python. In *Proceedings of the 9th Python in Science Conference* (pp. 51–56).

MIT Laboratory for Aviation and the Environment. (2025). *pyNA: Python noise assessment* (Commit 7afcfd4) [Computer software]. GitHub. https://github.com/MIT-LAE/pyna

Morrison, J. H., & Hemsch, M. J. (2007). *Statistical analysis of the AIAA Drag Prediction Workshop CFD solutions*. NASA Langley Research Center. https://ntrs.nasa.gov/citations/20080002265

Nagaraja, K. S., Kraft, R., & Felt, L. (1998). *Evaluation of aeroservoelastic effects on flutter* (NF1676L-13581) [Contractor report, NASA High-Speed Research program]. Boeing Commercial Airplane Co. for NASA Langley Research Center. https://ntrs.nasa.gov/citations/20110020845

NASA Glenn Research Center. (n.d.-a). *Induced drag coefficient*. https://www.grc.nasa.gov/www/k-12/VirtualAero/BottleRocket/airplane/induced.html

NASA Glenn Research Center. (n.d.-b). *Inlet performance*. https://www.grc.nasa.gov/www/K-12/airplane/inleth.html

National Aeronautics and Space Administration. (2024). *Standard for models and simulations* (NASA-STD-7009B). Office of the NASA Chief Engineer. https://standards.nasa.gov/sites/default/files/standards/NASA/B/1/NASA-STD-7009B-Final-3-5-2024.pdf

National Oceanic and Atmospheric Administration, National Aeronautics and Space Administration, & United States Air Force. (1976). *U.S. standard atmosphere, 1976* (NOAA-S/T 76-1562; NASA-TM-X-74335). U.S. Government Printing Office.

NPARC Alliance. (2021, February 10). *Examining iterative convergence*. NASA Glenn Research Center. https://www.grc.nasa.gov/WWW/wind/valid/tutorial/iterconv.html

Pantalone, G., de la Rosa Blanco, E., & Willcox, K. (2016). *TASOPT engine model development* (Report No. PARTNER-COE-2016-004). Partnership for AiR Transportation Noise and Emissions Reduction. https://ascent.aero/documents/2020/02/tasopt-engine-model-development.pdf/

Park, M. A., & Carter, M. B. (2021). *Nearfield summary and analysis of the third AIAA sonic boom prediction workshop C608 low boom demonstrator* (AIAA 2021-0345). AIAA Scitech 2021 Forum. https://doi.org/10.2514/6.2021-0345

Peahl, D. L., Kolkailah, F., & Sandlin, D. R. (1986). *A survey of handling qualities criteria and their applications to high performance aircraft* (NASA grant NCC2-338). https://ntrs.nasa.gov/citations/19860021266

Python Software Foundation. (n.d.). *Python* (Version 3.13) [Computer software]. https://www.python.org/

Schmitt, V., & Charpin, F. (1979). Pressure distributions on the ONERA-M6-wing at transonic Mach numbers. In *Experimental data base for computer program assessment* (AGARD AR-138). Advisory Group for Aerospace Research and Development.

Spalart, P., & Allmaras, S. (1992). *A one-equation turbulence model for aerodynamic flows* (AIAA 92-0439). 30th Aerospace Sciences Meeting and Exhibit. https://doi.org/10.2514/6.1992-439

Taylor, B. N., & Kuyatt, C. E. (1994). *Guidelines for evaluating and expressing the uncertainty of NIST measurement results* (NIST Technical Note 1297, 1994 ed.). National Institute of Standards and Technology. https://nvlpubs.nist.gov/nistpubs/Legacy/TN/nbstechnicalnote1297.pdf

U.S. Department of Defense. (1980). *Flying qualities of piloted airplanes* (MIL-F-8785C).

SU2 Foundation. (n.d.). *Turbulent ONERA M6* [Tutorial]. https://su2code.github.io/tutorials/Turbulent_ONERAM6/

Tucker, W. A. (1948). *Notes on geared tabs at supersonic speeds* (NACA RM L7L04). National Advisory Committee for Aeronautics. https://ntrs.nasa.gov/citations/19930085835

Virtanen, P., Gommers, R., Oliphant, T. E., Haberland, M., Reddy, T., Cournapeau, D., Burovski, E., Peterson, P., Weckesser, W., Bright, J., van der Walt, S. J., Brett, M., Wilson, J., Millman, K. J., Mayorov, N., Nelson, A. R. J., Jones, E., Kern, R., Larson, E., . . . van Mulbregt, P. (2020). SciPy 1.0: Fundamental algorithms for scientific computing in Python. *Nature Methods, 17*(3), 261–272. https://doi.org/10.1038/s41592-019-0686-2
