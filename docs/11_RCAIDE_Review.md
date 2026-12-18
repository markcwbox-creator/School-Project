# 11 — RCAIDE review (replacement for SUAVE)

Written 2026-12-17, after reading RCAIDE's source code, README, validation notes and tutorials. **Update, same day: the native Windows install is blocked (§6), and the Linux container version works (§8). Corrections to the first version are listed in §7.** Every claim below has a link you can open to check it. Code links point to one fixed version of the code (commit `a3165c5`), so the line numbers won't shift.

## 1. Why the switch

`docs/10_SUAVE_Environment_Test.md` found three problems with official SUAVE 2.5.2:

1. It needs a 2018 scikit-learn, which Windows Smart App Control blocks.
2. It needs Python 3.9 or older.
3. Its SU2 option takes only **lift** from SU2. Drag comes from SUAVE's own textbook formulas and a second geometry.

The user's decision (2026-12-17) was to use the newer, maintained software. That is RCAIDE, built by the research group that now carries SUAVE's line of work.

## 2. What RCAIDE is (checkable facts)

| Fact | Value | Where to check |
|---|---|---|
| Full name | Research Community Aerospace Interdisciplinary Design Environment | [README](https://github.com/leadsgroup/RCAIDE_LEADS/blob/a3165c5f08375d5bdfc05cf9ac4b8bac64a03f7e/README.md) |
| Developer | LEADS lab, University of Illinois Urbana-Champaign (Prof. Matthew Clarke) | README, "Contributing" |
| Package | `RCAIDE-LEADS` 2.5.1, published 2026-12-16 (13 releases since Dec 2024) | https://pypi.org/project/RCAIDE-LEADS/2.5.1/ |
| Code type | **Pure Python** (`py3-none-any` wheel, 3.8 MB). No compiled files of its own, and all of it can be read. Its *dependencies* do contain compiled files, and Windows blocks some of them (§6). | PyPI "Download files" |
| Wheel SHA-256 | `59ae354393bbeebca5e92dd3b9a59168c4b9fc2277afde59b1975ef6ddc9f3e9` | PyPI "Download files" → "view hashes" |
| Python | 3.10–3.13 (your normal Python 3.13 qualifies) | PyPI classifiers |
| Licence | AGPL-3.0. Fine for a public school project that uses it unmodified. | PyPI / `LICENSE` |
| Main paper | Clarke, M. A., Guidotti, M., Shekar, S. S., Molloy, A., Boggan, C., & Guerrero, Y. N. (2026). RCAIDE: A multidisciplinary analysis toolbox for aircraft design and flight simulation. *Aerospace Science and Technology, 177*, 112328. https://doi.org/10.1016/j.ast.2026.112328 | Crossref lists a CC BY 4.0 licence (open access) |

**Paper:** the user saved the PDF from the publisher on 2026-12-17. It's at `docs/papers/rcaide/Clarke_2026_RCAIDE_AST_112328.pdf` (18 pages, SHA-256 `f6affc42…faef68`, logged), and the PDF's own metadata gives the same DOI. The article states "open access article under the CC BY license" (p. 1). Its findings are compared with the code in §3.6.

## 3. The key questions, answered from the code

### 3.1 Can RCAIDE use SU2's lift **and** drag (one geometry)?

**Not built in.** RCAIDE has no SU2 interface today. The README says the team is "actively working on a SU2 interface" ([README line 260](https://github.com/leadsgroup/RCAIDE_LEADS/blob/a3165c5f08375d5bdfc05cf9ac4b8bac64a03f7e/README.md?plain=1#L260)) and lists it on the roadmap (line 336). Its built-in aerodynamics options are a vortex-lattice method (VLM) and AVL. Both build their own geometry, and both add textbook drag formulas.

**But option A fits cleanly**, without editing RCAIDE:

- The mission calls the aerodynamics model as `aerodynamics_model(segment, vehicle)` ([Update/aerodynamics.py line 43](https://github.com/leadsgroup/RCAIDE_LEADS/blob/a3165c5f08375d5bdfc05cf9ac4b8bac64a03f7e/RCAIDE/Library/Mission/Common/Update/aerodynamics.py#L43)).
- It then reads only two numbers back: `coefficients.lift.total` and `coefficients.drag.total` (lines 46–47). It turns them into forces as `F = −CD·q·Sref` (line 59).
- So a small class in *our* repo (`scripts/`) can subclass RCAIDE's base `Aerodynamics` class ([Aerodynamics.py](https://github.com/leadsgroup/RCAIDE_LEADS/blob/a3165c5f08375d5bdfc05cf9ac4b8bac64a03f7e/RCAIDE/Framework/Analyses/Aerodynamics/Aerodynamics.py)). It would read SU2's CL/CD table and write those two numbers. Then **every lift and drag value in the mission comes from SU2 on the STEP geometry.**
- Two small requirements, found in the code:
  - The vehicle must contain a wing tagged `main_wing` with a mean aerodynamic chord and a span (lines 37–38). These are used only to turn moment coefficients into moments, and our class sets those coefficients to zero. They will be filled with the STEP/NASA values.
  - The mission's set-up step checks for a `process.compute` entry, but the base `Aerodynamics` class does **not** create `process`, so our class must create an empty one itself ([Pre_Process/aerodynamics.py line 86](https://github.com/leadsgroup/RCAIDE_LEADS/blob/a3165c5f08375d5bdfc05cf9ac4b8bac64a03f7e/RCAIDE/Library/Mission/Common/Pre_Process/aerodynamics.py#L86)).
  - **Both are to be confirmed in the first test (§5).**

### 3.2 Supersonic flight

- **Mission:** the official Concorde tutorial flies climbs to Mach 2.02 and a cruise segment at constant Mach and altitude. It uses the US Standard Atmosphere 1976, the same model this study uses ([tutorial line 838](https://github.com/leadsgroup/RCAIDE_LEADS/blob/a3165c5f08375d5bdfc05cf9ac4b8bac64a03f7e/Tutorials/Simulation_Turbojet_Supersonic_Aircraft_4500nmi_Mission/Concorde.py#L838)). So the mission solver handles supersonic segments.
- **Mission equations:** each segment solves a force balance (`force_x`, `force_z`) for throttle and angle of attack (tutorial lines 902–903 onward). No moment trim is required unless asked for.
- **Built-in supersonic aerodynamics:** the VLM is trained at Mach values up to 3.5 ([VLM line 86](https://github.com/leadsgroup/RCAIDE_LEADS/blob/a3165c5f08375d5bdfc05cf9ac4b8bac64a03f7e/RCAIDE/Framework/Analyses/Aerodynamics/Vortex_Lattice_Method.py#L86)). However, **the validation folder contains no supersonic test case**. The validation tests cover the NASA CRM at Mach 0.85, the Navion, a Boeing 737 for noise, Boeing 787 payload-range, and the GE90 turbofan ([VnV/Validation](https://github.com/leadsgroup/RCAIDE_LEADS/tree/a3165c5f08375d5bdfc05cf9ac4b8bac64a03f7e/VnV/Validation)). **This is a further reason to use SU2 for aerodynamics** rather than RCAIDE's own supersonic estimates.

### 3.3 Engine and "no afterburner"

- RCAIDE has turbojet and turbofan models with off-design matching (files under `RCAIDE/Library/Methods/Powertrain/Propulsors/`).
- **The afterburner is off by default:** `afterburner_active = False` ([Turbojet.py line 195](https://github.com/leadsgroup/RCAIDE_LEADS/blob/a3165c5f08375d5bdfc05cf9ac4b8bac64a03f7e/RCAIDE/Library/Components/Powertrain/Propulsors/Turbojet.py#L195)). The Concorde tutorial switches it on explicitly (lines 748, 759). Our setup will never set it, and a test will check that it stays `False`.
- **Validation:** the turbofan model is checked against GE90-94B fuel flow from Roux's engine handbook ([test_turbofan_validation.py](https://github.com/leadsgroup/RCAIDE_LEADS/blob/a3165c5f08375d5bdfc05cf9ac4b8bac64a03f7e/VnV/Validation/propulsors/test_turbofan_validation.py)). **There's no turbojet validation case.** Engine choice is still open question Q7.

### 3.4 Speed the aircraft can't reach (SPEED_LIMITED)

The throttle is an unknown the solver finds. Whether it caps throttle at 1.0, or reports a value above 1.0 when thrust is short, was **not confirmed from the code** (it isn't in the files read). The first test must check this, because the study's rule is: dry thrust only, fly the fastest reachable speed, and flag the run.

### 3.5 Security points found in the code

- **Pickle loading exists, but it's switched off by default.** The VLM can reload saved training data with `pickle.load` ([VLM line 175](https://github.com/leadsgroup/RCAIDE_LEADS/blob/a3165c5f08375d5bdfc05cf9ac4b8bac64a03f7e/RCAIDE/Framework/Analyses/Aerodynamics/Vortex_Lattice_Method.py#L175)). It only does so when `reuse_training_data = True`, and the default is `False` ([Aerodynamics.py line 67](https://github.com/leadsgroup/RCAIDE_LEADS/blob/a3165c5f08375d5bdfc05cf9ac4b8bac64a03f7e/RCAIDE/Framework/Analyses/Aerodynamics/Aerodynamics.py#L67)). Rule S1 already bans pickle loading. Our setup won't use the VLM at all, and a test will check that `reuse_training_data` is never `True`.
- **Dependencies:** RCAIDE pulls in about 30 packages (numpy, scipy, scikit-learn, numba, vtk, pyvista, h5py and others). Smart App Control blocks several of their compiled files on this PC (§6). They should go in a **separate virtual environment** (RCAIDE's own advice, README "Installing RCAIDE"), pinned with a lock file, and every compiled file should go through the same Defender scan and red-flag check used for scikit-learn.
- **Freshness:** 2.5.1 came out one day before this review, and it's a big jump from 1.5.0. It gets pinned exactly, and the wheel fingerprint above gets logged.

### 3.6 What the paper says, checked against the code

Page numbers refer to the journal PDF.

| Topic | Paper | Code (2.5.1 / commit `a3165c5`) | Effect on the study |
|---|---|---|---|
| **SU2** | Table 1 (p. 3) lists "SU2" as an aerodynamics method. §3.2 (p. 5) describes the route: RCAIDE geometry → STL (VTK) → Gmsh → SU2 → surrogate. | **Not in the released code.** No SU2 files exist in the repository, and the README calls it work in progress (line 260). | Even if it shipped, it would mesh **RCAIDE's own simplified geometry**, not NASA's STEP file. That would be a second geometry. **Our route (SU2 on the STEP mesh → table → project reader class) stays the correct one-geometry route.** |
| **Supersonic drag** | §3.2 (pp. 4–5): textbook equations for supersonic lift-dependent wave drag (Eq. 13–14) and volume wave drag for wings (Eq. 15) and bodies (Eq. 16). | **Only partly matches** `Common/Drag/compressibility_drag.py`. The lift-dependent supersonic term agrees (Eq. 13–14). The volume term does not: the code uses one whole-aircraft formula instead of the paper's separate wing and body formulas (Eq. 15–16). The transonic curvature constant is 0.46 in the code and 0.23 in the paper. | Not used. Our class supplies SU2 drag instead. Could serve as an optional sanity check. |
| **Mission solver** | §4.2 (p. 9): pseudospectral (Chebyshev) collocation; SciPy `fsolve` or SLSQP; residual tolerance 1×10⁻⁶ (Eq. 50); unknowns include angle of attack and throttle. | Matches: segments set `force_x`/`force_z` residuals. | Report the solver and tolerance in the Method section. The paper **doesn't say whether throttle is bounded at 1.0**, so test §5 step 3(c) is still needed. |
| **Supersonic validation** | §5.3 Case 2 (pp. 12–13): Concorde, with the afterburner **on**. Validated only on lift-to-drag ratio at two points: Mach 0.93 (L/D 11.3) and Mach 2.02 (L/D 7.1), from a 1980 Aérospatiale/BAe case study [124]. No fuel-burn error is reported. | Concorde is a tutorial, not a VnV validation test. | RCAIDE's supersonic **aerodynamics** has thin validation, so using SU2 for aerodynamics is the right call. The mission/fuel-burn validation is subsonic only: the Boeing 787-8 Madrid–Bogotá flight (AV183) predicted about 47 t of fuel against about 49 t actual, **4.08% deviation** (p. 12). |
| **Engine model** | Table 2 (p. 7): turbojet and turbofan are "polytropic" cycle models. The turbojet's only reference is [81], a Stanford course reader that the paper itself lists as **"Unpublished … not publicly distributed"** (references, p. 17). The turbofan is benchmarked against GE90 data (GSP; Proesmans & Vos [88]) on p. 10. | Turbofan validation test exists (GE90-94B); no turbojet test. | **The turbojet model's source can't be checked by a reader.** That affects open question Q7: a turbofan model (published, validated) or a separately validated engine deck is easier to defend than RCAIDE's turbojet. To decide with the user. |
| **Limitations** | §7 (p. 16): quasi-steady pseudospectral method, so not suited to flight-controller design. Solver robustness issues with large sparse 6-DOF eVTOL problems. | — | Neither applies: this study is a quasi-steady point-mass mission. |

## 4. What this means for the study

| Item | SUAVE 2.5.2 | RCAIDE 2.5.1 with project table-reader |
|---|---|---|
| Runs on this PC without weakening security | No (blocked file) | Not natively (vtk blocked, §6). **Yes in a Linux container** (§8). |
| Old Python needed | Yes (3.9 or older) | No (3.10–3.13) |
| Lift from SU2 | Yes | Yes, through our reader class |
| Drag from SU2 | **No** (textbook formulas) | **Yes**, through our reader class |
| Second geometry | Needed | Not needed. Only reference numbers come from the STEP/NASA case. |
| Any third-party file edited | — | No |
| Supersonic mission solver | Yes | Yes (Concorde tutorial) |
| Maintained | Last release 2022 | 13 releases since Dec 2024, irregular; last 2026-12-16 |

**What carries over unchanged:** the pipeline up to and including the SU2 table, the angle-of-attack band, the reachability statuses, the Monte Carlo, and the F-8 calibration plan.

**What gets retired** once the RCAIDE test passes: SUAVE 2.5.2, Python 3.7.9, scikit-learn 0.19.2, pyKriging 0.2.0 and the `tools/python37_suave` folder. Their rows in the materials list will be marked "not used".

## 5. First test (to run after go-ahead)

1. Create a separate virtual environment on Python 3.13. Install `RCAIDE-LEADS==2.5.1` and check the wheel fingerprint against §2. Write a lock file. Run the Defender scan and the red-flag search on everything installed. Log it all.
2. Run the **official Concorde tutorial, unmodified.** This proves the install works.
3. Run a **minimal mission with our table-reader class** and a synthetic CL/CD table. Check that:
   - (a) the mission's CL and CD equal the table values;
   - (b) a deliberately wrong `main_wing` size does not change fuel burn (the "geometry is unused" proof);
   - (c) what happens when the table's drag is higher than the maximum dry thrust can overcome (throttle capped, above 1.0, or solver failure), so SPEED_LIMITED can be detected reliably;
   - (d) `afterburner_active` stays `False` and `reuse_training_data` stays `False`.
4. Write the results to `docs/11_RCAIDE_Review.md` §6, then commit and push.

## 6. Test results (2026-12-17)

**Result: FAILED at `import RCAIDE` on native Windows.** Steps 2 and 3 of §5 (Concorde tutorial, table-reader mission, "geometry is unused" check, throttle limit) **were not run**.

| Step | Result |
|---|---|
| Download RCAIDE 2.5.1 and 61 dependencies from PyPI | 62 of 62 match PyPI's SHA-256 |
| Windows Defender scan | No threats found |
| Red-flag search of RCAIDE's 1,242 Python files | No network code, no `eval`/`exec`, no bundled pickle files. It can launch two external programs (AVL, DFDC) and can load pickles in two places; neither is used here. |
| Newest numpy 2.5.5 | Blocked by Smart App Control. Version 2.5.1 loads. |
| h5py 3.16.0 | Blocked. Version 3.15.1 loads. |
| vtk 9.7.2, 9.7.1, 9.6.1, 9.5.2, 9.4.2, 9.4.1, 9.4.0 (Python 3.13) | **All blocked** |
| vtk 9.5.2, 9.4.2, 9.3.1 (Python 3.11) | **All blocked** |

vtk is a 3D-graphics library. This study doesn't need it, but RCAIDE loads it at start-up, so RCAIDE can't start without it. The blocked files come from official builds that Defender finds clean. The likely reason for the block is that they are unsigned and not yet recognised by Microsoft's reputation service. Smart App Control was left on, and no RCAIDE file was edited.

**Next option:** the same official RCAIDE release in a Linux container (Docker), where official Linux builds of vtk, h5py and numpy exist. Smart App Control does not check files inside the container, so the project's own checks (official source, fingerprints, no network at run time) have to do that job. The user approved this on 2026-12-17; results are in §8.

**SU2 versions checked the same day:** SU2 8.6.0 (30 Oct 2026) is the newest release and is the one installed. RCAIDE has an unreleased `feature-integrate_SU2` branch. It is 547 commits behind the main code and includes a pickle file, so it is not used.

## 7. Corrections to the first version of this review

- It said the dependencies were the kind of file Smart App Control already trusts. That was an assumption, and the test showed it was wrong.
- It said the base class handles `process`. It does not.
- It said the drag code matches the paper. That had not been checked in full; it only partly matches (§3.6).
- It said releases were monthly. They are irregular.

## 8. Container test results (2026-12-17)

**Result: run 1 FAILED 5 of 10 mission checks. After one rule was corrected, run 2 passed 11 of 11.** The unmodified Concorde tutorial finished with every segment solved in both runs.

**These runs used made-up lift and drag and the Concorde tutorial aircraft.** They test that the software is connected correctly. They are not results about the C608 or an oblique wing, and no SU2 output has been used yet.

### What changed between the runs
The rules were committed before the first run (`fdf7cae`), and run 1 was committed unchanged (`d20f3b3`). Run 1 flagged a flyable case as too fast because Claude had assumed throttle 1.0 was RCAIDE's maximum. RCAIDE's documentation says 1.0 is the **takeoff** setting, and the in-flight limit is `1 / rated_takeoff_temperature_ratio` (1.278 for this engine). The rule was corrected and a stricter check (L) added in `2e5d533`, before run 2. This was a change made **after seeing results**. Evidence that it only changed the label: fuel burned is identical in both runs (16,030.14 kg).

### Run 2
| Check | Result |
|---|---|
| B. Solved and within limits | Pass: 93.3% of the engine's temperature limit |
| C. Uses exactly the table's lift and drag | Pass |
| D. Forces balance when recalculated separately | Pass |
| E. Fuel agrees two ways | Pass: RCAIDE 16,030 kg, Breguet equation 16,205 kg (1.08% apart) |
| F. Wing 1.5x too big in RCAIDE | Pass: fuel change is zero |
| G. Trap: 10% more drag must change fuel | Pass: +9.31% |
| H. Trap: wrong wing must matter when RCAIDE may overwrite the reference area | Pass: +55.5% |
| I. Impossible speed is flagged | Pass |
| L. Limit is sharp | Pass: +10% drag is normal (96.6%), +35% is flagged (104.3%) |
| J. Unsafe settings are off | Pass |
| K. Repeat run is identical | Pass |

### Rules this adds to the study
1. **`overwrite_reference` must be off.** RCAIDE's default is on, and check H shows it would have changed fuel by 55%.
2. **RCAIDE does not stop at the engine limit.** With 4x drag it reported a solved flight at 156% of the turbine temperature limit. Every run must be checked by our own flag.
3. **RCAIDE returns numbers even when a segment is not solved,** so every run's solved flag must be checked.

### Limits of this evidence
- Check E shares RCAIDE's fuel flow and thrust, so it tests the range calculation, not the engine model.
- The tutorial's answers were not compared with real Concorde data. It only ran and solved.

**How to check it yourself:** rules in `config/first_test.json`, code in `scripts/rcaide_su2/`, container recipe in `docker/Dockerfile`, and every input, solved point and log in `results/rcaide_first_test/`. All are plain text.
