"""Measures NASA's C608 file, then removes its wing to make the body for the oblique wing.

Reads geometry/c608_boomworkshop_v5_whole.stp and never changes it.
Writes geometry/c608_summary.json and geometry/c608_body_no_wing.step.
"""
import json
from collections import Counter
from pathlib import Path
import gmsh
import numpy as np

GEO = Path(__file__).resolve().parent.parent / "geometry"
SIDE = 0.52                  # body side wall, metres from the centreline
WING_X = (12.3, 25.5)        # wing lies between these stations, metres from the nose
occ = gmsh.model.occ


def skin():
    """Surface triangles (n x 3 corners x 3 coordinates), and edges not shared by exactly 2 triangles."""
    gmsh.model.mesh.generate(2)
    ids, xyz, _ = gmsh.model.mesh.getNodes()
    pts = np.zeros((int(ids.max()) + 1, 3)); pts[ids.astype(int)] = xyz.reshape(-1, 3)
    tri = np.vstack([n.reshape(-1, 3).astype(int) for _, s in gmsh.model.getEntities(2)
                     for e, n in zip(*(gmsh.model.mesh.getElements(2, s)[i] for i in (0, 2))) if e == 2])
    edges = Counter(tuple(sorted(e)) for a, b, c in tri.tolist() for e in ((a, b), (b, c), (c, a)))
    return pts[tri], sum(v != 2 for v in edges.values())


def chord(t, y):
    """Front and back of the wing at distance y from the centreline."""
    xs, last = [], 24.5 if y < 1.0 else WING_X[1]    # before 24.5 m the tail has not started
    for p, q in ((0, 1), (1, 2), (2, 0)):
        a, b = t[:, p], t[:, q]; hit = (a[:, 1] - y) * (b[:, 1] - y) < 0; a, b = a[hit], b[hit]
        xs.append(a[:, 0] + (y - a[:, 1]) / (b[:, 1] - a[:, 1]) * (b[:, 0] - a[:, 0]))
    xs = np.concatenate(xs); xs = xs[(xs > WING_X[0]) & (xs < last)]
    return float(xs.min()), float(xs.max())


gmsh.initialize()
for k, v in {"General.Terminal": 0, "Mesh.MeshSizeMin": 0.02, "Mesh.MeshSizeMax": 0.12,
             "Mesh.MeshSizeFromCurvature": 12, "Mesh.Algorithm": 5}.items():
    gmsh.option.setNumber(k, v)
gmsh.option.setString("Geometry.OCCTargetUnit", "M")
halves = occ.importShapes(str(GEO / "c608_boomworkshop_v5_whole.stp")); occ.synchronize()
volumes = [occ.getMass(*h) for h in halves]
tris, _ = skin()
tris = tris[np.abs(tris[:, :, 1]).max(1) > 1e-4]     # drop the two inside walls on the centreline
normal = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]) / 2
mid = tris.mean(1); y = np.abs(mid[:, 1])
wing = (y > SIDE) & (mid[:, 0] > WING_X[0]) & (mid[:, 0] < WING_X[1]) & ~((mid[:, 0] > 24.5) & (y < 1.0))
exposed = float(np.abs(normal[wing, 2]).sum() / 2)
size = np.linalg.norm(normal, axis=1); wetted = float(size[wing & (np.abs(normal[:, 2]) > 0.5 * size)].sum())    # wing skin touching air; steep faces belong to the body side
(f1, b1), (f2, b2) = chord(tris, 0.55), chord(tris, 0.80)
side_chord = b1 - f1; slope = ((b2 - f2) - side_chord) / 0.25
centre_chord = side_chord - slope * 0.55
gross = exposed + SIDE * (centre_chord + side_chord)

gmsh.model.mesh.clear()
boxes = []
for s in (1, -1):            # everything outboard of the body side, from the wing front to the wing tip
    boxes += [(3, occ.addBox(12.3, SIDE if s > 0 else -SIDE - 5, -2, 12.25, 5, 3)),
              (3, occ.addBox(24.5, 1.0 if s > 0 else -6.0, -2, 1.0, 5, 3))]
cut, _ = occ.cut(halves, boxes)
body, _ = occ.fuse(cut[:1], cut[1:]); occ.synchronize()
body_tris, gaps = skin()
gmsh.write(str(GEO / "c608_body_no_wing.step"))
r3 = lambda v: round(float(v), 3)
out = {
    "length_m": r3(np.ptp(tris[:, :, 0])), "span_m": r3(np.ptp(tris[:, :, 1])),
    "skin_area_m2": r3(np.linalg.norm(normal, axis=1).sum()), "volume_m3": r3(sum(volumes)),
    "left_right_volume_difference_pct": r3(abs(volumes[0] - volumes[1]) / volumes[0] * 100),
    "wing_wetted_area_m2": r3(wetted),
    "wing_area_outside_body_m2": r3(exposed), "wing_area_through_body_m2": r3(gross),
    "wing_chord_at_body_side_m": r3(side_chord), "wing_aspect_ratio": r3(np.ptp(tris[:, :, 1]) ** 2 / gross),
    "nasa_reference_area_m2": 74.32,
    "body_without_wing": {"solids": len(body), "volume_m3": r3(occ.getMass(*body[0])), "open_mesh_edges": gaps},
    "removed_wing_volume_m3": r3(sum(volumes) - occ.getMass(*body[0])),
}
(GEO / "c608_summary.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
print(json.dumps(out, indent=2)); gmsh.finalize()
