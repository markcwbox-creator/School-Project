"""Builds a friction (RANS) mesh for a whole aircraft or wing: thin prism layers on the skin, tetrahedra everywhere else.

  python scripts/make_friction_mesh.py --run RUN_ID [--skin coarse]

1. Reads the skin triangles of the finished Euler mesh, so the shape is exactly the one already checked. (A half wing is mirrored into a whole one.)
2. Gives every skin point a direction that faces away from all its triangles.
3. Grows layers along those directions. The first is thin enough for the slowest air at the skin (y+ = 1). Each next one is up to 25% thicker.
   On a knife edge no direction faces away from both sides, so the layers shrink to nothing there (prisms become pyramids).
   Where two walls are close, or the skin folds inward, the whole stack is squeezed so that layers never collide.
4. Fills the space out to the far boundary with Gmsh tetrahedra.  5. Checks every cell and writes meshes/<name>.su2 and .json.
"""
import argparse, csv, json, math, sys
from pathlib import Path
import gmsh
import numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0, str(Path(__file__).resolve().parent))
import identity, run_list
from make_mesh import mesh_name, with_winner

ROOT = Path(__file__).resolve().parent.parent; C = json.loads((ROOT / "config/friction_mesh.json").read_text(encoding="utf-8"))


def read_skin(path):
    lines = path.read_text().split("\n"); k = next(i for i, l in enumerate(lines) if l.startswith("NPOIN=")); n = int(lines[k].split("=")[1].split()[0])
    P = np.array([l.split()[:3] for l in lines[k + 1:k + 1 + n]], float); T = {}
    for i, l in enumerate(lines):
        if l.startswith("MARKER_TAG="): m = int(lines[i + 1].split("=")[1]); T[l.split("=")[1].strip()] = np.array([x.split()[1:4] for x in lines[i + 2:i + 2 + m]], int)
    return P, T


def whole(P, T):
    """Turns a half model into a whole one by mirroring it. Points on the centre plane are shared."""
    T.pop("SYMMETRY"); used = np.unique(np.vstack(list(T.values()))); new = np.full(len(P), -1); new[used] = np.arange(len(used)); P = P[used]; T = {k: new[v] for k, v in T.items()}
    edge = {}
    for a, b, c in np.vstack(list(T.values())):
        for e in ((a, b), (b, c), (c, a)): e = tuple(sorted(e)); edge[e] = edge.get(e, 0) + 1
    rim = np.unique([p for e, n in edge.items() if n == 1 for p in e]); assert np.abs(P[rim, 1]).max() < 1e-6, "open edge away from the centre plane"
    P[rim, 1] = 0; other = np.arange(len(P)) + len(P); other[rim] = rim; Q = np.vstack([P, P * [1, -1, 1]]); T = {k: np.vstack([v, other[v][:, ::-1]]) for k, v in T.items()}
    used = np.unique(np.vstack(list(T.values()))); new = np.full(len(Q), -1); new[used] = np.arange(len(used)); return Q[used], {k: new[v] for k, v in T.items()}


def volume6(P, t): return np.einsum("ij,ij->i", P[t[:, 0]], np.cross(P[t[:, 1]], P[t[:, 2]])).sum()


def directions(P, tri):
    """Outward direction at each point that makes the smallest angle with all its triangles as large as possible."""
    N = np.cross(P[tri[:, 1]] - P[tri[:, 0]], P[tri[:, 2]] - P[tri[:, 0]]); N /= np.linalg.norm(N, axis=1)[:, None]; n = len(P); D = np.zeros((n, 3)); flat = tri.ravel(); per = np.repeat(np.arange(len(tri)), 3)
    ang = np.zeros((len(tri), 3))
    for k in range(3): a, b = P[tri[:, (k + 1) % 3]] - P[tri[:, k]], P[tri[:, (k + 2) % 3]] - P[tri[:, k]]; ang[:, k] = np.arccos(np.clip((a * b).sum(1) / np.linalg.norm(a, axis=1) / np.linalg.norm(b, axis=1), -1, 1))
    np.add.at(D, flat, N[per] * ang.ravel()[:, None]); D /= np.linalg.norm(D, axis=1)[:, None] + 1e-30
    for i in range(300):                                  # repeatedly lean towards the triangle that is seen worst
        dot = (D[flat] * N[per]).sum(1); worst = np.full(n, 2.0); np.minimum.at(worst, flat, dot); pick = dot <= worst[flat] + 1e-9; add = np.zeros((n, 3)); np.add.at(add, flat[pick], N[per[pick]]); move = worst < 0.95
        D[move] += (0.2 / (1 + i / 20)) * add[move] / (np.linalg.norm(add[move], axis=1)[:, None] + 1e-30); D /= np.linalg.norm(D, axis=1)[:, None]
    dot = (D[flat] * N[per]).sum(1); worst = np.full(n, 2.0); np.minimum.at(worst, flat, dot); return D, worst


