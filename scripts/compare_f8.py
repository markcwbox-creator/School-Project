"""Stage 2 check: compares finished F-8 runs with NASA's wind tunnel (NASA/TM-1999-209579). Writes results/validation/f8_owra/.

Tunnel air for the friction estimate: 700 lb/ft2 dynamic pressure (report) and 311 K total temperature (PROPOSED, a normal value for that tunnel).
These give 3.3 million Reynolds number per foot at Mach 1.40, the same as the report states.
Pass rule (D9): NASA-STD-7009B overlap (overlap.py). U of the simulation = its mesh error at the F-8 mesh-test condition, as a fraction.
U of the tunnel = 0: the report states no accuracy (config/validation_uncertainty.json)."""
import csv, json, math, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import finished, friction, identity, overlap

ROOT = Path(__file__).resolve().parent.parent; OUT = ROOT / "results/validation/f8_owra"; OUT.mkdir(parents=True, exist_ok=True)
REF = json.loads((ROOT / "config/reference_values.json").read_text(encoding="utf-8"))["F8"]; FR = json.loads((ROOT / "config/friction.json").read_text(encoding="utf-8"))["F8"]
MAIN = json.loads((ROOT / "config/experiment.json").read_text(encoding="utf-8"))["main_mesh"]; SPAN = 58.524 * 0.0254; tunnel = [{k: float(v) if v else None for k, v in r.items()} for r in csv.DictReader(open(ROOT / "validation/f8_owra/wind_tunnel_points.csv"))]


def air(m):
    T = 311 / (1 + 0.2 * m * m); V = m * math.sqrt(1.4 * 287.05 * T); rho = 2 * 700 * 47.8803 / V ** 2; return T, rho * V / friction.viscosity(T)


assert abs(air(1.4)[1] * 0.3048 / 3.3e6 - 1) < 0.03, "tunnel air does not match the report"
rows, checks = [], []; UD = overlap.TUNNEL["F8_OWRA"]; US = {k: overlap.mesh_fraction("F8", k) for k in ("Euler", "RANS")}       # US: None until the mesh test of that resolution has finished
for k, u in US.items(): value, limit, ok = overlap.cap_check(u and u["CD"]); checks.append((f"F-8 mesh test, {k}", f"mesh error of drag (95%): {limit}", value, ok))
for f in sorted((ROOT / "results/runs").glob("2_F8*/summary.json")):
    s = json.loads(f.read_text()); r = s["input_row"]; m, sw, a = float(r["mach"]), float(r["sweep_deg"]), float(r["alpha_deg"])
    if s["status"] != "CONVERGED": rows.append(dict(run_id=s["run_id"], status=s["status"])); continue
    T, re = air(m); cf = 0.0                                     # a friction (RANS) run already contains friction
    if r["solver"] == "Euler":
        mesh = identity.mesh_facts(s); parts = [dict(p) for p in FR]; parts[1]["skin_m2"] = mesh["aircraft_skin_m2"] - parts[0]["skin_m2"]; cf = friction.drag_coefficient(parts, m, T, re, REF["area_m2"], sw)
    t = sorted((x for x in tunnel if x["mach"] == m and x["sweep_deg"] == sw), key=lambda x: x["alpha_deg"]); near = min(t, key=lambda x: abs(x["alpha_deg"] - a))
    upto = t[:1 + max(i for i in range(len(t)) if t[i]["alpha_deg"] <= 6.1)]; CD = s["CD"] + cf
    # SU2's x axis points backwards, so roll changes sign; SU2 divides by chord, the report by span
    rows.append(dict(run_id=s["run_id"], status=s["status"], mach=m, sweep_deg=sw, mesh=r["mesh"], alpha_deg=a, CL=s["CL"], CL_tunnel=near["CL"], CL_difference=round(s["CL"] - near["CL"], 4), CD_euler=s["CD"], CD_friction=round(cf, 5), CD_total=round(CD, 5),
                     CD_tunnel_same_lift=round(float(np.interp(s["CL"], [x["CL"] for x in upto], [x["CD"] for x in upto])), 5), Cm=s["Cm"], Cm_tunnel=near["Cm"], roll=round(-s["C_roll"] * REF["chord_m"] / SPAN, 5), roll_tunnel=near["C_roll"]))
    q = rows[-1]; d = q["CD_total"] / q["CD_tunnel_same_lift"] - 1
    u = US[r["solver"]]
    if u is None: checks.append((s["run_id"], f"mesh test of the {r['solver']} resolution", "not finished", False))
    else: checks += [(s["run_id"], "lift ranges overlap: " + overlap.text(q["CL"], u["CL"] * abs(q["CL"]), q["CL_tunnel"], UD["CL"]), q["CL_difference"], overlap.agree(q["CL"], u["CL"] * abs(q["CL"]), q["CL_tunnel"], UD["CL"])),
                     (s["run_id"], "drag ranges overlap at the same lift: " + overlap.text(CD, u["CD"] * CD, q["CD_tunnel_same_lift"], UD["CD"]), f"{100 * d:+.1f}%", overlap.agree(CD, u["CD"] * CD, q["CD_tunnel_same_lift"], UD["CD"]))]
    if abs(q["roll_tunnel"]) > 0.003: checks.append((s["run_id"], "rolls the right way", f"{q['roll']} vs {q['roll_tunnel']}", q["roll"] * q["roll_tunnel"] > 0))
for key in sorted({(r["mach"], r["sweep_deg"]) for r in rows if "mach" in r}):
    g = sorted((r for r in rows if r.get("mach") == key[0] and r["sweep_deg"] == key[1] and r["mesh"] == MAIN), key=lambda r: r["alpha_deg"])
    if len(g) < 3: continue
    fit = lambda x, y: np.polyfit([r[x] for r in g], [r[y] for r in g], 1)[0]
    v = fit("alpha_deg", "CL") / fit("alpha_deg", "CL_tunnel") - 1; u = US["Euler"]                  # the lift mesh error, as a fraction, is used for the slope too (assumption, stated in the procedure)
    limit = "mesh test not finished" if u is None else f"{100 * u['CL']:.1f}%"
    checks.append((f"Mach {key[0]}, {key[1]:g} deg", f"lift slope ranges overlap: limit {limit}", f"{100 * v:+.1f}%", u is not None and abs(v) <= u["CL"]))
    checks.append((f"Mach {key[0]}, {key[1]:g} deg", "pitching slope (information: no measured uncertainty for it)", f"{100 * (fit('CL', 'Cm') / fit('CL_tunnel', 'Cm_tunnel') - 1):+.1f}%", None))
if rows:
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(OUT / "comparison.csv", "w", newline="", encoding="utf-8") as f: w = csv.DictWriter(f, keys); w.writeheader(); w.writerows(rows)
    with open(OUT / "checks.csv", "w", newline="", encoding="utf-8") as f: csv.writer(f).writerows([["case", "check", "value", "result"]] + [[*c[:3], "" if c[3] is None else "PASS" if c[3] else "FAIL"] for c in checks])
    identity.record_inputs(OUT / "checks.csv", finished.summaries())
for c in checks: print(*c[:3], "information" if c[3] is None else "PASS" if c[3] else "FAIL", sep=" | ")
print(sum(r["status"] == "CONVERGED" for r in rows), "of", sum(r["stage"] == "2" for r in csv.DictReader(open(ROOT / "runs/planned/experiment_matrix.csv", encoding="utf-8"))), "planned F-8 runs compared")
