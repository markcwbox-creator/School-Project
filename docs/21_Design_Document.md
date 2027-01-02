# Simulated Fuel Burn of an Oblique-Wing Version of NASA's C608 Supersonic Aircraft With a Wing That Pivots in Flight

==DRAFT of 1 January 2027, written by Claude from the project's own files. Every yellow passage needs a decision or a check before this is handed in. Delete this line at the end.==

# 1. Problem and approach rationale

A supersonic aircraft needs two different wings. At low speed a long, straight wing makes lift with little drag. Near and above the speed of sound a swept wing makes less drag. Most aircraft have a fixed wing, which is a compromise between the two. An oblique wing is one straight wing that turns on a pivot, so one side points forward and the other points back. It can be straight when the aircraft is slow and swept when it is fast. This study tests whether that saves fuel on one supersonic aircraft, in simulation.

**What is known.** Oblique wings are not a new idea. NASA flew one, the AD-1, between 1979 and 1982, and later tested oblique wings for its F-8 research aircraft in wind tunnels (Liu et al., 2026, Section 1). In those F-8 tests, the best sweep rose with speed: 30° at Mach 0.80, 45° at Mach 0.95 and 60° at supersonic speeds up to Mach 1.40 (Kennelly et al., 1999, pp. 7–8). A recent simulation of another oblique-wing aircraft found the best lift-to-drag ratio at 30° at Mach 0.85 and at 60° at Mach 1.40 (Liu et al., 2026, Section 5). The results do not all agree. At Mach 0.95, one NASA test found little or no gain over an ordinary swept wing of the same sweep, aspect ratio and profile, although thicker, curved profiles had done much better in earlier tests (Hopkins & Yee, 1977, abstract).

==CHECK, you have read these three and Claude could not open them: Ma and Elham (2024) review ways to design wings with a high aspect ratio. Xu et al. (2023) optimize how a variable-sweep aircraft changes its wing to cruise efficiently. Sun et al. (2026) shape an oblique wing for transonic and supersonic flight, reducing drag and sideways turning together. Add one finding and its page for each.==

**The gap.** These studies report lift, drag and stability, not fuel. ==CHECK against the three papers above: None of the sources read for this study compares the fuel burned over a whole flight by the same supersonic aircraft with its original wing and with an oblique wing.== This study makes that comparison.

**Why the C608.** The C608 is an early design of NASA's X-59. NASA published its complete outside shape for a workshop (Park & Carter, 2021), so anyone can repeat the study with the same aircraft.

**Why nothing faster than Mach 1.40.** The NASA engine data used here stop at Mach 1.4 (Berton et al., 2020), and the C608's engine intake loses pressure faster above its design speed (Castner et al., 2018). Fuel results above Mach 1.40 would be guesses.

# 2. Hypothesis and design goals

**Hypothesis.** The oblique-wing C608 will burn at least 5% less fuel than the original C608 over the same simulated flight of 800 statute miles with 200 kg of cargo, not counting takeoff and landing.

**Why it should.** In level flight the engine must match the drag, so less drag at the same lift means less fuel. Two effects should lower the drag:

- **Less drag from making lift.** Long, slender wings have less of this drag, called induced drag, than short, wide ones (NASA Glenn Research Center, n.d.). The original C608's wing has an aspect ratio of about 1.4 (span 8.99 m, area 57.7 m² measured through the body). The oblique wings tested go up to 20.
- **Less drag from shock waves.** Turning the wing delays the drag rise near the speed of sound. On NASA's F-8 model at Mach 0.80, turning the wing from 0° to 45° raised the best lift-to-drag ratio from 9.0 to 13.8 (Graham et al., 1973, p. 5).

Two effects work against it. Turning the wing also lowers its effective aspect ratio (Liu et al., 2026, Section 3.5), and the oblique version carries a strut and a pivot that weighs 250 kg. The result could go either way, and a result against the hypothesis will be reported the same way as a result for it.

**Why 5%.** Two reasons set the number, and neither comes from this study's own test runs.

*It is a saving that matters.* Winglets, a wing change that airlines have bought for thousands of Boeing aircraft, save 4 to 6% of fuel according to their maker, as reported by NASA (National Aeronautics and Space Administration, 2010). An oblique wing adds a pivot, a strut and a more complex control system. It should save at least as much as that simpler change to be worth considering, so the middle of that range is the goal. This is a yardstick for usefulness, not a prediction: those are subsonic airliners.

