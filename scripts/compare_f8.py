"""Stage 2 check: compares finished F-8 runs with NASA's wind tunnel (NASA/TM-1999-209579). Writes results/validation/f8_owra/.

Tunnel air for the friction estimate: 700 lb/ft2 dynamic pressure (report) and 311 K total temperature (PROPOSED, a normal value for that tunnel).
These give 3.3 million Reynolds number per foot at Mach 1.40, the same as the report states."""
import csv, json, math, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import friction

ROOT = Path(__file__).resolve().parent.parent; OUT = ROOT / "results/validation/f8_owra"; OUT.mkdir(parents=True, exist_ok=True)
REF = json.loads((ROOT / "config/reference_values.json").read_text(encoding="utf-8"))["F8"]; FR = json.loads((ROOT / "config/friction.json").read_text(encoding="utf-8"))["F8"]
MAIN = json.loads((ROOT / "config/experiment.json").read_text(encoding="utf-8"))["main_mesh"]; SPAN = 58.524 * 0.0254; tunnel = [{k: float(v) if v else None for k, v in r.items()} for r in csv.DictReader(open(ROOT / "validation/f8_owra/wind_tunnel_points.csv"))]


def air(m):
    T = 311 / (1 + 0.2 * m * m); V = m * math.sqrt(1.4 * 287.05 * T); rho = 2 * 700 * 47.8803 / V ** 2; return T, rho * V / friction.viscosity(T)


assert abs(air(1.4)[1] * 0.3048 / 3.3e6 - 1) < 0.03, "tunnel air does not match the report"
rows, checks = [], []
for f in sorted((ROOT / "results/runs").glob("2_F8*/summary.json")):
    s = json.loads(f.read_text()); r = s["input_row"]; m, sw, a = float(r["mach"]), float(r["sweep_deg"]), float(r["alpha_deg"])
    if s["status"] != "CONVERGED": rows.append(dict(run_id=s["run_id"], status=s["status"])); continue
    T, re = air(m); cf = 0.0                                     # a friction (RANS) run already contains friction
    if r["solver"] == "Euler":
        mesh = json.loads((ROOT / "meshes" / s["mesh"].replace(".su2", ".json")).read_text()); parts = [dict(p) for p in FR]; parts[1]["skin_m2"] = mesh["aircraft_skin_m2"] - parts[0]["skin_m2"]; cf = friction.drag_coefficient(parts, m, T, re, REF["area_m2"], sw)
    t = sorted((x for x in tunnel if x["mach"] == m and x["sweep_deg"] == sw), key=lambda x: x["alpha_deg"]); near = min(t, key=lambda x: abs(x["alpha_deg"] - a))
    upto = t[:1 + max(i for i in range(len(t)) if t[i]["alpha_deg"] <= 6.1)]; CD = s["CD"] + cf
    # SU2's x axis points backwards, so roll changes sign; SU2 divides by chord, the report by span
    rows.append(dict(run_id=s["run_id"], status=s["status"], mach=m, sweep_deg=sw, mesh=r["mesh"], alpha_deg=a, CL=s["CL"], CL_tunnel=near["CL"], CL_difference=round(s["CL"] - near["CL"], 4), CD_euler=s["CD"], CD_friction=round(cf, 5), CD_total=round(CD, 5),
                     CD_tunnel_same_lift=round(float(np.interp(s["CL"], [x["CL"] for x in upto], [x["CD"] for x in upto])), 5), Cm=s["Cm"], Cm_tunnel=near["Cm"], roll=round(-s["C_roll"] * REF["chord_m"] / SPAN, 5), roll_tunnel=near["C_roll"]))
    q = rows[-1]; d = q["CD_total"] / q["CD_tunnel_same_lift"] - 1
    checks += [(s["run_id"], "lift within 0.03", q["CL_difference"], abs(q["CL_difference"]) <= 0.03), (s["run_id"], "drag within 10% at the same lift", f"{100 * d:+.1f}%", abs(d) <= 0.10)]
    if abs(q["roll_tunnel"]) > 0.003: checks.append((s["run_id"], "rolls the right way", f"{q['roll']} vs {q['roll_tunnel']}", q["roll"] * q["roll_tunnel"] > 0))
for key in sorted({(r["mach"], r["sweep_deg"]) for r in rows if "mach" in r}):
    g = sorted((r for r in rows if r.get("mach") == key[0] and r["sweep_deg"] == key[1] and r["mesh"] == MAIN), key=lambda r: r["alpha_deg"])
    if len(g) < 3: continue
    fit = lambda x, y: np.polyfit([r[x] for r in g], [r[y] for r in g], 1)[0]
    for what, v, lim in (("lift slope within 5%", fit("alpha_deg", "CL") / fit("alpha_deg", "CL_tunnel") - 1, 0.05), ("pitching slope within 15%", fit("CL", "Cm") / fit("CL_tunnel", "Cm_tunnel") - 1, 0.15)): checks.append((f"Mach {key[0]}, {key[1]:g} deg", what, f"{100 * v:+.1f}%", abs(v) <= lim))
if rows:
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(OUT / "comparison.csv", "w", newline="", encoding="utf-8") as f: w = csv.DictWriter(f, keys); w.writeheader(); w.writerows(rows)
    with open(OUT / "checks.csv", "w", newline="", encoding="utf-8") as f: csv.writer(f).writerows([["case", "check", "value", "result"]] + [[*c[:3], "PASS" if c[3] else "FAIL"] for c in checks])
for c in checks: print(*c[:3], "PASS" if c[3] else "FAIL", sep=" | ")
print(sum(r["status"] == "CONVERGED" for r in rows), "of 14 planned F-8 runs compared")
