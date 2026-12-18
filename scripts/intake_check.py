"""Stage 3B: does a wing above the body disturb the engine's air more than one below it?

Measures total pressure (how much of the air's energy is left) over the fan face of finished C608 runs.
  mean = area average, as a fraction of the undisturbed air.   unevenness = (highest - lowest) / mean.
Usage: python scripts/intake_check.py   ->  results/stage3b/intake.csv
"""
import csv, json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import su2_output

ROOT = Path(__file__).resolve().parent.parent


def fan_face(folder):
    d = su2_output.read(folder); t = d["tri"]["FAN_FACE"]; P = d["P"][t]; N = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]) / 2; area = np.linalg.norm(N, axis=1); used = np.unique(t)
    average = lambda q: float((q[t].mean(1) * area).sum() / area.sum()); mean = average(d["total"])
    return dict(mean_total_pressure=round(mean, 5), unevenness=round(float(np.ptp(d["total"][used]) / mean), 5), fan_face_mach=round(average(d["mach"]), 4), flow_through_face=round(abs(float((d["momentum"][t].mean(1) * N).sum())), 5))


if __name__ == "__main__":
    out = []
    for f in sorted((ROOT / "results/runs").glob("*/summary.json")):
        s = json.loads(f.read_text()); r = s["input_row"]
        if r["aircraft"] in ("Baseline", "Oblique") and s["status"] == "CONVERGED" and float(r["alpha_deg"]) == 2 and r["mesh"] == "coarse" and (r["mach"], r["sweep_deg"]) in (("1.4", ""), ("0.9", ""), ("1.4", "60"), ("0.9", "30")):
            out.append(dict(run_id=s["run_id"], mach=r["mach"], aircraft=r["aircraft"], wing="original" if r["aircraft"] == "Baseline" else "above" if "above_body" in r["note"] else "below", **fan_face(f.parent)))
    if not out: sys.exit("no finished C608 runs yet")
    (ROOT / "results/stage3b").mkdir(parents=True, exist_ok=True)
    with open(ROOT / "results/stage3b/intake.csv", "w", newline="", encoding="utf-8") as fh: w = csv.DictWriter(fh, list(out[0])); w.writeheader(); w.writerows(out)
    for o in out: print(*o.values(), sep=" | ")