*It can be told apart from error.* The number must be larger than the error of the study. If every drag mesh error meets the 1% goal, the expected 95% uncertainty of the fuel difference is about ±3.5%. If the errors are 3%, it is about ±7%, and a 5% saving could not be shown. With ±3.5%, the measured saving must be about 8.5% or more to support the hypothesis. These are planning estimates. They count drag errors only. The C608's high-resolution meshes are coarse to fit the budget, so the real uncertainty will probably be larger. They also assume that fuel changes in step with drag, and that the low- and high-resolution drag errors of the two aircraft differ by 2 points. The real uncertainty is calculated in Stage 7.

**Design goals**

| Goal | Limit | Checked in |
|---|---|---|
| Fly the whole mission on the same engine as the original, without an afterburner | Holds Mach 1.40; if not, it is marked CANNOT REACH MACH 1.40 and flown slower | Stage 6 |
| Fly level at every speed of the mission | Lift equals weight at an angle of attack from −2° to +4° | Stages 3, 4 |
| Balance the aircraft's turning with its control surfaces | Goal: 50% of any control's limit or less (assumption). More than 20° of movement: that sweep is never used | Stages 4, 4B |
| Stay stable with automatic control | Gain margin at least 6 dB and phase margin at least 45° | Stage 4B |
| Keep pitch and bank apart | Bank changes by 5° or less during a 2° pitch command | Stage 4B |
| Cross the speed of sound | Level, balanced flight at Mach 0.95, 1.05 and 1.10 | Stage 4B |
| Stay within the fuel tank | 3,946 kg or less | Stage 6 |

# 3. Variables and controls

**Main independent variable:** the aircraft, either the original C608 or the oblique C608.

| Other variables changed on purpose | Levels |
|---|---|
| Mach number, each with its altitude | 0.40 and 0.50 (3,000 m); 0.80 (6,000 m); 0.90, 0.95, 1.05 and 1.10 (11,000 m); 1.20 (13,700 m); 1.40 (16,215 m) |
| Sweep of the oblique wing | 0°, 15°, 30°, 45°, 60°, depending on the speed |
| Angle of attack | −2°, 0°, +2°, +4° |
| Aspect ratio of the oblique wing | 0.5, 1, 2, 3, 4, 5, 6, 7, 8, 8.5, 9, 9.5, 10, 10.5, 11, 11.5, 12, 13, 14, 16, 18, 20 |
| Pivot position | 50%, 60% and 75% of the center chord, measured from the back edge |
| Wing shape | 2 airfoils, 2 outlines, 3 twists, 3 mounting angles, changed one at a time |
| Sideslip | 0°, and 2° for the control study |

Sweep is the angle between the wing and a line straight across the body. At 0° the wing is straight across. As the sweep grows, the right side moves forward. Aspect ratio is the wingspan squared divided by the wing area, at 0° sweep. The aspect ratio, pivot and shape are chosen in Stage 3 and then stay the same.

**Dependent variable:** the fuel burned by each aircraft on the flight, in kilograms. The main result is the difference in percent:

fuel difference = (oblique fuel − original fuel) ÷ original fuel × 100%

Negative means the oblique version burned less.

**Baseline:** the original C608, flown through the same steps as the oblique version.

**Positive controls (known answers):** the ONERA M6 wing (Schmitt & Charpin, 1979) and NASA's F-8 oblique-wing model (Kennelly et al., 1999). Both were measured in wind tunnels, so the simulation must match them before it is used on the C608.

**Checks on the setup:** one run is repeated and must agree within 0.1%. Two extra runs replace the streamlined strut with a plain round post, to show how much the strut matters.

