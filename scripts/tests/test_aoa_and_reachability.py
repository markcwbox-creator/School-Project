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
from aoa_model import build_curve, alpha_for_cl, MARGIN_DEG   # noqa: E402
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

# 1. three SU2 angles + VSPAERO
c3 = build_curve(frame([0, 3, 6], truth), vsp, GRID)
inside = c3["status"] == "INTERPOLATED"
check(np.max(np.abs(c3.loc[inside, "CL"] - true_grid.loc[inside, "CL"])) < 0.01,
      "3 SU2 angles + VSPAERO: CL inside the SU2 range within 0.01")
check(np.max(np.abs(c3.loc[inside, "CD"] - true_grid.loc[inside, "CD"])) < 0.0005,
      "3 SU2 angles + VSPAERO: CD inside range within 5 drag counts")
check(set(c3["CL_source"]) == {"MF"} and set(c3["CD_source"]) == {"SU2"}, "source tags MF / SU2")
check(c3.loc[c3["alpha"] > 6 + MARGIN_DEG, "CL"].isna().all(), "beyond the margin -> NaN (refuses to guess)")
check((c3.loc[(c3["alpha"] > 6) & (c3["alpha"] <= 6 + MARGIN_DEG), "status"] == "EXTRAPOLATED").all(), "just past the SU2 range flagged EXTRAPOLATED")

# 2. two SU2 angles + VSPAERO: polar curvature borrowed from VSPAERO
c2 = build_curve(frame([0, 6], truth), vsp, GRID)
check(set(c2["CD_source"]) == {"MF"} and c2["CD"].notna().any(), "2 SU2 angles: polar built with VSPAERO curvature")

# 3. transonic: no VSPAERO
ct = build_curve(frame([0, 3, 6], truth), None, GRID)
check(set(ct["CL_source"]) == {"FIT"} and set(ct["CD_source"]) == {"SU2"}, "transonic 3 SU2 angles: FIT + SU2 polar")
cn = build_curve(frame([0, 6], truth), None, GRID)
check(set(cn["CD_source"]) == {"NO_POLAR"} and cn["CD"].isna().all(), "transonic 2 SU2 angles: NO_POLAR, CD left empty")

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

# ---- strategy comparison: which SU2 angle sets work best on this synthetic case ----
print("\nStrategy comparison on the SYNTHETIC curve (illustration only - real gate G5 decides):")
print("(CD errors in drag counts, 1 count = 0.0001; 'extrap' = MARGIN_DEG past the highest SU2 angle)")
print(f"{'SU2 angles':>14} {'runs':>4} {'CL err in range':>16} {'CL err extrap':>14} {'CD err in range':>16} {'CD err extrap':>14}")
for angles in ([0, 6], [0, 3, 6], [-2, 3, 8], [0, 4, 8], [-1, 2, 5, 8]):
    c = build_curve(frame(angles, truth), vsp, GRID)
    ins = c["status"] == "INTERPOLATED"
    ex = c["alpha"] == max(angles) + MARGIN_DEG
    d_cl = np.abs(c["CL"] - true_grid["CL"]); d_cd = 1e4 * np.abs(c["CD"] - true_grid["CD"])
    print(f"{str(angles):>14} {len(angles):>4} {d_cl[ins].max():>16.4f} {d_cl[ex].max():>14.4f} "
          f"{d_cd[ins].max():>16.1f} {d_cd[ex].max():>14.1f}")

# ---- figure for the docs ----
try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.2))
    ax[0].plot(GRID, true_grid["CL"], "k-", lw=1, label="'true' curve (synthetic)")
    ax[0].plot(VSP_ALPHA, vsp["CL"], "o", ms=3, color="tab:gray", label="VSPAERO: many cheap angles")
    for st, sty in (("INTERPOLATED", "-"), ("EXTRAPOLATED", "--")):
        s = c3[c3["status"] == st]
        ax[0].plot(s["alpha"], s["CL"], sty, color="tab:blue", lw=2, label=f"corrected curve ({st.lower()})")
    s3 = frame([0, 3, 6], truth)
    ax[0].plot(s3["alpha"], s3["CL"], "s", color="tab:red", ms=8, label="SU2: 3 expensive angles")
    ax[0].axvspan(6 + MARGIN_DEG, GRID.max(), color="tab:red", alpha=0.08, label="out of range: left empty")
    ax[0].set_xlabel("angle of attack (deg)"); ax[0].set_ylabel("CL"); ax[0].legend(fontsize=7); ax[0].grid(alpha=0.3)
    ax[1].plot(true_grid["CL"], true_grid["CD"], "k-", lw=1, label="'true' polar")
    ax[1].plot(vsp["CL"], vsp["CD"], "o", ms=3, color="tab:gray", label="VSPAERO (no zero-lift drag)")
    ax[1].plot(c3["CL"], c3["CD"], "-", color="tab:blue", lw=2, label="corrected polar")
    ax[1].plot(s3["CL"], s3["CD"], "s", color="tab:red", ms=8, label="SU2 points")
    ax[1].set_xlabel("CL"); ax[1].set_ylabel("CD"); ax[1].legend(fontsize=7); ax[1].grid(alpha=0.3)
    fig.suptitle("Few SU2 angles + many VSPAERO angles -> full curve (synthetic test data)")
    fig.tight_layout()
    out = ROOT / "docs" / "figures" / "aoa_method_demo.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=130)
    print(f"\nfigure: {out}")
except ImportError:
    pass

print(f"\n{len(failures)} failure(s)")
sys.exit(1 if failures else 0)
