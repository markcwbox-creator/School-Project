# Decisions that are yours

This page is for you. It is not part of the procedure. The codes match the highlighted values in [12_Full_Procedure.md](12_Full_Procedure.md). I picked these values so the scripts could run. **You have not approved them.**

## Where I used something different from your draft

| Code | Your draft (15 December) | What the procedure uses now | What to decide |
|---|---|---|---|
| D2 | Mach 1.40 at 16,800 m | 16,215 m, the height in NASA's C608 notes (53,200 ft) | Which height? |
| D3 | Sweep 0° at almost every speed, and 15° at Mach 0.90 | No 0° at Mach 0.80 and above, and no 15° at Mach 0.90. Adds 30° at Mach 0.40 and 0.50, 45° at Mach 0.80, and 60° at Mach 0.90 and 0.95 | See the table below |
| D7 | Your note says the control logic in Xu et al. (2023), section 3, is very detailed | LQR, from NASA's oblique-wing F-8 report | Keep LQR, or base it on Xu et al.? |

**D3, sweep angles at each speed:**

| Mach | Your draft | Now | Runs to add for your draft |
|---|---|---|---|
| 0.40 | 0, 15 | 0, 15, 30 | 0 |
| 0.50 | 0, 15 | 0, 15, 30 | 0 |
| 0.80 | 0, 15, 30 | 15, 30, 45 | 4 |
| 0.90 | 0, 15, 30, 45 | 30, 45, 60 | 8 |
| 0.95 | 0, 30, 45 | 30, 45, 60 | 4 |
| 1.05 | 30, 45 (and 0 and 60 while crossing) | 30, 45, 60 | 4 |
| 1.10 | 0, 30, 45, 60 | 30, 45, 60 | 4 |
| 1.20 | 0, 30, 45, 60 | 30, 45, 60 | 4 |
| 1.40 | 0, 30, 45, 60 | 30, 45, 60 | 4 |

Adding every missing angle is 32 more PC runs, about 2 to 3 days. Dropping the five sweeps that are not in your draft saves 20.

## Values you have never answered

| Code | Question | What I put in |
|---|---|---|
| D4 | Where does the oblique wing sit? | Pivot 20.68 m from the nose (center of the original wing), vertical pivot, gap 5% of the center chord up to 0.20 m |
| D5 | Which angles of attack? | −2°, 0°, +2°, +4°. You asked for few and shallow |
| D6 | Where is the balance point? NASA does not publish it | Where the original balances by itself at Mach 1.40 |
| D7 | Control surface sizes and limits? | Ailerons 25% and rudder 30% of the chord, 20° of movement, 60° per second |
| D8 | Engine size? | The original cruises at 85% of full thrust. If it then cannot climb to Mach 1.40, should the engine get larger for both aircraft? |
| D9 | Pass limits for Stages 1, 2, 2B and 5? None has a published source yet | Pressure 0.10 and 0.07; lift 0.03; slopes 5% and 15%; drag 10%; mesh error 2% and 5%. **New:** the gap between the two aircraft, 5% |
| D10 | How many replicates? | 3 runs of one condition (SU2 is not random), and 2,000 random pairs of flights |
| D11 | Climb rates, and the two errors nothing measures? | 12 and 8 m/s. Fuel flow 3%, weight 2% |
| D12 | Small limits I made up | C608 cell count 35%; designs within 2% count as tied; balance 50% of the limit; pitch-to-bank 10% |
| D15 | Should the high resolution get its own mesh test? It judges the low resolution, but it is flown on one mesh only, so its own mesh error is unknown | Not planned. It needs 3 more AWS runs on the ONERA wing |
| D16 | How should the meshes be repaired? Published guidelines ask for edge cells of about 0.1% of the chord (ours: 0.5% to 2%) and an outer boundary about 100 chords away (ours: 20) | Not decided. See [15](15_Preliminary_Tests.md) and [19](19_Method_Audit.md) |
| D14 | May a wing with an aspect ratio above 13 win? | No. All 22 are tested and reported, but the study doesn't add weight for longer wings, so their fuel results would look too good. 13 is the top of the published range |

The page, paragraph and quote behind each wing choice are in [18_Evidence.md](18_Evidence.md).

## Already decided by you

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
