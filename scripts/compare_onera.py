"""Stage 1 check: compares our ONERA M6 runs with the wind tunnel and works out the mesh error.

Pressure: simulation is cut at the 7 measured stations and compared point by point with NASA Glenn's copy of the 1979 data.
"Away from the shock" leaves out points within 0.08 chord of the steepest upper-surface pressure rise between neighbouring measured points.
Mesh error: Eca and Hoekstra (2014), see mesh_error.py. The SU2 example mesh is not used for it.   Usage: python scripts/compare_onera.py
"""
import csv, json, math, re, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import mesh_error, su2_output

ROOT = Path(__file__).resolve().parent.parent; OUT = ROOT / "results/validation/onera_m6"
MACH, SPAN, ROOT_CHORD, TAPER, SWEEP = 0.8395, 1.1963, 0.8059, 0.562, math.tan(math.radians(30))
SKIP = 0.08                                             # chord fraction left out each side of a shock


def tunnel():
    zones = re.split(r"ZONE.*\n", (ROOT / "validation/onera_m6/nasa_glenn/ONERAb114.tec").read_text())[1:]
    return [np.array([[float(v) for v in l.split()[1:5]] for l in z.strip().splitlines()]) for z in zones]   # x/c, y/b, z/c, Cp


def surface(run_id):
    """Skin points, pressure coefficients and triangles of one run."""
    d = su2_output.read(ROOT / "results/runs" / run_id); return d["s"], d["P"], d["cp"], d["tri"]["BODY"]


def cut(P, cp, tri, y):
    """Points where skin triangles cross the plane at y: x/c, z/c, Cp."""
    out = []
    for a, b in ((0, 1), (1, 2), (2, 0)):
        i, j = tri[:, a], tri[:, b]; d = (P[i, 1] - y) * (P[j, 1] - y) < 0; i, j = i[d], j[d]; t = ((y - P[i, 1]) / (P[j, 1] - P[i, 1]))[:, None]
        out.append(np.hstack([P[i] + t * (P[j] - P[i]), (cp[i] + t[:, 0] * (cp[j] - cp[i]))[:, None]]))
    q = np.vstack(out); chord = ROOT_CHORD * (1 - (1 - TAPER) * y / SPAN); return np.column_stack([(q[:, 0] - y * SWEEP) / chord, q[:, 2] / chord, q[:, 3]])


def compare(run_id):
    s, P, cp, tri = surface(run_id); rows = []
    for k, T in enumerate(tunnel(), 1):
        c = cut(P, cp, tri, T[0, 1] * SPAN); up = T[T[:, 2] > 0]; up = up[np.argsort(up[:, 0])]; up = up[up[:, 0] > 0.05]
        steep = np.diff(up[:, 3]) / np.diff(up[:, 0]); m = int(np.argmax(steep)); shock = (up[m, 0] + up[m + 1, 0]) / 2
        for x, yb, z, c_t in T:
            side = c[np.sign(c[:, 1]) == np.sign(z)] if z else c; side = side[np.argsort(side[:, 0])]
            c_s = float(np.interp(x, side[:, 0], side[:, 2]))
            rows.append([k, yb, x, "upper" if z > 0 else "lower", c_t, round(c_s, 4), round(c_s - c_t, 4), "near shock" if z > 0 and abs(x - shock) < SKIP else "counted"])
    return s, rows


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True); lines, runs = [], {}; levels = ["coarse", "between", "medium", "fine"]
    if (ROOT / "results/runs/1_ONERA_M0.84_A+3.06_extrafine/summary.json").exists(): levels.append("extrafine")
    friction = ["rans"] if (ROOT / "results/runs/1_ONERA_M0.84_A+3.06_rans/summary.json").exists() else []      # the friction run is checked against the tunnel, but is not part of the mesh-error sum
    for level in levels + friction:
        limit = 0.07 if level == "rans" else 0.10; s, rows = compare(f"1_ONERA_M0.84_A+3.06_{level}"); runs[level] = s
        if s["status"] != "CONVERGED": sys.exit(f"{level} run is {s['status']}")
        with open(OUT / f"pressure_{level}.csv", "w", newline="", encoding="utf-8") as fh:
            c = csv.writer(fh); c.writerow(["station", "y_over_b", "x_over_c", "side", "Cp_tunnel", "Cp_simulation", "difference", "use"]); c.writerows(rows)
        far = [abs(r[6]) for r in rows if r[7] == "counted"]; mean, all_ = float(np.mean(far)), float(np.mean([abs(r[6]) for r in rows]))
        lines.append([f"{level}: mean Cp error away from shock", round(mean, 4), f"{limit:.2f} or less", "PASS" if mean <= limit else "FAIL"])
        lines.append([f"{level}: mean Cp error, every point", round(all_, 4), "information", ""])
        lines += [[f"{level}: station {k} mean Cp error away from shock", round(float(np.mean([abs(r[6]) for r in rows if r[0] == k and r[7] == "counted"])), 4), "information", ""] for k in range(1, 8)]
    cells = [json.loads((ROOT / f"meshes/ONERA_{l}.json").read_text())["cells"] for l in levels]             # SU2's own mesh is left out: it belongs to another family
    for q, lim in (("CL", 0.02), ("CD", 0.05)): lines += mesh_error.lines(q, [runs[l][q] for l in levels], levels, cells, levels[-1], lim)[1]
    with open(OUT / "summary.csv", "w", newline="", encoding="utf-8") as fh: c = csv.writer(fh); c.writerow(["check", "value", "limit", "result"]); c.writerows(lines)
    for l in lines:
        if "station" not in l[0]: print(*l, sep=" | ")
