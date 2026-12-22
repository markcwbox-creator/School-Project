"""Reads the surface values SU2 saved for one run. Used by every script that needs pressures.

SU2 saves scaled numbers. With this study's setting (FREESTREAM_VEL_EQ_ONE) the undisturbed air has density 1 and speed 1,
so its pressure is 1 / (1.4 Mach^2). Every read is checked: adding up the pressures must give SU2's own lift and drag.
"""
import csv, json, math
from pathlib import Path
import numpy as np
import identity

ROOT = Path(__file__).resolve().parent.parent


def mesh_triangles(path, wanted=("BODY", "FAN_FACE")):
    """{marker: skin triangles as point numbers}, read line by line because a mesh can be several GB."""
    out = {}
    with open(path, encoding="utf-8") as f:
        for l in f:
            if l.startswith("MARKER_TAG="):
                name, n = l.split("=")[1].strip(), int(next(f).split("=")[1]); T = [next(f) for _ in range(n)]
                if name in wanted: out[name] = np.array([t.split()[1:4] for t in T], int)
    return out


def save_triangles(mesh, folder):
    with open(Path(folder) / "surface_triangles.csv", "w", newline="", encoding="utf-8") as f:
        f.write("marker,point_1,point_2,point_3\n"); [f.write(f"{n},{a},{b},{c}\n") for n, T in mesh_triangles(mesh).items() for a, b, c in T.tolist()]


def run_triangles(folder, s):
    """The triangles a run was flown on: its own copy, or its mesh file if that is still exactly the same file."""
    f = Path(folder) / "surface_triangles.csv"
    if not f.exists(): return mesh_triangles(identity.flown_mesh(s))
    out = {}
    for r in list(csv.reader(open(f, encoding="utf-8")))[1:]: out.setdefault(r[0], []).append(r[1:])
    return {n: np.array(t, int) for n, t in out.items()}


def read(folder):
    """summary, points, pressure coefficient, total pressure (fraction of undisturbed air), Mach, momentum, {marker: triangles}"""
    folder = Path(folder); s = json.loads((folder / "summary.json").read_text()); cfg = (folder / "run.cfg").read_text(); M = float(s["input_row"]["mach"])
    assert "REF_DIMENSIONALIZATION= FREESTREAM_VEL_EQ_ONE" in cfg, "unknown scaling in run.cfg"
    v = np.array([[float(x) for x in r] for r in list(csv.reader(open(folder / "surface_flow.csv")))[1:]]); P, rho, mom, e = v[:, 1:4], v[:, 4], v[:, 5:8], v[:, 8]
    speed2 = (mom ** 2).sum(1) / rho ** 2; p = 0.4 * (e - rho * speed2 / 2); air = 1 / (1.4 * M * M); cp = (p - air) / 0.5; m2 = speed2 * rho / (1.4 * p)
    total = p * (1 + 0.2 * m2) ** 3.5 / (air * (1 + 0.2 * M * M) ** 3.5); row_of = {int(i): j for j, i in enumerate(v[:, 0])}
    tri = {n: np.vectorize(row_of.__getitem__)(t) for n, t in run_triangles(folder, s).items()}
    X = P[tri["BODY"]]; F = -cp[tri["BODY"]].mean(1)[:, None] * np.cross(X[:, 1] - X[:, 0], X[:, 2] - X[:, 0]) / 2; a = math.radians(float(s["input_row"]["alpha_deg"])); area = float(cfg.split("REF_AREA=")[1].split()[0])
    lift, drag = (F[:, 2] * math.cos(a) - F[:, 0] * math.sin(a)) / area, (F[:, 0] * math.cos(a) + F[:, 2] * math.sin(a)) / area
    if lift.sum() * s["CL"] < 0: lift, drag, F = -lift, -drag, -F              # triangles stored facing inward
    friction_run = s["input_row"]["solver"] == "RANS"                     # skin friction is not a pressure, so only lift can be compared there
    assert abs(lift.sum() - s["CL"]) < (0.01 if friction_run else 0.005) and (friction_run or abs(drag.sum() - s["CD"]) < 0.002), f"pressures add up to lift {lift.sum():.4f}, drag {drag.sum():.4f}; SU2 says {s['CL']:.4f}, {s['CD']:.4f}"
    return dict(s=s, P=P, cp=cp, total=total, mach=np.sqrt(m2), momentum=mom, tri=tri, force=F / area, lift=lift, drag=drag)
