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
| `get_files.py` | Downloads the data files and checks their fingerprints |
| `su2_example.py` | Runs SU2's own example |
| `verify_setup.py` | Writes the Stage 0B pass or fail list |
| `compare_onera.py`, `compare_f8.py` | Compare simulations with wind-tunnel data |
| `pick_wing.py` | Chooses the wing design |
| `intake_check.py` | Measures the air entering the engine |
| `control_design.py`, `control.py` | Automatic control method, balance and control tests |
| `friction.py`, `aero_tables.py` | Friction drag, and the final lift and drag tables |
| `mesh_check.py`, `friction_check.py` | Error from the mesh, and error from the friction formula |
| `engine_table.py` | Engine thrust and fuel flow table |
| `mission/fly.py`, `check_mission.py` | Fly the mission, then check it without RCAIDE |
| `repeat_check.py` | Compares the repeated runs |
| `measured_errors.py` | Turns the measured errors into the uncertainty numbers |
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

**Cell sizes on the skin (medium mesh).** Coarse sizes are 1.4 times larger, and fine sizes are 1.4 times smaller.

| Shape | On the skin | Smallest allowed | Cells around a full circle where the skin bends | Growth away from the skin | Distance to the outer edge of the air |
|---|---|---|---|---|---|
| F-8 model | 6.4 mm | 0.75 mm | 21 | 12.8% of the distance | 20 body lengths |
| C608, both versions | 80 mm | 8 mm | 25 | 9.5% of the distance | 20 body lengths (572 m) |

The C608 also has 14 mm cells at its narrow bypass slot and 25 mm cells at its nozzle edge.

**Solver settings.** SU2 uses the numerical settings of its official ONERA M6 example. Only the mesh, speed, angle, air, reference values and step size change between aircraft.

| Setting | Euler runs | RANS runs |
|---|---|---|
| Equations | Air without friction | Air with friction, Spalart-Allmaras turbulence model, Sutherland viscosity |
| Aircraft skin | Air slides along it | Air sticks to it. No heat passes through |
| Flow method | JST, sensor values 0.5 and 0.02 | The same |
| Gradients | Weighted least squares | The same |
| Time steps | Implicit. CFL starts at 25 (C608: 10, limited to 50) and adjusts itself | Implicit. CFL starts at 5, limited to 100, and adjusts itself |
| Linear solver | FGMRES with ILU, 10 steps, error 0.000001 | The same |
| Multigrid | 3 levels, W cycle | Off |
| Most steps allowed | 3,000 | 20,000 |
| Side of the half wing (ONERA only) | Mirror surface | None. The whole wing is used |

**Reference values.** Coefficients of both C608 versions use NASA's reference area (74.32 m²) and body length (27.432 m). These are only scaling numbers, and they are not the size of the wing. Turning effects are measured about the nose, then moved to the balance point.

**Air and engine values for every C608 condition.** The air comes from the 1976 U.S. Standard Atmosphere. The engine values come from NASA's C608 notes at Mach 1.40. At other speeds, the same ratios to the oncoming air are used.

| Mach | Height | Air temperature | Air pressure | Speed | Pressure at the fan | Main exhaust: total pressure, total temperature | Bypass exhaust: total pressure, total temperature |
|---|---|---|---|---|---|---|---|
| 0.40 | 3,000 m | 268.66 K | 70,121 Pa | 131.4 m/s | 70,121 Pa | 246,031 Pa, 1,394.2 K | 59,048 Pa, 398.4 K |
| 0.50 | 3,000 m | 268.66 K | 70,121 Pa | 164.3 m/s | 74,496 Pa | 261,381 Pa, 1,418.6 K | 62,731 Pa, 405.3 K |
| 0.80 | 6,000 m | 249.19 K | 47,218 Pa | 253.2 m/s | 64,462 Pa | 226,177 Pa, 1,413.5 K | 54,283 Pa, 403.9 K |
| 0.90 | 11,000 m | 216.77 K | 22,700 Pa | 265.6 m/s | 34,385 Pa | 120,645 Pa, 1,266.7 K | 28,955 Pa, 361.9 K |
| 0.95 | 11,000 m | 216.77 K | 22,700 Pa | 280.4 m/s | 36,339 Pa | 127,502 Pa, 1,286.9 K | 30,601 Pa, 367.7 K |
| 1.05 | 11,000 m | 216.77 K | 22,700 Pa | 309.9 m/s | 40,829 Pa | 143,275 Pa, 1,330.5 K | 34,386 Pa, 380.1 K |
| 1.10 | 11,000 m | 216.77 K | 22,700 Pa | 324.7 m/s | 43,362 Pa | 152,305 Pa, 1,353.9 K | 36,553 Pa, 386.8 K |
| 1.20 | 13,700 m | 216.65 K | 14,854 Pa | 354.1 m/s | 32,028 Pa | 113,189 Pa, 1,403.2 K | 27,165 Pa, 400.9 K |
| 1.40 | 16,215 m | 216.65 K | 10,009 Pa | 413.1 m/s | 27,335 Pa | 100,094 Pa, 1,516.6 K | 24,023 Pa, 433.3 K |

