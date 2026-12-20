# Procedure

Highlighted values are not decided yet. The code in brackets, such as (D2), matches the decision list.

## Summary of stages

| Stage | What it does | Optimizing for | Software | Flow runs |
|---|---|---|---|---|
| 0 | Install and test the software | Nothing (pass or fail) | Docker, SU2, RCAIDE, Python | 1 example |
| 0B | Verify the setup on AWS | Nothing (pass or fail) | Gmsh, SU2 | 8 checks |
| 1 | Validate on the ONERA M6 wing | Accuracy | Gmsh, SU2 | 6 |
| 2 | Validate on the F-8 oblique-wing aircraft | Accuracy | Gmsh, SU2 | 12 |
| 3 | Shape and choose the oblique wing | Lowest drag at cruise lift | Gmsh, SU2, Python | 220 |
| 3B | Test the wing above the body | Nothing (one comparison) | Gmsh, SU2, Python | 3 |
| 4 | Main test of both aircraft | Nothing (equal treatment) | Gmsh, SU2 | 158 |
| 4B | Balance and control | Smallest control movement | Python | 0 |
| 5 | High-resolution spot checks | Smallest known error | Gmsh, SU2 | 9 |
| 6 | Turn drag into fuel burned | Lowest drag sweep at each speed | RCAIDE, Python | 0 |
| 7 | Uncertainty | Confidence in the fuel difference | RCAIDE, Python | 0 |
| **Total** | | | | **408** (401 Euler, 7 RANS) |

## Order of work and stop points

1. **Part A, prove the setup predicts real measurements (Stages 0, 0B, 1 and 2).** 27 runs: 18 from the run matrix and 9 setup checks. About 5% of the Euler work. No experiment run starts yet.
2. **Stop point.** Before each stage, `gate.py` reads the saved checks. If one needed check failed or is missing, the next stage does not start.
3. **Part B, the experiment (Stages 3 to 7).** Starts only when every Part A check has passed.
4. Inside Stages 1 and 2, runs go from the cheapest mesh to the most expensive. The stage stops at the first level with a run that cannot be used.
5. After Stage 3, read the results before starting Stage 4, which is about 60% of the Euler work and tests every speed up to Mach 1.40.
6. Going past a failed check needs a written reason: `OVERRIDE="reason" sh aws/run_stage.sh 3`. The reason is saved in `results/gate_overrides.csv` and reported.
7. If a check fails, find the cause before paying for more runs:

| What failed | Look at first | Fix |
|---|---|---|
| SU2's own example | Installation | Repeat Stage 0 |
| A run does not count | `history.csv`: did lift and drag settle? | Check the mesh report, then the solver settings |
| Pressures on the ONERA wing | Do finer meshes get closer to the tunnel? | If yes, use a finer mesh. If no, check the settings |
| F-8 lift | Angle of attack, reference area, mesh | Correct the setup |
| F-8 drag only | RANS run, against Euler plus friction | Correct the friction estimate |
| Balance or side force | Left-right symmetry of the mesh | Rebuild the mesh |

# Part A: Setup and Setup Validation

## Stage 0: Install and test the software

- **Optimizing for:** nothing. Pass or fail
- **Software:** Docker, SU2 8.6.0, RCAIDE-LEADS 2.5.1, Gmsh 4.15.2, Python 3.13, NumPy, SciPy, pandas, Matplotlib, Pillow, Git

1. Rent one AWS machine: type `c7i` or `c7a`, 64 virtual processors, 128 GB of memory, 200 GB disk, Amazon Linux 2023.
2. Install Docker and Git:
   - `sudo dnf install -y docker git tmux && sudo systemctl start docker && sudo usermod -aG docker $USER`
   - Log out and back in. Type `tmux`, so that work continues if the connection drops.
3. Download the project:
   - `git clone https://github.com/markcwbox-creator/School-Project.git && cd School-Project`
   - Record the version with `git rev-parse HEAD`.
4. Run `sh aws/setup.sh`.
   - **Goes in:** the list of official downloads and their SHA-256 fingerprints.
   - **Comes out:** a record of the exact versions (`results/versions.txt`), one sealed Docker box for SU2 and Gmsh, one for RCAIDE, and the C608 body with its wing removed.
   - **Pass:** every fingerprint matches, and the last line is `READY`.
5. Run `sh aws/run_stage.sh 0`.
   - **SU2:** runs its own ONERA M6 example, unchanged. **Pass:** the density error falls by 6 orders of magnitude or more.
   - **RCAIDE:** runs its own Concorde example and 11 checks. **Pass:** all 11 pass.
   - **Friction script:** NASA's recommended method (Van Driest II) compared with a second formula. **Pass:** within 3% from Mach 0 to 1.40.
   - **Engine script:** makes a table of thrust and fuel flow. **Pass:** fuel use is within 5% of NASA's two sea-level values and of the MIT table on average, and thrust within 10% of NASA's sea-level values.
6. **Saved:** `results/benchmark`, `results/first_test`, `results/engine`.

- **Sources:** Economon et al. (2016); Clarke et al. (2026); Geuzaine & Remacle (2009); Harris et al. (2020); Virtanen et al. (2020); McKinney (2010); Hunter (2007); Clark et al. (n.d.); Python Software Foundation (n.d.); Docker, Inc. (n.d.); Anthropic (2026); NASA Glenn Research Center (n.d.-b); Koenig & Fishbach (1972); Liew et al. (2005); Pantalone et al. (2016); General Electric Company (1983); Gallagher et al. (2025); Berton et al. (2020); MIT Laboratory for Aviation and the Environment (2025); Hopkins (1972); Mason (n.d.)

## Stage 0B: Verify the setup on AWS

- **Optimizing for:** nothing. Pass or fail
- **Software:** Gmsh, SU2, Python (`verify_setup.py`)

1. Run `sh aws/run_stage.sh 0B`. It makes 8 coarse runs:
   - ONERA M6 wing, Euler: 1 run
   - ONERA M6 wing, RANS: 1 run
   - Each C608 version at Mach 1.40 and 0°: 2 runs
   - Each C608 version at Mach 1.40 and +2°: 2 runs
   - Each C608 version at Mach 1.40, +2°, with 2° of sideslip: 2 runs
2. Check every pass rule:
   - ONERA lift is 0.2843 and drag is 0.01069, each within 0.5% (the values from the personal computer).
   - Skin pressures added up separately match SU2's lift (within 0.005) and drag (within 0.002).
   - Side force on a symmetric shape is 1% of lift or less.
   - Lift rises with angle of attack, and drag rises with lift.
   - Sideslip pushes the aircraft in the correct direction.
   - Air at the engine fan is at Mach 0.40 ± 0.05.
   - Average y+ of the RANS run is 1 or less, and 95% of the skin is at 2 or less.
   - RANS drag is within 10% of Euler plus friction.
