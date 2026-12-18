> **Superseded 2026-12-17 by [12_Full_Procedure.md](12_Full_Procedure.md).** Kept for its history.

# 5. Procedure (draft for the rubric "Masterful" level)

> Status tags: **CONFIRMED** (from your research doc), **PROPOSED** (my suggestion, needs your OK), **OPEN** (needs an answer, see [05_Open_Questions.md](05_Open_Questions.md)).
> Every number lives in `config/study.json`. Change it there, never only in this text.
> For the map of which file feeds which step, see [02_Data_Flow.md](02_Data_Flow.md).

## 5.0 Overview
The study is an **iterative workflow with validation gates**. Cheap screening (VSPAERO) narrows hundreds of wing configurations down to a few. A medium-fidelity Euler CFD dataset (SU2) is the main result. A small number of high-fidelity RANS runs check it. The aerodynamic database then flies an 800-mile mission in JSBSim with a documented engine model, and the fuel difference is reported with a propagated uncertainty (Monte Carlo, n ≥ 1000).

**Scope (narrow angle-of-attack band, PROPOSED):** results cover steady, 1-g, straight flight only (climb, cruise, acceleration, descent). Takeoff, landing, stall, manoeuvres and gusts are outside the scope. At each flight condition SU2 runs only in a narrow band of angles of attack around the angle needed between start-of-mission and end-of-mission weight (predicted by VSPAERO). Outside that band the database is left empty, and a configuration needing an angle outside it is marked NO_TRIM. After every JSBSim mission the logged angle of attack is checked to stay inside the band.

**Independent variables:** configuration (baseline C608 vs oblique), aspect ratio, pivot position, sweep angle (0–60°).
**Dependent variable:** fuel burned (kg) over the mission, excluding takeoff and landing.
**Controls (held identical for both aircraft):** wing area, reference area/length/moment point, payload 200 kg, takeoff weight, engine model (dry thrust only, no afterburner), ISA atmosphere, mission profile, mesh-sizing rules and refinement factors, solver settings, convergence criteria.

**Not controlled, but measured and reported:** wing volume. It can differ between designs and affects supersonic wave drag, so each design's value is listed beside its results.

**Geometry check:** each SU2 mesh must match its CAD file's surface area and volume to within 0.5%.

## 5.1 Software (installed 15 Dec 2026; `setup/check_install.py` re-checks it)
| Tool | Version | Role |
|---|---|---|
| Python | 3.13.13 | glue, analysis |
| OpenVSP / VSPAERO (+ Python API) | 3.50.4 | geometry, low-fidelity aero, parasite-drag tool |
| Gmsh (Python API) | 4.15.2 | meshing |
| SU2 | 8.6.0 (Windows OpenMP build on PC; Linux MPI build on Kaggle/AWS) | Euler and RANS CFD |
| pyCycle + OpenMDAO | 4.4.0 / 3.45.2 | engine deck (if Q7 = option A) |
| JSBSim (Python) | 1.3.3 | mission flight simulation |
| numpy, scipy, pandas, matplotlib, scikit-learn | current | statistics, plots, surrogate fits |
| ParaView | latest | looking at flow fields |
| WebPlotDigitizer | web | extracting validation data from report figures |

Every run writes the versions it used into its output folder (`run_info.json`), so any result can be traced and reproduced.

## 5.2 Numbered steps

### Phase A: Setup
| Step | Action | Tool / key settings | Input | Output |
|---|---|---|---|---|
| A1 | Install and check the toolchain | `setup/setup_windows.ps1`, then `python setup/check_install.py` | — | `results/env_check.txt` |
| A2 | Freeze study parameters | edit `config/study.json`; every value tagged with a source | answers to open questions | `config/study.json` (committed to git) |
| A3 | Compute flight conditions | `python scripts/isa.py --table` (ISA, 0–32 km, Sutherland viscosity) | `study.json` | `results/flight_conditions.csv` (T, p, ρ, a, V, Re, y₁) |
| A4 | Generate run list | `python scripts/run_matrix.py` | `study.json` | `runs/planned/T*.csv`, one `case_id` per run |