**How each run is done.** The scripts repeat these steps for every row of the run list:

1. Read the aircraft, speed, sweep and angles from the run list.
2. Build the shape in Gmsh, make the mesh, and check it. If a check fails, the run is not started.
3. Fill in the SU2 settings file from the tables above.
4. Run SU2 until lift and drag are steady.
5. Check whether the run counts.
6. Save the settings, the history of every step, and a summary with the file fingerprints.

**When a run counts.**

| Run | Lift and drag steady | Density error |
|---|---|---|
| Euler, ONERA and F-8 | Within 0.00001 over 100 steps | Down at least 6 orders of magnitude |
| Euler, C608 | Within 0.00001 over 100 steps | At least 3 orders below its highest value |
| RANS | Within 0.00001 over 500 steps | At least 4 orders below its highest value |

The C608 has its own rule because air bending around a very thin engine nozzle edge keeps a small error alive at a few points. A C608 run is also rejected if the air at the engine's fan is not within 0.05 of Mach 0.40, or if the original (symmetric) aircraft is pushed sideways by more than 1% of its lift. Rejected runs are reported, not deleted.

**Angles of attack.** Each C608 condition uses −2°, 0°, +2° and +4°, measured from NASA's cruise position. No value is estimated outside the tested angles. If an aircraft needs a larger angle, one run is added by hand 2° further (add the angle to `config/experiment.json` and run `python scripts/experiment_matrix.py`). If that is not enough, the condition is marked NO TRIM. A condition that needs more than the full control movement is marked CANNOT BALANCE.

## Stage 0: Install the software and test each part

| | |
|---|---|
| **Optimizing for** | Nothing. Pass or fail |
| **Software** | Docker, SU2, RCAIDE, Python |
| **Inputs** | Downloads and their official fingerprints; SU2's ONERA example; standard friction charts; NASA and MIT engine data |
| **Outputs** | Two sealed program boxes; engine table |
| **Saved in** | `results/benchmark`, `results/first_test`, `results/engine` |

1. Open an AWS account approved by a parent or teacher. Set a spending alert under *Billing*, then *Budgets*.
2. Start one machine: family `c7i` or `c7a` (Intel or AMD), 64 virtual processors, 128 GB of memory, a 200 GB disk, and Amazon Linux 2023.
3. Connect to the machine and install Docker and Git:
   `sudo dnf install -y docker git && sudo systemctl start docker && sudo usermod -aG docker $USER`
4. Log out and back in. Start `tmux`, so that work continues if the connection drops.
5. Copy the project and write down its version number:
   `git clone https://github.com/markcwbox-creator/School-Project.git && cd School-Project && git rev-parse HEAD`
6. Run `sh aws/setup.sh`. It downloads every program and data file, stops if any fingerprint does not match, builds the two program boxes, and removes the wing from NASA's shape file. Continue only if it prints `READY`.
7. Run `sh aws/run_stage.sh 0`. It does four things:
   a) compares the friction formula with standard charts;
   b) calculates the engine table, with 1,820 combinations of height, speed and power;
   c) runs SU2's official ONERA example with its own mesh and settings;
   d) runs RCAIDE's official Concorde example and 11 checks of the mission method.
8. Open `results/engine/engine_checks.csv` and `results/first_test/summary.csv` and record each result.

**Pass rule:** every fingerprint matches; SU2's density error falls by at least 6 orders of magnitude; all 11 RCAIDE checks pass; engine fuel use is within 5% of NASA's two sea-level values and of MIT's table on average. Engine thrust is compared with a limit of 10%. A thrust failure at takeoff speeds is reported but does not stop the study, because takeoff is not flown.

