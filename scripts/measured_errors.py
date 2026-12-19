"""Stage 7, step 1: turns the errors measured in Stages 1 to 5 into the uncertainty numbers. Writes config/measured_errors.json and results/stage7/error_sources.csv.

Rules (PROPOSED, fixed before any real run). Every number is one standard deviation, as a fraction.
  drag_own     errors that can differ between the aircraft: largest Stage 5 mesh error in drag / 2, combined with half of the difference between the two aircraft's friction-formula errors
  lift_own     largest Stage 5 mesh error in lift / 2          (a Grid Convergence Index is treated as a 95% range, which is two standard deviations)
  drag_shared  errors both aircraft share: root-mean-square F-8 drag difference, combined with the C608 friction-formula error averaged over both aircraft
  lift_shared  root-mean-square error of the F-8 lift slope
"Combined" = square root of the sum of squares. The engine and weight numbers stay as they are in config/mission.json, because no stage measures them."""
import csv, json, math, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; pct = lambda t: float(t.strip().strip("%")) / 100; both = lambda *v: math.sqrt(sum(x * x for x in v)); rms = lambda v: math.sqrt(sum(x * x for x in v) / len(v))
def table(p):
    f = ROOT / p
    if not f.exists(): sys.exit(f"missing: {p}. Finish the earlier stages first")
    return list(csv.DictReader(open(f, encoding="utf-8")))
mesh = table("results/stage5/mesh_error.csv"); col = next(k for k in mesh[0] if k.endswith("mesh_error")); m = {q: max(pct(r[col]) for r in mesh if r["quantity"] == q) for q in ("CL", "CD")}
f8 = table("results/validation/f8_owra/checks.csv"); drag8 = [pct(r["value"]) for r in f8 if r["check"].startswith("drag") and not r["case"].endswith(("rans", "coarse", "fine"))]; slope8 = [pct(r["value"]) for r in f8 if r["check"].startswith("lift slope")]
fr = {}; note = "C608 friction runs"
for r in table("results/friction_runs/checks.csv"):
    if r["run"].startswith("5_") and r["check"].startswith("drag"): fr.setdefault("Baseline" if "_Baseline_" in r["run"] else "Oblique", []).append(pct(r["value"]))
if set(fr) != {"Baseline", "Oblique"}:                                  # the fallback written in Stage 5: use the ONERA and F-8 friction runs, for both the size and the difference
    v = [pct(r["value"]) for r in table("results/friction_runs/checks.csv") if r["run"][:2] in ("1_", "2_") and r["check"].startswith("drag")]; note = "ONERA and F-8 friction runs, because the C608 ones did not finish"
    if not v: sys.exit("no friction runs to measure the friction error from")
    mean, gap = rms(v), 2 * rms(v)
else: b, o = (sum(fr[k]) / len(fr[k]) for k in ("Baseline", "Oblique")); mean, gap = (b + o) / 2, o - b
if not drag8 or not slope8: sys.exit("Stage 2 is not finished")
out = dict(drag_own=both(m["CD"] / 2, gap / 2), lift_own=m["CL"] / 2, drag_shared=both(rms(drag8), mean), lift_shared=rms(slope8)); out = {k: round(v, 5) for k, v in out.items()}
(ROOT / "config/measured_errors.json").write_text(json.dumps(dict(_from="scripts/measured_errors.py. Do not edit by hand.", _friction_from=note, **out), indent=2) + "\n", encoding="utf-8"); (ROOT / "results/stage7").mkdir(parents=True, exist_ok=True)
rows = [["largest mesh error, drag", m["CD"]], ["largest mesh error, lift", m["CL"]], ["F-8 drag difference, root-mean-square", rms(drag8)], ["F-8 lift slope error, root-mean-square", rms(slope8)], [f"friction formula error, average ({note})", mean], ["friction formula error, oblique minus original", gap]] + [[f"USED: {k}", v] for k, v in out.items()]
with open(ROOT / "results/stage7/error_sources.csv", "w", newline="", encoding="utf-8") as f: csv.writer(f).writerows([["source", "fraction"]] + [[a, round(x, 5)] for a, x in rows])
for a, x in rows: print(f"{a} | {100 * x:.2f}%")
