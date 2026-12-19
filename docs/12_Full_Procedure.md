# Materials and Procedure

# Materials

## Computers

| Item | Used for |
|---|---|
| Amazon Web Services (AWS) rented computer, Intel or AMD processor, 64-bit Linux | Every result in this study |
| Personal computer (8-core Intel i9-10885H, 32 GB of memory, Windows 11) | Writing and first testing of the scripts. No result comes from it |

## Software

All downloaded software is used exactly as released. Nothing in it is edited.

| Software | Version | What it does here | What goes in | What comes out | License and source |
|---|---|---|---|---|---|
| Gmsh | 4.15.2 | Builds the aircraft shapes and divides the air around them into small cells (a mesh) | Shape file (.step), airfoil points, cell sizes | Mesh (.su2) and mesh report (.json) | GPL-2.0+, gmsh.info |
| SU2 | 8.6.0, OpenMP | Calculates how air flows through the mesh | Mesh (.su2), settings (.cfg) | Lift, drag, side force and turning effects (.csv), pressure on the skin (.csv), friction on the skin (.vtk) | LGPL-2.1, github.com/su2code/SU2 |
| RCAIDE-LEADS | 2.5.1 | Flies the 800-mile mission and adds up the fuel | Lift and drag tables, engine table, weight, flight path | Flight record (.csv), fuel burned | AGPL-3.0, pypi.org/project/RCAIDE-LEADS |
| Python | 3.13 | Runs the project scripts | Scripts | Files listed below | PSF, python.org |
| NumPy and SciPy | 2.5.1 and 1.18.0 (flow steps); 2.5.5 and 1.18.1 (mission steps) | Calculations inside the project scripts | Numbers | Numbers | BSD-3, pypi.org |
| pandas | 3.1.2 | Reads tables in the mission step | Tables | Tables | BSD-3, pypi.org |
| Docker | 29 | Keeps every program version the same on every computer | Recipe files (Dockerfile) | Two sealed program boxes, one for SU2 and one for RCAIDE | Apache-2.0 (engine), docker.com |
| Git and GitHub | 2.54 | Stores every version of the project with its date and time | All project files | Full change history | GPL-2.0, git-scm.com |

## Project scripts

These were written for this study with help from Claude, an AI assistant. All are plain text at github.com/markcwbox-creator/School-Project.

| Script | What it does |
|---|---|
| `experiment_matrix.py` | Writes the list of every run |
| `make_mesh.py`, `shapes.py` | Build the shapes and the Euler meshes |
| `find_engine_panels.py` | Lists which surfaces of NASA's file are inside the engine |
| `make_friction_mesh.py` | Adds thin layers of cells on the skin for friction (RANS) runs |
| `run_case.py` | Fills in SU2's settings, starts it, and decides whether a run counts |
| `verify_setup.py` | Writes the Stage 0B pass or fail list |
| `compare_onera.py`, `compare_f8.py` | Compare simulations with wind-tunnel data |
| `pick_wing.py` | Chooses the wing design |
| `intake_check.py` | Measures the air entering the engine |
| `control_design.py`, `control.py` | Automatic control method, balance and control tests |
| `friction.py`, `aero_tables.py` | Friction drag, and the final lift and drag tables |
| `mesh_check.py`, `friction_check.py` | Error from the mesh, and error from the friction formula |
| `engine_table.py` | Engine thrust and fuel flow table |
| `mission/fly.py`, `check_mission.py` | Fly the mission, then check it without RCAIDE |
| `uncertainty.py` | Final conclusion with its uncertainty |

## Data

| Data | Used for | Source |
|---|---|---|
| C608 shape file | The original aircraft, and the body of the oblique one | NASA, Third AIAA Sonic Boom Prediction Workshop |
| ONERA M6 wing shape and pressures | Stage 1 | Schmitt and Charpin (1979), copy from NASA Glenn |
| F-8 oblique-wing model shape and forces | Stage 2, and the oblique wing's shape and airfoils | Kennelly et al. (1999), NASA/TM-1999-209579 |
| F-8 oblique-wing motion equations and response graphs | Test of the control method | Alag et al. (1986), NASA TM-88269 |
| Engine data for a 55-tonne concept aircraft | Engine table | Berton et al. (2020), NASA |
| Supersonic engine table | Check of the engine table | MIT pyNA project |
| Gas properties | Engine table | McBride et al. (2002), NASA |
| Handling and control limits | Stage 4B | MIL-F-8785C; SAE AS94900 |
| Maximum design gross weight, 25,000 lb | Starting weight | Lockheed Martin X-59 product card |