### Phase B: Geometry
| Step | Action | Tool / key settings | Input | Output |
|---|---|---|---|---|
| B1 | Import baseline, set reference values | OpenVSP; S_ref, c_ref, moment point from Park & Carter (2021) — **OPEN** | C608 file (**OPEN Q1**) | `geometry/C608_baseline.vsp3`, `.step` |
| B2 | Remove the wing, close the body | OpenVSP (delete wing component) or FreeCAD for STEP | B1 | `geometry/C608_body.step` |
| B3 | Build oblique wings | OpenVSP API script: area = C608 wing area (**CONFIRMED**), AR from list, planform + airfoil (**OPEN Q5**), pivot at 50/75/90 % root chord (**OPEN Q2**) | B2, `study.json` | `geometry/OW_AR{ar}_P{piv}.vsp3` + `.step` (wing unswept) |
| B4 | Geometry check | OpenVSP CompGeom: wetted area, volume, watertightness | B3 | `geometry/geometry_report.csv` |
| B5 | Pilot timing | one VSPAERO, one Euler L2 and one RANS L2 run, timed | B3, C2 | `results/pilot_timing.csv`. **Rule:** if Euler L2 > 2 h/run, cut T2c to one neighbouring AR |

### Phase C: Meshing (detail in [03_Meshing_Explained.md](03_Meshing_Explained.md))
| Step | Action | Key settings (PROPOSED) | Output |
|---|---|---|---|
| C1 | VSPAERO panel mesh, 3 levels | spanwise/chordwise tessellation ×0.5, ×1, ×2 | `meshes/vlm/*_VLM-{C,M,F}` |
| C2 | Euler volume mesh, 3 levels | Gmsh OCC import, sweep by rotating the wing about the pivot axis, full-span (asymmetric), far-field sphere at 20 body lengths, LE 0.3 % c, TE 0.5 % c, mid-chord 1.5 % c, growth ≤ 1.2, `Mesh.MeshSizeFactor` = 1.4 / 1.0 / 0.714 (r = 1.4), HXT 3D algorithm, Netgen optimize, 1 thread (repeatable) | `meshes/{case}_L1/L2/L3.su2`, `mesh_report.json` |
| C3 | RANS mesh, 3 levels | as C2 + prism layers: first cell for y⁺ ≤ 1 from `isa.py`, growth 1.15, layers until ≥ boundary-layer thickness. First-cell height scaled with the level factor | `meshes/{case}_R1/R2/R3.su2` |
| C4 | Quality check | reject if any inverted cell, > 0.1 % cells with SICN < 0.1, tet aspect ratio > 50 | `mesh_report.json` |

### Phase D: Validation gates (must pass before Phase F)
| Step | Gate | Runs | Data compared against |
|---|---|---|---|
| D1 | **G0** solver check | SU2's ONERA M6 tutorial, unchanged | SU2 tutorial convergence (density residual drop ≥ 6 orders) |
| D2 | **G1** ONERA M6 (transonic shock, Mach 0.8395, α = 3.06°) | Euler on 3 Gmsh levels + SU2's tutorial mesh; RANS on 3 levels | Schmitt & Charpin (1979), AGARD AR-138: Cp at 7 span stations |
| D3 | **G2** oblique wing on a body | VSPAERO + Euler(+friction) on a rebuilt model | NASA TM X-62,256 wind-tunnel forces, digitized 3× with WebPlotDigitizer (spread = digitizing error). **OPEN:** which Mach/sweep cases the report contains |
| D4 | **G3** C608 mesh convergence | Euler L1/L2/L3 on baseline + one oblique config at Mach 1.4 cruise | GCI method (Celik et al., 2008) |

### Phase E: Tier 1, VSPAERO screening
| Step | Action | Key settings | Output |
|---|---|---|---|
| E1 | Run all geometries | VSPAERO through `vsp.ExecAnalysis("VSPAEROSweep")`. Vortex-lattice; α = −4…12° in 1° steps (17 points, cheap: see [06_AoA_Strategy.md](06_AoA_Strategy.md)); Mach = all conditions **except** 0.95–1.1 (linear theory is invalid at transonic speeds). Subsonic solver for M < 1, supersonic for M > 1 (**OPEN Q8**) | `results/T1/{case}.polar` |
| E2 | Summarize | Python: CL_α, CD_i, Cm_α, **the α range the mission needs at each condition (start/end weight) → SU2 bracket angles**, best sweep per Mach, rough fuel score (same friction + engine for all) | `results/T1_summary.csv` |
| E3 | Promote | rule **P1** (section 5.6) | `results/T1_promoted.csv` |

