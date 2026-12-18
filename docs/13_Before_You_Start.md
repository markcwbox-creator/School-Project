# Before you start: what is ready, what is missing, what needs your decision

Written 2026-12-17. This page is for you, not for the report.

## Ready
| Item | Evidence |
|---|---|
| SU2 runs on this PC | ONERA M6 example converged, `results/benchmark/onera_m6_tutorial/` |
| RCAIDE runs and uses only our table | Doc 11 §8 |
| Run list | `runs/planned/experiment_matrix.csv`, 238 runs |
| F-8 case list | Doc 09, `config/calibration_f8.json` |
| C608 file | Downloaded from NASA, no threats found, measured: `geometry/c608_summary.json` |
| C608 body without its wing | One closed solid, no gaps in its surface mesh |
| F-8 wind-tunnel values | 44 exact points with 7 quantities each, `validation/f8_owra/wind_tunnel_points.csv` |

## Not built yet
| # | Item | Needed for |
|---|---|---|
| 1 | Meshing script | Stages 1–5 |
| 2 | F-8 model geometry | Stage 2 |
| 5 | Oblique wing geometry | Stage 3 |
| 6 | RANS mesh for the C608. This is the hardest item and may not work | Stage 5 |
| 7 | Friction calculation and batch runner | Stages 2–5 |
| 8 | Engine table | Stage 6 |
| 9 | Full mission and uncertainty scripts | Stages 6–7 |
| 10 | `config/su2_euler_template.cfg` still has older numerical settings; change it to match the ONERA M6 example | Stages 1–5 |

## Decisions
| # | Decision | Suggested answer | Why |
|---|---|---|---|
| 1 | Wing designs | 3 aspect ratios (6, 8, 10) × 3 pivots, not 22 × 3 | 66 designs would need 528 screening runs |
| 2 | Wing shape and airfoil | The F-8 Ames wing shape and airfoils | It is the one we check against wind-tunnel data |
| 3 | Mach 1.7 and 2.0 | Remove | The F-8 data stops at Mach 1.40 and NASA's C608 case is Mach 1.4 |
| 4 | Cruise altitude | 53,200 ft (16,215 m), replacing 16,800 m | It is NASA's official C608 condition |
| 5 | Wing attachment | Above or below the body | Above matches the F-8 model, but the C608's engine intake is on top of the body, behind the wing. Below keeps the wing's airflow out of the intake, but differs from the F-8 check |
| 6 | Starting weight | **No suggestion yet** | Needs a NASA source that can be cited |
| 7 | "800 miles" | Statute miles (1,287 km) | Your wording was "regular mile" |
| 8 | Design goal of 10% | Report the measured difference with its 95% interval | You noted that the 10% figure was wrong |
| 9 | Wing area to hold constant | 57.7 m² (includes the part through the body) | It is the usual way to define wing area. The other choice is 45.1 m², only the part outside the body. **74.32 m² must not be used as the wing size** |

## Time on this PC
Measured: 3.62 seconds per step per million cells (ONERA M6, 8 threads). The number of steps for an aircraft is not known yet, so this uses 200 to 1,000 steps.

| Work | Estimate |
|---|---|
| One coarse C608 run | 18 to 90 minutes |
| All 233 Euler runs | 80 to 400 hours of computer time |
| 5 RANS runs | Not measured yet |

This assumes time grows in step with cell count. Memory for the 11.2-million-cell mesh has not been tested.

## Engine table: what was found
**Your decision (2026-12-17):** use the NASA 55-tonne supersonic concept engine for both aircraft and say so openly, if real tables exist.

**Result: real tables exist for only part of the range.**

| Source | Covers | Use |
|---|---|---|
| NASA (Berton et al., 2020) | 3 operating points, including Mach 1.4 cruise | Check the cruise point |
| MIT pyNA table, saved in `engine/mit_stca/` | 1,760 points, Mach 0 to 0.5, below 4,500 m | Check low speed |
| Nothing found | Mach 0.5 to 1.4, and above 4,500 m | **Must be calculated** |
| NASA Aviary (6 tables checked) | Mach 0.9 or lower, other engines | Not used |
| NASA TP-3001 (F404 engine) | Compares ways of measuring thrust | No usable table |

MIT's table matches NASA's fuel use per unit of thrust within about 0.5% at the two points they share. The full NASA "release package" is cited by MIT but no public download was found. Asking NASA Glenn or MIT for it is the only way to get a complete published table.

## From NASA's notes for the C608 file
1. **The nose is already tilted up.** The shape is rotated 2.15° to include the design angle, so "0°" in this study means 2.15° for the aircraft body.
2. **Air flows through the engine.** The file has engine intake and exhaust surfaces that need their own settings. NASA gives those settings **only for Mach 1.4**. The method for the other 8 speeds is not decided yet. Both aircraft must use the same settings.
3. NASA's notes are labelled "PRELIMINARY, for evaluation purposes before official release".
