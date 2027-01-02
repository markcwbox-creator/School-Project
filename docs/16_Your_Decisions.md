# Decisions that are yours

This page is for you. It is not part of the procedure. The codes match the highlighted values in [12_Full_Procedure.md](12_Full_Procedure.md). I picked these values so the scripts could run. **You have not approved them.**

## Decided 1 January 2027

- **AWS budget:** at most $1,000, with a target of $600 or less and a final stop at $700 (said on 1 January, late evening; $400 before).
- **Hypothesis:** at least 5% less fuel, if it can be justified.
- **Backup time limit:** 65 days instead of 45.
- **F-8 mesh levels on AWS:** fixed in writing after the timing test and before Stage 1.
- **Large computer:** AWS only. Borrowing small computers for the PC runs is still open.
- **Smaller AWS plan:** the C608 gets 8 high-resolution runs instead of 24: both aircraft at Mach 0.90 and 1.40, the chosen wing at both speeds, and both aircraft at Mach 1.05 last. They grow from the coarse skin, and their mesh error is borrowed from the F-8. What this gives up is in document 22 and step 95.

## Decided 31 December ("Yes to all")

- **Cutoff date for borrowed computers:** the day Stage 1 starts (steps 3 and 28). Write the date in the change log before Stage 1.
- **Drag mesh error:** up to 1% passes; above 1% and up to 3% needs the mentor's written permission before Stage 1; above that, a finer mesh, or no claim smaller than the uncertainty (step 33). The check of the comparison between the two aircraft (D21) still waits for the mentor.
- **D22:** the study keeps its normal meshes, not the drag-map meshes.
- **Docker:** the PC's flow runs use the same Linux box as AWS (steps 4, 6 and 11).
- **Backup mesh:** changed from coarse to between, because test R supported it (document 20). Steps 28 and 44 now say between.
- **The time limit of the backup: decided 1 January, 65 days.** The 45 days were chosen when the backup was the coarse mesh. The between mesh needs about 56 to 63 days on one PC, so step 44 would remove 37 runs (Mach 0.40 and five aspect ratios). With 65 days nothing is removed. With two similar computers it needs about 28 to 32 days and the limit does not matter.

## Still open

**1 January 2027:** five short decisions for the design document (hypothesis size, its decision rule, AWS spending limit, backup time limit, borrowed computers) are listed with recommendations in document 22.

**D20: decided 29 December ("Write it").** Main plan: the medium mesh, with the low-resolution runs shared between your PC and borrowed Linux computers that pass Stage 0B (steps 3, 9 to 12, 19, 25 to 28, 44, 50 and 62). Backup: if the borrowed computers cannot finish Stages 3 and 4 in 30 days on the cutoff date, every main run uses the between mesh (coarse until 31 December). The two are never mixed. Time limit in step 44, decided 29 December: 30 days on the medium mesh, 45 days on the coarse mesh, because one PC needs about 38 to 42 days on the coarse mesh. Still open for you: the cutoff date (you write it in the change log before Stage 1). The history is below.

**D20, history (opened 23 December).** The oblique C608's medium mesh has 12.6 million cells. It needs about 27 to 30 GB, so by step 22 it may not be flown on the 32 GB PC. Memory and time below are estimates from earlier runs; nothing was flown.

| Choice | Memory for one run | All PC runs, without stopping | Weak point |
|---|---|---|---|
| Medium mesh on a computer with 64 GB | about 27 to 30 GB | about 93 to 152 days at this PC's speed | time, and the computer |
| Coarse mesh on the PC | about 8 to 12 GB | about 37 to 61 days | larger mesh error; may not meet the 1% limit (D9) |

**Measured 28 December:** with the lighter solver setting (`Q_LU_SGS`) the oblique medium mesh flew in 13.4 GB, so memory no longer rules out the 32 GB PC. **But no C608 run settled in 600 steps** at Mach 0.90; the oblique aircraft's drag swung by 6 to 8%. This must be solved before any mesh or computer choice helps. Time is also a problem: 600 steps took 2.8 hours, so the 361 runs of Stages 3 and 4 would take about 42 days on this mesh, and about 209 days if they need all 3,000 steps.

