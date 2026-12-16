"""
aoa_model.py - builds lift / drag / moment curves from a FEW SU2 angles of attack, INSIDE a narrow
band only. NO EXTRAPOLATION: outside the SU2 angles the curve is left empty (decided 15 Dec 2026).

WHY: SU2 costs ~1 h per angle. In steady flight the aircraft only needs a narrow band of angles
(set by weight, speed, altitude), so SU2 runs 2-3 angles that bracket that band and nothing else.

FEEDS FROM: results/T2*/forces (SU2 angles), optionally results/T1/*.polar (VSPAERO, many angles)
FEEDS INTO: results/aero_database.csv -> reachability.py, mission integrator, JSBSim / SUAVE tables

Two modes (chosen automatically, override with mode=):
  "su2" (default when >= 3 SU2 angles) - SU2 data only. Textbook forms:
        CL(alpha) and Cm(alpha): straight line (linear-lift region), passing exactly through each
        SU2 point; CD(CL): quadratic drag polar CD = c0 + c1*CL + c2*CL^2 fitted to the SU2 points.
        VSPAERO is used ONLY to decide where the SU2 angles go.
  "mf"  (used when only 2 SU2 angles) - multi-fidelity: CL_su2 ~= a*CL_vspaero + b (+ the small
        leftover so SU2 points are reproduced exactly); the polar curvature c2 is borrowed from
        VSPAERO because 2 points cannot determine it. This is the autoregressive form
        y_high = rho*y_low + delta of Kennedy & O'Hagan (2000), with a constant rho and a simple delta;
        the same idea (fusing cheap VLM samples with a few SU2 Euler samples into look-up aero tables)
        is used by Zhang et al. (2018, Aerospace 5:47, Sec. 5.2) and, with SU2 correcting SUAVE's
        low-fidelity drag, by Karpuk, Liu & Elham (2020, Aerospace 7:87, Sec. 4).
Every row is tagged INTERPOLATED (between/at SU2 angles) or OUT_OF_RANGE (left empty).
Uncertainty: leave-one-out error at the SU2 points when >= 3 exist (feeds the Monte Carlo step).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

MARGIN_DEG = 0.0   # CONFIRMED 15 Dec 2026: no extrapolation beyond the SU2 angles


def _linfit(x, y):
    """least-squares y = a x + b; returns (a, b)."""
    A = np.vstack([x, np.ones_like(x)]).T
    a, b = np.linalg.lstsq(A, y, rcond=None)[0]
    return float(a), float(b)


def _base_curve(alpha_hi, y_hi, alpha_lo=None, y_lo=None):
    """Global part: a*VSPAERO + b ('MF'), or a least-squares straight line through SU2 ('SU2')."""
    alpha_hi, y_hi = np.asarray(alpha_hi, float), np.asarray(y_hi, float)
    if alpha_lo is not None and len(alpha_lo) >= 2:
        alpha_lo, y_lo = np.asarray(alpha_lo, float), np.asarray(y_lo, float)
        lo_at_hi = np.interp(alpha_hi, alpha_lo, y_lo)
        if len(alpha_hi) >= 2 and np.ptp(lo_at_hi) > 1e-12:
            a, b = _linfit(lo_at_hi, y_hi)
        else:
            a, b = 1.0, float(np.mean(y_hi - lo_at_hi))
        return (lambda al: a * np.interp(np.asarray(al, float), alpha_lo, y_lo) + b), "MF"
    if len(alpha_hi) < 2:
        raise ValueError("need >= 2 SU2 angles")
    a, b = _linfit(alpha_hi, y_hi)
    return (lambda al: a * np.asarray(al, float) + b), "SU2"


def correct_curve(alpha_hi, y_hi, alpha_lo=None, y_lo=None):
    """alpha -> y passing exactly through every SU2 point (global part + interpolated leftover)."""
    base, tag = _base_curve(alpha_hi, y_hi, alpha_lo, y_lo)
    a_hi = np.asarray(alpha_hi, float)
    order = np.argsort(a_hi)
    resid = (np.asarray(y_hi, float) - base(a_hi))[order]
    a_sorted = a_hi[order]
    return (lambda al: base(al) + np.interp(np.asarray(al, float), a_sorted, resid)), tag


def fit_polar(cl_hi, cd_hi, cl_lo=None, cd_lo=None):
    """Quadratic polar (c0, c1, c2) and source tag, or (None, 'NO_POLAR')."""
    cl_hi, cd_hi = np.asarray(cl_hi, float), np.asarray(cd_hi, float)
    if len(cl_hi) >= 3:
        c2, c1, c0 = np.polyfit(cl_hi, cd_hi, 2)
        return (c0, c1, c2), "SU2"
    if cl_lo is not None and len(cl_lo) >= 3 and len(cl_hi) >= 2:
        c2 = np.polyfit(np.asarray(cl_lo, float), np.asarray(cd_lo, float), 2)[0]   # curvature from VSPAERO
        c1, c0 = _linfit(cl_hi, cd_hi - c2 * cl_hi ** 2)
        return (c0, c1, c2), "MF"
    return None, "NO_POLAR"


def loo_error(alpha_hi, y_hi, alpha_lo=None, y_lo=None):
    """Leave-one-out RMS error at the SU2 points (needs >= 3). The dropped point may lie outside the
    remaining ones; that is the only place a prediction is made past data, and only to MEASURE error."""
    if len(alpha_hi) < 3:
        return np.nan
    alpha_hi, y_hi = np.asarray(alpha_hi, float), np.asarray(y_hi, float)
    errs = []
    for i in range(len(alpha_hi)):
        keep = np.arange(len(alpha_hi)) != i
        base, _ = _base_curve(alpha_hi[keep], y_hi[keep], alpha_lo, y_lo)
        errs.append(float(base(alpha_hi[i]) - y_hi[i]))
    return float(np.sqrt(np.mean(np.square(errs))))


def build_curve(su2: pd.DataFrame, vsp: pd.DataFrame | None, alpha_grid, mode: str = "auto"):
    """su2 / vsp: DataFrames with columns alpha, CL, CD, Cm for ONE flight condition.
    mode: 'auto' (su2 if >= 3 SU2 angles else mf), 'su2', or 'mf'.
    Returns a DataFrame on alpha_grid; values outside the SU2 angles are NaN (OUT_OF_RANGE)."""
    su2 = su2.sort_values("alpha")
    a_hi = su2["alpha"].to_numpy(float)
    if mode == "auto":
        mode = "su2" if len(a_hi) >= 3 else "mf"
    lo = None
    if mode == "mf":
        if vsp is None or vsp.empty:
            raise ValueError("mode 'mf' needs VSPAERO data (transonic points need 3 SU2 angles instead)")
        lo = vsp.sort_values("alpha")
    a_lo = None if lo is None else lo["alpha"].to_numpy(float)

    out = pd.DataFrame({"alpha": np.asarray(alpha_grid, float)})
    for col in ("CL", "Cm"):
        y_lo = None if lo is None else lo[col].to_numpy(float)
        f, tag = correct_curve(a_hi, su2[col].to_numpy(float), a_lo, y_lo)
        out[col] = f(out["alpha"])
        out[f"{col}_source"] = tag
        out[f"{col}_loo"] = loo_error(a_hi, su2[col].to_numpy(float), a_lo, y_lo)

    coeffs, ptag = fit_polar(su2["CL"].to_numpy(float), su2["CD"].to_numpy(float),
                             None if lo is None else lo["CL"].to_numpy(float),
                             None if lo is None else lo["CD"].to_numpy(float))
    out["CD_source"] = ptag
    out["CD"] = np.nan if coeffs is None else coeffs[0] + coeffs[1] * out["CL"] + coeffs[2] * out["CL"] ** 2

    inside = (out["alpha"] >= a_hi.min() - MARGIN_DEG) & (out["alpha"] <= a_hi.max() + MARGIN_DEG)
    out["status"] = np.where(inside, "INTERPOLATED", "OUT_OF_RANGE")
    out["CL_sigma"] = out["CL_loo"].fillna(0.0)
    out.loc[~inside, ["CL", "CD", "Cm"]] = np.nan
    return out


def alpha_for_cl(curve: pd.DataFrame, cl_target: float):
    """Angle of attack giving cl_target, or NaN if that lift is not inside the trusted (SU2) band."""
    c = curve.dropna(subset=["CL"]).sort_values("alpha")
    if c.empty or not (c["CL"].min() <= cl_target <= c["CL"].max()):
        return np.nan
    return float(np.interp(cl_target, c["CL"], c["alpha"]))
