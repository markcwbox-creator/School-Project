"""Writes every CFD run in the study, one row per run, from config/experiment.json.

Output: runs/planned/experiment_matrix.csv. Prints the counts and a time range.
"""
import csv, json
from collections import OrderedDict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
E = json.loads((ROOT / "config" / "experiment.json").read_text(encoding="utf-8"))
CELLS, rows = E["cell_targets_millions"], []


def add(stage, body, model, solver, mesh, mach, sweep, alpha, ar="", pivot="", note="", beta=0, wing=""):
    name = "_".join(str(x) for x in [stage, body, f"AR{ar}" if ar else "", f"P{pivot}" if pivot else "",
                    f"S{sweep}" if sweep != "" else "", f"M{mach:.2f}", f"A{alpha:+g}", f"B{beta:+g}" if beta else "", mesh, note] if x != "")
    rows.append(OrderedDict(run_id=name, stage=stage, aircraft=body, solver=solver, mesh=mesh,
                cells_millions=CELLS[model].get(mesh, ""), mach=mach, sweep_deg=sweep, alpha_deg=alpha, beta_deg=beta,
                aspect_ratio=ar, pivot_pct=pivot, wing=wing, note=note))


MAIN = E["main_mesh"]; o = E["onera_m6"]
for mesh in ("tutorial", "coarse", "medium", "fine", "extrafine"):
    add("1", "ONERA", "ONERA_M6", "Euler", mesh, o["mach"], "", o["alpha_deg"])
add("1", "ONERA", "ONERA_M6", "RANS", "rans", o["mach"], "", o["alpha_deg"])

for c in E["f8_cases"]:             # angles the wind tunnel actually measured
    for a in c["alpha_deg"]:
        add("2", "F8", "F8_OWRA", "Euler", MAIN, c["mach"], c["sweep_deg"], a)
f = E["f8_mesh_check"]
LEVELS = ("coarse", "medium", "fine")
for mesh in LEVELS:
    if mesh != MAIN: add("2", "F8", "F8_OWRA", "Euler", mesh, f["mach"], f["sweep_deg"], f["alpha_deg"])
r8 = E["f8_rans"]; add("2", "F8", "F8_OWRA", "RANS", "rans", r8["mach"], r8["sweep_deg"], r8["alpha_deg"])

s, A = E["screening"], E["c608_alpha_deg"]
W = E["wing_choice"]; ref_ar, ref_p = W["shaping_aspect_ratio"], W["shaping_pivot_pct"]; (m_slow, s_slow), (m_fast, s_fast) = s["points_mach_sweep"]
for a in A: add("3A0", "Baseline", "C608", "Euler", "coarse", 1.40, "", a)          # the original aircraft on the same mesh: gives the balance point used to compare the designs
def design(stage, ar, p, wing, note, points):                                          # one wing at every angle
    for mach, sweep in points:
        for a in A: add(stage, "Oblique", "C608", "Euler", "coarse", mach, sweep, a, ar, p, note, wing=wing)
fast, slow = [(m_fast, s_fast)], [(m_slow, s_slow)]
for code in ("T.OW.W.0", "T.SC.W.0"): design("3A1", ref_ar, ref_p, code, code.split(".")[1], fast)      # step 1: airfoil
design("3A2", ref_ar, ref_p, "BEST:outline=E", "ellipse", fast)                                          # step 2: outline
for t in ("0", "F"): design("3A3", ref_ar, ref_p, f"BEST:twist={t}", f"twist{t}", fast)                  # step 3: twist
for i in W["mount_angles_deg"]: design("3A4", ref_ar, ref_p, f"BEST:mount={i}", f"mount{i}", fast)       # step 4: mounting angle
for ar in s["aspect_ratios"]:                                                                             # step 5: every aspect ratio. The shaping one is already done.
    if ar != ref_ar: design("3", ar, ref_p, "BEST", "", fast)
for ar in s["aspect_ratios"]: design("3T", ar, ref_p, "BEST", "", slow)                                   # step 6: every aspect ratio at the slower speed, where induced drag matters more
for p in s["pivots_pct_chord_from_trailing_edge"]:                                                        # step 7: the other pivots, for the best aspect ratio
    if p != ref_p: design("3P", "TOP1", p, "BEST", "", slow + fast)

