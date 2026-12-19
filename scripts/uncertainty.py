"""Stage 7: joins the random flights and applies the study's conclusion rule.  Usage: python scripts/uncertainty.py <mission folder>

Difference = oblique fuel minus original fuel, as a percentage of original fuel. Negative = the oblique wing saves fuel.
Pairs where either aircraft did not fly normally are counted and reported. If more than 5% are like that, no conclusion is given.
"""
import csv, json, sys
from pathlib import Path
import numpy as np

folder = Path(sys.argv[1]); rows = [r for f in sorted(folder.glob("monte_carlo_part*.csv")) for r in csv.DictReader(open(f, encoding="utf-8"))]
ids = [r["sample"] for r in rows]; assert rows and len(ids) == len(set(ids)), "no samples, or the same sample twice"
good = [r for r in rows if r["Baseline_flag"] == r["Oblique_flag"] == "OK"]; b, o = (np.array([float(r[f"{k}_fuel_kg"]) for r in good]) for k in ("Baseline", "Oblique"))
d = 100 * (o / b - 1); lo, hi = np.percentile(d, [2.5, 97.5]); bad = 1 - len(good) / len(rows)
slower = sum(float(r["Oblique_top_mach"]) != float(r["Baseline_top_mach"]) for r in good)
verdict = ("NO CONCLUSION: too many flights did not fly normally" if bad > 0.05 else "SAVES FUEL" if hi < 0 else "BURNS MORE FUEL" if lo > 0 else "NO CLEAR DIFFERENCE")
if slower > 0.05 * len(good) and not verdict.startswith("NO CONCL"): verdict += ". NOT A LIKE-FOR-LIKE COMPARISON: the two aircraft cruised at different speeds in more than 5% of the pairs, so the goal is not met"
if not all(r.get("errors_used") == "measured" for r in rows): verdict = "NO CONCLUSION: placeholder errors were used. Test only. It would read: " + verdict
out = dict(folder=str(folder), pairs_flown=len(rows), pairs_not_normal=len(rows) - len(good), pairs_with_different_cruise_speed=slower, baseline_fuel_kg_mean=round(float(b.mean()), 2), oblique_fuel_kg_mean=round(float(o.mean()), 2),
           difference_pct_mean=round(float(d.mean()), 3), difference_pct_sd=round(float(d.std(ddof=1)), 3), interval_95_pct=[round(float(lo), 3), round(float(hi), 3)], conclusion=verdict)
(folder / "conclusion.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8"); print(json.dumps(out, indent=2))
