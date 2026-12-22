"""Turns finished SU2 runs into the lift and drag tables the mission uses.

  python scripts/aero_tables.py                     ->  results/aero/
  python scripts/aero_tables.py --runs FOLDER --out FOLDER       (used by the test)

1. Collects every CONVERGED C608 run.   2. Adds friction drag, and the drag of the control surfaces that keep the aircraft balanced (control.py).   3. Fits a smooth curve through the tested angles (never outside them).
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
AREA = REF["Baseline"]["area_m2"]; MAIN = load("config/experiment.json")["main_mesh"]
mass_of = lambda craft: MIS["start_mass_kg"]["value"] + (MIS["extra_pivot_mass_kg"]["value"] if craft == "Oblique" else 0)


def parts_for(aircraft, row, skin_total):
    out = []
    for p in FR[aircraft]:
        p = dict(p); skin = DES["oblique_wing"]["wetted_area_m2"]; w = skin / FR["wing_skin_to_area_ratio"]
        if p["skin_m2"] == "wing": p["skin_m2"] = skin
        if p["length_m"] == "wing": p["length_m"] = math.sqrt(w / float(row["aspect_ratio"]))
        if p["skin_m2"] == "rest": p["skin_m2"] = skin_total - sum(q["skin_m2"] for q in out)
        out.append(p)
    return out


def collect(folder):
    """Every usable C608 run: one row with friction added. Main mesh, wing below, Stage 4 only.
    At a speed that Stage 2B handed over to the high resolution (swap_speed.py), only Stage 4H runs count. The two are never mixed at one speed."""
    import swap_speed; swap = swap_speed.settings(); high = set(swap["speeds"]); rows, left_out = [], []
    for f in sorted(Path(folder).glob("*/summary.json")):
        s = json.loads(f.read_text(encoding="utf-8")); r = s["input_row"]
        if r["aircraft"] not in ("Baseline", "Oblique") or r["note"].startswith("repeat"): continue
        if (r["stage"] != "4H" or r["solver"] != "RANS") if float(r["mach"]) in high else (r["stage"] not in ("4", "T") or r["mesh"] != MAIN or r["solver"] != "Euler"): continue
        if swap["largest_angle"] and float(r["alpha_deg"]) > swap["largest_angle"]: continue
        if s["status"] != "CONVERGED": left_out.append([s["run_id"], s["status"]]); continue
        m = float(r["mach"]); sweep = float(r["sweep_deg"] or 0); alt = REF["_altitude_m"][f"{m:.2f}"]; T, p, rho, a, mu = isa(alt)
        if r["solver"] == "RANS": cf = 0.0                                  # friction is already inside SU2's drag
        if r["solver"] != "RANS": skin = s.get("aircraft_skin_m2") or json.loads((ROOT / "meshes" / s["mesh"].replace(".su2", ".json")).read_text())["aircraft_skin_m2"]
        if r["solver"] != "RANS": cf = friction.drag_coefficient(parts_for(r["aircraft"], r, skin), m, T, rho * m * a / mu, AREA, sweep if r["aircraft"] == "Oblique" else 0)
        parts = {} if r["solver"] == "RANS" else {f"CD_friction_{q['part'].split(',')[0].replace(' ', '_')}": round(friction.drag_coefficient([q], m, T, rho * m * a / mu, AREA, sweep if r["aircraft"] == "Oblique" else 0), 7)
                                                 for q in parts_for(r["aircraft"], r, skin)}          # extra record: friction of the wing and of the rest, separately
        rows.append(dict(aircraft=r["aircraft"], mach=m, sweep_deg=sweep, alpha_deg=float(r["alpha_deg"]), CL=s["CL"], CD_euler=s["CD"], CD_friction=round(cf, 7), CD=s["CD"] + cf, run_id=s["run_id"], beta=float(r.get("beta_deg") or 0), folder=f.parent, fake=r["note"] == "FAKE",
                         CY=s.get("CY"), C_roll=s.get("C_roll"), Cm=s.get("Cm"), C_yaw=s.get("C_yaw"), reynolds_per_m=round(rho * m * a / mu, 1), skin_m2=skin if r["solver"] != "RANS" else None, solver=r["solver"], mesh=r["mesh"], **parts))
    if high:
        want = {r["run_id"] for r in csv.DictReader(open(swap_speed.RUNS, encoding="utf-8")) if r["stage"] == "4H" and not (swap["largest_angle"] and float(r["alpha_deg"]) > swap["largest_angle"])}; lost = sorted(want - {r["run_id"] for r in rows})
        if lost: sys.exit("These high-resolution runs are missing or did not finish. Run sh aws/run_stage.sh 4H and copy the results:\n  " + "\n  ".join(lost))
    return rows, left_out


def balance_all(rows):
    """Applies the balance to every condition. The original C608 goes first: it sets the balance point and measures the fin both aircraft share."""
    import control; pick = lambda craft, m, sw=None: [r for r in rows if r["aircraft"] == craft and r["mach"] == m and (sw is None or r["sweep_deg"] == sw)]; out, fin = [], {}
    cg = control.centre_of_gravity(control.Condition([r["folder"] for r in pick("Baseline", 1.4) if not r["beta"]])); speeds = sorted({r["mach"] for r in rows})
    for m in speeds:
        if not any(r["beta"] for r in pick("Baseline", m)): sys.exit(f"Mach {m}: the original C608's sideways run is missing, so balance cannot be calculated")
        q, fin[m] = control.balanced_rows(pick("Baseline", m), cg=cg); out += q
        for sw in sorted({r["sweep_deg"] for r in pick("Oblique", m)}): out += control.balanced_rows([r for r in pick("Oblique", m, sw) if not r["beta"]], fin[m], cg)[0]
    return out


def curve(rows):
    rows = sorted(rows, key=lambda r: r["alpha_deg"]); a = np.array([r["alpha_deg"] for r in rows]); assert len(a) == len(set(a)), "two runs at the same angle"
    return a, CubicSpline(a, [r["CL"] for r in rows]), CubicSpline(a, [r["CD_euler"] for r in rows]), rows[0]["CD_friction"]


def drag_at(c, lift):
    """Angle and drag coefficient at the wanted lift coefficient, or None if that needs an untested angle."""
    a, CL, CD, cf = c; fine = np.linspace(a[0], a[-1], 2001); L = CL(fine)
    if not (np.all(np.diff(L) > 0) and L[0] <= lift <= L[-1]): return None
    x = float(np.interp(lift, L, fine)); return x, float(CD(x)) + cf


def share_at(rows, alpha):
    """Largest control surface movement needed for balance at this angle, as a share of its limit. 0 for made-up test rows without pressures."""
    r = sorted(rows, key=lambda q: q["alpha_deg"]); return float(np.interp(alpha, [q["alpha_deg"] for q in r], [q.get("largest_surface_share", 0) for q in r]))


def save(path, rows, names=None):
    with open(path, "w", newline="", encoding="utf-8") as f: w = csv.DictWriter(f, names or list(dict.fromkeys(k for r in rows for k in r))); w.writeheader(); w.writerows(rows)      # every column any row has


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--runs", default=ROOT / "results/runs"); ap.add_argument("--out", default=ROOT / "results/aero"); arg = ap.parse_args()
    out = Path(arg.out); out.mkdir(parents=True, exist_ok=True); rows, left = collect(arg.runs)
    if not rows: sys.exit("no finished C608 runs yet")
    if not all(r["fake"] for r in rows): rows = balance_all(rows)             # made-up test runs have no pressures to balance
    save(out / "all_points.csv", [{k: v for k, v in r.items() if k not in ("folder", "fake", "beta")} for r in rows]); (out / "left_out.csv").write_text("run_id,status\n" + "".join(",".join(x) + "\n" for x in left), encoding="utf-8")
    choice = []
    for craft in ("Baseline", "Oblique"):
        table, mine = [], [r for r in rows if r["aircraft"] == craft]
        for m in sorted({r["mach"] for r in mine}):
            T, p = isa(REF["_altitude_m"][f"{m:.2f}"])[:2]; need = mass_of(craft) * 9.80665 / (0.7 * p * m * m * AREA); best = None
            for sw in sorted({r["sweep_deg"] for r in mine if r["mach"] == m}):
                here = [r for r in mine if r["mach"] == m and r["sweep_deg"] == sw]; c = curve(here); d = drag_at(c, need); share = share_at(here, d[0]) if d else None
                row = dict(aircraft=craft, mach=m, sweep_deg=sw, CL_needed=round(need, 5), alpha_deg=d and round(d[0], 3), CD=d and round(d[1], 6), L_over_D=d and round(need / d[1], 3), largest_surface_share=share if share is None else round(share, 3), result="NO TRIM" if not d else "CANNOT BALANCE" if share > 1 else "", chosen="")
                choice.append(row)
                if d and share <= 1 and (best is None or d[1] < best[0]): best = (d[1], c, row)
            if best is None: continue
            best[2]["chosen"] = "yes"; a, CL, CD, cf = best[1]
            for x in np.linspace(a[0], a[-1], 25): table.append(dict(mach=m, alpha_deg=round(float(x), 4), CL=float(CL(x)), CD=float(CD(x)) + cf))
        if table: save(out / f"{craft}.csv", table)
    save(out / "sweep_choice.csv", choice); print(len(rows), "runs used,", len(left), "left out")
    for c in choice: print(*c.values(), sep=" | ")
