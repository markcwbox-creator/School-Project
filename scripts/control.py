"""Balance and automatic control of every aircraft, from the SU2 results. The same rules are used for each.

  python scripts/control.py            design points in config/control.json  ->  results/control/
  python scripts/control.py --pilot    the personal computer's pilot runs   ->  results/control_pilot/

1. Forces and turning effects come from the pressures SU2 saved, added up triangle by triangle.
2. How they change with angle of attack and sideslip comes from runs at neighbouring angles.
3. Turning rates and control surfaces are ESTIMATED from the same runs: a rotating aircraft meets the air at a slightly different angle at
   each place, and a deflected surface acts like the same surface at a different angle. No extra simulations are needed, but this ignores
   how parts disturb each other. The control margins are therefore also tested with every estimate wrong by up to 20%.
4. balance() finds the surface deflections that stop the aircraft turning, and the drag they cost. aero_tables.py adds that drag.
"""
import csv, json, math, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import finished, identity, su2_output, control_design as D
from isa import isa

ROOT = D.ROOT; CFG = D.CFG; load = lambda p: json.loads((ROOT / p).read_text(encoding="utf-8"))
REF, MIS, DES, RULE = load("config/reference_values.json"), load("config/mission.json"), load("config/design.json"), CFG["pass_rules"]
S = REF["Baseline"]["area_m2"]; G = 9.80665; FLIP = np.array([-1.0, 1.0, -1.0])     # SU2: back, right, up  ->  flight mechanics: forward, right, down
SURFACES = ("tail_left", "tail_right", "aileron_left", "aileron_right", "rudder"); LIMIT = math.radians(CFG["limits"]["deflection_deg"])
_solid = {}


def shape_inertia(s):
    """Centre and turning inertia of the whole skin, per kilogram, as if the weight were spread evenly inside it."""
    mesh = s["mesh_sha256"]
    if mesh in _solid: return _solid[mesh]
    lines = identity.flown_mesh(s).read_text().split("\n"); k = next(i for i, l in enumerate(lines) if l.startswith("NPOIN=")); n = int(lines[k].split("=")[1].split()[0])
    P = np.array([l.split()[:3] for l in lines[k + 1:k + 1 + n]], float); tri = []
    for i, l in enumerate(lines):
        if l.startswith("MARKER_TAG=") and "FARFIELD" not in l: m = int(lines[i + 1].split("=")[1]); tri += [x.split()[1:4] for x in lines[i + 2:i + 2 + m]]
    X = P[np.array(tri, int)]; v = np.einsum("ij,ij->i", X[:, 0], np.cross(X[:, 1], X[:, 2])) / 6; V = v.sum(); c = (v[:, None] * X.sum(1) / 4).sum(0) / V
    Y = X - c; v = np.einsum("ij,ij->i", Y[:, 0], np.cross(Y[:, 1], Y[:, 2])) / 6; t = Y.sum(1); C = sum(np.einsum("i,ij,ik->jk", v, Y[:, a], Y[:, a]) for a in range(3)) + np.einsum("i,ij,ik->jk", v, t, t)
    C = C / 20 / V * np.outer(FLIP, FLIP); _solid[mesh] = (c, np.trace(C) * np.eye(3) - C, abs(V)); return _solid[mesh]


def inertia(aircraft, s, cg):
    """Mass and inertia tensor (flight-mechanics axes). The pivot's extra weight is a point at the pivot."""
    c, per_kg, _ = shape_inertia(s); m = MIS["start_mass_kg"]["value"]; I = m * per_kg
    if aircraft == "Oblique":
        e = MIS["extra_pivot_mass_kg"]["value"]; h = identity.mesh_facts(s)["wing_height_m"]; r = (np.array([DES["oblique_wing"]["pivot_station_m_from_nose"], 0, h]) - cg) * FLIP; I = I + e * (r @ r * np.eye(3) - np.outer(r, r)); m += e
    return m, I


def flap(fraction, mach):
    """How much a back-edge flap does compared with turning the whole surface. Below Mach 1: thin-airfoil theory. Above: flap length / chord."""
    if mach >= 1: return fraction
    h = math.acos(2 * fraction - 1); return 1 - (h - math.sin(h)) / math.pi


