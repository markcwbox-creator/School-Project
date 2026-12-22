"""Flies the 800-mile mission in RCAIDE and works out the fuel burned. Runs inside the container (see box.sh).

  fly.py <study> <output>                          both aircraft once, plus the extra-pivot-weight flights
  fly.py <study> <output> --sensitivity                   Stage 7: change one error at a time by +1 and -1 standard deviation
                                                           (law of propagation of uncertainty, NIST Technical Note 1297, Appendix A)
  options: --aero FOLDER (inside the study)   --table NAME

RCAIDE solves the flight. This script supplies lift, drag and engine tables and then checks every answer:
solved, inside the tables, throttle at most 100%, and thrust work equal to drag work plus energy gained.
"""
import argparse, csv, json, math, sys, traceback
from pathlib import Path
import numpy as np
import pandas as pd
sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[1] / "rcaide_su2")]
import RCAIDE
from RCAIDE.Library.Methods.Powertrain.Propulsors.Turbofan.Turbofan_Surrogate import Turbofan_Surrogate
from RCAIDE.Library.Components.Powertrain import Converters as C
from scipy.interpolate import RegularGridInterpolator
from su2_table_aerodynamics import SU2TableAerodynamics
from isa import isa

ap = argparse.ArgumentParser(); ap.add_argument("study"); ap.add_argument("out"); ap.add_argument("--sensitivity", action="store_true"); ap.add_argument("--aero", default="results/aero")
arg = ap.parse_args(); STUDY, OUT = Path(arg.study), Path(arg.out); OUT.mkdir(parents=True, exist_ok=True)
M = json.loads((STUDY / "config/mission.json").read_text(encoding="utf-8")); S_REF = json.loads((STUDY / "config/reference_values.json").read_text(encoding="utf-8"))["Baseline"]["area_m2"]
MILE, G = 1609.344, 9.80665
ENGINE = pd.read_csv(STUDY / "results/engine/engine_table.csv")
LOWEST = ENGINE.groupby(["altitude_m", "mach"])["power"].min().unstack()                # lowest solved power at each height and speed
lowest_power = RegularGridInterpolator((LOWEST.index.values, LOWEST.columns.values), LOWEST.values)


def engine_deck(scale, fuel):
    d = ENGINE[ENGINE.altitude_m <= 17000]
    deck = pd.DataFrame({"ALT m": d.altitude_m.astype(float), "XM": d.mach, "FN N": d.thrust_N * scale, "FF kg/s": d.fuel_flow_kg_s * scale * fuel, "ISA k": 0.0, "RC": 0, "throttle_fraction": d.power})
    return Turbofan_Surrogate().build(dataframe=deck)


def read_tested(path):
    """{Mach: (angles, CL, CD)}. Speeds may have been tested over different angles, for example where one more angle was added."""
    t = pd.read_csv(path); return {float(m): tuple(g.sort_values("alpha_deg")[k].values.astype(float) for k in ("alpha_deg", "CL", "CD")) for m, g in t.groupby("mach")}


def continued(x, a, v):
    """Straight lines between the tested angles. Outside them the edge line goes on, only so that RCAIDE's search does not break: tested() refuses any final answer there."""
    y = np.interp(x, a, v); lo, hi = x < a[0], x > a[-1]; y[lo] = v[0] + (x[lo] - a[0]) * (v[1] - v[0]) / (a[1] - a[0]); y[hi] = v[-1] + (x[hi] - a[-1]) * (v[-1] - v[-2]) / (a[-1] - a[-2]); return y


def tested(data, mach, alpha):
    """For every point of a flight: is the speed inside the tested speeds, and the angle inside the tested angles at the tested speeds on both sides of it?"""
    M_ = np.array(sorted(data)); speed = (mach >= M_[0] - 1e-6) & (mach <= M_[-1] + 1e-6); angle = np.ones(len(mach), bool)
    for i, (m, x) in enumerate(zip(mach, alpha)):
        beside = [k for k in M_ if abs(k - m) < 1e-6] or [M_[M_ < m].max(initial=M_[0]), M_[M_ > m].min(initial=M_[-1])]; angle[i] = all(data[k][0][0] - 1e-6 <= x <= data[k][0][-1] + 1e-6 for k in beside)
    return speed, angle


