"""Builds SU2 meshes with Gmsh. Every mesh in the study uses the same rules.

  python scripts/make_mesh.py --run RUN_ID        the mesh a run in the run list needs
  python scripts/make_mesh.py --run RUN_ID --size-factor 3     rough test mesh (name gets _TEST)

Going from coarse to medium to fine multiplies EVERY cell size by 1/1.4, which the mesh-error
method (GCI) requires. Writes meshes/<name>.su2 (too big for GitHub) and meshes/<name>.json.
A mesh that fails a check is not written.
"""
import argparse, csv, json, math, sys, time
from pathlib import Path
import gmsh
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import identity, run_list, shapes, wing_design

ROOT = Path(__file__).resolve().parent.parent
occ = gmsh.model.occ
LEVEL = {"tutorial": None, "coarse": 1.4, "between": 1.2, "medium": 1.0, "semifine": 1 / 1.2, "fine": 1 / 1.4, "extrafine": 1 / 1.96}
TARGET = json.loads((ROOT / "config/experiment.json").read_text(encoding="utf-8"))["cell_targets_millions"]
SHAPE = {"ONERA": (shapes.onera_m6, "ONERA_M6"), "F8": (shapes.f8, "F8_OWRA"),
         "Baseline": (shapes.c608_baseline, "C608"), "Oblique": (shapes.c608_oblique, "C608")}


def with_winner(row):
    """Rows marked WIN, TOP or BEST use the wing that Stage 3 picked (see scripts/wing_design.py)."""
    return wing_design.resolve(row)


def mesh_name(row):
    parts = [row["aircraft"]]
    if row["sweep_deg"] != "": parts.append(f"S{row['sweep_deg']}")
    if row["aircraft"] == "Oblique": parts += [f"AR{row['aspect_ratio']}", f"P{row['pivot_pct']}", row.get("wing") or wing_design.START]
    if "above_body" in row["note"]: parts.append("above")
    if row["note"] == "opengap": parts.append("opengap")      # D23: the two open-gap controls
    return "_".join(parts + [row["mesh"]])


def fingerprint(row):
    """One fingerprint of everything this row's friction-free mesh is made from (identity.py)."""
    row = with_winner(row); return identity.euler_mesh(mesh_name(row), row, LEVEL[row["mesh"]])


def points():
    ids, xyz, _ = gmsh.model.mesh.getNodes(); P = np.zeros((int(ids.max()) + 1, 3)); P[ids.astype(int)] = xyz.reshape(-1, 3)
    return P


def triangles(faces):
    return np.vstack([gmsh.model.mesh.getElements(2, t)[2][0].reshape(-1, 3).astype(int) for t in faces])


def enclosed_volume(faces):
    """Volume inside the skin triangles (divergence theorem). All triangles face the same way."""
    P, q = points(), triangles(faces)
    return float(abs(np.einsum("ij,ij->i", P[q[:, 0]], np.cross(P[q[:, 1]], P[q[:, 2]])).sum() / 6))


def turn_panels(skin, closed):
    """Makes the triangles of every skin panel face the same side as their neighbours'. Gmsh sometimes gets a whole panel the wrong way round on the oblique C608 (found 29 December), which would add its pressure with the wrong sign.
    Two panels that fit together use each shared edge once in each direction. Wrong panels are turned with Gmsh's own command; no point or cell moves. Stops if the skin still does not fit together. Returns the panels it turned."""
    def edges():
        q = [gmsh.model.mesh.getElements(2, t)[2][0].reshape(-1, 3).astype(np.int64) for t in skin]; own = np.repeat(np.arange(len(skin)), [3 * len(x) for x in q])
        e = np.vstack([np.vstack([x[:, [0, 1]], x[:, [1, 2]], x[:, [2, 0]]]) for x in q]); key = e.min(1) * 10 ** 10 + e.max(1); o = np.argsort(key, kind="stable"); key, own, up = key[o], own[o], (e[:, 0] < e[:, 1])[o]
        first = np.flatnonzero(np.r_[True, key[1:] != key[:-1]]); count = np.diff(np.r_[first, len(key)]); assert count.max() <= 2 and (not closed or count.min() == 2), "the skin has a hole or a double panel"
        a = first[count == 2]; return own[a], own[a + 1], up[a] == up[a + 1]                      # the two panels of each shared edge, and whether both run the same way (wrong)
    one, two, wrong = edges(); near = {}
    for a, b, w in np.unique(np.column_stack([one, two, wrong])[one != two], axis=0).tolist(): near.setdefault(a, []).append((b, w)); near.setdefault(b, []).append((a, w))
    turn, todo = {0: 0}, [0]
    while todo:
        a = todo.pop()
        for b, w in near.get(a, []):
            if b not in turn: turn[b] = turn[a] ^ w; todo.append(b)
    assert len(turn) == len(skin), "part of the skin is not connected to the rest"
    side = int(2 * sum(turn.values()) > len(skin)); out = [skin[i] for i, w in sorted(turn.items()) if w != side]      # the few are turned to match the many
    if out: gmsh.model.mesh.reverse([(2, t) for t in out])
    assert not edges()[2].any(), "the skin panels do not fit together"; return out


