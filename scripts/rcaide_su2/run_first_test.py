"""Runs checks B-K of config/first_test.json. Check A (the tutorial) is run separately.

Usage: python run_first_test.py <criteria.json> <official Concorde.py> <output folder>
Writes summary.csv, every solved point of every run, and the tables used. All plain text.
"""
import csv, importlib.util, json, sys, traceback
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import RCAIDE
from RCAIDE.Framework.Core import Units
from su2_table_aerodynamics import SU2TableAerodynamics

criteria_file, tutorial_file, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
crit = json.loads(criteria_file.read_text(encoding="utf-8"))
case, tab, lim = crit["case"], crit["synthetic_table"], crit["limits"]
out.mkdir(parents=True, exist_ok=True)
G0 = 9.80665
ENGINES = ["inner_right_turbojet", "outer_right_turbojet", "outer_left_turbojet", "inner_left_turbojet"]

spec = importlib.util.spec_from_file_location("official_concorde", tutorial_file)
concorde = importlib.util.module_from_spec(spec)
spec.loader.exec_module(concorde)


def write_table(name, drag_factor):
    path = out / f"table_{name}.csv"
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["mach", "alpha_deg", "CL", "CD"])
        for m in tab["mach"]:
            for a in tab["alpha_deg"]:
                CL = 0.045 * a
                w.writerow([m, a, repr(CL), repr(drag_factor * (0.010 + 0.5 * CL**2))])
    return path


