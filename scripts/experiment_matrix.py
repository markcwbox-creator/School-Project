"""Writes every CFD run in the study, one row per run, from config/experiment.json.

Output: runs/planned/experiment_matrix.csv. Prints the counts and a time range for the PC.
  computer       PC = low resolution, AWS = high resolution and fine meshes
  first_needed   the stage that runs it. Some Stage 3 and 4 runs are already needed in Stage 2B, and are not repeated later
  copy           yes = the same condition was already flown in an earlier stage, so run_case.py copies the result
"""
import csv, json
from collections import OrderedDict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
E = json.loads((ROOT / "config" / "experiment.json").read_text(encoding="utf-8"))
CELLS, rows = E["cell_targets_millions"], []
MAIN = E["main_mesh"]; A = E["c608_alpha_deg"]; W = E["wing_choice"]; S = E["screening"]; Q = E["qualification"]
START = "T.OW.W.0"; AR0, P0 = W["shaping_aspect_ratio"], W["shaping_pivot_pct"]
RANS_TEST = ("rans_coarse", "rans_between", "rans", "rans_fine")      # D15: mesh test of the high resolution. "rans" grows from the medium skin, the others from the coarse, between and fine skins


def add(stage, body, model, solver, mesh, mach, sweep, alpha, ar="", pivot="", note="", beta=0, wing="", need="", copy=""):
    name = "_".join(str(x) for x in [stage, body, f"AR{ar}" if ar else "", f"P{pivot}" if pivot else "",
                    f"S{sweep}" if sweep != "" else "", f"M{mach:.2f}", f"A{alpha:+g}", f"B{beta:+g}" if beta else "", mesh, note] if x != "")
    cloud = solver == "RANS" or (mesh == "fine" and model != "ONERA_M6") or mesh == "extrafine"          # the extra-fine ONERA mesh needs more memory than the PC has
    rows.append(OrderedDict(run_id=name, stage=stage, first_needed=need or stage, computer="AWS" if cloud else "PC", aircraft=body, solver=solver, mesh=mesh,
                cells_millions=CELLS[model].get(mesh, ""), mach=mach, sweep_deg=sweep, alpha_deg=alpha, beta_deg=beta,
                aspect_ratio=ar, pivot_pct=pivot, wing=wing, note=note, copy=copy))


def c608(stage, body, solver, mesh, mach, sweep, alpha, **k):
    add(stage, body, "C608", solver, mesh, mach, "" if body == "Baseline" else sweep, alpha, **k)


# ---- Stage 1 and 2: real wind-tunnel tests, low and high resolution
o = E["onera_m6"]
for mesh in ("tutorial", "coarse", "medium", "semifine", "fine", "extrafine"): add("1", "ONERA", "ONERA_M6", "Euler", mesh, o["mach"], "", o["alpha_deg"])
for mesh in RANS_TEST: add("1", "ONERA", "ONERA_M6", "RANS", mesh, o["mach"], "", o["alpha_deg"])
for c in E["f8_cases"]:             # angles the wind tunnel actually measured
    for a in c["alpha_deg"]: add("2", "F8", "F8_OWRA", "Euler", MAIN, c["mach"], c["sweep_deg"], a)
f = E["f8_mesh_check"]; OTHER = [m for m in ("coarse", "between", "medium", "fine") if m != MAIN]; CHECK = list(dict.fromkeys(["coarse", "between"] + [m for m in OTHER if m != "coarse"]))      # CHECK: the C608 gets a fourth mesh, which the mesh-error method needs
for mesh in OTHER: add("2", "F8", "F8_OWRA", "Euler", mesh, f["mach"], f["sweep_deg"], f["alpha_deg"])
for m, sw, a in E["f8_rans"]["cases_mach_sweep_alpha"]: add("2", "F8", "F8_OWRA", "RANS", "rans", m, sw, a)
for mesh in RANS_TEST[:2] + RANS_TEST[3:]: add("2", "F8", "F8_OWRA", "RANS", mesh, f["mach"], f["sweep_deg"], f["alpha_deg"])      # D15, at the F-8 mesh-test condition

