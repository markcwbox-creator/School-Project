"""Checks every finished friction (RANS) run. Writes results/friction_runs/checks.csv.   Usage: python scripts/friction_check.py

1. Was the mesh fine enough at the skin? y+ should average 1 or less, with 95% of the skin at 2 or less.
2. ONERA wing and F-8 only: Euler + friction formula against RANS at the same angle. Pass (D9, overlap.py): the two uncertainty ranges overlap,
   each range being that resolution's mesh error. The C608 is judged at the same lift by qualify.py.
"""
import csv, json, math, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import finished, friction, identity, overlap, su2_output
from run_case import REF, air_for

ROOT = su2_output.ROOT; LIM = json.loads((ROOT / "config/friction_mesh.json").read_text(encoding="utf-8"))["limits"]; FR = json.loads((ROOT / "config/friction.json").read_text(encoding="utf-8")); rows = []


def add(run, what, value, limit, ok): rows.append([run, what, value, limit, "" if ok is None else "PASS" if ok else "FAIL"])


def y_plus(folder):
    """Area-weighted mean and 95th percentile of SU2's own y+ over the aircraft's skin (from the plain-text surface file)."""
    L = (folder / "surface_flow.vtk").read_text().split("\n"); find = lambda w: next(i for i, l in enumerate(L) if l.startswith(w)); k = find("POINTS"); n = int(L[k].split()[1]); read = lambda a, stop: np.array(" ".join(L[a:stop]).split(), float)
    X = read(k + 1, find("CELLS"))[:3 * n].reshape(-1, 3); c = read(find("CELLS") + 1, find("CELL_TYPES")).astype(int).reshape(-1, 4)[:, 1:]; a = find("SCALARS Y_Plus") + 2; y = np.array(" ".join(L[a:a + n + 50]).split("SCALARS")[0].split()[:n], float)
    area = np.linalg.norm(np.cross(X[c[:, 1]] - X[c[:, 0]], X[c[:, 2]] - X[c[:, 0]]), axis=1) / 2; v = y[c].mean(1); keep = v > 0; area, v = area[keep], v[keep]; o = np.argsort(v); share = np.cumsum(area[o]) / area.sum()      # the engine face has no y+ and is left out
    return float((v * area).sum() / area.sum()), float(v[o][np.searchsorted(share, 0.95)])


def partner(s):
    """The finished low-resolution run at the same condition: always the mesh the study really uses (medium), because that is what is being tested."""
    r = s["input_row"]; same = ("aircraft", "mach", "sweep_deg", "alpha_deg", "aspect_ratio", "pivot_pct", "wing"); found = {}
    for f in (ROOT / "results/runs").glob("*/summary.json"):
        q = json.loads(f.read_text()); e = q["input_row"]
        if e["solver"] == "Euler" and q["status"] == "CONVERGED" and all(str(e.get(k)) == str(r.get(k)) for k in same) and not float(e.get("beta_deg") or 0) and ("above_body" in e["note"]) == ("above_body" in r["note"]) and not e["note"].startswith(("repeat", "opengap")): found[e["mesh"]] = q
    return found.get(overlap.used(r["aircraft"], "Euler"))


for f in sorted((ROOT / "results/runs").glob("*/summary.json")):
    s = json.loads(f.read_text()); r = s["input_row"]
    if r["solver"] != "RANS": continue
    add(s["run_id"], "run finished normally", s["status"], "CONVERGED", s["status"] == "CONVERGED")
    if not (f.parent / "surface_flow.vtk").exists(): continue
    m, h = y_plus(f.parent); add(s["run_id"], "average y+", round(m, 2), LIM["y_plus_mean"], m <= LIM["y_plus_mean"]); add(s["run_id"], "y+ that 95% of the skin stays under", round(h, 2), LIM["y_plus_95pct"], h <= LIM["y_plus_95pct"])
    if r["aircraft"] in ("Baseline", "Oblique") or r["stage"] == "P": continue                 # Stage 0B only checks that the setup works. Its accuracy is judged in Stage 1, where the mesh error is known
    e = partner(s)
    if not e: add(s["run_id"], "Euler run at the same condition", "not finished", "needed", None); continue
    ref = REF[r["aircraft"]]; p, t = air_for(r); mach = float(r["mach"]); V = mach * math.sqrt(1.4 * 287.05 * t); re = p / 287.05 / t * V / friction.viscosity(t); info = identity.mesh_facts(e); skin = info.get("aircraft_skin_m2", info["skin_area_m2"]); sweep = float(r["sweep_deg"] or 0)
    if r["aircraft"] == "ONERA": parts = [{"part": "wing", "skin_m2": skin, "length_m": ref["chord_m"]}]; sweep = 0.0
    else: parts = [dict(q) for q in FR["F8"]]; parts[1]["skin_m2"] = skin - parts[0]["skin_m2"]
    cf = friction.drag_coefficient(parts, mach, t, re, ref["area_m2"], sweep); lo, hi = overlap.mesh_fraction(r["aircraft"], "Euler"), overlap.mesh_fraction(r["aircraft"], "RANS")
    if lo is None or hi is None: add(s["run_id"], "mesh tests of both resolutions", "not finished", "needed", False); continue
    E_, R_ = e["CD"] + cf, s["CD"]; add(s["run_id"], f"drag: {e['mesh'].split('.')[0]} Euler {e['CD']:.5f} + friction {cf:.5f} against RANS {R_:.5f}", overlap.text(E_, lo["CD"] * E_, R_, hi["CD"] * R_), "ranges overlap", overlap.agree(E_, lo["CD"] * E_, R_, hi["CD"] * R_))
    add(s["run_id"], f"lift: Euler {e['CL']:.4f} against RANS {s['CL']:.4f}", overlap.text(e["CL"], lo["CL"] * abs(e["CL"]), s["CL"], hi["CL"] * abs(s["CL"])), "ranges overlap", overlap.agree(e["CL"], lo["CL"] * abs(e["CL"]), s["CL"], hi["CL"] * abs(s["CL"])))
if not rows: sys.exit("no friction runs yet")
(ROOT / "results/friction_runs").mkdir(parents=True, exist_ok=True)
with open(ROOT / "results/friction_runs/checks.csv", "w", newline="", encoding="utf-8") as fh: csv.writer(fh).writerows([["run", "check", "value", "limit", "result"]] + rows)
identity.record_inputs(ROOT / "results/friction_runs/checks.csv", finished.summaries())
for q in rows: print(*q, sep=" | ")
