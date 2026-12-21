"""Pass rule for every comparison in Stages 1, 2, 2B and 5 (decision D9, 21 December).

NASA-STD-7009B (NASA, 2024), Appendix E.3.4, M&S Validation Factor: favorable comparison "requires, at a minimum, some
overlap between the uncertainty intervals around the means". So a simulated value S with uncertainty U_S and a compared
value D (wind tunnel, or the high resolution) with uncertainty U_D agree when the two intervals touch:

        |S - D|  <=  U_S + U_D

U_S of a simulation is its mesh error (Eca & Hoekstra, 2014, mesh_error.py), measured once on four or more meshes and then
used as a fraction of the value at every other condition of the same aircraft and resolution (an assumption, stated in the
procedure). U_D of a wind tunnel is the accuracy its report states (config/validation_uncertainty.json); if a report states
none, U_D = 0, which makes the check harder to pass, never easier.

A large U_S makes a check easier to pass, but it does not hide anything: the same U_S goes into the fuel uncertainty of
Stage 7, where it widens the final interval.
"""
import json
from pathlib import Path
import numpy as np
import mesh_error

ROOT = Path(__file__).resolve().parent.parent
TUNNEL = json.loads((ROOT / "config/validation_uncertainty.json").read_text(encoding="utf-8"))
LEVELS = {"Euler": ["coarse", "between", "medium", "fine", "extrafine"], "RANS": ["rans_coarse", "rans_between", "rans", "rans_fine"]}
USED = {"Euler": "medium", "RANS": "rans"}                       # the mesh each resolution really uses


def agree(S, U_S, D, U_D):
    """True when the two uncertainty intervals overlap."""
    return abs(S - D) <= U_S + U_D


def text(S, U_S, D, U_D):
    return f"|{S:.5f} - {D:.5f}| = {abs(S - D):.5f}, limit {U_S:.5f} + {U_D:.5f} = {U_S + U_D:.5f}"


def mesh_fraction(aircraft, solver, quantities=("CL", "CD"), stages=None):
    """Mesh error (95%) of one aircraft and resolution, as a fraction of the value on the mesh that resolution uses.
    Looks for a condition flown on 4 or more meshes of the family. If several exist, the largest fraction is kept.
    Returns {quantity: fraction}, or None if the mesh test is not finished."""
    groups = {}
    for f in sorted((ROOT / "results/runs").glob("*/summary.json")):
        s = json.loads(f.read_text(encoding="utf-8")); r = s["input_row"]
        if r["aircraft"] != aircraft or r["solver"] != solver or r["mesh"] not in LEVELS[solver] or s["status"] != "CONVERGED": continue
        if float(r.get("beta_deg") or 0) or r["note"].startswith("repeat") or (stages and r["stage"] not in stages): continue
        cond = tuple(str(r.get(k, "")) for k in ("mach", "sweep_deg", "alpha_deg", "aspect_ratio", "pivot_pct", "wing"))
        cells = json.loads((ROOT / "meshes" / s["mesh"].replace(".su2", ".json")).read_text(encoding="utf-8"))["cells"]
        groups.setdefault(cond, {})[r["mesh"]] = (s, cells)
    best = None
    for runs in groups.values():
        if len(runs) < 4 or USED[solver] not in runs: continue
        names = list(runs); i = names.index(USED[solver]); out = {}
        for q in quantities:
            v = [runs[n][0][q] for n in names]; u = mesh_error.uncertainty(v, [runs[n][1] for n in names])
            out[q] = float(u["U"][i] / abs(v[i])) if v[i] else float("inf")
        best = out if best is None else {q: max(best[q], out[q]) for q in quantities}
    return best


def per_point(values_by_level, cells_by_level):
    """Mesh error of many points at once (e.g. pressure at every measured point). values_by_level: {level: array}.
    Returns the uncertainty array on the mesh the resolution uses, or None if fewer than 4 meshes."""
    names = list(values_by_level)
    if len(names) < 4: return None
    used = next(n for n in names if n in USED.values()); i = names.index(used); V = np.array([values_by_level[n] for n in names])
    return np.array([mesh_error.uncertainty(V[:, k], [cells_by_level[n] for n in names])["U"][i] for k in range(V.shape[1])])
