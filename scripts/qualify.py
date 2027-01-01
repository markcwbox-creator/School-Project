"""Is the low resolution good enough on the C608? Compares it with every finished high-resolution (RANS) run of Stages 2B and 5.

  low  = Euler on the medium mesh + friction formula (PC)        high = RANS, with a boundary layer (AWS)
  1. Drag at the same lift: low against high.     2. Lift at the same angle: low minus high.
  3. Gap: the oblique aircraft's drag error minus the original's at the same condition. The study compares the two aircraft, so an error both share matters less than one they do not.
The low-resolution drag at the wanted lift is read from the same smooth curve the mission uses (aero_tables.py), never outside the tested angles.
Pass rule (D9): NASA-STD-7009B overlap (overlap.py). The low resolution's range is its mesh error on the same aircraft (Stage 2B mesh tests). The high resolution's is borrowed from the F-8 (overlap.py),
used as a fraction of the value. The gap passes if zero lies inside the sum of both aircraft's ranges.
Cap (D9): the mesh error of drag of each aircraft and resolution must be 1% or less (config/validation_uncertainty.json). A swap cannot repair that.
Writes results/qualification/checks.csv."""
import csv, json, math, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import aero_tables as A
import finished, identity, overlap, run_list
from isa import isa

ROOT = A.ROOT; U = {(c, k): overlap.mesh_fraction(c, k, stages=("2B",)) for c in ("Baseline", "Oblique") for k in ("Euler", "RANS")}; CHOSEN = overlap.mesh_fraction("Oblique", "Euler", stages=("4", "5")); SAME = ("aircraft", "mach", "sweep_deg", "aspect_ratio", "pivot_pct", "wing"); rows = []
number = lambda v: float(v) if str(v).replace(".", "", 1).lstrip("-").isdigit() else v          # so "1.4" and "1.40" are the same condition
key = lambda r: tuple(number(r.get(k) or "") for k in SAME)
runs = [json.loads(f.read_text(encoding="utf-8")) for f in sorted((ROOT / "results/runs").glob("*/summary.json"))]
low, high = {}, []
for s in runs:
    r = s["input_row"]
    if r["aircraft"] not in ("Baseline", "Oblique") or r["stage"] == "P" or r["note"].startswith(("repeat", "opengap")) or float(r.get("beta_deg") or 0) or s["status"] != "CONVERGED": continue
    if r["solver"] == "RANS": high.append(s)
    elif r["mesh"] == A.MAIN: low.setdefault(key(r), {})[float(r["alpha_deg"])] = s
plan = [r for r in run_list.rows(("experiment_matrix", "swap_runs")) if r["solver"] == "RANS" and r["aircraft"] in ("Baseline", "Oblique")]
done = {s["run_id"] for s in high}; error = {}


def add(run, group, what, value, limit, ok): rows.append([run, group, what, value, limit, "information" if group == "mesh test" else "PASS" if ok else "FAIL"])      # a run of the mesh test measures the mesh error. It is on another mesh than the study uses, so it is reported, not judged


def cap(run, craft, solver, fraction): value, limit, ok = overlap.cap_check(fraction and fraction["CD"]); rows.append([run, "mesh cap", f"mesh error of drag (95%), {craft}, {'low resolution' if solver == 'Euler' else 'high resolution (borrowed from the F-8)'}", value, limit, "PASS" if ok else "FAIL"])


for (craft, solver), u in U.items(): cap(f"2B_mesh_error_{craft}_{solver}", craft, solver, u)
if (sys.argv[1] if len(sys.argv) > 1 else "2B") == "5": cap("5_mesh_error_chosen_wing_Euler", "chosen wing", "Euler", CHOSEN)


def low_range(r): return CHOSEN if r["stage"] == "5" and r["aircraft"] == "Oblique" else U[(r["aircraft"], "Euler")]              # the chosen wing has its own low-resolution mesh test (Stage 5)


for s in high:
    r = s["input_row"]; name, g = s["run_id"], r["note"]; m, sw = float(r["mach"]), float(r["sweep_deg"] or 0); T, p, rho, a, mu = isa(A.REF["_altitude_m"][f"{m:.2f}"]); points = []
    for angle, q in low.get(key(r), {}).items():
        skin = identity.mesh_facts(q)["aircraft_skin_m2"]
        points.append(dict(alpha_deg=angle, CL=q["CL"], CD_euler=q["CD"], CD_friction=A.friction.drag_coefficient(A.parts_for(r["aircraft"], r, skin), m, T, rho * m * a / mu, A.AREA, sw)))
    if len(points) < 3: add(name, g, "low-resolution runs at this condition", len(points), "3 or more", False); continue
    c = A.curve(points); x = A.drag_at(c, s["CL"])
    if x is None: add(name, g, "lift is inside the low-resolution angles", f"{s['CL']:.4f}", "inside", False); continue
    lo, hi = low_range(r), U[(r["aircraft"], "RANS")]
    if lo is None or hi is None: add(name, g, "mesh tests of both resolutions on this aircraft", "not finished", "needed", False); continue
    e = x[1] / s["CD"] - 1; add(name, g, "drag at the same lift, low against high", f"{100 * e:+.1f}%", "ranges overlap: " + overlap.text(x[1], lo["CD"] * x[1], s["CD"], hi["CD"] * s["CD"]), overlap.agree(x[1], lo["CD"] * x[1], s["CD"], hi["CD"] * s["CD"]))
    cl = float(c[1](float(r["alpha_deg"]))); add(name, g, "lift at the same angle, low minus high", f"{cl - s['CL']:+.4f}", "ranges overlap: " + overlap.text(cl, lo["CL"] * abs(cl), s["CL"], hi["CL"] * abs(s["CL"])), overlap.agree(cl, lo["CL"] * abs(cl), s["CL"], hi["CL"] * abs(s["CL"])))
    if g != "mesh test": error[(r["stage"], r["aircraft"], m, float(r["alpha_deg"]), number(r.get("aspect_ratio") or ""))] = (e, g, name, lo["CD"] + hi["CD"])
for (st, craft, m, al, ar), (e, g, name, wide) in error.items():
    if craft != "Oblique": continue
    o = next((v for (s2, c2, m2, a2, _), v in error.items() if c2 == "Baseline" and (m2, a2) == (m, al)), None)
    if o:
        room = wide + o[3]           # each drag error is uncertain by both resolutions' ranges, for each aircraft
        add(name, g, f"gap: oblique drag error minus the original's, Mach {m:g}, {al:+g} deg", f"{100 * (e - o[0]):+.1f}%", f"zero inside the range: {100 * room:.1f}% or less", abs(e - o[0]) <= room)
(ROOT / "results/qualification").mkdir(parents=True, exist_ok=True)
with open(ROOT / "results/qualification/checks.csv", "w", newline="", encoding="utf-8") as fh: csv.writer(fh).writerows([["run", "group", "check", "value", "limit", "result"]] + rows)
identity.record_inputs(ROOT / "results/qualification/checks.csv", finished.summaries())
for q in rows: print(*q, sep=" | ")
stage = sys.argv[1] if len(sys.argv) > 1 else "2B"; missing = [r["run_id"] for r in plan if r["stage"] == stage and r["run_id"] not in done]
bad = [q for q in rows if q[-1] == "FAIL" and q[0].startswith(stage + "_")]
print("LOW RESOLUTION:", f"not decided yet, {len(missing)} high-resolution runs are missing or did not count" if missing else f"FAILED {len(bad)} checks. Read the table 'If a check fails' in Stage 2B" if bad else "QUALIFIED"); sys.exit(bool(bad or missing))