def fly(name, table, wing_scale=1.0, overwrite_reference=False):
    """Fly one cruise and return the solved points plus the settings actually used."""
    vehicle = concorde.vehicle_setup()
    vehicle.mass_properties.takeoff = case["start_mass_kg"]
    wing = vehicle.wings.main_wing
    if wing_scale != 1.0:
        for group, power in (("chords", 1), ("spans", 1), ("areas", 2)):
            for key, value in list(wing[group].items()):
                if isinstance(value, (int, float)):
                    wing[group][key] = value * wing_scale**power
    config = concorde.configs_setup(vehicle).cruise

    an = RCAIDE.Framework.Analyses.Vehicle()
    an.vehicle = config
    geometry = RCAIDE.Framework.Analyses.Geometry.Geometry()
    geometry.settings.compute_fuel_volume = False
    geometry.settings.overwrite_reference = overwrite_reference
    weights = RCAIDE.Framework.Analyses.Weights.Weights()
    weights.settings.run_weights_analysis = False
    weights.settings.overwrite_operating_empty_weight = False
    aero = SU2TableAerodynamics()
    aero.table_file = str(table)
    for a in (geometry, weights, aero, RCAIDE.Framework.Analyses.Energy.Energy(),
              RCAIDE.Framework.Analyses.Planets.Earth(),
              RCAIDE.Framework.Analyses.Atmospheric.US_Standard_1976()):
        an.append(a)

    S = RCAIDE.Framework.Mission.Segments
    seg = S.Cruise.Constant_Mach_Constant_Altitude(S.Segment())
    seg.tag = "cruise"
    seg.analyses.extend(an)
    seg.altitude = case["altitude_ft"] * Units.ft
    seg.mach_number = case["mach"]
    seg.distance = case["distance_miles"] * 1609.344
    seg.angle_of_attack = 3.0 * Units.deg      # starting guess only
    seg.flight_dynamics.force_x = True
    seg.flight_dynamics.force_z = True
    seg.assigned_control_variables.throttle.active = True
    seg.assigned_control_variables.throttle.assigned_propulsors = [ENGINES]
    seg.assigned_control_variables.pitch_angle.active = True
    mission = RCAIDE.Framework.Mission.Sequential_Segments()
    mission.append_segment(seg)
    s = mission.evaluate().segments[0]

    c, v = s.state.conditions, s.analyses.vehicle
    col = lambda x: np.array(x, dtype=float)[:, 0]
    r = dict(
        time_s=col(c.frames.inertial.time), mach=col(c.freestream.mach_number),
        alpha_deg=np.degrees(col(c.aerodynamics.angles.alpha)),
        CL=col(c.aerodynamics.coefficients.lift.total), CD=col(c.aerodynamics.coefficients.drag.total),
        q_pa=col(c.freestream.dynamic_pressure), speed_ms=col(c.freestream.velocity),
        gravity=col(c.freestream.gravity), mass_kg=col(c.weights.vehicle.mass),
        fuel_flow_kgs=col(c.weights.vehicle.mass_rate),
        thrust_n=col(c.frames.body.total_force_vector), thrust_z_n=np.array(c.frames.body.total_force_vector)[:, 2],
        throttle=col(c.energy.propulsors[ENGINES[0]].throttle),
        fuel_used_kg=col(c.energy.cumulative_fuel_consumption))
    with open(out / f"points_{name}.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f); w.writerow(r); w.writerows(zip(*[[repr(float(x)) for x in col_] for col_ in r.values()]))
    r["solved"] = s.state.numerics.mission_solver.converged is True
    # Throttle 1.0 is the takeoff rating. The in-flight limit is the design turbine temperature.
    ratio = [p.rated_takeoff_temperature_ratio for n in v.networks for p in n.propulsors]
    r["temperature_fraction"] = r["throttle"] * max(ratio)
    r["Sref"] = float(v.reference_area)
    r["wing_span"] = float(v.wings.main_wing.spans.projected)
    r["fuel"] = float(r["fuel_used_kg"][-1])
    r["settings"] = dict(
        afterburner=any(p.afterburner_active for n in v.networks for p in n.propulsors),
        pickle_reuse=bool(s.analyses.aerodynamics.settings.reuse_training_data),
        weight_estimates=bool(s.analyses.weights.settings.run_weights_analysis),
        reference_overwrite=bool(s.analyses.geometry.settings.overwrite_reference))
    return r


def flag(r):
    """The study's rule. Anything that is not clearly a normal flight gets a flag."""
    if not r["solved"] or not np.all(np.isfinite(r["CD"])):
        return "NOT_SOLVED"
    return "SPEED_LIMITED" if np.max(r["temperature_fraction"]) > lim["max_turbine_temperature_fraction"] else "NORMAL"


results, info = [], []
def check(name, passed, detail):
    results.append((name, "PASS" if passed else "FAIL", detail))

rel = lambda a, b: abs(a - b) / abs(b)
def attempt(name, *args, **kw):
    try:
        r = fly(name, *args, **kw)
        info.append((name, flag(r), r["fuel"], float(np.max(r["throttle"])), float(np.max(r["temperature_fraction"])), r["Sref"], r["wing_span"]))
        return r
    except Exception as e:
        (out / f"error_{name}.txt").write_text(traceback.format_exc(), encoding="utf-8")
        info.append((name, f"CRASHED: {type(e).__name__}: {str(e)[:150]}", "", "", "", "", ""))
        return None

t1, t110, t4 = write_table("normal", 1.0), write_table("drag_plus_10pct", 1.1), write_table("drag_x4", 4.0)
n = attempt("normal", t1)
again = attempt("repeat", t1)
wrong = attempt("wrong_wing", t1, wing_scale=1.5)
drag = attempt("drag_plus_10pct", t110)
trap = attempt("wrong_wing_overwrite_on", t1, wing_scale=1.5, overwrite_reference=True)
hard = attempt("drag_x4", t4)
over = attempt("drag_plus_35pct", write_table("drag_plus_35pct", 1.35))

if n is None:
    for k in crit["checks"]:
        if not k.startswith("A_"): check(k, False, "normal case crashed")
else:
    ok = flag(n) == "NORMAL"
    inside = n["alpha_deg"].min() >= min(tab["alpha_deg"]) and n["alpha_deg"].max() <= max(tab["alpha_deg"])
    check("B_normal_solved", ok and inside, f"flag {flag(n)}; turbine temperature {100*n['temperature_fraction'].max():.1f}% of limit; angle {n['alpha_deg'].min():.2f} to {n['alpha_deg'].max():.2f} deg")
    # separate lookup: read the file again, use numpy only
    rows = [r for r in csv.DictReader(open(t1, encoding="utf-8")) if float(r["mach"]) == case["mach"]]
    A, L, Dr = (np.array([float(r[k]) for r in rows]) for k in ("alpha_deg", "CL", "CD"))
    dL = np.max(np.abs(np.interp(n["alpha_deg"], A, L) - n["CL"])); dD = np.max(np.abs(np.interp(n["alpha_deg"], A, Dr) - n["CD"]))
    check("C_table_match", max(dL, dD) <= lim["table_match_abs"], f"largest difference CL {dL:.2e}, CD {dD:.2e}")
    # separate force balance in wind axes; level flight, thrust along body x and z
    a = np.radians(n["alpha_deg"]); W = n["mass_kg"] * n["gravity"]
    Lf, Df = n["CL"] * n["q_pa"] * n["Sref"], n["CD"] * n["q_pa"] * n["Sref"]
    ex = np.max(np.abs(n["thrust_n"]*np.cos(a) + n["thrust_z_n"]*np.sin(a) - Df) / Df)
    ez = np.max(np.abs(Lf + n["thrust_n"]*np.sin(a) - n["thrust_z_n"]*np.cos(a) - W) / W)
    check("D_force_balance", ok and max(ex, ez) <= lim["force_balance_rel"], f"largest error: thrust-drag {ex:.2e}, lift-weight {ez:.2e}")
    loss = n["mass_kg"][0] - n["mass_kg"][-1]
    mid = lambda x: np.trapezoid(x, n["time_s"]) / (n["time_s"][-1] - n["time_s"][0])
    tsfc = mid(n["fuel_flow_kgs"]) / mid(n["thrust_n"]); LD = mid(Lf) / mid(Df)
    breguet = n["mass_kg"][0] * (1 - np.exp(-case["distance_miles"]*1609.344 * tsfc * G0 / (mid(n["speed_ms"]) * LD)))
    e1, e2 = rel(n["fuel"], loss), rel(n["fuel"], breguet)
    check("E_fuel_two_ways", ok and e1 <= lim["fuel_vs_mass_change_rel"] and e2 <= lim["fuel_vs_breguet_rel"], f"RCAIDE {n['fuel']:.1f} kg; mass loss {loss:.1f} kg; Breguet {breguet:.1f} kg ({100*e2:.2f}% apart)")
    good = lambda r: r is not None and flag(r) == "NORMAL"
    d = rel(wrong["fuel"], n["fuel"]) if wrong else float("nan")
    grew = bool(wrong) and rel(wrong["wing_span"], 1.5 * n["wing_span"]) < 0.01
    check("F_wrong_wing_ignored", good(wrong) and grew and d <= lim["wrong_wing_fuel_change_rel"], f"fuel change {d:.2e}; RCAIDE wing span {n['wing_span']:.2f} -> {wrong['wing_span'] if wrong else float('nan'):.2f} m")
    d = rel(drag["fuel"], n["fuel"]) if drag else float("nan")
    check("G_trap_drag", drag is not None and drag["solved"] and d >= lim["drag_plus_10pct_min_fuel_change_rel"], f"fuel change {100*d:.2f}% (needs at least 5%)")
    d = rel(trap["fuel"], n["fuel"]) if trap else float("nan")
    check("H_trap_reference", trap is not None and trap["solved"] and d > lim["wrong_wing_fuel_change_rel"], f"fuel change {100*d:.2f}%; reference area {n['Sref']:.1f} -> {trap['Sref'] if trap else float('nan'):.1f} m2")
    check("I_impossible_speed", hard is not None and flag(hard) != "NORMAL", f"flag {flag(hard) if hard else 'CRASHED'}; throttle max {np.max(hard['throttle']) if hard else float('nan'):.3f}")
    check("L_limit_is_sharp", good(drag) and over is not None and flag(over) == "SPEED_LIMITED",
          "; ".join(f"{k}: {flag(x)} at {100*np.max(x['temperature_fraction']):.1f}% of limit" if x else f"{k}: crashed" for k, x in (("+10% drag", drag), ("+35% drag", over))))
    check("J_settings", not any(n["settings"].values()), str(n["settings"]))
    d = rel(again["fuel"], n["fuel"]) if again else float("nan")
    check("K_repeatable", good(again) and d <= lim["repeat_run_rel"], f"fuel change {d:.2e}")

with open(out / "summary.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f); w.writerow(["check", "result", "detail"]); w.writerows(results)
with open(out / "runs.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f); w.writerow(["run", "flag", "fuel_kg", "max_throttle", "max_turbine_temperature_fraction", "reference_area_m2", "rcaide_wing_span_m"]); w.writerows(info)
for r in info: print("RUN ", *r, sep=" | ")
for r in results: print(*r, sep=" | ")
sys.exit(0 if all(r[1] == "PASS" for r in results) else 1)