| Held the same for both aircraft | Value |
|---|---|
| Body, tails and engine intake | NASA's C608 shape; only the wing is replaced |
| Wing skin area | 92.4 m², the same as the original wing's. The span changes with the aspect ratio |
| Reference area and length | 74.32 m² and 27.432 m |
| Payload | 200 kg of cargo |
| Starting weight | 11,340 kg including cargo (Lockheed Martin, n.d.). The oblique version is 250 kg heavier, for the pivot |
| Engine | NASA's 55-tonne concept engine (Berton et al., 2020), sized once so the original cruises at Mach 1.40 with 85% of full thrust; no afterburner |
| Air | U.S. Standard Atmosphere, 1976 (National Oceanic and Atmospheric Administration et al., 1976); no wind |
| Flight | 800 statute miles (1,287 km): climb from Mach 0.50 at 3,000 m to Mach 1.40 at 16,215 m, cruise, and descend to Mach 0.50 at 3,000 m |
| Mesh rules | The same size rules for every aircraft; cells 1.4, 1.2, 1 and 1 ÷ 1.4 times the medium size for the coarse, between, medium and fine meshes |
| Solver, low resolution | SU2 8.6.0, no friction (Euler), JST scheme, fixed step size (CFL) 10, at most 3,000 steps |
| Solver, high resolution | SU2 8.6.0, RANS with the Spalart-Allmaras turbulence model, JST scheme, step size (CFL) 5 to 100, at most 20,000 steps |
| When a run is finished | Lift and drag change by less than 0.000001 per step, averaged over 200 steps (low) or 500 (high). Flow error down at least 2.7 orders (low) or 4 (high). These are the C608 rules; step 24 has the others |

# 4. Procedure

The full procedure has 95 numbered steps. Each step lists its software, input, output file and what it optimizes. ==Attach `Full_Procedure.pdf` here; it also holds the run matrix with every run on its own row.== This is its outline:

| Stage | What happens | Runs on PC | Runs on AWS | Must pass before the next stage |
|---|---|---|---|---|
| 0 | Install and test the software | – | – | SU2's example and all 11 RCAIDE checks pass; friction formula within 3%; fuel use within 5% |
| 0B | Fly 8 setup runs on each computer | 8 | 8 | The computers agree |
| 1 | ONERA M6 wing against measured pressures | 5 | 5 | Agreement within the combined uncertainty; drag mesh error 1% or less |
| 2 | F-8 oblique-wing model against measured forces | 11 | 7 | Same rule, for lift and drag |
| 2B | Low against high resolution on both C608 versions, at Mach 0.90 and 1.40 | 23 | 8 | Same rule, and no unfair error between the two aircraft |
| 3 | Shape and choose the oblique wing | 204 | 0 | The wing flies level, can be balanced and has the least drag at Mach 1.40. Within 2%, the least drag at Mach 0.90 decides |
| 4, 4B | Fly both aircraft at every speed; balance and control | 175 | 0 | The repeated run agrees within 0.1% |
| 5 | Check the chosen wing at high resolution; last, both aircraft at Mach 1.05 | 4 | 6 | Same rule as Stage 2B |
| 6 | Turn drag into fuel burned | – | – | A second fuel calculation agrees: 2% for thrust and fuel flow, 0.5% for total fuel |
| 7 | Work out the uncertainty and the conclusion | – | – | – |

There are 448 flow runs in Stages 1 to 5: 422 on the PC and 26 on AWS. At least four mesh levels are used to measure the mesh error (Eça & Hoekstra, 2014). A failed check sends the work back to fix and repeat that stage. This is the iterative workflow with benchmarks. Repeating a run many times would add nothing, because SU2 gives the same answer each time.

**From drag to fuel.** RCAIDE (Clarke et al., 2026) flies both aircraft through nine parts: four climbs, one cruise and four descents. At each moment it finds the angle where lift equals weight, reads the drag from that aircraft's table, sets the thrust needed to match the drag, climb and speed up, reads the fuel flow from the engine table, and takes the burned fuel off the weight.

==WAITING for the mentor: steps 24, 43, 45, 46 and 90 are marked DRAFT in the procedure.==

# 5. Materials, vendors and safety

| Item | Version | Source | License | Use |
|---|---|---|---|---|
| SU2 (Economon et al., 2016) | 8.6.0 | github.com/su2code/SU2 | LGPL-2.1 | Airflow |
| Gmsh (Geuzaine & Remacle, 2009) | 4.15.2 | pypi.org/project/gmsh | GPL-2.0-or-later | Shapes and meshes |
| RCAIDE-LEADS (Clarke et al., 2026) | 2.5.1 | pypi.org/project/RCAIDE-LEADS | AGPL-3.0 | Flight and fuel |
| Python (Python Software Foundation, n.d.) | 3.13 | python.org | PSF-2.0 | Runs the scripts |
| NumPy, SciPy, pandas, Matplotlib, Pillow | In the materials list | pypi.org | Open source | Math, tables, graphs |
| Docker Desktop and Docker Engine (Docker, Inc., n.d.) | Recorded at setup | docker.com | Desktop: free for education; Engine: Apache-2.0 | The same software setup on every computer |
| Git | Recorded at setup | git-scm.com | GPL-2.0 | History of every change |
| Project scripts, written with Claude (Anthropic, 2026) | Git commit | github.com/markcwbox-creator/School-Project | – | Connect the programs |
| C608 shape (Park & Carter, 2021) | v5 | lbpw-ftp.larc.nasa.gov | U.S. government | Both aircraft |
| ONERA M6 and F-8 wind-tunnel data | – | NASA Glenn; ntrs.nasa.gov | U.S. government copies | Validation |

