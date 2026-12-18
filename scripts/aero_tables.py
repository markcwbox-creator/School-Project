"""Turns finished SU2 runs into the lift and drag tables the mission uses.

  python scripts/aero_tables.py                     ->  results/aero/
  python scripts/aero_tables.py --runs FOLDER --out FOLDER       (used by the test)

1. Collects every CONVERGED C608 run.   2. Adds friction drag.   3. Fits a smooth curve through the tested angles (never outside them).
4. For the oblique wing, picks the sweep with the least drag at the lift needed for level flight at each speed.
   Both choices use the same engine at the same speed and height, so least drag is also least fuel flow.
"""
import argparse, csv, json, math, sys
from pathlib import Path
import numpy as np
from scipy.interpolate import CubicSpline
sys.path.insert(0, str(Path(__file__).resolve().parent))
from isa import isa
import friction

ROOT = Path(__file__).resolve().parent.parent
load = lambda p: json.loads((ROOT / p).read_text(encoding="utf-8"))
REF, FR, MIS, DES = load("config/reference_values.json"), load("config/friction.json"), load("config/mission.json"), load("config/design.json")
AREA = REF["Baseline"]["area_m2"]; w_ = ROOT / "config/winning_wing.json"
WIN = [float(load("config/winning_wing.json")[k]) for k in ("aspect_ratio", "pivot_pct")] if w_.exists() else None


def parts_for(aircraft, row, skin_total):
    out = []
    for p in FR[aircraft]:
        p = dict(p); w = DES["oblique_wing"]["area_m2"]
        if p["skin_m2"] == "wing": p["skin_m2"] = FR["wing_skin_to_area_ratio"] * w
        if p["length_m"] == "wing": p["length_m"] = math.sqrt(w / float(row["aspect_ratio"]))
        if p["skin_m2"] == "rest": p["skin_m2"] = skin_total - sum(q["skin_m2"] for q in out)
        out.append(p)
    return out


def collect(folder):
    """Every usable C608 run: one row with friction added. Coarse mesh, wing below, main test stages only."""
    rows, left_out = [], []
    for f in sorted(Path(folder).glob("*/summary.json")):
        s = json.loads(f.read_text(encoding="utf-8")); r = s["input_row"]
        if r["aircraft"] not in ("Baseline", "Oblique") or r["stage"] not in ("3", "4", "T") or r["note"].startswith("repeat") or r["mesh"] != "coarse" or r["solver"] != "Euler": continue
        if r["stage"] == "3" and [float(r["aspect_ratio"]), float(r["pivot_pct"])] != WIN: continue      # Stage 3 runs of the chosen wing are reused
        if s["status"] != "CONVERGED": left_out.append([s["run_id"], s["status"]]); continue
        m = float(r["mach"]); sweep = float(r["sweep_deg"] or 0); alt = REF["_altitude_m"][f"{m:.2f}"]; T, p, rho, a, mu = isa(alt)
        skin = s.get("aircraft_skin_m2") or json.loads((ROOT / "meshes" / s["mesh"].replace(".su2", ".json")).read_text())["aircraft_skin_m2"]
        cf = friction.drag_coefficient(parts_for(r["aircraft"], r, skin), m, T, rho * m * a / mu, AREA, sweep if r["aircraft"] == "Oblique" else 0)
        rows.append(dict(aircraft=r["aircraft"], mach=m, sweep_deg=sweep, alpha_deg=float(r["alpha_deg"]), CL=s["CL"], CD_euler=s["CD"], CD_friction=round(cf, 7), CD=s["CD"] + cf, run_id=s["run_id"]))
    return rows, left_out


def curve(rows):
    rows = sorted(rows, key=lambda r: r["alpha_deg"]); a = np.array([r["alpha_deg"] for r in rows]); assert len(a) == len(set(a)), "two runs at the same angle"
    return a, CubicSpline(a, [r["CL"] for r in rows]), CubicSpline(a, [r["CD_euler"] for r in rows]), rows[0]["CD_friction"]


def drag_at(c, lift):
    """Angle and drag coefficient at the wanted lift coefficient, or None if that needs an untested angle."""
    a, CL, CD, cf = c; fine = np.linspace(a[0], a[-1], 2001); L = CL(fine)
    if not (np.all(np.diff(L) > 0) and L[0] <= lift <= L[-1]): return None
    x = float(np.interp(lift, L, fine)); return x, float(CD(x)) + cf


def save(path, rows, names=None):
    with open(path, "w", newline="", encoding="utf-8") as f: w = csv.DictWriter(f, names or list(rows[0])); w.writeheader(); w.writerows(rows)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--runs", default=ROOT / "results/runs"); ap.add_argument("--out", default=ROOT / "results/aero"); arg = ap.parse_args()
    out = Path(arg.out); out.mkdir(parents=True, exist_ok=True); rows, left = collect(arg.runs)
    if not rows: sys.exit("no finished C608 runs yet")
    save(out / "all_points.csv", rows); (out / "left_out.csv").write_text("run_id,status\n" + "".join(",".join(x) + "\n" for x in left), encoding="utf-8")
    mass, choice = MIS["start_mass_kg"]["value"], []
    for craft in ("Baseline", "Oblique"):
        table, mine = [], [r for r in rows if r["aircraft"] == craft]
        for m in sorted({r["mach"] for r in mine}):
            T, p = isa(REF["_altitude_m"][f"{m:.2f}"])[:2]; need = mass * 9.80665 / (0.7 * p * m * m * AREA); best = None
            for sw in sorted({r["sweep_deg"] for r in mine if r["mach"] == m}):
                c = curve([r for r in mine if r["mach"] == m and r["sweep_deg"] == sw]); d = drag_at(c, need)
                row = dict(aircraft=craft, mach=m, sweep_deg=sw, CL_needed=round(need, 5), alpha_deg=d and round(d[0], 3), CD=d and round(d[1], 6), L_over_D=d and round(need / d[1], 3), result="" if d else "NO TRIM", chosen="")
                choice.append(row)
                if d and (best is None or d[1] < best[0]): best = (d[1], c, row)
            if best is None: continue
            best[2]["chosen"] = "yes"; a, CL, CD, cf = best[1]
            for x in np.linspace(a[0], a[-1], 25): table.append(dict(mach=m, alpha_deg=round(float(x), 4), CL=float(CL(x)), CD=float(CD(x)) + cf))
        if table: save(out / f"{craft}.csv", table)
    save(out / "sweep_choice.csv", choice); print(len(rows), "runs used,", len(left), "left out")
    for c in choice: print(*c.values(), sep=" | ")