3. Continue only if the last line is `SETUP VERIFIED`. If not, fix the cause, log it, and repeat Stage 0B.
4. **Saved:** `results/verification/aws.csv`, including the memory and time of each run.

## Settings used for every flow run

- **Gmsh**
  - **Goes in:** shape file (.step) and cell sizes
  - **Comes out:** mesh (.su2) and mesh report (.json)
  - Three or more mesh levels. Each level uses cells 1.4 times smaller than the last. The counts below are targets: Gmsh decides the real count from the cell sizes, and each mesh report records it. The C608 original came out at 1.06 million (coarse) and 2.55 million (medium) on the PC, 29% and 38% under target (see the change log):

| Shape | Target: coarse | Medium | Fine | Extra-fine |
|---|---|---|---|---|
| ONERA M6 | 0.20 million cells | 0.55 million | 1.50 million | 3.75 million |
| F-8 model | 1.0 million | 2.7 million | 7.4 million | |
| C608, both versions | 1.5 million | 4.1 million | 11.2 million | |

  - RANS meshes: the medium skin, plus up to 45 thin layers of cells. Each layer is at most 25% thicker than the last.
  - **A mesh passes if:** the cell count is within 10% of the target ==(35% for the C608, D12)==; skin area and volume are within 0.5% of the shape; no cell is inverted; fewer than 0.1% of cells are poor; the skin faces left and right equally within 0.1%.
- **SU2**
  - **Goes in:** mesh, Mach number, angle of attack, sideslip, air pressure, air temperature, engine pressures and temperatures
  - **Comes out:** lift, drag, side force, turning effects, and pressure at every point of the skin
  - **Euler** (medium resolution): no friction. JST scheme, sensor values 0.5 and 0.02, weighted least-squares gradients, 3 multigrid levels, 3,000 steps at most
  - **RANS** (high resolution): Spalart-Allmaras turbulence model, Sutherland viscosity, no multigrid, 20,000 steps at most
- **Air:** 1976 U.S. Standard Atmosphere
- **Reference area:** 74.32 m². **Reference length:** 27.432 m (both from NASA)
- **Engine in every C608 run:** air flows through it. The fan face is set to Mach 0.40. Exhaust pressures and temperatures are NASA's Mach 1.40 ratios, used at every speed
- **A run counts if:**
  - SU2's own test: over the last 100 steps (C608 Euler runs: 200; RANS: 500), the average change per step in lift and in drag, divided by the value itself or by 0.1 if the value is smaller, is below 0.000001. This is the value in SU2's own turbulent ONERA M6 tutorial (SU2 Foundation, n.d.). The definition is in SU2's source code (`COutput.cpp`, version 8.6.0).
  - The density error has fallen by 6 orders of magnitude (ONERA and F-8) or 4 orders (RANS).
  - For C608 Euler runs, the density error has fallen at least 500 times (2.7 orders) from its highest value. This is below the usual 3 to 4 orders in NASA's guide, so lift and drag must also stay steady for 200 steps, which the same guide accepts (NPARC Alliance, 2021).
- **If a run does not count:** mark it, report it, and do not use it. Never delete it.
- **Saved for every run:** `run.cfg` (settings), `history.csv` (every step), `summary.json` (results, cell count, time, memory, fingerprints), `surface_flow.csv` (skin pressures), mesh report
- **Sources:** Economon et al. (2016); Geuzaine & Remacle (2009); Jameson et al. (1981); NPARC Alliance (2021); SU2 Foundation (n.d.); Spalart & Allmaras (1992); National Oceanic and Atmospheric Administration et al. (1976); Park & Carter (2021)

## Stage 1: Validate on the ONERA M6 wing

- **Optimizing for:** accuracy against wind-tunnel pressures
- **Software:** Gmsh, SU2, Python (`compare_onera.py`, `friction_check.py`)
- **Goes in:** ONERA M6 shape; measured pressures at 7 positions along the wing
- **Runs:** 6

1. Run `sh aws/run_stage.sh 1`.
2. SU2 runs Mach 0.8395 and 3.06°, cheapest mesh first, on five Euler meshes: SU2's own mesh, coarse, medium, fine and extra-fine.
3. SU2 runs the same condition once with RANS.
4. `compare_onera.py` subtracts the measured pressure from the simulated pressure at every measured point.
5. `compare_onera.py` calculates the mesh error from the three finest meshes with the Grid Convergence Index.
6. `friction_check.py` compares RANS drag with Euler drag plus friction.
7. **Pass if:**
   - ==Average pressure error away from the shock is 0.10 or less (Euler) and 0.07 or less (RANS) (D9).==
   - ==Mesh error is 2% or less for lift and 5% or less for drag (D9).==
8. **If it fails:** add a finer mesh and repeat before Stage 2.
9. **Saved:** `results/validation/onera_m6`, `results/friction_runs`.

- **Sources:** Schmitt & Charpin (1979); Celik et al. (2008)

## Stage 2: Validate on the F-8 oblique-wing aircraft

- **Optimizing for:** accuracy against wind-tunnel forces
- **Software:** Gmsh, SU2, Python (`compare_f8.py`, `friction.py`)
- **Goes in:** dimensions and airfoils of NASA's F-8 model (wingspan 1.49 m); NASA's measured lift, drag, pitching and rolling
- **Runs:** 12

1. Run `sh aws/run_stage.sh 2`.
2. First, SU2 runs Mach 1.40 at 1.99° on the coarse mesh (1 run).
3. SU2 runs 9 Euler cases on the medium mesh, at angles the tunnel measured:
   - Mach 1.40, 60° sweep: 0.06°, 1.99°, 4.06°
   - Mach 1.20, 45° sweep: −0.04°, 2.00°, 3.85°
   - Mach 0.80, 30° sweep: −1.92°, 0.11°, 2.33°
4. SU2 repeats Mach 1.40 at 1.99° on the fine mesh and then with RANS (2 runs).
5. `friction.py` adds friction drag to each Euler run.
6. `compare_f8.py` compares each run with the wind tunnel.
7. **Pass if** ==(D9)==:
   - ==Lift coefficient is within 0.03, and lift slope within 5%.==
   - ==Drag is within 10% at the same lift.==
   - ==Pitching slope is within 15%, and rolling is in the correct direction.==
8. **If it fails:** use the coarse, fine and RANS runs to find the cause. If it is the mesh, use the fine mesh in Stage 4. If it is friction, add the measured error in Stage 7.
9. **Saved:** `results/validation/f8_owra`.

- **Sources:** Kennelly et al. (1999); Loftin (1948); Hopkins (1972); Mason (n.d.)

# Part B: Designing Modeled Planes

## Stage 3: Shape and choose the oblique wing

- **Optimizing for:** lowest drag at the lift needed for level flight
- **Software:** Gmsh, SU2, Python (`wing_design.py`, `shapes.py`, `friction.py`, `control.py`, `pick_wing.py`)
- **Goes in:** NASA's C608 shape file; published oblique-wing shapes; 22 aspect ratios; 3 pivots
- **Runs:** 220, all Euler on the coarse mesh