## Stage 0B: Verify the whole setup on AWS

| | |
|---|---|
| **Optimizing for** | Nothing. Pass or fail |
| **Software** | Gmsh, SU2, `verify_setup.py` |
| **Inputs** | ONERA wing; both C608 versions at Mach 1.40; one friction case |
| **Outputs** | Pass or fail list; memory and time of each run |
| **Saved in** | `results/verification/aws.csv` |

Earlier tests on the personal computer were preliminary and do not count. This stage checks on the real machine that the results make physical sense, **before any real run is done**.

1. Run `sh aws/run_stage.sh 0B`. Runs left over from another computer are never reused. It makes 8 runs: the ONERA wing, each C608 version at 0° and +2°, each C608 version at +2° with air coming 2° from the side, and one ONERA friction run.
2. Read the pass or fail list. The last line must be `SETUP VERIFIED`.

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
   `sh aws/run_stage.sh 1` does steps 2 to 6.
4. Cut the simulated wing at the 7 measured positions. At every measured point, subtract the wind-tunnel pressure from the simulated pressure. Points within 8% of the chord of the shock wave are listed separately, because a tiny shift of the shock makes a large difference there.
5. Use this study's three finest meshes to calculate the mesh error with the Grid Convergence Index (Celik et al., 2008). It estimates how far the result is from that of an endlessly fine mesh.
6. Compare the friction run with Euler plus the friction formula, and check its y+.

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
4. Add friction drag to the Euler runs. Do not add it to the RANS run, which already contains friction.
5. Compare lift at the same angle, drag at the same lift, and the slopes of lift and pitching, with the wind tunnel. `sh aws/run_stage.sh 2` does steps 1 to 5.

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
   The small cabin-air intake is treated as closed on both aircraft.
2. Take the wing outline and airfoils of NASA's F-8 oblique wing. Attach the wing below the body with a vertical pivot 20.68 m from the nose, which is the center of the original wing's area. Leave a gap of 5% of the center chord. The right half points forward when the wing is swept. Resize the wing until its wetted area is 92.4 m².
3. Build 9 designs: aspect ratios 6, 8 and 10, each with the pivot at 50%, 75% and 90% of the center chord, measured from the back edge.
4. Run each design on the coarse mesh at Mach 0.90 with 30° sweep and Mach 1.40 with 60° sweep, at all four angles (72 runs).
5. Run the original C608 at Mach 1.40 on the same mesh, at all four angles (4 runs). This gives the balance point.
6. For each design, add friction drag and the drag of the control surfaces that stop it rolling and pitching (method in Stage 4B).
7. Calculate the lift coefficient needed for level flight:
   lift coefficient = weight ÷ (0.7 × air pressure × Mach² × 74.32 m²).
   For the original at Mach 1.40 and 11,340 kg, this is 0.109. The oblique wing is 250 kg heavier, so it needs 0.111.
8. Draw a smooth curve through the four angles and read the drag at that lift.
9. Remove every design that needs an untested angle, or more than the full control movement (20°) to balance at that lift. `sh aws/run_stage.sh 3` does steps 4 to 10.
10. Choose the remaining design with the lowest drag at Mach 1.40. If two designs are within 2%, choose the one with less drag at Mach 0.90.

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
5. Compare with the matching below-body runs from Stages 3, 4 and 5. Use the difference between the coarse and medium below-body runs as the mesh error.
6. Run `sh aws/run_stage.sh 3B` now. The decision is printed after Stage 5, when the last below-body run exists, and saved in `results/stage3b/decision.txt`.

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

   The Mach 0.40 runs describe the approach to landing. They are reported, but the fuel calculation does not use them, because the flight starts and ends at Mach 0.50.
4. Run `sh aws/run_stage.sh 4`. It does the flow runs, then all of Stage 4B.
5. Read the list of runs that did not count. Report each one. If a condition has lost one of its four angles, find the cause before using it.

**Runs:** 36 + 108 + 2 + 12 = **158**.

**Pass rule:** the two repeat runs give lift and drag within 0.1% of the first (`results/stage4/repeat_check.csv`).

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
5. Draw a smooth curve (cubic spline) through the four tested angles for lift and for drag. Save 25 points of each curve, without going past the tested angles.
6. At each speed, choose the oblique wing's sweep: the tested angle with the least total drag at the lift needed for level flight, as long as the aircraft can be balanced there.