Every download is listed with its web address, date and digital fingerprint (SHA-256) in `docs/downloads_log.csv`.

# Procedure

## Overview

This study tests whether replacing the wing of NASA's C608 aircraft (the X-59 design) with an oblique wing reduces the fuel burned on an 800-mile flight carrying 200 kg of cargo. An oblique wing is one straight wing that turns on a pivot, so one side points forward and the other points back. Takeoff and landing are not included. All testing is done by computer simulation.

**Engineering goal:** design an oblique-wing version of the C608 that burns **measurably less fuel** than the original, holds Mach 1.40 without an afterburner, and can be balanced and controlled by the same method as the original.

**What "measurably" means.** A saving counts only if it is larger than the error of this study. Stage 7 calculates that error. The goal is met if the whole 95% interval shows a saving. The size of the saving is then reported as it is, with no fixed percentage to reach.

**How small a saving can be measured.** This depends on how accurately each aircraft's drag is known. These are estimates made before the study, and Stage 7 replaces them:

| Error in each aircraft's own drag | Smallest saving that can be shown |
|---|---|
| 1% | About 3% |
| 2% | About 6% |
| 3% | About 8% |

The target for the simulations is therefore an error of 2% or less, so that savings of about 6% or more can be detected. Earlier research favored oblique wings for lower fuel use (Jones and Nisbet, 1974), but it compared whole aircraft designed around the wing. This study places an existing wing shape on a body that was not designed for it. An expert wing designer could probably save more, so a small saving or no saving here would not show that oblique wings do not work.

**Order of the stages.** Each stage must pass before the next one starts.

| Stage | Purpose | What is being optimized | Flow runs |
|---|---|---|---|
| 0 | Install the software and test each part | Nothing. Pass or fail | 1 example |
| 0B | Verify the whole setup on AWS | Nothing. Pass or fail | 8 checks |
| 1 | Check the flow solver on a simple wing | Nothing. Accuracy | 5 Euler, 1 RANS |
| 2 | Check the method on an oblique-wing aircraft | Nothing. Accuracy | 11 Euler, 1 RANS |
| 3 | Choose the oblique wing | **Lowest drag at cruise lift** | 76 Euler |
| 3B | Test whether the wing belongs below the body | Nothing. One question | 2 Euler, 1 RANS |
| 4 | Measure the forces on both aircraft | Nothing. Equal treatment | 158 Euler |
| 4B | Balance and control both aircraft | **Smallest control movement** | None |
| 5 | Measure the error in Stage 4 | Nothing. Size of the error | 5 Euler, 4 RANS |
| 6 | Calculate the fuel burned | **Lowest fuel flow, by choosing the sweep** | None (missions) |
| 7 | Calculate the uncertainty | Nothing. Confidence | None (4,000 missions) |

Stages 1 to 5 use 257 Euler runs and 7 RANS runs, **264 in total**. Each has its own ID in `runs/planned/experiment_matrix.csv`.

**Two kinds of flow run.** *Euler* runs ignore the friction between air and skin. They are fast, and friction drag is added afterwards with a standard formula. *RANS* runs (friction runs) calculate the thin layer of slow air on the skin directly. They are much slower, so only a few are done, to check that the formula is good enough.

**Highest speed.** Mach 1.40 is the highest speed in this study, because the F-8 wind-tunnel data stops there. No result is given or implied for any higher speed.

## Variables

**Independent variables:** aircraft type (original or oblique wing), wing aspect ratio, pivot position, sweep angle, Mach number, angle of attack.

**Dependent variable:** fuel burned (kg) over the 800-mile flight.

**Controlled variables:**

- Wetted wing area, 92.4 m². This is all the wing skin that touches air, measured on NASA's file
- Starting weight, 11,340 kg including 200 kg of cargo. The oblique wing starts 250 kg heavier because of its pivot
- Engine, with no afterburner
- Flight path, distance (800 statute miles) and standard atmosphere
- Balance point, control surfaces, control method and control settings
- Mesh rules, solver settings and rules for when a run counts

**Measured but not controlled:** wing volume, because a thicker wing makes more drag at supersonic speed.

## Rules for every flow run

**Meshes.** Coarse, medium and fine meshes are made. Each uses cells 1.4 times smaller than the last.

