"""Stage 1 check: compares our ONERA M6 runs with the wind tunnel and works out the mesh error.

Pressure: simulation is cut at the 7 measured stations and compared point by point with NASA Glenn's copy of the 1979 data.
"Away from the shock" leaves out points within 0.08 chord of the steepest upper-surface pressure rise between neighbouring measured points.
Mesh error: Grid Convergence Index, the exact steps in Celik et al. (2008).   Usage: python scripts/compare_onera.py
"""
import csv, json, math, re, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import su2_output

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


def gci(values, cells):
    """Celik et al. (2008). Inputs from fine to coarse. Returns order, fine-mesh and medium-mesh GCI."""
    f1, f2, f3 = values; r21, r32 = (cells[0] / cells[1]) ** (1 / 3), (cells[1] / cells[2]) ** (1 / 3); e21, e32 = f2 - f1, f3 - f2
    sign, p = math.copysign(1, e32 / e21), 2.0
    for _ in range(200): p = abs(math.log(abs(e32 / e21)) + math.log((r21 ** p - sign) / (r32 ** p - sign))) / math.log(r21)
    kind = "steady" if sign > 0 else "oscillating"
    return dict(behaviour=kind, observed_order=p, gci_fine=1.25 * abs(e21 / f1) / (r21 ** p - 1), gci_medium=1.25 * abs(e32 / f2) / (r32 ** p - 1), exact_estimate=(r21 ** p * f1 - f2) / (r21 ** p - 1))


def mesh_uncertainty(g, which):
    """The GCI of one mesh, as a fraction. which = 0 for the finest of the three, 1 for the middle one.
    Celik et al. (2008) use the same formula when results zig-zag ("oscillating"); they ask only that it be reported."""
    return g["gci_fine"] if which == 0 else g["gci_medium"]


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True); lines, runs = [], {}; levels = ["coarse", "medium", "fine"]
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
    three = levels[::-1][:3]; medium = three[1]                        # the finest three meshes
    cells = [json.loads((ROOT / f"meshes/ONERA_{l}.json").read_text())["cells"] for l in three]
    for q, lim in (("CL", 0.02), ("CD", 0.05)):
        v = [runs[l][q] for l in three]; g = gci(v, cells)
        lines.append([f"{q} " + " / ".join(three), " / ".join(f"{x:.6f}" for x in v), "information", ""])
        lines += [[f"{q} {k}", round(x, 5) if isinstance(x, float) else x, "information", ""] for k, x in g.items() if k != "gci_medium"]
        lines.append([f"{q} spread between these meshes", f"{100 * (max(v) - min(v)) / abs(v[0]):.2f}%", "information", ""])
        lines.append([f"{q} {medium}-mesh error (GCI)", f"{100 * mesh_uncertainty(g, 1):.2f}%", f"{100 * lim:.0f}% or less", "PASS" if g["gci_medium"] <= lim else "FAIL"])
    with open(OUT / "summary.csv", "w", newline="", encoding="utf-8") as fh: c = csv.writer(fh); c.writerow(["check", "value", "limit", "result"]); c.writerows(lines)
    for l in lines:
        if "station" not in l[0]: print(*l, sep=" | ")
