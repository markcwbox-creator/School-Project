# MIT engine table for NASA's 55-tonne supersonic concept

- **Source:** MIT pyNA, `pyNA/cases/stca/engine/engine_deck_stca.csv`, commit 7afcfd4, MIT License. Unmodified.
- **What it is:** 1,760 simulated points (NPSS) of thrust, fuel flow and internal conditions. The engine is MIT's own model of the concept, built on a CFM56-5B core. It is not NASA's data file and it is not a measured engine.
- **Range:** Mach 0 to 0.5, 0 to 4,500 m, throttle 30% to 105%. **It does not cover the climb above 4,500 m or any cruise condition.**

| Check at full throttle, sea level | MIT table | NASA (Berton et al., 2020) |
|---|---|---|
| Fuel per unit thrust, standstill (lb/hr/lb) | 0.480 | 0.479 |
| Fuel per unit thrust, Mach 0.25 (lb/hr/lb) | 0.591 | 0.588 |
| Thrust, standstill (lb) | 18,844 | 16,620 |
| Thrust, Mach 0.25 (lb) | 16,131 | 14,140 |

NASA's thrust is lower because NASA used a reduced rating and a hot day. The MIT file does not state its air temperature, so only fuel per unit thrust is compared directly.