| Shape | Coarse | Medium | Fine | Friction (RANS) |
|---|---|---|---|---|
| ONERA M6 wing | 0.20 million | 0.55 million | 1.50 million (plus 3.75 extra-fine) | Medium skin plus layers |
| F-8 model | 1.0 million | 2.7 million | 7.4 million | Medium skin plus layers |
| C608, both versions | 1.5 million | 4.1 million | 11.2 million | Medium skin plus layers |

Reported results use the **medium** mesh. The coarse mesh is used only to compare wing designs with each other, to compare wing positions, and to measure mesh error.

*Every Euler mesh must pass:* cell count within 10% of the target (35% for the C608, because both versions must use the same cell sizes); skin area and volume within 0.5% of the shape; no inverted cells; fewer than 0.1% poor cells; and equal skin facing left and right, within 0.1%.

*Every friction mesh* starts from the skin of the Euler mesh. Up to 45 thin layers are grown on it, and each is at most 25% thicker than the one below. It must pass: no folded layers, no inverted cells, and layers missing on no more than 1% of the skin (they shrink to nothing at knife-sharp edges). After the run, the first layer must be thin enough: a y+ value of 1 or less on average, and 2 or less on 95% of the skin. (y+ measures how thin the first layer is compared with the slow air next to the skin.)

**Solver.** SU2 uses the numerical settings of its official ONERA M6 example. Friction runs add the Spalart-Allmaras turbulence model. Only the mesh, speed, angle, air and reference values change between aircraft.

**When a run counts.**

| Run | Lift and drag steady | Density error |
|---|---|---|
| Euler, ONERA and F-8 | Within 0.00001 over 100 steps | Down at least 6 orders of magnitude |
| Euler, C608 | Within 0.00001 over 100 steps | At least 3 orders below its highest value |
| RANS | Within 0.00001 over 500 steps | At least 4 orders below its highest value |

The C608 has its own rule because air bending around a very thin engine nozzle edge keeps a small error alive at a few points. A C608 run is also rejected if the air at the engine's fan is not within 0.05 of Mach 0.40, or if the original (symmetric) aircraft is pushed sideways by more than 1% of its lift. Rejected runs are reported, not deleted.

**Angles of attack.** Each C608 condition uses −2°, 0°, +2° and +4°, measured from NASA's cruise position. No value is estimated outside the tested angles. If an aircraft needs a larger angle, one run is added 2° further. If that is not enough, the condition is marked NO TRIM.

## Stage 0: Install the software and test each part

| | |
|---|---|
| **Optimizing for** | Nothing. Pass or fail |
| **Software** | Docker, SU2, RCAIDE, Python |
| **Inputs** | Downloads and their official fingerprints; SU2's ONERA example; standard friction charts; NASA and MIT engine data |
| **Outputs** | Two sealed program boxes; engine table |
| **Saved in** | `results/benchmark`, `results/first_test`, `results/engine` |

1. Rent the AWS computer and copy the project onto it from GitHub.
2. Run `sh aws/setup.sh`. It downloads each program and stops if any fingerprint does not match.
3. Run `sh aws/run_stage.sh 0`. It compares the friction formula with standard charts and makes the engine table.
4. Run SU2's official ONERA example and the RCAIDE test without changing them.

**Pass rule:** every fingerprint matches; SU2's density error falls by at least 6 orders of magnitude; all 11 RCAIDE checks pass; engine fuel use is within 5% of NASA's two sea-level values and of MIT's table on average.

## Stage 0B: Verify the whole setup on AWS

| | |
|---|---|
| **Optimizing for** | Nothing. Pass or fail |
| **Software** | Gmsh, SU2, `verify_setup.py` |
| **Inputs** | ONERA wing; both C608 versions at Mach 1.40; one friction case |
| **Outputs** | Pass or fail list; memory and time of each run |
| **Saved in** | `results/verification/aws.csv` |

Earlier tests on the personal computer were preliminary and do not count. This stage checks on the real machine that the results make physical sense, **before any real run is done**.

1. Run `sh aws/run_stage.sh 0B`. It makes 8 runs: the ONERA wing, each C608 version at 0° and +2°, each C608 version at +2° with air coming 2° from the side, and one ONERA friction run.
2. Read the pass or fail list.

