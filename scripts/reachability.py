"""
reachability.py - procedure step H1b. For every configuration and flight condition: can it hold
steady flight on MAXIMUM DRY THRUST (no afterburner - CONFIRMED rule)? Never forced: if not, the
point is marked UNREACHABLE_DRY with its thrust shortfall.

FEEDS FROM: results/aero_database.csv  (from aoa_model.build_curve, one curve per config/Mach/alt/sweep;
                                         columns: config, mach, alt_m, sweep, alpha, CL, CD, status)
            engine/engine_deck.csv       (columns: mach, alt_m, thrust_max_dry_N)   <- Q7, not built yet
            weight_N, S_ref_m2           (from study.json; OPEN until Park & Carter numbers are in)
FEEDS INTO: results/reachability.csv -> mission step H4/H5, envelope chart I4a

Status per point:
  REACHABLE        thrust required <= max dry thrust
  UNREACHABLE_DRY  thrust required >  max dry thrust (shortfall recorded)
  NO_TRIM          required CL is outside the trustworthy part of the lift curve (would need
                   extrapolation beyond the allowed margin - see aoa_model.MARGIN_DEG)
  NO_DATA          no aero curve or no engine data for this point
For the oblique wing the best (lowest thrust) sweep is chosen; all sweeps are kept in the output.

Usage: python scripts/reachability.py AERO_DB.csv ENGINE_DECK.csv --weight-N W --sref S [--out FILE]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from aoa_model import alpha_for_cl   # noqa: E402
from isa import isa                   # noqa: E402

GAMMA = 1.4


def max_dry_thrust(deck: pd.DataFrame, mach: float, alt_m: float) -> float:
    """Bilinear interpolation in the engine deck; NaN outside it (no extrapolation of engine data)."""
    d = deck.pivot_table(index="mach", columns="alt_m", values="thrust_max_dry_N")
    m, h = d.index.to_numpy(float), d.columns.to_numpy(float)
    if not (m.min() <= mach <= m.max() and h.min() <= alt_m <= h.max()):
        return np.nan
    col = np.array([np.interp(mach, m, d[c].to_numpy(float)) for c in d.columns])
    return float(np.interp(alt_m, h, col))


def evaluate(aero: pd.DataFrame, deck: pd.DataFrame, weight_N: float, sref_m2: float,
             extra_thrust_N: float = 0.0) -> pd.DataFrame:
    """extra_thrust_N: optional climb/acceleration term (W sin(gamma) + W/g dV/dt); 0 = steady level flight."""
    rows = []
    for (cfg, mach, alt, sweep), curve in aero.groupby(["config", "mach", "alt_m", "sweep"], dropna=False):
        T, p, rho, a, mu = isa(float(alt))
        q = 0.5 * GAMMA * p * mach ** 2                    # dynamic pressure from Mach and pressure
        cl_req = weight_N / (q * sref_m2)
        usable = curve[curve["status"].isin(["INTERPOLATED", "EXTRAPOLATED"])]
        alpha = alpha_for_cl(usable, cl_req)
        t_max = max_dry_thrust(deck, float(mach), float(alt))
        row = dict(config=cfg, mach=mach, alt_m=alt, sweep=sweep, q_Pa=q, CL_required=cl_req,
                   alpha_required=alpha, CD=np.nan, T_required_N=np.nan, T_max_dry_N=t_max,
                   margin_N=np.nan, margin_pct=np.nan)
        if usable.empty or np.isnan(t_max):
            row["status"] = "NO_DATA"
        elif np.isnan(alpha):
            row["status"] = "NO_TRIM"
        else:
            cd = float(np.interp(alpha, usable["alpha"], usable["CD"]))
            t_req = q * sref_m2 * cd + extra_thrust_N
            row.update(CD=cd, T_required_N=t_req, margin_N=t_max - t_req,
                       margin_pct=100.0 * (t_max - t_req) / t_max,
                       status="REACHABLE" if t_req <= t_max else "UNREACHABLE_DRY")
        rows.append(row)
    res = pd.DataFrame(rows)
    # best sweep per (config, mach, alt): lowest thrust among points that have a thrust number
    res["best_sweep"] = False
    has_t = res.dropna(subset=["T_required_N"])
    if not has_t.empty:
        idx = has_t.groupby(["config", "mach", "alt_m"])["T_required_N"].idxmin()
        res.loc[idx, "best_sweep"] = True
    return res


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("aero_db"); ap.add_argument("engine_deck")
    ap.add_argument("--weight-N", type=float, required=True)
    ap.add_argument("--sref", type=float, required=True)
    ap.add_argument("--out", default="results/reachability.csv")
    args = ap.parse_args()
    res = evaluate(pd.read_csv(args.aero_db), pd.read_csv(args.engine_deck), args.weight_N, args.sref)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    res.to_csv(args.out, index=False)
    print(res[res["best_sweep"] | res["T_required_N"].isna()].to_string(index=False))


if __name__ == "__main__":
    main()
