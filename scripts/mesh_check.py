"""Stage 5: mesh error for both aircraft, with the same method and the same function as Stage 1 (Celik et al., 2008, Steps 1-5).
Zig-zagging results are reported as "oscillating" but use the same formula, as Celik et al. do in their own example (p. 4 and Table 1). Writes results/stage5/mesh_error.csv."""
import csv, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from compare_onera import gci, mesh_uncertainty
from make_mesh import mesh_name, with_winner

ROOT = Path(__file__).resolve().parent.parent; plan = list(csv.DictReader(open(ROOT / "runs/planned/experiment_matrix.csv", encoding="utf-8")))
if not (ROOT / "config/winning_wing.json").exists(): sys.exit("Stage 3 has not picked a wing yet")
win = json.loads((ROOT / "config/winning_wing.json").read_text()); key = lambda r: (r["aircraft"], r["mach"], r["sweep_deg"], r["alpha_deg"], r["mesh"]); found = {}
for r in plan:
    if r["solver"] != "Euler" or r["note"] or float(r["beta_deg"] or 0) or (not r["stage"].startswith("3") or r["stage"] == "3B") and r["stage"] not in ("4", "5"): continue
    r = with_winner(r)
    if r["aircraft"] == "Oblique" and (r["wing"], float(r["aspect_ratio"]), float(r["pivot_pct"])) != (win["wing"], float(win["aspect_ratio"]), float(win["pivot_pct"])): continue
    f = ROOT / "results/runs" / r["run_id"] / "summary.json"
    if f.exists() and (s := json.loads(f.read_text()))["status"] == "CONVERGED": found[key(r)] = (s, json.loads((ROOT / "meshes" / f"{mesh_name(with_winner(r))}.json").read_text())["cells"])
MAIN = json.loads((ROOT / "config/experiment.json").read_text(encoding="utf-8"))["main_mesh"]; at = {"fine": 0, "medium": 1, "coarse": 2}[MAIN]; out, missing = [], []
for r in plan:
    if r["stage"] != "5" or r["mesh"] != "fine" or r["solver"] != "Euler": continue
    three = [found.get(key(dict(r, mesh=m))) for m in ("fine", "medium", "coarse")]; name = f"{r['aircraft']} Mach {r['mach']}"
    if None in three: missing.append(name); continue
    for q, lim in (("CL", 0.02), ("CD", 0.05)):
        v = [t[0][q] for t in three]; g = gci(v, [t[1] for t in three]); error = mesh_uncertainty(g, at)
        out.append([name, q, *v, g["behaviour"], round(g["observed_order"], 3), f"{100 * error:.2f}%", f"{100 * lim:g}%", "PASS" if error <= lim else "FAIL"])
(ROOT / "results/stage5").mkdir(parents=True, exist_ok=True)
with open(ROOT / "results/stage5/mesh_error.csv", "w", newline="", encoding="utf-8") as f: csv.writer(f).writerows([["case", "quantity", "fine", "medium", "coarse", "behaviour", "observed_order", f"{MAIN}_mesh_error", "limit", "result"]] + out)
for o in out: print(*o, sep=" | ")
if missing: sys.exit("not finished yet: " + ", ".join(missing))
