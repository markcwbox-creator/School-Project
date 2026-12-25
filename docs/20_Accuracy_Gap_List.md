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
| 2 | Cells stretched along the span at the front and back edges | DPW-4 guidelines, 2h; Lee-Rausch et al. (2004) | Tiny in both directions | **GAP**, in test. Needs #1 as well. Warning: two very fine meshes, one stretched at the back edge and one not, differed by about 10% in lift (Mavriplis et al., 2008, PDF p. 22) |
| 3 | Let the computer place cells where they matter for **drag** (adjoint, "goal-based" adaptation) | NASA, same wing without friction: settled faster than adaptation on Mach number (Balan et al., 2020, PDF pp. 9 and 11) | Only the Mach-number version was tried, and failed | **GAP**, the strongest cutting-edge option. NASA's refine has it (`--opt-goal`) and SU2 has a drag adjoint. A small file converter would be needed |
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

## Order of work Claude suggests

1. Finish the stretched test and report it, whatever it shows.
2. Try drag-based adaptation (#3) on the ONERA wing. It could also answer #1, #2, #5 and #8, because the computer chooses the cells.
3. If it fails, add layers (#1) to stretched cells (#2).
4. Whatever wins must then be tested on the C608 itself (#12) before it goes into the procedure.
