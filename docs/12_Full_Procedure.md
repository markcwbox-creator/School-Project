# Procedure

## Overview

This study tests whether replacing the wing of NASA's C608 aircraft (the X-59 design) with an oblique wing reduces the fuel burned on an 800-mile flight carrying 200 kg of cargo. An oblique wing is one straight wing that turns on a pivot, so one side points forward and the other points back. Takeoff and landing are not included. All testing is done by computer simulation.

**Engineering goal (the 5% figure is proposed):** design an oblique-wing version of the C608 that

1. burns **at least 5% less fuel** than the original on the same 800-mile flight,
2. holds Mach 1.40 without an afterburner, and
3. can be balanced and controlled by the same automatic control method as the original, passing every rule in Stage 4B.

**How the goal is judged:** the goal is met if the average saving is 5% or more and the whole 95% interval shows a saving. If the interval includes zero, the result is "no clear difference", whatever the average is.

The simulation method is checked against real wind-tunnel data before it is used on the C608. Each stage must pass its check before the next stage begins.

| Stage | Purpose | What is being optimized | Runs |
|---|---|---|---|
| 0 | Check the software works | Nothing. Pass or fail. | Software tests |
| 1 | Check the flow solver on a simple wing | Nothing. Accuracy against published data. | 5 Euler, 1 RANS |
| 2 | Check the method on a small aircraft with an oblique wing | Nothing. Accuracy against wind-tunnel data. | 11 Euler, 1 RANS |
| 3 | Choose the oblique wing design | **Lowest drag at the lift needed for cruise** | 76 Euler |
| 3B | Test whether the wing belongs below the body | Nothing. Tests one question. | 2 Euler, 1 RANS |
| 4 | Measure the forces on both aircraft | Nothing. Every condition is measured the same way. | 158 Euler |
| 4B | Balance and control both aircraft | **Smallest movement of the control surfaces** | No new runs |
| 5 | Measure the error in Stage 4 | Nothing. Size of the error. | 5 Euler, 4 RANS |
| 6 | Calculate fuel burned | **Lowest fuel flow at each speed, by choosing the sweep angle** | 2 missions |
| 7 | Calculate the uncertainty | Nothing. Confidence in the result. | 4,000 missions |

**Total: 257 Euler runs and 7 RANS runs, or 264 flow simulations.** Every run is listed with its own ID in `runs/planned/experiment_matrix.csv`.

**Two kinds of flow simulation.** *Euler* runs ignore the friction between air and skin. They are fast, and friction drag is added afterwards with a standard formula. *RANS* runs (also called friction runs) calculate the thin layer of slow air along the skin directly. They need many more cells and far more time, so only a few are done, to check that the formula is good enough.

**Where the experiment is run.** All 264 runs are done on a rented Amazon Web Services (AWS) computer. Commands are in `aws/README.md`. Before that, a few coarse runs were done on a personal computer, only to find mistakes in the scripts. Those pilot tests are in Appendix A. **They are not results of this experiment.**

**Highest speed.** Mach 1.40 is the highest speed in this study. The wind-tunnel data for the F-8 oblique-wing aircraft stops at Mach 1.40, so the method cannot be checked above it. No result is given, estimated or implied for any higher speed.

## Variables

**Independent variables:** aircraft type (original C608 or oblique wing), wing aspect ratio, pivot position, sweep angle, Mach number and angle of attack.

**Dependent variable:** fuel burned (kg) over the 800-mile flight, excluding takeoff and landing.

**Controlled variables (the same for both aircraft):**

- **Wetted wing area, 92.4 m².** This is all the wing skin that touches air, top and bottom, measured on NASA's C608 file. Steep faces at the wing root are counted as body
- Reference area for lift and drag, 74.32 m². This is the number NASA uses to calculate coefficients. It is not the size of the wing.
- Starting weight of 11,340 kg (25,000 lb), including the 200 kg cargo. The oblique wing carries 250 kg more for its pivot
- Balance point, control surfaces, control method and control settings
- Engine model, with no afterburner
- Flight path, distance and standard atmosphere
- Mesh rules, solver settings and stopping rules

**Starting weight.** NASA does not publish a weight for the X-59 or the C608. Lockheed Martin, which builds the X-59, lists a maximum design gross weight of 25,000 lb. Some websites give about 32,300 lb without an official source, so that number is not used.

