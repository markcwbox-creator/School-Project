# Method audit (19 December 2026)

This page is for you, not part of the procedure. It lists every method, formula and limit the software stack uses, and whether a published source backs it. Each row was checked by reading the code and, where named, the source itself.

**Status codes**
- **Verified**: source read, and the code matches it.
- **Wrong**: the source says something different. Must be fixed.
- **No source**: made up for this study, by me. Needs a source, a change, or your decision to keep it as a stated choice.
- **Check first**: a source is named but not yet read for this point.

## 1. Flow solver (SU2)

| Item | What the code does | Source | Status |
|---|---|---|---|
| Euler settings | JST scheme (0.5, 0.02), weighted least-squares gradients, 3 multigrid levels, W cycle | SU2's own ONERA M6 tutorial file, `validation/onera_m6/su2_tutorial_euler/inv_ONERAM6.cfg` | **Verified**: identical, except the starting step size (CFL 10 to 50 instead of 25), which changes speed, not the answer |
| When a run counts | SU2's Cauchy test: average change per step, divided by the value (or 0.1), below the limit in the next row, over 100 or 200 steps | SU2 source, `COutput.cpp` v8.6.0, lines 1000 to 1011 | **Verified** what SU2 computes. The procedure used to say "change by less than 0.00001 over 100 steps", which was wrong; fixed. At the new limit, the most a steady drift can hide is about 0.2 drag counts over 200 steps |
| How tight the test is | 0.000001 | SU2's official turbulent ONERA M6 tutorial, `CONV_CAUCHY_EPS= 1E-6` (it watches drag only, over 100 steps) | **Verified.** Was 10 times looser until 19 December. The tutorial is a friction run; using its limit for Euler runs too is our choice. No finished C608 run has met it yet |
| Density error 500 times (D1) | Your choice, 19 December | NPARC Alliance (2021) gives the usual 3 to 4 orders; ours is 2.7 | Decided by you, below the usual range (stated in the procedure) |
| RANS settings | JST scheme, SA model, first-order turbulence, no multigrid | SU2's official turbulent ONERA M6 tutorial uses the same four | **Verified.** Correction: this row used to say the tutorial used the Roe scheme. That came from a different file in SU2's test-case folder. Still different from the tutorial: gradient method and step-size (CFL) control |

## 2. Meshes

| Item | What the code does | Source | Status |
|---|---|---|---|
| Size step between mesh levels | Cells × about 2.7 (cell size × 1.4), plus the extra "between" level | Same guidelines (DPW-4 items 2c to 2e): about 3 times the cells between levels, same family (same stretching, same layout) | **Close to the guideline.** The extra level is needed by Eça and Hoekstra (2014), who ask for 4 or more meshes |
| Refinement between levels | Every cell size × 1/1.4 | Celik et al. (2008), p. 3: refinement ratio "greater than 1.3" | **Verified**. Real ratios from cell counts: ONERA 1.37 and 1.38, C608 1.34 |
| Cell sizes | Size at the skin plus growth with distance; extra patches at the C608 nozzle | NASA-hosted workshop gridding guidelines (DPW-4, 2008, item 2h; HiLiftPW-1, 2009, item g): cells along the front and back edges of a wing about 0.1% of the local chord on the medium mesh, spanwise about 0.1% of the half-span at root and tip | **Does not meet the guideline.** Our edges: ONERA 0.5% of chord, oblique C608 about 2%. Design tests on 20 December agree that this matters (doc 15). Decision D16 |
| Cell-count targets | 1.5 / 4.1 / 11.2 million for the C608 | None. Set before the size rules were final | **No source**, and wrong by 29 to 38% on the C608 original |
| Mesh pass limits | Count within 10% (35% C608), area and volume 0.5%, under 0.1% poor cells, left-right 0.1% | None | **No source** |
| Outer boundary | Sphere of 20 body lengths (ONERA: 20 root chords) | Same guidelines (DPW-4 item 2g, HiLiftPW-1 item f): about 100 reference chords | **Does not meet the guideline.** Part of D16 |
| Friction (RANS) meshes | Thin layers grown by a script I wrote (`make_friction_mesh.py`) | None. Gmsh itself has a boundary-layer feature | **Non-standard**: a custom mesher you would have to defend |
| First layer for y+ = 1 | Flat-plate friction estimate | Normal practice | **Check first** (source not yet read) |
| Mesh-error method | Least-squares fits through 4 or more meshes (`mesh_error.py`) | Eça & Hoekstra (2014), Appendix A and B, pp. 125 to 128 | **Verified** on 20 December. Replaces Celik et al. (2008) |
| Mesh error → one standard deviation | Uncertainty ÷ 2 | Eça & Hoekstra (2014), p. 108, Eq. 18: a range with 95% coverage. For a normal distribution that is about two standard deviations | **Verified** (the normal distribution is our assumption) |

