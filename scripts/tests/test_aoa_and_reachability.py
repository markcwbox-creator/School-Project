"""
Self-test for aoa_model.py and reachability.py on SYNTHETIC data with a known answer.
The numbers below are invented test curves, NOT aircraft data. They check that the code does
what it claims (recovers a known curve, flags extrapolation, refuses to guess, marks unreachable points).

Run:  python scripts/tests/test_aoa_and_reachability.py     (prints a strategy table + makes a figure)
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from aoa_model import build_curve, alpha_for_cl   # noqa: E402
from reachability import evaluate                              # noqa: E402

# ---- invented "truth" (plays the role of SU2) and a deliberately imperfect cheap model (VSPAERO) ----
def truth(al):
    cl = 0.02 + 0.07 * al + 0.0008 * al ** 2          # slightly non-linear lift
    cd = 0.015 + 0.002 * cl + 0.25 * cl ** 2          # polar with zero-lift drag
    cm = 0.01 - 0.012 * al
    return cl, cd, cm

def cheap(al):
    cl = 0.08 * al                                    # wrong slope, no offset, misses curvature
    cd = 0.23 * cl ** 2                               # inviscid: no zero-lift drag
    cm = -0.015 * al
    return cl, cd, cm

def frame(al, fn):
    cl, cd, cm = fn(np.asarray(al, float))
    return pd.DataFrame({"alpha": al, "CL": cl, "CD": cd, "Cm": cm})

VSP_ALPHA = np.arange(-4, 13, 1.0)       # dense, cheap
GRID = np.arange(-4, 12.5, 0.5)
vsp = frame(VSP_ALPHA, cheap)
true_grid = frame(GRID, truth)

failures = []
def check(cond, msg):
    print(("PASS  " if cond else "FAIL  ") + msg)
    if not cond:
        failures.append(msg)

# 1. three SU2 angles, default mode = SU2 data only (no VSPAERO used)
c3 = build_curve(frame([0, 3, 6], truth), vsp, GRID)
inside = c3["status"] == "INTERPOLATED"
check(np.max(np.abs(c3.loc[inside, "CL"] - true_grid.loc[inside, "CL"])) < 0.01,
      "3 SU2 angles: CL inside the SU2 range within 0.01")
check(np.max(np.abs(c3.loc[inside, "CD"] - true_grid.loc[inside, "CD"])) < 0.0005,
      "3 SU2 angles: CD inside range within 5 drag counts")
check(set(c3["CL_source"]) == {"SU2"} and set(c3["CD_source"]) == {"SU2"}, "3 angles -> SU2-only mode")
check(c3.loc[(c3["alpha"] < 0) | (c3["alpha"] > 6), ["CL", "CD", "Cm"]].isna().all().all(),
      "NO extrapolation: every value outside 0-6 deg is empty")
check(set(c3["status"]) == {"INTERPOLATED", "OUT_OF_RANGE"}, "only two labels exist: INTERPOLATED / OUT_OF_RANGE")
s3 = frame([0, 3, 6], truth)
check(np.allclose(c3.set_index("alpha").loc[[0.0, 3.0, 6.0], "CL"].to_numpy(), s3["CL"]), "curve passes exactly through the SU2 points")

# 2. two SU2 angles + VSPAERO: multi-fidelity mode, polar curvature borrowed from VSPAERO
c2 = build_curve(frame([0, 6], truth), vsp, GRID)
check(set(c2["CL_source"]) == {"MF"} and set(c2["CD_source"]) == {"MF"} and c2["CD"].notna().any(),
      "2 SU2 angles: multi-fidelity mode with VSPAERO curvature")

# 3. transonic: no VSPAERO -> must have 3 SU2 angles
ct = build_curve(frame([0, 3, 6], truth), None, GRID)
check(set(ct["CL_source"]) == {"SU2"} and set(ct["CD_source"]) == {"SU2"}, "transonic, 3 SU2 angles: SU2-only works")
try:
    build_curve(frame([0, 6], truth), None, GRID); refused = False
except ValueError:
    refused = True
check(refused, "transonic with only 2 SU2 angles is refused (no data to borrow)")

# 4. alpha_for_cl
a = alpha_for_cl(c3, 0.25)
check(abs(truth(a)[0] - 0.25) < 0.005, "alpha_for_cl finds the angle for CL = 0.25")
check(np.isnan(alpha_for_cl(c3, 5.0)), "alpha_for_cl returns NaN for an impossible CL")

# 5. reachability with an invented engine deck
aero = c3.assign(config="TEST", mach=0.8, alt_m=6000, sweep=30)
deck = pd.DataFrame([(m, h, t) for m in (0.4, 1.6) for h in (0, 20000) for t in (40000.0,)],
                    columns=["mach", "alt_m", "thrust_max_dry_N"])
ok = evaluate(aero, deck, weight_N=100000, sref_m2=40)
check(ok["status"].iloc[0] == "REACHABLE", "light aircraft, strong engine -> REACHABLE")
weak = evaluate(aero, deck.assign(thrust_max_dry_N=500.0), weight_N=100000, sref_m2=40)
check(weak["status"].iloc[0] == "UNREACHABLE_DRY" and weak["margin_N"].iloc[0] < 0, "weak engine -> UNREACHABLE_DRY, negative margin")
heavy = evaluate(aero, deck, weight_N=5e6, sref_m2=40)
check(heavy["status"].iloc[0] == "NO_TRIM", "CL beyond the trusted curve -> NO_TRIM")

# ---- strategy comparison (inside the SU2 band only; nothing outside is ever used) ----
print("\nStrategy comparison on the SYNTHETIC curve (illustration only - real gate G5 decides):")
print("(CD error in drag counts, 1 count = 0.0001, at the lift the curve gives)")
print(f"{'SU2 angles':>14} {'runs':>4} {'mode':>5} {'max CL err':>11} {'max CD err':>11}")
for angles, mode in (([0, 6], "mf"), ([0, 3, 6], "su2"), ([0, 3, 6], "mf"), ([1, 3, 5], "su2"), ([0, 4, 8], "su2")):
    c = build_curve(frame(angles, truth), vsp, GRID, mode=mode)
    ins = c["status"] == "INTERPOLATED"
    d_cl = np.abs(c["CL"] - true_grid["CL"])
    cd_true_at_cl = 0.015 + 0.002 * c["CL"] + 0.25 * c["CL"] ** 2      # truth polar at the same CL
    d_cd = 1e4 * np.abs(c["CD"] - cd_true_at_cl)
    print(f"{str(angles):>14} {len(angles):>4} {mode:>5} {d_cl[ins].max():>11.4f} {d_cd[ins].max():>11.1f}")

# ---- figure for the docs ----
try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.2))
    ax[0].plot(GRID, true_grid["CL"], "k-", lw=1, label="'true' curve (synthetic)")
    ax[0].plot(VSP_ALPHA, vsp["CL"], "o", ms=3, color="tab:gray", label="VSPAERO: many cheap angles")
    s = c3[c3["status"] == "INTERPOLATED"]
    ax[0].plot(s["alpha"], s["CL"], "-", color="tab:blue", lw=3, label="curve used (inside SU2 band only)")
    s3 = frame([0, 3, 6], truth)
    ax[0].plot(s3["alpha"], s3["CL"], "s", color="tab:red", ms=8, label="SU2: 3 expensive angles")
    ax[0].axvspan(GRID.min(), 0, color="tab:red", alpha=0.08, label="outside band: left empty")
    ax[0].axvspan(6, GRID.max(), color="tab:red", alpha=0.08)
    ax[0].set_xlabel("angle of attack (deg)"); ax[0].set_ylabel("CL"); ax[0].legend(fontsize=7); ax[0].grid(alpha=0.3)
    ax[1].plot(true_grid["CL"], true_grid["CD"], "k-", lw=1, label="'true' polar")
    ax[1].plot(vsp["CL"], vsp["CD"], "o", ms=3, color="tab:gray", label="VSPAERO (no zero-lift drag)")
    ax[1].plot(c3["CL"], c3["CD"], "-", color="tab:blue", lw=3, label="polar used (SU2 band only)")
    ax[1].plot(s3["CL"], s3["CD"], "s", color="tab:red", ms=8, label="SU2 points")
    ax[1].set_xlabel("CL"); ax[1].set_ylabel("CD"); ax[1].legend(fontsize=7); ax[1].grid(alpha=0.3)
    fig.suptitle("Narrow band: 3 SU2 angles, no extrapolation (synthetic test data)")
    fig.tight_layout()
    out = ROOT / "docs" / "figures" / "aoa_method_demo.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=130)
    print(f"\nfigure: {out}")
except ImportError:
    pass

print(f"\n{len(failures)} failure(s)")
sys.exit(1 if failures else 0)
