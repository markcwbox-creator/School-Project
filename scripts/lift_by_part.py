"""Splits a finished F-8 run's lift and nose-up moment by part, to show where a disagreement comes from.  Usage: python scripts/lift_by_part.py RUN_ID"""
import json, math, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import su2_output

d = su2_output.read(su2_output.ROOT / "results/runs" / sys.argv[1]); R = json.loads((su2_output.ROOT / "config/reference_values.json").read_text(encoding="utf-8"))["F8"]
c = d["P"][d["tri"]["BODY"]].mean(1); F = d["force"]; cm = (F[:, 0] * (c[:, 2] - R["z"]) - F[:, 2] * (c[:, 0] - R["x"])) / R["chord_m"]; x, y, z = (c / 0.0254).T      # inches, as in the report
wing_height = 3.536 - math.tan(math.radians(9.27)) * y                                                  # the wing is banked 9.27 degrees at 60 degrees sweep
fin = (np.abs(y) < 0.7) & (x > 38) & (z > 2.0); tail = (x > 43) & (np.abs(y) > 2.3) & (np.abs(z) < 1.2) & ~fin; wing = (np.abs(z - wing_height) < 1.3) & (z > 2.75) & ~fin | (np.abs(y) > 2.75) & ~tail
for name, q in (("wing, forward half", wing & (y > 0)), ("wing, rear half", wing & (y <= 0)), ("horizontal tail", tail), ("body and fin", ~wing & ~tail)):
    print(f"{name:20s} lift {d['lift'][q].sum():+.4f}   drag {d['drag'][q].sum():+.4f}   nose-up moment {cm[q].sum():+.4f}")
print(f"{'all parts':20s} lift {d['lift'].sum():+.4f}   drag {d['drag'].sum():+.4f}   nose-up moment {cm.sum():+.4f}   (SU2: {d['s']['CL']:+.4f}, {d['s']['CD']:+.4f}, {d['s']['Cm']:+.4f})")
