# Reasons behind the procedure

The procedure (document 12) holds only the steps. This document keeps the explanations and reasons that were taken out of it on 21 December 2026, so they can be used in other parts of the paper (methods, limitations, discussion). Nothing here changes a step. Full references are in document 12, "Sources (APA 7)"; the decisions are in document 16.

## The study in brief

1. **Question:** does an oblique wing make NASA's C608 (the X-59 design) burn less fuel over 800 statute miles with 200 kg of cargo, not counting takeoff and landing?
2. **Original C608:** NASA's shape, unchanged. **Oblique C608:** the same body, tails and engine, with one straight wing that turns on a pivot below the body; one side points forward and the other back.
3. **Low resolution:** SU2 without friction (Euler) on the medium mesh, plus friction drag from a formula (Van Driest II), on a personal computer. **High resolution:** SU2 with a full boundary layer (RANS, Spalart-Allmaras), on a rented AWS computer; it checks the low resolution.
4. **Four parts:** A validates the software (Stages 0, 0B, 1, 2); B qualifies the low resolution on the C608 (Stage 2B); C is the experiment (Stages 3, 4, 4B); D confirms and answers the question (Stages 5, 6, 7).

## Why an iterative workflow with benchmarks, not 30 repeats

SU2 gives the same answer every time it runs the same case, so repeats add nothing; one repeat in Stage 4 only checks this. Instead, each stage is checked against a benchmark before the next one starts: published NASA engine data (Stage 0), the same answer on both computers (Stage 0B), the ONERA M6 and F-8 wind-tunnel tests (Stages 1 and 2), the high resolution on the C608 itself (Stage 2B), and the chosen wing at high resolution (Stage 5).

## How the software fits together

Each program hands a file to the next. No number is copied by hand.

1. **Gmsh 4.15.2** (`shapes.py`, `make_mesh.py`, `make_friction_mesh.py`) reads NASA's shape files, the airfoils, the wing settings and the cell sizes in `config/design.json`, and writes the mesh and the mesh report.
2. **SU2 8.6.0** (`run_case.py`) reads the mesh, one row of the run list and the settings template, and writes `results/runs/<run ID>/`.
3. **Comparison scripts** (`compare_onera.py`, `compare_f8.py`, `mesh_check.py`, `qualify.py`, `friction_check.py`, with `mesh_error.py` and `overlap.py`) write PASS or FAIL for every check. `gate.py` lets the next stage start only when they pass.
4. **Friction** (`friction.py`) adds friction drag (Van Driest II) to every low-resolution run.
5. **Balance and control** (`control.py`, `control_design.py`) find the smallest control movements that balance the aircraft, the drag they add, and an automatic control, and check it.
6. **Wing choice** (`pick_wing.py`) writes the chosen wing (`config/winning_wing.json`).
7. **Lift and drag tables** (`aero_tables.py`) write one table per aircraft (`results/aero/Baseline.csv`, `Oblique.csv`).
8. **Engine table** (`engine_table.py`) writes thrust and fuel flow by Mach number, altitude and throttle.
9. **RCAIDE 2.5.1** (`fly.py`, in Docker) flies the 800 miles and adds up the fuel. `check_mission.py` repeats the fuel calculation without RCAIDE.
10. **Uncertainty** (`measured_errors.py`, `fly.py --sensitivity`, `uncertainty.py`) writes the fuel difference with its 95% interval (`results/mission/conclusion.json`).

## Settings