class Condition:
    """One aircraft at one speed and sweep. folders = runs at different angles of attack; side = the run with air from the side."""
    def __init__(self, folders, side=None, fin_from=None):
        runs = sorted((su2_output.read(f) for f in folders), key=lambda d: float(d["s"]["input_row"]["alpha_deg"])); r = runs[0]["s"]["input_row"]; assert len(runs) > 1, "balance needs at least two angles"
        self.aircraft, self.mach, self.sweep, self.mesh = r["aircraft"], float(r["mach"]), math.radians(float(r["sweep_deg"] or 0)), runs[0]["s"]["mesh"]; self.row, self.summary = r, runs[0]["s"]; self.facts = identity.mesh_facts(self.summary) if r["aircraft"] == "Oblique" else {}
        assert all(d["s"]["mesh_sha256"] == runs[0]["s"]["mesh_sha256"] for d in runs), "the runs use different meshes"
        self.alpha = np.radians([float(d["s"]["input_row"]["alpha_deg"]) for d in runs]); self.F = np.array([d["force"] for d in runs]); X = runs[0]["P"][runs[0]["tri"]["BODY"]]; self.c = X.mean(1)
        self.slope = np.gradient(self.F, self.alpha, axis=0); self.T, self.p, self.rho, self.a, _ = isa(REF["_altitude_m"][f"{self.mach:.2f}"]); self.V = self.mach * self.a; self.q = 0.5 * self.rho * self.V ** 2
        self.side = None
        if side:
            d = su2_output.read(side); b = math.radians(float(d["s"]["input_row"]["beta_deg"])); same = int(np.argmin(abs(self.alpha - math.radians(float(d["s"]["input_row"]["alpha_deg"])))))
            assert d["s"]["mesh_sha256"] == runs[0]["s"]["mesh_sha256"], "the sideways run uses another mesh"
            # SU2's positive angle blows air towards the right wing (+y). Flight mechanics calls air FROM the right positive, so the sign changes.
            self.side = -(d["force"] - self.F[same]) / b; fin = self.part("fin"); assert self.side[fin, 1].sum() < 0, "the fin is pushed against the wind: check the sign"
        self.fin_slope = self.side[self.part("fin")] if side else None; self.fin_c = self.c[self.part("fin")]
        if fin_from is not None: self.fin_slope, self.fin_c = fin_from.fin_slope, fin_from.fin_c               # the fin is the same on both aircraft

    def part(self, name):
        x, y, z = self.c.T; s = CFG["surfaces"]
        if name.startswith("tail"): t = s["tail"]; return (x > t["x_min_m"]) & ((y < -t["y_min_m"]) if "left" in name else (y > t["y_min_m"])) & (z > t["z_min_m"]) & (z < t["z_max_m"]) & (abs(y) < 2.3)
        if name == "fin": t = s["fin"]; return (x > t["x_min_m"]) & (abs(y) < t["y_max_m"]) & (z > t["z_min_m"])
        a = s["aileron"]; right = "right" in name
        if self.aircraft == "Baseline": out, half, near = y, 4.496, (x > 12.3) & (x < 25.5)
        else:
            g = self.facts; dx = x - DES["oblique_wing"]["pivot_station_m_from_nose"]; out = -dx * math.sin(self.sweep) + y * math.cos(self.sweep); across = dx * math.cos(self.sweep) + y * math.sin(self.sweep)
            half, near = g["span_m"] / 2, (abs(y) > 0.65) & (abs(across) < g["root_chord_m"]) & (z < g["wing_height_m"] - dx * math.tan(math.radians(g.get("mount_deg", 0))) + 0.75 + abs(out) * 0.02)
        t = s["tail"]; tail = (x > t["x_min_m"]) & (abs(y) < 2.35) & (z > t["z_min_m"] - 0.05)          # a long swept wing passes under the tail, which must not be counted as aileron
        out = out if right else -out; return near & ~tail & (out > a["from"] * half) & (out < a["to"] * half)

    def at(self, alpha):
        """Force per triangle and its slope at any angle between the tested ones (straight line between neighbours)."""
        i = int(np.clip(np.searchsorted(self.alpha, alpha) - 1, 0, len(self.alpha) - 2)); f = (alpha - self.alpha[i]) / (self.alpha[i + 1] - self.alpha[i]); return self.F[i] * (1 - f) + self.F[i + 1] * f, (self.F[i + 1] - self.F[i]) / (self.alpha[i + 1] - self.alpha[i])

    def total(self, F, c=None):
        """Total force and turning effect about the centre of gravity (flight-mechanics axes, divided by dynamic pressure x 74.32 m2)."""
        f, r = F * FLIP, ((self.c if c is None else c) - self.cg) * FLIP; return np.concatenate([f.sum(0), np.cross(r, f).sum(0)])

    def controls(self, alpha):
        """Effect of each surface per radian (6 x 5), and the force already on the part that moves. Back edge down or left is positive."""
        F, dF = self.at(alpha); E, held = [], []
        for n in SURFACES[:4]:
            m = self.part(n); assert m.sum() > 50, f"{n}: surface not found in the mesh"; own = self.mach * (math.cos(self.sweep) if self.aircraft == "Oblique" else 1.0); k = 1.0 if "tail" in n else flap(CFG["surfaces"]["aileron"]["flap_fraction"], own)
            E.append(self.total(dF[m] * k, self.c[m])); held.append(F[m, 2].sum() * (1.0 if "tail" in n else CFG["surfaces"]["aileron"]["flap_fraction"]))
        k = flap(CFG["surfaces"]["fin"]["flap_fraction"], self.mach); E.append(-self.total(self.fin_slope * k, self.fin_c) if self.fin_slope is not None else np.zeros(6)); held.append(0.0)
        return np.array(E).T, np.array(held)

    def balance(self, alpha):
        """Smallest set of deflections that stops all turning at this angle, and what it does to lift and drag coefficients."""
        F, _ = self.at(alpha); t = self.total(F); E, held = self.controls(alpha); axes = [3, 4, 5] if self.fin_slope is not None else [3, 4]      # without a sideways run the rudder is unknown: only rolling and pitching are balanced
        d = -np.linalg.pinv(E[axes]) @ t[axes]; x = t + E @ d; ca, sa = math.cos(alpha), math.sin(alpha)
        lift = -x[2] * ca + x[0] * sa; extra = np.append(-E[2, :4], E[1, 4])                 # force of each surface at right angles to itself
        drag = float((held * d)[:4].sum() + (extra[:4] * d[:4] * (alpha + d[:4])).sum() + abs(extra[4]) * d[4] ** 2)
        base_lift = -t[2] * ca + t[0] * sa; return dict(deflection=d, CL_change=float(lift - base_lift), CD_change=drag, side_force=float(x[1]), turning_before=t[3:], largest_share=float(np.abs(d).max() / LIMIT))

    def level(self, mass):
        """Angle of attack for level flight with the balance deflections included."""
        need = mass * G / (self.q * S); grid = np.linspace(self.alpha[0], self.alpha[-1], 41); L = []
        for a in grid: f = self.total(self.at(a)[0]); L.append(-f[2] * math.cos(a) + f[0] * math.sin(a) + self.balance(a)["CL_change"])
        if not min(L) <= need <= max(L): return None, need, (min(L), max(L))
        return float(np.interp(need, L, grid)), need, (min(L), max(L))


