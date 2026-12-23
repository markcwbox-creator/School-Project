"""Stage 1 check: compares our ONERA M6 runs with the wind tunnel and works out the mesh error.

Pressure: simulation is cut at the 7 measured stations and compared point by point with NASA Glenn's copy of the 1979 data.
"Away from the shock" leaves out points within 0.08 chord of the steepest upper-surface pressure rise between neighbouring measured points.
Mesh error: Eca and Hoekstra (2014), see mesh_error.py. The SU2 example mesh is not used for it.
Pass rule (D9): NASA-STD-7009B overlap, see overlap.py. It judges the HIGH resolution only, because the tunnel had friction and the low resolution has none
(22 December). The low resolution is compared with the high one by friction_check.py; its pressures are reported here as information.
Every measured point away from the shock must overlap:
|Cp simulated - Cp measured| <= mesh error of that point + 0.02 (AGARD-AR-138, section 6.1.1).   Usage: python scripts/compare_onera.py
"""
import csv, json, math, re, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import finished, identity, mesh_error, overlap, su2_output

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
    OUT.mkdir(parents=True, exist_ok=True); lines, runs, cps = [], {}, {}; done = lambda l: (ROOT / f"results/runs/1_ONERA_M0.84_A+3.06_{l}/summary.json").exists()
    levels = [l for l in overlap.levels("ONERA", "Euler") if done(l)]; friction = [l for l in overlap.LEVELS["RANS"] if done(l)]          # the SU2 example mesh is left out
    for level in levels + friction:
        s, rows = compare(f"1_ONERA_M0.84_A+3.06_{level}"); runs[level] = s; cps[level] = np.array([r[5] for r in rows]); counted = np.array([r[7] == "counted" for r in rows]); measured = np.array([r[4] for r in rows])
        if s["status"] != "CONVERGED": sys.exit(f"{level} run is {s['status']}")
        with open(OUT / f"pressure_{level}.csv", "w", newline="", encoding="utf-8") as fh:
            c = csv.writer(fh); c.writerow(["station", "y_over_b", "x_over_c", "side", "Cp_tunnel", "Cp_simulation", "difference", "use"]); c.writerows(rows)
        far = [abs(r[6]) for r in rows if r[7] == "counted"]; mean, all_ = float(np.mean(far)), float(np.mean([abs(r[6]) for r in rows]))
        lines.append([f"{level}: mean Cp error away from shock", round(mean, 4), "information", ""])
        lines.append([f"{level}: mean Cp error, every point", round(all_, 4), "information", ""])
        lines += [[f"{level}: station {k} mean Cp error away from shock", round(float(np.mean([abs(r[6]) for r in rows if r[0] == k and r[7] == "counted"])), 4), "information", ""] for k in range(1, 8)]
    cell = lambda l: identity.mesh_facts(runs[l])["cells"]
    for family, used in ((levels, "medium"), (friction, "rans")):
        if used not in family: lines.append([f"{used}: pressure overlap with the tunnel", "run not finished", "", "FAIL"]); continue
        U = overlap.per_point({l: cps[l] for l in family}, {l: cell(l) for l in family})
        if U is None: lines.append([f"{used}: pressure overlap with the tunnel", f"mesh test needs 4 meshes, {len(family)} finished", "", "FAIL"]); continue
        ok = np.abs(cps[used] - measured) <= U + overlap.TUNNEL["ONERA_M6"]["Cp"]
        lines.append([f"{used}: measured points away from the shock whose ranges overlap", f"{int(ok[counted].sum())} of {int(counted.sum())}", *(("all (NASA-STD-7009B)", "PASS" if ok[counted].all() else "FAIL") if used == "rans" else ("information", ""))])
        lines.append([f"{used}: median pressure mesh error of those points", round(float(np.median(U[counted])), 4), "information", ""])
        for q in ("CL", "CD"):
            share, info = mesh_error.lines(q, [runs[l][q] for l in family], family, [cell(l) for l in family], used, 1.0)
            value, limit, ok = overlap.cap_check(share); capped = q == "CD"          # D9: only drag has a cap, because drag decides the fuel
            lines += info[:-1] + [[f"{q} {used}-mesh error (95%), used as the uncertainty", value, limit if capped else "information", ("PASS" if ok else "FAIL") if capped else ""]]
    with open(OUT / "summary.csv", "w", newline="", encoding="utf-8") as fh: c = csv.writer(fh); c.writerow(["check", "value", "limit", "result"]); c.writerows(lines)
    identity.record_inputs(OUT / "summary.csv", finished.summaries())
    for l in lines:
        if "station" not in l[0]: print(*l, sep=" | ")