1. Gmsh removes the original wing from NASA's C608 file, 0.52 m from the centerline on each side.
2. Gmsh builds each oblique wing:
   - Size: the skin touching air is always 92.4 m², the same as the original wing
   - Place: ==20.68 m from the nose, below the body. The gap is 5% of the center chord, up to 0.20 m (D4)==
   - Sweep: 0° is straight. The right side moves forward as the sweep increases
3. Run `sh aws/run_stage.sh 3`. It does steps 4 to 12 in order. Every run uses ==−2°, 0°, +2° and +4° (D5)==.
4. SU2 runs the original C608 at Mach 1.40 (4 runs). This gives the balance point.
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

6. **Aspect ratio.** SU2 runs the shaped wing at Mach 1.40 with aspect ratios 0.5, 1, 2, 3, 4, 5, 6, 7, 8, 8.5, 9, 9.5, 10, 10.5, 11, 11.5, 12, 13, 14, 16, 18 and 20. Number 10 is already done (21 × 4 = 84 runs).
7. ==Aspect ratios above 13 are run and reported but cannot be chosen (D14).== A longer wing is heavier and bends more, and this study gives every wing the same weight.
   - `pick_wing.py` also reports how fast each wing's pressure drag grows with lift. This is K in CD = CDmin + K × (CL − CL0)², fitted to the four angles. Longer wings should have a smaller K (NASA Glenn Research Center, n.d.-a). At Mach 1.40, K includes wave drag from lift, so it is not induced drag alone.
8. SU2 runs all 22 aspect ratios again at Mach 0.90 and 30° sweep, where induced drag is a larger part of the total (22 × 4 = 88 runs).
9. **Pivot.** SU2 runs the best aspect ratio with the pivot at 50% and 75% of the center chord, at both speeds (16 runs). 60% is already done. The percentage is measured from the back edge toward the cockpit.
10. In every step, `friction.py` adds friction drag, and `control.py` adds the drag of the control surfaces that stop rolling and pitching.
11. `pick_wing.py` finds each wing's drag at the lift needed for level flight:
    - Lift coefficient = weight ÷ (0.7 × air pressure × Mach² × 74.32 m²)
12. **A wing can be chosen only if:**
    - It can fly level inside the tested angles.
    - It can be balanced with ==20° (D7)== of control movement or less.
    - It has the lowest drag at Mach 1.40. ==In the final choice, if wings are within 2%, the one with the least drag at Mach 0.90 wins (D12).==
13. A wing that cannot fly or gives no usable result is reported, not hidden.
14. **Comes out:** one wing, with its airfoil, outline, twist, mounting angle, aspect ratio and pivot. Stage 4 tests this wing and the original C608 at all nine speeds, from Mach 0.40 to 1.40.
15. **Saved:** `results/stage3/` (a table for every step), `config/wing_shape.json`, `config/shortlist.json`, `config/winning_wing.json`.

- **Sources:** Graham et al. (1973); Kennelly et al. (1990, 1999); Liu et al. (2026); Park & Carter (2021); NASA Glenn Research Center (n.d.-a); Hopkins (1972); Mason (n.d.)

## Stage 3B: Test the wing above the body

- **Optimizing for:** nothing. Compares two wing positions
- **Software:** Gmsh, SU2, Python (`intake_check.py`)
- **Goes in:** the winning wing, attached above the body at the same distance from the nose
- **Runs:** 3

1. Run `sh aws/run_stage.sh 3B`.
2. SU2 runs the above-body wing at +2°:
   - Mach 1.40, 60° sweep, Euler, coarse mesh
   - Mach 0.90, 30° sweep, Euler, coarse mesh
   - Mach 1.40, 60° sweep, RANS
3. `intake_check.py` measures the air at the engine fan: average total pressure, and unevenness (highest minus lowest, divided by the average).
4. Compare with the below-body runs from Stages 3, 4 and 5.
5. **Null hypothesis:** the wing's position does not change the air entering the engine.
6. **Reject it if,** in both Euler and RANS at Mach 1.40, the above-body wing is worse by more than the mesh error and by at least ==1% of total pressure or 0.02 of unevenness (D12)==.
7. **Saved:** `results/stage3b/intake.csv`, `results/stage3b/decision.txt` (after Stage 5).

# Part B, continued: The Main Test

## Stage 4: Test both aircraft

- **Optimizing for:** nothing. Both aircraft are treated the same
- **Software:** Gmsh, SU2
- **Goes in:** original C608; winning oblique design; conditions below
- **Runs:** 158, all Euler on the medium mesh

1. Run `sh aws/run_stage.sh 4`.
2. SU2 runs both aircraft at ==−2°, 0°, +2° and +4° (D5)== at every condition:

| Phase | Mach | Altitude (m) | Oblique sweep (°) | Original runs | Oblique runs |
|---|---|---|---|---|---|
| Approach | 0.40 | 3,000 | ==0, 15, 30 (D3)== | 4 | 12 |
| Initial climb | 0.50 | 3,000 | ==0, 15, 30 (D3)== | 4 | 12 |
| Climb and descent | 0.80 | 6,000 | ==15, 30, 45 (D3)== | 4 | 12 |
| Subsonic cruise | 0.90 | 11,000 | ==30, 45, 60 (D3)== | 4 | 12 |
| Transonic | 0.95 | 11,000 | ==30, 45, 60 (D3)== | 4 | 12 |
| Transonic | 1.05 | 11,000 | ==30, 45, 60 (D3)== | 4 | 12 |
| Transonic | 1.10 | 11,000 | ==30, 45, 60 (D3)== | 4 | 12 |
| Supersonic acceleration | 1.20 | 13,700 | ==30, 45, 60 (D3)== | 4 | 12 |
| Supersonic cruise | 1.40 | ==16,215 (D2)== | ==30, 45, 60 (D3)== | 4 | 12 |
| **Total** | | | | **36** | **108** |

3. SU2 runs 12 sideslip cases (air 2° from the side) at +2°:
   - Original: all 9 Mach numbers
   - Oblique: Mach 0.50 and 0.90 at 30° sweep, and Mach 1.40 at 60° sweep
4. **Replication:** ==SU2 repeats the original at Mach 1.40 and 0° two more times (3 runs of the same condition) (D10).==
   - **Pass:** lift and drag agree within 0.1%.
   - SU2 has no random part, so repeats only check that the setup is consistent. Random replication is done in Stage 7, with 2,000 pairs.
5. The Mach 0.40 runs (approach) are reported but not used for fuel, because the flight leaves out takeoff and landing. It starts and ends at Mach 0.50.
6. Never estimate a value outside the tested angles. If an aircraft needs a larger angle, add one run 2° further.
7. **Comes out:** lift, drag, side force and turning effects for every condition.
8. **Saved:** `results/runs/<run ID>`, `results/stage4/repeat_check.csv`.