**Settling test, 28 December evening: FAIL for both aircraft.** After 3,000 steps with smaller fixed steps, drag still swings by 5.9% (oblique) and 0.55% (original). Most of the oblique swing is at the gap between the body and the wing (decision D4). Details: [20_Accuracy_Gap_List.md](20_Accuracy_Gap_List.md), "The settling test".

**Closed-gap test, night of 28 to 29 December: narrow FAIL, large improvement.** With the wing joined to the body, the oblique drag swing fell from 5.93% to 0.124% (limit 0.1%). Open for you: whether D4 changes to a closed gap, and what counts as settled for the C608.

**Turntable test, night of 28 to 29 December: clear FAIL.** A round post 0.90 m wide in the normal gap did not help: drag swings 5.20% and lift 7.97%. Of the three mounts tested, only the closed gap came close to settling, and that wing cannot rotate without a cutout in the belly. D4 is open for you.

**Streamlined mount test, 29 December: FAIL, but the best mount that lets the wing rotate.** Drag swings 1.06% and lift 0.28%, and the average drag stays within 0.04%. You ruled out the sunken wing the same day, because the study tests a rotating wing. You chose this strut the same afternoon (D4, below). Open for you: whether a run may count as settled when its average is steady.

**D25: when does a C608 run count? (decided 29 December; DRAFT until the mentor agrees in writing).** You chose the averaging rule below, used only when a run misses the usual finishing rule, with the swing added to the uncertainty and every averaged run listed. It is in steps 24 and 90 and in `config/averaging_rule.json`, switched off until the mentor's OK.

Why: neither aircraft meets today's rule in the design tests at Mach 0.90, so without a new rule those runs would not count. The rule, proposed by Claude after the NASA study of Duensing et al. (2022): use the average lift and drag of the last 1,000 steps, and count the run only if all three hold.

1. The averages of the last 1,000 steps, and of the three overlapping 500-step windows inside them, agree within 1 drag count (0.0001).
2. The standard deviation of drag over those steps is 2 counts or less.
3. The same rule applies to both aircraft.

The strut and the original would pass on the coarse mesh; the open gap and the turntable would fail. The numbers were seen before this rule was proposed, so say so in the report. Other speeds, sweeps and the medium mesh are untested. Details and weak points: document 20, "The averaging check".