def knife_edges(skin, sharper_than=20.0, longer_than=0.1):
    """Lines where two skin panels meet at less than 20 degrees, like the back edge of a wing. Found from the shape itself, so every wing gets the same rule."""
    out = []
    for c in sorted({abs(c) for _, c in gmsh.model.getBoundary([(2, t) for t in skin], combined=False, oriented=False)}):
        panels = [t for t in gmsh.model.getAdjacencies(1, c)[0] if t in skin]; length = occ.getMass(1, c)
        if len(panels) != 2 or length < longer_than: continue
        (lo,), (hi,) = gmsh.model.getParametrizationBounds(1, c); angles = []
        for share in (0.3, 0.5, 0.7):
            u = lo + share * (hi - lo); p = np.array(gmsh.model.getValue(1, c, [u])); along = np.array(gmsh.model.getDerivative(1, c, [u])); along /= np.linalg.norm(along); into = []
            for t in panels:
                q = np.cross(np.array(gmsh.model.getNormal(t, gmsh.model.getParametrization(2, t, p))), along); step = 1e-3 * length
                def off(x): near = gmsh.model.getClosestPoint(2, t, x)[0]; return np.linalg.norm(near - x) if gmsh.model.isInside(2, t, near) else 9.0
                into.append(q if off(p + step * q) < off(p - step * q) else -q)
            angles.append(math.degrees(math.acos(float(np.clip(into[0] @ into[1], -1, 1)))))
        if np.median(angles) < sharper_than: out.append(c)
    return out


def wing_outline(wing, skin, sharp, sideways=0.5):
    """Edge lines of the wing that get the NASA edge rule (D16). A line of a wing panel counts if
    (1) it is a sharp edge (back edge), (2) it joins the wing to another part (body, post, symmetry plane), or
    (3) the skin on one side of it faces sideways or forward, |vertical part of the normal| under 0.5 (front edge, blunt back edge, tips).
    Seams across the flat top and bottom of the wing are left out."""
    W, out = set(wing), []
    for c in sorted({abs(c) for _, c in gmsh.model.getBoundary([(2, t) for t in wing], combined=False, oriented=False)}):
        every = gmsh.model.getAdjacencies(1, c)[0]; near = [t for t in every if t in skin]
        if c in sharp or any(t not in W for t in every): out.append(c); continue        # also the root at a symmetry plane
        (lo,), (hi,) = gmsh.model.getParametrizationBounds(1, c); p = gmsh.model.getValue(1, c, [(lo + hi) / 2])
        nz = [abs(gmsh.model.getNormal(t, gmsh.model.getParametrization(2, t, p))[2]) for t in near]
        if nz and min(nz) < sideways: out.append(c)
    return out


def front_edges(outline, wing, skin):
    """The outline lines where the wing's skin faces into the oncoming air (front edges). x points backwards, so the normal's x part is negative there."""
    out = []
    for c in outline:
        near = [t for t in gmsh.model.getAdjacencies(1, c)[0] if t in skin and t in set(wing)]
        if not near: continue
        (lo,), (hi,) = gmsh.model.getParametrizationBounds(1, c); p = np.array(gmsh.model.getValue(1, c, [(lo + hi) / 2])); N = np.zeros(3)
        for t in near:
            n = np.array(gmsh.model.getNormal(t, gmsh.model.getParametrization(2, t, p))); step = 1e-4
            if gmsh.model.isInside(3, gmsh.model.getEntities(3)[0][1], p + step * n): n = -n          # the only volume here is the air, so this makes every normal point out of the air, into the wing
            N -= n
        N /= max(np.linalg.norm(N), 1e-12)
        if N[0] < -0.2 and abs(N[2]) < 0.7: out.append(c)          # -0.2: the original C608's inner front edge is swept back so far that only 0.28 of its normal points forward
    return out