def cannot_hold(table, top):
    """The tested speeds that a flight up to Mach top needs, but at which this aircraft cannot fly level and balanced (aero_tables.py). Includes the next tested speed above top, because the table is read between the two."""
    f = Path(table); s = pd.read_csv(f.with_name(f.stem + "_speeds.csv")).sort_values("mach"); slow = min(p["mach"] for p in M["climb"] + M["descent"]); above = s.mach[s.mach >= top - 1e-6]
    if above.empty or not (s.mach <= slow + 1e-6).any(): raise SystemExit(f"{f.name}: no tested speed at or beyond Mach {top if above.empty else slow}")
    need = s[(s.mach >= s.mach[s.mach <= slow + 1e-6].max() - 1e-6) & (s.mach <= above.min() + 1e-6)]; return [f"Mach {r.mach:g}: {r.status}" for r in need.itertuples() if r.status != "OK"]


class Table(SU2TableAerodynamics):
    """The project's SU2 table, with lift and drag multipliers for the uncertainty study.
    While RCAIDE is still searching, its guesses may step outside the tested angles, and the edge is continued in a straight line so the
    search does not break. A FINAL answer outside the tested range is never accepted: fly() marks it OUTSIDE_TESTED_ANGLES or OUTSIDE_TESTED_SPEEDS."""
    def initialize(self, vehicle, **unused):
        data = read_tested(self.table_file); machs = sorted(data); self.alphas = np.unique(np.concatenate([data[m][0] for m in machs])); CL, CD = (np.array([continued(self.alphas, data[m][0], data[m][k]) for m in machs]) for k in (1, 2)); o = dict(method="linear", bounds_error=False, fill_value=None)
        self.lift_lookup, self.drag_lookup = RegularGridInterpolator((machs, self.alphas), CL, **o), RegularGridInterpolator((machs, self.alphas), CD, **o)
    def evaluate(self, segment, vehicle):
        super().evaluate(segment, vehicle); k = segment.state.conditions.aerodynamics.coefficients
        k.lift.total = k.lift.total * self.lift_factor; k.drag.total = k.drag.total * self.drag_factor


def vehicle(mass, deck):
    v = RCAIDE.Vehicle(); v.tag = "aircraft"; v.mass_properties.takeoff = v.mass_properties.max_takeoff = mass; v.reference_area = S_REF
    w = RCAIDE.Library.Components.Wings.Main_Wing(); w.tag = "main_wing"; w.areas.reference = S_REF; w.spans.projected = 9.0; w.chords.mean_aerodynamic = 8.0; w.chords.root = w.chords.tip = 8.0; w.aspect_ratio = 1.1; w.sweeps.leading_edge = 0.0; w.taper = 1.0; w.thickness_to_chord = 0.05   # RCAIDE needs a wing object; it is not used
    v.append_component(w)
    net = RCAIDE.Framework.Networks.Fuel(); line = RCAIDE.Library.Components.Powertrain.Distributors.Fuel_Line(); line.tag = "line"; line.working_fluid = RCAIDE.Library.Attributes.Propellants.Jet_A1()
    e = RCAIDE.Library.Components.Powertrain.Propulsors.Turbofan(); e.tag = "engine"; e.origin = [[0, 0, 0]]; e.working_fluid = RCAIDE.Library.Attributes.Gases.Air(); e.surrogate = deck
    for name, kind in dict(ram=C.Ram, inlet_nozzle=C.Compression_Nozzle, fan=C.Fan, low_pressure_compressor=C.Compressor, high_pressure_compressor=C.Compressor, low_pressure_turbine=C.Turbine,
                           high_pressure_turbine=C.Turbine, combustor=C.Combustor, core_nozzle=C.Expansion_Nozzle, fan_nozzle=C.Expansion_Nozzle).items():
        part = kind(); part.tag = name; setattr(e, name, part)                          # empty parts: the table replaces the engine model
    e.assigned_distributors = [["line"]]; net.propulsors.append(e); net.distributors.append(line); v.append_energy_network(net)
    return v