def balanced_rows(rows, fin_from=None, cg=None):
    """Replaces lift and drag of runs at one condition by the balanced values. Used by aero_tables.py and pick_wing.py."""
    k = Condition([r["folder"] for r in rows if not r["beta"]], next((r["folder"] for r in rows if r["beta"]), None), fin_from); k.cg = cg if cg is not None else centre_of_gravity(k); out = []
    for r in sorted((r for r in rows if not r["beta"]), key=lambda r: r["alpha_deg"]):
        b = k.balance(math.radians(r["alpha_deg"])); out.append(dict(r, CL=r["CL"] + b["CL_change"], CD_euler=r["CD_euler"] + b["CD_change"], CD_balance=round(b["CD_change"], 7), largest_surface_share=round(b["largest_share"], 3)))
    return out, k


def centre_of_gravity(original):
    """The point where the original C608 balances by itself at Mach 1.4 cruise. Height: the middle of its volume."""
    c = CFG["centre_of_gravity"]["x_m"]; z = float(shape_inertia(original.summary)[0][2])
    if c != "auto": return np.array([float(c), 0.0, z])
    need = MIS["start_mass_kg"]["value"] * G / (original.q * S); L = [F[:, 2].sum() * math.cos(a) - F[:, 0].sum() * math.sin(a) for F, a in zip(original.F, original.alpha)]; assert min(L) <= need <= max(L), "cruise lift is outside the tested angles"
    F, _ = original.at(float(np.interp(need, L, original.alpha))); x, _, h = original.c.T; return np.array([float((F[:, 2] * x - F[:, 0] * (h - z)).sum() / F[:, 2].sum()), 0.0, z])


