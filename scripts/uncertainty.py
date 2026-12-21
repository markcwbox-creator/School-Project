"""Stage 7: combines the one-at-a-time flights into the uncertainty of the fuel difference, and applies the conclusion rule.
Usage: python scripts/uncertainty.py <mission folder>        (reads sensitivity.csv written by fly.py --sensitivity)

Method: NIST Technical Note 1297 (Taylor & Kuyatt, 1994).
  - Each input error i is moved by +1 and -1 standard deviation u_i. Its share of the result is (y+ - y-) / 2, which is the
    sensitivity coefficient times u_i (Appendix A, Eq. A-3, estimated by a central difference).
  - The shares are combined by root-sum-of-squares into u_c (section 5.1). Shared errors move both aircraft together, so their
    correlation is already inside their share; the own errors of the two aircraft are independent.
  - Expanded uncertainty U = 2 u_c, about 95% (section 6.5, k = 2).
  - The linear approximation must be adequate (section 5.4): the rise (y+ - y0) and the fall (y0 - y-) of every input are reported.
Difference y = oblique fuel minus original fuel, as a percentage of original fuel. Negative = the oblique wing saves fuel.
"""
import csv, json, math, sys
from pathlib import Path

folder = Path(sys.argv[1]); rows = list(csv.DictReader(open(folder / "sensitivity.csv", encoding="utf-8")))
y = lambda r: 100 * (float(r["Oblique_fuel_kg"]) / float(r["Baseline_fuel_kg"]) - 1)
failed = [f"{r['input']} {r['aircraft_moved']} {int(r['sign']):+d}" for r in rows if not r["Baseline_flag"] == r["Oblique_flag"] == "OK"]
normal = [r for r in rows if r["input"] == "none"]; assert len(normal) == 1, "the normal pair must be flown exactly once"
out = dict(folder=str(folder), method="NIST Technical Note 1297: one input at a time, +/-1 standard deviation, root-sum-of-squares, k = 2", cases_flown=len(rows), cases_not_normal=failed)
if failed:
    out["conclusion"] = "NO CONCLUSION: some flights did not fly normally (see cases_not_normal)"
else:
    y0 = y(normal[0]); shares = []
    for (name, moved) in dict.fromkeys((r["input"], r["aircraft_moved"]) for r in rows if r["input"] != "none"):
        up, = [y(r) for r in rows if (r["input"], r["aircraft_moved"], r["sign"]) == (name, moved, "1")]
        down, = [y(r) for r in rows if (r["input"], r["aircraft_moved"], r["sign"]) == (name, moved, "-1")]
        shares.append(dict(input=name, aircraft_moved=moved, share_pct=round((up - down) / 2, 4), rise_pct=round(up - y0, 4), fall_pct=round(y0 - down, 4)))
    uc = math.sqrt(sum(s["share_pct"] ** 2 for s in shares)); U = 2 * uc; lo, hi = y0 - U, y0 + U
    verdict = "SAVES FUEL" if hi < 0 else "BURNS MORE FUEL" if lo > 0 else "NO CLEAR DIFFERENCE"
    if float(normal[0]["Oblique_top_mach"]) != float(normal[0]["Baseline_top_mach"]): verdict += ". NOT A LIKE-FOR-LIKE COMPARISON: the two aircraft cruised at different speeds"
    jumped = [f"{r['input']} {r['aircraft_moved']} {int(r['sign']):+d}" for r in rows if r["input"] != "none" and (r["Baseline_top_mach"], r["Oblique_top_mach"]) != (normal[0]["Baseline_top_mach"], normal[0]["Oblique_top_mach"])]
    out["cases_with_a_different_cruise_speed"] = jumped                  # the straight-line assumption (NIST TN 1297, section 5.4) does not hold for these: report them
    if jumped: verdict += f". STRAIGHT-LINE CHECK FAILED: in {len(jumped)} cases a nudged input changed the cruise speed, so the interval is less reliable"
    with open(folder / "uncertainty_shares.csv", "w", newline="", encoding="utf-8") as f: w = csv.DictWriter(f, list(shares[0])); w.writeheader(); w.writerows(shares)
    out.update(baseline_fuel_kg=round(float(normal[0]["Baseline_fuel_kg"]), 2), oblique_fuel_kg=round(float(normal[0]["Oblique_fuel_kg"]), 2), difference_pct=round(y0, 3),
               combined_standard_uncertainty_pct=round(uc, 3), expanded_uncertainty_pct_k2=round(U, 3), interval_95_pct=[round(lo, 3), round(hi, 3)], conclusion=verdict)
if not all(r.get("errors_used") == "measured" for r in rows): out["conclusion"] = "NO CONCLUSION: placeholder errors were used. Test only. It would read: " + out["conclusion"]
(folder / "conclusion.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8"); print(json.dumps(out, indent=2))
