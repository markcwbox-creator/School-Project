"""Which planned runs are really finished, and with today's wing, mesh and settings? Used by pick_wing.py, aero_tables.py and gate.py.
Guards against: a result that was right when it was flown but belongs to an older wing choice, mesh or settings file (audit of 22 December)."""
import json
from pathlib import Path
import identity, make_friction_mesh as F, make_mesh, run_case, run_list, wing_design

ROOT = run_case.ROOT; RUNS = ROOT / "results/runs"; SHAPE = ("wing", "aspect_ratio", "pivot_pct"); number = lambda v: float(v) if str(v).replace(".", "", 1).isdigit() else v
all_rows = None


def outdated(row, s, folder):
    """Why a finished run may not be used any more, or "" if it may."""
    global all_rows; row = make_mesh.with_winner(row); old = s["input_row"]
    if row["aircraft"] == "Oblique" and any(number(old.get(k, "")) != number(row[k]) for k in SHAPE): return "flown with an older wing choice"
    if any(str(old.get(k) or 0) != str(row.get(k) or 0) for k in ("aircraft", "solver", "mesh", "mach", "sweep_deg", "alpha_deg", "beta_deg")): return "flown at another condition than the run list says"
    m = identity.mesh_facts(s); name = make_mesh.mesh_name(row)
    if row["solver"] == "Euler": right = m.get("made_from") == make_mesh.fingerprint(row)
    else:
        if all_rows is None: all_rows = run_list.rows()
        skin = dict(row, solver="Euler", mesh=F.skin_level(row)); right = m.get("skin_made_from") == make_mesh.fingerprint(skin) and m.get("made_from") == identity.friction_mesh(name, F.thinnest_layer(row, all_rows), m.get("skin_sha256"))
    if not right: return "flown on an older mesh"
    cfg = Path(folder) / "run.cfg"
    if not cfg.exists() or cfg.read_text(encoding="utf-8") != run_case.settings(row, f"../../../meshes/{name}.su2")[0]: return "flown with older settings"
    return ""


def look_up(row, folder=RUNS):
    """(summary, folder, problem) of one planned run. problem: "" = finished today's way (its status may still be NOT_CONVERGED), otherwise why it cannot be used."""
    d = Path(folder) / row["run_id"]
    if not wing_design.ready(row): return None, d, "waits for a choice of Stage 3"
    if not (d / "summary.json").exists():
        r = make_mesh.with_winner(row); return None, d, "MESH FAILED ITS CHECKS" if r["solver"] == "Euler" and identity.failed(make_mesh.mesh_name(r), make_mesh.fingerprint(r)) else "never flown"
    s = json.loads((d / "summary.json").read_text(encoding="utf-8")); return s, d, outdated(row, s, d)


def of_stages(stages, folder=RUNS):
    """The planned runs of some stages that have a result now."""
    return [r for r in run_list.rows() if {r["stage"], r["first_needed"]} & set(stages) and (Path(folder) / r["run_id"] / "summary.json").exists()]


def summaries(stages=None, folder=RUNS):
    """Their summary files. Without stages: every result there is."""
    return [Path(folder) / r["run_id"] / "summary.json" for r in of_stages(stages, folder)] if stages else sorted(Path(folder).glob("*/summary.json"))
