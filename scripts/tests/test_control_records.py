"""Runs control.py's whole check on made-up forces (no flow runs needed) and checks that every record it saves for later use is there and can be written as JSON:
the equations (A, B), the gains (K), every motion with and without control, the random-error cases, and the sideways push."""
import json, math, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import control
rng = np.random.default_rng(1); N = 6
k = object.__new__(control.Condition)
k.c = rng.uniform(-5, 5, (N, 3)); k.cg = np.zeros(3); k.alpha = np.radians([-2, 0, 2, 4])
base = rng.normal(0, 0.01, (N, 3)); base[:, 1] += 0.004; slope = rng.normal(0, 0.05, (N, 3)); slope[:, 2] -= 0.3
k.F = np.array([base + slope * a for a in k.alpha]); k.side = rng.normal(0, 0.02, (N, 3)); k.side[:, 1] -= 0.05
k.V, k.rho = 413.0, 0.16; k.q = 0.5 * k.rho * k.V ** 2; k.aircraft, k.mesh, k.summary = "Baseline", "made_up.su2", {}
E = rng.normal(0, 0.02, (6, 5)); k.controls = lambda a: (E, None)
k.balance = lambda a: dict(deflection=np.zeros(5), CL_change=0.0, CD_change=0.0, side_force=0.0, turning_before=np.zeros(3), largest_share=0.1)
control.inertia = lambda *a: (10000.0, np.diag([2e5, 8e5, 9e5])); k.level = lambda m: (math.radians(1.5), 0.1, (0.0, 0.3))
rows, flights, details = control.check(k, "made-up case")
text = json.dumps(details, default=lambda o: o.item() if hasattr(o, "item") else str(o)); back = json.loads(text)
need = ["mass_kg", "inertia_kg_m2", "centre_of_gravity_m", "alpha_level_deg", "balance_deflections_deg", "A", "B", "K", "eigenvalues_without_control", "eigenvalues_with_control",
        "modes_without_control", "modes_with_control", "gain_margin_db", "phase_margin_deg", "coupling", "random_cases", "side_push_g_every_10th_point"]
missing = [n for n in need if n not in back]
shapes = (np.array(back["A"]).shape, np.array(back["B"]).shape)
print("rows:", len(rows), " flights:", sorted(flights), " A, B:", shapes, " missing:", missing, f" ({len(text) // 1024} KB as JSON)")
ok = not missing and shapes == ((8, 8), (8, 5)) and len(back["side_push_g_every_10th_point"]) == len(flights["pitch2"][::10])
print("CONTROL RECORDS TEST:", "PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