| Check | Why it must be true | Pass rule |
|---|---|---|
| ONERA lift and drag match the personal computer | The same programs must give the same answer | Within 0.5% |
| Pressures added up by a separate script equal SU2's lift and drag | Catches wrong units and wrong scaling | Lift within 0.005, drag within 0.002 |
| Symmetric shapes are not pushed sideways | Straight air cannot push a symmetric aircraft sideways | 1% of lift or less |
| Lift rises with angle, and drag rises with lift | Basic physics at these angles | Both true |
| Air from the left pushes the aircraft right | Catches reversed directions | True for both versions |
| Air enters the engine's fan at the right speed | NASA's published value | Mach 0.40 ± 0.05 |
| The friction run's layers are thin enough | Otherwise friction is not measured | y+ of 1 or less on average |
| The friction run agrees with Euler plus the formula | Two separate methods should agree | Drag within 10%, lift within 0.03 |
| The control method reproduces NASA's published aircraft | Tests the control script | Within 10% |

3. Use the recorded memory and time to choose how many runs to do at once, and to estimate the cost.

**If anything fails:** stop, find the cause, record it in the change log, and repeat this stage.

## Stage 1: Check the flow solver on a simple wing

| | |
|---|---|
| **Optimizing for** | Nothing. Accuracy against published data |
| **Software** | Gmsh, SU2, `compare_onera.py`, `friction_check.py` |
| **Inputs** | ONERA M6 wing shape; wind-tunnel pressures at 7 positions |
| **Outputs** | Pressure errors; mesh error; friction comparison |
| **Saved in** | `results/validation/onera_m6`, `results/friction_runs` |

1. Set Mach 0.8395 and an angle of attack of 3.06°.
2. Run the Euler case on five meshes: SU2's own official mesh, then this study's coarse, medium, fine and extra-fine meshes.
3. Run one friction (RANS) case.
4. Compare the pressure along the wing with the wind tunnel at all 7 positions.
5. Use this study's three finest meshes to calculate the mesh error with the Grid Convergence Index (Celik et al., 2008). It estimates how far the result is from that of an endlessly fine mesh.

**Pass rule:** average pressure error away from the shock wave of 0.10 or less (Euler) and 0.07 or less (RANS). Mesh error of 2% or less for lift and 5% or less for drag.

**If it fails:** add a finer mesh and repeat before starting Stage 2.

## Stage 2: Check the method on an oblique-wing aircraft

| | |
|---|---|
| **Optimizing for** | Nothing. Accuracy against wind-tunnel data |
| **Software** | Gmsh, SU2, `compare_f8.py`, `friction_check.py` |
| **Inputs** | F-8 model dimensions and airfoils; NASA wind-tunnel points |
| **Outputs** | Differences in lift, drag, pitching and rolling |
| **Saved in** | `results/validation/f8_owra` |

The test aircraft is NASA's F-8 oblique-wing wind-tunnel model, with a wingspan of 1.49 m.

1. Build the model from the NASA report. The report does not fully describe the body, so its shape is approximate.
2. Run these cases on the medium mesh, at the exact angles measured in the tunnel:

| Mach | Sweep | Angles of attack | Runs |
|---|---|---|---|
| 1.40 | 60° | 0.06°, 1.99°, 4.06° | 3 |
| 1.20 | 45° | −0.04°, 2.00°, 3.85° | 3 |
| 0.80 | 30° | −1.92°, 0.11°, 2.33° | 3 |

3. Repeat Mach 1.40 at 1.99° on the coarse and fine meshes (2 runs) and with RANS (1 run).
4. Add friction drag to the Euler runs.
5. Compare with the wind tunnel.

**Pass rule:** lift coefficient within 0.03; lift slope within 5%; drag within 10% at the same lift; pitching slope within 15%; rolling in the correct direction.

**If it fails:** use the three meshes and the RANS run to find the cause. If it is the mesh, use the fine mesh for the C608. If it is friction, add the measured error to the uncertainty in Stage 7. The failure is still reported.

## Stage 3: Choose the oblique wing

| | |
|---|---|
| **Optimizing for** | **Lowest drag at the lift needed for cruise** |
| **Software** | Gmsh, SU2, `friction.py`, `control.py`, `pick_wing.py` |
| **Inputs** | C608 body without its wing; F-8 wing shape; 9 designs |
| **Outputs** | Drag of each design; chosen aspect ratio and pivot |
| **Saved in** | `results/stage3/screening.csv`, `config/winning_wing.json` |