**Measured but not controlled:** wing volume. A thicker wing usually makes more drag at supersonic speed, so the volume of every wing is reported beside its results.

## Simulation settings

**Meshes.** The air around each aircraft is divided into small cells. Three mesh sizes are made. Each is 1.4 times finer than the last, which gives about 2.7 times more cells.

| Aircraft | Coarse | Medium | Fine |
|---|---|---|---|
| ONERA M6 (half wing) | 0.20 million | 0.55 million | 1.50 million |
| F-8 oblique-wing model (whole aircraft) | 1.0 million | 2.7 million | 7.4 million |
| C608, both versions (whole aircraft) | 1.5 million | 4.1 million | 11.2 million |

Each mesh must be within 10% of its target cell count. For the C608 the limit is 35% (changed from 10% on 18 December 2026, before any C608 result existed), because both versions must use exactly the same cell sizes and the long oblique wing then needs more cells in total. Fewer than 0.1% of cells may be poor quality. Its surface area and volume must be within 0.5% of the original CAD file. A mesh is rejected if any cell is inverted. Whole aircraft are meshed because an oblique wing is not symmetric. The outer boundary is 20 aircraft lengths away.

**Which mesh is used where.** Every reported result in Stages 2 and 4 uses the **medium** mesh. The coarse mesh is used only to compare the 9 wing designs with each other in Stage 3, and for the mesh-error check.

**Solver.** SU2 8.6.0 is used for all flow simulations. The numerical settings come from SU2's official ONERA M6 example. Only the mesh, surface names, speed, angle, air conditions and reference values are changed between aircraft.

**When a run is finished.** A run is finished when its density error has dropped by at least 6 orders of magnitude **and** lift and drag have each changed by less than 0.00001 over the last 100 steps. A run that has not met this rule after 3,000 steps is marked NOT CONVERGED. It is never reported as a normal result.

*C608 runs use a different rule (proposed 18 December 2026, before any C608 result was accepted):* lift and drag have each changed by less than 0.00001 over the last 100 steps, **and** the density error is at least 3 orders of magnitude below its highest value. The 6-order rule cannot be met because the engine's high-pressure exhaust bends around a very thin nozzle edge. In a test run, 2 of 302,594 points on that edge held 99% of the remaining error. The rest of the flow had settled. Both aircraft use the same rule.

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
3. Make coarse, medium, fine and extra-fine meshes (0.20 to 3.75 million cells) using this study's own mesh rules, and run each one.
4. Run one RANS simulation using SU2's official RANS mesh.
5. Compare the pressure along the wing with the wind-tunnel data from Schmitt and Charpin (1979) at all 7 measuring positions.
6. Use the three finest meshes to calculate the mesh error with the Grid Convergence Index (Celik et al., 2008). This method compares three meshes and estimates the answer an endlessly fine mesh would give.

**Pass rule:** the average pressure coefficient error away from the shock wave is 0.10 or less for Euler and 0.07 or less for RANS. The mesh error is 2% or less for lift and 5% or less for drag.

**If it fails:** add a finer mesh before starting Stage 2.

## Stage 2: Check the method on a small oblique-wing aircraft

The test aircraft is NASA's F-8 Oblique Wing Research Aircraft wind-tunnel model. The model is 8.7% of full size, with a wingspan of 1.49 m. It was chosen because it has an oblique wing and was tested at both subsonic and supersonic speeds, up to Mach 1.40 (Kennelly et al., 1999).

1. Build the model from the dimensions and airfoil tables in the NASA report. The report does not fully describe the fuselage, so its shape is approximated and this is stated as a limitation.
2. Run the 9 cases below on the medium mesh.
3. Repeat the Mach 1.40, 60° sweep, 1.99° case on the coarse and fine meshes, and once with RANS. The RANS run shows whether missing friction explains any difference from the wind tunnel.
4. Add friction drag using the method in Stage 4.
5. Take the matching wind-tunnel values from the report. Its graphs are stored as line drawings, so each data point's exact position is extracted by a short script. The extracted lift and drag are checked against the report's separate lift-to-drag graph.
6. Compare the simulation with the wind-tunnel data.

| Mach | Sweep | Angles of attack | Runs |
|---|---|---|---|
| 1.40 | 60° | 0.06°, 1.99°, 4.06° | 3 |
| 1.20 | 45° | −0.04°, 2.00°, 3.85° | 3 |
| 0.80 | 30° | −1.92°, 0.11°, 2.33° | 3 |
| 1.40 (coarse and fine mesh) | 60° | 1.99° | 2 |
| 1.40 (RANS) | 60° | 1.99° | 1 |

