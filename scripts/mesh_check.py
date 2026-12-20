"""Mesh error of the low resolution on both C608 versions, with the same method and the same function as Stage 1 (Celik et al., 2008, Steps 1-5).
Zig-zagging results are reported as "oscillating" but use the same formula, as Celik et al. do in their own example (p. 4 and Table 1).
  python scripts/mesh_check.py 2B    starting wing and original   ->  results/qualification/mesh_error.csv
  python scripts/mesh_check.py 5     chosen wing                  ->  results/stage5/mesh_error.csv"""
import csv, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import wing_design
from compare_onera import gci, mesh_uncertainty
from make_mesh import mesh_name, with_winner

ROOT = Path(__file__).resolve().parent.parent; plan = list(csv.DictReader(open(ROOT / "runs/planned/experiment_matrix.csv", encoding="utf-8"))); STAGE = sys.argv[1] if len(sys.argv) > 1 else "5"
OUT = ROOT / ("results/qualification" if STAGE == "2B" else "results/stage5"); key = lambda r: (r["aircraft"], r["mach"], r["sweep_deg"], r["alpha_deg"], r["aspect_ratio"], r["pivot_pct"], r["wing"], r["mesh"]); found = {}
if STAGE == "5" and not (ROOT / "config/winning_wing.json").exists(): sys.exit("Stage 3 has not picked a wing yet")
for r in plan:
    if r["solver"] != "Euler" or r["note"].startswith("repeat") or float(r["beta_deg"] or 0) or r["stage"] in ("1", "2") or not wing_design.ready(r): continue
    r = with_winner(r); f = ROOT / "results/runs" / r["run_id"] / "summary.json"
    if f.exists() and (s := json.loads(f.read_text()))["status"] == "CONVERGED" and s["mesh"] == mesh_name(r) + ".su2": found[key(r)] = (s, json.loads((ROOT / "meshes" / f"{mesh_name(r)}.json").read_text())["cells"])
MAIN = json.loads((ROOT / "config/experiment.json").read_text(encoding="utf-8"))["main_mesh"]; at = {"fine": 0, "medium": 1, "coarse": 2}[MAIN]; out, missing = [], []
for r in plan:
    if r["stage"] != STAGE or r["mesh"] != "fine" or r["solver"] != "Euler": continue
    r = with_winner(r); three = [found.get(key(dict(r, mesh=m))) for m in ("fine", "medium", "coarse")]; name = f"{r['aircraft']} Mach {r['mach']}"
    if None in three: missing.append(name); continue
    for q, lim in (("CL", 0.02), ("CD", 0.05)):
        v = [t[0][q] for t in three]; g = gci(v, [t[1] for t in three]); error = mesh_uncertainty(g, at)
        out.append([name, q, *v, g["behaviour"], round(g["observed_order"], 3), f"{100 * error:.2f}%", f"{100 * lim:g}%", "PASS" if error <= lim else "FAIL"])
OUT.mkdir(parents=True, exist_ok=True)
with open(OUT / "mesh_error.csv", "w", newline="", encoding="utf-8") as f: csv.writer(f).writerows([["case", "quantity", "fine", "medium", "coarse", "behaviour", "observed_order", f"{MAIN}_mesh_error", "limit", "result"]] + out)
for o in out: print(*o, sep=" | ")
if missing: sys.exit("not finished yet: " + ", ".join(missing))