1. Cut the original wing off NASA's C608 file at the sides of the body, 0.52 m from the centerline.
2. Attach the oblique wing below the body. Resize it until its wetted area is 92.4 m².
3. Build 9 designs: aspect ratios 6, 8 and 10, each with the pivot at 50%, 75% and 90% of the center chord, measured from the back edge.
4. Run each design on the coarse mesh at Mach 0.90 with 30° sweep and Mach 1.40 with 60° sweep, at all four angles (72 runs).
5. Run the original C608 at Mach 1.40 on the same mesh, at all four angles (4 runs). This gives the balance point.
6. For each design, add friction drag and the drag of the control surfaces that stop it rolling and pitching (method in Stage 4B).
7. Find the drag at the lift needed for level flight.
8. Choose the design with the lowest drag at Mach 1.40 that can be balanced. If two designs are within 2%, choose the one with less drag at Mach 0.90.

**Engine in every C608 run.** Air flows through the engine. The fan takes air in at Mach 0.40, and the two exhausts use NASA's pressures and temperatures. Forces on the inside walls of the intake and nozzle are not counted as aircraft drag.

## Stage 3B: Test whether the wing belongs below the body

| | |
|---|---|
| **Optimizing for** | Nothing. Tests one question |
| **Software** | Gmsh, SU2, `intake_check.py` |
| **Inputs** | Winning wing, attached above the body |
| **Outputs** | Energy and evenness of the air at the engine |
| **Saved in** | `results/stage3b/intake.csv` |

The engine's intake is on top of the body. The wing is placed below to keep disturbed air away from it.

**Null hypothesis:** wing position makes no meaningful difference to the air entering the engine. **Alternative hypothesis:** a wing above the body disturbs it more.

1. Attach the winning wing above the body at the same distance from the nose. Change nothing else.
2. Run it at +2° at Mach 1.40 (60° sweep) and Mach 0.90 (30° sweep) on the coarse mesh.
3. Run Mach 1.40 once more with RANS, because Euler does not show the slow air behind a wing.
4. At the fan, measure the average total pressure (the energy left in the air) and its unevenness (highest minus lowest, divided by the average).
5. Compare with the matching below-body runs from Stages 3 and 5.

**Decision rule:** reject the null hypothesis if, at Mach 1.40, the above-body wing gives a total pressure at least 1% lower or an unevenness at least 0.02 higher, in both Euler and RANS, and the difference is larger than the mesh error. Otherwise, the report says that no airflow advantage was shown.

## Stage 4: Measure the forces on both aircraft

| | |
|---|---|
| **Optimizing for** | Nothing. Every condition is measured the same way |
| **Software** | Gmsh, SU2 |
| **Inputs** | Original C608; winning oblique design; speeds, heights and angles |
| **Outputs** | Lift, drag, side force and turning effects of every run |
| **Saved in** | `results/runs/<run ID>/summary.json` |

1. Run both aircraft on the medium mesh at −2°, 0°, +2° and +4°:

| Mach | Height | Flight phase | Oblique sweep angles | Original runs | Oblique runs |
|---|---|---|---|---|---|
| 0.40 | 3,000 m | Approach | 0°, 15°, 30° | 4 | 12 |
| 0.50 | 3,000 m | Early climb | 0°, 15°, 30° | 4 | 12 |
| 0.80 | 6,000 m | Climb and descent | 15°, 30°, 45° | 4 | 12 |
| 0.90 | 11,000 m | Subsonic cruise | 30°, 45°, 60° | 4 | 12 |
| 0.95 | 11,000 m | Transonic | 30°, 45°, 60° | 4 | 12 |
| 1.05 | 11,000 m | Transonic | 30°, 45°, 60° | 4 | 12 |
| 1.10 | 11,000 m | Transonic | 30°, 45°, 60° | 4 | 12 |
| 1.20 | 13,700 m | Supersonic climb | 30°, 45°, 60° | 4 | 12 |
| 1.40 | 16,215 m | Supersonic cruise | 30°, 45°, 60° | 4 | 12 |
| **Total** | | | | **36** | **108** |

2. Repeat the original C608 at Mach 1.40 and 0° twice, to check that the same inputs give the same answer (2 runs).
3. Run 12 cases at +2° with air coming 2° from the side: the original at all 9 speeds, and the oblique wing at Mach 0.50 (30° sweep), 0.90 (30°) and 1.40 (60°).

**Runs:** 36 + 108 + 2 + 12 = **158**.

## Stage 4B: Balance and control both aircraft

| | |
|---|---|
| **Optimizing for** | **Smallest movement of the control surfaces that keeps the aircraft balanced** |
| **Software** | `control_design.py`, `control.py`, `aero_tables.py` |
| **Inputs** | Skin pressures from Stage 4; weight; limits from the standards |
| **Outputs** | Surface positions; added drag; control test results; final lift and drag tables |
| **Saved in** | `results/control`, `results/aero` |

