"""Makes the engine table: thrust and fuel flow against speed, altitude and power. Then checks it.

A mixed-flow turbofan, like NASA's concept engine: fan -> split -> compressor -> burner -> two turbines -> mixer -> nozzle.
Method: matching of engine parts, the approach of Koenig & Fishbach (1972), NASA TN D-6552 (free), but simpler.
Part efficiencies stay constant; both turbines stay choked; nozzle throat and mixer openings keep their size.
Usage: python scripts/engine_table.py   ->  results/engine/
"""
import csv, json, math, sys
from functools import lru_cache
from pathlib import Path
import numpy as np
from scipy.optimize import brentq, root
sys.path.insert(0, str(Path(__file__).resolve().parent))
from isa import isa

ROOT = Path(__file__).resolve().parent.parent
CFG = json.loads((ROOT / "config/engine.json").read_text(encoding="utf-8")); N, A = CFG["nasa"], CFG["assumed_PROPOSED"]
DATA = json.loads((ROOT / "engine/nasa_gas_data.json").read_text(encoding="utf-8"))["gases"]
RU, LBF, SFC = 8.314462618, 4.4482216, 3600 * 9.80665          # SFC turns kg/s per N into lb/hr per lb
T_GRID = np.arange(200.0, 2400.5, 0.5)
INTAKE = {"which": "standard"}        # "standard" while matching and checking against NASA's and MIT's engines, "C608" for the table the flights use (D19)
C608 = CFG["c608_intake"]


def recovery(mach):
    """Share of the total pressure the intake keeps. Standard: the military formula NASA Glenn gives. C608: NASA's wind-tunnel measurement of the
    real C608 intake (Castner et al., 2018), straight lines between the measured points. Never used outside the measured Mach range."""
    if INTAKE["which"] == "standard": return 1.0 if mach <= 1 else 1 - 0.075 * (mach - 1) ** 1.35
    m, v = zip(*C608["mach_recovery"]); assert m[0] <= mach <= m[-1], f"Mach {mach} is outside the measured C608 intake data"
    return float(np.interp(mach, m, v))


def species(g):
    """Enthalpy and entropy (per mol) on the temperature grid, from NASA's 9-number fits."""
    T, out = T_GRID, []
    for c in ("coeffs_200_1000K", "coeffs_1000_6000K"):
        a = DATA[g][c]; k = range(5)
        h = -a[0] / T + a[1] * np.log(T) + sum(a[2 + i] * T ** (i + 1) / (i + 1) for i in k) + a[7]
        s = -a[0] / (2 * T * T) - a[1] / T + a[2] * np.log(T) + sum(a[2 + i] * T ** i / i for i in range(1, 5)) + a[8]
        out.append((h * RU, s * RU))
    return np.where(T < 1000, out[0], out[1])


AIR = {"N2": 0.78084, "O2": 0.20946, "Ar": 0.00934, "CO2": 0.00036}                      # dry air, by volume
W = {g: DATA[g]["weight_g_per_mol"] / 1000 for g in DATA}; W_AIR = sum(x * W[g] for g, x in AIR.items())
BURN = {"CO2": 12.0, "H2O": 11.5, "O2": -17.75}; W_FUEL = 12 * 0.012011 + 23 * 0.00100794   # C12H23 burned completely
air_hs = sum(x * species(g) for g, x in AIR.items()) / W_AIR; burn_hs = sum(x * species(g) for g, x in BURN.items()) / W_FUEL
R_AIR, R_BURN = RU / W_AIR, sum(BURN.values()) * RU / W_FUEL