- **Sources:** Park & Carter (2021); National Oceanic and Atmospheric Administration et al. (1976)

## Stage 4B: Balance and control

- **Optimizing for:** smallest movement of the control surfaces that keeps the aircraft balanced
- **Software:** Python (`control.py`, `control_design.py`, `aero_tables.py`). Runs as part of Stage 4
- **Goes in:** skin pressures from Stage 4; weight; control limits
- **Runs:** 0 new flow runs

1. Use the same balance point, surfaces, method and limits for both aircraft:
   - Balance point: ==where the original C608 balances by itself at Mach 1.40 (D6)==
   - Surfaces: two tail halves, ==ailerons with 25% of the chord, rudder with 30% (D7)==
   - Limits: ==20° of movement and 60° per second (D7)==
2. `control.py` adds up the skin pressures to get rolling, pitching and yawing.
3. `control.py` finds the smallest surface movements that cancel them, and the drag they add.
4. `control_design.py` designs the automatic control: ==linear-quadratic regulator (LQR) with integral action (D7)==.
5. First test the control script on NASA's F-8 oblique-wing equations. **Pass:** within 10% of NASA's published response.
6. Test both aircraft at Mach 0.50, 0.90 and 1.40. **Pass if:**
   - Gain margin is 6 dB or more, and phase margin is 45° or more.
   - Pitch damping is 0.30 to 2.00.
   - Side-to-side damping is 0.08 or more, damping × frequency 0.15 or more, and frequency 0.4 rad/s or more.
   - Roll response time is 1.4 s or less.
   - It stays stable in 100 random cases with every estimate wrong by up to 20%, with at least 3 dB and 22.5° of margin.
   - ==Balance uses 50% of the limit or less, and a pitch command causes 10% or less of bank (D12).==
7. `aero_tables.py` adds the three kinds of drag: pressure (SU2), friction (formula) and balance.
8. `aero_tables.py` draws a curve through the 4 angles and saves lift and drag tables by Mach number and angle of attack.
9. `aero_tables.py` picks the sweep with the lowest drag at each Mach number, at the lift needed for level flight.
10. **Saved:** `results/control`, `results/aero`.

- **Sources:** Alag et al. (1986); Glauert (1927); Tucker (1948); U.S. Department of Defense (1980); Peahl et al. (1986); Mansur et al. (2009)

## Stage 5: High-resolution spot checks

- **Optimizing for:** smallest known error in Stage 4
- **Software:** Gmsh, SU2, Python (`mesh_check.py`, `friction_check.py`)
- **Goes in:** both aircraft at +2°, Mach 0.90 (30° sweep) and Mach 1.40 (60° sweep)
- **Runs:** 9

1. Run `sh aws/run_stage.sh 5`.
2. SU2 runs both aircraft at both speeds on the fine mesh (4 Euler runs).
3. SU2 runs the original at Mach 0.90 on the coarse mesh (1 Euler run). The other coarse and medium runs already exist.
4. SU2 runs both aircraft at both speeds with RANS (4 runs).
5. `mesh_check.py` calculates the mesh error from coarse, medium and fine.
6. `friction_check.py` compares RANS drag with Euler drag plus friction.
7. **Pass if** ==(D9)==:
   - ==Mesh error is 2% or less for lift and 5% or less for drag.==
   - ==Euler plus friction is within 10% of RANS drag.==
   - Euler and RANS agree on which aircraft has less drag.
8. **If it fails:** repeat Stage 4 on the fine mesh, or correct the friction drag with the RANS results.
9. **Saved:** `results/stage5`, `results/friction_runs`.

- **Sources:** Celik et al. (2008); Spalart & Allmaras (1992)

## Stage 6: Turn drag into fuel burned

- **Optimizing for:** the lowest-drag sweep at each Mach number (chosen in Stage 4B)
- **Software:** RCAIDE, Python (`engine_table.py`, `fly.py`, `check_mission.py`)
- **Goes in:** lift and drag tables; engine table; weight; flight path
- **Runs:** 6 flights

1. Set the aircraft:
   - Starting weight: 11,340 kg, including 200 kg of cargo
   - Oblique wing: 250 kg heavier, for the pivot
   - Fuel limit: 3,946 kg
2. Set the engine, the same for both aircraft:
   - NASA's concept engine for a 55-tonne supersonic aircraft, with no afterburner
   - ==Sized so the original cruises at Mach 1.40 with 85% of full thrust (D8)==
3. Set the flight path, 800 statute miles (1,287 km), without takeoff and landing:

| Leg | Mach | Altitude (m) | Rate (m/s) |
|---|---|---|---|
| Climb 1 | 0.50 to 0.80 | 3,000 to 6,000 | ==12 (D11)== |
| Climb 2 | 0.80 to 0.90 | 6,000 to 11,000 | ==8 (D11)== |
| Climb 3 | 0.90 to 1.20 | 11,000 to 13,700 | ==8 (D11)== |
| Climb 4 | 1.20 to 1.40 | 13,700 to ==16,215 (D2)== | ==8 (D11)== |
| Cruise | 1.40 | ==16,215 (D2)== | Level, until the flight totals 800 miles |
| Descent 1 | 1.40 to 1.20 | ==16,215 (D2)== to 13,700 | ==8 (D11)== |
| Descent 2 | 1.20 to 0.90 | 13,700 to 11,000 | ==8 (D11)== |
| Descent 3 | 0.90 to 0.80 | 11,000 to 6,000 | ==8 (D11)== |
| Descent 4 | 0.80 to 0.50 | 6,000 to 3,000 | ==8 (D11)== |

4. Run `sh aws/run_stage.sh 6`.
5. At every point of the flight, RCAIDE:
   - finds the angle of attack where lift balances weight;
   - reads the drag from the table;
   - sets thrust equal to drag plus what climbing and speeding up need;
   - reads the fuel flow for that thrust from the engine table;
   - subtracts the fuel burned from the weight.
6. If full thrust is not enough at Mach 1.40, fly again at 1.35, 1.30 and so on, down to 0.90. Mark the flight SPEED LIMITED.
7. Fly the oblique version again with pivot weights of 0, 125, 375 and 500 kg.
8. `check_mission.py` repeats the fuel calculation without RCAIDE. **Pass:** thrust and fuel flow within 2%, and fuel within 0.5% of the weight lost.
9. **Comes out:** fuel burned (kg), fuel per mile, flight time, thrust, and a record of the whole flight.
10. **Saved:** `results/mission/missions.csv` and one file for each flight.

- **Sources:** Clarke et al. (2026); Berton et al. (2020); McBride et al. (2002); Lockheed Martin (n.d.)

## Stage 7: Uncertainty

- **Optimizing for:** confidence in the fuel difference
- **Software:** RCAIDE, Python (`measured_errors.py`, `fly.py`, `uncertainty.py`)
- **Goes in:** errors measured in Stages 2 and 5; everything from Stage 6
- **Runs:** ==2,000 pairs of flights (D10)==

