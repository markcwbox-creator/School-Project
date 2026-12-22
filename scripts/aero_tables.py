"""Turns finished SU2 runs into the lift and drag tables the mission uses.

  python scripts/aero_tables.py                     ->  results/aero/
                                                         <aircraft>.csv (tables), <aircraft>_speeds.csv (can it fly at each speed?), sweep_choice.csv, all_points.csv, left_out.csv

1. Looks up every planned Stage 4 run. A missing one stops the script. Runs that do not count are listed in left_out.csv.   2. Adds friction drag, and the drag of the control surfaces that keep the aircraft balanced (control.py).   3. Fits a smooth curve through the tested angles (never outside them).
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
ENOUGH = 3                               # usable angles a curve needs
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


def wanted():
    """Every run the tables need: Stage 4 at low resolution, or Stage 4H at a speed that Stage 2B handed over to the high resolution (swap_speed.py). The two are never mixed at one speed."""
    import run_list, swap_speed; swap = swap_speed.settings(); high = set(swap["speeds"]); out = []
    for r in run_list.rows(("experiment_matrix", "swap_runs", "added_runs")):
        if r["aircraft"] not in ("Baseline", "Oblique") or r["note"].startswith("repeat") or r["stage"] not in ("4", "4H"): continue
        if (r["stage"] == "4H") != (float(r["mach"]) in high) or (swap["largest_angle"] and float(r["alpha_deg"]) > swap["largest_angle"]): continue
        if r["stage"] == "4H" and r["solver"] != "RANS" or r["stage"] == "4" and (r["solver"], r["mesh"]) != ("Euler", MAIN): continue
        out.append(r)
    lost = high - {float(r["mach"]) for r in out}
    if lost: sys.exit(f"No high-resolution runs are planned at the swapped speeds {sorted(lost)}. Run python scripts/swap_speed.py --accept again")
    return out


def collect(folder):
    """One row for each usable run, with friction added, and the runs that were flown but do not count.
    Works from the run list, never from what happens to be in the folder: a run that was never flown, or belongs to an older wing, mesh or settings, stops everything."""
    import finished, wing_design; rows, left_out, missing = [], [], []
    for r in wanted():
        s, where, problem = finished.look_up(r, folder)
        if problem == "MESH FAILED ITS CHECKS": left_out.append(dict(wing_design.resolve(r), status=problem)); continue
        if problem: missing.append(f"{r['run_id']} ({problem})"); continue
        r = wing_design.resolve(r)
        if s["status"] != "CONVERGED": left_out.append(dict(r, status=s["status"])); continue
        m = float(r["mach"]); sweep = float(r["sweep_deg"] or 0); alt = REF["_altitude_m"][f"{m:.2f}"]; T, p, rho, a, mu = isa(alt); skin, cf, parts = None, 0.0, {}          # at high resolution friction is already inside SU2's drag
        if r["solver"] != "RANS":
            skin = finished.identity.mesh_facts(s)["aircraft_skin_m2"]; f = lambda q: friction.drag_coefficient(q, m, T, rho * m * a / mu, AREA, sweep if r["aircraft"] == "Oblique" else 0); each = parts_for(r["aircraft"], r, skin); cf = f(each)
            parts = {f"CD_friction_{q['part'].split(',')[0].replace(' ', '_')}": round(f([q]), 7) for q in each}          # extra record: friction of the wing and of the rest, separately
        rows.append(dict(aircraft=r["aircraft"], mach=m, sweep_deg=sweep, alpha_deg=float(r["alpha_deg"]), CL=s["CL"], CD_euler=s["CD"], CD_friction=round(cf, 7), CD=s["CD"] + cf, run_id=s["run_id"], beta=float(r.get("beta_deg") or 0), folder=where,
                         CY=s.get("CY"), C_roll=s.get("C_roll"), Cm=s.get("Cm"), C_yaw=s.get("C_yaw"), reynolds_per_m=round(rho * m * a / mu, 1), skin_m2=skin, solver=r["solver"], mesh=r["mesh"], **parts))
    if missing: sys.exit("The tables cannot be made. These runs are missing (sh pc/run_stage.sh 4, or sh aws/run_stage.sh 4H for swapped speeds):\n  " + "\n  ".join(missing))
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


def judge(craft, m, rows, left):
    """Every sweep at one speed. A sweep with an unusable run is never quietly treated as one that cannot fly: it is INCOMPLETE."""
    T, p = isa(REF["_altitude_m"][f"{m:.2f}"])[:2]; need = mass_of(craft) * 9.80665 / (0.7 * p * m * m * AREA); at = lambda q: q["aircraft"] == craft and float(q["mach"]) == m; out = []; sweep = lambda q: float(q["sweep_deg"] or 0)
    for sw in sorted({sweep(q) for q in rows + left if at(q)}):
        here = [q for q in rows if at(q) and sweep(q) == sw]; lost = [q for q in left if at(q) and sweep(q) == sw and not float(q["beta_deg"] or 0)]; c = curve(here) if len(here) >= ENOUGH else None; d = c and drag_at(c, need); share = share_at(here, d[0]) if d else None
        result = "INCOMPLETE" if c is None or (lost and not d) else "NO TRIM" if not d else "CANNOT BALANCE" if share > 1 else ""
        out.append((dict(aircraft=craft, mach=m, sweep_deg=sw, CL_needed=round(need, 5), alpha_deg=d and round(d[0], 3), CD=d and round(d[1], 6), L_over_D=d and round(need / d[1], 3), largest_surface_share=share if share is None else round(share, 3), angles_used=len(here), angles_left_out=len(lost), result=result, chosen=""), c))
        if result == "NO TRIM" and c[1](c[0][-1]) < need: print(f"NOTE {craft}, Mach {m:g}, sweep {sw:g}: needs more than {c[0][-1]:+g} degrees. Procedure step 66: python scripts/run_list.py add-angle RUN_ID \"reason\"")
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--runs", default=ROOT / "results/runs"); ap.add_argument("--out", default=ROOT / "results/aero"); arg = ap.parse_args()
    out = Path(arg.out); out.mkdir(parents=True, exist_ok=True)
    for old in ("Baseline.csv", "Oblique.csv", "Baseline_speeds.csv", "Oblique_speeds.csv", "sweep_choice.csv"): (out / old).unlink(missing_ok=True)      # if this stops halfway, no older table may be left for the flights to use
    rows, left = collect(arg.runs); few = lambda q: sum(x["aircraft"] == q["aircraft"] and x["mach"] == q["mach"] and x["sweep_deg"] == q["sweep_deg"] and not x["beta"] for x in rows) < ENOUGH
    with open(out / "left_out.csv", "w", newline="", encoding="utf-8") as f: csv.writer(f).writerows([["run_id", "status"]] + [[r["run_id"], r["status"]] for r in left])
    if any(few(r) for r in rows if r["aircraft"] == "Baseline" and r["mach"] == 1.4): sys.exit("The original C608 at Mach 1.40 has too few usable runs. It sets the balance point of both aircraft")
    rows = balance_all([r for r in rows if not few(r)])
    save(out / "all_points.csv", [{k: v for k, v in r.items() if k not in ("folder", "beta")} for r in rows]); choice, stop = [], []
    for craft in ("Baseline", "Oblique"):
        table, speeds = [], []
        for m in sorted({float(r["mach"]) for r in wanted() if r["aircraft"] == craft}):
            tried = judge(craft, m, rows, left); choice += [r for r, _ in tried]; good = [(r, c) for r, c in tried if not r["result"]]; results = [r["result"] for r, _ in tried]
            status = "OK" if good else "INCOMPLETE" if "INCOMPLETE" in results else "CANNOT BALANCE" if "CANNOT BALANCE" in results else "NO TRIM"; best = min(good, key=lambda t: t[0]["CD"], default=None)
            speeds.append(dict(mach=m, status=status, sweep_deg=best[0]["sweep_deg"] if best else "", sweeps_incomplete=results.count("INCOMPLETE")))
            if status == "INCOMPLETE" and m != 0.40: stop.append(f"{craft}, Mach {m:g}")                   # Mach 0.40 is reported only
            if not best: continue
            best[0]["chosen"] = "yes"; a, CL, CD, cf = best[1]
            for x in np.linspace(a[0], a[-1], 25): table.append(dict(mach=m, alpha_deg=round(float(x), 4), CL=float(CL(x)), CD=float(CD(x)) + cf))
        if table: save(out / f"{craft}.csv", table)
        save(out / f"{craft}_speeds.csv", speeds)
    save(out / "sweep_choice.csv", choice); print(len(rows), "runs used,", len(left), "left out")
    for c in choice: print(*c.values(), sep=" | ")
    for c in choice:
        if c["result"] == "INCOMPLETE": print(f"WARNING {c['aircraft']}, Mach {c['mach']:g}, sweep {c['sweep_deg']:g}: INCOMPLETE. Runs in left_out.csv do not count, so this sweep could not be judged. Report it")
    if stop:
        for f in ("Baseline.csv", "Oblique.csv"): (out / f).unlink(missing_ok=True)
        sys.exit("No tables for the flights. Unusable runs leave no sweep at: " + "; ".join(stop) + ". Fix or repeat the runs in results/aero/left_out.csv")
    import finished; finished.identity.record_inputs(out / "sweep_choice.csv", finished.summaries(("4", "4H"), arg.runs))
