# Calibration case: NASA F-8 Oblique Wing Research Aircraft (OWRA) wind-tunnel data

> **Update 2026-12-17:** reading the graphs by eye is no longer needed. They are line drawings, so `scripts/f8_wind_tunnel_data.py` extracts the exact points. The test angles also changed. See `config/calibration_f8.json`.

**Purpose:** check that the study's toolchain (Gmsh → SU2 → lift and drag table → SUAVE) predicts the forces on a real **oblique wing** before it is trusted on the oblique-wing C608.

**Source checks:** all three reports below were downloaded from NASA NTRS on 2026-12-17. Each is marked "Public Use Permitted" (U.S. Government work). Each file is logged in `docs/downloads_log.csv` with its SHA-256 checksum and stored in `docs/papers/nasa_owra/`.

## 1. Reports

| # | APA citation | Pages | What is in it |
|---|---|---|---|
| 1 | Kennelly, R. A., Jr., Carmichael, R. L., Smith, S. C., Strong, J. M., & Kroo, I. M. (1999). *Experimental aerodynamic characteristics of an oblique wing for the F-8 OWRA* (NASA/TM-1999-209579). NASA Ames Research Center. https://ntrs.nasa.gov/citations/20050243387 | 581 | **Recommended primary case.** "Ames wing" |
| 2 | Kennelly, R. A., Jr., Kroo, I. M., Strong, J. M., & Carmichael, R. L. (1990). *Transonic wind tunnel test of a 14 percent thick oblique wing* (NASA TM-102230). NASA Ames Research Center. https://ntrs.nasa.gov/citations/19920022969 | 436 | "Rockwell wing" on the same model. Good second case |
| 3 | Graham, L. A., Jones, R. T., & Summers, J. L. (1973). *Wind tunnel tests of an F-8 airplane model equipped with an oblique wing* (NASA TM X-62,273). NASA Ames Research Center. https://ntrs.nasa.gov/citations/19730024241 | 92 | Earlier elliptical wing (AR 12.7, 10% thick). Scanned images only, no text layer |

## 2. How extensive the data are (reports 1 and 2)

| Item | Ames wing (report 1) | Rockwell wing (report 2) |
|---|---|---|
| Tunnel | NASA Ames 11-Foot Transonic Wind Tunnel, 1987 (with a repeat entry a year later) | Same tunnel, 1988 |
| Model | 0.087-scale F-8, engine inlet faired over, sting-mounted | Same fuselage and tails |
| Wing | Aspect ratio 10.47, tapered with a break at 85% span. Ames supercritical airfoils OW 70-10-14 (root) and OW 70-10-12 (85% span) | Aspect ratio 10.29, straight-tapered, SC(2)-0714 airfoil, no twist |
| Sweep (skew) | 0°, 30°, 45°, 60°, 65° | 0°, 30°, 45°, 60°, 65° |
| Mach | 0.30, 0.40, 0.60, 0.70, 0.80, 0.85, 0.90, 0.95, 1.10, 1.20, **1.40**, plus a fine 0.50–0.78 series at 0° sweep | 0.25 to **1.40** |
| Angle of attack | −5° to +18° (16 angles in the main schedule) | −5° to +18° |
| Sideslip | 0° in most runs; ±5° for selected cases | Mostly 0°, a few at ±5° |
| Reynolds number | 2.5–3.9 million (reference chord) at q = 700 psf; extra runs at q = 1200 psf | 3.2–6.6 million per foot |
| Measured | Six-component balance: lift, drag, pitching moment, side force, rolling moment, yawing moment. Also oil-flow pictures | Same |
| Amount of data | Two test entries, with run numbers up to about 275 each. About 540 of the 581 pages are data plots | About 410 of the 436 pages are data plots |
| Also covers | Two pivot heights, flaps, ailerons, tip deflection, vortex generators, Reynolds-number repeats | Pivot height, flaps, drag divergence at 0° sweep |

**Geometry available in the report (needed to rebuild the model for SU2):**
- **Airfoil coordinates are tabulated** in report 1 (Fig. 3a, 3b; x/c, upper, lower, camber, thickness) and in report 2 (Fig. 3).
- **Wing, horizontal tail and vertical tail dimensions are tabulated** (Table 1): span, area, chords, incidence, sweep and dihedral. The reference chord is 5.587 in. and the wing area 326.97 sq in. The moment centre is at the wing pivot (0.40 chord, root).
- **Gap: the fuselage is only partly defined.** The report gives length (55.677 in.), maximum depth and width, base diameter, and a drawing (Fig. 2). Full fuselage cross-sections are **not** tabulated. The report says the fuselage was based on the F-8C Digital-Fly-by-Wire aircraft.

**Form of the force data:** the force data are **plotted, not tabulated**. Hundreds of pages of graphs (CL vs α, CD vs CL, Cm vs CL, and so on) for each sweep and Mach. To compare with SU2, selected curves must be read off the graphs ("digitized"), and that reading error added to the uncertainty.

## 3. Why this case fits the study

- **It is an oblique wing,** the same wing type as the study, including the asymmetric forces (rolling and yawing moment) that a symmetric validation case cannot test.
- **Mach 1.40 is the top of the test range,** which matches the C608's cruise Mach (1.4).
- **The sweep set** (0°, 30°, 45°, 60°, 65°) overlaps the study's sweep set (0°, 15°, 30°, 45°, 60°).
- **Report 1 finds 60° sweep best at supersonic speeds up to Mach 1.40.** That gives a published physical trend to reproduce.

## 4. Limits stated by the authors (rule S7: only use data inside these limits)

- **No blockage or buoyancy corrections were applied.** The large untrimmed moments of oblique wings limited drag precision (report 1, "Test Procedure and Data Reduction").
- **Repeatability was good, except some transonic runs above about 10° angle of attack** (report 1, "Error Analysis", Fig. 34). The study's narrow cruise angle-of-attack band is well below that.
- **Many runs lacked cavity (base) pressure measurements.** A look-up correction was used and checked against repeat runs.

## 5. Proposed calibration plan (needs your OK)

1. **Rebuild the F-8 OWRA model** (Ames wing, low pivot) from Table 1 and the airfoil tables. Approximate the fuselage from its tabulated dimensions and the drawing, and state that approximation.
2. **Run SU2 Euler** (plus the friction estimate) at a few points inside the study's band:
   - Mach 1.40 at 60° sweep (closest to the study's cruise);
   - Mach 0.80 at 30° sweep (subsonic check);
   - Mach 1.20 at 45° sweep;
   - each at 3 angles of attack between 0° and 6°.
   That is 9 runs.
3. **Compare against the digitized curves:**
   - lift-curve slope and CL at a fixed α;
   - drag at a fixed CL;
   - the sign and size of the rolling moment.
4. **Pass/fail limits** go in the procedure's gate table (proposed: |ΔCL| ≤ 0.03, drag within 10%, rolling-moment sign correct).

Also keep **ONERA M6** (already running on your PC) as the standard first check of the SU2 set-up. It is a symmetric wing with tabulated surface-pressure data. Many SU2 users have run it, so it is a well-known reference point.

## 6. Related reports (cited in report 1, not yet downloaded)

- Graham, Jones & Boltz (1973), NASA TM X-62,256: three oblique wing–body combinations, Mach 0.60–1.40.
- Hopkins, Meriwether & Peña (1973), NASA TM X-62,317: low-aspect-ratio swept and oblique wings, Mach 0.6–1.4.
- Hopkins & Nelson (1976), NASA TM X-3343: effect of wing bend on oblique-wing forces.
