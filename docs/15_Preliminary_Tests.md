# Preliminary tests on the personal computer

**Everything here is preliminary. It is not part of the procedure and it verifies nothing.** The real verification is Stage 0B, on AWS.

These runs were done on 17 and 18 December 2026 on an 8-core laptop, mostly on coarse meshes, to find mistakes in the scripts. **They are not results of the experiment**, and no conclusion about either aircraft may be drawn from them. They are listed so that every problem found is on record.

### ONERA M6 wing (Stage 1 method)

| Mesh | Cells | Lift | Drag | Average pressure error away from the shock |
|---|---|---|---|---|
| Coarse | 203,781 | 0.2843 | 0.01069 | 0.080, PASS |
| Medium | 522,671 | 0.2784 | 0.01049 | 0.066, PASS |
| Fine | 1,379,700 | 0.2852 | 0.01073 | 0.061, PASS |

*Correction:* the first version of these pressure errors (0.095, 0.080, 0.075) was wrong, because the comparison script misread how SU2 scales pressure. The script was fixed the same day and now checks that the pressures add up to SU2's own lift and drag.

**New method, 20 December (Eça and Hoekstra, 2014), with a fourth mesh of 313,948 cells:**

| Mesh | Lift | Drag |
|---|---|---|
| Coarse | 0.2843 | 0.01069 |
| Between | 0.2881 | 0.01110 |
| Medium | 0.2784 | 0.01049 |
| Fine | 0.2852 | 0.01073 |
| **Uncertainty of the fine mesh (95%)** | **11.1%, limit 2%: FAIL** | **38.6%, limit 5%: FAIL** |

The results scatter by 3.4% (lift) and 5.8% (drag) and do not settle toward one value. The paper says that this method can become too large when the scatter is as big as the changes (p. 125), and names meshes that are not exact copies of each other in shape as a main cause (p. 106). So the real error may be smaller, but it cannot be shown to be small yet. These runs used the older, looser finishing limit.

### Why the ONERA meshes disagreed (design tests, 20 December)

These are short tests for writing the procedure. They are not study data. Each changes one thing. All numbers are in `results_pc/mesh_diagnosis/summary.csv`.

| Test on the coarse wing | Lift | Drag | What it shows |
|---|---|---|---|
| Three times the same size, points placed differently | 0.2848, 0.2859, 0.2870 | 0.0107 to 0.0108 | Chance alone moves lift by 0.8% |
| At 0°, where lift must be 0 | 0.0039, 0.0050 | −0.0006 | False lift, and impossible negative drag |
| At 0°, back-edge cells 4 times smaller | 0.0007 | +0.0020 | The back edge causes most of it |
| At 0°, both edges 4 times smaller | 0.0020 | +0.0015 | Better than before, not perfect |
| At 0°, top and bottom triangles made identical | 0.0038 | −0.0007 | Matching triangles do not help. This guess was wrong |
| At 0°, SU2's Roe scheme instead of JST | 0.0046 | +0.0008 | The flow formula is not the cause (run stopped by hand, density error stuck) |
| Both edges 4 times smaller, but cells grow faster away from them (0.3 or 0.5 instead of 0.18) | 0.278, 0.281 | 0.0135, 0.0168 | Fast growth makes drag much worse |

Total pressure lost at the nose, where almost none should be lost: 2.6% with the old edge cells, 0.4% with cells 4 times smaller, 0.1% with cells 8 times smaller.

NASA saw the same problem on another wing section: resolution near a sharp back edge was "the major factor affecting accuracy and convergence" (Diskin et al., 2015, abstract), and lift first rose and then fell on finer meshes.

**Result with edge cells 4 times smaller, four meshes, method of Eça and Hoekstra (2014):**

| Cells | Lift | Drag |
|---|---|---|
| 313,877 | 0.2843 | 0.01272 |
| 536,852 | 0.2882 | 0.01241 |
| 826,401 | 0.2858 | 0.01184 |
| 1,390,612 | 0.2880 | 0.01161 |
| **Uncertainty of the finest (95%)** | **4.6%, limit 2%: FAIL** | **35%, limit 5%: FAIL** |