1. Run `sh aws/run_stage.sh 7`.
2. `measured_errors.py` turns the measured errors into one standard deviation each:
   - Separate for each aircraft: mesh error in lift and drag, and the difference in friction error
   - Shared by both aircraft: F-8 lift and drag error, and average friction error
   - Assumed and shared: ==fuel flow 3%, weight 2% (D11)==
3. `fly.py` flies 2,000 pairs. In each pair, every error is drawn at random from a normal distribution. The random seed is 20261218.
4. `uncertainty.py` calculates for each pair: (oblique fuel − original fuel) ÷ original fuel × 100%.
5. **Comes out:** average difference, standard deviation and 95% interval.
6. **Read the result:**
   - The whole interval is below zero: the oblique wing burns less fuel.
   - The interval includes zero: no clear difference.
   - The whole interval is above zero: the oblique wing burns more fuel.
   - The two aircraft cruised at different speeds in more than 5% of pairs: report it as not a like-for-like comparison.
   - More than 5% of pairs could not be flown: give no conclusion.
7. **Saved:** `results/mission/conclusion.json`, `results/stage7/error_sources.csv`.
8. Copy all results to the personal computer, upload them to GitHub, and shut down the AWS machine.

# Full run matrix

Every row is one condition. Runs = wings × angles × repeats. The number in brackets is the step of Stage 3.