def analyses(v, table, lift, drag):
    an = RCAIDE.Framework.Analyses.Vehicle(); an.vehicle = v; A = RCAIDE.Framework.Analyses
    g = A.Geometry.Geometry(); g.settings.compute_fuel_volume = False; g.settings.overwrite_reference = False
    w = A.Weights.Weights(); w.settings.run_weights_analysis = False; w.settings.overwrite_operating_empty_weight = False
    t = Table(); t.table_file, t.lift_factor, t.drag_factor = str(table), lift, drag
    for a in (g, w, t, A.Energy.Energy(), A.Planets.Earth(), A.Atmospheric.US_Standard_1976()): an.append(a)
    return an


def schedule(top):
    """Climb and descent legs, cut off where they reach the cruise speed. Returns legs and the cruise height."""
    up, down, pts = [], [], M["climb"]; height = None
    for a, b in zip(pts, pts[1:]):
        if a["mach"] >= top - 1e-9: break
        f = min(1.0, (top - a["mach"]) / (b["mach"] - a["mach"])); height = a["altitude_m"] + f * (b["altitude_m"] - a["altitude_m"])
        up.append((a["altitude_m"], height, a["mach"], min(top, b["mach"]), b["climb_rate_m_s"]))
    start = (height, top)
    for d in M["descent"]:
        if d["mach"] >= start[1] - 1e-9 or d["altitude_m"] >= start[0]: continue
        down.append((start[0], d["altitude_m"], start[1], d["mach"], d["descent_rate_m_s"])); start = (d["altitude_m"], d["mach"])
    return up, down, height


LAST = {}                                                # cruise length that worked last time: a faster starting guess


