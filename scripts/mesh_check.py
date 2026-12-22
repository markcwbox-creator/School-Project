"""Mesh error of the low resolution on both C608 versions, with the same method as Stage 1 (mesh_error.py: Eca and Hoekstra, 2014).
  python scripts/mesh_check.py 2B    starting wing and original   ->  results/qualification/mesh_error.csv
  python scripts/mesh_check.py 5     chosen wing                  ->  results/stage5/mesh_error.csv"""
import csv, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import wing_design
import identity, mesh_error, overlap, run_list
from make_mesh import mesh_name, with_winner

ROOT = Path(__file__).resolve().parent.parent; plan = run_list.rows(("experiment_matrix",)); STAGE = sys.argv[1] if len(sys.argv) > 1 else "5"
OUT = ROOT / ("results/qualification" if STAGE == "2B" else "results/stage5"); key = lambda r: (r["aircraft"], r["mach"], r["sweep_deg"], r["alpha_deg"], r["aspect_ratio"], r["pivot_pct"], r["wing"], r["mesh"]); found = {}
if STAGE == "5" and not (ROOT / "config/winning_wing.json").exists(): sys.exit("Stage 3 has not picked a wing yet")
for r in plan:
    if r["solver"] != "Euler" or r["note"].startswith("repeat") or float(r["beta_deg"] or 0) or r["stage"] in ("1", "2") or not wing_design.ready(r): continue
    r = with_winner(r); f = ROOT / "results/runs" / r["run_id"] / "summary.json"
    if f.exists() and (s := json.loads(f.read_text()))["status"] == "CONVERGED" and s["mesh"] == mesh_name(r) + ".su2": found[key(r)] = (s, identity.mesh_facts(s)["cells"])
MAIN = json.loads((ROOT / "config/experiment.json").read_text(encoding="utf-8"))["main_mesh"]; LEVELS = ["coarse", "between", "medium", "fine"]; out, missing = [], []
for r in plan:
    if r["stage"] != STAGE or r["mesh"] != "fine" or r["solver"] != "Euler": continue
    r = with_winner(r); runs = [found.get(key(dict(r, mesh=m))) for m in LEVELS]; name = f"{r['aircraft']} Mach {r['mach']}"
    if None in runs: missing.append(name); continue
    for q in ("CL", "CD"):                                          # D9: the mesh error is the uncertainty used by the overlap rule (overlap.py). Drag also has a cap; qualify.py puts the largest one in the gate
        v = [t[0][q] for t in runs]; u = mesh_error.uncertainty(v, [t[1] for t in runs]); error = float(u["U"][LEVELS.index(MAIN)] / abs(v[LEVELS.index(MAIN)]))
        out.append([name, q, *v, u["kind"], "none" if u["p"] is None else round(u["p"], 3), u["F"], f"{100 * error:.2f}%", *((lambda c: [c[1], "PASS" if c[2] else "FAIL"])(overlap.cap_check(error)) if q == "CD" else ["information", ""])])
OUT.mkdir(parents=True, exist_ok=True)
with open(OUT / "mesh_error.csv", "w", newline="", encoding="utf-8") as f: csv.writer(f).writerows([["case", "quantity", *LEVELS, "fit_used", "observed_order", "safety_factor", f"{MAIN}_mesh_error", "limit", "result"]] + out)
for o in out: print(*o, sep=" | ")
if missing: sys.exit("not finished yet: " + ", ".join(missing))