| Stage | Aircraft | Solver | Mesh | Mach | Altitude (m) | Sweep (°) | Angles of attack (°) | Sideslip (°) | Wing shape | Aspect ratio | Pivot (%) | Runs |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | ONERA M6 wing | Euler | SU2's own | 0.8395 | Wind tunnel | 30 (fixed) | +3.06 | 0 | – | – | – | 1 |
| 1 | ONERA M6 wing | Euler | Coarse | 0.8395 | Wind tunnel | 30 (fixed) | +3.06 | 0 | – | – | – | 1 |
| 1 | ONERA M6 wing | Euler | Medium | 0.8395 | Wind tunnel | 30 (fixed) | +3.06 | 0 | – | – | – | 1 |
| 1 | ONERA M6 wing | Euler | Fine | 0.8395 | Wind tunnel | 30 (fixed) | +3.06 | 0 | – | – | – | 1 |
| 1 | ONERA M6 wing | Euler | Extra-fine | 0.8395 | Wind tunnel | 30 (fixed) | +3.06 | 0 | – | – | – | 1 |
| 1 | ONERA M6 wing | RANS | Friction layers | 0.8395 | Wind tunnel | 30 (fixed) | +3.06 | 0 | – | – | – | 1 |
| 2 | F-8 model | Euler | Medium | 1.40 | Wind tunnel | 60 | +0.06, +1.99, +4.06 | 0 | – | – | – | 3 |
| 2 | F-8 model | Euler | Medium | 1.20 | Wind tunnel | 45 | −0.04, +2, +3.85 | 0 | – | – | – | 3 |
| 2 | F-8 model | Euler | Medium | 0.80 | Wind tunnel | 30 | −1.92, +0.11, +2.33 | 0 | – | – | – | 3 |
| 2 | F-8 model | Euler | Coarse | 1.40 | Wind tunnel | 60 | +1.99 | 0 | – | – | – | 1 |
| 2 | F-8 model | Euler | Fine | 1.40 | Wind tunnel | 60 | +1.99 | 0 | – | – | – | 1 |
| 2 | F-8 model | RANS | Friction layers | 1.40 | Wind tunnel | 60 | +1.99 | 0 | – | – | – | 1 |
| 3 | Original C608 | Euler | Coarse | 1.40 | ==16,215 (D2)== | Fixed | −2, 0, +2, +4 | 0 | – | – | – | 4 |
| 3 (5a) | Oblique C608 | Euler | Coarse | 1.40 | ==16,215 (D2)== | 60 | −2, 0, +2, +4 | 0 | Starting shape | 10 | 60 | 4 |
| 3 (5a) | Oblique C608 | Euler | Coarse | 1.40 | ==16,215 (D2)== | 60 | −2, 0, +2, +4 | 0 | Airfoil SC(2) | 10 | 60 | 4 |
| 3 (5b) | Oblique C608 | Euler | Coarse | 1.40 | ==16,215 (D2)== | 60 | −2, 0, +2, +4 | 0 | Ellipse | 10 | 60 | 4 |
| 3 (5c) | Oblique C608 | Euler | Coarse | 1.40 | ==16,215 (D2)== | 60 | −2, 0, +2, +4 | 0 | No twist | 10 | 60 | 4 |
| 3 (5c) | Oblique C608 | Euler | Coarse | 1.40 | ==16,215 (D2)== | 60 | −2, 0, +2, +4 | 0 | Twist −2° to +1° | 10 | 60 | 4 |
| 3 (5d) | Oblique C608 | Euler | Coarse | 1.40 | ==16,215 (D2)== | 60 | −2, 0, +2, +4 | 0 | Mounted at 2° | 10 | 60 | 4 |
| 3 (5d) | Oblique C608 | Euler | Coarse | 1.40 | ==16,215 (D2)== | 60 | −2, 0, +2, +4 | 0 | Mounted at 4° | 10 | 60 | 4 |
| 3 (6) | Oblique C608 | Euler | Coarse | 1.40 | ==16,215 (D2)== | 60 | −2, 0, +2, +4 | 0 | Shaped | 0.5, 1, 2, 3, 4, 5, 6, 7, 8, 8.5, 9, 9.5, 10.5, 11, 11.5, 12, 13, 14, 16, 18, 20 | 60 | 84 |
| 3 (8) | Oblique C608 | Euler | Coarse | 0.90 | 11,000 | 30 | −2, 0, +2, +4 | 0 | Shaped | 0.5, 1, 2, 3, 4, 5, 6, 7, 8, 8.5, 9, 9.5, 10, 10.5, 11, 11.5, 12, 13, 14, 16, 18, 20 | 60 | 88 |
| 3 (9) | Oblique C608 | Euler | Coarse | 0.90 | 11,000 | 30 | −2, 0, +2, +4 | 0 | Shaped | Best | 50, 75 | 8 |
| 3 (9) | Oblique C608 | Euler | Coarse | 1.40 | ==16,215 (D2)== | 60 | −2, 0, +2, +4 | 0 | Shaped | Best | 50, 75 | 8 |
| 3B | Oblique C608, wing above | Euler | Coarse | 1.40 | ==16,215 (D2)== | 60 | +2 | 0 | Winner | Winner | Winner | 1 |
| 3B | Oblique C608, wing above | Euler | Coarse | 0.90 | 11,000 | 30 | +2 | 0 | Winner | Winner | Winner | 1 |
| 3B | Oblique C608, wing above | RANS | Friction layers | 1.40 | ==16,215 (D2)== | 60 | +2 | 0 | Winner | Winner | Winner | 1 |
| 4 | Original C608 | Euler | Medium | 0.40 | 3,000 | Fixed | −2, 0, +2, +4 | 0 | – | – | – | 4 |
| 4 | Oblique C608 | Euler | Medium | 0.40 | 3,000 | ==0 (D3)== | −2, 0, +2, +4 | 0 | Winner | Winner | Winner | 4 |
| 4 | Oblique C608 | Euler | Medium | 0.40 | 3,000 | ==15 (D3)== | −2, 0, +2, +4 | 0 | Winner | Winner | Winner | 4 |
| 4 | Oblique C608 | Euler | Medium | 0.40 | 3,000 | ==30 (D3)== | −2, 0, +2, +4 | 0 | Winner | Winner | Winner | 4 |
| 4 | Original C608 | Euler | Medium | 0.50 | 3,000 | Fixed | −2, 0, +2, +4 | 0 | – | – | – | 4 |
| 4 | Oblique C608 | Euler | Medium | 0.50 | 3,000 | ==0 (D3)== | −2, 0, +2, +4 | 0 | Winner | Winner | Winner | 4 |
| 4 | Oblique C608 | Euler | Medium | 0.50 | 3,000 | ==15 (D3)== | −2, 0, +2, +4 | 0 | Winner | Winner | Winner | 4 |
| 4 | Oblique C608 | Euler | Medium | 0.50 | 3,000 | ==30 (D3)== | −2, 0, +2, +4 | 0 | Winner | Winner | Winner | 4 |
| 4 | Original C608 | Euler | Medium | 0.80 | 6,000 | Fixed | −2, 0, +2, +4 | 0 | – | – | – | 4 |
| 4 | Oblique C608 | Euler | Medium | 0.80 | 6,000 | ==15 (D3)== | −2, 0, +2, +4 | 0 | Winner | Winner | Winner | 4 |
| 4 | Oblique C608 | Euler | Medium | 0.80 | 6,000 | ==30 (D3)== | −2, 0, +2, +4 | 0 | Winner | Winner | Winner | 4 |
| 4 | Oblique C608 | Euler | Medium | 0.80 | 6,000 | ==45 (D3)== | −2, 0, +2, +4 | 0 | Winner | Winner | Winner | 4 |
| 4 | Original C608 | Euler | Medium | 0.90 | 11,000 | Fixed | −2, 0, +2, +4 | 0 | – | – | – | 4 |
| 4 | Oblique C608 | Euler | Medium | 0.90 | 11,000 | ==30 (D3)== | −2, 0, +2, +4 | 0 | Winner | Winner | Winner | 4 |
| 4 | Oblique C608 | Euler | Medium | 0.90 | 11,000 | ==45 (D3)== | −2, 0, +2, +4 | 0 | Winner | Winner | Winner | 4 |
| 4 | Oblique C608 | Euler | Medium | 0.90 | 11,000 | ==60 (D3)== | −2, 0, +2, +4 | 0 | Winner | Winner | Winner | 4 |
| 4 | Original C608 | Euler | Medium | 0.95 | 11,000 | Fixed | −2, 0, +2, +4 | 0 | – | – | – | 4 |
| 4 | Oblique C608 | Euler | Medium | 0.95 | 11,000 | ==30 (D3)== | −2, 0, +2, +4 | 0 | Winner | Winner | Winner | 4 |
| 4 | Oblique C608 | Euler | Medium | 0.95 | 11,000 | ==45 (D3)== | −2, 0, +2, +4 | 0 | Winner | Winner | Winner | 4 |
| 4 | Oblique C608 | Euler | Medium | 0.95 | 11,000 | ==60 (D3)== | −2, 0, +2, +4 | 0 | Winner | Winner | Winner | 4 |
| 4 | Original C608 | Euler | Medium | 1.05 | 11,000 | Fixed | −2, 0, +2, +4 | 0 | – | – | – | 4 |
| 4 | Oblique C608 | Euler | Medium | 1.05 | 11,000 | ==30 (D3)== | −2, 0, +2, +4 | 0 | Winner | Winner | Winner | 4 |
| 4 | Oblique C608 | Euler | Medium | 1.05 | 11,000 | ==45 (D3)== | −2, 0, +2, +4 | 0 | Winner | Winner | Winner | 4 |
| 4 | Oblique C608 | Euler | Medium | 1.05 | 11,000 | ==60 (D3)== | −2, 0, +2, +4 | 0 | Winner | Winner | Winner | 4 |
| 4 | Original C608 | Euler | Medium | 1.10 | 11,000 | Fixed | −2, 0, +2, +4 | 0 | – | – | – | 4 |
| 4 | Oblique C608 | Euler | Medium | 1.10 | 11,000 | ==30 (D3)== | −2, 0, +2, +4 | 0 | Winner | Winner | Winner | 4 |
| 4 | Oblique C608 | Euler | Medium | 1.10 | 11,000 | ==45 (D3)== | −2, 0, +2, +4 | 0 | Winner | Winner | Winner | 4 |
| 4 | Oblique C608 | Euler | Medium | 1.10 | 11,000 | ==60 (D3)== | −2, 0, +2, +4 | 0 | Winner | Winner | Winner | 4 |
| 4 | Original C608 | Euler | Medium | 1.20 | 13,700 | Fixed | −2, 0, +2, +4 | 0 | – | – | – | 4 |
| 4 | Oblique C608 | Euler | Medium | 1.20 | 13,700 | ==30 (D3)== | −2, 0, +2, +4 | 0 | Winner | Winner | Winner | 4 |
| 4 | Oblique C608 | Euler | Medium | 1.20 | 13,700 | ==45 (D3)== | −2, 0, +2, +4 | 0 | Winner | Winner | Winner | 4 |
| 4 | Oblique C608 | Euler | Medium | 1.20 | 13,700 | ==60 (D3)== | −2, 0, +2, +4 | 0 | Winner | Winner | Winner | 4 |
| 4 | Original C608 | Euler | Medium | 1.40 | ==16,215 (D2)== | Fixed | −2, 0, +2, +4 | 0 | – | – | – | 4 |
| 4 | Oblique C608 | Euler | Medium | 1.40 | ==16,215 (D2)== | ==30 (D3)== | −2, 0, +2, +4 | 0 | Winner | Winner | Winner | 4 |
| 4 | Oblique C608 | Euler | Medium | 1.40 | ==16,215 (D2)== | ==45 (D3)== | −2, 0, +2, +4 | 0 | Winner | Winner | Winner | 4 |
| 4 | Oblique C608 | Euler | Medium | 1.40 | ==16,215 (D2)== | ==60 (D3)== | −2, 0, +2, +4 | 0 | Winner | Winner | Winner | 4 |
| 4 | Original C608, 2 repeats | Euler | Medium | 1.40 | ==16,215 (D2)== | Fixed | 0 | 0 | – | – | – | 2 |
| 4 | Original C608 | Euler | Medium | 0.40 | 3,000 | Fixed | +2 | 2 | – | – | – | 1 |
| 4 | Original C608 | Euler | Medium | 0.50 | 3,000 | Fixed | +2 | 2 | – | – | – | 1 |
| 4 | Original C608 | Euler | Medium | 0.80 | 6,000 | Fixed | +2 | 2 | – | – | – | 1 |
| 4 | Original C608 | Euler | Medium | 0.90 | 11,000 | Fixed | +2 | 2 | – | – | – | 1 |
| 4 | Original C608 | Euler | Medium | 0.95 | 11,000 | Fixed | +2 | 2 | – | – | – | 1 |
| 4 | Original C608 | Euler | Medium | 1.05 | 11,000 | Fixed | +2 | 2 | – | – | – | 1 |
| 4 | Original C608 | Euler | Medium | 1.10 | 11,000 | Fixed | +2 | 2 | – | – | – | 1 |
| 4 | Original C608 | Euler | Medium | 1.20 | 13,700 | Fixed | +2 | 2 | – | – | – | 1 |
| 4 | Original C608 | Euler | Medium | 1.40 | ==16,215 (D2)== | Fixed | +2 | 2 | – | – | – | 1 |
| 4 | Oblique C608 | Euler | Medium | 0.50 | 3,000 | ==30 (D3)== | +2 | 2 | Winner | Winner | Winner | 1 |
| 4 | Oblique C608 | Euler | Medium | 0.90 | 11,000 | ==30 (D3)== | +2 | 2 | Winner | Winner | Winner | 1 |
| 4 | Oblique C608 | Euler | Medium | 1.40 | ==16,215 (D2)== | ==60 (D3)== | +2 | 2 | Winner | Winner | Winner | 1 |
| 5 | Original C608 | Euler | Coarse | 0.90 | 11,000 | Fixed | +2 | 0 | – | – | – | 1 |
| 5 | Original C608 | Euler | Fine | 0.90 | 11,000 | Fixed | +2 | 0 | – | – | – | 1 |
| 5 | Oblique C608 | Euler | Fine | 0.90 | 11,000 | 30 | +2 | 0 | Winner | Winner | Winner | 1 |
| 5 | Original C608 | RANS | Friction layers | 0.90 | 11,000 | Fixed | +2 | 0 | – | – | – | 1 |
| 5 | Oblique C608 | RANS | Friction layers | 0.90 | 11,000 | 30 | +2 | 0 | Winner | Winner | Winner | 1 |
| 5 | Original C608 | Euler | Fine | 1.40 | ==16,215 (D2)== | Fixed | +2 | 0 | – | – | – | 1 |
| 5 | Oblique C608 | Euler | Fine | 1.40 | ==16,215 (D2)== | 60 | +2 | 0 | Winner | Winner | Winner | 1 |
| 5 | Original C608 | RANS | Friction layers | 1.40 | ==16,215 (D2)== | Fixed | +2 | 0 | – | – | – | 1 |
| 5 | Oblique C608 | RANS | Friction layers | 1.40 | ==16,215 (D2)== | 60 | +2 | 0 | Winner | Winner | Winner | 1 |
| **Total** | | | | | | | | | | | | **408** |