class Gas:
    """Air plus f kg of burned fuel per kg of air. Enthalpy is counted from 298.15 K."""
    def __init__(g, f):
        h, s = (air_hs + f * burn_hs) / (1 + f); g.hT, g.sT, g.R = h - np.interp(298.15, T_GRID, h), s, (R_AIR + f * R_BURN) / (1 + f)
    def h(g, T): return np.interp(T, T_GRID, g.hT)
    def T(g, h): return np.interp(h, g.hT, T_GRID)
    def s(g, T): return np.interp(T, T_GRID, g.sT)
    def gamma(g, T): cp = (g.h(T + 5) - g.h(T - 5)) / 10; return cp / (cp - g.R)
    def squeeze(g, T, ratio, eff): return np.interp(g.s(T) + g.R * np.log(ratio) / eff, g.sT, T_GRID)      # compressor
    def expand(g, T, ratio, eff): return np.interp(g.s(T) - g.R * np.log(ratio) * eff, g.sT, T_GRID)       # turbine, ratio > 1


@lru_cache(maxsize=4096)
def gas(f): return Gas(f)


def flow_per_area(g, T, P, M):
    """kg/s per m2 for total temperature T, total pressure P and Mach M."""
    k = g.gamma(T); return P * M * math.sqrt(k / (g.R * T)) * (1 + (k - 1) / 2 * M * M) ** (-(k + 1) / (2 * (k - 1)))


def static_ratio(g, T, M): k = g.gamma(T); return (1 + (k - 1) / 2 * M * M) ** (-k / (k - 1))


def port_mach(g, T, P, w, area):
    """Subsonic Mach number that passes w through the area (close to 1 if it does not fit)."""
    f = lambda M: flow_per_area(g, T, P, M) * area - w
    return brentq(f, 1e-6, 1.0, xtol=1e-12) if f(1.0) > 0 else 1.0 + 1e-3 * (w / (flow_per_area(g, T, P, 1.0) * area) - 1)


def burn(T3, T4):
    """Fuel-to-air ratio that heats air from T3 to T4."""
    need = lambda f: (1 + f) * gas(f).h(T4) - gas(0.0).h(T3) - f * A["fuel_heating_MJ_per_kg"] * 1e6 * A["burner_efficiency"]
    return brentq(need, 0.0, 0.06, xtol=1e-9)


