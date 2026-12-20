"""Are the tail, fin and ailerons found on the shortest, middle and longest wings in the run matrix (--all: on every one)? Builds each real shape with rough skin triangles only (no air, no SU2), then uses control.py's own search.
Usage: python scripts/tests/test_control_surfaces.py          about 1 minute per wing.   Writes results_pc/verification/control_surfaces.csv"""
import csv, json, math, sys
from pathlib import Path
import gmsh
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import control, shapes, wing_design
ROOT = shapes.ROOT; E = json.loads((ROOT / "config/experiment.json").read_text(encoding="utf-8")); ratios = E["screening"]["aspect_ratios"] if "--all" in sys.argv else (0.5, 1, 5, 10, 13, 20)
todo = [(ar, sw) for ar in ratios for _, sw in E["screening"]["points_mach_sweep"]] + [(ar, sw) for ar in (0.5, 10) for sw in (0, 15, 45)]; rows = [["aspect_ratio", "sweep_deg", "surface", "skin_m2", "other_side_m2", "result"]]
for ar, sw in todo:
    gmsh.initialize(); gmsh.option.setNumber("General.Terminal", 0); gmsh.option.setString("Geometry.OCCTargetUnit", "M")
    try:
        b = shapes.c608_oblique(sweep=sw, aspect_ratio=ar, pivot_pct=60, wing=wing_design.START); gmsh.model.occ.synchronize()
        skin = [t for _, t in gmsh.model.getBoundary(b["solid"], oriented=False)]
        for k, v in {"Mesh.MeshSizeMax": 0.12, "Mesh.MeshSizeFromCurvature": 8, "Mesh.MeshSizeMin": 0.03, "General.NumThreads": 1}.items(): gmsh.option.setNumber(k, v)
        gmsh.model.mesh.generate(2); ids, xyz, _ = gmsh.model.mesh.getNodes(); P = np.zeros((int(ids.max()) + 1, 3)); P[ids.astype(int)] = xyz.reshape(-1, 3)
        T = P[np.vstack([gmsh.model.mesh.getElements(2, t)[2][0].reshape(-1, 3).astype(int) for t in skin])]; area = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) / 2
        k = object.__new__(control.Condition); k.c, k.aircraft, k.sweep, k.mesh = T.mean(1), "Oblique", math.radians(sw), "x.su2"; real = control.load; control.load = lambda f: b["info"] if f.startswith("meshes/") else real(f)
        found = {n: float(area[k.part(n)].sum()) for n in (*control.SURFACES[:4], "fin")}; control.load = real
        for n, v in found.items():
            other = found.get(n.replace("left", "#").replace("right", "left").replace("#", "right"), v); rows.append([ar, sw, n, round(v, 3), round(other, 3), "PASS" if v > 0.1 and abs(v / max(other, 1e-9) - 1) <= (0.02 if ar >= 5 else 0.15) else "FAIL"])
    except Exception as e: rows.append([ar, sw, "shape", "", "", f"FAIL {type(e).__name__}: {str(e)[:120]}"])
    gmsh.finalize(); print(*[r for r in rows if r[:2] == [ar, sw]], sep="\n", flush=True)
(ROOT / "results_pc/verification").mkdir(parents=True, exist_ok=True)
with open(ROOT / "results_pc/verification/control_surfaces.csv", "w", newline="", encoding="utf-8") as f: csv.writer(f).writerows(rows)
bad = [r for r in rows[1:] if r[-1] != "PASS"]; print(f"{len(todo)} shapes.", "PASS" if not bad else f"FAIL: {len(bad)}"); sys.exit(bool(bad))