Lift scatter fell from 3.4% to 1.3%. Drag no longer jumps, but it keeps falling as cells get smaller, with a low order of 0.64. So the edges were one cause, and the size of the cells around the wing is another. **The mesh rule is not finished.**

**On the C608:** the oblique wing has about 20 m of sharp back edge, with cells of about 40 mm on the medium mesh. The original's back edges are slightly blunt and already had 11 mm cells on the coarse mesh. That is unequal treatment. A rule that finds every sharp edge is now in `make_mesh.py`, but it is off until its size is decided. With 11 mm cells, the coarse oblique mesh grows from 1.49 to 3.55 million cells.

**Design test, oblique C608 (aspect ratio 8, pivot 50%, 60° sweep), Mach 1.40, +2°, coarse mesh, same SU2 settings:**

| Back-edge cells | Cells | Lift | Drag |
|---|---|---|---|
| Old rule (about 40 to 60 mm) | 1.49 million | 0.1188 | 0.01585 |
| 11 mm, like the original C608 | 3.55 million | 0.1212 (+2.0%) | 0.01695 (+6.9%) |

**Mesh size with NASA's guideline for the back edge** (0.1% of the mean chord, 2.4 mm on the medium mesh, so 3.4 mm on the coarse one; mesh built, not flown): 4.11 million cells, every cell check passes. The front edge, the spanwise cells at root and tip, and the outer boundary at 100 chords are not in this mesh yet. Scaled by 2.74 for the medium mesh, about 11 million cells and roughly 28 GB of memory, close to the 32 GB of this PC.

The edge cells alone change the oblique aircraft's drag by about 7%, more than the 5% gap limit between the two aircraft. The old run did not meet the final finishing rule (it stopped on the looser one), so read this as a size, not an exact number.

**Old method (Celik et al., 2008), replaced.** **The mesh-error rule FAILED:** 19% for lift (limit 2%) and 13% for drag (limit 5%). Lift goes down and then up as the mesh gets finer, so the method cannot estimate the error properly. The actual spread between the three meshes is 2.4% for lift and 2.3% for drag. The cause is the shock wave: it becomes sharper and moves backward on each finer mesh, from about 53% to 55.5% of the chord at mid-span. The three meshes are therefore still too coarse for this test. The extra-fine mesh was added to the experiment because of this.

### F-8 oblique-wing aircraft (Stage 2 method)

Two coarse-mesh runs at Mach 1.40 and 60° sweep:

| Angle | Lift: simulation / tunnel | Difference (limit 0.03) | Drag at the same lift (limit 10%) |
|---|---|---|---|
| 0.06° | 0.072 / 0.033 | +0.039, **FAIL** | 8.8% low, PASS |
| 1.99° | 0.183 / 0.136 | +0.047, **FAIL** | 10.5% low, **FAIL** |

The wing's mounting angle is not the cause: at 65° sweep the model gives 0.02° of incidence and 9.97° of bank, and NASA's report says 0.0° and 10°. The extra lift is on the rear half of the wing. The likely cause is missing friction, because slow air collects on that half of a real oblique wing. This is not proven. The other possible causes are the coarse mesh and the approximate body. The medium and fine runs will test the mesh, and a friction run on AWS would test the main explanation.

### Engine table (Stage 6 method)

RCAIDE's own model was tried first. It has two separate, narrowing nozzles, while NASA's engine mixes its exhaust in one nozzle, and its fuel use was 24% too high. Fuel use within 1% at all of these checks, PASS. After the engine values were replaced with published ones (19 December): sea-level thrust 8.4% low when standing still and 9.9% low at Mach 0.25, both inside the 10% limit, which has no published source yet (see document 19). Three versions were needed after RCAIDE's model failed. Every attempt is saved in `results_pc/engine/`.

### C608 (Stages 3 to 4B methods)

All C608 runs made before 18 December 2026, 21:20 are **void**. Some walls inside the engine were counted as outside skin, on one side only. The balance test found it: the symmetric original needed 44° of rudder to fly straight. The old numbers are kept in `results_pc/superseded/engine_walls_error/`. The runs were then repeated with the correction.

