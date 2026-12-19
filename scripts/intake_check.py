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
    out = []; w = ROOT / "config/winning_wing.json"; WIN = (lambda j: (j["wing"], float(j["aspect_ratio"]), float(j["pivot_pct"])))(json.loads(w.read_text())) if w.exists() else None
    for f in sorted((ROOT / "results/runs").glob("*/summary.json")):
        s = json.loads(f.read_text()); r = s["input_row"]
        if r["aircraft"] in ("Baseline", "Oblique") and s["status"] == "CONVERGED" and float(r["alpha_deg"]) == 2 and not float(r.get("beta_deg") or 0) and not r["note"].startswith("repeat") and r["stage"] != "P" and (r["mach"], r["sweep_deg"]) in (("1.4", ""), ("0.9", ""), ("1.4", "60"), ("0.9", "30")):
            if r["stage"].startswith("3") and r["stage"] != "3B" and r["aircraft"] == "Oblique" and WIN and (r.get("wing"), float(r["aspect_ratio"]), float(r["pivot_pct"])) != WIN: continue      # a design that was not chosen
            out.append(dict(run_id=s["run_id"], solver=r["solver"], mesh=r["mesh"], mach=r["mach"], aircraft=r["aircraft"], wing="original" if r["aircraft"] == "Baseline" else "above" if "above_body" in r["note"] else "below", **fan_face(f.parent)))
    if not out: sys.exit("no finished C608 runs yet")
    (ROOT / "results/stage3b").mkdir(parents=True, exist_ok=True)
    with open(ROOT / "results/stage3b/intake.csv", "w", newline="", encoding="utf-8") as fh: w = csv.DictWriter(fh, list(out[0])); w.writeheader(); w.writerows(out)
    for o in out: print(*o.values(), sep=" | ")
    # ---- decision rule (docs/12, Stage 3B), Mach 1.40 only
    get = lambda wing, solver, mesh: next((o for o in out if (o["wing"], o["solver"], o["mesh"]) == (wing, solver, mesh) and float(o["mach"]) == 1.4), None); worse, text = [], []
    c, m = get("below", "Euler", "coarse"), get("below", "Euler", "medium"); noise = {k: abs(c[k] - m[k]) for k in ("mean_total_pressure", "unevenness")} if c and m else None
    for solver, mesh in (("Euler", "coarse"), ("RANS", "rans")):
        a, b = get("above", solver, mesh), get("below", solver, mesh)
        if not (a and b and noise): text.append(f"{solver}: not finished (needs the above and below runs, and the below run on two meshes)"); continue
        loss, rough = 1 - a["mean_total_pressure"] / b["mean_total_pressure"], a["unevenness"] - b["unevenness"]; w = (loss >= 0.01 and loss > noise["mean_total_pressure"]) or (rough >= 0.02 and rough > noise["unevenness"]); worse.append(w)
        text.append(f"{solver}: above-body wing loses {100 * loss:.2f}% total pressure (limit 1%), unevenness changes by {rough:+.4f} (limit 0.02). Mesh error {100 * noise['mean_total_pressure']:.2f}% and {noise['unevenness']:.4f}. {'WORSE' if w else 'not worse'}")
    text.append("DECISION: " + ("not possible yet" if len(worse) < 2 else "reject the null hypothesis: the wing above the body disturbs the intake more" if all(worse) else "no airflow advantage was shown for the wing below the body"))
    (ROOT / "results/stage3b/decision.txt").write_text("\n".join(text) + "\n", encoding="utf-8"); print(*text, sep="\n")
