# Before you start: what is ready, what is missing, what needs your decision

Written 2026-12-17, updated 2026-12-18. This page is for you, not for the report.

## What works (updated 2026-12-18)
| Step | Script | Tested how |
|---|---|---|
| Meshes: ONERA, F-8, both C608 versions | `make_mesh.py`, `shapes.py` | All coarse meshes pass every check. ONERA medium and fine pass too |
| Flow runs | `run_case.py` | Real runs finished on this PC |
| Wind-tunnel checks | `compare_onera.py`, `compare_f8.py` | Real results. **Some checks failed, see below** |
| Engine intake check | `intake_check.py` | Real C608 run |
| Wing choice and mesh error | `pick_wing.py`, `mesh_check.py` | Both refuse to answer while runs are missing. Not yet run on full data |
| Friction, lift and drag tables | `friction.py`, `aero_tables.py` | Friction matches standard charts. Tables tested with fake data |
| Engine table | `engine_table.py` | Fuel use within 1% of NASA and MIT at low speed |
| 800-mile flight and uncertainty | `mission/fly.py`, `check_mission.py`, `uncertainty.py` | Tested with fake data. Independent checks within 1.2% |
| AWS package | `aws/` | **Written but not tested.** It needs downloads that you have not approved yet |

## What does not work yet
| Problem | What it means | Next step |
|---|---|---|
| ONERA mesh error is 19%, limit 2% | The three meshes do not show a steady trend | Extra-fine run on AWS |
| F-8 lift is 0.04 to 0.05 too high, limit 0.03 | Probably missing friction, not proven | Remaining 9 runs, then a friction run |
| Friction (RANS) runs | The 6 runs are on the list, but the runner skips them | Use SU2's official ONERA friction mesh first. A C608 friction mesh is hard and may not work |
| Medium and fine C608 meshes | Never built. They may need more than 32 GB of memory | Build on AWS |
| Uncertainty sizes in `config/mission.json` | Placeholders | Replace with the errors measured in Stages 1 to 5 |

## Decisions
| # | Decision | Suggested answer | Why |
|---|---|---|---|
| 1 | Wing designs | 3 aspect ratios (6, 8, 10) × 3 pivots, not 22 × 3 | 66 designs would need 528 screening runs |
| 2 | Wing shape and airfoil | The F-8 Ames wing shape and airfoils | It is the one we check against wind-tunnel data |
| 3 | Mach 1.7 and 2.0 | Remove | The F-8 data stops at Mach 1.40 and NASA's C608 case is Mach 1.4 |
| 4 | Cruise altitude | 53,200 ft (16,215 m), replacing 16,800 m | It is NASA's official C608 condition |
| 5 | Wing attachment | **DECIDED 2026-12-17: below the body** | Stage 3B tests the reason with 3 above-body runs. Its limits (1% and 0.02) are proposals |
| 6 | Starting weight | **No suggestion yet** | Needs a NASA source that can be cited |
| 7 | "800 miles" | Statute miles (1,287 km) | Your wording was "regular mile" |
| 8 | Design goal of 10% | Report the measured difference with its 95% interval | You noted that the 10% figure was wrong |
| 9 | Wing area to hold constant | 57.7 m² (includes the part through the body) | It is the usual way to define wing area. The other choice is 45.1 m², only the part outside the body. **74.32 m² must not be used as the wing size** |

## Choices marked PROPOSED
These are my suggestions, in files you can edit: `config/design.json` (wing area, pivot 20.68 m from the nose, gap, vertical pivot, closed cabin-air intake), `config/mission.json` (start weight 11,340 kg from an unverified source, climb rates, engine size) and `config/engine.json` (part efficiencies).

## Time and memory measured on this PC
| Run | Cells | Time (8 threads) | Memory |
|---|---|---|---|
| ONERA coarse / medium / fine | 0.20 / 0.52 / 1.38 million | 4 / 8 / 25 minutes | 0.5 / 1.2 / 2.9 GB |
| F-8 coarse | 0.93 million | 31 to 47 minutes, sharing the processor | 2.4 GB |
| C608 oblique coarse | 1.52 million | 25 minutes | 3.7 GB |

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
