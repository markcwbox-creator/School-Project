"""Checks scripts/uncertainty.py (NIST one-at-a-time method) on made-up flights whose answer can be worked out by hand.

Made-up fuel model, straight lines: fuel = base x (1 + 0.8 fuel-flow error + 0.5 weight error + 0.6 drag error - 0.2 lift error),
base 2000 kg for the original, 1960 kg for the oblique, so the difference is -2.0%.
By hand: shared errors change both aircraft by the same fraction, so they cancel in the difference (share 0).
Each aircraft's own drag error (3%) moves the difference by about 100 x 0.98 x 0.6 x 0.03 = 1.764 points, own lift (1%) by 0.196.
u_c = sqrt(2 x 1.764^2 + 2 x 0.196^2) = 2.510, U = 2 u_c = 5.021.
Run:  python -X utf8 scripts/tests/test_uncertainty_nist.py
"""
import csv, json, math, subprocess, sys, tempfile
from pathlib import Path

u = dict(fuel_flow_shared=.03, mass_shared=.02, lift_shared=.01, drag_shared=.04, lift_own=.01, drag_own=.03)
INPUTS = [("fuel_flow_shared", ("Baseline", "Oblique")), ("mass_shared", ("Baseline", "Oblique")), ("lift_shared", ("Baseline", "Oblique")), ("drag_shared", ("Baseline", "Oblique")),
          ("lift_own", ("Baseline",)), ("drag_own", ("Baseline",)), ("lift_own", ("Oblique",)), ("drag_own", ("Oblique",))]

def flight(craft, name=None, sign=0, flag="OK"):
    x = {k: 1.0 for k in ("fuel_flow", "mass", "lift", "drag")}
    if name: x[name.rsplit("_", 1)[0]] += sign * u[name]
    fuel = (2000 if craft == "Baseline" else 1960) * (1 + .8 * (x["fuel_flow"] - 1) + .5 * (x["mass"] - 1) + .6 * (x["drag"] - 1) - .2 * (x["lift"] - 1))
    return {f"{craft}_flag": flag, f"{craft}_fuel_kg": fuel, f"{craft}_top_mach": 1.4, f"{craft}_minutes": 68}

def make(folder, broken=False):
    normal = {**flight("Baseline"), **flight("Oblique")}; rows = [dict(input="none", aircraft_moved="none", sign=0, standard_deviation=0, errors_used="measured", **normal)]
    for name, crafts in INPUTS:
        for sign in (1, -1):
            row = dict(normal)
            for c in crafts: row.update(flight(c, name, sign, "SPEED_LIMITED" if broken and name == "drag_own" and sign == 1 else "OK"))
            rows.append(dict(input=name, aircraft_moved="+".join(crafts), sign=sign, standard_deviation=u[name], errors_used="measured", **row))
    with open(folder / "sensitivity.csv", "w", newline="", encoding="utf-8") as f: w = csv.DictWriter(f, list(rows[0])); w.writeheader(); w.writerows(rows)
    subprocess.run([sys.executable, "scripts/uncertainty.py", str(folder)], check=True, capture_output=True)
    return json.loads((folder / "conclusion.json").read_text(encoding="utf-8"))

ok = True
with tempfile.TemporaryDirectory() as t:
    a, b = Path(t, "a"), Path(t, "b"); a.mkdir(); b.mkdir(); good, bad = make(a), make(b, broken=True)
    want = math.sqrt(2 * (100 * 0.98 * 0.6 * 0.03) ** 2 + 2 * (100 * 0.98 * 0.2 * 0.01) ** 2)
    for label, passed in [("17 cases read", good["cases_flown"] == 17), ("difference -2.0%", abs(good["difference_pct"] + 2.0) < 1e-6),
                          (f"u_c {good['combined_standard_uncertainty_pct']} = {want:.3f} by hand (0.5%)", abs(good["combined_standard_uncertainty_pct"] / want - 1) < 0.005),
                          ("U = 2 u_c", abs(good["expanded_uncertainty_pct_k2"] - 2 * good["combined_standard_uncertainty_pct"]) < 0.002),
                          ("interval includes 0, so NO CLEAR DIFFERENCE", good["conclusion"] == "NO CLEAR DIFFERENCE"),
                          ("a failed flight gives NO CONCLUSION", bad["conclusion"].startswith("NO CONCLUSION"))]:
        print("PASS" if passed else "FAIL", label); ok &= passed
print("NIST UNCERTAINTY:", "PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