==Attach `Materials.pdf` here. It has the full addresses, every package version and the computers.==

**Computers.** A PC with an 8-core Intel i9-10885H processor, 32 GB of memory and Windows 11 does the low-resolution runs. One rented AWS computer (c7a.16xlarge: 64 virtual processors, 128 GB of memory) does the high-resolution runs.

**AWS cost.** The budget is **$1,000 at most, with a target of $600 or less and a final stop at $700**. The 26 AWS runs are estimated at $380 to $1,450, most likely about $740. With F-8 meshes one level coarser (document 22) it is $280 to $1,050, most likely about $540. The F-8 mesh levels are fixed in writing after the timing test and before Stage 1. Spending stops at $600 for a new decision, and no run starts that could pass $700. No AWS run has been timed, so setup run 8 in Stage 0B is timed first and the estimate is redone before any larger AWS stage. Prices must be checked on AWS's own page.

**Physical safety.** There are no chemicals, living things or lab waste, so no safety data sheets or disposal plan are needed. The remaining hazards are small:

- **Electricity and heat:** the PC runs for weeks. It stays on a hard surface with clear vents, on a grounded outlet, away from liquids and bedding. A swollen, hot or damaged laptop battery means stop, unplug and do not use it.
- **Long computer work:** regular breaks, and the screen at eye level.

**Digital safety.**

- Software comes only from official sites, and its fingerprint (SHA-256) is checked.
- No passwords or keys are stored in the project.
- A spending alert is set before the first AWS run, and the AWS computer is stopped after each stage and deleted at the end.
- Results are backed up to GitHub, and files over 100 MB to the school Google Drive.

# 6. Statistical approach

**One data point** is one finished flow run: the lift and drag of one aircraft at one speed, angle and sweep. The 448 runs feed the lift and drag tables. The tables give two final numbers: the fuel burned by each aircraft. SU2 has no random part, so these are not random samples. Standard error bars and a t-test would not mean anything here.

**Describing the data.** At each of the 9 speeds, the two aircraft are compared as a pair: same speed, height and level flight. The report gives the drag difference in percent for each pair, and the mean, median, standard deviation, smallest and largest of the 9 differences. Mach 0.40 is shown but is not used for fuel. The pairs are not independent, because neighboring speeds share the same wing and mesh rules, so no significance test is run on them.

**Testing the hypothesis.** The comparison method is the law of propagation of uncertainty, one input at a time (Taylor & Kuyatt, 1994, Section 5.1):

1. Each known error (mesh, lift, drag, engine and weight) is turned into one standard deviation, using the study's own checks.
2. Each input is moved up and down by one standard deviation, and the flight is flown again: 26 flights. An error that both aircraft share moves both of them.
3. Half the change in the fuel difference is that input's share.
4. The shares are squared, added and square-rooted to give the combined uncertainty. Twice that is the 95% uncertainty U.

This assumes that the fuel difference changes in a straight line with each error. Comparing the rise with the fall checks that.

| 95% interval of the fuel difference (y − U to y + U) | Conclusion |
|---|---|
| All of it at or below −5% | Hypothesis supported: saves at least 5% |
| All below zero, but not all at or below −5% | The oblique wing burns less fuel; a saving of 5% is not shown |
| Includes zero | No clear difference |
| All above zero | The oblique wing burns more fuel; hypothesis not supported |

If the two aircraft cannot cruise at the same speed, the comparison is reported as not like-for-like. If a mesh error is above its limit, no fuel difference smaller than the uncertainty is claimed.

**Graphs:** fuel burned by each aircraft; the fuel difference with its 95% interval; the drag difference at each speed; and each error's share of the uncertainty. A violin plot is not used, because each aircraft has one fuel number and not a spread of them. No Gaussian-process model is used.

# 7. Error, uncertainty and bias