t = E["above_body_test"]                    # same winning wing, attached above the body instead of below
for solver, mesh, pts in (("Euler", "coarse", t["euler_points_mach_sweep"]), ("RANS", "rans", t["rans_points_mach_sweep"])):
    for mach, sweep in pts:
        add("3B", "Oblique", "C608", solver, mesh, mach, sweep, t["alpha_deg"], "WIN", "WIN", "above_body")

reused = {(m, sw) for m, sw in s["points_mach_sweep"]} if MAIN == "coarse" else set()      # Stage 3 runs are reused only if the mesh is the same
for key, sweeps in E["main_sweeps_by_mach"].items():
    for a in A:
        add("4", "Baseline", "C608", "Euler", MAIN, float(key), "", a)
    for sw in sweeps:
        if (float(key), sw) in reused:
            continue                      # already flown in Stage 3 for the winning design
        for a in A:
            add("4", "Oblique", "C608", "Euler", MAIN, float(key), sw, a, "WIN", "WIN")
for i in range(E["repeat_runs"]):
    add("4", "Baseline", "C608", "Euler", MAIN, 1.40, "", 0, note=f"repeat{i + 1}")
b = E["sideslip"]
for key in E["main_sweeps_by_mach"]:
    add("4", "Baseline", "C608", "Euler", MAIN, float(key), "", b["alpha_deg"], beta=b["beta_deg"])
for mach, sweep in b["oblique_points_mach_sweep"]:
    add("4", "Oblique", "C608", "Euler", MAIN, mach, sweep, b["alpha_deg"], "WIN", "WIN", beta=b["beta_deg"])

m = E["mesh_check"]
for mach, sweep in m["points_mach_sweep"]:
    for mesh in LEVELS:
        if mesh == MAIN: continue               # already in Stage 4
        if (mesh, mach) != ("coarse", 1.40): add("5", "Baseline", "C608", "Euler", mesh, mach, "", m["alpha_deg"])
        if mesh != "coarse": add("5", "Oblique", "C608", "Euler", mesh, mach, sweep, m["alpha_deg"], "WIN", "WIN")
    add("5", "Baseline", "C608", "RANS", "rans", mach, "", m["alpha_deg"])
    add("5", "Oblique", "C608", "RANS", "rans", mach, sweep, m["alpha_deg"], "WIN", "WIN")

assert len({r["run_id"] for r in rows}) == len(rows), "duplicate run id"
out = ROOT / "runs" / "planned" / "experiment_matrix.csv"
out.parent.mkdir(parents=True, exist_ok=True)
with open(out, "w", encoding="utf-8", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

# ---- pilot runs: a few coarse runs on the personal computer that only prove the scripts work. Not part of the experiment.
main_rows, rows = rows, []
for a, beta in ((0, 0), (2, 0), (2, 2)):
    add("P", "Baseline", "C608", "Euler", "coarse", 1.40, "", a, beta=beta); add("P", "Oblique", "C608", "Euler", "coarse", 1.40, 60, a, 8, 50, beta=beta, wing="T.OW.W.0")
for a in (0, 2): add("P", "Oblique", "C608", "Euler", "coarse", 1.40, 60, a, 8, 50, "shaped", wing="T.SC.F.2")
add("P", "ONERA", "ONERA_M6", "RANS", "rans", o["mach"], "", o["alpha_deg"])
with open(ROOT / "runs/planned/pilot_runs.csv", "w", encoding="utf-8", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
rows = main_rows
sp = E["measured_speed"]
for st in dict.fromkeys(r["stage"] for r in rows):
    e = [r for r in rows if r["stage"] == st and r["solver"] == "Euler"]
    h = sum(r["cells_millions"] for r in e) * sp["seconds_per_iteration_per_million_cells"] / 3600
    print(f"Stage {st}: {len(e):3d} Euler, {sum(r['stage'] == st and r['solver'] == 'RANS' for r in rows)} RANS, "
          f"Euler time {h * sp['iterations_low']:.1f} to {h * sp['iterations_high']:.1f} h")
e = [r for r in rows if r["solver"] == "Euler"]
h = sum(r["cells_millions"] for r in e) * sp["seconds_per_iteration_per_million_cells"] / 3600
print(f"TOTAL: {len(e)} Euler + {len(rows) - len(e)} RANS = {len(rows)} runs; Euler {h * sp['iterations_low']:.0f} to {h * sp['iterations_high']:.0f} h")
one = CELLS["C608"]["coarse"] * sp["seconds_per_iteration_per_million_cells"] / 60
print(f"One coarse C608 run: {one * sp['iterations_low']:.0f} to {one * sp['iterations_high']:.0f} min")
