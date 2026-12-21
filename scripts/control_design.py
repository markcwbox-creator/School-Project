"""The automatic control method, kept separate from the aircraft so it can be tested on NASA's published numbers.

  python scripts/control_design.py     tests the method on NASA's oblique-wing F-8 (TM-88269)

Method: linear-quadratic regulator with integral action. It holds pitch angle, bank angle and zero sideslip, using all five surfaces together.
States: speed, angle of attack, sideslip, bank, pitch, roll rate, pitch rate, yaw rate. Angles in radians (any unit works if used consistently).
"""
import json, math
from pathlib import Path
import numpy as np
from scipy.linalg import block_diag, solve_continuous_are

ROOT = Path(__file__).resolve().parent.parent; CFG = json.loads((ROOT / "config/control.json").read_text(encoding="utf-8"))
HELD = (3, 4, 2)                                        # bank, pitch, sideslip
BAD = CFG["lqr"]["largest_acceptable"]; ANGLES = [BAD[k] for k in ("alpha_deg", "beta_deg", "bank_deg", "pitch_deg", "roll_rate_deg_s", "pitch_rate_deg_s", "yaw_rate_deg_s")]


def gains(A, B, unit=math.pi / 180, speed_unit=1.0):
    """One gain matrix from the same weights for every aircraft. The last three columns act on the added-up errors in bank, pitch and sideslip."""
    n, m = B.shape; C = np.eye(n)[list(HELD)]
    Aa, Ba = np.block([[A, np.zeros((n, 3))], [C, np.zeros((3, 3))]]), np.vstack([B, np.zeros((3, m))])
    big = np.array([BAD["V_m_s"] * speed_unit] + [x * unit for x in ANGLES + [BAD["held_bank_deg_s"], BAD["held_pitch_deg_s"], BAD["held_beta_deg_s"]]])
    R = np.eye(m) / (BAD["surface_deg"] * unit) ** 2; P = solve_continuous_are(Aa, Ba, np.diag(1 / big ** 2), R)
    return np.linalg.solve(R, Ba.T @ P)


def loop(A, B):
    """Aircraft + actuators + computer delay (first-order Pade) + integrators. Input: surface commands. States: aircraft, integrators, surfaces, delays."""
    n, m = B.shape; w, d = CFG["actuator"]["speed_rad_s"], 2 / CFG["actuator"]["computer_delay_s"]; N = n + 3 + 2 * m; F, G = np.zeros((N, N)), np.zeros((N, m)); I = np.eye(m)
    F[:n, :n] = A; F[:n, n + 3:n + 3 + m] = B; F[n:n + 3, :n] = np.eye(n)[list(HELD)]
    s, z = slice(n + 3, n + 3 + m), slice(n + 3 + m, N)
    F[s, s] = -w * I; F[s, z] = w * 2 * I; G[s] = -w * I; F[z, z] = -d * I; G[z] = d * I        # delayed command = 2 z - command
    return F, G


def margins(A, B, K):
    """Smallest gain margin (dB) and phase margin (degrees), breaking one surface's loop at a time with the others closed."""
    F, G = loop(A, B); k = np.hstack([K, np.zeros((K.shape[0], F.shape[0] - K.shape[1]))]); w = np.logspace(-3, 2.5, 3000); gm, pm = np.inf, np.inf
    for i in range(B.shape[1]):
        rest = [j for j in range(B.shape[1]) if j != i]; val, vec = np.linalg.eig(F - G[:, rest] @ k[rest]); a, b = k[i] @ vec, np.linalg.solve(vec, G[:, i].astype(complex))
        L = ((a * b) / (1j * w[:, None] - val)).sum(1)
        cross = np.where((np.diff(np.sign(L.imag)) != 0) & (L.real[:-1] < 0))[0]
        for c in cross: f = L.imag[c] / (L.imag[c] - L.imag[c + 1]); gm = min(gm, abs(20 * math.log10(abs(L.real[c] + f * (L.real[c + 1] - L.real[c])) + 1e-12)))
        for c in np.where(np.diff(np.sign(np.abs(L) - 1)) != 0)[0]: pm = min(pm, abs(abs(np.degrees(np.angle(L[c]))) - 180))
    return gm, pm


def closed(A, B, K):
    F, G = loop(A, B); return F - G @ np.hstack([K, np.zeros((K.shape[0], F.shape[0] - K.shape[1]))])


