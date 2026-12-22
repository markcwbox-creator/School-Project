"""Two checks on a friction-free run that need no wind tunnel, because the right answer is known exactly.

  1. Total pressure: friction-free air keeps all of it until it meets a shock wave. So on the skin at the nose of a subsonic-speed wing it must stay 1.
     Anything lost there is "false friction" made by cells that are too big.
  2. A symmetric wing at 0 degrees makes no lift and no negative drag.
Usage: python scripts/false_friction.py          reads every run in results_pc/mesh_diagnosis"""
import csv, json, math, shutil, sys, tempfile
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent)); import su2_output
ROOT = su2_output.ROOT; OUT = ROOT / "results_pc/mesh_diagnosis"; rows = []
for q in csv.DictReader(open(OUT / "summary.csv")):
    d = OUT / q["name"]; t = Path(tempfile.mkdtemp())
    if not (d / "surface_flow.csv").exists(): continue
    for f in ("run.cfg", "surface_flow.csv"): shutil.copy(d / f, t / f)
    (t / "summary.json").write_text(json.dumps(dict(mesh=f"DIAG_{q['name']}.su2", mesh_sha256=su2_output.identity.sha(ROOT / f"meshes/DIAG_{q['name']}.su2"), CL=float(q["CL"]), CD=float(q["CD"]), input_row=dict(mach=0.8395, alpha_deg=float(q["angle_deg"]), solver="Euler")))); r = su2_output.read(t); shutil.rmtree(t)
    k = r["tri"]["BODY"]; P = r["P"][k]; c = P.mean(1); A = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) / 2; y = c[:, 1]; chord = 0.8059 * (1 - 0.438 * np.minimum(y, 1.1963) / 1.1963); x = (c[:, 0] - y * math.tan(math.pi / 6)) / chord
    total = r["total"][k].mean(1); part = lambda w: round(100 * (1 - float((total * A)[w].sum() / A[w].sum())), 3); wing = y < 1.19
    rows.append(dict(name=q["name"], size=q["size_factor"], front=q["front_edge"], back=q["back_edge"], angle=q["angle_deg"], cells=q["cells"], CL=round(float(q["CL"]), 5), CD=round(float(q["CD"]), 6), lost_pct_nose=part(wing & (x < 0.02)), lost_pct_lower_middle=part(wing & (c[:, 2] < 0) & (x > 0.2) & (x < 0.8)), lost_pct_back_edge=part(wing & (x > 0.98))))
with open(OUT / "false_friction.csv", "w", newline="") as h: w = csv.DictWriter(h, list(rows[0])); w.writeheader(); w.writerows(rows)
print(*rows[0], sep=" | "); [print(*r.values(), sep=" | ") for r in rows]