1. **Mesh rules (M1 to M8):** the NASA-hosted gridding guidelines are followed (decision D16): cells along the wing's front and back edges of about 0.1% of the local chord, and an outer boundary about 100 chords away (AIAA CFD Drag Prediction Workshop, 2008; AIAA CFD High Lift Prediction Workshop, 2009).
2. **F1:** 0.000001 is the value in SU2's own turbulent ONERA M6 tutorial (SU2 Foundation, n.d.). The definition of the test is in SU2's source code (`COutput.cpp`, version 8.6.0).
3. **F3:** 2.7 orders is below the usual 3 to 4 orders in NASA's guide, so lift and drag must also stay steady for 200 steps, which the same guide accepts (NPARC Alliance, 2021).
4. **C1:** NASA's standard for models and simulations calls a comparison favorable only if the uncertainty ranges overlap, "at a minimum" (National Aeronautics and Space Administration, 2024, Appendix E.3.4). Decided by the student on 21 December (decision D9).
5. **C2:** using the mesh error from one condition as a fraction at other conditions is an assumption, and is reported.
6. **C3:** the F-8 report says "no formal analysis of the accuracy or precision" was made (Kennelly et al., 1999, p. 11). Using 0 makes the F-8 checks harder to pass, never easier.
7. **Why a large mesh error cannot hide a problem:** it makes a comparison easier to pass, but the C608 mesh errors of both resolutions go into Stage 7 and widen the final fuel interval. A sloppy simulation ends as "no clear difference", not as a false answer.
8. **Why drag may have a mesh error of 3% at most:** see the next section.
9. **Meaning of the mesh error (E1 to E5):** the exact answer should be inside result ± uncertainty in 95% of cases (Eça & Hoekstra, 2014).

## Why the drag mesh error may be 3% at most

Decided by the student on 22 December, before any study run (decision D9). The 3% is this study's own limit. No published source gives it.

1. **A project has to set its own limit.** NASA's standard for models and simulations asks that model errors "satisfy program/project-specified requirements" and gives no number (National Aeronautics and Space Administration, 2024, Table 8). A search on 22 December found no general published limit.
2. **It is tied to the answer.** In steady level flight thrust equals drag, so cruise fuel goes up about as much as drag, in percent. Stage 7 divides each 95% mesh error by 2 and combines both resolutions, both aircraft and the coverage factor 2: 2 × √2 × √(1.5%² + 1.5%²) = 6%. So at the cap, mesh errors alone widen the fuel comparison by about ±6%. The other errors come on top. With a 10% cap it would be ±20%, and with 1% it would be ±2%.
3. **1% was the target of the closest published study, but with a much cheaper method.** Knill et al. (1996, p. 5) accepted a mesh when drag was within 1% of the value extrapolated to an endless number of cells. That was for simple bodies of revolution at Mach 2.5, with a method that marches from nose to tail and works only in fully supersonic flow. The same page says that near the speed of sound the cost rises about ten times and that their way of checking the mesh would not be feasible. This study flies complete aircraft from Mach 0.40 to 1.40.
4. **What 1% would cost here.** Mesh error shrinks with cell size to the power p, so an error 3 times smaller needs 3^(3/p) times the cells: 5 times at p = 2, and 27 times if p falls to 1, which can happen near shock waves. Every one of the 480 flow runs would grow by that much or more.
5. **The two percentages are not the same measure.** Theirs is the distance to an extrapolated value. Ours is a 95% range with a safety factor of 1.25 or 3 on top (Eça & Hoekstra, 2014). For smooth results, 3% here means an estimated error of about 2.4%.

**What this does not claim:**

- It does not claim that 3% of drag is unimportant. Knill et al. (1996, abstract) found that 2 counts of drag, on designs with 70 to 85 counts (2.4% to 2.9%), cut the range of a supersonic airliner by 120 of 5,500 nautical miles and had "a large effect". That is why the mesh error goes into the final fuel interval instead of being ignored.
- A fuel difference smaller than about 6% may therefore end as "no clear difference".
- It is not known yet whether the planned meshes reach 3%. If they do not, a finer mesh is needed. The limit is not to be raised after seeing results.

## Stage 1 and Stage 2

1. The high resolution gets its own mesh error from four boundary-layer meshes (decision D15).
2. Stage 2, low fails and high passes: the missing boundary layer or the mesh is the cause. Both fail: the shape, angle or reference values are wrong. High fails and low passes: the low resolution may be right by luck.
3. Stage 2 pitching slope is reported, not judged, because nothing measures its uncertainty. The lift-slope rule assumes the lift mesh error, as a fraction, also applies to the slope.