def fly(table, mass, deck, top, lift=1.0, drag=1.0, save=None):
    """One flight with a given cruise Mach. The cruise length is adjusted until the whole flight is 800 miles."""
    if stuck := cannot_hold(table, top): return dict(flag="SPEED_NOT_FLYABLE", top_mach=top, not_flyable="; ".join(stuck))      # never read between speeds on both sides of a gap
    an = analyses(vehicle(mass, deck), table, lift, drag); up, down, height = schedule(top); goal = M["distance_statute_miles"]["value"] * MILE; cruise = LAST.get((str(table), top), 0.6 * goal)
    Seg = RCAIDE.Framework.Mission.Segments
    for _ in range(4):
        mis = RCAIDE.Framework.Mission.Sequential_Segments()
        def leg(kind, tag, **kw):
            s = kind(Seg.Segment()); s.tag = tag; s.analyses.extend(an)
            for k, x in kw.items(): s[k] = x
            s.flight_dynamics.force_x = s.flight_dynamics.force_z = True
            s.assigned_control_variables.throttle.active = True; s.assigned_control_variables.throttle.assigned_propulsors = [["engine"]]; s.assigned_control_variables.throttle.initial_guess_values = [[0.7]]
            s.assigned_control_variables.pitch_angle.active = True; s.assigned_control_variables.pitch_angle.initial_guess_values = [[math.radians(1.5)]]; mis.append_segment(s)
        for i, (h0, h1, m0, m1, rate) in enumerate(up): leg(Seg.Climb.Linear_Mach_Constant_Rate, f"climb_{i+1}", altitude_start=h0, altitude_end=h1, mach_number_start=m0, mach_number_end=m1, climb_rate=rate)
        leg(Seg.Cruise.Constant_Mach_Constant_Altitude, "cruise", altitude=height, mach_number=top, distance=cruise)
        for i, (h0, h1, m0, m1, rate) in enumerate(down): leg(Seg.Descent.Linear_Mach_Constant_Rate, f"descent_{i+1}", altitude_start=h0, altitude_end=h1, mach_number_start=m0, mach_number_end=m1, descent_rate=rate)
        done = mis.evaluate(); x = float(done.segments[-1].state.conditions.frames.inertial.position_vector[-1, 0] - done.segments[0].state.conditions.frames.inertial.position_vector[0, 0])
        if abs(x - goal) < 10: LAST[(str(table), top)] = cruise; break
        cruise += goal - x
        if cruise <= 0: return dict(flag="CRUISE_TOO_SHORT", top_mach=top)
    else: return dict(flag="DISTANCE_NOT_MATCHED", top_mach=top)
    pts, work = [], []
    for s in done.segments:
        c = s.state.conditions; col = lambda a: np.array(a, float)[:, 0]
        q = dict(leg=[s.tag] * len(c.freestream.mach_number), time_s=col(c.frames.inertial.time), distance_km=np.array(c.frames.inertial.position_vector)[:, 0] / 1000, altitude_m=col(c.freestream.altitude), mach=col(c.freestream.mach_number),
                 alpha_deg=np.degrees(col(c.aerodynamics.angles.alpha)), CL=col(c.aerodynamics.coefficients.lift.total), CD=col(c.aerodynamics.coefficients.drag.total), mass_kg=col(c.weights.vehicle.mass),
                 throttle=col(c.energy.propulsors["engine"].throttle), thrust_N=np.array(c.energy.propulsors["engine"].thrust)[:, 0], fuel_kg_s=col(c.weights.vehicle.mass_rate), speed_m_s=col(c.freestream.velocity), q_Pa=col(c.freestream.dynamic_pressure),
                 temperature_K=col(c.freestream.temperature), pressure_Pa=col(c.freestream.pressure), density_kg_m3=col(c.freestream.density), speed_of_sound_m_s=col(c.freestream.speed_of_sound),
                 reynolds_per_m=col(c.freestream.reynolds_number), climb_rate_m_s=-np.array(c.frames.inertial.velocity_vector, float)[:, 2], pitch_deg=np.degrees(np.array(c.frames.body.inertial_rotations, float)[:, 1]))
        q["min_throttle"] = lowest_power(np.column_stack([np.clip(q["altitude_m"], 0, 17000), q["mach"]])); q["solved"] = [s.state.numerics.mission_solver.converged is True] * len(q["mach"]); pts.append(pd.DataFrame(q))
        D = pts[-1]; F, V, t = D.thrust_N * np.cos(np.radians(D.alpha_deg)), D.speed_m_s, D.time_s; gain = np.gradient(G * D.altitude_m + V ** 2 / 2, t)
        work.append((np.trapezoid(F * V, t), np.trapezoid(D.CD * D.q_Pa * S_REF * V, t), np.trapezoid(D.mass_kg * gain, t)))
    P = pd.concat(pts); W = np.array(work).sum(0); energy_error = (W[0] - W[1] - W[2]) / W[0]
    P["L_over_D"] = P.CL / P.CD; P["lift_N"] = P.CL * P.q_Pa * S_REF; P["drag_N"] = P.CD * P.q_Pa * S_REF; P["weight_N"] = P.mass_kg * G      # extra records, not judged
    P["flight_path_deg"] = np.degrees(np.arcsin(np.clip(P.climb_rate_m_s / P.speed_m_s, -1, 1))); P["full_thrust_N"] = np.where(P.throttle > 0, P.thrust_N / P.throttle.where(P.throttle > 0, 1), np.nan)
    P["fuel_per_thrust_kg_N_s"] = P.fuel_kg_s / P.thrust_N.where(P.thrust_N > 0); P["metres_per_kg_fuel"] = P.speed_m_s / P.fuel_kg_s.where(P.fuel_kg_s > 0)
    P["lift_factor"], P["drag_factor"] = lift, drag
    speed_ok, angle_ok = tested(read_tested(table), P.mach.values, P.alpha_deg.values)
    flag = ("NOT_SOLVED" if not P.solved.all() or not np.isfinite(P[["CL", "CD", "thrust_N"]].values).all() else "OUTSIDE_TESTED_SPEEDS" if not speed_ok.all() else "OUTSIDE_TESTED_ANGLES" if not angle_ok.all()
            else "OVER_FUEL_CAPACITY" if P.mass_kg.iloc[0] - P.mass_kg.iloc[-1] > M["fuel_capacity_kg"]["value"]
            else "SPEED_LIMITED" if P.throttle.max() > 1.0 + 1e-6
            else "BELOW_ENGINE_TABLE" if (P.throttle < P.min_throttle - 1e-6).any() else "ENERGY_ERROR" if abs(energy_error) > 0.02 else "OK")
    if save: P.to_csv(OUT / f"{save}.csv", index=False); P.to_csv(OUT / f"{save}_M{top:.2f}.csv", index=False)      # the second copy keeps every speed tried
    legs = {}
    for name, L in P.groupby("leg", sort=False):
        legs.update({f"fuel_kg_{name}": float(L.mass_kg.iloc[0] - L.mass_kg.iloc[-1]), f"minutes_{name}": float(L.time_s.iloc[-1] - L.time_s.iloc[0]) / 60, f"km_{name}": float(L.distance_km.iloc[-1] - L.distance_km.iloc[0]),
                     f"mean_L_over_D_{name}": float(L.L_over_D.mean()), f"mean_throttle_{name}": float(L.throttle.mean())})
    C = P[P.leg == "cruise"]
    legs.update(start_mass_kg=float(P.mass_kg.iloc[0]), end_mass_kg=float(P.mass_kg.iloc[-1]), cruise_km=float(C.distance_km.iloc[-1] - C.distance_km.iloc[0]) if len(C) else None,
                cruise_mean_fuel_kg_s=float(C.fuel_kg_s.mean()) if len(C) else None, cruise_mean_alpha_deg=float(C.alpha_deg.mean()) if len(C) else None, lift_factor=lift, drag_factor=drag, points=len(P))
    over = P[P.throttle > 1.0 + 1e-6]                                   # where the engine would need more than full thrust (D8: reported, never enlarged)
    short = dict(thrust_short_pct=round(100 * (float(P.throttle.max()) - 1), 2), first_short_leg=over.leg.iloc[0], first_short_mach=round(float(over.mach.iloc[0]), 3),
                 first_short_altitude_m=round(float(over.altitude_m.iloc[0])), share_of_flight_short_pct=round(100 * len(over) / len(P), 1)) if len(over) else {}
    return dict(**short, flag=flag, top_mach=top, fuel_kg=float(P.mass_kg.iloc[0] - P.mass_kg.iloc[-1]), minutes=float(P.time_s.iloc[-1] - P.time_s.iloc[0]) / 60, distance_miles=x / MILE, cruise_altitude_m=height, max_throttle=float(P.throttle.max()),
                min_alpha=float(P.alpha_deg.min()), max_alpha=float(P.alpha_deg.max()), energy_error=float(energy_error), **legs)


