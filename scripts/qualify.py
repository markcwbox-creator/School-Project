"""Is the low resolution good enough on the C608? Compares it with every finished high-resolution (RANS) run of Stages 2B and 5.

  low  = Euler on the medium mesh + friction formula (PC)        high = RANS, with a boundary layer (AWS)
  1. Drag at the same lift: low against high.     2. Lift at the same angle: low minus high.
  3. Gap: the oblique aircraft's drag error minus the original's at the same condition. The study compares the two aircraft, so an error both share matters less than one they do not.
The low-resolution drag at the wanted lift is read from the same smooth curve the mission uses (aero_tables.py), never outside the tested angles.
Writes results/qualification/checks.csv. Limits are in config/experiment.json, "qualification"."""
import csv, json, math, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import aero_tables as A
from isa import isa

ROOT = A.ROOT; LIM = A.load("config/experiment.json")["qualification"]["limits"]; SAME = ("aircraft", "mach", "sweep_deg", "aspect_ratio", "pivot_pct", "wing"); rows = []
number = lambda v: float(v) if str(v).replace(".", "", 1).lstrip("-").isdigit() else v          # so "1.4" and "1.40" are the same condition
key = lambda r: tuple(number(r.get(k) or "") for k in SAME)
runs = [json.loads(f.read_text(encoding="utf-8")) for f in sorted((ROOT / "results/runs").glob("*/summary.json"))]
low, high = {}, []
for s in runs:
    r = s["input_row"]
    if r["aircraft"] not in ("Baseline", "Oblique") or r["stage"] == "P" or r["note"].startswith("repeat") or float(r.get("beta_deg") or 0) or s["status"] != "CONVERGED": continue
    if r["solver"] == "RANS": high.append(s)
    elif r["mesh"] == A.MAIN: low.setdefault(key(r), {})[float(r["alpha_deg"])] = s
plan = [r for f in ("experiment_matrix", "swap_runs") if (ROOT / f"runs/planned/{f}.csv").exists() for r in csv.DictReader(open(ROOT / f"runs/planned/{f}.csv", encoding="utf-8")) if r["solver"] == "RANS" and r["aircraft"] in ("Baseline", "Oblique")]
done = {s["run_id"] for s in high}; error = {}


def add(run, group, what, value, limit, ok): rows.append([run, group, what, value, limit, "PASS" if ok else "FAIL"])


for s in high:
    r = s["input_row"]; name, g = s["run_id"], r["note"]; m, sw = float(r["mach"]), float(r["sweep_deg"] or 0); T, p, rho, a, mu = isa(A.REF["_altitude_m"][f"{m:.2f}"]); points = []
    for angle, q in low.get(key(r), {}).items():
        skin = json.loads((ROOT / "meshes" / q["mesh"].replace(".su2", ".json")).read_text())["aircraft_skin_m2"]
        points.append(dict(alpha_deg=angle, CL=q["CL"], CD_euler=q["CD"], CD_friction=A.friction.drag_coefficient(A.parts_for(r["aircraft"], r, skin), m, T, rho * m * a / mu, A.AREA, sw)))
    if len(points) < 3: add(name, g, "low-resolution runs at this condition", len(points), "3 or more", False); continue
    c = A.curve(points); x = A.drag_at(c, s["CL"])
    if x is None: add(name, g, "lift is inside the low-resolution angles", f"{s['CL']:.4f}", "inside", False); continue
    e = x[1] / s["CD"] - 1; add(name, g, "drag at the same lift, low against high", f"{100 * e:+.1f}%", f"{100 * LIM['drag_same_lift']:g}%", abs(e) <= LIM["drag_same_lift"])
    d = float(c[1](float(r["alpha_deg"]))) - s["CL"]; add(name, g, "lift at the same angle, low minus high", f"{d:+.4f}", LIM["lift_same_angle"], abs(d) <= LIM["lift_same_angle"])
    error[(r["stage"], r["aircraft"], m, float(r["alpha_deg"]), number(r.get("aspect_ratio") or ""))] = (e, g, name)
for (st, craft, m, al, ar), (e, g, name) in error.items():
    if craft != "Oblique": continue
    o = next((v for (s2, c2, m2, a2, _), v in error.items() if c2 == "Baseline" and (m2, a2) == (m, al)), None)
    if o: add(name, g, f"gap: oblique drag error minus the original's, Mach {m:g}, {al:+g} deg", f"{100 * (e - o[0]):+.1f}%", f"{100 * LIM['aircraft_gap']:g}%", abs(e - o[0]) <= LIM["aircraft_gap"])
(ROOT / "results/qualification").mkdir(parents=True, exist_ok=True)
with open(ROOT / "results/qualification/checks.csv", "w", newline="", encoding="utf-8") as fh: csv.writer(fh).writerows([["run", "group", "check", "value", "limit", "result"]] + rows)
for q in rows: print(*q, sep=" | ")
stage = sys.argv[1] if len(sys.argv) > 1 else "2B"; missing = [r["run_id"] for r in plan if r["stage"] == stage and r["run_id"] not in done]
bad = [q for q in rows if q[-1] == "FAIL" and q[0].startswith(stage + "_")]
if bad: print("Next: python scripts/swap_speed.py")
print("LOW RESOLUTION:", f"not decided yet, {len(missing)} high-resolution runs are missing or did not count" if missing else f"FAILED {len(bad)} checks. Read the table 'If a check fails' in Stage 2B" if bad else "QUALIFIED"); sys.exit(bool(bad or missing))
