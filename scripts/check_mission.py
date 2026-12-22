"""Checks flown missions against calculations that do not use RCAIDE.  Usage: python scripts/check_mission.py <mission folder>

1. Thrust and fuel flow: the engine model is run directly at points along the flight (RCAIDE uses a smoothed table of it). Limit 2%.
0. A flight the aircraft really cannot fly (not enough thrust, a speed it cannot hold level, too little fuel) is a result: SKIPPED here, reported in missions.csv.
   Any other flag means that the calculation went wrong: FAIL.
2. Fuel burned: fuel flow added up over time against weight lost. Limit 0.5%.   3. Air density and speed against the project's own atmosphere. Limit 0.5%.
"""
import csv, json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from isa import isa
import engine_table as E, identity

RESULTS = ("SPEED_LIMITED", "SPEED_NOT_FLYABLE", "OVER_FUEL_CAPACITY")
folder = Path(sys.argv[1]); engine = E.design(); E.INTAKE["which"] = "C608"          # the engine is matched to NASA's with the standard intake, and flies behind the C608's own (D19), exactly like engine_table.py
bad = 0; out = []
missions = {f"{r['aircraft']}_extra{float(r['extra_mass_kg']):g}kg": r for r in csv.DictReader(open(folder / "missions.csv", encoding="utf-8"))}
for name, m in missions.items():
    if m["flag"] != "OK": real = m["flag"] in RESULTS; bad += not real; out.append([name, "flight not flown normally", m["flag"], "", "SKIPPED" if real else "FAIL"]); continue
    P = list(csv.DictReader(open(folder / f"{name}.csv", encoding="utf-8"))); col = lambda k: np.array([float(r[k]) for r in P]); scale = float(m["engine_scale"])
    burned = np.trapezoid(col("fuel_kg_s"), col("time_s")); lost = col("mass_kg")[0] - col("mass_kg")[-1]; rows = [("fuel added up vs weight lost", burned / lost - 1, 0.005)]
    e_t, e_f, e_a = [], [], []
    for r in P[::7]:
        h, M, w = (float(r[k]) for k in ("altitude_m", "mach", "throttle")); T, p, rho, a, _ = isa(h); e_a += [float(r["q_Pa"]) / (0.5 * rho * (M * a) ** 2) - 1]
        top = E.N["burner_R"] / 1.8 * min(1.0, T * (1 + 0.2 * M * M) / engine[2]["T2"]); x, _ = E.reach(engine, M, T, p, top * w)
        if x and w > 0.6: e_t.append(float(r["thrust_N"]) / (x["thrust"] * scale) - 1); e_f.append(float(r["fuel_kg_s"]) / (x["fuel"] * scale) - 1)
    rows += [("air: worst dynamic pressure difference", max(e_a, key=abs), 0.005), (f"engine thrust: worst of {len(e_t)} points", max(e_t, key=abs), 0.02), (f"fuel flow: worst of {len(e_f)} points", max(e_f, key=abs), 0.02)]
    for what, v, lim in rows: ok = abs(v) <= lim; bad += not ok; out.append([name, what, f"{100 * v:+.3f}%", f"{100 * lim:g}%", "PASS" if ok else "FAIL"])
with open(folder / "independent_checks.csv", "w", newline="", encoding="utf-8") as f: csv.writer(f).writerows([["flight", "check", "difference", "limit", "result"]] + out)
if folder.resolve() == (E.ROOT / "results/mission").resolve(): identity.record_inputs(folder / "independent_checks.csv", [folder / "missions.csv", *(E.ROOT / "results" / n for n in ("aero/Baseline.csv", "aero/Oblique.csv", "aero/Baseline_speeds.csv", "aero/Oblique_speeds.csv", "engine/engine_table.csv"))])
for r in out: print(*r, sep=" | ")
sys.exit(1 if bad else 0)
