"""Flies the 800-mile mission in RCAIDE and works out the fuel burned. Runs inside the container (see box.sh).

  fly.py <study> <output>                          both aircraft once, plus the extra-pivot-weight flights
  fly.py <study> <output> --monte-carlo N [--part i/k]    N random pairs of flights; part i of k for running in parallel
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
from su2_table_aerodynamics import SU2TableAerodynamics, read_table
from isa import isa

ap = argparse.ArgumentParser(); ap.add_argument("study"); ap.add_argument("out"); ap.add_argument("--monte-carlo", type=int); ap.add_argument("--part", default="1/1"); ap.add_argument("--aero", default="results/aero")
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


class Table(SU2TableAerodynamics):
    """The project's SU2 table, with lift and drag multipliers for the uncertainty study.
    While RCAIDE is still searching, its guesses may step outside the tested angles, and the edge is continued in a straight line so the
    search does not break. A FINAL answer outside the tested range is never accepted: fly() marks it OUTSIDE_TESTED_ANGLES."""
    def initialize(self, vehicle, **unused):
        machs, self.alphas, CL, CD = read_table(self.table_file); o = dict(method="linear", bounds_error=False, fill_value=None)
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
                 throttle=col(c.energy.propulsors["engine"].throttle), thrust_N=np.array(c.energy.propulsors["engine"].thrust)[:, 0], fuel_kg_s=col(c.weights.vehicle.mass_rate), speed_m_s=col(c.freestream.velocity), q_Pa=col(c.freestream.dynamic_pressure))
        q["min_throttle"] = lowest_power(np.column_stack([np.clip(q["altitude_m"], 0, 17000), q["mach"]])); q["solved"] = [s.state.numerics.mission_solver.converged is True] * len(q["mach"]); pts.append(pd.DataFrame(q))
        D = pts[-1]; F, V, t = D.thrust_N * np.cos(np.radians(D.alpha_deg)), D.speed_m_s, D.time_s; gain = np.gradient(G * D.altitude_m + V ** 2 / 2, t)
        work.append((np.trapezoid(F * V, t), np.trapezoid(D.CD * D.q_Pa * S_REF * V, t), np.trapezoid(D.mass_kg * gain, t)))
    P = pd.concat(pts); W = np.array(work).sum(0); energy_error = (W[0] - W[1] - W[2]) / W[0]
    angles = pd.read_csv(table).alpha_deg; low, high = angles.min(), angles.max()
    flag = ("NOT_SOLVED" if not P.solved.all() or not np.isfinite(P[["CL", "CD", "thrust_N"]].values).all() else "OUTSIDE_TESTED_ANGLES" if P.alpha_deg.min() < low - 1e-6 or P.alpha_deg.max() > high + 1e-6
            else "OVER_FUEL_CAPACITY" if P.mass_kg.iloc[0] - P.mass_kg.iloc[-1] > M["fuel_capacity_kg"]["value"]
            else "SPEED_LIMITED" if P.throttle.max() > 1.0 + 1e-6
            else "BELOW_ENGINE_TABLE" if (P.throttle < P.min_throttle - 1e-6).any() else "ENERGY_ERROR" if abs(energy_error) > 0.02 else "OK")
    if save: P.to_csv(OUT / f"{save}.csv", index=False)
    return dict(flag=flag, top_mach=top, fuel_kg=float(P.mass_kg.iloc[0] - P.mass_kg.iloc[-1]), minutes=float(P.time_s.iloc[-1] - P.time_s.iloc[0]) / 60, distance_miles=x / MILE, cruise_altitude_m=height, max_throttle=float(P.throttle.max()),
                min_alpha=float(P.alpha_deg.min()), max_alpha=float(P.alpha_deg.max()), energy_error=float(energy_error))


def best_flight(table, mass, deck, lift=1.0, drag=1.0, save=None):
    """Tries Mach 1.40 first, then slower, and keeps the fastest flight the engine can hold without an afterburner."""
    tried = []
    for top in M["cruise_speeds_to_try"]:
        try: r = fly(table, mass, deck, top, lift, drag, save)
        except Exception as x:
            r = dict(flag=f"CRASHED {type(x).__name__}", top_mach=top)
            if save: (OUT / f"{save}_error.txt").write_text(traceback.format_exc())
        tried.append(f"M{top}: {r['flag']}")
        if r["flag"] != "SPEED_LIMITED": break                 # only a lack of thrust may lead to a slower try; any other problem is reported as it is
    r["speed_limited"] = len(tried) > 1; r["tried"] = "; ".join(tried); return r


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
    if not arg.monte_carlo:
        deck, rows = engine_deck(scale, 1.0), []
        for craft, extra in [("Baseline", 0.0), ("Oblique", pivot["value"])] + [("Oblique", x) for x in pivot["study"]]:
            r = best_flight(tables[craft], m0 + extra, deck, save=f"{craft}_extra{extra:g}kg"); rows.append(dict(aircraft=craft, extra_mass_kg=extra, engine_scale=round(scale, 4), **r)); print(rows[-1], flush=True)
        write("missions.csv", rows)
    else:
        u = dict(M["uncertainty"]); measured = STUDY / "config/measured_errors.json"; u.update(json.loads(measured.read_text(encoding="utf-8")) if measured.exists() else {}); kind = "measured" if measured.exists() else "PLACEHOLDER"; i, k = map(int, arg.part.split("/")); rows, rng = [], np.random.default_rng(u["random_seed"])
        Z = rng.standard_normal((arg.monte_carlo, 8))                                     # all draws are made first, so splitting the work changes nothing
        for n in range(i - 1, arg.monte_carlo, k):
            z = Z[n]; deck = engine_deck(scale, 1 + u["fuel_flow_shared"] * z[0]); mass = m0 * (1 + u["mass_shared"] * z[1]); row = dict(sample=n, errors_used=kind)
            for craft, a in (("Baseline", 4), ("Oblique", 6)):
                lift = 1 + u["lift_shared"] * z[2] + u["lift_own"] * z[a]; drag = 1 + u["drag_shared"] * z[3] + u["drag_own"] * z[a + 1]
                r = best_flight(tables[craft], mass + (pivot["value"] if craft == "Oblique" else 0), deck, lift, drag)
                row.update({f"{craft}_{key}": r.get(key) for key in ("flag", "fuel_kg", "top_mach", "minutes")}, **{f"{craft}_lift": lift, f"{craft}_drag": drag})
            rows.append(row)
        write(f"monte_carlo_part{i}of{k}.csv", rows); print(len(rows), "pairs flown")