### Phase F: Tier 2, SU2 Euler (main dataset)
| Step | Action | Key settings | Output |
|---|---|---|---|
| F1 | Candidate screening (T2a) | promoted configs × Mach {0.9, 1.4} × 3 sweeps around the T1 optimum × α {0, 2.5, 5} | `results/T2a/…` → rule **P2** |
| F2 | Main dataset (T2b) | chosen config: the steady Mach/sweep rows of your draft table (34 rows) × 2–3 bracket angles; baseline 11 Machs × 2–3 (budget option **Q14**: 102–135 runs) | `results/T2b/…` |
| F3 | AR sensitivity (T2c) | 2 neighbouring ARs × 11 conditions × 2 best sweeps × 3 α | `results/T2c/…` |
| F4 | Friction drag | OpenVSP Parasite Drag tool: turbulent flat-plate Cf, form factors, wetted areas from B4, Re from A3 | `results/friction.csv` |
| F5 | Build database | `scripts/aoa_model.py`: SU2 angles only, fitted with a straight lift line and a quadratic drag polar inside the band (2-angle budget option: multi-fidelity with VSPAERO, see doc 06). **No extrapolation:** outside the SU2 angles = empty (OUT_OF_RANGE). CD_total = CD_Euler + CD_friction; also CL, Cm, roll Cl, yaw Cn (the oblique wing is asymmetric) | `results/aero_database.csv` |

**SU2 Euler settings (PROPOSED, template `config/su2_euler_template.cfg`):** `SOLVER= EULER`; `CONV_NUM_METHOD_FLOW= ROE` with `MUSCL_FLOW= YES`, `SLOPE_LIMITER_FLOW= VENKATAKRISHNAN` (handles shocks); `TIME_DISCRE_FLOW= EULER_IMPLICIT`; `CFL_ADAPT= YES`; `LINEAR_SOLVER= FGMRES`, `ILU`; freestream from ISA (`FREESTREAM_PRESSURE`, `FREESTREAM_TEMPERATURE`); `REF_AREA` = C608 S_ref for **every** configuration; `MARKER_EULER= (aircraft)`, `MARKER_FAR= (farfield)`; start each α from the previous α's solution (`RESTART_SOL`).
**Convergence (iterative):** converged when CL and CD both change by < 1×10⁻⁵ over the last 100 iterations (Cauchy criterion) **and** the density residual has dropped ≥ 5 orders, or after 5,000 iterations. A run that hits 5,000 without the Cauchy criterion is flagged and averaged over its last 500 iterations (reported as such).

### Phase G: Tier 3, SU2 RANS spot checks (AWS)
| Step | Action | Key settings | Output |
|---|---|---|---|
| G1 | RANS runs (selected by rule **P3**) | `SOLVER= RANS`, `KIND_TURB_MODEL= SA`, no-slip adiabatic walls (`MARKER_HEATFLUX`), Re from ISA, y⁺ check | `results/T3/…` |
| G2 | **Gate G4** Euler+friction vs RANS | section 5.5 | `results/gates.md` |
| G3 | Correct (only if G4 fails) | fit viscous increment ΔCD = CD_RANS − CD_Euler vs Mach. Apply to the database and report it | updated `aero_database.csv` |