def equations(k, mass, I, alpha0, wrong=None):
    """Full six-direction motion (forces straight-line around the balanced point). wrong = random errors for the uncertainty test."""
    F, dF = k.at(alpha0); E, _ = k.controls(alpha0); d0 = k.balance(alpha0)["deflection"]; r = (k.c - k.cg); sideF = k.side; w = np.ones((6, 10)) if wrong is None else wrong
    strip = lambda da, db: k.total(dF * da[:, None] + sideF * db[:, None])
    o, one = np.zeros(len(r)), np.ones(len(r)); slopes = np.column_stack([k.total(dF), k.total(sideF), strip(r[:, 1], r[:, 2]) / k.V, strip(r[:, 0], o) / k.V, strip(o, -r[:, 0]) / k.V, E]) * w
    base = k.total(F) + E @ d0; base[3:] = 0; inv = np.linalg.inv(I); bank = math.asin(np.clip(-base[1] * k.q * S / (mass * G), -0.5, 0.5))
    gravity = lambda f, t: mass * G * np.array([-math.sin(t), math.sin(f) * math.cos(t), math.cos(f) * math.cos(t)])
    thrust = -(base[:3] * k.q * S + gravity(bank, alpha0))                                        # engine push: whatever cancels drag exactly at the balanced point
    def motion(x, d):
        V, a, b, f, t, p, q, rr = x; u = V * np.array([math.cos(a) * math.cos(b), math.sin(b), math.sin(a) * math.cos(b)]); om = np.array([p, q, rr]); Q = 0.5 * k.rho * V * V * S
        c = base + slopes @ np.concatenate([[a - alpha0, b, p, q, rr], d]); acc = (c[:3] * Q + thrust + gravity(f, t)) / mass - np.cross(om, u); turn = inv @ (c[3:] * Q - np.cross(om, I @ om)); Vd = u @ acc / V
        return np.array([Vd, (u[0] * acc[2] - u[2] * acc[0]) / (u[0] ** 2 + u[2] ** 2), (acc[1] - u[1] / V * Vd) / (V * math.cos(b)), p + math.tan(t) * (q * math.sin(f) + rr * math.cos(f)), q * math.cos(f) - rr * math.sin(f), *turn])
    def side_push(x, d):
        """Sideways push felt at the centre of gravity, in g: air and engine forces only (gravity is not felt). Pilots complained about this in pitch (Kempel et al., 1988)."""
        V, a, b = x[:3]; Q = 0.5 * k.rho * V * V * S; c = base + slopes @ np.concatenate([[a - alpha0, b, *x[5:8]], d]); return float((c[1] * Q + thrust[1]) / (mass * G))
    motion.side_push = side_push
    x0 = np.array([k.V, alpha0, 0, bank, alpha0, 0, 0, 0]); tiny = np.array([1e-2] + [1e-5] * 7); z = np.zeros(5)
    A = np.column_stack([(motion(x0 + np.eye(8)[i] * tiny[i], z) - motion(x0 - np.eye(8)[i] * tiny[i], z)) / (2 * tiny[i]) for i in range(8)]); B = np.column_stack([(motion(x0, np.eye(5)[i] * 1e-5) - motion(x0, -np.eye(5)[i] * 1e-5)) / 2e-5 for i in range(5)])
    return motion, A, B, x0, d0


