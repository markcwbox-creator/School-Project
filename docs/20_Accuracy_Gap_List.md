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
| 12 | The C608's own mesh error at supersonic speed | needed | Never measured; all tests used a simple wing at Mach 0.84 | **OPEN, the biggest unknown** |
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
- **Discrete adjoint (26 December): failed its test.** SU2 was built from its unmodified official source. Its flights match the ready-made SU2 to better than 0.00001%. On the start mesh the drag map blew up after 95 steps. On the size 2 round 2 mesh it never settled, and its drag change per degree was 61% too low. By the rules, no adaptation was flown with it. **Cause: not known.** An earlier version of this page blamed Claude's settings (multigrid off, step size fixed at CFL 25) and said the ordinary flow does not settle with them. That was wrong: Claude had read the time column instead of the error column. The flow does settle with them on the start mesh, and on the other mesh it was still settling when its time limit ended it. **Possible cause, not tested:** at every step SU2 solves an inner set of equations. With the same 10 inner iterations, the drag map left a typical error of about 14% (start mesh) and 2% (size 2 round 2) in them, against about 0.01% for the flow. The saved map is also in a different form from the one refine needs, so more conversion code would be needed.
- **Seen afterwards, not a rule written beforehand:** the size 4 mesh gives 110.82 counts, and the ordinary fine mesh with 7 times more cells gives 110.92. Drag from the front, middle and back of the wing agrees within 1.1 counts each. False pressure loss at the very front edge is 0.04% against 0.20%. This could be partly luck: drag at size 4 still moved by up to 2.69% between rounds.

## Order of work Claude suggests

1. Stretched test: finished, see the result above.
2. Drag-based adaptation (#3): first test finished, see the result above.
3. If it fails, add layers (#1) to stretched cells (#2).
4. Whatever wins must then be tested on the C608 itself (#12) before it goes into the procedure.
