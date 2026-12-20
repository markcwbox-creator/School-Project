"""Why did the ONERA wing's lift jump between meshes? Builds variants of one mesh, changing ONE thing each time, and runs them.

  python scripts/mesh_diagnosis.py NAME SIZE FRONT BACK ANGLE SEED [SURFACE] [GROWTH]      (a NAME that starts with "mirror" gives the lower skin the same triangles as the upper skin)
     SIZE     cell-size factor (1.4 = coarse)          FRONT, BACK   cell size at the front and back edge, as a factor of the normal edge size
     ANGLE    angle of attack in degrees               SEED          number that changes only where the mesher happens to put its points
     SURFACE  cell size on the rest of the skin, as a factor (1 = normal)          GROWTH  how fast cells grow away from the two long edges (0.18 = normal). Written in the name, not in the table
Adds one line to results_pc/mesh_diagnosis/summary.csv. The meshes go to meshes/DIAG_<name>.su2 (not on GitHub).
"""
import csv, json, os, subprocess, sys, time
from pathlib import Path
import gmsh
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import shapes

ROOT = Path(__file__).resolve().parent.parent; OUT = ROOT / "results_pc/mesh_diagnosis"; occ = gmsh.model.occ


def build(name, f, front, back, seed, surface=1.0, mirror=False, edge_growth=0.18):
    gmsh.initialize(); gmsh.option.setNumber("General.Terminal", 0); gmsh.option.setString("Geometry.OCCTargetUnit", "M")
    body = shapes.onera_m6(); occ.synchronize(); far_r, centre, s = body["far"], body["centre"], body["sizes"]
    air = occ.intersect([(3, occ.addSphere(*centre, far_r))], [(3, occ.addBox(centre[0] - 2 * far_r, 0, -2 * far_r, 4 * far_r, 2 * far_r, 4 * far_r))])[0]
    fluid, _ = occ.cut(air, body["solid"]); occ.synchronize(); far, sym, skin = [], [], []
    for _, t in gmsh.model.getBoundary(fluid, oriented=False):
        b = gmsh.model.getBoundingBox(2, t)
        (sym if gmsh.model.getType(2, t) == "Plane" and abs(occ.getCenterOfMass(2, t)[1]) < 1e-6 else far if b[3] - b[0] > far_r else skin).append(t)
    for n, tags in (("BODY", skin), ("FARFIELD", far), ("SYMMETRY", sym)): gmsh.model.addPhysicalGroup(2, tags, name=n)
    gmsh.model.addPhysicalGroup(3, [fluid[0][1]], name="FLUID")
    nose, tail, rest = [], [], []                                # the two long edges of the wing are straight lines along the span
    for c in sorted({abs(c) for _, c in gmsh.model.getBoundary([(2, t) for t in skin], combined=False, oriented=False)}):
        a, b = gmsh.model.getParametrizationBounds(1, c); p, q = (np.array(gmsh.model.getValue(1, c, [float(v[0])])) for v in (a, b)); p, q = (p, q) if p[1] < q[1] else (q, p)
        (nose if q[1] - p[1] > 1 and abs(p[0]) < 1e-3 else tail if q[1] - p[1] > 1 else rest).append(c)
    assert len(nose) == len(tail) == 1, (nose, tail, rest)
    field, fields = gmsh.model.mesh.field, []
    def grow(kind, tags, size, samples, g=s["growth"]):
        d = field.add("Distance"); field.setNumbers(d, kind, tags); field.setNumber(d, "Sampling", samples); m = field.add("MathEval"); field.setString(m, "F", f"{f} * ({size} + {g} * F{d})"); fields.append(m)
    grow("SurfacesList", skin, s["surface"] * surface, 120); grow("CurvesList", rest, s["edge"], 400); grow("CurvesList", nose, s["edge"] * front, 400, edge_growth); grow("CurvesList", tail, s["edge"] * back, 400, edge_growth)
    low = field.add("Min"); field.setNumbers(low, "FieldsList", fields); field.setAsBackgroundMesh(low)
    for k, v in {"Mesh.MeshSizeExtendFromBoundary": 0, "Mesh.MeshSizeFromPoints": 0, "Mesh.MeshSizeFromCurvature": 0, "Mesh.MeshSizeMax": f * far_r / 5, "Mesh.Algorithm": 5, "Mesh.Algorithm3D": 1, "Mesh.Optimize": 1,
                 "General.NumThreads": 1, "Mesh.RandomSeed": seed, "Mesh.RandomFactor": 1e-9 if seed == 1 else 1e-4}.items(): gmsh.option.setNumber(k, v)
    if mirror:                                                   # the lower skin gets exactly the same triangles as the upper skin, flipped
        side = {}
        for t in skin:
            z = occ.getCenterOfMass(2, t)[2]
            if abs(z) > 1e-4: side["up" if z > 0 else "low"] = t
        gmsh.model.mesh.setPeriodic(2, [side["low"]], [side["up"]], [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, -1, 0, 0, 0, 0, 1])
    gmsh.model.mesh.generate(3); gmsh.model.mesh.optimize("Relocate3D"); cells = len(gmsh.model.mesh.getElements(3)[1][0]); gmsh.option.setNumber("Mesh.SaveAll", 0); gmsh.write(str(ROOT / f"meshes/DIAG_{name}.su2")); gmsh.finalize(); return cells