## 3. Friction and drag

| Item | What the code does | Source | Status |
|---|---|---|---|
| Friction formula | Van Driest II, recovery factor 0.88, Kármán-Schoenherr | Hopkins (1972), pp. 2-3; Mason (n.d.), pp. D-32 to D-33 | **Verified**; within 2% of Hopkins' chart |
| Air viscosity | Sutherland: 1.716e-5, 273.15 K, 110.4 K | U.S. Standard Atmosphere (1976) uses Sutherland with 110.4 K | **Check first** for the exact constants |
| Thickness (form factor) | None. The settings file said Euler "already includes pressure drag" | Mason (n.d.), p. D-36: wings 1 + 1.8(t/c) + 50(t/c)⁴, bodies 1 + 1.5(d/l)^1.5 + 50(d/l)³ | **Wrong reason.** Euler includes inviscid pressure drag, not the extra drag a boundary layer causes on a thick shape. Adding Mason's factors moves the F-8 drag gap from about −8.5% / −10.3% to about −2.5% / −4.8% (estimate, coarse runs) |
| Laminar flow | Fully turbulent from the front edge | The tunnel model had grit strips to trip the flow (Kennelly et al., 1999, p. 5) | Assumption, close to the tunnel |
| Swept wing length | Chord ÷ cos(sweep) | None | **No source** (small effect) |

## 4. Validation data and models

| Item | Status |
|---|---|
| F-8 airfoils, wing, pivot, tails, moment center, base, tunnel points | **Verified** (see document 18, and automatic checks A5 to A7) |
| F-8 body | Approximate: NASA gives no cross-sections |
| F-8 ventral fins | Missing: NASA gives no sizes |
| F-8 tunnel sideslip −0.2° | Not included |
| F-8 lift 0.04 to 0.05 too high | **Unexplained.** Not the pivot (checked). Main suspect: no boundary layer in Euler, on thick airfoils with rear camber at a low Reynolds number (2.5 to 3.9 million). Other suspects: coarse mesh, body. See "Finding the lift gap" below |
| ONERA tunnel data | NASA Glenn file. **Check first** for its page and test number |
| Every validation limit (D9) | **No source**: pressure 0.10 / 0.07, lift 0.03, slopes 5% / 15%, drag 10%, mesh 2% / 5% |

## 5. Engine

