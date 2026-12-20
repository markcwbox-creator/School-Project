"""Measures the air at the engine's fan face in every C608 run: Mach number and total pressure (how much of the air's energy is left).
  mean = area average, as a fraction of the undisturbed air.   unevenness = (highest - lowest) / mean.      Used by run_case.py."""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import su2_output

ROOT = Path(__file__).resolve().parent.parent


def fan_face(folder):
    d = su2_output.read(folder); t = d["tri"]["FAN_FACE"]; P = d["P"][t]; N = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]) / 2; area = np.linalg.norm(N, axis=1); used = np.unique(t)
    average = lambda q: float((q[t].mean(1) * area).sum() / area.sum()); mean = average(d["total"])
    return dict(mean_total_pressure=round(mean, 5), unevenness=round(float(np.ptp(d["total"][used]) / mean), 5), fan_face_mach=round(average(d["mach"]), 4), flow_through_face=round(abs(float((d["momentum"][t].mean(1) * N).sum())), 5))