| Source of error | Type | How it is measured | Limit or expected size |
|---|---|---|---|
| Mesh cells are not infinitely small | Numerical | Four or more meshes (Eça & Hoekstra, 2014) | Drag 1% or less; ==up to 3% with the mentor's permission== |
| Run not fully settled | Numerical | Finishing rule, Section 3 | 0.000001 change per step; ==the averaging rule waits for the mentor== |
| No friction in the low resolution, plus a friction formula | Model | Compared with the high resolution at the same lift | Within the combined uncertainty |
| High-resolution mesh error of the C608 | Numerical | Not measured: borrowed from the F-8 oblique-wing model | Assumption; stated with the result |
| Speeds without a high-resolution check of the C608 (Mach 0.50, 0.80, 0.95, 1.10, 1.20) | Model | F-8 wind-tunnel tests at Mach 0.80 and 1.20 only | Stated with the result |
| Turbulence model | Model | Compared with wind-tunnel pressures and forces | ONERA pressures ±0.02 plus mesh error |
| Mesh shape differs from the real shape | Geometry | Skin area and volume compared | 0.5% or less |
| The C608 is an early design, not the finished X-59 | Geometry | Not measured | The result applies to the C608 only |
| Engine fuel flow | Input | Compared with MIT's published engine table | 1.8% (one standard deviation) |
| Weight | Input | Error of NASA's weight method (Horvath & Wells, 2018) | 4% (one standard deviation) |
| Pivot weight is a guess | Input | Flown again with 0, 125, 375 and 500 kg | 250 kg in the main result |
| Extra drag from balancing the aircraft | Model | Added from the control-surface movement | Included in every drag table |
| The wing does not bend, and every wing weighs the same | Assumption | Not measured | Probably favors long wings; stated with the result |
| Takeoff, landing and wind left out | Assumption | Not measured | Stated with the result |

**Checking against known results measures the error; it does not remove it.** The validation errors are reported next to the 5% threshold. An error in the oblique wing only would be the most harmful, because it would look like a real difference. For that reason Stage 2 uses a real oblique-wing wind-tunnel test, and Stage 2B checks whether the two aircraft have different errors.

**Equal treatment.** Both aircraft use the same mesh rules, solver settings, finishing rule, engine, balance point and flight.

**Avoiding bias.** The pass rules are written before the runs and are not loosened afterward. Every failed or left-out run is kept and reported. Practice tests made while designing the study are not counted as results. They were seen before the final rules were written, and the report will say so.

**Checking AI-written scripts.** The mesh-error and friction scripts must reproduce known answers in Stage 0. The fuel is calculated a second time without RCAIDE. The control method is tested on NASA's published F-8 equations. All scripts are plain text that anyone can read.

# 8. Feasibility and scope

**Time.** These are running times measured on the PC in design tests, plus about 5 days to build the Stage 3 and 4 meshes. They assume AWS is not the slow part. The backup's limit of 65 days (step 44) is just above the 56 to 63 days estimated for Stages 3 and 4 on one PC, so no runs are expected to be removed.

| Step | This PC alone, backup (between) mesh | Four similar computers, medium mesh |
|---|---|---|
| Setup, Stages 0 and 0B | 1 week | 1 week |
| Stages 1 and 2 | 1 week | 1 week |
| Stage 2B | 1 to 2 weeks | 1 week |
| Stages 3 and 4 | 9 to 10 weeks | about 4 weeks |
| Stages 5 to 7 | 1 to 2 weeks | 1 to 2 weeks |
| Analysis and writing | 3 weeks | 3 weeks |
| **Total** | **about 16 to 19 weeks** | **about 11 to 12 weeks** |

Starting on 11 January 2027, that means finishing between about 3 May and 24 May on one PC, or between about 29 March and 5 April with four computers. ==CHECK your school's deadline and quarter dates. DECIDE whether you can borrow computers.==

**Core version (needed for the answer):** Stages 0 to 7 with both aircraft.

**Dropped if the AWS money runs out:** the two Mach 1.05 runs.

**Dropped first if time runs short, in this order:** Mach 0.40 (17 runs, not used for fuel), then aspect ratios 0.5, 1, 16, 18 and 20 at Mach 0.90 (20 runs).

**Not in this study:** speeds above Mach 1.40, takeoff and landing, wing bending, and real flight.

