"""Draws both aircraft side by side from finished SU2 runs, coloured by air pressure.
Usage: python scripts/draw_aircraft.py <run folder> <run folder> <output.png>"""
import json, sys
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
import numpy as np

ROOT = Path(__file__).resolve().parent.parent


def load(run):
    run = Path(run); s = json.loads((run / "summary.json").read_text()); L = (ROOT / "meshes" / s["mesh"]).read_text().split("\n")
    i = next(k for k, l in enumerate(L) if l.startswith("NPOIN")); n = int(L[i].split("=")[1].split()[0]); P = np.array([l.split()[:3] for l in L[i + 1:i + 1 + n]], float)
    k = next(k for k, l in enumerate(L) if l.startswith("MARKER_TAG") and l.split("=")[1].strip() == "BODY"); m = int(L[k + 1].split("=")[1]); T = np.array([x.split()[1:4] for x in L[k + 2:k + 2 + m]], int)
    d = np.genfromtxt(run / "surface_flow.csv", delimiter=",", names=[ "id", "x", "y", "z", "r", "u", "v", "w", "e"], skip_header=1)
    p = np.full(n, np.nan); p[d["id"].astype(int)] = 0.4 * (d["e"] - 0.5 * (d["u"] ** 2 + d["v"] ** 2 + d["w"] ** 2) / d["r"])
    M = float(s["input_row"]["mach"]); pinf = float(np.nanmedian(p)); cfg = (run / "run.cfg").read_text()
    pinf = 1.0 if "FREESTREAM_PRESS_EQ_ONE" in cfg else 1 / (1.4 * M * M) if "FREESTREAM_VEL_EQ_ONE" in cfg else 1 / 1.4 if "FREESTREAM_VEL_EQ_MACH" in cfg else pinf
    return s, P[T], (p[T].mean(1) / pinf - 1) / (0.7 * M * M)


if __name__ == "__main__":
    runs = [load(a) for a in sys.argv[1:3]]; fig, ax = plt.subplots(3, 2, figsize=(15, 12.5), gridspec_kw=dict(height_ratios=[17, 17, 6]), facecolor="white", layout="constrained")
    for c, (s, T, cp) in enumerate(runs):
        for r, (a, b, dep, sg, name) in enumerate(((0, 1, 2, 1, "from above"), (0, 1, 2, -1, "from below"), (1, 2, 0, -1, "from the front"))):
            o = np.argsort(sg * T[:, :, dep].mean(1)); q = PolyCollection(T[o][:, :, [a, b]], array=cp[o], cmap="RdYlBu_r", clim=(-0.5, 0.5), edgecolors="face", linewidths=0.15); ax[r, c].add_collection(q)
            ax[r, c].set_aspect("equal"); ax[r, c].set_xlim(*((-0.5, 29.5) if a == 0 else (-9.5, 9.5))); ax[r, c].set_ylim(*((-8.5, 8.5) if b == 1 else (-2.6, 3.2))); ax[r, c].set_title(f"{'Original C608' if c == 0 else 'Oblique version'}, seen {name}", fontsize=12); ax[r, c].set_xlabel("metres")
    fig.colorbar(q, ax=ax, orientation="horizontal", fraction=0.025, label="Air pressure on the skin (pressure coefficient). Red: higher than the air around it. Blue: lower.")
    fig.savefig(sys.argv[3], dpi=90, bbox_inches="tight"); print(sys.argv[3])
