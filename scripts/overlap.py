"""Pass rule for every comparison in Stages 1, 2, 2B and 5 (decision D9, 21 December).

NASA-STD-7009B (NASA, 2024), Appendix E.3.4, M&S Validation Factor: favorable comparison "requires, at a minimum, some
overlap between the uncertainty intervals around the means". So a simulated value S with uncertainty U_S and a compared
value D (wind tunnel, or the high resolution) with uncertainty U_D agree when the two intervals touch:

        |S - D|  <=  U_S + U_D

U_S of a simulation is its mesh error (Eca & Hoekstra, 2014, mesh_error.py), measured once on four or more meshes and then
used as a fraction of the value at every other condition of the same aircraft and resolution (an assumption, stated in the
procedure). U_D of a wind tunnel is the accuracy its report states (config/validation_uncertainty.json); if a report states
none, U_D = 0, which makes the check harder to pass, never easier.

A large mesh error makes a check easier to pass. Two things prevent that from helping a poor simulation: the mesh error of drag
may not be larger than the cap below (1%, decided 22 December), and the mesh errors of BOTH resolutions (the high one's is borrowed from the F-8) go into the fuel
uncertainty of Stage 7 (measured_errors.py), where they widen the final interval.
"""
import json
from pathlib import Path
import numpy as np
import identity, mesh_error

ROOT = Path(__file__).resolve().parent.parent
TUNNEL = json.loads((ROOT / "config/validation_uncertainty.json").read_text(encoding="utf-8"))
LEVELS = {"Euler": ["coarse", "between", "medium", "fine", "extrafine"], "RANS": ["rans_coarse", "rans_between", "rans", "rans_fine"]}
ONERA_EULER = ["medium", "semifine", "fine", "extrafine"]          # the ONERA wing's own set (22 December): on its coarse mesh the drag did not yet settle at a regular rate, which the method needs. The coarse run is only a setup check
MAIN = json.loads((ROOT / "config/experiment.json").read_text(encoding="utf-8"))["main_mesh"]
HIGH_C608 = json.loads((ROOT / "config/experiment.json").read_text(encoding="utf-8"))["qualification"]["high_resolution_mesh"]      # the coarse skin (AWS budget, 1 January 2027)
def used(aircraft, solver): return (HIGH_C608 if aircraft in ("Baseline", "Oblique") else "rans") if solver == "RANS" else "medium" if aircraft == "ONERA" else MAIN      # the mesh each resolution really uses. The ONERA wing keeps the medium mesh even if the backup plan (between) is chosen


_M = TUNNEL["mesh_error_cap"]; CAP = _M["CD_with_mentor_permission"] if _M["mentor_permission"] is True else _M["CD"]      # 1%, or 3% with the mentor's written permission. Largest allowed mesh error of drag, as a fraction


def cap_check(fraction):
    """[value, limit, passed] for the mesh error of drag. An unfinished mesh test, or a number that is not a number, never passes."""
    return ["not finished" if fraction is None else f"{100 * fraction:.2f}%", f"{100 * CAP:g}% or less", fraction is not None and bool(fraction <= CAP)]


def levels(aircraft, solver):
    """The meshes whose results are used for the mesh error of this aircraft and resolution."""
    return ONERA_EULER if (aircraft, solver) == ("ONERA", "Euler") else LEVELS[solver]


def agree(S, U_S, D, U_D):
    """True when the two uncertainty intervals overlap."""
    return abs(S - D) <= U_S + U_D


def text(S, U_S, D, U_D):
    return f"|{S:.5f} - {D:.5f}| = {abs(S - D):.5f}, limit {U_S:.5f} + {U_D:.5f} = {U_S + U_D:.5f}"


def mesh_fraction(aircraft, solver, quantities=("CL", "CD"), stages=None, on=None):
    """Mesh error (95%) of one aircraft and resolution, as a fraction of the value on the mesh that resolution uses.
    stages = only runs that belong to these stages or are first needed there (the original's medium-mesh runs of Stage 2B are listed as Stage 4 runs).
    Looks for a condition flown on 4 or more meshes of the family. If several exist, the largest fraction is kept.
    on = the mesh the fraction is for (default: the one this resolution uses).
    The C608 has no high-resolution mesh test of its own: that would cost more than the AWS budget. Its high resolution borrows the F-8 oblique-wing model's
    mesh error, taken on the same skin level (coarse). This is an assumption and must be reported.
    Returns {quantity: fraction}, or None if the mesh test is not finished."""
    if solver == "RANS" and aircraft in ("Baseline", "Oblique"): return mesh_fraction("F8", "RANS", quantities, on=HIGH_C608)
    on = on or used(aircraft, solver)
    groups = {}
    for f in sorted((ROOT / "results/runs").glob("*/summary.json")):
        s = json.loads(f.read_text(encoding="utf-8")); r = s["input_row"]
        if r["aircraft"] != aircraft or r["solver"] != solver or r["mesh"] not in levels(aircraft, solver) or s["status"] != "CONVERGED": continue
        if float(r.get("beta_deg") or 0) or r["note"].startswith(("repeat", "opengap")) or (stages and not {r["stage"], r.get("first_needed")} & set(stages)): continue
        cond = tuple(str(r.get(k, "")) for k in ("mach", "sweep_deg", "alpha_deg", "aspect_ratio", "pivot_pct", "wing"))
        cells = identity.mesh_facts(s)["cells"]
        groups.setdefault(cond, {})[r["mesh"]] = (s, cells)
    best = None
    for runs in groups.values():
        if len(runs) < 4 or on not in runs: continue
        names = list(runs); i = names.index(on); out = {}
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
    i = names.index(next(n for n in names if n in ("medium", "rans")))      # only the ONERA wing is compared point by point
    V = np.array([values_by_level[n] for n in names])
    return np.array([mesh_error.uncertainty(V[:, k], [cells_by_level[n] for n in names])["U"][i] for k in range(V.shape[1])])