def room(P, D, most):
    """Distance from each point to the next wall it faces (up to 'most')."""
    tree = cKDTree(P); gap = np.full(len(P), np.inf)
    for t in np.geomspace(most / 300, most, 40):
        left = np.isinf(gap); d, _ = tree.query(P[left] + D[left] * t, workers=-1); hit = d < 0.5 * t; idx = np.where(left)[0][hit]; gap[idx] = 1.5 * t
    return gap


def heights(T, first, layers):
    """Layer heights (points x layers+1) that add up to T. Growth is solved for each point."""
    first = np.minimum(first, T / layers); lo, hi = np.ones(len(T)), np.full(len(T), 3.0)
    for _ in range(60): r = (lo + hi) / 2; big = first * np.where(r - 1 < 1e-9, layers, (r ** layers - 1) / np.maximum(r - 1, 1e-12)) > T; hi = np.where(big, r, hi); lo = np.where(big, lo, r)
    k = np.arange(layers + 1)[None]; r = lo[:, None]; h = first[:, None] * np.where(r - 1 < 1e-9, k, (r ** k - 1) / np.maximum(r - 1, 1e-12)); return h / np.maximum(h[:, -1:], 1e-30) * T[:, None], first, lo


def corners(a, b, c, d, e, f):
    """Volume at each of a prism's six corners. All positive means the cell is not folded."""
    det = lambda o, x, y, z: np.einsum("ij,ij->i", np.cross(x - o, y - o), z - o); return np.column_stack([det(a, b, c, d), det(b, c, a, e), det(c, a, b, f), det(d, f, e, a), det(e, d, f, b), det(f, e, d, c)])


def crossings(S, tri, E):
    """Points of the outer shell where one of its edges passes through one of its triangles."""
    c, big = S[tri].mean(1), np.linalg.norm(S[tri] - S[tri].mean(1)[:, None], axis=2).max(1); mid = S[E].mean(1); _, near = cKDTree(c).query(mid, k=48, workers=-1); hit = np.zeros(len(S), bool)
    for k in range(48):
        t = tri[near[:, k]]; share = (t[:, :, None] == E[:, None, :]).any((1, 2)); go = np.where(~share)[0]; a, b = S[E[go, 0]], S[E[go, 1]]; p0, p1, p2 = (S[t[go, i]] for i in range(3)); u, v, d = p1 - p0, p2 - p0, b - a; h = np.cross(d, v); det = (u * h).sum(1); ok = np.abs(det) > 1e-18; f = 1 / np.where(ok, det, 1)
        w = a - p0; x = f * (w * h).sum(1); q = np.cross(w, u); y = f * (d * q).sum(1); z = f * (v * q).sum(1); m = ok & (x >= -1e-6) & (y >= -1e-6) & (x + y <= 1 + 1e-6) & (z >= -1e-6) & (z <= 1 + 1e-6); g = go[m]; hit[E[g].ravel()] = True; hit[t[g].ravel()] = True
    return hit


