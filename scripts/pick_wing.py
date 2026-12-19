"""Stage 3: shapes and chooses the oblique wing, one question at a time.
  python scripts/pick_wing.py shape1 | shape2 | shape3 | shape4     airfoil, outline, twist, mounting angle   -> config/wing_shape.json
  python scripts/pick_wing.py ratio                                 the best aspect ratio, for the pivot runs      -> config/shortlist.json
  python scripts/pick_wing.py final                                 aspect ratio and pivot                      -> config/winning_wing.json
Rule: least total drag (pressure + friction + balance) at the lift needed for level flight at Mach 1.40. In the final choice, designs within 2% are separated by drag at Mach 0.90.
Every design and its numbers are saved in results/stage3/, including the ones that could not fly."""
import csv, json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import aero_tables as A, control, wing_design
from isa import isa

ROOT = A.ROOT; RULE = A.load("config/experiment.json")["wing_choice"]; SHAPE_STAGES = ("3A1", "3A2", "3A3", "3A4")
wing_of = lambda r: (r["wing"], float(r["aspect_ratio"]), float(r["pivot_pct"]))


def designs(stages):
    """Every design flown in these stages: {wing: {Mach: [runs]}}, and the problems found. A run that was never started stops the choice."""
    out, trouble, missing = {}, {}, []
    for r in csv.DictReader(open(ROOT / "runs/planned/experiment_matrix.csv", encoding="utf-8")):
        if r["stage"] not in stages: continue
        r = wing_design.resolve(r); f = ROOT / "results/runs" / r["run_id"] / "summary.json"; w = wing_of(r); out.setdefault(w, {}); mesh = ROOT / "meshes" / f"{__import__('make_mesh').mesh_name(r)}.json"
        if not f.exists():
            if mesh.exists() and not mesh.with_suffix(".su2").exists(): trouble.setdefault(w, []).append("mesh failed"); continue
            missing.append(r["run_id"]); continue
        s = json.loads(f.read_text()); m, sw = float(r["mach"]), float(r["sweep_deg"])
        if s["status"] != "CONVERGED": trouble.setdefault(w, []).append(f"M{m:g} {r['alpha_deg']} deg {s['status']}"); continue
        if wing_of(s["input_row"]) != w: missing.append(r["run_id"] + " (flown with an older wing choice)"); continue
        T, p, rho, a, mu = isa(A.REF["_altitude_m"][f"{m:.2f}"]); skin = json.loads((ROOT / "meshes" / s["mesh"].replace(".su2", ".json")).read_text())["aircraft_skin_m2"]
        cf = A.friction.drag_coefficient(A.parts_for("Oblique", r, skin), m, T, rho * m * a / mu, A.AREA, sw)
        out[w].setdefault(m, []).append(dict(alpha_deg=float(r["alpha_deg"]), CL=s["CL"], CD_euler=s["CD"], CD_friction=cf, beta=0, folder=f.parent))
    if missing: sys.exit("Cannot choose yet. These runs are missing:\n  " + "\n  ".join(missing))
    return out, trouble


def drag_from_lift(runs, need):
    """How fast pressure drag grows with lift. Fits CD = CDmin + K (CL - CL0)^2 to the runs (before balancing). Returns K, and the drag from lift at level flight (blank if the lowest point is outside the tested angles)."""
    CL = np.array([r["CL"] for r in runs]); k, b, _ = np.polyfit(CL, [r["CD_euler"] for r in runs], 2)
    return round(float(k), 5), (round(float(k * (need + b / (2 * k)) ** 2), 6) if k > 0 and CL.min() <= -b / (2 * k) <= CL.max() else "")


