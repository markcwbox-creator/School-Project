"""Stage 4: do the same inputs give the same answer? Compares the original C608 at Mach 1.40, 0 degrees with its repeat. Limit: 0.1% for lift and drag."""
import csv, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); import finished, identity
ROOT = Path(__file__).resolve().parent.parent; plan = [r for r in csv.DictReader(open(ROOT / "runs/planned/experiment_matrix.csv", encoding="utf-8")) if r["stage"] == "4" and r["aircraft"] == "Baseline" and float(r["mach"]) == 1.4 and float(r["alpha_deg"]) == 0 and not float(r["beta_deg"] or 0)]
runs = {r["run_id"]: json.loads(f.read_text()) for r in plan if (f := ROOT / "results/runs" / r["run_id"] / "summary.json").exists()}; first = next(r["run_id"] for r in plan if not r["note"]); rows = []
if len(runs) < len(plan) or any(s["status"] != "CONVERGED" for s in runs.values()): sys.exit("repeat check: not all runs are finished")
for i, s in runs.items():
    if i == first: continue
    for q in ("CL", "CD"): d = abs(s[q] / runs[first][q] - 1); rows.append([i, q, runs[first][q], s[q], f"{100 * d:.4f}%", "0.1%", "PASS" if d <= 0.001 else "FAIL"])
(ROOT / "results/stage4").mkdir(parents=True, exist_ok=True)
with open(ROOT / "results/stage4/repeat_check.csv", "w", newline="", encoding="utf-8") as f: csv.writer(f).writerows([["run", "quantity", "first run", "repeat", "difference", "limit", "result"]] + rows)
identity.record_inputs(ROOT / "results/stage4/repeat_check.csv", finished.summaries())
for r in rows: print(*r, sep=" | ")
sys.exit(any(r[-1] == "FAIL" for r in rows))