| Skill to build | Milestone | How it is checked |
|---|---|---|
| Read the Python scripts | Explain `mesh_error.py` and `fly.py` line by line before Stage 1 | The mentor picks lines and asks |
| Judge a mesh and a finished run | Pass or fail the 8 setup runs by hand | Compare with `verify_setup.py` |
| Follow drag to fuel | Work out the fuel for one minute of cruise by hand | Within 2% of RCAIDE |
| Use AWS safely | Start, stop and set a spending alert | The alert email arrives |

# 9. Works cited

Anthropic. (2026). *Claude* (Opus 5.5 and Opus 5.6) [Large language model]. https://claude.ai

Berton, J. J., Huff, D. L., Geiselhart, K., & Seidel, J. (2020). *Supersonic technology concept aeroplanes for environmental studies* (AIAA 2020-0263). AIAA Scitech 2020 Forum. https://doi.org/10.2514/6.2020-0263

Castner, R., Simerly, S., & Rankin, M. (2018). *Supersonic inlet test for a quiet supersonic transport technology demonstrator in the NASA Glenn 8- by 6-foot supersonic wind tunnel* (NASA/TM-2018-219956). National Aeronautics and Space Administration. https://ntrs.nasa.gov/citations/20180006432

Clarke, M. A., Guidotti, M., Sankalp Shekar, S., Molloy, A., Boggan, C., & Guerrero, Y. N. (2026). RCAIDE: A multidisciplinary analysis toolbox for aircraft design and flight simulation. *Aerospace Science and Technology, 177*, Article 112328. https://doi.org/10.1016/j.ast.2026.112328

Docker, Inc. (n.d.). *Docker Engine* [Computer software]. https://docs.docker.com/engine/

Eça, L., & Hoekstra, M. (2014). A procedure for the estimation of the numerical uncertainty of CFD calculations based on grid refinement studies. *Journal of Computational Physics, 262*, 104–130. https://doi.org/10.1016/j.jcp.2014.01.006

Economon, T. D., Palacios, F., Copeland, S. R., Lukaczyk, T. W., & Alonso, J. J. (2016). SU2: An open-source suite for multiphysics simulation and design. *AIAA Journal, 54*(3), 828–846. https://doi.org/10.2514/1.J053813

Geuzaine, C., & Remacle, J.-F. (2009). Gmsh: A 3-D finite element mesh generator with built-in pre- and post-processing facilities. *International Journal for Numerical Methods in Engineering, 79*(11), 1309–1331. https://doi.org/10.1002/nme.2579

Graham, L. A., Jones, R. T., & Summers, J. L. (1973). *Wind tunnel tests of an F-8 airplane model equipped with an oblique wing* (NASA TM X-62,273). National Aeronautics and Space Administration. https://ntrs.nasa.gov/citations/19730024241

Hopkins, E. J., & Yee, S. C. (1977). *A comparison of the experimental aerodynamic characteristics of an oblique wing with those of a swept wing* (NASA TM X-3547). National Aeronautics and Space Administration. https://ntrs.nasa.gov/citations/19770021142

Horvath, B. L., & Wells, D. P. (2018). Comparison of aircraft conceptual design weight estimation methods to the Flight Optimization System. In *2018 AIAA Aerospace Sciences Meeting* (AIAA 2018-2032). American Institute of Aeronautics and Astronautics. https://ntrs.nasa.gov/citations/20190000431

Kennelly, R. A., Jr., Carmichael, R. L., Smith, S. C., Strong, J. M., & Kroo, I. M. (1999). *Experimental aerodynamic characteristics of an oblique wing for the F-8 OWRA* (NASA/TM-1999-209579). National Aeronautics and Space Administration. https://ntrs.nasa.gov/citations/20050243387

Liu, Z., Sun, H., Zhang, H., Li, J., & Fu, W. (2026). Aerodynamic effects of the oblique angle and the asymmetric leading-edge sweep on an oblique-wing aircraft. *Aerospace, 13*(1), Article 91. https://doi.org/10.3390/aerospace13010091

Lockheed Martin. (n.d.). *X-59 quiet supersonic technology X-plane* [Product card]. https://www.lockheedmartin.com/content/dam/lockheed-martin/aero/documents/quietSuperSonic/P22-01661%20Product%20Card%20X-59.pdf

Ma, Y., & Elham, A. (2024). Designing high aspect ratio wings: A review of concepts and approaches. *Progress in Aerospace Sciences, 145*, Article 100983. https://doi.org/10.1016/j.paerosci.2024.100983