These are the exact angles measured in the wind tunnel. Larger angles are not used at Mach 0.80 because the airflow begins to separate from the wing above about 2.3°, and Euler simulations cannot predict separation.

**Pass rule:** lift coefficient within 0.03, lift slope within 5%, drag within 10% at the same lift, pitching-moment slope within 15%, and rolling moment in the correct direction wherever the measured value is larger than 0.003.

**If it fails:** find the cause before continuing. If the mesh is the cause, use the fine mesh for all C608 runs. If friction is the cause, the size of the error is reported and added to the uncertainty in Stage 7. The failed result is still reported.

**How drag is compared.** The tunnel's drag was adjusted as if outside air pressure acted on the model's flat rear end, so that face is left out of the simulated drag.

## Stage 3: Choose the oblique wing

**Goal:** find the wing with the lowest drag at the lift needed for cruise.

1. Use NASA's official C608 geometry file as the only source of the aircraft's shape.
2. Cut off the original wing at the sides of the body, 0.52 m from the centreline. NASA supplies the aircraft as two halves, so join them into one solid. Attach an oblique wing with the same **wetted area** (92.4 m²) **below** the body. The script resizes the wing until its skin area matches to within 0.01%. Use the airfoil shape tested in Stage 2.
3. Build 9 designs: aspect ratios of **6, 8 and 10**, each with the pivot at **50%, 75% and 90%** of the root chord, measured from the trailing edge. Aspect ratio is measured at 0° sweep.
4. Run every design on the coarse mesh at Mach 0.90 with 30° sweep and Mach 1.40 with 60° sweep, at all four angles.
5. Run the original C608 at Mach 1.40 on the same mesh, at all four angles. This gives the balance point used to compare the designs.
6. Calculate the drag of each design at the lift needed for level flight, including friction and the drag of the surfaces that stop it rolling and pitching (method in Stage 4B).
7. Choose the design with the lowest drag at Mach 1.40 that can be balanced. If two designs are within 2%, choose the one with less drag at Mach 0.90.

**Runs:** 9 designs × 2 conditions × 4 angles + 4 of the original C608 = **76**.

**Engine in the simulation.** Air flows through the C608's engine in every run. The fan face is held at Mach 0.40, the value NASA gives, at every flight speed. The two exhausts use NASA's pressures and temperatures. Forces inside the intake and nozzle are not counted as aircraft drag. A run is rejected if the fan-face speed is not within 0.05 of Mach 0.40.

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

1. Run the original C608 and the chosen oblique-wing design at every condition below, at −2°, 0°, +2° and +4°, on the medium mesh.

| Mach | Flight phase | Oblique sweep angles | Original C608 runs | Oblique runs |
|---|---|---|---|---|
| 0.40 | Approach | 0°, 15°, 30° | 4 | 12 |
| 0.50 | Early climb | 0°, 15°, 30° | 4 | 12 |
| 0.80 | Climb and descent | 15°, 30°, 45° | 4 | 12 |
| 0.90 | Subsonic cruise | 30°, 45°, 60° | 4 | 12 |
| 0.95 | Transonic | 30°, 45°, 60° | 4 | 12 |
| 1.05 | Transonic | 30°, 45°, 60° | 4 | 12 |
| 1.10 | Transonic | 30°, 45°, 60° | 4 | 12 |
| 1.20 | Supersonic acceleration | 30°, 45°, 60° | 4 | 12 |
| 1.40 | Supersonic cruise | 30°, 45°, 60° | 4 | 12 |
| **Total** | | | **36** | **108** |