## Stage 2B

1. **Hard cases:** Mach 1.05 because shock waves are hard to predict near the speed of sound; +4° because the boundary layer may leave the skin; aspect ratios 1 and 20 because they are near both ends of what Stage 3 tests. **Regular flight:** the speeds of the 800-mile flight. **Mesh test:** the high resolution's own mesh error (decision D15).
2. **Why the gap is the most important rule:** the study compares the two aircraft.
3. **Why comparing with a slower model is allowed:** NASA's simulation standard says the thing a model is compared with "can be the results obtained from a higher-fidelity" model (National Aeronautics and Space Administration, 2024, Appendix E.3.4).
4. **What the low resolution is compared with.** No wind-tunnel drag of the C608 is used, so there are two links: the high resolution is compared with reality in Stages 1 and 2 (ONERA M6, F-8); the low resolution is compared with the high resolution on the C608 itself in Stage 2B.
5. **Why the 6 mesh-test runs of the high resolution are not judged:** they are on other meshes than the study uses. They measure the high resolution's mesh error, which is then used to judge the other runs.
6. **Limit of this method:** it shows that the two resolutions agree on the C608. It does not prove that either one matches a real C608. The high resolution's own mesh error is measured at Mach 1.40 only, and used as a fraction elsewhere.
7. **Failure at Mach 0.90 or 1.40:** the low resolution has failed for the whole study, because every wing is chosen at these speeds. **Lift fails but drag at the same lift passes:** fuel is hardly affected.
8. **Never mixing resolutions at one speed:** otherwise a difference between the aircraft could be a difference between the methods.
9. **Time check:** Mach 0.40 is removed first because no fuel result uses it.

## Stage 3

1. Mounting angles of 2° and 4°: no source gives these; they are tested because the C608 has a different body from the F-8.
2. The 60% pivot is 40% from the front, the pivot of both the 1973 and 1999 NASA F-8 oblique wings (Graham et al., 1973; Kennelly et al., 1999).
3. Mach 0.90 and 30° sweep are added for aspect ratio because induced drag is a larger part of the total there. Longer wings should have a smaller K (NASA Glenn Research Center, n.d.-a). At Mach 1.40, K includes wave drag from lift, so it is not induced drag alone.
4. **2% tie:** the spread of total drag between CFD codes on fine meshes in NASA's statistics of the Drag Prediction Workshop (Morrison & Hemsch, 2007, p. 55-14).
5. **Same structural weight for every wing (simplification):** a longer wing would really be heavier. This shows the largest possible benefit of longer wings. Report it as a limitation.

## Stage 4

1. **Nothing faster than Mach 1.40** (decision D17): the X-59's maximum is Mach 1.6, but above Mach 1.4 the engine model has no NASA data (Berton et al., 2020), the C608 intake loses pressure quickly (Castner et al., 2018), and the real X-59 needs its afterburner. Fuel results there would be extrapolated.
2. **Repeat run:** SU2 has no random part, so the repeat only checks that the setup is consistent.
3. **Mach 0.40:** reported but not used for fuel, because the flight leaves out takeoff and landing; it starts and ends at Mach 0.50.
4. **Mach 0.40 flies last** because no fuel result uses it.

## Stage 4B