NASA Glenn Research Center. (n.d.). *Induced drag coefficient*. https://www.grc.nasa.gov/www/k-12/VirtualAero/BottleRocket/airplane/induced.html

National Aeronautics and Space Administration. (2010). Winglets save billions of dollars in fuel costs. In *Spinoff 2010*. https://spinoff.nasa.gov/Spinoff2010/t_5.html

National Oceanic and Atmospheric Administration, National Aeronautics and Space Administration, & United States Air Force. (1976). *U.S. standard atmosphere, 1976* (NOAA-S/T 76-1562; NASA-TM-X-74335). U.S. Government Printing Office.

Park, M. A., & Carter, M. B. (2021). *Nearfield summary and analysis of the third AIAA sonic boom prediction workshop C608 low boom demonstrator* (AIAA 2021-0345). AIAA Scitech 2021 Forum. https://doi.org/10.2514/6.2021-0345

Python Software Foundation. (n.d.). *Python* (Version 3.13) [Computer software]. https://www.python.org/

Schmitt, V., & Charpin, F. (1979). Pressure distributions on the ONERA-M6-wing at transonic Mach numbers. In *Experimental data base for computer program assessment* (AGARD AR-138). Advisory Group for Aerospace Research and Development.

Sun, H., Zhang, H., Wei, Z., & Li, J. (2026). Aerodynamic shape design of oblique wing for transonic/supersonic conditions: Integrating coupled drag and lateral performance using the adjoint method. *Aerospace Science and Technology, 168*, Article 110841. https://doi.org/10.1016/j.ast.2025.110841

Taylor, B. N., & Kuyatt, C. E. (1994). *Guidelines for evaluating and expressing the uncertainty of NIST measurement results* (NIST Technical Note 1297, 1994 ed.). National Institute of Standards and Technology. https://nvlpubs.nist.gov/nistpubs/Legacy/TN/nbstechnicalnote1297.pdf

Xu, W., Li, Y., Pei, B., & Yu, Z. (2023). A nonlinear programming-based morphing strategy for a variable-sweep morphing aircraft aiming at optimizing the cruising efficiency. *Aerospace, 10*(1), Article 49. https://doi.org/10.3390/aerospace10010049

# 10. Revision log

| Change | Where | Criterion |
|---|---|---|
| New title naming the aircraft, the pivoting wing and the measured result | Title | 1 Title and problem |
| Problem stated first | Section 1 | 1 Title and problem |
| Every source matched both ways; duplicate removed; notes and raw links deleted; AWS paper removed (no claim used it) | Section 9 | 2 Works cited |
| Table of levels; sweep angle redefined as 0° = straight across | Section 3 | 3 Variables |
| Dependent variable in kilograms with its formula; takeoff and landing removed | Section 3 | 3 Variables |
| Controls table with real values; baseline and positive controls named | Section 3 | 3 Variables |
| One-sentence hypothesis with reasons; 10% goal replaced because its source number was wrong | Section 2 | 4 Hypothesis |
| Design goals with numbers | Section 2 | 4 Hypothesis |
| Old test table (up to Mach 2.0) replaced by the run matrix (up to Mach 1.40) | Section 4, attached procedure | 5 Procedure |
| 95 numbered steps with pass rules, run counts and drag-to-fuel steps | Attached procedure | 5 Procedure |
| VSPAERO, JSBSim, Kaggle, scikit-learn and WebPlotDigitizer removed; RCAIDE and Docker added | Sections 4, 5 | 5, 9 |
| F-8 oblique-wing test replaces the 1973 simple-body test | Sections 3, 4 | 5 Procedure |
| Standard errors and violin plot replaced by a 95% uncertainty interval and a decision rule | Section 6 | 6 Statistics |
| Error table with limits; checks of AI-written scripts; equal treatment | Section 7 | 7 Error |
| "Nobody uses oblique wings" claim replaced by what NASA tested and the real gap | Section 1 | 8 Rationale |
| AWS plan cut from 42 to 26 runs to stay under $1,000; what is no longer checked is listed | Sections 4, 5, 7 | 9 Materials, 10 Feasibility |
| Versions, sources and licenses; accurate hazards; AWS cost estimate and alert | Section 5 | 9 Materials |
| Timeline, core version, cut order and skills table | Section 8 | 10 Feasibility |
| ==Add one row for every source you opened and checked, with its page== | Section 9 | 2 Works cited |
