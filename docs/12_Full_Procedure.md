# Procedure

## Overview

This study tests whether replacing the wing of NASA's C608 aircraft (the X-59 design) with an oblique wing reduces the fuel burned on an 800-mile flight carrying 200 kg of cargo. Takeoff and landing are not included. All testing is done by computer simulation.

The simulation method is checked against real wind-tunnel data before it is used on the C608. Each stage must pass its check before the next stage begins.

| Stage | Purpose | What is being optimized | Runs |
|---|---|---|---|
| 0 | Check the software works | Nothing. Pass or fail. | Software tests |
| 1 | Check the flow solver on a simple wing | Nothing. Accuracy against published data. | 4 Euler, 1 RANS |
| 2 | Check the method on a small aircraft with an oblique wing | Nothing. Accuracy against wind-tunnel data. | 11 Euler |
| 3 | Choose the oblique wing design | **Lowest drag at the lift needed for cruise** | 72 Euler |
| 3B | Test whether the wing belongs below the body | Nothing. Tests one question. | 2 Euler, 1 RANS |
| 4 | Measure lift and drag of both aircraft | Nothing. Every condition is measured the same way. | 138 Euler |
| 5 | Measure the error in Stage 4 | Nothing. Size of the error. | 8 Euler, 4 RANS |
| 6 | Calculate fuel burned | **Lowest fuel flow at each speed, by choosing the sweep angle** | 2 missions |
| 7 | Calculate the uncertainty | Nothing. Confidence in the result. | 4,000 missions |

**Total: 235 Euler runs and 6 RANS runs, or 241 flow simulations.** Every run is listed with its own ID in `runs/planned/experiment_matrix.csv`.

*Euler* simulations ignore air friction, so they are fast. *RANS* simulations include friction and turbulence, so they are slow. Most runs use Euler, with friction added separately.

## Variables

**Independent variables:** aircraft type (original C608 or oblique wing), wing aspect ratio, pivot position, sweep angle, Mach number and angle of attack.

**Dependent variable:** fuel burned (kg) over the 800-mile flight, excluding takeoff and landing.

**Controlled variables (the same for both aircraft):**

- Wing area, 57.7 m², measured from NASA's C608 file and including the part that passes through the body
- Reference area for lift and drag, 74.32 m². This is the number NASA uses to calculate coefficients. It is not the size of the wing.
- Starting weight and 200 kg cargo
- Engine model, with no afterburner
- Flight path, distance and standard atmosphere
- Mesh rules, solver settings and stopping rules

**Measured but not controlled:** wing volume. A thicker wing usually makes more drag at supersonic speed, so the volume of every wing is reported beside its results.

## Simulation settings

**Meshes.** The air around each aircraft is divided into small cells. Three mesh sizes are made. Each is 1.4 times finer than the last, which gives about 2.7 times more cells.

| Aircraft | Coarse | Medium | Fine |
|---|---|---|---|
| ONERA M6 (half wing) | 0.20 million | 0.55 million | 1.50 million |
| F-8 oblique-wing model (whole aircraft) | 1.0 million | 2.7 million | 7.4 million |
| C608, both versions (whole aircraft) | 1.5 million | 4.1 million | 11.2 million |

Each mesh must be within 10% of its target cell count. Its surface area and volume must be within 0.5% of the original CAD file. A mesh is rejected if any cell is inverted. Whole aircraft are meshed because an oblique wing is not symmetric. The outer boundary is 20 aircraft lengths away.

**Solver.** SU2 8.6.0 is used for all flow simulations. The numerical settings come from SU2's official ONERA M6 example. Only the mesh, surface names, speed, angle, air conditions and reference values are changed between aircraft.

**When a run is finished.** A run is finished when its density error has dropped by at least 6 orders of magnitude **and** lift and drag have each changed by less than 0.00001 over the last 100 steps. A run that has not met this rule after 3,000 steps is marked NOT CONVERGED. It is never reported as a normal result.

**Angles of attack.** Every C608 condition uses four angles: **−2°, 0°, +2° and +4°**. Zero is the cruise angle built into NASA's C608 file, in which the body is already tilted up by 2.15°. These small angles cover steady, level flight and avoid stall. No value is estimated outside the tested range. If an aircraft needs an angle outside it, one more run is added 2° beyond that end. If that is still not enough, the condition is marked NO TRIM.

## Stage 0: Check the software