| Item | Status |
|---|---|
| Gas properties from NASA's polynomial fits | **Check first** (McBride et al., 2002) |
| Off-design method: constant part efficiencies, choked turbines, fixed openings | **Verified**: the same assumptions as NASA/TM-2005-213659 (Liew et al., 2005), p. 14, section 3.1 |
| Part values | **Verified** against Pantalone et al. (2016) and GE (1983), except shaft efficiency 0.99: **no source** (NASA's example uses 0.92 and 0.93) |
| Engine checks: fuel 5%, thrust 10% | **No source**. Thrust passes at −9.9% |
| Engine size scaling (thrust and fuel flow in proportion) | **No source** yet. Common in NASA's FLOPS program; reference not yet found |
| Exhaust conditions at every speed = NASA's Mach 1.40 ratios; fan face Mach 0.40 at every speed | **No source**. NASA gives these at cruise only |

## 6. Flight and fuel

| Item | Status |
|---|---|
| RCAIDE flight segments and atmosphere | Standard RCAIDE parts, unchanged |
| Atmosphere script | **Verified**: matches the 1976 Standard Atmosphere tables at 3,000, 11,000 and 20,000 m |
| Straight-line reading of drag between tested speeds (for example between Mach 0.95 and 1.05) | **No source**. Drag rises steeply there |
| Energy check 2%; mission checks 2% and 0.5% | **No source** |
| Climb rates 12 and 8 m/s (D11) | **No source** |

## 7. Balance and control

| Item | Status |
|---|---|
| Controller (LQR with integral action), tested on NASA's F-8 numbers | Method from NASA's F-8 reports; **Check first** for pages |
| Turning-rate and control-surface effects **estimated from still runs** (no runs with a rotating aircraft or moved surfaces) | **Non-standard, no source.** Normal practice is to compute these with extra CFD runs or a published handbook method |
| Flap effect above Mach 1 | **Verified** (Tucker, 1948, p. 6) |
| Flap effect below Mach 1 | Glauert (1927): **Check first** |
| Flying-quality limits | Margins: **verified** (MIL-F-9490D via Mansur et al., 2009). Others: MIL-F-8785C, **Check first** |
| 100 random cases with ±20% errors | **No source** |

## 8. Uncertainty

| Item | Status |
|---|---|
| Monte Carlo with 2,000 pairs, normal distributions, errors combined by root-sum-square | Standard method, but **not yet cited**. The free international guides JCGM 100:2008 and JCGM 101:2008 (BIPM) cover combining errors and Monte Carlo, including how many trials are enough |
| Fuel flow 3%, weight 2% (D11) | **No source** |
| More than 5% failed pairs → no conclusion; more than 5% at different speeds → not like-for-like | **No source** |
| Engine-intake comparison: (highest − lowest) ÷ mean; limits 1% and 0.02 | Measure used in NASA inlet reports, **reference not yet found**. Limits: **no source** (the standard, SAE AIR1419, is paid) |

## 9. Things not checked before

| Item | Finding |
|---|---|
| Unused scripts | Seven old files (an earlier plan's run list, angle-of-attack, reachability and drawing scripts, and the SUAVE test and setup) were **removed** on 19 December. Git history still has them. Documents 01, 02, 06, 10 and 11 describe that earlier plan |
| Same answer on the PC and on AWS | The 0.5% match rule in Stage 0B has **no source** |
| Model flexibility | Tunnel and simulation are both rigid, so they match. NASA warns that a real flexible oblique wing behaves differently (Kennelly et al., 1999, p. 5) |
| Engine air spill at slow speeds | Not modelled, because the fan-face Mach number is fixed |
| Document 15 engine paragraph | Was out of date; fixed |

## Finding the lift gap: tests, cheapest first

| Test | What it shows | Cost on your PC |
|---|---|---|
| 1. F-8 medium and fine Euler meshes (2.7 and 7.4 million cells) | If lift drops toward the tunnel, it is the mesh | About 7 and 19 GB, a few hours each |
| 2. F-8 wing without the body (Euler) | How much lift the approximate body adds | One coarse run |
| 3. F-8 friction (RANS) run, Mach 1.40, 1.99° (mesh already built: 3.5 million points) | If lift drops by about 0.04, it is the missing boundary layer | Probably over 25 GB: too tight on 32 GB; likely AWS |
| 4. Tunnel's −0.2° sideslip | Small, for completeness | One coarse run |

## First evidence: SU2's own boundary-layer model works on the PC

SU2's official turbulent ONERA M6 tutorial, unchanged, finished on the PC on 19 December: 450 steps, 1.8 minutes, 0.30 GB, 46,417 points. Files: `results_pc/benchmark/onera_m6_rans_tutorial`.

| SU2 tutorial (Mach 0.8395, 3.06°) | Lift coefficient | Drag coefficient |
|---|---|---|
| Without a boundary layer (Euler) | 0.2849 (0.2874 on the same reference area) | 0.0120 |
| With a boundary layer (RANS, Spalart-Allmaras) | 0.2525 | 0.0157 |

The boundary layer lowers lift by about 12%. That supports the suspected cause of the F-8 lift gap but does not prove it: this is another wing at another speed, the two meshes differ, and SU2 calls this friction mesh coarse. The F-8 friction run is the real test.

## Boundary-layer error model: options

Euler leaves out the boundary layer. The procedure adds friction from a formula, and nothing for lift. Options, each from published practice:

1. **Measure it with friction (RANS) runs, then correct or widen the uncertainty.** At several conditions on both aircraft, compare RANS with Euler plus friction. The differences in drag and lift become a correction, or an uncertainty in Stage 7. This is what validation guides describe (comparison error against a higher-fidelity result); the free JCGM guides cover combining it. It needs RANS runs, so AWS.
2. **Add Mason's form factors to the friction formula** (Mason, n.d., p. D-36). Fixes part of the drag, not the lift.
3. **Run the main study in RANS instead of Euler.** Removes the problem, at many times the cost.

My suggestion is 2 now, plus 1 at the Stage 5 conditions. That needs your decision.