def modes(A, K=None, B=None):
    """Every motion of the aircraft: frequency, damping, and whether it is mostly pitching or mostly rolling and yawing."""
    n = A.shape[0]; val, vec = np.linalg.eig(A if K is None else closed(A, B, K)); out = []
    for l, v in zip(val, vec.T):
        if l.imag < -1e-9 or abs(l) > 18: continue           # the fast ones belong to the actuators and the delay
        v = np.abs(v[:n]); pitch, side = v[[1, 6]].sum(), v[[2, 5, 7]].sum()
        out.append(dict(axis="pitch" if pitch > side else "roll" if v[5] > v[7] + v[2] and abs(l.imag) < 1e-9 else "side", frequency=abs(l), damping=-l.real / max(abs(l), 1e-12), oscillates=abs(l.imag) > 1e-9, real=l.real))
    return sorted(out, key=lambda q: q["frequency"])


def respond(F, x0, times, push=lambda t: 0):
    """Steps a linear system through time (4th-order Runge-Kutta)."""
    X = [np.array(x0, float)]; f = lambda t, x: F @ x + push(t)
    for a, b in zip(times, times[1:]): h = b - a; x = X[-1]; k1 = f(a, x); k2 = f(a + h / 2, x + h / 2 * k1); k3 = f(a + h / 2, x + h / 2 * k2); k4 = f(b, x + h * k3); X.append(x + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4))
    return np.array(X)


def step(A, B, K, which, size, seconds=15):
    """Response to a new bank (which=0) or pitch (which=1) target."""
    n = A.shape[0]; F = closed(A, B, K); G = loop(A, B)[1]; t = np.arange(0, seconds, 0.002); push = np.zeros(F.shape[0]); push[n + which] = -size; push += G @ K[:, HELD[which]] * size       # target enters both the error and its sum
    return t, respond(F, np.zeros(F.shape[0]), t, lambda _: push)


def coupling(A, B, K, size):
    """Largest unwanted movement, as a fraction of the commanded movement."""
    _, p = step(A, B, K, 1, size); _, b = step(A, B, K, 0, size)
    return dict(bank_from_pitch=abs(p[:, 3]).max() / abs(size), pitch_from_bank=abs(b[:, 4]).max() / abs(size), sideslip_from_pitch=abs(p[:, 2]).max() / abs(size), sideslip_from_bank=abs(b[:, 2]).max() / abs(size)), p, b


def test_on_nasa():
    d = json.loads((ROOT / "validation/owra_control/nasa_tm_88269_table1.json").read_text(encoding="utf-8")); A, B = np.array(d["A"], float), np.array(d["B"], float); f = d["figure_3_uncontrolled"]
    t = np.arange(0, 10, 0.002); X = respond(A, np.zeros(8), t, lambda s: (B[:, 0] + B[:, 1]) * (1.0 <= s < 3.0)); bad = 0
    for what, mine, nasa in (("uncontrolled: lowest pitch rate", X[:, 6].min(), f["lowest_pitch_rate_deg_s"]), ("uncontrolled: lowest angle of attack", X[:, 1].min(), f["lowest_alpha_deg"]), ("uncontrolled: lowest bank angle", X[:, 3].min(), f["lowest_bank_deg"])):
        ok = abs(mine / nasa - 1) <= 0.10; bad += not ok; print(f"{what}: {mine:.2f}, NASA's graph {nasa}  {'PASS' if ok else 'FAIL'} (limit 10%)")
    K = gains(A, B, unit=1.0, speed_unit=3.2808); c, p, _ = coupling(A, B, K, 1.0); gm, pm = margins(A, B, K); stable = np.linalg.eigvals(closed(A, B, K)).real.max() < 0
    before = abs(X[:, 3]).max() / abs(X[:, 4]).max(); rule = CFG["pass_rules"]["bank_change_in_pitch_test_max_deg"] / 2      # D12: 5 deg for a 2 deg pitch command, per degree on these straight-line equations
    for what, text, ok in (("controlled: stable", stable, stable), ("controlled: bank caused by each degree of pitch", f"{c['bank_from_pitch']:.3f} deg (uncontrolled {before:.1f} deg)", c["bank_from_pitch"] <= rule), ("gain margin", f"{gm:.1f} dB", gm >= 6), ("phase margin", f"{pm:.1f} deg", pm >= 45)):
        bad += not ok; print(f"{what}: {text}  {'PASS' if ok else 'FAIL'}")
    return bad


if __name__ == "__main__": raise SystemExit(1 if test_on_nasa() else 0)