def cycle(x, outside, T4, e, size=None):
    """Runs the engine once for guesses x. Returns the six mismatches and the results."""
    fpr, cpr, bpr, w2, hp_ratio, lp_ratio = x; mach, Ts, ps = outside; air = gas(0.0)
    V0 = mach * math.sqrt(1.4 * R_AIR * Ts); T2 = air.T(air.h(Ts) + V0 * V0 / 2)
    P2 = ps * math.exp((air.s(T2) - air.s(Ts)) / R_AIR) * recovery(mach)
    T21, P21 = air.squeeze(T2, fpr, e["squeeze"]), P2 * fpr; T3, P3 = air.squeeze(T21, cpr, e["squeeze"]), P21 * cpr
    core = w2 / (1 + bpr); c1, c2 = e["cool"], e["cool2"]; f = burn(T3, T4); fuel = core * (1 - c1 - c2) * f
    P4 = P3 * A["burner_pressure"]
    w41 = core * (1 - c2) + fuel; g41 = gas(round(fuel / (core * (1 - c2)), 7))                # first cooling air rejoins before the turbine
    h41 = (core * (1 - c1 - c2) * (1 + f) * gas(round(f, 7)).h(T4) + core * c1 * air.h(T3)) / w41; T41 = g41.T(h41)
    T45 = g41.expand(T41, hp_ratio, A["turbine_efficiency"]); P45 = P4 / hp_ratio
    w5 = core + fuel; g5 = gas(round(fuel / core, 7)); T45m = g5.T((w41 * g41.h(T45) + core * c2 * air.h(T3)) / w5)
    T5 = g5.expand(T45m, lp_ratio, A["turbine_efficiency"]); P5 = P45 / lp_ratio
    hp = w41 * (h41 - g41.h(T45)) * A["shaft_efficiency"] / (core * (air.h(T3) - air.h(T21))) - 1
    lp = w5 * (g5.h(T45m) - g5.h(T5)) * A["shaft_efficiency"] / (w2 * (air.h(T21) - air.h(T2))) - 1
    by, P16, P56 = w2 - core, P21 * e["duct"], P5 * e["duct"]
    now = dict(hpt=w41 * math.sqrt(g41.R * T41) / P4, lpt=w5 * math.sqrt(g5.R * T45m) / P45)
    if size is None:                                       # design point: choose the openings
        M16 = A["bypass_port_mach"]; ps_mix = P16 * static_ratio(air, T21, M16)
        M56 = brentq(lambda M: P56 * static_ratio(g5, T5, M) - ps_mix, 1e-3, 0.999)
        now.update(a16=by / flow_per_area(air, T21, P16, M16), a56=w5 / flow_per_area(g5, T5, P56, M56)); size_ = now
    else:
        size_ = size; M16, M56 = port_mach(air, T21, P16, by, size["a16"]), port_mach(g5, T5, P56, w5, size["a56"])
    s16, s56 = P16 * static_ratio(air, T21, M16), P56 * static_ratio(g5, T5, M56)
    # mixer: mass, energy and momentum are conserved in a duct of constant area
    w6 = w5 + by; g6 = gas(round(fuel / w2, 7)); T6 = g6.T((w5 * g5.h(T5) + by * air.h(T21)) / w6); area = size_["a16"] + size_["a56"]
    push = s16 * size_["a16"] * (1 + air.gamma(T21) * M16 ** 2) + s56 * size_["a56"] * (1 + g5.gamma(T5) * M56 ** 2)
    k6 = g6.gamma(T6); G = lambda M: push / (area * (1 + k6 * M * M)) / static_ratio(g6, T6, M)         # total pressure at Mach M
    top = flow_per_area(g6, T6, G(1.0), 1.0) * area
    M6 = brentq(lambda M: flow_per_area(g6, T6, G(M), M) * area - w6, 1e-4, 1.0) if top > w6 else 1.0
    P6 = G(M6); npr = P6 / ps; k = g6.gamma(T6); Mt = min(1.0, math.sqrt(max(1e-9, 2 / (k - 1) * (npr ** ((k - 1) / k) - 1))))
    throat = w6 / flow_per_area(g6, T6, P6, Mt)
    if size is None: now["throat"] = throat
    V9 = math.sqrt(max(0.0, 2 * (g6.h(T6) - g6.h(g6.expand(T6, max(npr, 1.0), 1.0)))))                  # full expansion (variable flaps)
    # Anchor: thrust is cut by the factor that makes cruise fuel use equal NASA's; no cut up to Mach 0.5, straight line between.
    anchor = 1 - (1 - e["anchor"]) * min(max((mach - 0.5) / (N["mach"] - 0.5), 0.0), 1.0)
    thrust = (w6 * V9 * A["nozzle_thrust_coefficient"] - w2 * V0) * anchor
    miss = [hp, lp] + ([] if size is None else [now["hpt"] / size["hpt"] - 1, now["lpt"] / size["lpt"] - 1, s16 / s56 - 1, throat / size["throat"] - 1])
    return miss, dict(thrust=thrust, fuel=fuel, T2=T2, T3=T3, T41=T41, npr=npr, er=P16 / P56, opr=fpr * cpr, bpr=bpr, fpr=fpr, air=w2, size=now)