def fly_limited(motion, x0, d0, K, which, size, seconds=15, dt=0.005):
    """The full equations with real limits on how far and how fast the surfaces move."""
    L = CFG["limits"]; far, fast, w, late = math.radians(L["deflection_deg"]), math.radians(L["rate_deg_s"]), CFG["actuator"]["speed_rad_s"], max(1, round(CFG["actuator"]["computer_delay_s"] / dt)); x, d, e, old, out = x0.copy(), np.zeros(5), np.zeros(3), [np.zeros(5)] * late, []
    target = x0[list(D.HELD)].copy(); target[which] += size
    for i in range(int(seconds / dt)):
        err = x[list(D.HELD)] - target; y = x - x0; y[list(D.HELD)] = err; old.append(-K @ np.concatenate([y, e])); cmd = np.clip(old.pop(0), -far - d0, far - d0); hit = np.any(np.abs(cmd + d0) >= far - 1e-9)
        rate = np.clip(w * (cmd - d), -fast, fast); k1 = motion(x, d); k2 = motion(x + dt / 2 * k1, d); x = x + dt * k2; d = d + dt * rate; e = e + (0 if hit else dt) * err; out.append([i * dt, *x, *(d + d0)])
        if not np.all(np.isfinite(x)) or abs(x[1] - x0[1]) > 0.5: break
    return np.array(out)