### Phase H: Drag to fuel
| Step | Action | Detail | Output |
|---|---|---|---|
| H1 | Engine deck | **OPEN Q7** (recommended: NASA pyCycle mixed-flow turbofan, see doc 04). **Dry thrust only: no afterburner at any point (CONFIRMED).** Grid over Mach × altitude × throttle, idle to maximum dry | `engine/engine_deck.csv` (thrust, fuel flow, max dry thrust) |
| H1b | Reachability check | for every flight condition and configuration: thrust required (from the aero database, at the best sweep for the oblique wing) vs maximum dry thrust. If required > available, mark the point **UNREACHABLE_DRY** and record the shortfall (N and %). Never force it: no afterburner, no extra throttle. The CFD for these points still runs, because thrust required can only be known after drag is computed | `results/reachability.csv` (config, Mach, alt, T_required, T_max_dry, margin, REACHABLE / UNREACHABLE_DRY) |
| H2 | Mission definition | segments from your flight table: climb → subsonic cruise (M0.9, 11 km) → transonic → supersonic accel → supersonic cruise (M1.4, 16.8 km) → decel → descent. Total 800 mi (**OPEN Q4:** distance per segment, upper envelope to M2.0?) | `config/mission.json` |
| H3 | Sweep schedule | for each Mach, the sweep giving lowest fuel flow at the required CL (from the database). Baseline has no sweep variable | `results/sweep_schedule.csv` |
| H4 | Python mission integrator | each 10 s step: CL = W/(qS); find α from CL(α, M, Λ); CD from table; thrust needed T = D + W·sin γ + (W/g)·dV/dt; engine deck → throttle → fuel flow; W ← W − ṁ_f·g·Δt | `results/mission/{config}_python.csv` |
| H5 | JSBSim mission | aircraft XML: 3-D tables CL, CD, Cm, Cl, Cn vs α, Mach, sweep (sweep = custom property set by the schedule). Engine from H1. Script XML + altitude/Mach-hold autopilot flies H2. JSBSim's atmosphere is the US Standard Atmosphere 1976, which equals ISA in this range. Cite Berndt (2004), *JSBSim: An open source flight dynamics model in C++*, AIAA 2004-4923, for the fuel-burn method | `results/mission/{config}_jsbsim.csv` |
| H6 | Cross-check | JSBSim fuel vs Python fuel within 2 % (**PROPOSED**). Otherwise find the cause before using either | `results/gates.md` |
| H7 | Weight sensitivity | the oblique pivot adds structure weight that the CFD can't see. Rerun with +0 … +500 kg empty weight to find the break-even pivot weight (**PROPOSED**) | `results/final/breakeven.csv` |

### Phase I: Uncertainty and statistics
| Step | Action | Detail |
|---|---|---|
| I1 | Error sources | angle-of-attack fit (leave-one-out error; gate G5), mesh (GCI from G3), solver-vs-experiment (G1/G2 error), Euler-vs-RANS (G4), friction model (±10 %, PROPOSED), engine (±5 % TSFC, shared by both aircraft) |
| I2 | Surrogate | Gaussian-process fit (scikit-learn) of CD(α, M, Λ) on the ≥ 165-point T2b set; leave-one-out cross-validation error ≤ 2 % (**PROPOSED**) |
| I3 | Monte Carlo | n = 2,000 samples: perturb CD and engine by the errors above (engine error correlated between aircraft), refly H4 each time |
| I4a | Reachable envelope | table and chart showing which Mach/altitude points each configuration can reach on dry thrust. An extra configuration reaching a point the baseline can't (or the reverse) is itself a result |
| I4 | Report | fuel per aircraft and ΔFuel (handling of unreachable segments: **OPEN Q13**): mean, SD, standard error, 95 % interval. Violin plots with quartiles. Design goal met if the whole 95 % interval of fuel saving is ≥ 10 % (**OPEN Q9:** you noted the 10 % figure needs revisiting) |

## 5.3 Run matrix (from `scripts/run_matrix.py`; numbers update automatically)
| Tier | What varies | Count |
|---|---|---|
| T1 VSPAERO | 22 AR × 3 pivots × 5 sweeps × 8 Mach × 6 α (+ baseline) | **15,888** flow conditions in **331** VSPAERO executions |
| T1 panel convergence | 3 levels × 2 aircraft | 6 |
| G1 ONERA M6 | Euler 3 levels + tutorial mesh; RANS 3 levels | 4 + 3 |
| G2 oblique wing-body | ~3 Mach × 3 sweeps × 4 α + mesh check (**OPEN**) | ~38 |
| T2a SU2 Euler screening | 4 candidates × 2 Mach × 3 sweeps × 3 α | 72 |
| T2b SU2 Euler main | 11 conditions × 5 sweeps × 3 α + baseline 11 × 3 | 198 |
| T2c AR sensitivity | 2 ARs × 11 × 2 sweeps × 3 α | 132 |
| G3 C608 mesh study | L1 + L3 extra runs, 2 aircraft | 4 |
| T3 RANS | mesh study 3, +2 α, 5 spot checks, 2 baseline | 12 |
| **Totals** | | **448 Euler, 15 RANS** |

Rough compute (to be replaced by B5 pilot timing): VSPAERO ~130 h (PC), Euler ~450 h on 8 cores (PC + Kaggle), RANS ~180 h on a large AWS instance. If the pilot shows this is too much, the rule in B5 cuts T2c first, then reduces T2b sweeps from 5 to 4.

