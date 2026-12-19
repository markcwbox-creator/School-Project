"""Stage 3: picks the oblique wing. Drag includes friction and the surfaces that balance rolling and pitching. Rule (docs/12): least total drag at cruise lift, Mach 1.40; if two are within 2%, the one with less drag at Mach 0.90.
Writes results/stage3/screening.csv and config/winning_wing.json. Refuses to choose if any design is missing a finished run."""
import csv, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import aero_tables as A
from isa import isa

ROOT = A.ROOT; designs, missing = {}, []
for r in csv.DictReader(open(ROOT / "runs/planned/experiment_matrix.csv", encoding="utf-8")):
    if r["stage"] != "3" or r["aircraft"] != "Oblique": continue
    f = ROOT / "results/runs" / r["run_id"] / "summary.json"; s = json.loads(f.read_text()) if f.exists() else None
    if not s or s["status"] != "CONVERGED": missing.append(f"{r['run_id']}: {s['status'] if s else 'not run'}"); continue
    m, sw = float(r["mach"]), float(r["sweep_deg"]); T, p, rho, a, mu = isa(A.REF["_altitude_m"][f"{m:.2f}"]); skin = json.loads((ROOT / "meshes" / s["mesh"].replace(".su2", ".json")).read_text())["aircraft_skin_m2"]
    cf = A.friction.drag_coefficient(A.parts_for("Oblique", r, skin), m, T, rho * m * a / mu, A.AREA, sw)
    designs.setdefault((int(r["aspect_ratio"]), int(r["pivot_pct"])), {}).setdefault(m, []).append(dict(alpha_deg=float(r["alpha_deg"]), CL=s["CL"], CD_euler=s["CD"], CD_friction=cf, beta=0, folder=f.parent))
if missing: sys.exit("Cannot choose yet. Missing or unfinished runs:\n  " + "\n  ".join(missing))
import control
cg = control.centre_of_gravity(control.Condition([ROOT / "results/runs" / f"3_Baseline_M1.40_A{a:+g}_coarse" for a in (-2, 0, 2, 4)])); table = []
for (ar, piv), d in designs.items():
    row = dict(aspect_ratio=ar, pivot_pct=piv)
    for m in (1.40, 0.90):
        d[m] = control.balanced_rows(d[m], cg=cg)[0]; need = A.mass_of("Oblique") * 9.80665 / (0.7 * isa(A.REF["_altitude_m"][f"{m:.2f}"])[1] * m * m * A.AREA); x = A.drag_at(A.curve(d[m]), need); row[f"CD_M{m:.2f}"] = round(x[1], 6) if x else "NO TRIM"
        row[f"largest_surface_share_M{m:.2f}"] = round(A.share_at(d[m], x[0]), 3) if x else ""          # share of the control limit used at the cruise angle
    table.append(row)
(ROOT / "results/stage3").mkdir(parents=True, exist_ok=True); A.save(ROOT / "results/stage3/screening.csv", sorted(table, key=lambda r: str(r["CD_M1.40"])))
ok = [r for r in table if "NO TRIM" not in r.values() and max(r["largest_surface_share_M1.40"], r["largest_surface_share_M0.90"]) <= 1]; assert ok, "no design can hold level, balanced flight inside the tested angles and control limits. Read results/stage3/screening.csv"
least = min(r["CD_M1.40"] for r in ok); close = [r for r in ok if r["CD_M1.40"] <= 1.02 * least]; win = min(close, key=lambda r: r["CD_M0.90"])
(ROOT / "config/winning_wing.json").write_text(json.dumps(dict(aspect_ratio=win["aspect_ratio"], pivot_pct=win["pivot_pct"], _from="results/stage3/screening.csv", _designs_within_2_percent=len(close)), indent=2) + "\n", encoding="utf-8"); print("chosen:", win, "|", len(close), "design(s) within 2%")
