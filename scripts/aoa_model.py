"""
aoa_model.py - turns a FEW expensive SU2 angles of attack into a FULL lift/drag/moment curve,
using many CHEAP VSPAERO angles for the shape (multi-fidelity correction).

WHY: SU2 costs ~1 h per angle; VSPAERO costs seconds. Run VSPAERO at many angles (e.g. -4..12 deg),
SU2 at only 2-3 angles, and let SU2 correct VSPAERO's level and slope. Every output row says where
it came from and whether it is an extrapolation, so nothing is silently invented.

FEEDS FROM: results/T1/*.polar (VSPAERO, dense alpha), results/T2*/forces (SU2, sparse alpha)
FEEDS INTO: results/aero_database.csv (one curve per config x Mach x sweep) -> reachability.py,
            mission integrator, JSBSim tables

Method per flight condition (config, Mach, sweep):
  Lift CL(alpha) and moment Cm(alpha):
     MF  : CL_su2 ~= a * CL_vsp + b    (fit a, b at the SU2 angles; needs >= 2 SU2 angles)
           with 1 SU2 angle only the offset b is fitted (a = 1).
     FIT : no VSPAERO data (transonic Mach 0.95-1.1): least-squares straight line.
     Both then add the small leftover misfit back, so the curve passes exactly through every SU2 point.
  Drag CD(CL): quadratic polar CD = c0 + c1*CL + c2*CL^2
     MF  : c2 (curvature = induced/wave drag growth) taken from VSPAERO when SU2 has < 3 points,
           c0, c1 fitted to SU2.  With >= 3 SU2 points all three come from SU2.
     FIT : SU2 only, needs >= 3 points (2 points -> c2 cannot be found -> flagged NO_POLAR).
  Extrapolation: allowed at most MARGIN_DEG beyond the outermost SU2 angle. Further out -> NaN and
     flagged OUT_OF_RANGE (inviscid tools cannot predict stall, so we refuse to guess).
  Uncertainty: leave-one-out error at the SU2 points (if >= 3), grown linearly with distance outside
     the SU2 range (doubling at MARGIN_DEG). Feeds the Monte Carlo step.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

MARGIN_DEG = 2.0   # PROPOSED max extrapolation beyond SU2 data; final value set by gate G5


def _linfit(x, y):
    """least-squares y = a x + b; returns (a, b)."""
    A = np.vstack([x, np.ones_like(x)]).T
    a, b = np.linalg.lstsq(A, y, rcond=None)[0]
    return float(a), float(b)


def correct_curve(alpha_hi, y_hi, alpha_lo=None, y_lo=None):
    """Return a function alpha -> y that passes exactly through the SU2 points.
    Step 1: global correction (a*VSPAERO + b, or a straight line if no VSPAERO).
    Step 2: the leftover misfit at each SU2 point is interpolated linearly between SU2 angles and
            held constant beyond the outermost ones, so SU2 data are reproduced exactly.
    Also returns the source tag 'MF' or 'FIT'."""
    base, tag = _base_curve(alpha_hi, y_hi, alpha_lo, y_lo)
    a_hi = np.asarray(alpha_hi, float)
    order = np.argsort(a_hi)
    a_hi = a_hi[order]
    resid = (np.asarray(y_hi, float) - base(np.asarray(alpha_hi, float)))[order]
    return (lambda al: base(al) + np.interp(np.asarray(al, float), a_hi, resid)), tag


def _base_curve(alpha_hi, y_hi, alpha_lo=None, y_lo=None):
    """Global part of the correction: a*VSPAERO + b, or a least-squares straight line."""
    alpha_hi, y_hi = np.asarray(alpha_hi, float), np.asarray(y_hi, float)
    if alpha_lo is not None and len(alpha_lo) >= 2:
        alpha_lo, y_lo = np.asarray(alpha_lo, float), np.asarray(y_lo, float)
        lo_at_hi = np.interp(alpha_hi, alpha_lo, y_lo)
        if len(alpha_hi) >= 2 and np.ptp(lo_at_hi) > 1e-12:
            a, b = _linfit(lo_at_hi, y_hi)
        else:
            a, b = 1.0, float(np.mean(y_hi - lo_at_hi))

        def f(al):
            al = np.asarray(al, float)
            # beyond the VSPAERO range: continue VSPAERO's end slope
            lo = np.interp(al, alpha_lo, y_lo)
            s_lo = (y_lo[1] - y_lo[0]) / (alpha_lo[1] - alpha_lo[0])
            s_hi = (y_lo[-1] - y_lo[-2]) / (alpha_lo[-1] - alpha_lo[-2])
            lo = np.where(al < alpha_lo[0], y_lo[0] + s_lo * (al - alpha_lo[0]), lo)
            lo = np.where(al > alpha_lo[-1], y_lo[-1] + s_hi * (al - alpha_lo[-1]), lo)
            return a * lo + b
        return f, "MF"
    if len(alpha_hi) < 2:
        raise ValueError("need >= 2 SU2 angles when there is no VSPAERO curve")
    a, b = _linfit(alpha_hi, y_hi)
    return (lambda al: a * np.asarray(al, float) + b), "FIT"


def fit_polar(cl_hi, cd_hi, cl_lo=None, cd_lo=None):
    """Quadratic polar coefficients (c0, c1, c2) and source tag, or (None, 'NO_POLAR')."""
    cl_hi, cd_hi = np.asarray(cl_hi, float), np.asarray(cd_hi, float)
    if len(cl_hi) >= 3:
        c2, c1, c0 = np.polyfit(cl_hi, cd_hi, 2)
        return (c0, c1, c2), "SU2"
    if cl_lo is not None and len(cl_lo) >= 3:
        c2 = np.polyfit(np.asarray(cl_lo, float), np.asarray(cd_lo, float), 2)[0]   # curvature from VSPAERO
        resid = cd_hi - c2 * cl_hi ** 2
        if len(cl_hi) >= 2:
            c1, c0 = _linfit(cl_hi, resid)
        else:
            c1, c0 = 0.0, float(resid[0])
        return (c0, c1, c2), "MF"
    return None, "NO_POLAR"


def loo_error(alpha_hi, y_hi, alpha_lo=None, y_lo=None):
    """Leave-one-out RMS error of the correction at the SU2 points (needs >= 3 SU2 points)."""
    if len(alpha_hi) < 3:
        return np.nan
    errs = []
    for i in range(len(alpha_hi)):
        keep = np.arange(len(alpha_hi)) != i
        f, _ = correct_curve(np.asarray(alpha_hi)[keep], np.asarray(y_hi)[keep], alpha_lo, y_lo)
        errs.append(float(f(alpha_hi[i]) - y_hi[i]))
    return float(np.sqrt(np.mean(np.square(errs))))


def build_curve(su2: pd.DataFrame, vsp: pd.DataFrame | None, alpha_grid, margin=MARGIN_DEG):
    """su2 / vsp: DataFrames with columns alpha, CL, CD, Cm for ONE flight condition.
    Returns a DataFrame on alpha_grid with values, source tags, extrapolation flags, 1-sigma errors."""
    su2 = su2.sort_values("alpha")
    a_hi = su2["alpha"].to_numpy()
    lo = None if vsp is None or vsp.empty else vsp.sort_values("alpha")
    a_lo = None if lo is None else lo["alpha"].to_numpy()

    out = pd.DataFrame({"alpha": np.asarray(alpha_grid, float)})
    for col in ("CL", "Cm"):
        f, tag = correct_curve(a_hi, su2[col].to_numpy(), a_lo, None if lo is None else lo[col].to_numpy())
        out[col] = f(out["alpha"])
        out[f"{col}_source"] = tag
        out[f"{col}_loo"] = loo_error(a_hi, su2[col].to_numpy(), a_lo, None if lo is None else lo[col].to_numpy())

    coeffs, ptag = fit_polar(su2["CL"].to_numpy(), su2["CD"].to_numpy(),
                             None if lo is None else lo["CL"].to_numpy(),
                             None if lo is None else lo["CD"].to_numpy())
    out["CD_source"] = ptag
    out["CD"] = np.nan if coeffs is None else coeffs[0] + coeffs[1] * out["CL"] + coeffs[2] * out["CL"] ** 2

    dist = np.maximum(0.0, np.maximum(a_hi.min() - out["alpha"], out["alpha"] - a_hi.max()))
    out["extrapolated_deg"] = dist
    out["status"] = np.where(dist == 0, "INTERPOLATED", np.where(dist <= margin, "EXTRAPOLATED", "OUT_OF_RANGE"))
    grow = 1.0 + dist / margin          # error band doubles at the margin
    out["CL_sigma"] = out["CL_loo"].fillna(0.0) * grow
    bad = out["status"] == "OUT_OF_RANGE"
    out.loc[bad, ["CL", "CD", "Cm"]] = np.nan
    return out


def alpha_for_cl(curve: pd.DataFrame, cl_target: float):
    """Angle of attack giving cl_target (linear interpolation on the curve), or NaN if not inside it."""
    c = curve.dropna(subset=["CL"]).sort_values("alpha")
    if c.empty or not (c["CL"].min() <= cl_target <= c["CL"].max()):
        return np.nan
    return float(np.interp(cl_target, c["CL"], c["alpha"]))
