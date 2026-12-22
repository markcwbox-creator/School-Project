"""Stage 7, step 1: turns the errors measured in Stages 1 to 5 into the uncertainty numbers. Writes config/measured_errors.json and results/stage7/error_sources.csv.

Rules (PROPOSED, fixed before any real run). Every number is one standard deviation, as a fraction.
  drag_own     errors that can differ between the aircraft: largest low-resolution mesh error in drag (Stages 2B and 5) / 2, combined with the largest high-resolution mesh error in drag (Stage 2B) / 2
               (the low resolution is compared with the high one, so the high one's own error counts too), and with half of the difference between the two aircraft's low-against-high drag errors
  lift_own     the same two mesh errors, in lift, combined               (Eca and Hoekstra, 2014, p. 108: the uncertainty is a range with 95% coverage, and 95% of a normal distribution is about two standard deviations)
  drag_shared  errors both aircraft share: root-mean-square F-8 drag difference, combined with the C608 low-against-high drag error averaged over both aircraft
  lift_shared  root-mean-square error of the F-8 lift slope
"Combined" = square root of the sum of squares. The engine and weight numbers stay as they are in config/mission.json, because no stage measures them."""
import csv, json, math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import overlap
ROOT = Path(__file__).resolve().parent.parent; pct = lambda t: float(t.strip().strip("%")) / 100; both = lambda *v: math.sqrt(sum(x * x for x in v)); rms = lambda v: math.sqrt(sum(x * x for x in v) / len(v))
def table(p):
    f = ROOT / p
    if not f.exists(): sys.exit(f"missing: {p}. Finish the earlier stages first")
    return list(csv.DictReader(open(f, encoding="utf-8")))
mesh = table("results/qualification/mesh_error.csv") + table("results/stage5/mesh_error.csv"); col = next(k for k in mesh[0] if k.endswith("mesh_error")); m = {q: max(pct(r[col]) for r in mesh if r["quantity"] == q) for q in ("CL", "CD")}
f8 = table("results/validation/f8_owra/checks.csv"); drag8 = [pct(r["value"]) for r in f8 if r["check"].startswith("drag") and not r["case"].endswith(("rans", "coarse", "between", "fine"))]; slope8 = [pct(r["value"]) for r in f8 if r["check"].startswith("lift slope")]
fr = {}; note = "low against high resolution, regular flight, Stages 2B and 5"
for r in table("results/qualification/checks.csv"):
    if r["group"] == "regular" and r["check"].startswith("drag"): fr.setdefault("Baseline" if "_Baseline_" in r["run"] else "Oblique", []).append(pct(r["value"]))
if set(fr) != {"Baseline", "Oblique"}: sys.exit("the low-against-high comparison is not finished for both aircraft")
b, o = (sum(fr[k]) / len(fr[k]) for k in ("Baseline", "Oblique")); mean, gap = (b + o) / 2, o - b
if not drag8 or not slope8: sys.exit("Stage 2 is not finished")
high = [overlap.mesh_fraction(k, "RANS", stages=("2B",)) for k in ("Baseline", "Oblique")]
if None in high: sys.exit("the high-resolution mesh test of Stage 2B is not finished for both aircraft")
h = {q: max(x[q] for x in high) for q in ("CL", "CD")}
out = dict(drag_own=both(m["CD"] / 2, h["CD"] / 2, gap / 2), lift_own=both(m["CL"] / 2, h["CL"] / 2), drag_shared=both(rms(drag8), mean), lift_shared=rms(slope8)); out = {k: round(v, 5) for k, v in out.items()}
(ROOT / "config/measured_errors.json").write_text(json.dumps(dict(_from="scripts/measured_errors.py. Do not edit by hand.", _friction_from=note, **out), indent=2) + "\n", encoding="utf-8"); (ROOT / "results/stage7").mkdir(parents=True, exist_ok=True)
rows = [["largest mesh error, drag", m["CD"]], ["largest mesh error, lift", m["CL"]], ["largest high-resolution mesh error, drag", h["CD"]], ["largest high-resolution mesh error, lift", h["CL"]], ["F-8 drag difference, root-mean-square", rms(drag8)], ["F-8 lift slope error, root-mean-square", rms(slope8)], [f"low-against-high drag error, average ({note})", mean], ["low-against-high drag error, oblique minus original", gap]] + [[f"USED: {k}", v] for k, v in out.items()]
with open(ROOT / "results/stage7/error_sources.csv", "w", newline="", encoding="utf-8") as f: csv.writer(f).writerows([["source", "fraction"]] + [[a, round(x, 5)] for a, x in rows])
for a, x in rows: print(f"{a} | {100 * x:.2f}%")