def check(k, case):
    """Designs the controller for one condition and tests every rule. Returns rows for the report."""
    out = []; add = lambda what, v, rule, ok: out.append(dict(case=case, metric=what, value=v, rule=rule, result="" if ok is None else "PASS" if ok else "FAIL")); deg = math.degrees
    mass, I = inertia(k.aircraft, k.summary, k.cg); alpha0, need, span = k.level(mass)
    if alpha0 is None: add("level flight", f"needs lift {need:.3f}; balanced range {span[0]:.3f} to {span[1]:.3f}", "inside the tested angles", False); return out, None, dict(case=case, level_flight=False)
    b = k.balance(alpha0); motion, A, B, x0, d0 = equations(k, mass, I, alpha0); length = 28.613
    eig = lambda M: [[float(z.real), float(z.imag)] for z in np.linalg.eigvals(M)]
    details = dict(case=case, level_flight=True, states="speed m/s, angle of attack, sideslip, bank, pitch (rad), roll, pitch, yaw rate (rad/s)", surfaces=list(SURFACES), mass_kg=float(mass), inertia_kg_m2=np.asarray(I).tolist(),
                   centre_of_gravity_m=np.asarray(k.cg).tolist(), alpha_level_deg=math.degrees(alpha0), lift_needed=float(need), balance_deflections_deg=np.degrees(d0).tolist(), balanced_state=x0.tolist(),
                   balance=dict(CL_change=b["CL_change"], CD_change=b["CD_change"], side_force=b["side_force"], turning_before=np.asarray(b["turning_before"]).tolist(), largest_share=b["largest_share"]),
                   A=A.tolist(), B=B.tolist(), eigenvalues_without_control=eig(A), modes_without_control=D.modes(A))
    for n, v in zip(("rolling", "pitching", "yawing"), b["turning_before"]): add(f"{n} effect before balancing (coefficient, body length)", round(float(v / length), 5), "reported", None)
    add("angle of attack for level flight (deg)", round(deg(alpha0), 2), "reported", None); add("surface positions: " + ", ".join(SURFACES) + " (deg)", " ".join(f"{deg(v):+.2f}" for v in d0), "reported", None)
    add("bank needed to cancel side force (deg)", round(deg(x0[3]), 2), "reported", None); add("largest balance deflection, share of limit", f"{100 * b['largest_share']:.0f}%", f"{100 * RULE['trim_share_of_limit_max']:g}% or less", b["largest_share"] <= RULE["trim_share_of_limit_max"]); add("drag added by balancing (coefficient)", round(b["CD_change"], 6), "reported", None)
    t = k.total(k.at(alpha0)[1]); add("static margin (% of body length, + is stable)", round(float(100 * t[4] / t[2] / length), 2), "reported", None)
    if k.side is not None: s = k.total(k.side); add("weathercock stability (+ is stable)", round(float(s[5] / length), 4), "reported", None); add("natural roll against sideslip (- is stable)", round(float(s[3] / length), 4), "reported", None)
    free = max(m["real"] for m in D.modes(A)); add("without control: fastest growing motion doubles in (s)", "stable" if free <= 0 else round(math.log(2) / free, 2), "reported", None)
    K = D.gains(A, B); m = D.modes(A, K, B); top = np.linalg.eigvals(D.closed(A, B, K)).real.max(); add("with control: stable", bool(top < 0), "yes", top < 0)
    details.update(K=np.asarray(K).tolist(), eigenvalues_with_control=eig(D.closed(A, B, K)), modes_with_control=m)
    pit = [q["damping"] for q in m if q["axis"] == "pitch" and q["oscillates"]]; lo, hi = RULE["pitch_damping"]; add("pitch motion damping", round(min(pit), 2) if pit else "does not oscillate", f"{lo} to {hi}", not pit or min(pit) >= lo)
    sid = [q for q in m if q["axis"] != "pitch" and q["oscillates"]]; w = min(sid, key=lambda q: q["damping"]) if sid else None
    add("side motion: damping, damping x frequency, frequency", f"{w['damping']:.2f}, {w['damping'] * w['frequency']:.2f}, {w['frequency']:.2f}" if w else "does not oscillate", "at least 0.08, 0.15, 0.4", not w or (w["damping"] >= 0.08 and w["damping"] * w["frequency"] >= 0.15 and w["frequency"] >= 0.4))
    _, pr, br = None, None, None; size = math.radians(1); c, pr, br = D.coupling(A, B, K, size); t63 = float(np.argmax(br[:, 3] > 0.63 * size) * 0.002); add("time to reach 63% of a new bank angle (s)", round(t63, 2), f"{RULE['roll_time_constant_max_s']} or less", 0 < t63 <= RULE["roll_time_constant_max_s"])
    gm, pm = D.margins(A, B, K); details.update(gain_margin_db=float(gm), phase_margin_deg=float(pm), time_to_63pct_bank_s=t63, coupling={a: float(v) for a, v in c.items()}); add("gain margin (dB)", round(gm, 1), f"{RULE['gain_margin_db']} or more", gm >= RULE["gain_margin_db"]); add("phase margin (deg)", round(pm, 1), f"{RULE['phase_margin_deg']} or more", pm >= RULE["phase_margin_deg"])
    rng = np.random.default_rng(20261218); worst = [1e9, 1e9]; stable = 0; N = 100; u = RULE["uncertainty"]
    for _ in range(N):
        _, Aw, Bw, _, _ = equations(k, mass, I, alpha0, 1 + u * rng.uniform(-1, 1, (6, 10))); ok = np.linalg.eigvals(D.closed(Aw, Bw, K)).real.max() < 0; stable += ok; g = D.margins(Aw, Bw, K) if ok else (0, 0); worst = [min(a, x) for a, x in zip(worst, g)]
    details.update(random_cases=dict(seed=20261218, cases=N, wrong_by_up_to=u, stable=int(stable), smallest_gain_margin_db=float(worst[0]), smallest_phase_margin_deg=float(worst[1])))
    add(f"estimates wrong by up to {100 * u:g}%: stable cases", f"{stable} of {N}", "all", stable == N); add("the same: smallest gain margin (dB), phase margin (deg)", f"{worst[0]:.1f}, {worst[1]:.1f}", f"{RULE['uncertain_gain_margin_db']}, {RULE['uncertain_phase_margin_deg']} or more", worst[0] >= RULE["uncertain_gain_margin_db"] and worst[1] >= RULE["uncertain_phase_margin_deg"])
    for a, n in (("bank_from_pitch", "bank change caused by a pitch command"), ("pitch_from_bank", "pitch change caused by a bank command")): add(n, f"{100 * c[a]:.1f}%", "reported", None)   # D12: the limit is on the full test below
    for a, n in (("sideslip_from_pitch", "sideslip caused by a pitch command"), ("sideslip_from_bank", "sideslip caused by a bank command")): add(n, f"{100 * c[a]:.1f}%", "reported", None)
    fl = {n: fly_limited(motion, x0, d0, K, which, math.radians(s)) for n, which, s in (("bank20", 0, 20), ("pitch2", 1, 2))}
    for n, i, s in (("bank20", 4, 20), ("pitch2", 5, 2)):
        X = fl[n]; end = deg(X[-1, i] - x0[i - 1]) if X[-1, 0] > 14.9 else float("nan"); add(f"full motion with surface limits: {s} deg {'bank' if i == 4 else 'pitch'} command, reached after 15 s (deg)", round(end, 2), f"{s} within 10%", abs(end / s - 1) <= 0.1); add(f"the same: largest surface position (deg)", round(deg(np.abs(X[:, 9:]).max()), 1), f"under {CFG['limits']['deflection_deg']}", np.abs(X[:, 9:]).max() < LIMIT - 1e-6)
        if n == "pitch2":                               # D12: pitch-to-bank, 5 degrees or less (Kempel et al., 1988, pp. 10-11)
            b = deg(np.abs(X[:, 4] - x0[3]).max()); top = RULE["bank_change_in_pitch_test_max_deg"]; add(f"the same: largest bank change during the {s} deg pitch command (deg)", round(b, 2), f"{top} or less", b <= top)
            ny = [motion.side_push(r[1:9], r[9:] - d0) for r in X]; ny0 = motion.side_push(x0, np.zeros(5))   # reported only: no published limit found
            details["side_push_g_every_10th_point"] = [float(v) for v in ny[::10]]; details["side_push_balanced_g"] = float(ny0)
            add(f"the same: largest change in sideways push felt during the {s} deg pitch command (g)", round(max(abs(v - ny0) for v in ny), 4), "reported (pilots objected to it: Kempel et al., 1988)", None)
    return out, fl, details