def fly(name, mesh, alpha, threads=8, roe=False):
    run = OUT / name; run.mkdir(parents=True, exist_ok=True); cfg = (ROOT / "results_pc/runs/1_ONERA_M0.84_A+3.06_between/run.cfg").read_text()
    cfg = cfg.replace("AOA= 3.06", f"AOA= {alpha}").replace("../../../meshes/ONERA_between.su2", f"../../../meshes/DIAG_{mesh}.su2"); (run / "run.cfg").write_text(cfg)
    if roe:                                                      # SU2's other standard scheme: Roe (1981), second order (MUSCL), with the Venkatakrishnan limiter
        (run / "run.cfg").write_text(cfg.replace("CONV_NUM_METHOD_FLOW= JST", "CONV_NUM_METHOD_FLOW= ROE\nMUSCL_FLOW= YES\nSLOPE_LIMITER_FLOW= VENKATAKRISHNAN").replace("CFL_NUMBER= 25.0", "CFL_NUMBER= 10.0").replace("MGLEVEL= 3", "MGLEVEL= 0"))
    from run_case import SU2
    with open(run / "run.log", "w") as log: code = subprocess.run([str(SU2), "-t", str(threads), "run.cfg"], cwd=run, stdout=log, stderr=subprocess.STDOUT, creationflags=0x4000 if os.name == "nt" else 0).returncode
    rows = [[c.strip(' "') for c in r] for r in csv.reader(open(run / "history.csv"))]; last = dict(zip(rows[0], rows[-1])); return code, len(rows) - 1, float(last["CL"]), float(last["CD"]), float(last["relrms[Rho]"])


if __name__ == "__main__" and sys.argv[1] == "roe":                 # python scripts/mesh_diagnosis.py roe MESH ANGLE      flies an existing DIAG mesh with the Roe scheme
    mesh, alpha = sys.argv[2], float(sys.argv[3]); start = time.time(); code, steps, cl, cd, drop = fly(f"roe_{mesh}", mesh, alpha, roe=True); new = not (OUT / "roe.csv").exists()
    with open(OUT / "roe.csv", "a", newline="") as h: csv.writer(h).writerows(([["mesh", "angle_deg", "steps", "CL", "CD", "density_error_drop", "exit_code", "minutes"]] if new else []) + [[mesh, alpha, steps, cl, cd, drop, code, round((time.time() - start) / 60, 1)]])
    print("roe", mesh, steps, f"CL {cl:.5f} CD {cd:.6f} drop {drop:.1f} exit {code} {(time.time() - start) / 60:.1f} min"); sys.exit()
if __name__ == "__main__":
    name, f, front, back, alpha, seed = sys.argv[1], *map(float, sys.argv[2:6]), int(sys.argv[6]); surface = float(sys.argv[7]) if len(sys.argv) > 7 else 1.0; start = time.time(); OUT.mkdir(parents=True, exist_ok=True)
    cells = build(name, f, front, back, seed, surface, name.startswith("mirror"), float(sys.argv[8]) if len(sys.argv) > 8 else 0.18); code, steps, cl, cd, drop = fly(name, name, alpha); new = not (OUT / "summary.csv").exists()
    with open(OUT / "summary.csv", "a", newline="") as h:
        w = csv.writer(h)
        if new: w.writerow("name size_factor front_edge back_edge angle_deg seed surface cells steps CL CD density_error_drop exit_code minutes".split())
        w.writerow([name, f, front, back, alpha, seed, surface, cells, steps, cl, cd, drop, code, round((time.time() - start) / 60, 1)])
    print(name, cells, steps, f"CL {cl:.5f} CD {cd:.6f} drop {drop:.1f} exit {code} {(time.time() - start) / 60:.1f} min")