# Sources (APA 7)

Alag, G. S., Kempel, R. W., Pahle, J. W., Bresina, J. J., & Bartoli, F. (1986). *Model-following control for an oblique-wing aircraft* (NASA TM-88269). National Aeronautics and Space Administration. https://ntrs.nasa.gov/citations/19860020395

Anthropic. (2026). *Claude* (Opus 5.5) [Large language model]. https://claude.ai

Berton, J. J., Huff, D. L., Geiselhart, K., & Seidel, J. (2020). *Supersonic technology concept aeroplanes for environmental studies* (AIAA 2020-0263). AIAA Scitech 2020 Forum. https://doi.org/10.2514/6.2020-0263

Celik, I. B., Ghia, U., Roache, P. J., Freitas, C. J., Coleman, H., & Raad, P. E. (2008). Procedure for estimation and reporting of uncertainty due to discretization in CFD applications. *Journal of Fluids Engineering, 130*(7), Article 078001. https://doi.org/10.1115/1.2960953

Clark, J. A., & contributors. (n.d.). *Pillow* (Version 12.2.0) [Computer software]. https://pypi.org/project/pillow/12.2.0/

Clarke, M. A., Guidotti, M., Sankalp Shekar, S., Molloy, A., Boggan, C., & Guerrero, Y. N. (2026). RCAIDE: A multidisciplinary analysis toolbox for aircraft design and flight simulation. *Aerospace Science and Technology, 177*, Article 112328. https://doi.org/10.1016/j.ast.2026.112328

Docker, Inc. (n.d.). *Docker Engine* [Computer software]. https://docs.docker.com/engine/

Economon, T. D., Palacios, F., Copeland, S. R., Lukaczyk, T. W., & Alonso, J. J. (2016). SU2: An open-source suite for multiphysics simulation and design. *AIAA Journal, 54*(3), 828–846. https://doi.org/10.2514/1.J053813

Gallagher, C., Stuart, C., & Spence, S. (2025). Liquid hydrogen and synthetic sustainable aviation fuel: A European airline case study. *Journal of the Global Power and Propulsion Society, 9*, 192–212. https://doi.org/10.33737/jgpps/204054

General Electric Company. (1983). *Energy Efficient Engine: Flight propulsion system final design and analysis* (NASA CR-168219). National Aeronautics and Space Administration. https://ntrs.nasa.gov/citations/19900019242

Geuzaine, C., & Remacle, J.-F. (2009). Gmsh: A 3-D finite element mesh generator with built-in pre- and post-processing facilities. *International Journal for Numerical Methods in Engineering, 79*(11), 1309–1331. https://doi.org/10.1002/nme.2579

Glauert, H. (1927). *Theoretical relationships for an aerofoil with hinged flap* (ARC R&M 1095). Aeronautical Research Committee. https://reports.aerade.cranfield.ac.uk/handle/1826.2/1412

Graham, L. A., Jones, R. T., & Summers, J. L. (1973). *Wind tunnel tests of an F-8 airplane model equipped with an oblique wing* (NASA TM X-62,273). National Aeronautics and Space Administration. https://ntrs.nasa.gov/citations/19730024241

Harris, C. R., Millman, K. J., van der Walt, S. J., Gommers, R., Virtanen, P., Cournapeau, D., Wieser, E., Taylor, J., Berg, S., Smith, N. J., Kern, R., Picus, M., Hoyer, S., van Kerkwijk, M. H., Brett, M., Haldane, A., del Río, J. F., Wiebe, M., Peterson, P., . . . Oliphant, T. E. (2020). Array programming with NumPy. *Nature, 585*(7825), 357–362. https://doi.org/10.1038/s41586-020-2649-2

Hopkins, E. J. (1972). *Charts for predicting turbulent skin friction from the Van Driest method (II)* (NASA TN D-6945). National Aeronautics and Space Administration. https://ntrs.nasa.gov/citations/19730001588