def find(craft, mach, sweep, stage, mesh):
    """Finished runs for one condition: {angle: folder}, folder of the sideways run."""
    runs, side = {}, None
    for f in sorted((ROOT / "results/runs").glob("*/summary.json")):
        s = json.loads(f.read_text()); r = s["input_row"]
        if stage == "P" and s["status"] == "NOT_CONVERGED" and r["aircraft"] == craft: s["status"] = "CONVERGED"; print("WARNING: preliminary script test uses an unfinished run:", s["run_id"])      # never for real runs
        if s["status"] != "CONVERGED" or r["stage"] != stage or r["aircraft"] != craft or r["mesh"] != mesh or r["note"] or r["solver"] != "Euler" or float(r["mach"]) != mach or float(r["sweep_deg"] or 0) != (sweep if craft == "Oblique" else 0): continue
        if float(r.get("beta_deg") or 0): side = f.parent
        else: runs[float(r["alpha_deg"])] = f.parent
    return runs, side


if __name__ == "__main__":
    pilot = "--pilot" in sys.argv; stage, mesh = ("P", "coarse") if pilot else ("4", load("config/experiment.json")["main_mesh"]); out = ROOT / ("results/control_pilot" if pilot else "results/control"); out.mkdir(parents=True, exist_ok=True); rows, missing = [], []
    cruise = Condition(find("Baseline", 1.4, 0, stage, mesh)[0].values()); cg = centre_of_gravity(cruise); print("centre of gravity (m from the nose, up):", np.round(cg, 3))
    for point in (CFG["design_points"] if not pilot else [{"mach": 1.40, "sweep_deg": 60}]):
        for craft in ("Baseline", "Oblique"):
            case = f"{'Original' if craft == 'Baseline' else 'Oblique'} Mach {point['mach']:.2f}" + (f" sweep {point['sweep_deg']}" if craft == "Oblique" else ""); runs, side = find(craft, point["mach"], point["sweep_deg"], stage, mesh)
            if len(runs) < 2 or not side: missing.append(case); continue
            k = Condition(runs.values(), side); k.cg = cg; r, fl, details = check(k, case); rows += r; name = case.replace(' ', '_')
            details["runs_used"] = sorted(str(f.name) for f in [*runs.values(), side])
            (out / f"{name}_details.json").write_text(json.dumps(details, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)) + "\n", encoding="utf-8")      # everything needed to redo or extend the control analysis later
            for n, X in (fl or {}).items():
                ny = details.get("side_push_g_every_10th_point") if n == "pitch2" else None; cols = [X[::10, 0], X[::10, 1], np.degrees(X[::10, 2:])] + ([np.array(ny)] if ny else [])
                np.savetxt(out / f"{name}_{n}.csv", np.column_stack(cols), delimiter=",", fmt="%.6g", comments="", header="time_s,speed_m_s,alpha_deg,sideslip_deg,bank_deg,pitch_deg,roll_rate_deg_s,pitch_rate_deg_s,yaw_rate_deg_s," + ",".join(f"{s}_deg" for s in SURFACES) + (",side_push_g" if ny else ""))
    if rows:
        with open(out / "control_checks.csv", "w", newline="", encoding="utf-8") as f: w = csv.DictWriter(f, list(rows[0])); w.writeheader(); w.writerows(rows)
        if not pilot: identity.record_inputs(out / "control_checks.csv", finished.summaries())
        for r in rows: print(*r.values(), sep=" | ")
    if missing: sys.exit("not finished yet: " + ", ".join(missing))