**Automatic control:**

7. Write the aircraft's motion as equations in eight quantities: speed, angle of attack, sideslip, bank, pitch, and three turning rates.
8. Design the controller with a **linear-quadratic regulator (LQR) with integral action**. It reads all eight quantities and moves all five surfaces together, to hold the chosen bank and pitch and keep sideslip at zero. NASA used the same family of methods for the oblique-wing F-8, because an oblique wing mixes pitching and rolling.
9. Use control settings that were chosen on NASA's published F-8 numbers and then frozen.
10. Design one controller at each of three conditions: Mach 0.50 (30° sweep), 0.90 (30°) and 1.40 (60°).
11. Test each one against the table below. Then solve the full equations of motion for 15 seconds, with surfaces limited to 20° of movement and 60° per second, and a computer delay of 0.02 seconds. Command a 20° bank, then a 2° pitch change.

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
| Full motion: 20° bank command and 2° pitch command | Shows that the controller still works when surfaces have limits | Reached within 10% after 15 s, without any surface reaching its limit | This study (proposed) |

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
3. Calculate the error of the medium mesh with the Grid Convergence Index. If lift or drag goes up and then down as the mesh gets finer, use the largest difference between the three meshes instead, and report that this happened.
4. Run the same four conditions with RANS.
5. Compare Euler plus friction formula with RANS.

**Do one condition first.** Before paying for Stages 3 and 4, run the original C608 at Mach 1.40 on all three meshes and with RANS. If it fails, the mesh can be changed before most of the money is spent. The command is:

`sh aws/box.sh python scripts/run_case.py "3_Baseline_M1.40_A+2_coarse" "4_Baseline_M1.40_A+2_medium" "5_Baseline_M1.40_A+2_fine" "5_Baseline_M1.40_A+2_rans"`

These four runs are part of the 264 and are not repeated later. Run `sh aws/run_stage.sh 5` after Stage 4 for the rest.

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
3. For the oblique wing, use the sweep chosen at each speed in Stage 4B. Both choices use the same engine at the same speed and height, so the least drag also gives the lowest fuel flow.
4. Fly both aircraft 800 statute miles (1,287 km) along the same path:

| Leg | Start | End | Climb or descent rate |
|---|---|---|---|
| Climb 1 | 3,000 m, Mach 0.50 | 6,000 m, Mach 0.80 | 12 m/s |
| Climb 2 | 6,000 m, Mach 0.80 | 11,000 m, Mach 0.90 | 8 m/s |
| Climb 3 | 11,000 m, Mach 0.90 | 13,700 m, Mach 1.20 | 8 m/s |
| Climb 4 | 13,700 m, Mach 1.20 | 16,215 m, Mach 1.40 | 8 m/s |
| Cruise | 16,215 m, Mach 1.40 | Same | Level. Its length is adjusted until the whole flight is 800 miles |
| Descent 1 | 16,215 m, Mach 1.40 | 13,700 m, Mach 1.20 | 8 m/s |
| Descent 2 | 13,700 m, Mach 1.20 | 11,000 m, Mach 0.90 | 8 m/s |
| Descent 3 | 11,000 m, Mach 0.90 | 6,000 m, Mach 0.80 | 8 m/s |
| Descent 4 | 6,000 m, Mach 0.80 | 3,000 m, Mach 0.50 | 8 m/s |

5. At every point of the flight, RCAIDE finds the angle of attack and engine power that balance lift with weight and thrust with drag. It adds up the fuel and makes the aircraft lighter as fuel burns.
6. If the engine is not strong enough, repeat the flight with cruise at Mach 1.35, then 1.30, and so on down to 0.90. Keep the first one that works.
7. Repeat the oblique flight with pivot weights of 0, 125, 375 and 500 kg, to show how much the 250 kg assumption matters.
8. Record the fuel burned and the flight time. `sh aws/run_stage.sh 6` does steps 1 to 9.
9. Check each flight without RCAIDE: add up the fuel flow separately, and calculate the engine's thrust and fuel flow directly.

**Pass rule for the check:** thrust and fuel flow within 2% of the engine script; fuel within 0.5% of the weight lost.

