# Decisions that are yours

This page is for you. It is not part of the procedure. The codes match the highlighted values in [12_Full_Procedure.md](12_Full_Procedure.md). I picked these values so the scripts could run. **You have not approved them.**

## Still open

| Code | Question | What the procedure uses now |
|---|---|---|
| D4 | Where does the oblique wing sit? | Pivot 20.68 m from the nose (center of the original wing), vertical pivot, gap 5% of the center chord up to 0.20 m |
| D7 | Control surfaces and controller | Ailerons 25% and rudder 30% of the chord, 20° of movement, 60° per second. LQR from NASA's F-8 report. Your note mentions Xu et al. (2023), section 3 |
| D8 | Engine size | The original cruises at 85% of full thrust. If it then cannot climb to Mach 1.40, should the engine get larger for both aircraft? |
| D9 | Pass limits for Stages 1, 2, 2B and 5 | Proposed (20 December): NASA-STD-7009B, Appendix E.3.4: a comparison passes if the uncertainty range of the simulation and the uncertainty range of what it is compared with overlap. This replaces the made-up percentages. It needs the measurement uncertainty of each wind-tunnel test, and the high resolution's own mesh error (D15) |
| D11 | Two errors no stage measures | Fuel flow 3%, weight 2%. No source yet. Only needed if Stage 7 keeps an uncertainty step (D18) |
| D12 | Three small limits I made up | Designs within 2% count as tied; balance may use 50% of the control limit; pitch-to-bank 10%. No source yet |
| D15 | Mesh test for the high resolution too? | Needed if D9 is accepted: NASA's rule needs an uncertainty for the high resolution. About 3 more AWS runs on the ONERA wing, more on the C608 |
| D18 | Replace the 2,000 random flights (you said Monte Carlo is not economical) | Proposed: change one error at a time by one standard deviation, fly both aircraft, and combine the changes by root-sum-square (NIST Technical Note 1297, Taylor & Kuyatt, 1994). About 2 flights per error, roughly 20 instead of 4,000. It assumes the errors are small and independent |
| D17 | Speeds above Mach 1.40? | Not in the plan. NASA lists the X-59's design cruise as Mach 1.4. No wind-tunnel data used here goes above Mach 1.40, so faster runs would be outside the tested range |

## Already decided by you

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
