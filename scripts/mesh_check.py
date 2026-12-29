"""Mesh error of the low resolution on both C608 versions, with the same method as Stage 1 (mesh_error.py: Eca and Hoekstra, 2014).
  python scripts/mesh_check.py 2B    starting wing and original   ->  results/qualification/mesh_error.csv
  python scripts/mesh_check.py 5     chosen wing                  ->  results/stage5/mesh_error.csv
Stage 2B also writes results/qualification/comparison_mesh_error.csv: the mesh error of the oblique aircraft compared with the original (DRAFT check, reported and not judged until the limit is approved)."""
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
    if r["solver"] != "Euler" or r["note"].startswith(("repeat", "opengap")) or float(r["beta_deg"] or 0) or r["stage"] in ("1", "2") or not wing_design.ready(r): continue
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


def compare(old, new):
    """Oblique divided by original on each mesh, for drag and drag per lift. The mesh error is in percentage points of the original's value on the study's mesh. old, new: (CL, CD, cells) for each level."""
    i, rows = LEVELS.index(MAIN), []; cells = [(a[2] * b[2]) ** 0.5 for a, b in zip(old, new)]                    # cell count of a pair: geometric mean
    for q, f in (("drag", lambda s: s[1]), ("drag per lift", lambda s: s[1] / s[0])):
        x = [f(b) / f(a) for a, b in zip(old, new)]; u = mesh_error.uncertainty(x, cells); own = [mesh_error.uncertainty([f(s) for s in w], [s[2] for s in w])["U"][i] / abs(f(w[i])) for w in (old, new)]
        rows.append([q, *(f"{100 * (v - 1):+.2f}%" for v in x), "none" if u["p"] is None else round(u["p"], 3), u["F"], f"{100 * u['U'][i]:.2f}", f"{100 * abs(x[i]) * (own[0] ** 2 + own[1] ** 2) ** 0.5:.2f}"])
    return rows


if STAGE == "2B":
    pairs = []
    for r in plan:
        if r["stage"] != "2B" or r["mesh"] != "fine" or r["solver"] != "Euler" or r["aircraft"] != "Oblique": continue
        o = next((b for b in plan if b["stage"] == "2B" and b["mesh"] == "fine" and b["solver"] == "Euler" and b["aircraft"] == "Baseline" and (b["mach"], b["alpha_deg"]) == (r["mach"], r["alpha_deg"])), None)
        both = [[found.get(key(dict(with_winner(w), mesh=m))) for m in LEVELS] if w else [None] for w in (o, r)]
        if None in both[0] + both[1]: continue                          # already listed as missing above
        pairs += [[f"Mach {r['mach']}", *row] for row in compare(*([(s["CL"], s["CD"], n) for s, n in w] for w in both))]
    with open(OUT / "comparison_mesh_error.csv", "w", newline="", encoding="utf-8") as f: csv.writer(f).writerows([["case", "oblique_against_original", *(f"difference_{m}" for m in LEVELS), "observed_order", "safety_factor", f"{MAIN}_mesh_error_points", "points_if_nothing_cancelled"]] + pairs)
    for o in pairs: print("comparison (not judged yet)", *o, sep=" | ")
if missing: sys.exit("not finished yet: " + ", ".join(missing))