1. **Margins:** 6 dB and 45° are the military rule MIL-F-9490D, as stated by Mansur et al. (2009). NASA's civil supersonic transport program used the same 6 dB requirement (Nagaraja et al., 1998). No civil or NASA source for 45° was found.
2. **Damping, frequency and roll time:** MIL-F-8785C, Level 1, cruise (U.S. Department of Defense, 1980). The FAA's transport rules give no numbers (14 CFR 25.181). NASA tested military flying-qualities criteria against SR-71, XB-70 and YF-12 supersonic flight data and found the criteria used for its civil supersonic transport design conservative (Cox & Jackson, 1997).
3. **Balance at 50% of a control's limit (stated assumption that needs more evidence):** no published number was found. The only one found is from a military draft standard (up to 75% of roll control in sideslip), and military standards are not civilian ones. The FAA's transport rules require that the aircraft can be trimmed and stays controllable when out of trim, including the largest mistrim the autopilot can hold in high-speed cruise (14 CFR 25.161 and 25.255(a)(2)), but give no share of control. The FAA's flight test guide asks for roll rates adequate for safety "without excessive control force or travel", also with no number (Federal Aviation Administration, 2018, AC 25-7D, pp. 5-20 and 5-23).
4. **Pitch-to-bank 5°:** in NASA's piloted F-8 oblique-wing simulation, pitch pulses that changed bank by 4° to 5° caused only minor handling problems (Kempel et al., 1988, pp. 10–11). That study had pilots; this one has automatic control.
5. **Sideways push:** in the same simulation, "all participating pilots objected to the high levels of lateral acceleration encountered in pitch maneuvers", caused mainly by side force changing with angle of attack (Kempel et al., 1988, abstract). No published limit was found, so it is reported for both aircraft, not judged.
6. **Other failed control rules** do not change the fuel numbers, because they use only the balance drag.

## Stage 5

1. A failure means the wing choice was made with results that are not accurate enough for this wing.

## Stage 6

1. **No afterburner, and the engine is never made larger to rescue a flight** (decision D8).
2. **Why the tables are never read across a speed the aircraft cannot hold:** the value between two speeds is a straight line between them. If the aircraft cannot fly level at a speed in between, that line describes a flight that is not possible.
3. The intake loss comes from NASA's wind-tunnel measurement of the real C608 intake (Castner et al., 2018). The standard military formula is used only to check the engine model against NASA's and MIT's engines, which were not behind this intake.

## Stage 7

1. **Why not thousands of random flights (Monte Carlo):** a Monte Carlo study would fly each aircraft about 2,000 times, 4,000 flights, against 26 here. NIST's guidelines give the root-sum-of-squares method as the usual way to combine uncertainties, and allow other documented methods as equivalents (Taylor & Kuyatt, 1994, section 5.1). This method also shows, input by input, how much each error moves the answer, which can be checked by hand (decision D18).
2. **Its limit:** it assumes the answer changes in a straight line with each error (Taylor & Kuyatt, 1994, section 5.4). The rise-and-fall list checks this; a change of cruise speed breaks the assumption.
3. **Fuel flow 1.8%:** this study's engine table against MIT's published table (Stage 0). **Weight 4%:** NASA's weight method was within 4% of a real Boeing 737-200 (Horvath & Wells, 2018).
4. The share of each input is its sensitivity coefficient × standard deviation (Eq. A-3); the coverage factor 2 gives about 95% (section 6.5).

## Why every file carries a fingerprint

1. A file name does not show what is in a file. A mesh, result or check made before a change can keep its old name and be used by mistake, and nothing would look wrong.
2. So every mesh, run and check stores the SHA-256 of what it was made from. The scripts compare the contents, and an outdated file is refused.
3. A missing or unusable run is reported as missing. It is never treated as an aircraft that cannot fly, and never filled in from its neighbours.

## Data recorded

1. **Rule:** save more rather than less. A number that may be useful later (to adjust for something, test a new idea, or check old data) is saved even when no pass rule uses it.
2. **Worked out later from the saved files, if needed:** lift and drag of each part (wing, body, tails, engine) and along the span; pressure on any cut through the wing; where the shock waves sit; how the boundary layer behaves (RANS); any flight value at any moment. SU2_SOL, part of the official SU2 download, turns a restart file into readable files.

## Words used

1. **Mach:** speed divided by the speed of sound.
2. **Chord:** front-to-back length of the wing.
3. **Lift or drag coefficient:** force ÷ (air density × speed² ÷ 2 × reference area).
4. **Mesh:** the small cells that fill the air around the aircraft.
5. **Boundary layer:** the thin layer of slow air next to the skin, caused by friction.
6. **y+:** height of the first cell above the skin, in boundary-layer units. RANS needs about 1.
7. **Orders:** factors of ten. 2.7 orders is 500 times.
