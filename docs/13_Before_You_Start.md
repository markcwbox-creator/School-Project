# Before you start: what is ready, what is missing, what needs your decision

Written 2026-12-17, updated 2026-12-19. This page is for you, not for the report.

## What works (updated 2026-12-18)
| Step | Script | Tested how |
|---|---|---|
| Meshes: ONERA, F-8, both C608 versions | `make_mesh.py`, `shapes.py` | All coarse meshes pass every check. ONERA medium and fine pass too |
| Flow runs | `run_case.py` | Real runs finished on this PC |
| Wind-tunnel checks | `compare_onera.py`, `compare_f8.py` | Real results. **Some checks failed, see below** |
| Engine intake check | `intake_check.py` | Real C608 run |
| Wing choice, mesh error, low against high resolution | `pick_wing.py`, `mesh_check.py`, `qualify.py` | Rehearsed from Stage 2 to Stage 5 with made-up runs on 19 December. No real data yet |
| Friction, lift and drag tables | `friction.py`, `aero_tables.py` | Friction matches standard charts. Tables tested with fake data |
| Control method | `control_design.py` | Reproduces NASA's published oblique-wing F-8 response within 1%, and passes every rule on that aircraft |
| Balance and control of our aircraft | `control.py` | Preliminary tests only, see `15_Preliminary_Tests.md` |
| Friction (RANS) runs | `make_friction_mesh.py`, `friction_check.py` | Meshes of the ONERA wing, F-8 and original C608 pass every cell check. Preliminary: no friction run has finished yet |
| Setup verification | `verify_setup.py` | Written. Never run in full on the PC with the final limits, and never on AWS |
| Engine table | `engine_table.py` | Fuel use within 1% of NASA and MIT at low speed |
| 800-mile flight and uncertainty | `mission/fly.py`, `check_mission.py`, `uncertainty.py` | Tested with fake data. Independent checks within 1.2% |
| PC package | `pc/` | New on 19 December. `setup.sh` has not been run from start to end on a clean PC |
| AWS package | `aws/` | Now does the high resolution only. Never run on a real AWS machine |

## Tested three ways (20 December)

1. **Real runs on this PC:** meshing, SU2 runs, the ONERA and F-8 comparisons, the engine intake check, the mesh-error method.
2. **Made-up inputs ("synthetic"):** the scripts that need results of earlier stages: wing choice, mesh check of the C608, low against high resolution, swap, lift and drag tables, balance, flight, uncertainty. This proves that they read the files, apply each rule, catch failures and write their tables. It does not prove that real results will pass. For the report: "Analysis scripts were tested on synthetic inputs before data collection."
3. **Never run at all:**
   - `pc/setup.sh` from start to end on a clean PC
   - anything on an AWS machine
   - a friction (RANS) run on the C608, or on any shape to the end
   - the fine C608 mesh, and friction meshes on the medium skin
   - the full Stage 0B check with the final limits


| Problem | What it means | Next step |
|---|---|---|
| **The mesh rule is not finished.** ONERA mesh uncertainty: was 11% lift and 39% drag, now 4.6% and 35% with smaller edge cells. Limits: 2% and 5% | Edge cells were too big, and drag still falls steadily as the cells around the wing get smaller. See [15](15_Preliminary_Tests.md) | A mesh rule that passes, or a limit you can defend (D16) |
| F-8 lift is 0.04 to 0.05 too high, limit 0.03 | Probably missing friction, not proven | Remaining 9 runs, then a friction run |
| Friction (RANS) runs | The setup starts, but no run has been taken to the end | Stage 0B on AWS runs the ONERA one first. A C608 friction run needs about 32 GB of memory on the coarse skin and more on the medium skin |
| Replacing a failed speed with high-resolution runs | Written 20 December (`swap_speed.py`), tested with made-up results only. One high-resolution run on the C608 has not been flown yet, so its cost is not known | Stage 2B |
| Fine C608 mesh, and friction meshes on the medium skin | Never built. Their real size, memory and time are not known | Stage 2B on AWS |
| Uncertainty sizes in `config/mission.json` | Placeholders | Replace with the errors measured in Stages 1 to 5 |

## Decisions you made (18 December 2026)
| Decision | Answer |
|---|---|
| Starting weight | 11,340 kg (25,000 lb), Lockheed Martin's maximum design gross weight. NASA publishes none |
| Pivot weight | 250 kg in the main result. 0, 125, 375 and 500 kg as a side study |
| Wing designs | 22 aspect ratios. One mounting point, tested at 50%, 60% and 75% and then kept (19 December) |
| Wing area | Equal **wetted** area, 92.4 m² |
| Highest speed | Mach 1.40, because the F-8 wind-tunnel data stops there |
| Wing position | Below the body |
| Distance | 800 statute miles |
| Control | The same automatic control method for every aircraft, with balance measured |
| Where it runs | Low resolution on the PC, high resolution on AWS (19 December) |