def judge(found, trouble, machs, cg):
    table = []
    for w, d in found.items():
        row = dict(wing=w[0], aspect_ratio=w[1], pivot_pct=w[2])
        for m in machs:
            k = f"M{m:.2f}"; runs = d.get(m, []); x = None
            if len(runs) < 3: row[f"CD_{k}"], row[f"angle_{k}"], row[f"surface_share_{k}"], row[f"K_{k}"], row[f"CD_from_lift_{k}"] = "NO RESULT", "", "", "", ""; continue
            raw = runs; runs = control.balanced_rows(runs, cg=cg)[0]; need = A.mass_of("Oblique") * 9.80665 / (0.7 * isa(A.REF["_altitude_m"][f"{m:.2f}"])[1] * m * m * A.AREA); x = A.drag_at(A.curve(runs), need)
            row[f"CD_{k}"], row[f"angle_{k}"], row[f"surface_share_{k}"] = (round(x[1], 6), round(x[0], 3), round(A.share_at(runs, x[0]), 3)) if x else ("CANNOT FLY LEVEL", "", "")
            row[f"K_{k}"], row[f"CD_from_lift_{k}"] = drag_from_lift(raw, need)
        row["problems"] = "; ".join(trouble.get(w, [])); row["can_fly"] = all(isinstance(row[f"CD_M{m:.2f}"], float) and row[f"surface_share_M{m:.2f}"] <= 1 for m in machs); table.append(row)
    return sorted(table, key=lambda r: (not r["can_fly"], r["CD_M1.40"] if isinstance(r["CD_M1.40"], float) else 9))


def save(name, table):
    (ROOT / "results/stage3").mkdir(parents=True, exist_ok=True); A.save(ROOT / f"results/stage3/{name}.csv", table)
    for t in table: print(*t.values(), sep=" | ")
    ok = [t for t in table if t["can_fly"]]; assert ok, f"no design can fly level and balanced. Read results/stage3/{name}.csv"; return ok


def write(name, **what): (ROOT / "config" / name).write_text(json.dumps(what, indent=2) + "\n", encoding="utf-8"); print("saved", name, what)


if __name__ == "__main__":
    step = sys.argv[1]; cg = control.centre_of_gravity(control.Condition([ROOT / "results/runs" / f"3A0_Baseline_M1.40_A{a:+g}_coarse" for a in (-2, 0, 2, 4)]))
    if step.startswith("shape"):
        n = int(step[5:]); ok = save(f"shape_step{n}", judge(*designs(SHAPE_STAGES[:n]), [1.4], cg))
        write("wing_shape.json", wing=ok[0]["wing"], after_step=n, _from=f"results/stage3/shape_step{n}.csv")
    elif step == "ratio":
        ok = save("aspect_ratios", judge(*designs(SHAPE_STAGES + ("3",)), [1.4], cg)); best = A.load("config/wing_shape.json")["wing"]; low, high = RULE["aspect_ratio_range_that_may_win"]
        ok = [t for t in ok if t["wing"] == best and low <= t["aspect_ratio"] <= high]; n = RULE["shortlist"]; assert len(ok) >= n, f"only {len(ok)} aspect ratios can fly"
        write("shortlist.json", aspect_ratios=[f"{t['aspect_ratio']:g}" for t in ok[:n]], _from="results/stage3/aspect_ratios.csv")
    else:
        found, trouble = designs(SHAPE_STAGES + ("3", "3T", "3P")); found = {w: d for w, d in found.items() if 0.9 in d}; low, high = RULE["aspect_ratio_range_that_may_win"]
        ok = [t for t in save("final_choice", judge(found, trouble, [1.4, 0.9], cg)) if low <= t["aspect_ratio"] <= high]; assert ok, "no wing inside the allowed aspect ratios can fly"; least = ok[0]["CD_M1.40"]; close = [t for t in ok if t["CD_M1.40"] <= 1.02 * least]; win = min(close, key=lambda t: t["CD_M0.90"])
        write("winning_wing.json", aspect_ratio=f"{win['aspect_ratio']:g}", pivot_pct=f"{win['pivot_pct']:g}", wing=win["wing"], _from="results/stage3/final_choice.csv", _designs_within_2_percent=len(close))