**Limits:** an aircraft that cannot reach a speed without an afterburner flies at its fastest possible speed and is marked **SPEED LIMITED**. A flight that needs more than 3,946 kg (8,700 lb) of fuel is marked **OVER FUEL CAPACITY**. A flight is rejected if RCAIDE cannot solve it, if it needs an untested angle, if it needs less power than the engine table covers, or if thrust, drag and height do not add up within 2%.

## Stage 7: Calculate the uncertainty and the conclusion

| | |
|---|---|
| **Optimizing for** | Nothing. Confidence in the result |
| **Software** | RCAIDE, `uncertainty.py` |
| **Inputs** | Everything in Stage 6; the errors measured in Stages 1, 2, 4 and 5 |
| **Outputs** | Average saving, 95% interval, conclusion |
| **Saved in** | `results/mission/conclusion.json` |

1. Turn the errors measured in earlier stages into one number each, with rules fixed in advance (`measured_errors.py`). Each number is one standard deviation:

| Error | Same for both aircraft? | How it is found |
|---|---|---|
| Drag, separate | No | Largest Stage 5 mesh error in drag ÷ 2, combined with half of the difference between the two aircraft's friction errors |
| Lift, separate | No | Largest Stage 5 mesh error in lift ÷ 2 |
| Drag, shared | Yes | Typical F-8 drag difference from the wind tunnel, combined with the average friction error |
| Lift, shared | Yes | Typical F-8 lift slope error |
| Fuel flow | Yes | 3% (assumed) |
| Weight | Yes | 2% (assumed) |

   "Typical" means root-mean-square. "Combined" means the square root of the sum of the squares. Mesh errors are divided by 2 because the Grid Convergence Index is treated as a 95% range, which is two standard deviations.
2. Fly 2,000 pairs of missions. In each pair, draw each error at random from a normal distribution. Shared errors get the same value for both aircraft. The starting number of the random generator is fixed (20261218), so the same flights can be repeated exactly.
3. For each pair, calculate: difference = (oblique fuel − original fuel) ÷ original fuel × 100%. A negative number is a saving.
4. Calculate the average difference. The 95% interval runs from the 2.5th to the 97.5th percentile.
5. If more than 5% of the pairs did not fly normally, give no conclusion and find the cause. `sh aws/run_stage.sh 7` does steps 1 to 5.

| 95% interval | Conclusion |
|---|---|
| All of it shows a saving | **Measurable saving.** Its size is reported. The goal is met if the aircraft also held Mach 1.40 and passed Stage 4B |
| It includes zero | No clear difference |
| All of it shows more fuel burned | The oblique wing burns more fuel |
| Any of these, but the aircraft cruised at different speeds in more than 5% of the pairs | The result is reported as **not a like-for-like comparison**, with both speeds and both flight times. The goal is not met |

## Finishing

1. Copy the whole project folder from AWS to the personal computer.
2. Terminate the AWS machine, and check in the console that nothing is still running.
3. Add a line to `docs/change_notes.csv` with the date and the project version used, then upload the results to GitHub.

**Tables and graphs to report:**

| What | From |
|---|---|
| Pass or fail list of the setup check | Stage 0B |
| Pressure along the ONERA wing, simulation and wind tunnel; mesh error | Stage 1 |
| F-8 lift and drag, simulation and wind tunnel | Stage 2 |
| Drag of the 9 wing designs, and the chosen one | Stage 3 |
| Air entering the engine with the wing above and below | Stage 3B |
| Lift against drag for both aircraft at each speed | Stage 4 |
| Control surface positions and control test results for both aircraft | Stage 4B |
| Mesh error and friction error | Stage 5 |
| Fuel burned and flight time of both aircraft; fuel against pivot weight | Stage 6 |
| Spread of the 2,000 differences, with the 95% interval | Stage 7 |
| Every run that failed or was rejected, with the reason | All |

## Time and money

The 257 Euler runs need about 190 to 450 hours of work for 8 processor threads, measured on the personal computer. With 8 runs at a time on a 64-processor machine, that is about 1 to 2.5 days. Fine-mesh runs go 3 or 4 at a time and RANS runs one at a time, because they need much more memory (about 28 GB and possibly up to 100 GB each). The 7 RANS runs have never been timed to the end. Stage 0B measures both on AWS before the main cost begins. The hourly price must be read from AWS on the day.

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
