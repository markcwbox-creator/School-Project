# Accuracy gap list (25 December 2026)

This page is for you, not part of the procedure. It lists every known cause of mesh error in drag that Claude could find, what published practice does about it, and whether this study does it. "Known" means found so far: no list like this can be proven complete. All numbers are from design tests on the ONERA wing, not study data.

**Status:** **OK** = done, or checked and not the problem. **GAP** = missing. **OPEN** = not measured yet.

## What the finished flights show

Air without friction should reach the front edge with no loss of total pressure, so any loss there is pure mesh error. Drag is in counts (1 count = 0.0001).

| Mesh (30° wing) | Cells | False pressure loss at the front edge | Drag, front 2% of the wing | Drag, back 10% of the wing |
|---|---|---|---|---|
| Ordinary, coarse | 1.11 million | 0.47% | 154.6 | −56.8 |
| Ordinary, fine | 7.63 million | 0.20% | 151.3 | −54.1 |
| Stretched, size 1 | 0.25 million | 4.13% | 153.5 | −73.0 |
| Stretched, size 2 | 0.78 million | 2.28% | 150.1 | −65.9 |

1. **The wobble is not random.** On the ordinary meshes the front part falls and the back part rises as cells shrink. They partly cancel, at different speeds, so the total never settles in a regular way.
2. **The middle of the wing is fine.** From 10% to 90% of the chord, drag moves by less than 1 count from the medium mesh to the fine one (2.3 counts from coarse to medium). The shock is not the main cause.
3. **The stretched test meshes are too coarse in the air just off the skin** (3 times the edge cell). Their false pressure loss is about 5 to 9 times that of the ordinary coarse mesh. Do not expect this version to win.

## The list

| # | Cause or practice | Source | Here | Status |
|---|---|---|---|---|
| 1 | Small cells in the direction away from the skin, in layers | NASA's stretched meshes had thin layers on the skin (Lee-Rausch et al., 2004) | Meshes without friction have no layers | **GAP** |
| 2 | Cells stretched along the span at the front and back edges | DPW-4 guidelines, 2h; Lee-Rausch et al. (2004) | Tiny in both directions | **TESTED, not good enough** (see "Result of the stretched test" below). Needs #1 as well. Warning: two very fine meshes, one stretched at the back edge and one not, differed by about 10% in lift (Mavriplis et al., 2008, PDF p. 22) |
| 3 | Let the computer place cells where they matter for **drag** (adjoint, "goal-based" adaptation) | NASA, same wing without friction: settled faster than adaptation on Mach number (Balan et al., 2020, PDF pp. 9 and 11) | Only the Mach-number version was tried, and failed | **TESTED, failed the limit, but the test had a flaw** (see "Result of the drag-based test" below). NASA's refine has it (`--opt-goal`), SU2 has a drag adjoint, and Claude wrote a small file converter |
| 4 | Bend one mesh into the other shape, so both have the same cells | Suggested by Mavriplis et al. (2008, PDF p. 24) when only the shape changes | Every wing gets a new mesh | **GAP**. SU2 includes the tool (`SU2_DEF`). May suit small sweep changes. Cannot turn the original C608 into the oblique one: the parts differ |
| 5 | Fine cells in the wake behind the wing | Lee-Rausch et al. (2005, PDF p. 1): their drag error estimate asked for wake cells | Cells grow away from the skin everywhere | **GAP** |
| 6 | About 3 times more cells per level, same family | DPW-4 guidelines, 2c and 2e | ONERA 2.6, 1.7, 1.6 | **GAP**, about 3 in the new test |
| 7 | Compare at the same lift | Tinoco et al. (2017) | The study does; the ONERA difference test used the same angle | **GAP** in the test only |
| 8 | Sharp back edge | Known weak point; pressure there is still wrong by 1.8% on the fine mesh | Tiny cells, not layers | **GAP**, see #1 |
| 9 | Artificial smoothing in the solver | Rizzi (1985, abstract): smoothing and the wall rule add the most false loss | SU2's published example settings | **OPEN**. In a 2D test the other method (Roe) was no better. Not to be tuned |
| 10 | Drag from the air far away instead of the skin | Far-field drag methods | Skin pressure only | **OPEN**. No accepted ready-made tool found for SU2. NASA got the same settling either way on this wing (Balan et al., 2020, PDF p. 9) |
| 11 | Misleading settling rate from one total number | Salas & Atkins (2008) | Seen in finding 1 | **OK**: the method then uses safety factor 3 |
| 12 | The C608's own mesh error at supersonic speed | needed | Measured 27 December with one map round and no back-edge cells: 2.4% drag at one angle, about 4.7% at one lift | **GAP, over 3%** (see "The C608's own mesh error") |
| 13 | Wing shape: is the nose round? | checked in Gmsh | Round on the ONERA and F-8 wings | **OK** (Claude first suspected a flat nose; that was wrong) |
| 14 | Outer boundary 100 chords away | DPW-4 guidelines, 2g | 100 | **OK** |
| 15 | Runs stopped too early | SU2 example limit | Every counted run met the rule | **OK** |
| 16 | Computer or software version | control flights | Windows, Linux and the updated Docker give identical numbers | **OK** |
| 17 | Shock too blurred | adding cells at shocks | Middle of the wing is steady | **OK** on this wing; open for the C608 |

## Result of the stretched test (25 December, 12 of 12 flights finished)