**Is averaging accepted practice? (checked in the papers' own text, 29 December)** Three NASA papers did it for runs that did not fully settle:

- Duensing et al. (2022), PDF p. 4: average of about the last 1,000 steps; drag reliable to 1 count; largest standard deviation 2 counts.
- Lee-Rausch et al. (2003), AIAA 2003-3400, PDF p. 8: one fine-mesh run kept swinging; "average" forces were reported, with an estimated drag accuracy of 0.0003 (3 counts).
- Elmiligui et al., USM3D-ME paper for the 5th High Lift Prediction Workshop, PDF pp. 1, 17, 25 and 32: averages of the last 2,000 or 5,000 steps.

None of them sets a pass limit. **The 1-count and 2-count cutoffs are Claude's proposal**, taken from what Duensing et al. reported. All three used flow with friction; this study's low resolution has none. Ask the mentor.

**Solver settings (decided 29 December).** Every C608 run without friction now uses the settings of design tests H to K: fixed step size 10, no multigrid, and the lighter memory option (`Q_LU_SGS`). The wind-tunnel wings and the friction runs keep theirs. Steps 22 and 23 are updated.

- Memory: the oblique medium mesh is counted as about 15 GB (1.2 GB for each million cells), so step 22 now allows it on the 32 GB PC.
- Time: without multigrid each step is much faster than in the 600-step tests, so the 209 days above are too high. New estimate for the 363 runs of Stages 3 and 4, if every run uses all 3,000 steps: **about 37 to 42 days on the coarse mesh, 93 to 106 days on the medium mesh**. It comes from three coarse and two medium test flights on 14 threads (30 December).
- Building the meshes is not in those days, nor in the formulas of steps 28 and 44. Stages 3 and 4 need 57 oblique medium meshes at about 2 hours each: about 5 more days if they are built one after another.

Until you decide, the procedure keeps the medium mesh. The size of the AWS computer is open too: the C608 friction runs probably need more than 128 GB ([aws/README.md](../aws/README.md)).

**D4: the wing mount (decided 29 December): the streamlined strut.** It replaces the round post on every oblique wing. The gap height stays 5% of the center chord, up to 0.20 m. Steps 49, 62, 65 and 75 of the procedure are updated.

- The strut grows and shrinks with the wing's center chord, so every aspect ratio and pivot gets the same kind of mount. Only the aspect ratio 10, 60% pivot, 30° sweep version has been flown.
- Not checked: whether the strut and its bearing are strong enough. Say so in the report.

**D23: open-gap controls (decided 29 December).** Two extra runs use a plain round post, with nothing else filling the gap. They show how much the strut changes drag and lift.

| Extra run | Sweep | Gap | Mach, angle of attack (PROPOSED by Claude) |
|---|---|---|---|
| Control 1 | 30° | open | 0.90, +2° |
| Control 2 | 45° | open | 1.20, +2° |

- They use the wing Stage 3 chooses. Each is compared with the same wing, speed and angle with the strut. That partner run is already in the run list.
- They are reported next to the main result. They never choose the shape and never enter the fuel result.
- The open gap did not settle at Mach 0.90 in the design tests. If a control does not settle, report its average and its swing, marked "not settled".
- They are in the run list and in steps 65 and 75. The Mach numbers are still Claude's proposal: tell Claude if you want others.

**D24: fairness rules for the wing mount (decided 29 December; in step 49).**

1. The oblique wing's mount is fixed before any study data and never changed afterwards to get a better number.
2. The reasons are stated: the original's wing joins its body with no gap, a rotating wing needs a mount, and the open gap gave unsteady results.
3. The mount counts against the oblique aircraft: its drag, and the 250 kg pivot weight.
4. The study compares two complete aircraft, not wing angle alone.

**D21: the mesh error of the comparison (drafted 25 December).** Steps 43, 45 and 46 have a draft check, highlighted in the procedure. It measures the mesh error of "oblique compared with original" directly. Proposed limit: 1 point, or up to 3 points with the mentor's written permission before Stage 1. **Ask the mentor two things:** is the check acceptable, and is 3% meant for drag or for fuel? Until then the script reports it and does not judge it, and the 1% limit on each aircraft stays.

**D22: use the drag-map meshes in the study? (opened 26 December; decided 31 December: no).** They are not in the procedure, and **the evidence is not strong enough yet**. On the ONERA test wing ([20_Accuracy_Gap_List.md](20_Accuracy_Gap_List.md)):

| Mesh error | New meshes, 5.9 million cells | Ordinary meshes, 7.6 million cells |
|---|---|---|
| Drag, logged rule | 2.16%, but 2.3 to 4.6% if one coarser mesh is left out | 5.79% |
| Drag per lift, closer to what fuel depends on | 4.97% | 4.48% |

**The same recipe then failed on the 45° wing:** 6.24%, the same as the ordinary meshes there (6.23%). Claude's advice for now is no.

**Repaired recipe (attempt 6), 30° wing only:** 1.26% for drag by the logged rule and 1.38% for drag per lift at 11.6 million cells. **Corrected the same evening: compared at one lift, drag is about 1.6%**, and up to 2.5% when any one mesh is left out. This is the first result that stands up to those checks. It still has to repeat on the 45° wing and work on the C608, so the advice stays no until then.

**First measurement on the C608 itself (27 December), without back-edge cells: it fails.** Drag 2.37% at one angle, 4.57% for drag per lift, about 4.7% at one lift, at 6.8 million cells.

**45° wing with the repaired recipe (28 December):** 2.87% for drag and for drag per lift at 12.9 million cells. Under 3%, so it needs the mentor. The C608 still fails, so the advice stays no.

This was the fourth attempt on the same wing. The first three were stopped unfinished. Saying yes would mean accepting all of these:

- NASA's refine and MIT's Engineering Sketch Pad join the materials list
- SU2 for the drag maps is built from its official, unchanged source, because the ready-made version cannot make them. The flights that count still use the ready-made SU2
- all of it runs in Linux inside Docker, not in the Windows SU2
- three short scripts by Claude (a file converter and two that run the steps), which you must be able to explain
- the mentor accepts an error between 1% and 3%, and says whether that is for drag or for fuel (D21)

Do not decide before the weak points are repaired and the C608 itself has been tested.

## Limits that need more evidence

These are used, but rest on weaker ground. Say so in the report.

| Limit | Where it comes from | Why it is weak |
|---|---|---|
| Balance uses at most 50% of any control (D12) | Nobody: a stated assumption | No published number found. The only number found is military (Hoh et al., 1982: up to 75% of roll control in sideslip). 14 CFR 25.161 and 25.255(a)(2) (read 21 December) require trim and control when out of trim, but give no share. The FAA flight test guide AC 25-7D (downloaded and searched 21 December) asks for roll "without excessive control force or travel" and gives no share either |
| Pitch-to-bank: 5° or less during the 2° pitch command (D12) | NASA's piloted F-8 oblique-wing simulation (Kempel et al., 1988, pp. 10–11) | Pilots flew it; this study uses automatic control, and NASA's pulse sizes appear only in its Figure 9 |
| Damping, frequency and roll-time limits (Stage 5) | MIL-F-8785C, Level 1, cruise | Military standard. The FAA's transport rules give no numbers: short-period motion must be "heavily damped" and Dutch roll "positively damped" (14 CFR 25.181, read on 21 December at law.cornell.edu). Support added 21 December: NASA found military-type criteria conservative for its civil supersonic transport design, using SR-71, XB-70 and YF-12 flight data (Cox & Jackson, 1997, abstract) |
| Gain margin 6 dB, phase margin 45° (Stage 5) | MIL-F-9490D, as stated by Mansur et al. (2009) | Military standard. 14 CFR 25.147 gives no limit as a share of control either. Support added 21 December: NASA's civil supersonic transport program used a "required 6 dB gain margin" (Nagaraja et al., 1998, abstract). No civil or NASA source for 45° found |
| Drag mesh error 1% or less (D9) | Knill et al. (1996, p. 5): drag within 1% of the extrapolated value | Theirs was for simple bodies at Mach 2.5, without a safety factor. Earlier design tests on the ONERA wing had far larger mesh errors, so the meshes may have to become much finer |
| 2% tie between wings (D12) | NASA's Drag Prediction Workshop statistics (Morrison & Hemsch, 2007) | The workshop was a subsonic airliner, not a supersonic jet |

## Already decided by you

- **22 December:**
  - Mesh: curved-skin rule on every wing, slower growth behind the front edge (0.12), and finer meshes for the ONERA mesh error
  - Stage 1: the high resolution is compared with the tunnel's pressures, the low resolution with the high resolution. You asked for this if there is enough memory; the ONERA friction runs were already planned on AWS
  - D9, addition: the mesh error of drag may be 1% at most, for both resolutions, in Stages 1, 2, 2B and 5. The reasons are in document 17
- **21 December, final:**
  - D12: the 2% tie stands (Morrison & Hemsch, 2007). Balance may use at most 50% of a control (stated assumption, needs more evidence). Pitch-to-bank: during the 2° pitch command, bank changes by 5° or less (Kempel et al., 1988). You said "5% or less"; I took it to mean the sourced option, 5° of bank. The old 10% pitch-to-bank and bank-to-pitch limits are dropped: the 1° coupling numbers are now only reported
- **21 December, last:**
  - D11: fuel flow 1.8% (this study's engine table against MIT's), weight 4% (NASA, Horvath & Wells, 2018). The FAA/NASA 5% fuel-model figure is kept as a cross-check
  - D19: use NASA's measured intake recovery of the C608 (Castner et al., 2018)
- **21 December, later:**
  - D17: **nothing above Mach 1.40**. Checked what would break at the X-59's maximum, Mach 1.6:
    - the engine model has NASA data only up to Mach 1.4 (Berton et al., 2020), so fuel above it would be extrapolated
    - the C608 intake was designed near Mach 1.45 and loses pressure faster above it (Castner et al., 2018)
    - the real X-59 uses its afterburner to reach supersonic speed (NASA, 2024, Dec 20), and this study has none
    - the only oblique-wing force data at Mach 1.6 are graphs with no stated accuracy (Hopkins & Yee, 1977)
- **21 December:**
  - D4: pivot 20.68 m from the nose, below the body, gap 5% of the center chord up to 0.20 m (mount changed to the streamlined strut on 29 December)
  - D7: ailerons 25% and rudder 30% of the chord, 20° and 60° per second, LQR control
  - D8: the engine is sized once so the original cruises at Mach 1.40 with 85% of full thrust, and is never enlarged. A flight that cannot reach Mach 1.40 is marked CANNOT REACH, with how close it came
  - D9: pass rule from NASA-STD-7009B: the uncertainty ranges of the simulation and the measurement must overlap
  - D15: the high resolution gets its own mesh test
  - D18: NIST's one-at-a-time method (Taylor & Kuyatt, 1994) replaces the 2,000 random flights
- **20 December, later:**
  - Climb 12 m/s to 6,000 m, then 8 m/s; descent 8 m/s (part of D11)
  - Replication: an iterative workflow with benchmarks, not n ≥ 30 repeats
  - Angles −2° to +4° confirmed
  - The 2,000-flight Monte Carlo is not economical: to be replaced (D18)
- **20 December:**
  - D2: Mach 1.40 cruise at 16,215 m (53,200 ft, NASA's C608 notes)
  - D3: test the C608 fully. Every sweep from your draft plus every sweep added later: 0° to 60° depending on speed. Stage 4 grows from 126 to 157 runs
  - D5: angles −2°, 0°, +2°, +4°
  - D6: balance point where the original C608 balances by itself at Mach 1.40
  - D10: 2 runs of one condition are enough, because SU2 gives the same answer every time
  - D12, part: the 35% cell-count rule is removed. Cell counts are reported, not judged, because NASA-hosted guidelines define a mesh family by its size rules
  - D14: any of the 22 aspect ratios may win. Simplification: every wing has the same structural weight
  - D16: follow the NASA-hosted meshing guidelines (Drag Prediction Workshop 4, High Lift Workshop 1). The cost is being measured
- D13 (mounting angle of the oblique wing): settled on 19 December by testing 0°, +2° and +4° inside Stage 3
- D1, finishing rule for C608 runs: error at least 500 times smaller than its highest value, with lift and drag steady for 200 steps (19 December)
- All 22 aspect ratios from your draft (19 December). **Correction:** this page used to say you chose 6, 8 and 10. I suggested that without saying it dropped your list, and wrongly recorded it as your choice
- Pivots at 50%, 60% and 75%, and a shaped wing with a tested mounting angle (19 December)
- Nothing above Mach 1.40 (your draft went to 2.0)
- F-8 for validation (your draft had the 1973 Graham report)
- RCAIDE for the flight (your draft had JSBSim), and coarse SU2 for screening (your draft had VSPAERO)
- Equal wetted wing area; 250 kg pivot; 800 statute miles; 200 kg of cargo; no afterburner; wing below the body
- NASA's 55-tonne concept engine on both aircraft
- The structure (19 December): validate both resolutions on real wind-tunnel tests, then check low against high resolution on the C608, then run the full matrix at low resolution on the PC. AWS only does the high resolution
- One mounting point: tested once (50%, 60% and 75%), then kept for every wing. This replaces the pivot runs at two speeds. **The above-body test (3 runs) is also gone.** Tell me if you want it back