1. Install the software listed in the Materials section and check each download against its published fingerprint.
2. Run the RCAIDE test. It checks that the mission program uses only the supplied lift and drag table, and that it flags impossible speeds.
3. Run SU2's official ONERA M6 example without changing it.

**Pass rule:** all RCAIDE checks pass, and SU2's density error drops by at least 6 orders of magnitude.

**Result:** passed on 17 December 2026. SU2's error dropped by 6.8 orders of magnitude in 187 steps, giving a lift coefficient of 0.2849 and a drag coefficient of 0.0120. The RCAIDE test failed on its first run because of an incorrect engine limit in the test rules. The limit was corrected, and the second run passed all 11 checks.

## Stage 1: Check the solver on a simple wing

The ONERA M6 is a small wing that was tested in a wind tunnel and is widely used to check flow solvers.

1. Set Mach 0.8395 and an angle of attack of 3.06°.
2. Use the Stage 0 example as the first Euler run.
3. Make coarse, medium and fine meshes using this study's own mesh rules, and run each one.
4. Run one RANS simulation using SU2's official RANS mesh.
5. Compare the pressure along the wing with the wind-tunnel data from Schmitt and Charpin (1979) at all 7 measuring positions.
6. Use the three meshes to calculate the mesh error with the Grid Convergence Index (Celik et al., 2008).

**Pass rule:** the average pressure coefficient error away from the shock wave is 0.10 or less for Euler and 0.07 or less for RANS. The medium-mesh error is 2% or less for lift and 5% or less for drag.

## Stage 2: Check the method on a small oblique-wing aircraft

The test aircraft is NASA's F-8 Oblique Wing Research Aircraft wind-tunnel model. The model is 8.7% of full size, with a wingspan of 1.49 m. It was chosen because it has an oblique wing and was tested at both subsonic and supersonic speeds, up to Mach 1.40 (Kennelly et al., 1999).

1. Build the model from the dimensions and airfoil tables in the NASA report. The report does not fully describe the fuselage, so its shape is approximated and this is stated as a limitation.
2. Run the 9 coarse-mesh cases below.
3. Repeat the Mach 1.40, 60° sweep, 1.99° case on the medium and fine meshes.
4. Add friction drag using the method in Stage 4.
5. Take the matching wind-tunnel values from the report. Its graphs are stored as line drawings, so each data point's exact position is extracted by a short script. The extracted lift and drag are checked against the report's separate lift-to-drag graph.
6. Compare the simulation with the wind-tunnel data.

| Mach | Sweep | Angles of attack | Runs |
|---|---|---|---|
| 1.40 | 60° | 0.06°, 1.99°, 4.06° | 3 |
| 1.20 | 45° | −0.04°, 2.00°, 3.85° | 3 |
| 0.80 | 30° | −1.92°, 0.11°, 2.33° | 3 |
| 1.40 (medium and fine mesh) | 60° | 1.99° | 2 |

These are the exact angles measured in the wind tunnel. Larger angles are not used at Mach 0.80 because the airflow begins to separate from the wing above about 2.3°, and Euler simulations cannot predict separation.

**Pass rule:** lift coefficient within 0.03, lift slope within 5%, drag within 10% at the same lift, pitching-moment slope within 15%, and rolling moment in the correct direction wherever the measured value is larger than 0.003.

**If it fails:** find the cause before continuing. If the coarse mesh is the cause, use the medium mesh for all C608 runs. The failed result is still reported.

## Stage 3: Choose the oblique wing

**Goal:** find the wing with the lowest drag at the lift needed for cruise.

1. Use NASA's official C608 geometry file as the only source of the aircraft's shape.
2. Cut off the original wing at the sides of the body, 0.52 m from the centreline. NASA supplies the aircraft as two halves, so join them into one solid. Attach an oblique wing with the same area (57.7 m²) **below** the body. Use the airfoil shape tested in Stage 2.
3. Build 9 designs: aspect ratios of **6, 8 and 10**, each with the pivot at **50%, 75% and 90%** of the root chord, measured from the trailing edge. Aspect ratio is measured at 0° sweep.
4. Run every design on the coarse mesh at Mach 0.90 with 30° sweep and Mach 1.40 with 60° sweep, at all four angles.
5. Calculate the drag of each design at the lift needed for level flight.
6. Choose the design with the lowest drag at Mach 1.40. If two designs are within 2%, choose the one with less drag at Mach 0.90.

