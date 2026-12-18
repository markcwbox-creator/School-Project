"""Writes every CFD run in the study, one row per run, from config/experiment.json.

Output: runs/planned/experiment_matrix.csv. Prints the counts and a time range.
"""
import csv, json
from collections import OrderedDict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
E = json.loads((ROOT / "config" / "experiment.json").read_text(encoding="utf-8"))
CELLS, rows = E["cell_targets_millions"], []


def add(stage, body, model, solver, mesh, mach, sweep, alpha, ar="", pivot="", note=""):
    name = "_".join(str(x) for x in [stage, body, f"AR{ar}" if ar else "", f"P{pivot}" if pivot else "",
                    f"S{sweep}" if sweep != "" else "", f"M{mach:.2f}", f"A{alpha:+g}", mesh, note] if x != "")
    rows.append(OrderedDict(run_id=name, stage=stage, aircraft=body, solver=solver, mesh=mesh,
                cells_millions=CELLS[model].get(mesh, ""), mach=mach, sweep_deg=sweep, alpha_deg=alpha,
                aspect_ratio=ar, pivot_pct=pivot, note=note))


o = E["onera_m6"]
for mesh in ("tutorial", "coarse", "medium", "fine", "extrafine"):
    add("1", "ONERA", "ONERA_M6", "Euler", mesh, o["mach"], "", o["alpha_deg"])
add("1", "ONERA", "ONERA_M6", "RANS", "official_rans", o["mach"], "", o["alpha_deg"])

for c in E["f8_coarse_cases"]:             # angles the wind tunnel actually measured
    for a in c["alpha_deg"]:
        add("2", "F8", "F8_OWRA", "Euler", "coarse", c["mach"], c["sweep_deg"], a)
f = E["f8_mesh_check"]
for mesh in ("medium", "fine"):
    add("2", "F8", "F8_OWRA", "Euler", mesh, f["mach"], f["sweep_deg"], f["alpha_deg"])

s, A = E["screening"], E["c608_alpha_deg"]
for ar in s["aspect_ratios"]:
    for p in s["pivots_pct_chord_from_trailing_edge"]:
        for mach, sweep in s["points_mach_sweep"]:
            for a in A:
                add("3", "Oblique", "C608", "Euler", "coarse", mach, sweep, a, ar, p)

t = E["above_body_test"]                    # same winning wing, attached above the body instead of below
for solver, mesh, pts in (("Euler", "coarse", t["euler_points_mach_sweep"]), ("RANS", "rans", t["rans_points_mach_sweep"])):
    for mach, sweep in pts:
        add("3B", "Oblique", "C608", solver, mesh, mach, sweep, t["alpha_deg"], "WIN", "WIN", "above_body")

reused = {(m, sw) for m, sw in s["points_mach_sweep"]}
for key, sweeps in E["main_sweeps_by_mach"].items():
    for a in A:
        add("4", "Baseline", "C608", "Euler", "coarse", float(key), "", a)
    for sw in sweeps:
        if (float(key), sw) in reused:
            continue                      # already flown in Stage 3 for the winning design
        for a in A:
            add("4", "Oblique", "C608", "Euler", "coarse", float(key), sw, a, "WIN", "WIN")
for i in range(E["repeat_runs"]):
    add("4", "Baseline", "C608", "Euler", "coarse", 1.40, "", 0, note=f"repeat{i + 1}")

m = E["mesh_check"]
for mach, sweep in m["points_mach_sweep"]:
    for mesh in ("medium", "fine"):
        add("5", "Baseline", "C608", "Euler", mesh, mach, "", m["alpha_deg"])
        add("5", "Oblique", "C608", "Euler", mesh, mach, sweep, m["alpha_deg"], "WIN", "WIN")
    add("5", "Baseline", "C608", "RANS", "rans", mach, "", m["alpha_deg"])
    add("5", "Oblique", "C608", "RANS", "rans", mach, sweep, m["alpha_deg"], "WIN", "WIN")

assert len({r["run_id"] for r in rows}) == len(rows), "duplicate run id"
out = ROOT / "runs" / "planned" / "experiment_matrix.csv"
out.parent.mkdir(parents=True, exist_ok=True)
with open(out, "w", encoding="utf-8", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

sp = E["measured_speed"]
for st in ("1", "2", "3", "3B", "4", "5"):
    e = [r for r in rows if r["stage"] == st and r["solver"] == "Euler"]
    h = sum(r["cells_millions"] for r in e) * sp["seconds_per_iteration_per_million_cells"] / 3600
    print(f"Stage {st}: {len(e):3d} Euler, {sum(r['stage'] == st and r['solver'] == 'RANS' for r in rows)} RANS, "
          f"Euler time {h * sp['iterations_low']:.1f} to {h * sp['iterations_high']:.1f} h")
e = [r for r in rows if r["solver"] == "Euler"]
h = sum(r["cells_millions"] for r in e) * sp["seconds_per_iteration_per_million_cells"] / 3600
print(f"TOTAL: {len(e)} Euler + {len(rows) - len(e)} RANS = {len(rows)} runs; Euler {h * sp['iterations_low']:.0f} to {h * sp['iterations_high']:.0f} h")
one = CELLS["C608"]["coarse"] * sp["seconds_per_iteration_per_million_cells"] / 60
print(f"One coarse C608 run: {one * sp['iterations_low']:.0f} to {one * sp['iterations_high']:.0f} min")