**Why this is needed.** An oblique wing has one half in front and one half behind, so its lift also tries to roll, pitch and turn the aircraft. Control surfaces must push back, which costs drag and fuel. On NASA's planned oblique-wing F-8, one degree of elevator would have rolled the uncontrolled aircraft by about 52° (Alag et al., 1986).

Both aircraft use the same balance point, control surfaces, method, settings and limits. Nothing is adjusted for one aircraft only.

**Balance (steady flight):**

1. Add up the pressure on every skin triangle to get the total force and the rolling, pitching and yawing effects.
2. Set the balance point where the original C608 needs no control movement at Mach 1.40 cruise. NASA does not publish this point.
3. Find the smallest movement of five surfaces (two tail halves, two ailerons and the rudder) that stops all turning.
4. Add friction drag and the drag of these movements to the Euler drag. Friction drag comes from the skin area, speed and height, using a flat-plate formula (Prandtl-Schlichting with Eckert's correction).
5. Draw a smooth curve through the four tested angles for lift and for drag, and save the tables.

**Automatic control:**

6. Write the aircraft's motion as equations in eight quantities: speed, angle of attack, sideslip, bank, pitch, and three turning rates.
7. Design the controller with a **linear-quadratic regulator (LQR) with integral action**. It reads all eight quantities and moves all five surfaces together, to hold the chosen bank and pitch and keep sideslip at zero. NASA used the same family of methods for the oblique-wing F-8, because an oblique wing mixes pitching and rolling.
8. Use control settings that were chosen on NASA's published F-8 numbers and then frozen.
9. Design one controller at each of three conditions: Mach 0.50 (30° sweep), 0.90 (30°) and 1.40 (60°).
10. Test each one with the full equations of motion, with surfaces limited to 20° and 60° per second.

**What is measured, and why:**

| Measurement | Why it matters | Pass rule | Source of the rule |
|---|---|---|---|
| Surface movement needed for balance | If balance uses too much, little is left for control | 50% of the limit or less | This study (proposed) |
| Drag added by balance | It costs fuel | Reported, and added to the drag | |
| Static margin | Shows whether the aircraft steadies itself in pitch | Reported | |
| Pitch damping ratio | Shows whether pitching motions die out | 0.30 to 2.00 | MIL-F-8785C, Level 1, cruise |
| Side-to-side (Dutch roll) damping, damping × frequency, and frequency | Shows whether swaying motions die out | At least 0.08, 0.15 and 0.4 rad/s | MIL-F-8785C, Level 1, cruise |
| Roll response time | Shows how quickly the aircraft answers a bank command | 1.4 s or less | MIL-F-8785C, Level 1, cruise |
| Gain margin | How much stronger or weaker the aircraft's response can be than expected before it becomes unstable | 6 dB (a factor of 2) or more | SAE AS94900 |
| Phase margin | How much delay the system can take before it becomes unstable | 45° or more | SAE AS94900 |
| The same margins with every estimate wrong by up to 20% (100 random cases) | The aircraft model is not exact | Half the margins: 3 dB and 22.5° | SAE AS94900 |
| Cross-coupling | The special problem of an oblique wing: pitching makes it bank | 10% of the command or less | This study (proposed) |

"Level 1" is the best rating, which means the aircraft is clearly good enough for its task. MIL-F-8785C is the United States military standard for how aircraft should handle, and AS94900 is the industry standard for flight control systems. These are the usual standards for piloted aircraft. Passing them here does not mean either aircraft is certified or safe to fly.

**Check of the method:** the scripts must reproduce NASA's published response of the uncontrolled F-8 to within 10%, and must pass the gain, phase and cross-coupling rules on that aircraft.

**If an aircraft fails a rule:** report it. If settings must change, change them for both aircraft and repeat every case.

## Stage 5: Measure the error in Stage 4

| | |
|---|---|
| **Optimizing for** | Nothing. Size of the error |
| **Software** | Gmsh, SU2, `mesh_check.py`, `friction_check.py` |
| **Inputs** | Both aircraft at +2°, Mach 0.90 and 1.40, on all meshes |
| **Outputs** | Mesh error; friction formula error |
| **Saved in** | `results/stage5`, `results/friction_runs` |

1. Run both aircraft at +2° on the fine mesh at Mach 0.90 and 1.40 (4 runs). The oblique wing uses 30° and 60° sweep.
2. Run the original C608 at Mach 0.90 on the coarse mesh (1 run). The other coarse and medium runs already exist.
3. Calculate the error of the medium mesh with the Grid Convergence Index.
4. Run the same four conditions with RANS.
5. Compare Euler plus friction formula with RANS.

**Do one condition first.** Before paying for Stages 3 and 4, run the original C608 at Mach 1.40 on all three meshes and with RANS. If it fails, the mesh can be changed before most of the money is spent.

**Pass rule:** medium-mesh error of 2% or less for lift and 5% or less for drag; Euler plus friction within 10% of RANS drag; both methods agree on which aircraft has less drag; and the error is smaller than the difference between the aircraft.

**If it fails:** repeat Stage 4 on the fine mesh, or correct the friction drag with the RANS results. If friction runs on the C608 cannot finish, use the ONERA and F-8 friction runs to set the friction error, and report that the C608 itself was not checked.

## Stage 6: Calculate the fuel burned

| | |
|---|---|
| **Optimizing for** | **Lowest fuel flow at each speed, by choosing the sweep angle** |
| **Software** | `engine_table.py`, RCAIDE, `check_mission.py` |
| **Inputs** | Lift and drag tables from Stage 4B; engine table; weight; flight path |
| **Outputs** | Fuel burned, flight time, and a full flight record for each aircraft |
| **Saved in** | `results/mission/missions.csv` |

1. Use one engine for both aircraft: NASA's concept engine for a 55-tonne supersonic aircraft (Berton et al., 2020), designed for Mach 1.4 without an afterburner.
2. Scale the engine once, so that the original C608 cruises at Mach 1.40 with 85% of full thrust.
3. For the oblique wing, use the tested sweep angle with the lowest fuel flow at each speed.
4. Fly both aircraft 800 statute miles (1,287 km) along the same path: climb from 3,000 m at Mach 0.50, cruise at Mach 1.40 and 16,215 m, then descend to 3,000 m at Mach 0.50.
5. Record the fuel burned and the flight time.
6. Check each flight without RCAIDE.

**Pass rule for the check:** thrust and fuel flow within 2% of the engine script; fuel within 0.5% of the weight lost.

**Limits:** an aircraft that cannot reach a speed without an afterburner flies at its fastest possible speed and is marked **SPEED LIMITED**. A flight that needs more than 3,946 kg (8,700 lb) of fuel is marked **OVER FUEL CAPACITY**.

## Stage 7: Calculate the uncertainty and the conclusion

| | |
|---|---|
| **Optimizing for** | Nothing. Confidence in the result |
| **Software** | RCAIDE, `uncertainty.py` |
| **Inputs** | Everything in Stage 6; the errors measured in Stages 1, 2, 4 and 5 |
| **Outputs** | Average saving, 95% interval, conclusion |
| **Saved in** | `results/mission/conclusion.json` |

1. Write the errors measured in the earlier stages into `config/mission.json`.
2. Fly 2,000 pairs of missions. In each pair, change the inputs randomly within their errors. Engine and weight errors are the same for both aircraft, because they share them.
3. Calculate the average difference in fuel and its 95% interval.
4. Repeat the oblique mission with pivot weights of 0, 125, 375 and 500 kg, to show how much the 250 kg assumption matters.

| 95% interval | Conclusion |
|---|---|
| All of it shows a saving | **Measurable saving.** Its size is reported. The goal is met if the aircraft also held Mach 1.40 and passed Stage 4B |
| It includes zero | No clear difference |
| All of it shows more fuel burned | The oblique wing burns more fuel |

## What is saved for every run

| File | Contents | On GitHub? |
|---|---|---|
| `run.cfg` | The exact SU2 settings | Yes |
| `history.csv` | Lift, drag and error at every step | Yes |
| `summary.json` | Final numbers, whether the run counts, time, memory, and fingerprints of the mesh and settings | Yes |
| `meshes/<name>.json` | Size and quality checks of the mesh | Yes |
| `meshes/<name>.su2`, `surface_flow.csv`, `surface_flow.vtk`, `restart_flow.dat` | The mesh, skin pressures, skin friction and full flow | No, too large. Copied from AWS to the personal computer |

**Change log.** Every change is recorded on GitHub with its date and time. `docs/14_Change_Log.md` lists what changed, why, and which results it affects, including mistakes. To find where an error came from, compare its time with the time of each run.

## Safety and fairness

- All work is done on computers. There is no physical hazard.
- Downloads come only from official sources and are checked against their fingerprints.
- Pass rules are written before each stage is run. Any later change is dated and explained.
- Failed, rejected and speed-limited runs are reported, not deleted.
- Both aircraft always use the same rules and settings.

## Limitations

- The wing uses an existing NASA shape. It was not designed for this body, so the result does not show the best an oblique wing could do.
- The result is not strictly a lower limit on the possible saving, because simulation errors can go either way.
- Sonic boom is not measured. The C608 was shaped to be quiet, and a new wing changes its boom.
- Pivot strength and wing bending are not tested.
- Control is tested by calculation. The effects of moving surfaces and turning are estimated from runs of the fixed shape, and the balance point is not a published value.
- The starting weight is the builder's design limit for the X-59, not a measured weight of the C608.
- Both aircraft use a concept engine, not the real one. Between Mach 0.5 and 1.4 there is no published data to check its table.
- NASA gives exhaust settings only for Mach 1.40. Other speeds use the same ratios to the oncoming air.
- The friction formula assumes smooth skin and fully turbulent air. On the C608, friction layers must be squeezed where walls are close together, so friction there is less certain.
- The F-8 body shape is approximate, and its wing is above the body, not below.
- Nothing is tested above Mach 1.40.

## References

Alag, G. S., Kempel, R. W., Pahle, J. W., Bresina, J. J., & Bartoli, F. (1986). *Model-following control for an oblique-wing aircraft* (NASA TM-88269). https://ntrs.nasa.gov/citations/19860020395

Berton, J. J., Huff, D. L., Geiselhart, K. A., & Seidel, J. A. (2020). *Supersonic technology concept aeroplanes for environmental studies* (AIAA 2020-0263). https://ntrs.nasa.gov/citations/20200000513

Celik, I. B., Ghia, U., Roache, P. J., Freitas, C. J., Coleman, H., & Raad, P. E. (2008). Procedure for estimation and reporting of uncertainty due to discretization in CFD applications. *Journal of Fluids Engineering, 130*(7), 078001. https://doi.org/10.1115/1.2960953

Clarke, M. A., Guidotti, M., Shekar, S. S., Molloy, A., Boggan, C., & Guerrero, Y. N. (2026). RCAIDE: A multidisciplinary analysis toolbox for aircraft design and flight simulation. *Aerospace Science and Technology, 177*, 112328. https://doi.org/10.1016/j.ast.2026.112328

Economon, T. D., Palacios, F., Copeland, S. R., Lukaczyk, T. W., & Alonso, J. J. (2016). SU2: An open-source suite for multiphysics simulation and design. *AIAA Journal, 54*(3), 828–846. https://doi.org/10.2514/1.J053813

Geuzaine, C., & Remacle, J.-F. (2009). Gmsh: A 3-D finite element mesh generator with built-in pre- and post-processing facilities. *International Journal for Numerical Methods in Engineering, 79*(11), 1309–1331. https://doi.org/10.1002/nme.2579

Jones, R. T., & Nisbet, J. W. (1974, January). Transonic transport wings: Oblique or swept? *Astronautics and Aeronautics, 12*. https://ntrs.nasa.gov/citations/19740034298

Kennelly, R. A., Jr., Carmichael, R. L., Smith, S. C., Strong, J. M., & Kroo, I. M. (1999). *Experimental aerodynamic characteristics of an oblique wing for the F-8 OWRA* (NASA/TM-1999-209579). https://ntrs.nasa.gov/citations/20050243387

Lockheed Martin. (n.d.). *X-59 product card*. https://www.lockheedmartin.com/x59

McBride, B. J., Zehe, M. J., & Gordon, S. (2002). *NASA Glenn coefficients for calculating thermodynamic properties of individual species* (NASA/TP-2002-211556). National Aeronautics and Space Administration.

MIT Laboratory for Aviation and the Environment. (2025). *pyNA: Python noise assessment* (Commit 7afcfd4) [Computer software and data]. GitHub. https://github.com/MIT-LAE/pyna

Peahl, D. L., Kolkailah, F., & Sandlin, D. R. (1986). *A survey of handling qualities criteria and their applications to high performance aircraft* (NASA grant NCC2-338). https://ntrs.nasa.gov/citations/19860021266

SAE International. *AS94900: Aerospace – Flight control systems – Design, installation and test of piloted military aircraft, general specification for*.

Schmitt, V., & Charpin, F. (1979). Pressure distributions on the ONERA-M6-wing at transonic Mach numbers. In *Experimental data base for computer program assessment* (AGARD AR-138).

U.S. Department of Defense. (1980). *MIL-F-8785C: Flying qualities of piloted airplanes*.