def design():
    """Sizes the engine at NASA's cruise point and finds the losses NASA's table implies."""
    T, p = isa(N["altitude_ft"] * 0.3048)[:2]; outside = (N["mach"], T, p); T4 = N["burner_R"] / 1.8
    def run(v):
        e = dict(squeeze=v[0], cool2=v[1], duct=v[2], cool=v[3], anchor=v[7]); x = [N["fan_pressure_ratio"], N["compressor_pressure_ratio"], N["bypass_ratio"], v[4], v[5], v[6]]
        miss, r = cycle(x, outside, T4, e)
        return e, x, r, miss + [r["T3"] / (N["compressor_exit_R"] / 1.8) - 1, r["T41"] / (N["turbine_inlet_R"] / 1.8) - 1, r["er"] / N["extraction_ratio"] - 1,
                                r["npr"] / N["nozzle_pressure_ratio"] - 1, r["thrust"] / (N["thrust_lbf"] * LBF) - 1,
                                r["fuel"] / r["thrust"] * SFC / N["fuel_per_thrust"] - 1]
    s = root(lambda v: run(v)[3], [0.88, 0.12, 0.97, 0.07, 60.0, 3.2, 3.6, 0.9], method="lm"); assert np.abs(run(s.x)[3]).max() < 1e-6, f"design point not solved: {run(s.x)[3]}"
    e, x, r, _ = run(s.x); return e, x, r


def operate(engine, mach, Ts, ps, T4, start):
    """Runs the sized engine anywhere. Returns results, or None if no balanced state exists."""
    e, _, d = engine
    def miss(v):
        try: return cycle(np.exp(v), (mach, Ts, ps), T4, e, d["size"])[0]
        except (ValueError, ZeroDivisionError, OverflowError): return [10.0] * 6
    s = root(miss, np.log(start), method="hybr", options=dict(xtol=1e-9))
    if np.abs(miss(s.x)).max() > 1e-5: return None, None
    return cycle(np.exp(s.x), (mach, Ts, ps), T4, e, d["size"])[1], np.exp(s.x)


def reach(engine, mach, Ts, ps, T4):
    """Walks from the design point to the wanted point in small steps, so the solver always starts close."""
    _, x, d = engine; T0, p0 = isa(N["altitude_ft"] * 0.3048)[:2]; a, b = np.array([N["mach"], T0, math.log(p0), N["burner_R"] / 1.8]), np.array([mach, Ts, math.log(ps), T4])
    for n in (8, 40):
        v, r = np.array(x, float), None; last = math.log(p0)
        for t in np.linspace(0, 1, n + 1)[1:]:
            m, T, lp, t4 = a + (b - a) * t; guess = v.copy(); guess[3] *= math.exp(lp - last); last = lp
            r, new = operate(engine, m, T, math.exp(lp), t4, guess)
            if r is None: break
            v = new
        if r: return r, v
    return None, None