Hunter, J. D. (2007). Matplotlib: A 2D graphics environment. *Computing in Science & Engineering, 9*(3), 90–95. https://doi.org/10.1109/MCSE.2007.55

Jameson, A., Schmidt, W., & Turkel, E. (1981). *Numerical solution of the Euler equations by finite volume methods using Runge Kutta time stepping schemes* (AIAA 81-1259). AIAA 14th Fluid and Plasma Dynamics Conference. https://doi.org/10.2514/6.1981-1259

Kennelly, R. A., Jr., Carmichael, R. L., Smith, S. C., Strong, J. M., & Kroo, I. M. (1999). *Experimental aerodynamic characteristics of an oblique wing for the F-8 OWRA* (NASA/TM-1999-209579). National Aeronautics and Space Administration. https://ntrs.nasa.gov/citations/20050243387

Kennelly, R. A., Jr., Kroo, I. M., Strong, J. M., & Carmichael, R. L. (1990). *Transonic wind tunnel test of a 14 percent thick oblique wing* (NASA TM-102230). National Aeronautics and Space Administration. https://ntrs.nasa.gov/citations/19920022969


Koenig, R. W., & Fishbach, L. H. (1972). *GENENG: A program for calculating design and off-design performance for turbojet and turbofan engines* (NASA TN D-6552). National Aeronautics and Space Administration. https://ntrs.nasa.gov/citations/19720011133

Liew, K. H., Urip, E., & Yang, S. L. (2005). *Performance (off-design) cycle analysis for a turbofan engine with interstage turbine burner* (NASA/TM-2005-213659). National Aeronautics and Space Administration. https://ntrs.nasa.gov/citations/20050207438

Liu, Z., Sun, H., Zhang, H., Li, J., & Fu, W. (2026). Aerodynamic effects of the oblique angle and the asymmetric leading-edge sweep on an oblique-wing aircraft. *Aerospace, 13*(1), Article 91. https://doi.org/10.3390/aerospace13010091

Lockheed Martin. (n.d.). *X-59 quiet supersonic technology X-plane* [Product card]. https://www.lockheedmartin.com/content/dam/lockheed-martin/aero/documents/quietSuperSonic/P22-01661%20Product%20Card%20X-59.pdf

Loftin, L. K., Jr. (1948). *Theoretical and experimental data for a number of NACA 6A-series airfoil sections* (NACA Report 903). National Advisory Committee for Aeronautics. https://ntrs.nasa.gov/citations/19930091970

Mansur, M. H., Lusardi, J. A., Tischler, M. B., & Berger, T. (2009, May 27–29). *Achieving the best compromise between stability margins and disturbance rejection performance* [Paper presentation]. American Helicopter Society 65th Annual Forum, Grapevine, TX, United States. https://gcp-web.sjsu.edu/researchfoundation/docs/AHS_2009_Mansur.pdf

Mason, W. H. (n.d.). Appendix D: Programs. In *Applied computational aerodynamics*. Virginia Tech. https://archive.aoe.vt.edu/mason/Mason_f/CAtxtAppD5.pdf

McBride, B. J., Zehe, M. J., & Gordon, S. (2002). *NASA Glenn coefficients for calculating thermodynamic properties of individual species* (NASA/TP-2002-211556). National Aeronautics and Space Administration.

McKinney, W. (2010). Data structures for statistical computing in Python. In *Proceedings of the 9th Python in Science Conference* (pp. 51–56).

MIT Laboratory for Aviation and the Environment. (2025). *pyNA: Python noise assessment* (Commit 7afcfd4) [Computer software]. GitHub. https://github.com/MIT-LAE/pyna

NASA Glenn Research Center. (n.d.-a). *Induced drag coefficient*. https://www.grc.nasa.gov/www/k-12/VirtualAero/BottleRocket/airplane/induced.html

NASA Glenn Research Center. (n.d.-b). *Inlet performance*. https://www.grc.nasa.gov/www/K-12/airplane/inleth.html

National Oceanic and Atmospheric Administration, National Aeronautics and Space Administration, & United States Air Force. (1976). *U.S. standard atmosphere, 1976* (NOAA-S/T 76-1562; NASA-TM-X-74335). U.S. Government Printing Office.

NPARC Alliance. (2021, February 10). *Examining iterative convergence*. NASA Glenn Research Center. https://www.grc.nasa.gov/WWW/wind/valid/tutorial/iterconv.html

Pantalone, G., de la Rosa Blanco, E., & Willcox, K. (2016). *TASOPT engine model development* (Report No. PARTNER-COE-2016-004). Partnership for AiR Transportation Noise and Emissions Reduction. https://ascent.aero/documents/2020/02/tasopt-engine-model-development.pdf/

Park, M. A., & Carter, M. B. (2021). *Nearfield summary and analysis of the third AIAA sonic boom prediction workshop C608 low boom demonstrator* (AIAA 2021-0345). AIAA Scitech 2021 Forum. https://doi.org/10.2514/6.2021-0345

Peahl, D. L., Kolkailah, F., & Sandlin, D. R. (1986). *A survey of handling qualities criteria and their applications to high performance aircraft* (NASA grant NCC2-338). https://ntrs.nasa.gov/citations/19860021266

Python Software Foundation. (n.d.). *Python* (Version 3.13) [Computer software]. https://www.python.org/

Schmitt, V., & Charpin, F. (1979). Pressure distributions on the ONERA-M6-wing at transonic Mach numbers. In *Experimental data base for computer program assessment* (AGARD AR-138). Advisory Group for Aerospace Research and Development.

Spalart, P., & Allmaras, S. (1992). *A one-equation turbulence model for aerodynamic flows* (AIAA 92-0439). 30th Aerospace Sciences Meeting and Exhibit. https://doi.org/10.2514/6.1992-439

U.S. Department of Defense. (1980). *Flying qualities of piloted airplanes* (MIL-F-8785C).

SU2 Foundation. (n.d.). *Turbulent ONERA M6* [Tutorial]. https://su2code.github.io/tutorials/Turbulent_ONERAM6/

Tucker, W. A. (1948). *Notes on geared tabs at supersonic speeds* (NACA RM L7L04). National Advisory Committee for Aeronautics. https://ntrs.nasa.gov/citations/19930085835

Virtanen, P., Gommers, R., Oliphant, T. E., Haberland, M., Reddy, T., Cournapeau, D., Burovski, E., Peterson, P., Weckesser, W., Bright, J., van der Walt, S. J., Brett, M., Wilson, J., Millman, K. J., Mayorov, N., Nelson, A. R. J., Jones, E., Kern, R., Larson, E., . . . van Mulbregt, P. (2020). SciPy 1.0: Fundamental algorithms for scientific computing in Python. *Nature Methods, 17*(3), 261–272. https://doi.org/10.1038/s41592-019-0686-2