# ---- Stage 2B: low against high resolution on the C608. The oblique aircraft carries the starting wing, because no wing has been chosen yet
first = dict(ar=AR0, pivot=P0, wing=START); H = Q["hard"]; both = ("Baseline", "Oblique"); wing_for = lambda b, **k: {} if b == "Baseline" else dict(first, **k)
tm, ts = H["transonic_mach_sweep"]; hm, hs, ha = H["high_angle_mach_sweep_alpha"]; (ars, am, asw) = H["aspect_ratios_mach_sweep"]
for m, sw in [(tm, ts)] + [tuple(x) for x in Q["regular_mach_sweep"] if tuple(x) != (1.40, 60)]:          # low resolution: the oblique partners (the original's partners are Stage 4 runs)
    for a in Q["low_alpha_deg"]: c608("2B", "Oblique", "Euler", MAIN, m, sw, a, **first)
for ar in ars:
    for a in Q["low_alpha_deg"]: c608("2B", "Oblique", "Euler", MAIN, am, asw, a, **dict(first, ar=ar))
for m, sw in Q["mesh_points_mach_sweep"]:                                                                  # mesh error of the low resolution
    for b in both:
        for mesh in CHECK: c608("2B", b, "Euler", mesh, m, sw, Q["alpha_deg"], **wing_for(b))
for b in both: c608("2B", b, "RANS", "rans", tm, ts, Q["alpha_deg"], note="hard", **wing_for(b))             # high resolution: the hard cases come first, so a failure is found early
for b in both: c608("2B", b, "RANS", "rans", hm, hs, ha, note="hard", **wing_for(b))
for ar in ars: c608("2B", "Oblique", "RANS", "rans", am, asw, Q["alpha_deg"], note="hard", **dict(first, ar=ar))
for m, sw in Q["regular_mach_sweep"]:
    for b in both: c608("2B", b, "RANS", "rans", m, sw, Q["alpha_deg"], note="regular", **wing_for(b))
tm2, ts2 = Q["mesh_points_mach_sweep"][-1]                                                               # D15: mesh test of the high resolution on both C608 versions
for b in both:
    for mesh in RANS_TEST[:2] + RANS_TEST[3:]: c608("2B", b, "RANS", mesh, tm2, ts2, Q["alpha_deg"], note="mesh test", **wing_for(b))
early = {tm} | {m for m, _ in Q["regular_mach_sweep"]}                                                     # speeds at which Stage 2B already needs the original aircraft

# ---- Stage 3: shape the wing, choose one mounting point, then every aspect ratio
(m_slow, s_slow), (m_fast, s_fast) = S["points_mach_sweep"]
def design(stage, ar, p, wing, note, mach, sweep, need="", copy=""):                                       # one wing at every angle
    for a in A: c608(stage, "Oblique", "Euler", MAIN, mach, sweep, a, ar=ar, pivot=p, note=note, wing=wing, need=need, copy=copy)
design("3A1", AR0, P0, START, "OW", m_fast, s_fast, need="2B")                                             # step 1: airfoil. The starting wing is already needed in Stage 2B
design("3A1", AR0, P0, "T.SC.W.0", "SC", m_fast, s_fast)
design("3A2", AR0, P0, "BEST:outline=E", "ellipse", m_fast, s_fast)                                        # step 2: outline
for t in ("0", "F"): design("3A3", AR0, P0, f"BEST:twist={t}", f"twist{t}", m_fast, s_fast)                # step 3: twist
for i in W["mount_angles_deg"]: design("3A4", AR0, P0, f"BEST:mount={i}", f"mount{i}", m_fast, s_fast)     # step 4: mounting angle
for p in S["pivots_pct_chord_from_trailing_edge"]:                                                         # step 5: mounting point, chosen once and then kept
    if p != P0: design("3P", AR0, p, "BEST", "", m_fast, s_fast)
for ar in S["aspect_ratios"]:                                                                              # step 6: every aspect ratio at both speeds
    if ar != AR0: design("3", ar, "TOP", "BEST", "", m_fast, s_fast)
for ar in S["aspect_ratios"]: design("3T", ar, "TOP", "BEST", "", m_slow, s_slow)

