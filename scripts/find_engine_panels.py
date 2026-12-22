"""Finds which panels of NASA's C608 are inside the engine. Run once; the answer is saved in config/engine_panels.json.   Needs meshes/old_tests/Baseline_coarse.su2.

Nozzle: every panel within 0.456 m of the engine's axis is inside the outer shroud.
Intake: a panel is inside if the air in front of it runs into another wall within 1 m. The air side comes from the mesh, whose triangles all
face the same way. The directions stored in the CAD file are not used, because they differ between left and right."""
import json
import gmsh
import numpy as np
from scipy.spatial import cKDTree
import shapes
from make_friction_mesh import ROOT, read_skin, volume6

P, T = read_skin(ROOT / "meshes/old_tests/Baseline_coarse.su2"); tri = np.vstack([v for k, v in T.items() if k != "FARFIELD"])
if volume6(P, tri) < 0: tri = tri[:, ::-1]
V = P[tri]; mid = V.mean(1); N = np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0]); N /= np.linalg.norm(N, axis=1)[:, None]; tree = cKDTree(mid); near = V[(mid[:, 0] > 20) & (mid[:, 0] < 25)]


def distance(q, n):
    """How far the air in front of a point goes before it meets a wall."""
    u, v = near[:, 1] - near[:, 0], near[:, 2] - near[:, 0]; h = np.cross(n, v); d = (u * h).sum(1); ok = abs(d) > 1e-14; f = 1 / np.where(ok, d, 1); w = q + 1e-3 * n - near[:, 0]; a = f * (w * h).sum(1); k = np.cross(w, u); b = f * (k @ n); s = f * (v * k).sum(1)
    hit = ok & (a >= 0) & (b >= 0) & (a + b <= 1) & (s > 1e-3); return s[hit].min() if hit.any() else np.inf


gmsh.initialize(); gmsh.option.setNumber("General.Terminal", 0); gmsh.option.setString("Geometry.OCCTargetUnit", "M"); occ = shapes.occ; body = shapes.c608_baseline()["solid"]; occ.synchronize(); found = []
for _, t in gmsh.model.getBoundary(body, oriented=False):
    c = np.array(occ.getCenterOfMass(2, t)); b = gmsh.model.getBoundingBox(2, t); area = occ.getMass(2, t)
    if abs(c[1]) > 0.5 or b[0] < 21.2 or b[3] > 27.95 or (gmsh.model.getType(2, t) == "Plane" and (abs(area - 0.487) < 0.01 or abs(c[0] - 27.013) < 0.02)): continue
    intake = b[3] < 23.97; x0, z0, x1, z1 = (21.30, 0.39, 23.90, -0.148) if intake else (26.42, -0.261, 27.80, -0.300)
    if not intake and b[0] < 26.35: continue
    lo, hi = gmsh.model.getParametrizationBounds(2, t); uv = [(lo[0] + f * (hi[0] - lo[0]), lo[1] + g * (hi[1] - lo[1])) for f in np.linspace(0.06, 0.94, 12) for g in np.linspace(0.06, 0.94, 12)]; uv = np.array([p for p in uv if gmsh.model.isInside(2, t, list(p), parametric=True)])
    if not len(uv): continue
    Q = np.array(gmsh.model.getValue(2, t, uv.ravel())).reshape(-1, 3); r = np.hypot(Q[:, 1], Q[:, 2] - z0 - (Q[:, 0] - x0) / (x1 - x0) * (z1 - z0)); share = None
    if intake:
        if r.max() > 0.80: continue
        pts = tree.query(Q[np.linspace(0, len(Q) - 1, min(25, len(Q))).astype(int)])[1]; share = float(np.mean([distance(mid[i], N[i]) < 1.0 for i in pts])); inside = share > 0.5
    else: inside = r.max() < 0.456
    if inside or (share or 0) > 0.1: found.append(dict(centre_m=[round(float(v), 3) for v in c], area_m2=round(area, 4), place="intake" if intake else "nozzle", enclosed_share=share, inside=bool(inside)))
gmsh.finalize(); found.sort(key=lambda p: (p["place"], p["centre_m"][0], abs(p["centre_m"][1]))); side = [sum(p["area_m2"] for p in found if p["inside"] and e * p["centre_m"][1] > 1e-3) for e in (1, -1)]
for p in found: print(p)
print("inside area, right and left:", np.round(side, 4)); assert abs(side[0] - side[1]) < 0.01 * max(side)
(ROOT / "config/engine_panels.json").write_text("{\n  \"_readme\": \"Panels of NASA's C608 file that are inside the engine. Found by scripts/find_engine_panels.py. Not counted as aircraft drag.\",\n  \"inside\": [\n" + ",\n".join("    " + json.dumps({k: p[k] for k in ("centre_m", "area_m2", "place")}) for p in found if p["inside"]) + "\n  ]\n}\n", encoding="utf-8")