def best_flight(table, mass, deck, lift=1.0, drag=1.0, save=None):
    """Tries Mach 1.40 first, then slower, and keeps the fastest flight the aircraft can hold: enough thrust without an afterburner, level and balanced at every speed on the way."""
    tried, first = [], {}
    for top in M["cruise_speeds_to_try"]:
        try: r = fly(table, mass, deck, top, lift, drag, save)
        except Exception as x:
            r = dict(flag=f"CRASHED {type(x).__name__}", top_mach=top)
            if save: (OUT / f"{save}_error.txt").write_text(traceback.format_exc())
        tried.append(f"M{top}: {r['flag']}" + (f" (needs {r['thrust_short_pct']}% more thrust, first at {r['first_short_leg']}, Mach {r['first_short_mach']}, {r['first_short_altitude_m']} m)" if "thrust_short_pct" in r else f" ({r['not_flyable']})" if "not_flyable" in r else ""))
        if len(tried) == 1 and "not_flyable" in r: first = {f"at_M{top}_not_flyable": r["not_flyable"]}
        if len(tried) == 1 and "thrust_short_pct" in r: first = {f"at_M{top}_{k}": r[k] for k in r if k.startswith(("thrust_short", "first_short", "share_of"))}
        if r["flag"] not in ("SPEED_LIMITED", "SPEED_NOT_FLYABLE"): break      # only a lack of thrust, or a speed the aircraft cannot hold level and balanced, may lead to a slower try; any other problem is reported as it is
    r["speed_limited"] = len(tried) > 1; r["tried"] = "; ".join(tried)
    if r["speed_limited"]: r.update(first, cannot_reach=f"CANNOT REACH Mach {M['cruise_speeds_to_try'][0]}: " + (f"fastest cruise flown Mach {r['top_mach']}" if r["flag"] == "OK" else f"no normal flight at any speed tried, down to Mach {r['top_mach']}"))
    return r