def build(row, first, skin_level, out_name):
    base = dict(row, mesh=skin_level); src = ROOT / "meshes" / (mesh_name(base) + ".su2")
    if not src.exists(): sys.exit(f"build the Euler mesh first: {src.name}")
    skin_report = identity.report(src.stem)
    if skin_report.get("su2_sha256") != identity.sha(src): sys.exit(f"{src.name} does not belong to its report. Build it again")
    P, T = read_skin(src)
    if "SYMMETRY" in T: P, T = whole(P, T)
    walls = [k for k in T if k != "FARFIELD"]; tri = np.vstack([T[k] for k in walls]); ids = np.unique(tri); new = np.full(len(P), -1); new[ids] = np.arange(len(ids)); X = P[ids]; tri = new[tri]; far_ids = np.unique(T["FARFIELD"])
    if volume6(X, tri) < 0: tri = tri[:, ::-1]                       # all triangles face the air
    D, seen = directions(X, tri); flat = seen < C["least_view"]; E = np.vstack([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]]); L = np.linalg.norm(X[E[:, 0]] - X[E[:, 1]], axis=1); size = np.zeros(len(X)); cnt = np.zeros(len(X)); np.add.at(size, E.ravel(), np.repeat(L, 2)); np.add.at(cnt, E.ravel(), 1); size /= cnt
    g, want = C["layer_growth_max"], C["last_layer_to_skin_size"] * size; layers = min(C["most_layers"], int(math.ceil(math.log(np.percentile(want, 90) / first) / math.log(g))) + 1); full = first * (g ** layers - 1) / (g - 1)
    H = np.minimum(full, want * g / (g - 1)); gap = room(X, D, 4 * H.max()); H = np.minimum(H, C["share_of_gap"] * gap)
    def calm(H):
        """Neighbouring stacks may differ by at most half their distance, so the outer shell stays smooth."""
        for _ in range(60): before = H.copy(); np.minimum.at(H, E[:, 0], H[E[:, 1]] + 0.35 * L); np.minimum.at(H, E[:, 1], H[E[:, 0]] + 0.35 * L); 
        return H
    H[flat] = 0; H = calm(H); squeezed = 0; todo, bad = np.ones(len(tri), bool), np.zeros(len(tri), bool)
    for tries in range(80):
        h, f1, growth = heights(H, first, layers); t = tri[todo]; b_ = np.zeros(len(t), bool); off = flat[t]
        for k in range(layers): a, b = X + D * h[:, k:k + 1], X + D * h[:, k + 1:k + 2]; b_ |= ((corners(*(a[t[:, i]] for i in range(3)), *(b[t[:, i]] for i in range(3))) <= 0) & ~np.hstack([off, off])).any(1)
        bad[todo] = b_
        crossed = None
        if not bad.any():
            crossed = crossings(X + D * h[:, -1:], tri, np.unique(np.sort(E, axis=1), axis=0)) & ~flat
            if not crossed.any(): break
            old = H.copy(); H[crossed] *= 0.6; H = calm(H); todo = (H[tri] != old[tri]).any(1); continue
        hit = np.unique(tri[bad]); old, was = H.copy(), flat.copy(); H[hit] *= 0.6
        if tries >= 12: w = tri[bad]; flat[w[np.arange(len(w)), np.where(flat[w], 9, seen[w]).argmin(1)]] = True; H[flat] = 0      # still folding: shrink the layers to nothing at the worst corner
        H = calm(H); squeezed = max(squeezed, len(hit)); todo = bad | (H[tri] != old[tri]).any(1) | (flat[tri] != was[tri]).any(1)
    print(f"{len(tri)} skin triangles, {layers} layers, {tries} squeeze rounds, {bad.sum()} folded stacks left; layers shrink to nothing at {flat.sum()} of {len(X)} points", flush=True)
    if tries == 79 and crossed is not None: sys.exit("MESH FAILED: the outer layers still cross")
    if bad.any(): [print("folded near", X[t[0]].round(3), "view", seen[t].round(3)) for t in tri[bad][:15]]
    if bad.any(): sys.exit("MESH FAILED: layers still fold")
    shell = X + D * h[:, -1:]; n, m = len(X), len(far_ids)

    # ---- tetrahedra between the outer layer and the far boundary
    gmsh.initialize(); gmsh.option.setNumber("General.Terminal", 0); gmsh.model.add("air"); farnew = np.full(len(P), -1); farnew[far_ids] = np.arange(m)
    for tag, pts, t, off in ((1, shell, tri, 1), (2, P[far_ids], farnew[T["FARFIELD"]], n + 1)):
        gmsh.model.addDiscreteEntity(2, tag); gmsh.model.mesh.addNodes(2, tag, np.arange(len(pts)) + off, pts.ravel()); gmsh.model.mesh.addElementsByType(tag, 2, [], (t + off).ravel())
    gmsh.model.geo.addSurfaceLoop([2], 1); gmsh.model.geo.addSurfaceLoop([1], 2); gmsh.model.geo.addVolume([1, 2], 1); gmsh.model.geo.synchronize()
    tree = cKDTree(shell); es = np.zeros(n); np.add.at(es, E.ravel(), np.repeat(np.linalg.norm(shell[E[:, 0]] - shell[E[:, 1]], axis=1), 2)); es /= cnt; slope = C["tetra_growth"][row["aircraft"]]
    def wanted(dim, tag, x, y, z, lc): d, i = tree.query((x, y, z)); return float(es[i] + slope * d)
    gmsh.model.mesh.setSizeCallback(wanted); gmsh.option.setNumber("Mesh.MeshSizeExtendFromBoundary", 0); gmsh.option.setNumber("Mesh.Algorithm3D", 1); gmsh.option.setNumber("Mesh.Optimize", 1); gmsh.logger.start()
    try: gmsh.model.mesh.generate(3)
    except Exception: print("\n".join(gmsh.logger.get())[-1500:]); sys.exit("MESH FAILED: the space outside the layers could not be filled")
    gmsh.model.mesh.optimize("Netgen"); tags, nodes = (gmsh.model.mesh.getElementsByType(4)[i] for i in (0, 1)); q = np.array(gmsh.model.mesh.getElementQualities(tags, "minSICN")); nid, xyz, _ = gmsh.model.mesh.getNodes(); tets = nodes.reshape(-1, 4).astype(np.int64); gmsh.finalize()
    # ---- number the points: skin points layer by layer, then Gmsh's remaining points
    order = np.argsort(nid); nid, xyz = nid[order].astype(np.int64), xyz.reshape(-1, 3)[order]; inner = n * layers; number = np.full(nid.max() + 1, -1, np.int64); number[nid] = inner + np.arange(len(nid)); assert (nid[:n] == np.arange(1, n + 1)).all()
    knife = np.where(flat)[0]; number[knife + 1] = knife; tets = number[tets]
    level = lambda k: np.where(flat, np.arange(n), np.arange(n) + n * k)                                   # at a knife edge every layer is the skin point itself
    count = flat[tri].sum(1); solid = {13: [], 14: [], 10: [tets]}
    for k in range(layers):
        lo, up = level(k)[tri], level(k + 1)[tri]; m0, m1, m2 = count == 0, count == 1, count == 2; solid[13].append(np.hstack([lo[m0], up[m0]]))
        for c in range(3):
            q1 = m1 & flat[tri[:, c]]; b, d = (c + 1) % 3, (c + 2) % 3; solid[14].append(np.column_stack([lo[q1, b], lo[q1, d], up[q1, d], up[q1, b], lo[q1, c]])); q2 = m2 & ~flat[tri[:, c]]; solid[10].append(np.column_stack([lo[q2, b], lo[q2, d], lo[q2, c], up[q2, c]]))
    solid = {k: np.vstack(v) for k, v in solid.items()}; cells = sum(len(v) for v in solid.values()); spots = np.vstack([X + D * h[:, k:k + 1] for k in range(layers)] + [xyz]); used = np.zeros(len(spots), bool)
    for v in solid.values(): used[v.ravel()] = True
    final = np.cumsum(used) - 1; total = int(used.sum())
    carried = {k: skin_report[k] for k in ("aircraft_skin_m2", "wing", "mount_deg", "span_m", "wing_wetted_area_m2", "wing_outline_area_m2", "wing_volume_m3", "root_chord_m", "wing_height_m") if k in skin_report}      # facts about the shape, needed to find the control surfaces
    report = dict(**carried, mesh=out_name, made_from=identity.friction_mesh(out_name, first, skin_report["su2_sha256"]), skin_from=src.name, skin_sha256=skin_report["su2_sha256"], skin_made_from=skin_report.get("made_from"), layers=layers, first_layer_m=first, thinnest_first_layer_m=float(f1[~flat].min()), squeezed_points_pct=round(100 * float((H < 0.5 * np.minimum(full, want * g / (g - 1))).mean()), 2), worst_growth=round(float(growth[~flat].max()), 3),
                  prisms=len(solid[13]), pyramids=len(solid[14]), tetrahedra=len(solid[10]), cells=cells, points=total, worst_tetra_quality=round(float(q.min()), 5), poor_tetra_pct=round(float((q < 0.1).mean() * 100), 4), knife_edge_points_pct=round(100 * float(flat.mean()), 3), worst_view_angle_deg=round(math.degrees(math.acos(max(-1, seen.min()))), 1))
    checks = {"no folded prisms": True, "layers missing on 1% of the skin or less": bool(flat.mean() <= 0.01), "no inverted tetrahedra": bool((q > 0).all()), "under 0.1% poor tetrahedra": report["poor_tetra_pct"] < 0.1, f"layers grow by {g:g} or less": report["worst_growth"] <= g + 0.01}; report["checks"] = {k: "PASS" if v else "FAIL" for k, v in checks.items()}
    print(json.dumps(report, indent=2)); save = lambda: (ROOT / f"meshes/{out_name}.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    if not all(checks.values()): save(); return False
    part = ROOT / f"meshes/{out_name}.part.su2"
    with open(part, "w") as f:
        f.write(f"NDIME= 3\nNELEM= {cells}\n")
        for kind, v in solid.items(): np.savetxt(f, np.column_stack([np.full(len(v), kind), final[v]]), fmt="%d")
        f.write(f"NPOIN= {total}\n"); np.savetxt(f, spots[used], fmt="%.16g"); f.write(f"NMARK= {len(T)}\n"); at = 0
        for w in walls: t = tri[at:at + len(T[w])]; at += len(t); f.write(f"MARKER_TAG= {w}\nMARKER_ELEMS= {len(t)}\n"); np.savetxt(f, np.column_stack([np.full(len(t), 5), final[t]]), fmt="%d")
        t = final[farnew[T["FARFIELD"]] + inner + n]; f.write(f"MARKER_TAG= FARFIELD\nMARKER_ELEMS= {len(t)}\n"); np.savetxt(f, np.column_stack([np.full(len(t), 5), t]), fmt="%d")
    report["su2_sha256"] = identity.sha(part); part.replace(ROOT / f"meshes/{out_name}.su2"); save(); return True


def first_layer(row):
    """Height that gives y+ = 1, from the flat-plate friction at the aircraft's length (Schlichting)."""
    from run_case import air_for; import friction
    p, t = air_for(row); V = float(row["mach"]) * math.sqrt(1.4 * 287.05 * t); rho = p / 287.05 / t; nu = friction.viscosity(t) / rho; re = V * C["length_m"][row["aircraft"]] / nu; cf = 0.455 / math.log10(re) ** 2.58
    return C["y_plus_target"] * nu / (V * math.sqrt(1.3 * cf / 2))          # 1.3: friction is higher than average near the front


def skin_level(row): return "coarse" if row["stage"] == "P" else row["mesh"].split("_", 1)[1] if row["mesh"].startswith("rans_") else C["skin_from_mesh"]


def thinnest_layer(row, rows):
    """Runs at different speeds can share a mesh: the strictest one sets the first layer."""
    import wing_design; row = with_winner(row); same = (with_winner(r) for r in rows if r["solver"] == "RANS" and r["stage"] == row["stage"] and r["aircraft"] == row["aircraft"] and wing_design.ready(r))
    return min(first_layer(q) for q in same if mesh_name(q) == mesh_name(row))


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--run", required=True); a.add_argument("--skin"); args = a.parse_args()
    rows = {r["run_id"]: r for r in run_list.rows()}; row = with_winner(rows[args.run])
    sys.exit(0 if build(row, thinnest_layer(row, rows.values()), args.skin or skin_level(row), mesh_name(row)) else 1)