Mesh error of the comparison with the 30° wing, finest mesh, in points. The limit is 1 (up to 3 with the mentor's permission).

| Wing and quantity | Ordinary mesh | Stretched mesh |
|---|---|---|
| 35°, drag | 2.25 | **4.04** |
| 35°, drag per lift | 2.79 | 1.59 |
| 45°, drag | **4.06** | 2.15 |
| 45°, drag per lift | 1.61 | 2.25 |

- **By the limits:** the 45° wing is now within 3 and the 35° wing is not. Before, it was the other way round. Neither mesh type passes both wings, and nothing meets 1.
- **By the "improvement" rule** (largest error below 4.06): 4.041 against 4.059. That is technically met, by 0.02 points, which is too small to mean anything. Claude does not count it as a real improvement.
- **Drag itself is not settled:** stretched drag is 6.3 to 6.7% lower than ordinary drag on the finest meshes, and it still rose 1.7 to 3.7% on the last step.
- **Seen afterwards, not a rule written beforehand:** the two mesh types give nearly the same comparison between wings. They differ by 0.36 and 0.24 points at 35° and by 0.04 and 0.02 points at 45°. So most of the error does seem to cancel. This supports the comparison but does not replace the failed check, because both mesh types use the same solver and mesh program and could share an error.

## Result of the drag-based test (25 December, 20 of 20 flights finished)

| Size | Cells | Drag (counts) | Mesh error of drag | Largest jump between two rounds |
|---|---|---|---|---|
| 1 | 0.16 million | 115.52 | 18.51% | 21.98% |
| 2 | 0.30 million | 114.82 | 16.95% | 9.44% |
| 3 | 0.56 million | 111.26 | 15.42% | 6.62% |
| 4 | 1.06 million | 110.82 | **13.20%** | 2.69% |

- **By the limits:** 13.20% is over 3%, so it **fails**.
- **By the "better than ordinary" rule:** 13.20% is below 16.34% (ordinary mesh, 1.11 million cells), so it is better for its size. It is not below 10%, so by the rules the fifth size was not flown.
- **Flaw in Claude's test:** each drag map was stopped after 400 steps with no check that it had settled. Claude checked that setting on the start mesh only. In 6 of the 19 maps the error was at its worst at the last step, so those maps were going wrong when they were used. Two of them built meshes that count (sizes 1 and 4). The result is therefore a fair result for this setup, not proof that the method cannot work.
- **Can the drag map be made to settle?** Not with this solver in three tries (900 steps each on the worst map, size 2 round 2). Smaller steps (CFL 4) and more inner work (10 linear iterations) both blew up. The smallest steps (CFL 2) did not blow up but did not settle either. SU2 has a second, different drag-map solver, the discrete adjoint. The official ready-made SU2 downloads are built without it, and SU2's guide says to turn it on when building SU2 from its source. Tried on 26 December, see the next point.
- **Discrete adjoint: works since 26 December.** The cause of the earlier failure was splitting the job over several processes, which gives SU2 a wrong drag map. Run as one process, the map settles 9.7 orders and matches test flights to 0.07% on two meshes. That is after Claude corrected what was compared: the first version of the check failed. A separate lift check, written beforehand, agreed to 0.02%. Two earlier explanations by Claude were wrong and are withdrawn (see the change log). Results: "Drag-map tests of 26 December" below.
- **Seen afterwards, not a rule written beforehand:** the size 4 mesh gives 110.82 counts, and the ordinary fine mesh with 7 times more cells gives 110.92. Drag from the front, middle and back of the wing agrees within 1.1 counts each. False pressure loss at the very front edge is 0.04% against 0.20%. This could be partly luck: drag at size 4 still moved by up to 2.69% between rounds.

## Drag-map tests of 26 December (ONERA wing, one night)

Every attempt had its rules logged before it ran. The options in attempts 3 and 4 were chosen after 9 quick trial flights and 2 stopped ones on this same wing (`trials` folder). All numbers are design tests, not study data. Files: `results_pc/drag_map_mesh_test_26dec`.

| Attempt | What changed | Result |
|---|---|---|
| 1 | SU2's new drag map with refine's own wall repair | Stopped unfinished. The wall repair failed at the wing root: 10 of 53,820 points asked for 91% of the cells |
| 2 | Wall values filled from the textbook wall condition instead | Stopped unfinished. Much steadier, but drag still jumped about 4% at the second size. 7% of the cells were paper-thin |
| 3 | Cells at most 10 times longer than thin | Stopped unfinished, on course to fail: 99.6, 104.9, 106.2 counts, with lift too low |
| 4 | Small cells along the sharp back edge, found by the study's own `knife_edges` rule | **2.16%** drag error by the logged rule, but **fragile: read it as about 2 to 5%, not shown to be under 3%** (see below). All five sizes flown: 116.15, 114.93, 112.02, 111.46, 111.24 counts at 0.39, 0.73, 1.44, 2.94 and 5.89 million cells |
| 4, repeated on the 45° wing | Nothing: same recipe, same sizes | **Failed: 6.24%** drag error at 6.69 million cells (68.96, 67.14, 63.97, 64.67, 63.97 counts). Drag per lift 6.13%. The ordinary meshes gave 6.23% and 6.00% on this wing, so the new meshes are no better |
| 5 | Same as 4 with fewer back-edge cells | Three meshes built, never flown. Replaced by attempt 6 |
| 6 | Repairs: true scaled copies of one mesh request, converter mistake fixed, one more round of drag maps | **1.26% drag by the logged rule, but about 1.6% when all meshes are compared at the same lift**, and 1.38% drag per lift, at 11.58 million cells. All are under 3%, not under 1%, so it needs the mentor. Not accepted yet: the 45° wing and the C608 must follow (see below) |

A sixth test ("one map, many sizes", logged at 04:01) was never run as written.

### Attempt 6: the repaired recipe

All five flights settled. The rules were logged before it ran.

| Cells (million) | Drag (counts) | Drag error | Drag per lift error |
|---|---|---|---|
| 0.75 | 112.94 | 4.73% | 6.76% |
| 1.45 | 112.37 | 3.20% | 4.42% |
| 2.88 | 111.45 | 2.49% | 3.05% |
| 5.84 | 111.61 | 1.43% | 1.88% |
| 11.58 | 111.77 | **1.26%** | **1.38%** |

Each error uses all five meshes. If the family stops at 5.84 million cells, the finest mesh has 1.79% for drag and 2.03% for drag per lift.

The checks that attempt 4 failed:

- **Leaving out any one mesh** gives 0.93 to 2.06% for drag and 1.13 to 2.03% for drag per lift. It never goes above 3%. The strict safety factor of 3 applies in every case.
- **A different drag map** moves drag by 0.32% at one size (limit 1%). Building the same mesh again with another number of processes moves it by 0.10%.
- **Scaled copies:** from the smallest mesh to the largest, all cells grew 15.4 times, front-edge cells 15.7 and back-edge cells 16.4. The few cells more than 5 m away grew 7.5 times.

**Correction (26 December, evening):** lift also changed a little between the five meshes. Moved to one lift, drag falls steadily (114.6, 113.3, 112.6, 112.0, 111.8 counts) and the error is about **1.6%**, or 0.75 to 2.5% when any one mesh is left out. Use this number, because fuel depends on drag at the lift needed.

What it does not show:

- Drag does not settle in one direction. It falls and then rises by 0.3% on the last two steps. This is why the method keeps the strict safety factor.
- It was tuned on this wing, over six attempts. Only the 45° wing and the C608 can show whether it works elsewhere.
- It covers cell size only, not the choice of flow scheme and not friction.

### How far attempt 4 can be trusted

Three independent AI reviewers checked attempt 4 on 26 December. The sums, the stopping rules and the timing of the logged rules were right. Claude's first summary was too strong. The corrections:

| Meshes used in the unchanged error method | Drag error on the finest | Rate (order) | Safety factor |
|---|---|---|---|
| **All five (the logged rule)** | **2.16%** | 1.95 | 1.25 |
| Without the 0.39 million mesh | 3.97% | 6.87 | 3 |
| Without the 0.73 million mesh | 3.21% | 3.90 | 3 |
| Without the 1.44 million mesh | 4.56% | 1.05 | 1.25 |
| Without the 2.94 million mesh | 2.34% | 1.94 | 1.25 |
| Without the 5.89 million mesh | 4.96% | 1.32 | 1.25 |
| Cross-check mesh in place of the 1.44 million mesh | 3.60% | 2.35 | 3 |

- **Not a fair race against 5.79%.** Part of the gain is only the smaller safety factor. With the four finest meshes and the same safety factor, it is 3.97% against 5.79% for the ordinary meshes.
- **Fuel depends on drag at the lift needed.** For drag per lift the new meshes give 4.97%, and the ordinary ones 4.48%. On this measure the new method is **not better**.
- **The meshes are not scaled copies of each other**, which the error method assumes. From the smallest mesh to the largest, all cells grew 15 times, cells at the front edge 70 times, and cells far away 2.5 times. Claude's earlier note saying they are scaled copies was wrong.
- **The choice of drag map is not covered.** The same recipe with a different map gave 112.97 counts instead of 114.93 at one size, 1.7% apart. The cross-check mesh (0.09% apart) used the same map, so it does not test this.
- **Is the drag right?** 111.24 agrees with the ordinary fine mesh (110.92) and with about 113, which Claude read from a graph in a NASA paper (Balan et al., 2020). That is consistent, not proof. All the SU2 numbers share one flow scheme.
- **Small mistake in the converter:** at points shared by two wing panels, part of the wall value is added twice. The effect is probably small and has not been measured.

**What the attempts suggest:** refine does not know that SU2 is sensitive at a sharp back edge. With large cells there, two kinds of mesh gave drags 2.5% apart. With 0.001 m cells there they gave 112.79 and 112.97 counts, 0.16% apart. This points to the back edge but does not prove it: it is one pair of meshes, they had 2.8 times more cells, and drag per lift did not come closer. Putting a similar number of cells in the air around the wing instead left the drags 4.0% apart (113.84 and 109.34).

**Tried without success:** two of SU2's other flow schemes. Both runs were stopped before they finished. One (Roe) was giving 11% more drag on the same mesh, so the choice of scheme is a separate error that nobody has measured here.

## What was still missing (deep search of 26 December, evening)

Three AI helpers searched and a fourth tried to disprove them. Only what survived is listed. Rules for the tests were logged before they ran (change log).

| Missing | Why it matters | What is done |
|---|---|---|
| The recipe was never tried on a shape whose exact drag is known | A family of meshes can agree with itself and still be wrong | Test A: a diamond section at Mach 1.4. **Failed narrowly:** drag is close to exact, but the error method claimed slightly too much |
| The second flow scheme was never flown on the same meshes | It gave 11% more drag on one coarse mesh. If the gap does not shrink with smaller cells, the error is larger than claimed | Test B: **not answered** |
| 72% of the cells sit along the back edge, and they are equal-sided | Longer cells along the edge could save many of them | Test C: **failed** |
| Memory was taken as fixed | A lighter setting of the solver may fit a finer mesh in 32 GB | Test D: **passed on both meshes**, half the memory |
| Drag was compared at one angle, not one lift | Lift errors hide in the drag | Test E, and used from now on |
| The C608 test left out the back-edge cells and used one map round | It does not test the same recipe | **Withdrawn for the back-edge cells:** see the correction under "The C608's own mesh error" |

**Other NASA programs.** Cart3D is for U.S. government use only. FUN3D, which NASA used for its published result on this wing, may be given to U.S. persons, but someone aged 18 or over must request it, and it cannot be passed on, so a stranger could only repeat the study after their own NASA approval. **Decided by the project owner on 26 December: FUN3D will not be used.** The study stays on SU2, which anyone can download.

## The C608's own mesh error (27 December)

Original C608, Mach 1.40, 2 degrees, no friction. Made with one round of drag maps and **no** back-edge cells, so this is not the full attempt 6 recipe. **Result: fail.**

| Cells (million) | Drag (counts) | Lift | Drag at one lift (0.1555) | Density error fell (orders) | Drag still swinging by |
|---|---|---|---|---|---|
| 1.81 | 156.05 | 0.1537 | 157.9 | 5.3 | 0.001% |
| 2.71 | 155.08 | 0.1542 | 156.4 | 5.0 | 0.003% |
| 4.28 | 154.54 | 0.1548 | 155.3 | 5.0 | 0.008% |
| 6.82 | 154.65 | 0.1555 | 154.6 | 2.8 | 0.39% |

| Mesh error of the finest mesh | Result |
|---|---|
| Drag at one angle | 2.37% |
| Drag per lift | **4.57%** |
| Drag at one lift (closest to fuel) | **about 4.7%**, 3.5 to 5.8% depending on the lift correction |

- **Verdict by the logged rules:** drag per lift is above 3%, so it fails. All four meshes also missed the 6-order stopping rule.
- **The largest mesh never became steady.** Drag kept swinging by 0.39%. It would not meet the procedure's own C608 rule (2.7 orders, lift and drag steady) either; the other three come close to it or meet it.
- **Lift is the weak part.** It rises on every finer mesh and does not level off. That is why the error at one lift is larger than at one angle.
- **The lift correction** comes from two earlier flights at 0 and 2 degrees on an ordinary coarse mesh (1,059 counts per unit of lift on average). The slope at 2 degrees is probably steeper, so 1.5, 2 and 2.5 times that value were tried too. This is why a range is given.
- **Correction (27 December):** Claude had blamed the missing back-edge cells. The study's rule finds **no** sharp back edge on the original C608 (its back edges are blunt), so the wing recipe adds none there. On this shape the test left out only the extra map rounds. The oblique C608 does have sharp back edges (21.8 m).
- **Not shown:** why lift keeps rising, why the largest flight swings, or whether more map rounds would help.

## Thin cells and memory (27 December, 30° wing)

**Thin back-edge cells: fail.** 0.87 million cells against 1.45 million is 1.68 times fewer; the rule asked for 2 times. Drag at the same lift is 112.84 counts against 112.37, 0.42% apart; the rule allowed 0.3%. The third part (drag of the last 0.5% of the chord) was not worked out, because two parts had already failed.

**Lighter solver setting: pass on both meshes.** Only one line changes: `LINEAR_SOLVER_PREC= Q_LU_SGS` instead of `ILU`.

| | 1.45 million cells, ILU | 1.45 million, lighter | 5.84 million, ILU | 5.84 million, lighter |
|---|---|---|---|---|
| Peak memory | 2.90 GB | **1.42 GB** (51% less) | 11.25 GB | **5.38 GB** (52% less) |
| Time | 7.9 min | 6.7 min | 35.8 min | 35.3 min |
| Drag (counts) | 112.36705 | 112.36704 | 111.61528 | 111.61528 |
| Lift | 0.2889095 | 0.2889095 | 0.2895569 | 0.2895569 |

Both limits were met: drag and lift within 0.01%, memory at least 15% lower, stopping rule met. If it also holds on the C608 meshes (test G), the oblique medium mesh could fit the 32 GB PC (D20).

## Against a known answer (27 December)

A flat diamond-shaped wing slice at Mach 1.4. Textbook shock theory gives its drag exactly: 202.35 counts. Same recipe as attempt 6.

| Cells (million) | Drag (counts) | True error | Error range claimed by the method | Exact answer inside the range? |
|---|---|---|---|---|
| 0.30 | 199.42 | 1.45% low | 3.13% | yes, but this flight was still swinging wildly |
| 0.58 | 200.21 | 1.05% low | 2.01% | yes |
| 1.14 | 200.71 | 0.81% low | 1.30% | yes |
| 2.25 | 200.91 | 0.71% low | 0.85% | yes |
| 4.48 | 201.17 | **0.58% low** | 0.53% | **no** |

- **Verdict by the logged rule: fail.** The finest mesh is within 1% of the exact answer, but the exact answer had to be inside the range on every mesh, and on the finest it is just outside (0.58% against 0.53%).
- **What is good:** SU2 gets within 0.6% of the true drag here, and closer on every finer mesh.
- **What is not:** the claimed range was slightly too small. So the wing percentages on this page are estimates, not guaranteed limits. With one mesh left out, the finest range shrinks to as little as 0.26%, which misses the true error by more.
- **None of the five flights met the stopping rule** in 3,000 steps. The smallest never became steady at all.
- **Limits:** a simple flat shape with no lift. It says nothing direct about the C608.

## Second flow scheme (27 December, 30° wing, 0.75 million cells)

SU2's Roe scheme was tried with three limiter settings (a limiter stops false wiggles near shocks). **By the logged rule: not answered**, because none met the stopping rule in 800 steps. The larger meshes are therefore not flown.

| Scheme | Drag (counts) | Lift | Drag at the JST lift | Density error fell (6 orders asked) |
|---|---|---|---|---|
| JST, the study's scheme | 112.94 | 0.2880 | 112.94 | 6.1 |
| Roe, no limiter | 117.53 | 0.2937 | 112.8 | 2.1 |
| Roe, newer limiter (Wang, 0.05) | 123.04 | 0.2926 | 119.2 | 3.6 |
| Roe, older limiter (0.03) | 132.45 | 0.2927 | 128.5 | 1.3 |

Seen afterwards, not a rule: the limiter setting alone moves Roe's drag by about 15 counts, and without a limiter Roe gives almost the same drag as JST at the same lift. So the 11% gap seen earlier may come mostly from the limiter. This is a hint on one coarse mesh from unfinished flights, not a result. The error from the choice of scheme stays unmeasured.

## The study's own C608 meshes (28 December)

The study's own meshes and settings, Mach 0.90, 2 degrees, ready-made SU2, at most 600 steps (the study allows 3,000).

| Mesh | Cells (million) | Solver setting | Peak memory | Time for 600 steps | Drag still swinging by (last 200 steps) | Met the study's finishing rule? |
|---|---|---|---|---|---|---|
| Original, coarse | 3.64 | ILU | 8.17 GB | 59 min | 0.9% | no |
| Original, coarse | 3.64 | lighter | 4.13 GB | 52 min | 0.8% | no |
| Original, medium | 9.27 | lighter | 10.02 GB | 135 min | 0.5% | no |
| Oblique, coarse | 4.93 | ILU | 10.81 GB | 75 min | **7.7%** | no |
| Oblique, coarse | 4.93 | lighter | 5.45 GB | 74 min | **5.8%** | no |
| Oblique, medium | 12.64 | lighter | **13.44 GB** | 167 min | **8.3%** | no |

- **Memory: pass.** Both medium meshes stay far below the 20 GB limit of the test. The lighter setting uses about 1.1 GB for each million cells, half of ILU.
- **Same answer: not passed.** No run met the finishing rule, so the two solver settings cannot be compared. Drag differs by 0.7% (original) and 3.5% (oblique), which is within the swinging.
- **The bigger problem: the runs do not settle.** Both solver settings swing, so the lighter one is not the cause. The oblique aircraft swings most. Its density error fell only 1.3 orders; the study asks for 2.7. A run like this is rejected by the study's own rule.
- **Not known:** whether 3,000 steps would help, and why it swings. Drag shows no sign of calming down between step 200 and step 600.
- **A possible fix, not tested here:** fixed smaller steps (CFL 10) without multigrid. That kept drag steady to 0.01% on three of four C608 meshes at Mach 1.40.

## The settling test (28 December, evening)

Test H, rules logged at 15:04 before it ran: the study's coarse C608 meshes, Mach 0.90, 2 degrees, fixed CFL 10, no multigrid, lighter solver setting, 3,000 steps. **Both aircraft FAIL, so the fix does not work.**

| Aircraft | Drag swing, last 200 steps | Lift swing | Density error fell (needs 2.7 orders) | Time | Memory |
|---|---|---|---|---|---|
| Oblique | **5.9%** | 3.6% | 1.06 | 162 min | 4.76 GB |
| Original | **0.55%** | 0.16% | 2.91 | 113 min | 3.53 GB |

- **More steps do not help the oblique aircraft.** Its drag repeats the same swing about every 64 steps and does not shrink between step 1,000 and step 3,000.
- **Where it swings.** The skin pressures of the three coarse runs of each aircraft (two from the test above, one from this one) were compared. On the oblique aircraft about 82% of the variation is at the gap between the body and the wing below it (20 to 26 m from the nose, underside); most of the rest is on the tail behind it. On the original, 79% is in two small spots under the front of the wing, beside the body, and 21% in spots near 23 m. Picture: [where_it_swings.png](../results_pc/drag_map_mesh_test_26dec/evening_tests/study_meshes/where_it_swings.png).
- **Likely cause, not proven:** air speeds up in the narrow gap (0.20 m at most, decision D4) and cannot settle. The location is measured; the reason is not. The three runs also differ in solver settings, so the shares are approximate.
- **The average is steadier than the swing.** Over blocks of 500 steps after step 500, average drag stays within 0.14% (oblique) and 0.10% (original). This was seen after the test, so it does not change the FAIL. The steps are not real time, so such an average needs its own justification.
- Only Mach 0.90 was tested on these meshes. Whether the gap settles at Mach 1.40 is not known.

## The closed-gap test (night of 28 to 29 December)

Test I, rules logged at 21:23 on 28 December before it was built: the oblique aircraft of the settling test with the wing raised 0.45 m, so that no air passes between wing and body. Same flight settings; the mesh was built by the same rules (5.54 million cells, all five checks passed).

| Oblique, coarse mesh, Mach 0.90, 2 degrees | Gap open | Gap closed | Limit for "steady" |
|---|---|---|---|
| Drag swing, last 200 steps | 5.93% | **0.124%** | 0.1% |
| Lift swing, last 200 steps | 3.57% | **0.102%** | 0.1% |
| Density error fell | 1.06 orders | 2.72 orders | (study's rule: 2.7) |

- **By the logged rule this is a FAIL, narrowly.** Both swings are just above 0.1%, and SU2's own 1e-6 test was not met. The limit is not changed afterwards.
- **It still points to the gap as the main cause at this condition.** Closing it cut the drag swing about 48 times. The test changed the wing's height and the gap together, so it cannot separate the two.
- Over the whole run after step 1,000 the 200-step drag swing sampled between 0.09% and 0.21%, and it was no longer shrinking.
- Average drag of 500-step blocks after step 1,000 stays within 0.08%.
- For information only: drag 376.8 counts at lift 0.434 (closed), 381.3 at 0.413 (open), averages of the last 200 steps. One coarse mesh each; not a result.
- **Not known:** where the remaining swing sits (only one set of skin pressures was saved), whether Mach 1.40 or other sweeps and wings settle, and whether the medium mesh behaves the same. The original aircraft's 0.55% swing is not touched by this change.
- If the gap is closed in the study, part of the wing's skin is hidden inside the body. The rule of equal wing skin area then needs a decision.

## The turntable test (night of 28 to 29 December)

Test J, rules logged at 01:24 on 29 December before it was built: the oblique aircraft of the settling test with the normal gap height, but a round post 0.90 m wide instead of 0.36 m. Same flight settings and mesh rules; all five mesh checks passed.

| Oblique, coarse mesh, Mach 0.90, 2 degrees | Gap open (test H) | Gap closed (test I) | Turntable (test J) |
|---|---|---|---|
| Drag swing, last 200 steps | 5.93% | 0.124% | **5.20%** |
| Lift swing, last 200 steps | 3.57% | 0.102% | **7.97%** |
| Density error fell (study's rule: 2.7) | 1.06 orders | 2.72 orders | **1.07 orders** |

- **By the logged rule this is a clear FAIL.** Drag swings about as much as with the open gap, and lift swings more. The swing did not shrink during the run.
- **Where it swings** (skin pressures at steps 1,000, 1,500, 2,000, 2,500 and 3,000): almost nothing changes ahead of the post. The change starts at the post and spreads over everything behind it: the rear of the wing, the rear body and the tail. About 39% of the variation is more than 26 m from the nose. Picture: [where_it_swings.png](../results_pc/drag_map_mesh_test_26dec/evening_tests/turntable/where_it_swings.png). Shares count skin points, not area, so they are approximate.
- **Likely cause, not proven:** the wide round post leaves an unsteady wake, and air still passes on both sides of it.
- For information only: drag 380.9 counts at lift 0.383, averages of the last 200 steps. One coarse mesh; not a result. Average drag of 500-step blocks after step 500 stays within 0.11%.
- **Not known:** whether a longer, streamlined mount would settle, and whether any mount settles at other speeds, sweeps or meshes.

## The streamlined mount test (29 December, afternoon)

Test K, rules logged before it was built: the round post is replaced by a teardrop-shaped strut (NACA four-digit section, 2.20 m long, 0.384 m wide). The strut is fixed to the body and the wing turns underneath it. It fits at 0, 15, 30, 45 and 60 degrees of sweep. Same gap height, flight settings and mesh rules; 5.03 million cells, all five checks passed.

| Oblique, coarse mesh, Mach 0.90, 2 degrees | Open gap (H) | Turntable (J) | Streamlined (K) | Closed gap (I) |
|---|---|---|---|---|
| Drag swing, last 200 steps | 5.93% | 5.20% | **1.06%** | 0.124% |
| Lift swing, last 200 steps | 3.57% | 7.97% | **0.28%** | 0.102% |
| Density error fell (study's rule: 2.7) | 1.06 orders | 1.07 orders | **1.82 orders** | 2.72 orders |

- **By the logged rule this is a FAIL.** It is still the best mount tested that lets the wing rotate: about 5 times less drag swing than the open gap. The swing was no longer shrinking.
- **The average is steady.** Average drag of 500-step blocks after step 1,000 stays within 0.04%.
- **Where it swings:** about 43% of the variation is in one small spot where the strut meets the top of the wing, just behind the strut's widest point, on one side only. Most of the rest is at the rear of the wing and body behind the strut. The tail is almost calm. Picture: [where_it_swings.png](../results_pc/drag_map_mesh_test_26dec/evening_tests/streamlined_mount/where_it_swings.png). Shares count skin points, not area.
- **Likely cause, not proven:** a small shock wave in that corner moves back and forth. The local Mach number there jumps between about 0 and 4.5.
- For information only: drag 397.5 counts at lift 0.432, averages of the last 200 steps. One coarse mesh; not a result.
- **Not known:** whether the average depends on the solver's step size (test L checks this), and how it behaves at other speeds, sweeps and meshes.

## The averaging check (29 December, evening)

Test L, rules logged before it flew: the same shape, mesh and settings as test K, but with half the solver step (CFL 5 instead of 10). Question: does the average depend on the step size?

| Average of the last 1,000 steps | CFL 10 (test K) | CFL 5 (test L) | Difference | Limit |
|---|---|---|---|---|
| Drag (counts) | 397.33 | 396.83 | 0.12% | 0.2% |
| Lift | 0.43204 | 0.43140 | 0.15% | 0.2% |

- **By the logged rule: SAME ANSWER.** Test L's own last two 500-step drag averages agree within 0.08% (limit 0.2%).
- The run still swings (drag 1.32%, lift 0.39% over the last 200 steps) and does not meet the study's finishing rule. Test K stays a FAIL.
- **Published use of averages:** a NASA study of an airliner model with flow that also never fully settled (Duensing et al., 2022, PDF p. 4) reports forces averaged over about the last 1,000 steps. It compared two averaging lengths and three overlapping windows to show drag was reliable to one count (0.0001). None of its cases had a drag standard deviation above two counts.
- **The same measures on this study's runs** (worked out afterwards, so not a test):

| Run | Drag standard deviation (counts) | Largest difference between averages (counts) |
|---|---|---|
| Streamlined strut, CFL 10 | 1.12 | 0.16 |
| Streamlined strut, CFL 5 | 1.33 | 0.30 |
| Sunken wing | 0.23 | 0.28 |
| Open gap | 7.53 | 0.21 |
| Round turntable | 5.39 | 0.60 |
| Original C608 | 0.16 | 0.07 |

- **Weak points:** NASA's two counts is the largest value it saw, not a limit it set. Its own target was much stricter (0.1 count), and some of its cases missed it. Its flow error fell 4 orders; here it fell only 1.8 to 1.9. A stricter NASA example (Chwalowski & Heeg, 2016, PDF p. 2) keeps forces within 0.5% of their 1,000-step average; the strut's drag misses that (0.6 and 0.8%).
- Skin pressures are saved only for the last step, so an averaging rule would not cover the balance calculation, which uses them.

## Test M: the medium mesh flown for both aircraft (30 December)

Mach 0.90, +2°, 3,000 steps, the study's scripts and settings. The rules were logged on 29 December, before the flights. Design test, not study data. Files: `results_pc/drag_map_mesh_test_26dec/evening_tests/medium_flights`.

| Average of the last 1,000 steps | Original, coarse | Original, medium | Strut, coarse | Strut, medium |
|---|---|---|---|---|
| Cells (million) | 3.64 | 9.27 | 5.03 | 12.87 |
| Drag (counts) | 127.02 | 123.66 | 397.33 | 397.03 |
| Lift | 0.18164 | 0.18069 | 0.43204 | 0.43176 |
| Drag standard deviation (counts) | 0.16 | 0.30 | 1.12 | 1.56 |
| Largest difference between averages (counts) | 0.07 | 0.15 | 0.16 | 0.26 |
| Fall of the density error (orders) | 2.91 | 2.53 | 1.82 | 1.73 |
| Minutes | 113 | 295 | 152 | 370 |

- **By the logged rules, both medium flights COUNT BY AVERAGE** (draft rule D25, waiting for the mentor). Neither meets the usual finishing rule.
- **Memory: PASS for both.** 0.95 and 0.93 GB for each million cells (limit 1.2).
- **Coarse against medium:** drag 2.7% higher on the coarse mesh for the original, 0.1% for the strut version. This is not a mesh error, which needs four meshes. A small change between two meshes does not prove a small error.
- **Two different aircraft shapes, so their drags are not compared here:** at +2° the oblique wing makes over twice the lift.
- The first strut mesh failed a check because of reversed skin panels. The repaired script's mesh passed all five.

## Test N: Mach 1.40 on the coarse meshes (30 December)

+2°, the study's scripts and settings; the strut version at sweep 60°. The rules were logged before the mesh was built. Design test, not study data. Files: `results_pc/drag_map_mesh_test_26dec/evening_tests/supersonic_flights`.

| | Original C608 | Strut, sweep 60° |
|---|---|---|
| Cells (million) | 3.64 | 4.92 |
| Steps | 3,000 (all) | 558 (stopped by itself) |
| Minutes | 108 | 30 |
| Fall of the density error (orders) | 3.64 | 4.89 |
| Memory for each million cells (limit 1.2 GB) | 0.97 | 0.97 |
| Result by the logged rules | COUNTS BY AVERAGE (draft rule D25) | **PASS, usual finishing rule** |

- The strut's mesh passed all five checks.
- The original's drag averages agree within 0.02 count; its standard deviation is 0.18 count.
- The strut run used under a fifth of the 3,000 steps allowed. If other runs at this speed do the same, Stage 3 takes much less time than estimated. One coarse flight at one angle does not show that, so the estimate stays.

## Test O: the strut version at Mach 1.40 on the medium mesh (30 December)

Same wing and flight as test N. The rules were logged before the mesh was built. Design test, not study data. Files: `results_pc/drag_map_mesh_test_26dec/evening_tests/supersonic_medium_flight`.

| | Coarse (test N) | Medium | Medium against coarse |
|---|---|---|---|
| Cells (million) | 4.92 | 12.75 | |
| Steps | 558 (stopped by itself) | 3,000 (all) | |
| Minutes | 30 | 359 | |
| Fall of the density error (orders) | 4.89 | 3.37 | |
| Drag (counts) | 160.11 | 164.25 | +2.6% |
| Lift | 0.1343 | 0.1390 | +3.5% |
| Result by the logged rules | PASS | COUNTS BY AVERAGE (draft rule D25) | |

- The mesh passed all five checks. Memory: 0.93 GB for each million cells (limit 1.2), PASS. The drag averages agree within 0.10 count; the standard deviation is 0.06 count.
- **Speed: a shorter Stage 3 is NOT supported.** The run used all 3,000 steps, so the time estimate stays.
- **The two meshes settled on different flows.** Around step 200 the medium run was close to the coarse answer (drag 160.2 counts, lift 0.1348). It then moved away and settled near step 700.
- **Where:** adding up the pressure forces on each mesh's own skin puts about 92% of the extra lift and 84% of the extra drag on the rear half of the wing. The same sums give SU2's own total lift and drag. The cause is not known.
- **Did the coarse run stop too early? No** (test P below).
- These differences are not a mesh error, which needs four meshes.

## Tests P and Q: why coarse and medium differ at Mach 1.40 (30 and 31 December)

The rules were logged before the flights. Design tests, not study data. Files: `results_pc/drag_map_mesh_test_26dec/evening_tests/supersonic_mesh_check`.

**Strut version, sweep 60°, +2°:**

| | Coarse | Between | Medium |
|---|---|---|---|
| Cells (million) | 4.92 | 7.64 | 12.75 |
| Drag (counts) | 160.11 | 163.53 | 164.25 |
| Lift | 0.13431 | 0.13827 | 0.13900 |
| Drag against coarse at the same lift | – | −0.29% | −0.29% |
| Pressure jump ahead of the back edge, rear half of the wing (mm, rough) | 325 | 279 | 262 |

- **The finishing rule was right.** Flown for all 3,000 steps, the coarse run gave the same drag and lift as when it stopped at step 558.
- **By the logged rule: MOSTLY A LIFT SHIFT.** At the same angle the medium mesh has 2.6% more drag, but also 3.5% more lift. At the same lift the drags are within 0.3% (limit 1%). The coarse drag at that lift comes from a parabola through coarse flights at 0, 2 and 4 degrees (drag 113.97, 160.11 and 242.03 counts; lift 0.06880, 0.13431 and 0.20077).
- Weak point: checked at one flight condition only. The angle and the balance forces still change with the mesh.

**Other flights, +2°:**

| | Drag (counts) | Lift | Result |
|---|---|---|---|
| Original, Mach 1.40, coarse | 154.53 | 0.15416 | COUNTS BY AVERAGE (draft rule D25) |
| Original, Mach 1.40, medium | 155.97 | 0.15551 | COUNTS BY AVERAGE |
| Strut, sweep 45°, Mach 1.05, coarse | 292.10 | 0.28569 | COUNTS BY AVERAGE |

- The original's drag and lift are both 0.9% lower on the coarse mesh at Mach 1.40.
- **What remains for the coarse backup:** at Mach 0.90 (test M) the coarse mesh gives the original 2.7% more drag but the strut version only 0.1% more, at nearly the same lift. That would make the oblique wing look about 2 to 3% better than it is.

**Test R, in-between mesh at Mach 0.90 (31 December), design test, not study data.** Original C608, +2°, 5.57 million cells, 3,000 steps. Logged rule: average drag and lift both within 1% of the medium mesh.

| Mesh | Drag (counts) | Lift | Drag compared with medium |
|---|---|---|---|
| Coarse | 127.02 | 0.18164 | +2.7% |
| Between | 123.56 | 0.18092 | -0.08% |
| Medium | 123.66 | 0.18069 | – |

**Result: BETWEEN IS A BETTER BACKUP.** The averages meet the draft averaging rule. Not tested: the oblique version on this mesh at Mach 0.90, and other speeds or angles. The full study's Stage 2B tests both aircraft on it. Files: `results_pc/drag_map_mesh_test_26dec/evening_tests/between_mesh_mach090`.

## Attempt 6 repeated on the 45° wing (28 December)

Same recipe, nothing changed. **By the logged rule: under 3%, so it needs the mentor.** All flights settled.

| Cells (million) | Drag (counts) | Drag error | Drag per lift error |
|---|---|---|---|
| 0.86 | 66.53 | 14.22% | 14.74% |
| 1.64 | 64.95 | 9.81% | 10.03% |
| 3.26 | 64.54 | 6.10% | 6.36% |
| 6.49 | 63.97 | 4.18% | 4.31% |
| 12.91 | 63.93 | **2.87%** | **2.87%** |

- **Better than before:** attempt 4 and the ordinary meshes both gave about 6.2% on this wing. But the finest mesh here has about twice as many cells.
- **Close to the limit:** without the finest mesh it would be 4.39%. Leaving out one of the others gives 1.20 to 2.96%.
- **At one lift:** 1.4 to 2.9%, depending on the lift correction. No correction was measured for this wing, so a range of values was tried.
- **A different drag map** moves drag by 0.37% (limit 1%), and building the same mesh again by 0.24%.
- **It does not change the C608 result,** which failed at about 4.7%.

## Order of work Claude suggests

1. Done 26 December: the attempt 4 recipe, unchanged, on the 45° wing. It failed (6.24%).
2. Done 26 December: the weak points were repaired (attempt 6). It reached 1.26 and 1.38% on the 30° wing. The same recipe, unchanged, must now work on the 45° wing.
3. Then test it on the C608 itself (#12). Nothing goes into the procedure before that and before the user agrees.
