# Engine model: options (decision needed — open question Q7)

## The problem
The C608 / X-59 uses a single modified **GE F414-GE-100** (about 22,000 lbf class). GE hasn't published an F414 performance deck (thrust and fuel flow at every Mach, altitude and throttle). Guessing one would be an estimate dressed up as data, which is exactly what you said you want to avoid.

## Why the engine choice matters less than you might fear
Both aircraft (baseline and oblique) fly **the same engine model**. Your result is the *difference* in fuel. An engine model that is 5 % too thirsty everywhere makes both aircraft 5 % thirstier, so the percentage difference barely moves. What *does* matter is that fuel use changes in a realistic way with Mach, altitude and throttle, because the two aircraft need different thrust at different points. So the engine needs to be a **physically consistent, documented model**, not necessarily the exact F414.

## Options I checked

| | Option | What it is | Verified facts | Pros | Cons |
|---|---|---|---|---|---|
| **A** | **NASA pyCycle – `mixedflow_turbofan.py`** (recommended) | NASA Glenn's open-source engine cycle code. It computes thermodynamics component by component (fan, compressors, burner, turbines, mixer, **afterburner**, nozzle) | Apache-2.0 license. Installed on your PC (`om-pycycle` 4.4.0). The example file contains an afterburner and a two-spool mixed-flow layout. Its design point in the file is 5,500 lbf at Mach 0.8 / 35,000 ft. A NASA/U-Michigan paper says this model is "loosely based on the GE F110" (Jasa, Gray & Seidel, 2019). pyCycle matches NASA's industry tool NPSS to within 0.03 % (Hendricks & Gray, 2019, *Aerospace* 6(8):87) | Physics-based, open, citable, and the same engine type as the F414 (low-bypass, mixed-flow, afterburning). Generates a full table of thrust and fuel flow vs Mach, altitude and throttle | Has a learning curve. You'd scale its design thrust to the C608's need ("rubber engine"), which is a documented, standard step but still a modelling choice |
| **B** | Textbook correlation (Mattingly, Heiser & Daley, *Aircraft Engine Design*, 2nd ed., AIAA 2002) | simple equations for thrust lapse and TSFC of a "low-bypass mixed-flow turbofan" vs Mach and temperature | I know the book has these equations, but **I haven't checked the exact coefficients against the page**. You'd need to copy them from the book yourself | one page of equations; a textbook you can cite (yes, textbooks are citable in APA) | generic engine class, not a real engine; you have to get the book |
| **C** | JSBSim's bundled `F100-PW-229.xml` | an engine file that ships with JSBSim | **I opened it.** Its header says it was produced by "Aero-Matic v 0.8", a generator that builds generic tables from a handful of headline numbers (thrust 17,800/29,000 lbf, TSFC 0.74/2.05). **These aren't measured F100 data** | zero work | not real data; hard to defend in a report |
| **D** | Declassified 1950s–70s engines (J79, J85) | historical NACA/NASA test reports | Searching found pieces (e.g., NASA TN D-6398 on the J79-powered F-104G), but **no complete, clean performance map** | genuinely measured data | old turbojets with very different fuel use from a modern turbofan; data scattered across reports |

## My recommendation (waiting for your decision)
**Use Option A (pyCycle) as the engine, and Option B as an independent sanity check** if you can get the Mattingly book. Steps, after you agree:

1. Run `mixedflow_turbofan.py` as published, unchanged. Save the outputs. This is your "reproduced NASA example" (good evidence for the report).
2. Re-size the design point to the thrust the C608 needs at its toughest point (from the Tier-2 drag data). Keep every component efficiency and pressure ratio as NASA published it.
3. Run "off-design" over a grid: Mach (0.4–1.4, or up to 2.0 if Q4 keeps it), altitude (3,000–18,000 m), and throttle (burner temperature from idle to max dry, then afterburner).
4. Save `engine/engine_deck.csv` with columns: Mach, alt_m, throttle, thrust_N, fuel_flow_kg_s, TSFC.
5. Feed it to JSBSim as tables, and to the Python mission integrator.

**Decided (15 Dec 2026): no afterburner, anywhere.** Maximum thrust is maximum dry thrust. pyCycle's example includes an afterburner, so it gets switched off: the afterburner's fuel is set to zero, leaving it as a plain duct. That change will be checked when the deck is built. If a configuration needs more thrust than maximum dry thrust at some flight condition, that condition is marked **UNREACHABLE_DRY** for that configuration (procedure step H1b), not forced.

## Sources
- Jasa, J. P., Gray, J. S., & Seidel, J. A. (2019). *Multipoint variable cycle engine design using gradient-based optimization.* AIAA SciTech. https://openmdao.org/pubs/jasa_scitech_2019_submitted.pdf
- Hendricks, E. S., & Gray, J. S. (2019). pyCycle: A tool for efficient optimization of gas turbine engine cycles. *Aerospace, 6*(8), 87. https://www.mdpi.com/2226-4310/6/8/87
- pyCycle source code (Apache-2.0): https://github.com/OpenMDAO/pyCycle
- NASA X-59 engine and cruise conditions (F414-GE-100, Mach 1.4 at about 55,000 ft): https://www.nasa.gov/aeronautics/nasas-x-59-turns-up-power-throttles-through-engine-tests/