## Early warnings from the PC
| Warning | Why it matters |
|---|---|
| Both oblique wings tested, plain and shaped, have about a third more drag than the original at Mach 1.40 | The oblique aircraft may not hold Mach 1.40 without an afterburner, so the goal may not be met. Not a result: coarse mesh, unfinished runs, only aspect ratio 8 |
| Pitching makes the oblique aircraft bank by 45% of the command, limit 10% (first reported as 69%, with a script error corrected on 20 December) | The control settings may need to change, for both aircraft |

## Decisions still open
| # | Decision | My suggestion |
|---|---|---|
| 1 | The fuel goal | A saving large enough to measure, with no fixed percentage. With today's placeholder errors that means about 6%. Written this way in the procedure |
| 2 | Balance point | Where the original C608 balances by itself at Mach 1.4 cruise |
| 3 | Control surface sizes and limits | 25% ailerons, 30% rudder, ±20°, 60° per second |
| 4 | Wing shape | Decided 19 December: Stage 3 shapes it from published options |
| 5 | Cruise height | 53,200 ft, NASA's C608 condition |
| 6 | When a C608 flow run counts | Decided 19 December (D1). The original C608 meets it on the PC |
| 7 | C608 cell count limit | 35%, because both aircraft must use the same cell sizes |
| 8 | Engine size if the original cannot climb to Mach 1.40 | The engine is sized for cruise (85% of full thrust). Climbing needs more. If the original itself is SPEED LIMITED, use a larger engine on both aircraft and log it |

**Weight check against Lockheed Martin's X-59 product card:** **done on 18 December 2026** with the copy you supplied: 25,000 lb maximum, 14,990 lb empty, 8,700 lb fuel, 600 lb payload.

## Choices marked PROPOSED
These are my suggestions, in files you can edit: `config/control.json` (balance and control), `config/design.json` (pivot 20.68 m from the nose, gap, vertical pivot, closed cabin-air intake), `config/mission.json` (climb rates, engine size) and `config/engine.json` (part efficiencies).

## Time and memory measured on this PC
| Run | Cells | Time (8 threads) | Memory |
|---|---|---|---|
| ONERA coarse / medium / fine | 0.20 / 0.52 / 1.38 million | 4 / 8 / 25 minutes | 0.5 / 1.2 / 2.9 GB |
| F-8 coarse | 0.93 million | 31 to 47 minutes, sharing the processor | 2.4 GB |
| C608 oblique coarse | 1.49 million | 20 to 24 minutes (stopped early, before the 200-step rule) | 3.6 GB |
| C608 oblique medium, 20 steps only (19 December) | 3.95 million | 18 seconds per step, so about 2 to 3 hours for a whole run. Mesh: about 35 minutes | 9.3 GB |
| C608 original coarse, final limits (19 December) | 1.06 million | 33 minutes, 395 steps. **Passed the finishing rule:** density error down 712 times, lift 0.15264, drag 0.01537 | 2.6 GB |

## Engine table: what was found
**Your decision (2026-12-17):** use the NASA 55-tonne supersonic concept engine for both aircraft and say so openly, if real tables exist.

**Result: real tables exist for only part of the range.**

| Source | Covers | Use |
|---|---|---|
| NASA (Berton et al., 2020) | 3 operating points, including Mach 1.4 cruise | Check the cruise point |
| MIT pyNA table, saved in `engine/mit_stca/` | 1,760 points, Mach 0 to 0.5, below 4,500 m | Check low speed |
| Nothing found | Mach 0.5 to 1.4, and above 4,500 m | **Calculated** by `scripts/engine_table.py` |
| NASA Aviary (6 tables checked) | Mach 0.9 or lower, other engines | Not used |
| NASA TP-3001 (F404 engine) | Compares ways of measuring thrust | No usable table |

MIT's table matches NASA's fuel use per unit of thrust within about 0.5% at the two points they share. The full NASA "release package" is cited by MIT but no public download was found. Asking NASA Glenn or MIT for it is the only way to get a complete published table.

## From NASA's notes for the C608 file
1. **The nose is already tilted up.** The shape is rotated 2.15° to include the design angle, so "0°" in this study means 2.15° for the aircraft body.
2. **Air flows through the engine.** The file has engine intake and exhaust surfaces that need their own settings. NASA gives those settings **only for Mach 1.4**. For the other 8 speeds, the fan face stays at Mach 0.40 and the exhausts keep the same engine ratios (PROPOSED). Both aircraft use the same settings.
3. NASA's notes are labelled "PRELIMINARY, for evaluation purposes before official release".