def engine_scale(table):
    """One engine size for both aircraft: the original C608 cruises at Mach 1.4 with the chosen fraction of full thrust."""
    e = M["engine_scale"]
    if e["value"] != "auto": return float(e["value"])
    last = M["climb"][-1]; p = isa(last["altitude_m"])[1]; q = 0.7 * p * last["mach"] ** 2; need = M["start_mass_kg"]["value"] * G / (q * S_REF)
    t = pd.read_csv(table); t = t[np.isclose(t.mach, last["mach"])].sort_values("CL")
    if not t.CL.min() <= need <= t.CL.max(): sys.exit("engine size: the C608 cannot hold level flight at cruise inside the tested angles")
    full = ENGINE[ENGINE.power == 1.0].pivot(index="altitude_m", columns="mach", values="thrust_N"); thrust = RegularGridInterpolator((full.index.values, full.columns.values), full.values)([[last["altitude_m"], last["mach"]]])[0]
    return float(np.interp(need, t.CL, t.CD) * q * S_REF / e["cruise_thrust_fraction"] / thrust)


def write(name, rows):
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(OUT / name, "w", newline="", encoding="utf-8") as f: w = csv.DictWriter(f, keys); w.writeheader(); w.writerows(rows)


if __name__ == "__main__":
    tables = {k: STUDY / arg.aero / f"{k}.csv" for k in ("Baseline", "Oblique")}; m0 = M["start_mass_kg"]["value"]; pivot = M["extra_pivot_mass_kg"]; scale = engine_scale(tables["Baseline"])
    print(f"engine scale {scale:.3f} (1 = NASA's engine)")
    if not arg.sensitivity:
        deck, rows = engine_deck(scale, 1.0), []
        for craft, extra in [("Baseline", 0.0), ("Oblique", pivot["value"])] + [("Oblique", x) for x in pivot["study"]]:
            r = best_flight(tables[craft], m0 + extra, deck, save=f"{craft}_extra{extra:g}kg"); rows.append(dict(aircraft=craft, extra_mass_kg=extra, engine_scale=round(scale, 4), **r)); print(rows[-1], flush=True)
        write("missions.csv", rows)
    else:
        # One input error at a time is moved by +1 and then -1 standard deviation; everything else stays at its normal value.
        # A shared error moves in both aircraft at once (the same wind-tunnel or engine error affects both); an own error moves in one aircraft only.
        u = dict(M["uncertainty"]); measured = STUDY / "config/measured_errors.json"; u.update(json.loads(measured.read_text(encoding="utf-8")) if measured.exists() else {}); kind = "measured" if measured.exists() else "PLACEHOLDER"
        INPUTS = [("fuel_flow_shared", ("Baseline", "Oblique")), ("mass_shared", ("Baseline", "Oblique")), ("lift_shared", ("Baseline", "Oblique")), ("drag_shared", ("Baseline", "Oblique")),
                  ("lift_own", ("Baseline",)), ("drag_own", ("Baseline",)), ("lift_own", ("Oblique",)), ("drag_own", ("Oblique",))]

        def flight(craft, name=None, sign=0):
            x = {k: 1.0 for k in ("fuel_flow", "mass", "lift", "drag")}
            if name: x[name.rsplit("_", 1)[0]] += sign * u[name]          # "fuel_flow_shared" moves "fuel_flow"
            r = best_flight(tables[craft], m0 * x["mass"] + (pivot["value"] if craft == "Oblique" else 0), engine_deck(scale, x["fuel_flow"]), x["lift"], x["drag"], save=f"sens_{craft}_{name or 'none'}_{'+' if sign > 0 else '-' if sign < 0 else '0'}")
            return {f"{craft}_{key}": r.get(key) for key in ("flag", "fuel_kg", "top_mach", "minutes")} | {f"{craft}_details_{key}": v for key, v in r.items() if key not in ("flag", "fuel_kg", "top_mach", "minutes")}

        normal = {**flight("Baseline"), **flight("Oblique")}; rows = [dict(input="none", aircraft_moved="none", sign=0, standard_deviation=0, errors_used=kind, **normal)]; print(rows[-1], flush=True)
        for name, crafts in INPUTS:
            for sign in (+1, -1):
                row = dict(normal)                                      # an aircraft whose inputs did not move keeps its normal flight
                for craft in crafts: row.update(flight(craft, name, sign))
                rows.append(dict(input=name, aircraft_moved="+".join(crafts), sign=sign, standard_deviation=u[name], errors_used=kind, **row)); print(rows[-1], flush=True)
        write("sensitivity.csv", rows); print(len(rows), "cases flown")
