"""Checks control.py's sideways-push measurement on made-up forces (no flow runs needed). Steady flight: the felt push must equal what the bank leaves over. 1 deg of sideslip: the change must match the side-force slope."""
import math, sys
import numpy as np
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
import control
rng = np.random.default_rng(1)
k = object.__new__(control.Condition)
N = 6
k.c = rng.uniform(-5, 5, (N, 3)); k.cg = np.zeros(3); k.alpha = np.radians([-2, 0, 2, 4])
base = rng.normal(0, 0.01, (N, 3)); base[:, 1] += 0.004           # some side force so the aircraft banks
slope = rng.normal(0, 0.05, (N, 3)); slope[:, 2] -= 0.3
k.F = np.array([base + slope * a for a in k.alpha]); k.side = rng.normal(0, 0.02, (N, 3)); k.side[:, 1] -= 0.05
k.V, k.rho = 413.0, 0.16; k.q = 0.5 * k.rho * k.V ** 2
E = rng.normal(0, 0.02, (6, 5)); k.controls = lambda a: (E, None); k.balance = lambda a: {"deflection": np.zeros(5)}
mass, I = 10000.0, np.diag([2e5, 8e5, 9e5]); alpha0 = math.radians(1.5)
motion, A, B, x0, d0 = control.equations(k, mass, I, alpha0)
ny0 = motion.side_push(x0, np.zeros(5)); expect = -math.sin(x0[3]) * math.cos(x0[4])
print(f"steady flight: side_push {ny0:.6f} g, from bank {expect:.6f} g")
assert abs(ny0 - expect) < 1e-9, "steady sideways push must equal what bank leaves over"
x = x0.copy(); x[2] += math.radians(1); d = motion.side_push(x, np.zeros(5)) - ny0
s = k.total(k.side)[1] * k.q * control.S / (mass * control.G) * math.radians(1)
print(f"1 deg sideslip changes it by {d:.6f} g; side-force slope says {s:.6f} g")
assert abs(d - s) < 1e-6 * max(1, abs(s)) + 1e-9
print("SIDE PUSH TEST: PASS")
