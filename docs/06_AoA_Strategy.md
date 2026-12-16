# Angle of attack on a budget: many cheap angles, few expensive ones

**Goal:** a full lift/drag curve over a wide, varied range of angles of attack (α) at every flight condition, while keeping SU2 runs to 2–3 per condition.
**Code:** `scripts/aoa_model.py` builds the curves, `scripts/reachability.py` uses them, and `scripts/tests/test_aoa_and_reachability.py` checks both (13/13 pass).

![method demo](figures/aoa_method_demo.png)
*Synthetic test data, not aircraft results. Grey = VSPAERO, red = SU2, blue = the combined curve.*

## The idea in four steps
1. **VSPAERO does the variety.** At every flight condition it runs α = −4° to 12° in 1° steps (17 angles), in seconds. VSPAERO gets the *shape* roughly right (how lift grows with α, how drag grows with lift). It gets the *level* wrong: no zero-lift drag, no shocks, slightly wrong slope.
2. **VSPAERO tells SU2 where to look.** From the aircraft weight at the start and end of the mission, VSPAERO predicts which α range the plane actually needs at each condition (e.g. 2.5°–4°). The SU2 angles are placed to **bracket that range**: one just below, one in the middle, one just above. **PROPOSED.**
3. **SU2 corrects VSPAERO.** At the SU2 angles, the code fits CL_SU2 ≈ a·CL_VSPAERO + b, then adds back any small leftover so the curve passes **exactly** through every SU2 point. Drag uses a polar, CD = c₀ + c₁·CL + c₂·CL². With 3 SU2 angles all three numbers come from SU2. With 2, the curvature c₂ is borrowed from VSPAERO.
4. **Every point is labelled.** INTERPOLATED (between SU2 angles), EXTRAPOLATED (at most 2° outside, flagged, with a growing error band), or OUT_OF_RANGE (left **empty**). Euler and VSPAERO can't predict stall, so the code refuses to guess there.

Transonic conditions (Mach 0.95–1.1) have no VSPAERO data, because linear theory fails there. They need **3 SU2 angles**, and the curve is a straight-line fit with the SU2 points reproduced exactly.

## What the synthetic test showed (why the bracketing matters)
On a made-up curve with a known answer:

| SU2 angles | Runs | CL error in range | CD error in range | CD error 2° outside |
|---|---|---|---|---|
| 0, 6 | 2 | 0.007 | 20 counts | 58 counts |
| **0, 3, 6** | **3** | **0.002** | **3 counts** | 40 counts |
| −2, 3, 8 | 3 | 0.005 | 11 counts | 76 counts |
| 0, 4, 8 | 3 | 0.003 | 8 counts | 64 counts |
| −1, 2, 5, 8 | 4 | 0.002 | 5 counts | 70 counts |

(1 drag count = 0.0001 in CD.)

Takeaways (these are from **synthetic data**; gate G5 checks them on the real aircraft):
- **Inside** the SU2 range the method is accurate even with 2 angles. **Outside** it, drag error grows quickly. So put the SU2 angles where the mission flies, rather than spreading them wide and extrapolating.
- Spreading 3 angles wider (−2, 3, 8) was *less* accurate here than tight spacing, because the polar fit has to cover more curvature.
- A 4th angle bought almost nothing.

## Budget options (decision needed: Q14)
Your draft table has 34 steady Mach/sweep rows for the oblique plane, plus 11 Mach points for the baseline.

| Option | Rule | SU2 runs (oblique + baseline) |
|---|---|---|
| A | 3 angles everywhere | 102 + 33 = **135** |
| B (cheaper) | 3 angles at transonic rows (no VSPAERO there) and at the two cruise Machs (0.9 and 1.4, which dominate fuel use); 2 angles elsewhere | 85 + 27 = **112** |
| C (cheapest) | 2 angles everywhere except transonic (3) | 77 + 25 = **102** |

Starting each new angle from the previous angle's solution (`RESTART_SOL`) should make the 2nd and 3rd runs cheaper. The pilot runs (step B5) will measure by how much.

## Gate G5: check the extrapolation on the real aircraft (PROPOSED)
At 4 flight conditions (subsonic cruise, transonic, Mach 1.2, Mach 1.4 cruise), run **one extra SU2 angle 2° past the bracket**, without using it in the fit, and compare it with the prediction.
- **Pass:** |ΔCL| ≤ 0.015 and |ΔCD| ≤ 10 counts (or ≤ 5 % of CD, whichever is larger).
- **Fail:** extrapolation is switched off (margin = 0°). Any mission point outside the SU2 bracket then gets an extra SU2 run instead of a guess.
- Cost: 4 runs.