**Corrected runs, Mach 1.40, coarse mesh, one oblique design (aspect ratio 8, pivot 50%, 60° sweep).** All six count as NOT_CONVERGED, because the density error stopped 2.77 to 2.85 orders below its highest value and the limit is 3. Lift and drag were steady.

| Aircraft | Angle | Lift | Drag without friction |
|---|---|---|---|
| Original | 0° | 0.0881 | 0.00853 |
| Original | +2° | 0.1526 | 0.01537 |
| Oblique | 0° | 0.0585 | 0.01213 |
| Oblique | +2° | 0.1188 | 0.01585 |

| Measurement at level flight | Original | Oblique (without its 250 kg pivot) |
|---|---|---|
| Angle of attack | 0.64° | 1.96° |
| Estimated total drag, with friction and balance | 0.0163 | 0.0220, **35% higher** |
| Largest control movement, share of limit | 0% | 33%, PASS |
| Static margin (+ is stable) | +0.8% | −0.3%. It needs the controller to stay steady |
| Gain and phase margin | 26 dB and 73°, PASS | 18 dB and 72°, PASS |
| Bank caused by a pitch command (limit 10%) | 0.3%, PASS | **69%, FAIL** |
| Every other control rule | PASS | PASS, except the 2° pitch command, which reached 2.25°, **FAIL** |

**Correction, 20 December.** The balance and control numbers in this table used a script that counted part of the left tail as left aileron. With the corrected script and the 250 kg pivot included, the same two runs give: largest control movement 32% of the limit (pass), bank caused by a pitch command **45%** (still fails the 10% limit), and the smallest gain margin with wrong estimates 2.1 dB (fails the 3 dB limit). Still preliminary: coarse mesh, unfinished runs.

**What this may mean.** With the engine sized so the original uses 85% of its thrust, an aircraft with 35% more drag could not hold Mach 1.40. If AWS shows the same, the oblique wing would be marked SPEED LIMITED and the goal would not be met. Most of the planned wings, finer meshes and friction runs are still untested, so this is a warning and not a result. With its pivot weight, the oblique aircraft needs slightly more than +2°, which was not tested here. AWS tests +4°.

### Plain wing against shaped wing (19 December 2026)

Preliminary: coarse mesh, aspect ratio 8, pivot 50%, Mach 1.40, two angles, and neither run met the finishing rule (NOT_CONVERGED). The shaped wing has the SC(2)-0714 airfoil and a twist from −2° to +1°, with no mounting angle. The numbers are at level flight, without the 250 kg pivot, and come from `results_pc/compare_shaped_wing.py`.

| Drag coefficient | Original | Oblique, plain | Oblique, shaped |
|---|---|---|---|
| Angle of attack | 0.65° | 1.95° | 0.25° |
| Pressure drag | 0.01075 | 0.01576 | 0.01461 |
| Friction drag | 0.00563 | 0.00582 | 0.00582 |
| Drag from balancing | 0.00000 | 0.00052 | 0.00141 |
| **Total** | **0.0164** | **0.0221** | **0.0218** |

**What this may mean.** Shaping lowered pressure drag by 7%, but the shaped wing needed more control movement to stay balanced. The total fell by only about 1%, too little to trust on this mesh. It is still about 33% above the original. This one combination was picked for a test run, not by the Stage 3 process.

### AWS scripts (18 and 19 December 2026)

The scripts were run in the same Linux box that AWS will use, from a fresh copy of this project, but on the laptop. **They have not been run on an AWS machine.**

| Part | How it was tested | Result |
|---|---|---|
| Setup: downloads, fingerprints, both program boxes | Run for real | PASS |
| Stage 0: SU2's official example, RCAIDE test | Run for real | PASS: 6.81 orders (limit 6), and 11 of 11 |
| Mesh making for the oblique C608 at 30° sweep | Run for real | PASS. Control surfaces found, with equal area left and right |
| Stage 1 comparison | Real runs from the PC | Same numbers as on the PC |
| Stages 2 to 7, everything after the flow runs | Rehearsal with **made-up** runs | Runs from start to end, after the fixes in the change log |
| Stage 0B and the 264 flow runs | Not run | Only AWS has the time and memory |

The rehearsal shows that the scripts fit together. Its numbers mean nothing.