# ---- Stage 4: both aircraft over the whole flight. Mach 0.40 goes last: no fuel result uses it, so it is the first thing to lose if time runs out
keys = sorted((k for k in E["main_sweeps_by_mach"] if not k.startswith("_")), key=lambda k: (k == "0.40", float(k))); b = E["sideslip"]; flown = [tuple(x) for x in S["points_mach_sweep"]]
for k in keys:
    m = float(k); need = "2B" if m in early else ""
    for a in A: c608("4", "Baseline", "Euler", MAIN, m, "", a, need=need)
    for sw in E["main_sweeps_by_mach"][k]:
        for a in A: c608("4", "Oblique", "Euler", MAIN, m, sw, a, ar="WIN", pivot="WIN", copy="yes" if (m, sw) in flown else "")
    c608("4", "Baseline", "Euler", MAIN, m, "", b["alpha_deg"], beta=b["beta_deg"])
for m, sw in b["oblique_points_mach_sweep"]: c608("4", "Oblique", "Euler", MAIN, m, sw, b["alpha_deg"], ar="WIN", pivot="WIN", beta=b["beta_deg"])
for m, sw in E["open_gap_controls"]["points_mach_sweep"]: c608("4G", "Oblique", "Euler", MAIN, m, sw, E["open_gap_controls"]["alpha_deg"], ar="WIN", pivot="WIN", note="opengap", need="4")      # D23: round post, gap left open. Reported only: never in a table, a choice or a check
for i in range(E["repeat_runs"]): c608("4", "Baseline", "Euler", MAIN, 1.40, "", 0, note=f"repeat{i + 1}")

# ---- Stage 5: the chosen wing at high resolution (the original's high-resolution runs are already in Stage 2B)
for m, sw in E["mesh_check"]["points_mach_sweep"]:
    for mesh in CHECK: c608("5", "Oblique", "Euler", mesh, m, sw, E["mesh_check"]["alpha_deg"], ar="WIN", pivot="WIN")
    c608("5", "Oblique", "RANS", "rans", m, sw, E["mesh_check"]["alpha_deg"], ar="WIN", pivot="WIN", note="regular")


def write(name):
    with open(ROOT / "runs/planned" / name, "w", encoding="utf-8", newline="") as fh: w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)


assert len({r["run_id"] for r in rows}) == len(rows), "duplicate run id"
(ROOT / "runs/planned").mkdir(parents=True, exist_ok=True); write("experiment_matrix.csv")
main_rows, rows = rows, []                  # setup checks: a few coarse runs that only prove the scripts work. Not part of the experiment
for a, beta in ((0, 0), (2, 0), (2, 2)):
    c608("P", "Baseline", "Euler", "coarse", 1.40, "", a, beta=beta); c608("P", "Oblique", "Euler", "coarse", 1.40, 60, a, ar=8, pivot=50, beta=beta, wing=START)
add("P", "ONERA", "ONERA_M6", "RANS", "rans_coarse", o["mach"], "", o["alpha_deg"]); write("pilot_runs.csv"); rows = main_rows      # coarse skin, like Stage 1's rans_coarse run (the name "rans" is the medium skin)

if __name__ == "__main__":
    sp = E["measured_speed"]; (s0, s1), (n0, n1) = sp["seconds_per_step_per_million_cells"], sp["steps"]; new = [r for r in rows if not r["copy"]]; real = sp["cells_millions_for_time"]
    hours = lambda pick, sec, steps: sum(float(real.get(f"{r['aircraft']}_{r['mesh']}", r["cells_millions"])) * sec * steps / 3600 + sp["minutes_around_each_run"] / 60 for r in pick)      # real mesh sizes where they are known
    for st in dict.fromkeys(r["first_needed"] for r in rows):
        pc = [r for r in new if r["first_needed"] == st and r["computer"] == "PC"]; aws = [r for r in new if r["first_needed"] == st and r["computer"] == "AWS"]
        print(f"Stage {st:4s} PC {len(pc):3d} runs, {hours(pc, s0, n0):6.1f} to {hours(pc, s1, n1):6.1f} h   AWS {len(aws):2d} runs")
    pc = [r for r in new if r["computer"] == "PC"]; euler = sum(r["solver"] == "Euler" for r in rows)
    print(f"TOTAL {len(rows)} rows ({euler} Euler, {len(rows) - euler} RANS): {len(rows) - len(new)} copies, {len(pc)} PC runs ({hours(pc, s0, n0) / 24:.0f} to {hours(pc, s1, n1) / 24:.0f} days without stopping), {len(new) - len(pc)} AWS runs")
