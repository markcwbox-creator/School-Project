# Decisions that are yours

This page is for you. It is not part of the procedure. The codes match the highlighted values in [12_Full_Procedure.md](12_Full_Procedure.md). I picked these values so the scripts could run. **You have not approved them.**

## Still open

| Code | Question | What the procedure uses now |
|---|---|---|
| D12 | Three small limits | **2% tie:** NASA's statistics of the Drag Prediction Workshop: the spread of total drag between CFD codes is "about 2%" of the mean on fine grids (Morrison & Hemsch, 2007, p. 55-14). That supports 2% as one standard deviation of CFD drag. **Balance uses at most 50% of a control:** no published number. The military draft standard allows up to 75% of roll control in sideslip (Hoh et al., 1982), so 50% is stricter; keep it as a stated assumption? **Pitch-to-bank 10%:** no published number. In NASA's piloted F-8 oblique-wing study, pitch pulses that changed bank by "4 to 5" degrees were rated a minor problem (Kempel et al., 1988, pp. 10-11). Option: replace 10% with "a pitch pulse changes bank by 5° or less" |

## Already decided by you

- **21 December, last:**
  - D11: fuel flow 1.8% (this study's engine table against MIT's), weight 4% (NASA, Horvath & Wells, 2018). The FAA/NASA 5% fuel-model figure is kept as a cross-check
  - D19: use NASA's measured intake recovery of the C608 (Castner et al., 2018)
- **21 December, later:**
  - D17: **nothing above Mach 1.40**. Checked what would break at the X-59's maximum, Mach 1.6:
    - the engine model has NASA data only up to Mach 1.4 (Berton et al., 2020), so fuel above it would be extrapolated
    - the C608 intake was designed near Mach 1.45 and loses pressure faster above it (Castner et al., 2018)
    - the real X-59 uses its afterburner to reach supersonic speed (NASA, 2024, Dec 20), and this study has none
    - the only oblique-wing force data at Mach 1.6 are graphs with no stated accuracy (Hopkins & Yee, 1977)
- **21 December:**
  - D4: pivot 20.68 m from the nose, below the body, gap 5% of the center chord up to 0.20 m
  - D7: ailerons 25% and rudder 30% of the chord, 20° and 60° per second, LQR control
  - D8: the engine is sized once so the original cruises at Mach 1.40 with 85% of full thrust, and is never enlarged. A flight that cannot reach Mach 1.40 is marked CANNOT REACH, with how close it came
  - D9: pass rule from NASA-STD-7009B: the uncertainty ranges of the simulation and the measurement must overlap
  - D15: the high resolution gets its own mesh test
  - D18: NIST's one-at-a-time method (Taylor & Kuyatt, 1994) replaces the 2,000 random flights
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