2. Repeat the original C608 run at Mach 1.40 and 0° two more times to check that the same inputs give the same answer.
3. Run 12 cases with the air coming 2° from the side, at an angle of attack of +2°: the original C608 at all 9 speeds, and the oblique wing at Mach 0.50 (30° sweep), 0.90 (30°) and 1.40 (60°). Stage 4B needs them.
4. Calculate friction drag from the measured surface area, flight speed and altitude, using a standard flat-plate formula for turbulent air (Prandtl-Schlichting, with Eckert's correction for high speed).
5. Add the friction drag and the balance drag from Stage 4B to the Euler drag to get total drag.
6. Draw a smooth curve through the four tested angles for lift and for drag. Never use the curves outside the tested angles.

**Runs:** 36 + 108 + 2 repeats + 12 sideways = **158**.

## Stage 4B: Balance and control both aircraft

**Why this is needed.** An oblique wing has one half in front and one half behind, so its lift also tries to roll, pitch and turn the aircraft. Control surfaces must push back, and that costs drag and fuel. Leaving this out would unfairly favor the oblique wing. NASA found the same problem: on its planned oblique-wing F-8, one degree of elevator would have rolled the uncontrolled aircraft by about 52° (Alag et al., 1986).

**The same rules for every aircraft.** Both aircraft use the same balance point, control surfaces, control method, settings and limits. Nothing is adjusted for one aircraft only.

### Part 1: Balance (steady flight)

1. Add up the pressure on every skin triangle to get the total force and the rolling, pitching and yawing effects.
2. Set the balance point where the original C608 needs no control movement at Mach 1.40 cruise. NASA does not publish this point. Use the same point for both aircraft.
3. Find the smallest set of movements of five surfaces (two tail halves, two ailerons and the rudder) that stops all rolling, pitching and yawing.
4. Calculate the drag these movements add, and include it in the fuel calculation.

### Part 2: Automatic control (active control logic)

1. Write the aircraft's motion as a set of equations in eight quantities: speed, angle of attack, sideslip, bank, pitch, and the three turning rates.
2. Design the controller with a **linear-quadratic regulator (LQR) with integral action**. It measures all eight quantities many times a second and moves all five surfaces together. It holds the chosen bank and pitch angles and keeps sideslip at zero. NASA used the same family of methods for the oblique-wing F-8, because ordinary controllers treat pitch and roll separately and an oblique wing mixes them.
3. Choose the controller's settings on NASA's published F-8 numbers, then freeze them before using them on the C608.
4. Design one controller at each of three conditions: Mach 0.50 and 0.90 with 30° sweep, and Mach 1.40 with 60° sweep. Between them, the settings would change gradually with speed and sweep (called gain scheduling). Only the three conditions are tested.
5. Test each controller with the full equations of motion, including limits on how far (20°) and how fast (60° per second) the surfaces move.

### What is measured, and why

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

**If an aircraft fails a rule:** report the failure. Do not change the settings for that aircraft only. If the settings must change, change them for both aircraft and repeat every case.

**What is estimated.** No run has a moving surface or a rotating aircraft. A moved surface is treated like the same surface at a different angle of attack, and a turning aircraft is treated as meeting the air at a slightly different angle at each place. The weight is assumed to be spread evenly through the aircraft when its resistance to turning is calculated.

## Stage 5: Measure the error

1. Run both aircraft at +2° on the fine mesh, at Mach 0.90 and Mach 1.40. For the oblique wing, use 30° sweep at Mach 0.90 and 60° at Mach 1.40. The medium runs come from Stage 4, and three of the four coarse runs come from Stage 3. This adds 5 Euler runs.
2. Calculate the error of the medium mesh from the three mesh sizes.
3. Run the same four conditions with RANS to check the friction estimate. This is 4 RANS runs.

**Pass rule:** medium-mesh error is 2% or less for lift and 5% or less for drag. Euler plus friction drag is within 10% of RANS drag. Both methods must agree on which aircraft has less drag. The mesh error must also be smaller than the difference between the two aircraft. If it is not, the study cannot say which one is better.

**If it fails:** repeat Stage 4 on the fine mesh, or correct the friction drag using the RANS results. Either change is reported.

## Stage 6: Calculate the fuel burned

1. Use one engine for both aircraft: the NASA 55-tonne supersonic concept engine (Berton et al., 2020). It is a turbofan designed for Mach 1.4 **without an afterburner**. Neither aircraft uses its real engine.
2. Make a table of the engine's thrust and fuel flow for each speed, altitude and power setting with the project's mixed-flow turbofan script (`scripts/engine_table.py`), then check it against published data. **Pass rule:** fuel used per unit of thrust is within 5% of NASA's two sea-level values and, on average, of MIT's table. Thrust is within 10% at the two sea-level points. NASA's Mach 1.4 values are used to set the engine up, so they are not a test.
3. Scale the engine once, so that the original C608 cruises at Mach 1.4 with 85% of full thrust (proposed), then use the same scaled engine for both aircraft.
4. Put each aircraft's lift and drag table, including friction and balance drag, into the RCAIDE mission program.
5. For the oblique wing, choose the sweep angle with the lowest fuel flow at each speed, using only the tested angles.
6. Fly both aircraft on the same path of 800 statute miles (1,287 km). The oblique wing starts 250 kg heavier because of its pivot: climb and accelerate, cruise at Mach 1.40, then slow down and descend.
7. Record the fuel burned and the flight time.
8. Check each flight without using RCAIDE (`scripts/check_mission.py`): engine thrust and fuel flow within 2% of the engine script, and fuel burned within 0.5% of weight lost.

**Fuel limit rule:** the X-59 is reported to carry 8,700 lb (3,946 kg) of fuel. A flight that needs more is marked **OVER FUEL CAPACITY**.

**Speed limit rule:** if an aircraft cannot reach a speed without an afterburner, it flies at the fastest speed it can hold and the result is marked **SPEED LIMITED**.

## Stage 7: Calculate the uncertainty

1. Repeat each aircraft's mission 2,000 times. Each time, randomly change the inputs within the errors measured in Stages 1, 2, 4, 5 and 6.
2. Change the engine by the same amount for both aircraft, because they share an engine.
3. Calculate the mean, standard deviation and 95% interval of the fuel difference.
4. Repeat the oblique-wing mission with pivot weights of 0, 125, 375 and 500 kg, to show how much the result depends on the 250 kg assumption.

**Conclusion rule:**

| Average saving | Whole 95% interval shows a saving? | Conclusion |
|---|---|---|
| 5% or more | Yes | Goal met |
| Less than 5% | Yes | Saves fuel, but the goal is not met |
| Any | No, it includes zero | No clear difference |
| Negative | The whole interval shows more fuel burned | Burns more fuel |

## Safety and fairness

- All simulations are done on a computer. There is no physical hazard.
- Pass rules are saved before each stage is run. Any later change is dated and explained.
- Failed, unfinished and speed-limited runs are reported, not deleted.
- Both aircraft always use the same rules and settings.

## Limitations

- Sonic boom is not measured. The C608 was shaped to be quiet, and changing its wing will change its boom.
- Pivot strength and wing bending are not tested. Bending could change the balance and control results.
- Control is tested by calculation only. The effects of moving surfaces and turning are estimated from runs of the fixed shape, and the balance point is not a published value.
- The starting weight is the builder's design limit for the X-59, not a measured weight of the C608.
- Nothing is tested above Mach 1.40.
- Both aircraft use a NASA concept engine, not the aircraft's real engine. No published table was found that covers it from takeoff speed to Mach 1.4, so the table is calculated. Between Mach 0.5 and Mach 1.4 there is no published data to check it against. A correction that lowers thrust by 9% at Mach 1.4 is needed to match NASA's cruise fuel use. It is assumed to fade evenly to zero at Mach 0.5.
- The C608 exhaust settings are published only for Mach 1.4. Other speeds use the same ratios to the oncoming air, which is an assumption. The small cabin-air intake is closed on both aircraft.
- Friction is a smooth-skin, fully turbulent estimate.
- The F-8 fuselage is approximated, and the F-8 wing is above the body while the study's wing is below it.

## References

Alag, G. S., Kempel, R. W., Pahle, J. W., Bresina, J. J., & Bartoli, F. (1986). *Model-following control for an oblique-wing aircraft* (NASA TM-88269). https://ntrs.nasa.gov/citations/19860020395

Berton, J. J., Huff, D. L., Geiselhart, K. A., & Seidel, J. A. (2020). *Supersonic technology concept aeroplanes for environmental studies* (AIAA 2020-0263). https://ntrs.nasa.gov/citations/20200000513

Celik, I. B., Ghia, U., Roache, P. J., Freitas, C. J., Coleman, H., & Raad, P. E. (2008). Procedure for estimation and reporting of uncertainty due to discretization in CFD applications. *Journal of Fluids Engineering, 130*(7), 078001. https://doi.org/10.1115/1.2960953

Clarke, M. A., Guidotti, M., Shekar, S. S., Molloy, A., Boggan, C., & Guerrero, Y. N. (2026). RCAIDE: A multidisciplinary analysis toolbox for aircraft design and flight simulation. *Aerospace Science and Technology, 177*, 112328. https://doi.org/10.1016/j.ast.2026.112328

Kennelly, R. A., Jr., Carmichael, R. L., Smith, S. C., Strong, J. M., & Kroo, I. M. (1999). *Experimental aerodynamic characteristics of an oblique wing for the F-8 OWRA* (NASA/TM-1999-209579). https://ntrs.nasa.gov/citations/20050243387

Lockheed Martin. (n.d.). *X-59 product card*. https://www.lockheedmartin.com/x59

McBride, B. J., Zehe, M. J., & Gordon, S. (2002). *NASA Glenn coefficients for calculating thermodynamic properties of individual species* (NASA/TP-2002-211556). National Aeronautics and Space Administration.

MIT Laboratory for Aviation and the Environment. (2025). *pyNA: Python noise assessment* (Commit 7afcfd4) [Computer software and data]. GitHub. https://github.com/MIT-LAE/pyna

Peahl, D. L., Kolkailah, F., & Sandlin, D. R. (1986). *A survey of handling qualities criteria and their applications to high performance aircraft* (NASA grant NCC2-338). https://ntrs.nasa.gov/citations/19860021266

SAE International. *AS94900: Aerospace – Flight control systems – Design, installation and test of piloted military aircraft, general specification for*.

Schmitt, V., & Charpin, F. (1979). Pressure distributions on the ONERA-M6-wing at transonic Mach numbers. In *Experimental data base for computer program assessment* (AGARD AR-138).

U.S. Department of Defense. (1980). *MIL-F-8785C: Flying qualities of piloted airplanes*.

## Appendix A: Pilot tests on a personal computer

These runs were done on 17 and 18 December 2026 on an 8-core laptop, mostly on coarse meshes, to find mistakes in the scripts. **They are not results of the experiment**, and no conclusion about either aircraft may be drawn from them. They are listed so that every problem found is on record.

### ONERA M6 wing (Stage 1 method)

| Mesh | Cells | Lift | Drag | Average pressure error away from the shock |
|---|---|---|---|---|
| Coarse | 203,781 | 0.2843 | 0.01069 | 0.080, PASS |
| Medium | 522,671 | 0.2784 | 0.01049 | 0.066, PASS |
| Fine | 1,379,700 | 0.2852 | 0.01073 | 0.061, PASS |

*Correction:* the first version of these pressure errors (0.095, 0.080, 0.075) was wrong, because the comparison script misread how SU2 scales pressure. The script was fixed the same day and now checks that the pressures add up to SU2's own lift and drag.

**The mesh-error rule FAILED:** 19% for lift (limit 2%) and 13% for drag (limit 5%). Lift goes down and then up as the mesh gets finer, so the method cannot estimate the error properly. The actual spread between the three meshes is 2.4% for lift and 2.3% for drag. The cause is the shock wave: it becomes sharper and moves backward on each finer mesh, from about 53% to 55.5% of the chord at mid-span. The three meshes are therefore still too coarse for this test. The extra-fine mesh was added to the experiment because of this.

### F-8 oblique-wing aircraft (Stage 2 method)

Two coarse-mesh runs at Mach 1.40 and 60° sweep:

| Angle | Lift: simulation / tunnel | Difference (limit 0.03) | Drag at the same lift (limit 10%) |
|---|---|---|---|
| 0.06° | 0.072 / 0.033 | +0.039, **FAIL** | 8.8% low, PASS |
| 1.99° | 0.183 / 0.136 | +0.047, **FAIL** | 10.5% low, **FAIL** |

The wing's mounting angle is not the cause: at 65° sweep the model gives 0.02° of incidence and 9.97° of bank, and NASA's report says 0.0° and 10°. The extra lift is on the rear half of the wing. The likely cause is missing friction, because slow air collects on that half of a real oblique wing. This is not proven. The other possible causes are the coarse mesh and the approximate body. The medium and fine runs will test the mesh, and a friction run on AWS would test the main explanation.

### Engine table (Stage 6 method)

RCAIDE's own model was tried first. It has two separate, narrowing nozzles, while NASA's engine mixes its exhaust in one nozzle, and its fuel use was 24% too high. Fuel use within 1% at all of these checks, PASS. Sea-level thrust 9% low when standing still, PASS, and 11% low at Mach 0.25, **FAIL**. That point is a takeoff speed, which this study does not fly. Three versions were needed after RCAIDE's model failed. Every attempt is saved in `results/engine/`.

### C608 (Stages 3 to 4B methods)

Pilot runs of both aircraft at Mach 1.40 are in progress.
