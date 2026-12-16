# Angle of attack on a budget: narrow band, no extrapolation

**Decided 15 Dec 2026:** SU2 runs only a narrow band of angles of attack around where the aircraft actually flies. **No extrapolation.** Outside the SU2 angles the database is left empty.
**Code:** `scripts/aoa_model.py`. **Self-test:** `scripts/tests/test_aoa_and_reachability.py` (14/14 pass).

![method demo](figures/aoa_method_demo.png)
*Synthetic test data, not aircraft results.*

## The method
1. **VSPAERO (seconds per run) finds the band.** For each flight condition it predicts the angle needed at start-of-mission weight and at end-of-mission weight.
2. **SU2 runs 3 angles that bracket that band:** just below, middle, just above. (Option: 2 angles, see below.)
3. **The curves are fitted to the SU2 points only,** using textbook forms valid in the small-angle range:
   - lift and pitching moment vs angle of attack: straight line (passing exactly through each SU2 point);
   - drag vs lift: quadratic drag polar CD = c₀ + c₁·CL + c₂·CL².
4. **Outside the band: empty.** A configuration needing an angle outside it is marked `NO_TRIM`, never guessed.

## Justification (what to cite)
| Step | Justification |
|---|---|
| Few SU2 angles feeding a mission/fuel analysis | Karpuk, Liu & Elham (2020), *Aerospace* 7(7), 87, Sec. 4: SU2 Euler results, fitted with a surrogate, replace SUAVE's low-fidelity compressibility drag for the mission fuel calculation. Open access, CC BY; attached to the printed guide. SUAVE's own SU2 interface (in your `School/SUAVE`) trains on just **3 angles of attack (−2°, 3°, 8°)** by default |
| Cheap tool for the linear range, SU2 where it matters, fused into look-up tables | Zhang, Jungo, Gastaldi & Melin (2018), *Aerospace* 5(2), 47, Sec. 5.1–5.2: VLM (Tornado) and SU2 Euler agree on lift between −5° and +5° at Mach 0.6; the authors fuse both into look-up aero tables for flight simulation by co-kriging. Open access, CC BY; attached |
| Linear lift and quadratic drag polar at small angles | Textbook: Anderson, *Fundamentals of Aerodynamics*; Raymer, *Aircraft Design: A Conceptual Approach* |
| Restricting to the steady-flight band | Scope statement (steady, 1-g, straight flight); a cruise-efficiency study doesn't need stall or manoeuvre data |
| 2-angle option (multi-fidelity) | Kennedy & O'Hagan (2000), *Biometrika* 87(1), 1–13: the high-fidelity result modelled as ρ × low-fidelity + correction. My version uses a constant ρ and a simple correction. Co-kriging (Zhang et al. 2018) is the full statistical version of the same idea |

## Budget options (Q14)
| Option | Rule | SU2 runs | Justification needed |
|---|---|---|---|
| **A (recommended)** | 3 angles everywhere | 135 | textbook fit of SU2 data only |
| B | 3 at transonic + the two cruise speeds; 2 elsewhere | 112 | plus multi-fidelity (Kennedy & O'Hagan; Zhang et al.) |
| C | 2 everywhere except transonic (3) | 102 | same as B, used more widely |

On synthetic data, 2 angles gave about 10 drag counts of error and 3 angles about 0. The test polar is exactly quadratic, which flatters the 3-angle case; gate G5 measures the real error.

## Gate G5: is the in-band fit good enough on the real aircraft? (PROPOSED)
At 4 flight conditions (subsonic cruise, transonic, Mach 1.2, Mach 1.4 cruise), run **one extra SU2 angle inside the band, halfway between two fitted angles**, and leave it out of the fit. **Pass:** |ΔCL| ≤ 0.015 and |ΔCD| ≤ 10 counts (or ≤ 5 % of CD). **Fail:** add a 4th angle at that condition type. Cost: 4 runs. No extrapolation is involved at any point.