if __name__ == "__main__":
    out = ROOT / "results/engine"; out.mkdir(parents=True, exist_ok=True); engine = design(); e, x, d = engine; k = CFG["checks"]; report = []
    print("losses found from NASA's table:", {a: round(b, 4) for a, b in e.items()}, "| airflow", round(d["air"], 1), "kg/s")
    ok = lambda diff, lim: "PASS" if abs(diff) <= lim else "FAIL"
    for q in k["points"]:
        T, p = isa(q["altitude_m"])[:2]; r, _ = reach(engine, q["mach"], T + q["hotter_by_K"], p, q["burner_R"] / 1.8)
        if r is None: report.append([q["name"], "no solution", "", "", "FAIL"]); continue
        s, F = r["fuel"] / r["thrust"] * SFC, r["thrust"] / LBF
        report.append([q["name"] + ": fuel per thrust", round(s, 4), q["sfc"], round(s / q["sfc"] - 1, 4), "input" if q.get("was_input") else ok(s / q["sfc"] - 1, k["sfc_tolerance"])])
        report.append([q["name"] + ": thrust lbf", round(F), q["thrust_lbf"], round(F / q["thrust_lbf"] - 1, 4), "input" if q.get("was_input") else ok(F / q["thrust_lbf"] - 1, k["thrust_tolerance"])])
        print(q["name"], {a: round(float(r[a]), 3) for a in ("bpr", "fpr", "opr", "er", "npr")}, "T3", round(r["T3"] * 1.8), "R")
    limit = lambda T2: N["burner_R"] / 1.8 * min(1.0, T2 / d["T2"])
    rows, bad = [], []; INTAKE["which"] = "C608"                 # the table behind the real C608 intake (D19)
    for alt in CFG["grid"]["altitude_m"]:
        T, p = isa(alt)[:2]
        for m in CFG["grid"]["mach"]:
            top = limit(T * (1 + 0.2 * m * m)); v = None
            for w in CFG["grid"]["power"]:
                r = None
                if v is not None: r, new = operate(engine, m, T, p, top * w, v)
                if r is None: r, new = reach(engine, m, T, p, top * w)
                if r is None or r["thrust"] <= 0: bad.append([alt, m, w]); v = None; continue
                v = new; rows.append([alt, m, w, round(r["thrust"], 2), round(r["fuel"], 6), round(top * w, 1)] + [round(float(r[k]), 5) for k in ("T2", "T3", "T41", "npr", "er", "opr", "bpr", "fpr", "air")])      # the last nine are extra records, not used by the flights
    for name, head, data in (("engine_table.csv", ["altitude_m", "mach", "power", "thrust_N", "fuel_flow_kg_s", "burner_K", "intake_total_K", "compressor_exit_K", "turbine_inlet_K", "nozzle_pressure_ratio", "bypass_to_core_pressure_ratio", "overall_pressure_ratio", "bypass_ratio", "fan_pressure_ratio", "airflow_kg_s"], rows), ("engine_table_unsolved.csv", ["altitude_m", "mach", "power"], bad)):
        with open(out / name, "w", newline="", encoding="utf-8") as fh: c = csv.writer(fh); c.writerow(head); c.writerows(data)
    INTAKE["which"] = "standard"                                  # the MIT check compares engines with the same standard intake
    # MIT's table stops at Mach 0.5. Compare fuel per thrust at the same fraction of full thrust.
    mit = [{a: float(b) for a, b in r.items()} for r in csv.DictReader(open(ROOT / "engine/mit_stca/engine_deck_stca.csv"))]; diff = []
    for z in (0.0, 1499.9208, 2999.8416, 4499.7624):
        T, p = isa(z)[:2]
        for m in (0.0, 0.25, 0.5):
            sel = [r for r in mit if abs(r["z [m]"] - z) < 1 and abs(r["M_0 [-]"] - m) < 1e-6]; full = next(r["Fn [N]"] for r in sel if abs(r["T/TMAX [-]"] - 1) < 1e-6)
            c = [(r["thrust"], r["fuel"]) for w in np.arange(1.0, 0.64, -0.05) for r in [reach(engine, m, T, p, limit(T * (1 + .2 * m * m)) * w)[0]] if r]
            F, f = np.array(c)[::-1].T
            for r in sel:
                part = r["Fn [N]"] / full
                if 0.5 <= part <= 1 and part * F[-1] >= F[0]: diff.append([z, m, round(part, 3), np.interp(part * F[-1], F, f / F) * SFC, r["Wf [kg/s]"] / r["Fn [N]"] * SFC])
    D = np.array(diff); E = D[:, 3] / D[:, 4] - 1
    report.append([f"MIT table, {len(D)} points at 50-100% thrust: mean size of fuel-per-thrust difference", round(float(np.abs(E).mean()), 4), 0, round(float(E.mean()), 4), ok(np.abs(E).mean(), k["mit_mean_sfc_tolerance"])])
    with open(out / "engine_checks.csv", "w", newline="", encoding="utf-8") as fh: c = csv.writer(fh); c.writerow(["check", "this table", "published", "fraction difference", "result"]); c.writerows(report)
    print(len(rows), "points solved,", len(bad), "unsolved")
    for r in report: print(*r, sep=" | ")
    if any(r[-1] == "FAIL" for r in report): sys.exit("ENGINE TABLE: FAIL. No flight may use it")