**Runs:** 9 designs × 2 conditions × 4 angles = **72**.

## Stage 3B: Test whether the wing belongs below the body

The C608's engine intake is on top of the body, behind the wing. The oblique wing is placed below the body to keep its disturbed air away from the intake. This stage tests whether that reason is true.

**Question:** does attaching the oblique wing above the body disturb the air entering the engine more than attaching it below?

**Null hypothesis:** there is no meaningful difference between the two positions.

**Alternative hypothesis:** attaching the wing above the body disturbs the intake air more.

1. Use the wing chosen in Stage 3. Attach it above the body at the same distance from the nose, with the smallest gap that clears the body. Change nothing else.
2. Run it at +2° in the two conditions used in Stage 3: Mach 1.40 with 60° sweep, and Mach 0.90 with 30° sweep. Use the coarse mesh.
3. Run the Mach 1.40 case once more with RANS. Euler shows shock waves and swirling air, but not the slow air that friction leaves behind a wing.
4. Compare each run with the matching below-body run from Stages 3 and 5, which has the same wing, mesh, speed and angle. Use the original C608 as the normal case.
5. At the engine intake, measure the average total pressure (how much of the air's energy is left) and its unevenness, which is the highest minus the lowest total pressure divided by the average.
6. Record lift and drag as well.

**Decision rule (applied after Stage 5, which supplies the RANS comparison and the mesh error):** reject the null hypothesis if, at Mach 1.40, the above-body wing gives an average total pressure at least 1% lower, or an unevenness at least 0.02 higher, than the below-body wing. The difference must appear in both the Euler and RANS runs, and must be larger than the mesh error measured on the below-body wing in Stage 5. Mach 0.90 is reported as supporting evidence.

**If the null hypothesis is not rejected:** the report states that the test did not show an airflow advantage for the below-body position. The study still uses the below-body wing, and the airflow reason is not claimed. If the above-body wing is better, that is also reported.

**Limit of this test:** the wing was chosen for the below-body position, and only one wing is tested above the body. The result does not show that every above-body design is worse.

**Runs:** 2 Euler + 1 RANS = **3**. No extra below-body runs are needed.

## Stage 4: Measure both aircraft

1. Run the original C608 and the chosen oblique-wing design at every condition below, at −2°, 0°, +2° and +4°, on the coarse mesh.

| Mach | Flight phase | Oblique sweep angles | Original C608 runs | Oblique runs |
|---|---|---|---|---|
| 0.40 | Approach | 0°, 15°, 30° | 4 | 12 |
| 0.50 | Early climb | 0°, 15°, 30° | 4 | 12 |
| 0.80 | Climb and descent | 15°, 30°, 45° | 4 | 12 |
| 0.90 | Subsonic cruise | 30°, 45°, 60° | 4 | 8 (4 reused) |
| 0.95 | Transonic | 30°, 45°, 60° | 4 | 12 |
| 1.05 | Transonic | 30°, 45°, 60° | 4 | 12 |
| 1.10 | Transonic | 30°, 45°, 60° | 4 | 12 |
| 1.20 | Supersonic acceleration | 30°, 45°, 60° | 4 | 12 |
| 1.40 | Supersonic cruise | 30°, 45°, 60° | 4 | 8 (4 reused) |
| **Total** | | | **36** | **100** |

2. Repeat the original C608 run at Mach 1.40 and 0° two more times to check that the same inputs give the same answer.
3. Calculate friction drag from the measured surface area, flight speed and altitude, using a standard flat-plate formula for turbulent air.
4. Add friction drag to the Euler drag to get total drag.
5. Fit a straight line to lift against angle of attack, and a quadratic curve to drag against lift. Leave out one angle at a time and predict it from the others to measure the fitting error. Never use the curves outside −2° to +4° (or the added angle).

**Runs:** 36 + 100 + 2 = **138**.

## Stage 5: Measure the error

1. Run both aircraft at +2° on the medium and fine meshes, at Mach 0.90 and Mach 1.40. For the oblique wing, use 30° sweep at Mach 0.90 and 60° at Mach 1.40. This is 8 Euler runs.
2. Calculate the error of the coarse mesh from the three mesh sizes.
3. Run the same four conditions with RANS to check the friction estimate. This is 4 RANS runs.

**Pass rule:** coarse-mesh error is 2% or less for lift and 5% or less for drag. Euler plus friction drag is within 10% of RANS drag. Both methods must agree on which aircraft has less drag.

**If it fails:** repeat Stage 4 on the medium mesh, or correct the friction drag using the RANS results. Either change is reported.

## Stage 6: Calculate the fuel burned

1. Use one engine for both aircraft: the NASA 55-tonne supersonic concept engine (Berton et al., 2020). It is a turbofan designed for Mach 1.4 **without an afterburner**. Neither aircraft uses its real engine.
2. Make a table of the engine's thrust and fuel flow for each speed, altitude and throttle setting with RCAIDE's turbofan model, then check it against published data. **Pass rule:** fuel used per unit of thrust is within 5% of NASA's value at Mach 1.4 and 50,000 ft (0.943 lb/hr/lb), and the average error is within 5% of MIT's table of 1,760 points for the same engine concept, which covers Mach 0 to 0.5 below 4,500 m.
3. Scale the engine once to suit the C608, then use the same scaled engine for both aircraft.
4. Put each aircraft's lift and drag table into the RCAIDE mission program.
5. For the oblique wing, choose the sweep angle with the lowest fuel flow at each speed, using only the tested angles.
6. Fly both aircraft on the same 800-mile path: climb and accelerate, cruise at Mach 1.40, then slow down and descend.
7. Record the fuel burned and the flight time.

**Speed limit rule:** if an aircraft cannot reach a speed without an afterburner, it flies at the fastest speed it can hold and the result is marked **SPEED LIMITED**.

## Stage 7: Calculate the uncertainty

1. Repeat each aircraft's mission 2,000 times. Each time, randomly change the inputs within the errors measured in Stages 1, 2, 4, 5 and 6.
2. Change the engine by the same amount for both aircraft, because they share an engine.
3. Calculate the mean, standard deviation and 95% interval of the fuel difference.
4. Repeat the oblique-wing mission with 125, 250, 375 and 500 kg of extra weight, because a real pivot adds weight that the simulation does not include.

**Conclusion rule:** the oblique wing saves fuel only if the whole 95% interval shows a saving. If the interval includes zero, the result is reported as no clear difference.

## Safety and fairness

- All simulations are done on a computer. There is no physical hazard.
- Pass rules are saved before each stage is run. Any later change is dated and explained.
- Failed, unfinished and speed-limited runs are reported, not deleted.
- Both aircraft always use the same rules and settings.

## Limitations

- Sonic boom is not measured. The C608 was shaped to be quiet, and changing its wing will change its boom.
- Pivot strength, wing bending and aircraft control are not tested.
- Both aircraft use a NASA concept engine, not the aircraft's real engine. No published table was found that covers it from takeoff speed to Mach 1.4, so the table is calculated. Between Mach 0.5 and Mach 1.4 there is no published data to check it against.
- The F-8 fuselage is approximated, and the F-8 wing is above the body while the study's wing is below it.

## References

MIT Laboratory for Aviation and the Environment. (2025). *pyNA: Python noise assessment* (Commit 7afcfd4) [Computer software and data]. GitHub. https://github.com/MIT-LAE/pyna

Berton, J. J., Huff, D. L., Geiselhart, K. A., & Seidel, J. A. (2020). *Supersonic technology concept aeroplanes for environmental studies* (AIAA 2020-0263). https://ntrs.nasa.gov/citations/20200000513

Celik, I. B., Ghia, U., Roache, P. J., Freitas, C. J., Coleman, H., & Raad, P. E. (2008). Procedure for estimation and reporting of uncertainty due to discretization in CFD applications. *Journal of Fluids Engineering, 130*(7), 078001. https://doi.org/10.1115/1.2960953

Clarke, M. A., Guidotti, M., Shekar, S. S., Molloy, A., Boggan, C., & Guerrero, Y. N. (2026). RCAIDE: A multidisciplinary analysis toolbox for aircraft design and flight simulation. *Aerospace Science and Technology, 177*, 112328. https://doi.org/10.1016/j.ast.2026.112328

Kennelly, R. A., Jr., Carmichael, R. L., Smith, S. C., Strong, J. M., & Kroo, I. M. (1999). *Experimental aerodynamic characteristics of an oblique wing for the F-8 OWRA* (NASA/TM-1999-209579). https://ntrs.nasa.gov/citations/20050243387

Schmitt, V., & Charpin, F. (1979). Pressure distributions on the ONERA-M6-wing at transonic Mach numbers. In *Experimental data base for computer program assessment* (AGARD AR-138).