def build(row, test_factor=None, knife=None):
    make, key = SHAPE[row["aircraft"]]; level = row["mesh"]; made_from = None if test_factor or knife else fingerprint(row)      # taken before the build. A test mesh has none, so no run can use it
    started = time.time(); gmsh.initialize(); gmsh.option.setNumber("General.Terminal", 0); gmsh.option.setString("Geometry.OCCTargetUnit", "M")
    number = lambda k: float(row[k]) if row[k] != "" else 0.0
    body = make(sweep=number("sweep_deg"), aspect_ratio=number("aspect_ratio"), pivot_pct=number("pivot_pct"), wing=row.get("wing") or wing_design.START,
                position="above" if "above_body" in row["note"] else None, open_gap=row["note"] == "opengap")
    occ.synchronize()
    far_r, centre, f = body["far"], body["centre"], test_factor or LEVEL[level]
    R = shapes.DESIGN["mesh_rule"]; W = R["wing"]; key_w = {"ONERA": "ONERA", "F8": "F8", "Baseline": "C608"}.get(row["aircraft"])           # D16: NASA-hosted gridding guidelines
    chord, semi = (W[key_w]["mean_chord_m"], W[key_w]["semispan_m"]) if key_w else (body["info"]["wing_outline_area_m2"] / body["info"]["span_m"], body["info"]["span_m"] / 2)
    rule = R["edge_fraction"] * min(chord, semi)                                   # medium-mesh cell along every edge line of the skin
    far_r = max(far_r, R["farfield_chords"] * (W["C608"]["mean_chord_m"] if row["aircraft"] in ("Baseline", "Oblique") else chord))
    cad_area = sum(occ.getMass(2, t) for _, t in gmsh.model.getBoundary(body["solid"], oriented=False)
                   if not (body["half"] and abs(occ.getCenterOfMass(2, t)[1]) < 1e-6))
    air = [(3, occ.addSphere(*centre, far_r))]
    if body["half"]:
        air = occ.intersect(air, [(3, occ.addBox(centre[0] - 2 * far_r, 0, centre[2] - 2 * far_r, 4 * far_r, 2 * far_r, 4 * far_r))])[0]
    fluid, _ = occ.cut(air, body["solid"]); occ.synchronize()
    assert len(fluid) == 1, f"the air must be one connected region, found {len(fluid)}"

    # ---- name the boundaries
    far, sym, skin = [], [], []
    for _, signed in gmsh.model.getBoundary(fluid, oriented=True):
        t = abs(signed); b = gmsh.model.getBoundingBox(2, t)
        if body["half"] and gmsh.model.getType(2, t) == "Plane" and abs(occ.getCenterOfMass(2, t)[1]) < 1e-6: sym.append(t)
        elif b[3] - b[0] > far_r: far.append(t)
        else: skin.append(t)
    special = body["faces"](skin) if "faces" in body else {}
    groups = {"BODY": [t for t in skin if t not in special], "FARFIELD": far, "SYMMETRY": sym}
    for t, n in special.items(): groups.setdefault(n, []).append(t)
    for n, tags in groups.items():
        if tags: gmsh.model.addPhysicalGroup(2, tags, name=n)
    gmsh.model.addPhysicalGroup(3, [fluid[0][1]], name="FLUID")

    # ---- cell sizes
    s, field, fields = body["sizes"], gmsh.model.mesh.field, []
    def grow(kind, tags, size, samples, g=s["growth"]):
        d = field.add("Distance"); field.setNumbers(d, kind, tags); field.setNumber(d, "Sampling", samples)
        m = field.add("MathEval"); field.setString(m, "F", f"{f} * ({size} + {g} * F{d})"); fields.append(m)
    grow("SurfacesList", skin, s["surface"], 120 if len(skin) < 10 else 30)
    sharp, knife = knife_edges(skin), knife or s.get("knife_edge")
    wing = body["wing_faces"](skin) if "wing_faces" in body else skin; outline = wing_outline(wing, skin, sharp)
    grow("CurvesList", outline, rule, 1000, s.get("edge_growth", s["growth"]))     # D16: the wing's front and back edges, root and tip
    front = front_edges(outline, wing, skin); assert front, "no front edge found on this wing"
    grow("CurvesList", front, rule, 1000, R["front_growth"])                       # cells grow more slowly behind the front edge, where the air speeds up most
    if knife and sharp: grow("CurvesList", sharp, knife, 1000, s["edge_growth"])
    if "BYPASS_EXHAUST" in groups:                      # two thin places on the C608's nozzle need their own fine patches
        for size, x0, x1, y, z0, z1 in ((0.014, 26.95, 27.25, 0.5, -0.76, -0.58),      # the 3 cm bypass slot
                                        (0.025, 27.15, 27.70, 0.55, -0.65, -0.25)):    # the nozzle lip, where one bad cell stopped SU2 from finishing
            b = field.add("Box")
            for k, v in dict(VIn=size * f, VOut=1e3, XMin=x0, XMax=x1, YMin=-y, YMax=y, ZMin=z0, ZMax=z1).items(): field.setNumber(b, k, v)
            fields.append(b)
    low = field.add("Min"); field.setNumbers(low, "FieldsList", fields); field.setAsBackgroundMesh(low)
    curved = "per_circle" in s                          # aircraft also refine where the surface bends (leading edges, nose, tips)
    options = {"Mesh.MeshSizeExtendFromBoundary": -3 if curved else 0, "Mesh.MeshSizeFromPoints": 0,          # -3: edge cells set the size in the air, never across a skin panel (1 filled whole panels of the oblique wing with edge-size cells)
               "Mesh.MeshSizeFromCurvature": s.get("per_circle", s.get("curved_skin", 0)) / f,          # "curved_skin": the same rule on the plain ONERA wing, without the extra clean-up the aircraft need
               "Mesh.MeshSizeMin": f * min(s["smallest"], 0.014, rule) if curved else f * rule, "Mesh.MeshSizeMax": f * far_r / 5,
               "Mesh.Algorithm": 5 if not curved else 6, "Mesh.Algorithm3D": 1, "Mesh.Optimize": 1, "General.NumThreads": 1}
    for k, v in options.items(): gmsh.option.setNumber(k, v)
    gmsh.model.mesh.setOutwardOrientation(fluid[0][1])
    # Reference volume from a skin mesh twice as fine. (The CAD kernel's own volume was 1.5% off on the ONERA wing
    # when checked by hand, so it is not used.)
    gmsh.option.setNumber("Mesh.MeshSizeFactor", 0.5); gmsh.model.mesh.generate(2); turn_panels(skin, not body["half"]); reference = enclosed_volume(skin)
    gmsh.model.mesh.clear(); gmsh.option.setNumber("Mesh.MeshSizeFactor", 1.0)
    gmsh.logger.start()
    try: gmsh.model.mesh.generate(3)
    except Exception: print("\n".join(l for l in gmsh.logger.get() if "PLC" in l or "rror" in l or "ntersect" in l or "point" in l)[-1500:]); raise
    [gmsh.model.mesh.optimize(m) for m in (("", "Netgen", "Relocate3D", "Netgen", "Relocate3D", "Netgen") if curved else ("Relocate3D",))]

    turned = turn_panels(skin, not body["half"])

    # ---- checks
    tets = gmsh.model.mesh.getElements(3)[1][0]; n = len(tets)
    quality = np.array(gmsh.model.mesh.getElementQualities(tets, "minSICN")); P, q = points(), triangles(skin)
    area = float(np.linalg.norm(np.cross(P[q[:, 1]] - P[q[:, 0]], P[q[:, 2]] - P[q[:, 0]]), axis=1).sum() / 2)
    volume, target = enclosed_volume(skin), (TARGET[key][level] * 1e6)
    pct = lambda a, b: round((a / b - 1) * 100, 3)
    name = mesh_name(row) + ("_TEST" if test_factor else "")
    own = [t for t in skin if t not in special]             # skin that counts as the aircraft (no duct or engine faces)
    report = dict(mesh=name, made_from=made_from, gmsh_version=gmsh.__version__, build_minutes=round((time.time() - started) / 60, 1), wing_outline_lines=len(outline), front_edge_lines=len(front), front_edge_m=round(sum(occ.getMass(1, c) for c in front), 2), front_growth=R["front_growth"], wing_outline_m=round(sum(occ.getMass(1, c) for c in outline), 2), edge_rule_mm=round(1000 * f * rule, 3), mean_chord_m=round(chord, 4), semispan_m=round(semi, 4), farfield_m=round(far_r, 1), knife_edges_m=round(sum(occ.getMass(1, c) for c in sharp), 3), knife_edge_cell_mm=round(1000 * f * knife, 3) if knife else None, aircraft_skin_m2=round(sum(occ.getMass(2, t) for t in own), 5), size_factor=round(f, 4), cells=n, target_cells=int(target), off_target_pct=pct(n, target), skin_triangles=len(q),
                  skin_area_m2=round(area, 5), area_error_pct=pct(area, cad_area), volume_m3=round(volume, 6), volume_error_pct=pct(volume, reference),
                  worst_cell_quality=round(float(quality.min()), 4), inverted_cells=int((quality <= 0).sum()),
                  poor_cells_pct=round(float((quality < 0.1).mean() * 100), 4), faces={k: len(v) for k, v in groups.items() if v}, **body.get("info", {}))
    # ---- extra records (not judged): anything that may be useful later
    edges = np.linalg.norm(np.concatenate([P[q[:, 1]] - P[q[:, 0]], P[q[:, 2]] - P[q[:, 1]], P[q[:, 0]] - P[q[:, 2]]]), axis=1)
    report.update(skin_panels_turned=len(turned), points=int(len(gmsh.model.mesh.getNodes()[0])), python_version=sys.version.split()[0],
                  inputs={k: row.get(k, "") for k in ("run_id", "aircraft", "mesh", "sweep_deg", "aspect_ratio", "pivot_pct", "wing", "note")},
                  cell_quality_minSICN={"min": round(float(quality.min()), 4), "1st_percentile": round(float(np.percentile(quality, 1)), 4), "5th_percentile": round(float(np.percentile(quality, 5)), 4),
                                        "median": round(float(np.median(quality)), 4), "mean": round(float(quality.mean()), 4), "share_below_0.2_pct": round(float((quality < 0.2).mean() * 100), 4), "share_below_0.3_pct": round(float((quality < 0.3).mean() * 100), 4)},
                  skin_edge_length_mm={"min": round(1000 * float(edges.min()), 3), "5th_percentile": round(1000 * float(np.percentile(edges, 5)), 3), "median": round(1000 * float(np.median(edges)), 3),
                                       "95th_percentile": round(1000 * float(np.percentile(edges, 95)), 3), "max": round(1000 * float(edges.max()), 3)},
                  triangles_per_boundary={k: int(len(triangles(v))) for k, v in groups.items() if v}, reference_volume_m3=round(float(reference), 6), cad_skin_area_m2=round(float(cad_area), 5),
                  gmsh_options=options, size_fields={"surface_m": s["surface"], "growth_per_m": s["growth"], "edge_growth_per_m": s.get("edge_growth", s["growth"]), "curvature_cells_per_circle": s.get("per_circle", s.get("curved_skin")), "smallest_m": s.get("smallest")})
    bq = triangles(own); W = np.cross(P[bq[:, 1]] - P[bq[:, 0]], P[bq[:, 2]] - P[bq[:, 0]]) / 2; report["sideways_skin_imbalance_pct"] = round(100 * abs(float(W[:, 1].sum())) / float(np.abs(W[:, 1]).sum()), 4)
    checks = {"skin area within 0.5%": abs(report["area_error_pct"]) <= 0.5,
              "volume within 0.5%": abs(report["volume_error_pct"]) <= 0.5, "no inverted cells": report["inverted_cells"] == 0,
              "under 0.1% poor cells": report["poor_cells_pct"] < 0.1, "skin faces left and right equally (0.1%)": body["half"] or report["sideways_skin_imbalance_pct"] <= 0.1}
    report["cell_count_note"] = "Reported, not judged: the size rules define the mesh family (AIAA CFD Drag Prediction Workshop, 2008, items 2e and 2h)"
    report["checks"] = {k: "PASS" if v else "FAIL" for k, v in checks.items()}
    print(json.dumps(report, indent=2)); (ROOT / "meshes").mkdir(exist_ok=True)
    good = all(checks.values()) if not test_factor else report["inverted_cells"] == 0
    if good:
        gmsh.option.setNumber("Mesh.SaveAll", 0); tmp = ROOT / f"meshes/{name}.part.su2"; gmsh.write(str(tmp)); report["su2_sha256"] = identity.sha(tmp); tmp.replace(ROOT / f"meshes/{name}.su2")     # a half-written mesh can never be used
    (ROOT / f"meshes/{name}.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")      # written last: a build that was stopped leaves no valid report
    gmsh.finalize()
    return good


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--run", required=True); a.add_argument("--mesh", help="coarse, medium or fine: overrides the level in the run list"); a.add_argument("--size-factor", type=float); a.add_argument("--knife", type=float, help="test only: cell size at sharp back edges in metres, medium mesh"); args = a.parse_args()
    rows = {r["run_id"]: r for r in run_list.rows()}
    sys.exit(0 if build(with_winner(dict(rows[args.run], mesh=args.mesh or rows[args.run]["mesh"])), args.size_factor, args.knife) else 1)