## 5.4 Mesh refinement (rubric: ≥ 3 levels)
Three levels at **every** fidelity: VLM-C/M/F (VSPAERO), L1/L2/L3 (Euler), R1/R2/R3 (RANS), each made from a single size factor with constant ratio r = 1.4. Applied to: ONERA M6 (G1), the oblique wing-body (G2), the C608 baseline and the chosen oblique config (G3, T3).

## 5.5 Pass/fail criteria for each gate (PROPOSED numbers)
| Gate | Quantity | Pass if | If it fails |
|---|---|---|---|
| G0 | SU2 tutorial | runs and density residual drops ≥ 6 orders | fix installation |
| G1 Euler | Cp vs experiment, 7 stations | mean \|ΔCp\| ≤ 0.10 away from the shock; shock position within ±8 % chord at 20–80 % span | refine mesh near the shock, re-check |
| G1 RANS | same | mean \|ΔCp\| ≤ 0.07; shock within ±5 % chord; y⁺ ≤ 1 on ≥ 95 % of the surface | adjust prism layers |
| G1 mesh | GCI (CL, CD) | GCI₂₃ ≤ 2 % CL, ≤ 5 % CD; asymptotic ratio 0.9–1.1 | add a finer level |
| G2 SU2 | CL_α / CD_min / Cm_α / roll trend | within 5 % / 10 % / 15 % / correct sign | investigate (geometry rebuild, mesh) |
| G2 VSPAERO | CL_α / Cm_α | within 10 % / 20 % | restrict VSPAERO to ranking only, not values |
| G3 | GCI on C608 | as G1 mesh | L3 becomes the production mesh |
| G5 | angle-of-attack fit inside the band | one extra SU2 angle halfway between two fitted angles at 4 conditions, left out of the fit: \|ΔCL\| ≤ 0.015 and \|ΔCD\| ≤ 10 counts (or 5 %) | add a 4th SU2 angle at that condition type |
| G4 | Euler+friction vs RANS | \|ΔCD\| ≤ 10 % of CD_RANS; \|ΔCL\| ≤ 5 %; ΔCD(oblique − baseline) same sign and within 25 % | viscous correction (step G3); report it |
| H6 | JSBSim vs Python fuel | within 2 % | debug before using either |

## 5.6 Rules for promoting candidates
- **P1 (VSPAERO → SU2 screening):** drop any configuration that (a) fails to run, (b) needs α > 10° to make cruise lift, or (c) can't be trimmed in pitch. Rank the rest by rough mission fuel. Promote the **best 4**, plus any within 3 % of the best (cap 6), making sure **at least 2 pivot positions** are represented.
- **P2 (SU2 screening → main dataset):** pick the lowest Euler+friction mission fuel. If the top two are closer than their combined mesh uncertainty (2 × GCI), pick the **lower AR** (lower structural risk) and keep the other as a T2c neighbour.
- **P3 (→ RANS):** (1) Mach 1.4 cruise at the scheduled sweep (3 α, mesh study); (2) the transonic points M 0.95 and 1.05; (3) the highest sweep at the highest Mach; (4) the highest α in the mission; (5) the point with the largest VSPAERO–SU2 disagreement; (6) baseline at M 1.4 and M 0.9.

## 5.7 Reproducibility
- Everything is in git: configs, scripts, run lists, results CSVs. Big meshes and solution files stay out of git and are regenerated by script from the committed inputs.
- Each run folder holds `run_info.json` (software versions, case_id, config hash, wall time, iteration count, converged yes/no).
- Gmsh runs on 1 thread so the same input gives the same mesh.

## References used in this section
- Celik, I. B., et al. (2008). Procedure for estimation and reporting of uncertainty due to discretization in CFD applications. *Journal of Fluids Engineering, 130*(7), 078001.
- Roache, P. J. (1994). Perspective: A method for uniform reporting of grid refinement studies. *Journal of Fluids Engineering, 116*(3), 405–413.
- Schmitt, V., & Charpin, F. (1979). Pressure distributions on the ONERA-M6-wing at transonic Mach numbers. AGARD AR-138.
- Berndt, J. S. (2004). JSBSim: An open source flight dynamics model in C++. AIAA 2004-4923.
- Graham, Jones & Boltz (1973), NASA TM X-62,256; Park & Carter (2021); Jasa et al. (2019) — see your works-cited list and doc 04.
