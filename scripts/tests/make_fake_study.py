"""REHEARSAL ONLY. Stands in for run_case.py in a throwaway copy of the project: instead of flying, it writes MADE-UP finished runs, so that every
script after SU2 can be tested before any real run exists. Pressures are stretched from four preliminary PC runs, and everything else is invented.
Nothing that comes out means anything. It takes the same options as run_case.py (--stage, --computer, --mesh-level, run IDs) and is started by rehearsal.py.
It refuses to work in a folder without the file THIS_IS_A_REHEARSAL.txt, and gate.py refuses made-up runs in a folder that has no such file."""
import argparse, csv, json, math, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import identity, make_friction_mesh as F, make_mesh, run_case, run_list, su2_output, wing_design
ROOT = run_case.ROOT; assert (ROOT / "THIS_IS_A_REHEARSAL.txt").exists(), "only for a throwaway test copy"
KEEP, PILOT = ROOT / "rehearsal_skins", ROOT / "results_pc/runs"; rng = np.random.default_rng(1); air = lambda m: 1 / (1.4 * m * m)
CELLS = {"coarse": 1.3e6, "between": 2.0e6, "medium": 3.3e6, "semifine": 5.7e6, "fine": 7.9e6, "extrafine": 1.7e7, "rans_coarse": 1.0e7, "rans_between": 1.6e7, "rans": 2.7e7, "rans_fine": 7.0e7}
WOBBLE = {k: 1 + 0.03 * (1.3e6 / v if "rans" not in k else 1.0e7 / v) ** (1 / 3 * 1.6) for k, v in CELLS.items()}          # a smooth, made-up mesh error


def points_of(run):
    """Positions and pressure coefficients of a preliminary run."""
    s = json.loads((PILOT / run / "summary.json").read_text()); v = np.loadtxt(PILOT / run / "surface_flow.csv", delimiter=",", skiprows=1); p = 0.4 * (v[:, 8] - (v[:, 5:8] ** 2).sum(1) / v[:, 4] / 2); return v, (p - air(float(s["input_row"]["mach"]))) / 0.5


def one_way(T):
    """Turns triangles over until all of them face the same side as their neighbours."""
    T, edges = T.copy(), {}
    for i, t in enumerate(T):
        for k in range(3): edges.setdefault(frozenset((int(t[k]), int(t[(k + 1) % 3]))), []).append(i)
    seen = np.zeros(len(T), bool); way = lambda t, a, b: any((t[k], t[(k + 1) % 3]) == (a, b) for k in range(3))
    for start in range(len(T)):
        if seen[start]: continue
        seen[start] = True; todo = [start]
        while todo:
            i = todo.pop()
            for k in range(3):
                a, b = int(T[i][k]), int(T[i][(k + 1) % 3])
                for j in edges[frozenset((a, b))]:
                    if not seen[j]:
                        if way(T[j], a, b): T[j] = T[j][::-1]
                        seen[j] = True; todo.append(j)
    return T


def skin(craft):
    """A rough skin of the aircraft (no air around it), with the preliminary pressures of the nearest point. Made once."""
    f = KEEP / f"{craft}.npz"
    if not f.exists():
        import gmsh, shapes; from scipy.spatial import cKDTree; KEEP.mkdir(exist_ok=True); facts = {}
        if craft == "ONERA":
            v, c0 = points_of("1_ONERA_M0.84_A+3.06_coarse"); row = {int(i): j for j, i in enumerate(v[:, 0])}; T = np.vectorize(row.__getitem__)(su2_output.mesh_triangles(KEEP / "ONERA_coarse.su2")["BODY"]); X, c2 = v[:, 1:4], c0
        else:
            gmsh.initialize(); gmsh.option.setNumber("General.Terminal", 0); gmsh.option.setString("Geometry.OCCTargetUnit", "M"); b = shapes.c608_baseline() if craft == "Baseline" else shapes.c608_oblique(sweep=60, aspect_ratio=8, pivot_pct=50, wing=wing_design.START); gmsh.model.occ.synchronize(); facts = b.get("info", {})
            for k, x in {"Mesh.MeshSizeMax": 0.3, "Mesh.MeshSizeFromCurvature": 8, "Mesh.MeshSizeMin": 0.05, "General.NumThreads": 1}.items(): gmsh.option.setNumber(k, x)          # one thread: the "PC" and the "AWS machine" must get exactly the same skin
            gmsh.model.mesh.generate(2); ids, xyz, _ = gmsh.model.mesh.getNodes(); Q = np.zeros((int(ids.max()) + 1, 3)); Q[ids.astype(int)] = xyz.reshape(-1, 3); faces = gmsh.model.getBoundary(b["solid"], oriented=True); T = []
            for _, t in faces: e = gmsh.model.mesh.getElements(2, abs(t))[2][0].reshape(-1, 3).astype(int); T.append(e if t > 0 else e[:, ::-1])
            gmsh.finalize(); T = np.vstack(T); used = np.unique(T); new = np.zeros(len(Q), int); new[used] = np.arange(len(used)); X, T = Q[used], new[T]; c = []
            for a in (0, 2): v, cp = points_of(next(PILOT.glob(f"P_{craft}*M1.40_A+{a}_coarse")).name); c.append(cp[cKDTree(v[:, 1:4]).query(X)[1]])
            c0, c2 = c
        T = one_way(T); N = np.cross(X[T[:, 1]] - X[T[:, 0]], X[T[:, 2]] - X[T[:, 0]])
        if np.einsum("ij,ij->", X[T[:, 0]], N) < 0: T = T[:, ::-1]                                    # triangles face outward
        np.savez(f, X=X, T=T, c0=c0, c2=c2); (KEEP / f"{craft}.json").write_text(json.dumps({k: x for k, x in facts.items() if isinstance(x, (int, float, str, bool))}))
        n = "\n"; (KEEP / f"{craft}.su2").write_text(f"NDIME= 3\nNELEM= 0\nNPOIN= {len(X)}\n" + n.join(f"{x:.9g} {y:.9g} {z:.9g} {i}" for i, (x, y, z) in enumerate(X)) + f"\nNMARK= 1\nMARKER_TAG= BODY\nMARKER_ELEMS= {len(T)}\n" + n.join(f"5 {a} {b} {c}" for a, b, c in T) + "\n")
    d = np.load(f); return d["X"], d["T"], d["c0"], d["c2"], json.loads((KEEP / f"{craft}.json").read_text())


def turned(X, g, sweep):
    """The rough oblique wing is at 60 degrees. Turns its outer parts about the pivot, so that the ailerons are where the label says."""
    X = X.copy(); t = math.radians(60 - sweep); dx, y = X[:, 0] - 20.68, X[:, 1]; s, c = math.sin(math.radians(60)), math.cos(math.radians(60))
    wing = (abs(dx * c + y * s) < g["root_chord_m"]) & (abs(-dx * s + y * c) < g["span_m"] / 2 * 1.02) & (abs(-dx * s + y * c) > 1.5) & (X[:, 2] < g["wing_height_m"] + 0.75)
    X[wing, 0], X[wing, 1] = 20.68 + (dx * math.cos(t) + y * math.sin(t))[wing], (-dx * math.sin(t) + y * math.cos(t))[wing]; return X


def vtk(folder, X, T):
    j = lambda a: "\n".join(" ".join(map(str, r)) for r in a); y = rng.uniform(0.5, 1.1, len(X))
    (folder / "surface_flow.vtk").write_text(f"# vtk DataFile Version 3.0\nFAKE\nASCII\nDATASET UNSTRUCTURED_GRID\nPOINTS {len(X)} double\n{j(X)}\n\nCELLS {len(T)} {4 * len(T)}\n{j(np.column_stack([np.full(len(T), 3), T]))}\n\nCELL_TYPES {len(T)}\n" + "5\n" * len(T) + f"\nPOINT_DATA {len(X)}\nSCALARS Y_Plus double 1\nLOOKUP_TABLE default\n" + "\n".join(map(str, y)) + "\n")


def bonus(r):
    """A made-up drag advantage, so that a DIFFERENT part than the starting one wins every step of Stage 3."""
    if r["aircraft"] != "Oblique": return 0.0
    p = wing_design.parts(r["wing"]); return 0.0003 * (p["airfoil"] == "SC") + 0.0002 * (p["outline"] == "E") + 0.0003 * (p["twist"] == "0") + 0.0002 * (p["mount"] == 2) + 0.0001 * (str(r["pivot_pct"]) == "75") + 0.0003 * math.exp(-((float(r["aspect_ratio"]) - 9) / 4) ** 2)


def report(r, name, facts, sha):
    """What make_mesh.py or make_friction_mesh.py would have written for this run's mesh."""
    m = dict(facts, mesh=name, FAKE="made-up rehearsal mesh", cells=int(CELLS[r["mesh"]]), aircraft_skin_m2=facts.get("aircraft_skin_m2", {"F8": 0.99, "ONERA": 1.5}.get(r["aircraft"], 225.0)), skin_area_m2=1.5 if r["aircraft"] == "ONERA" else 225.0, checks={"made up": "PASS"}, su2_sha256=sha)
    if r["solver"] == "Euler": return dict(m, made_from=make_mesh.fingerprint(r))
    base = dict(r, solver="Euler", mesh=F.skin_level(r)); return dict(m, skin_sha256="made up", skin_made_from=make_mesh.fingerprint(base), made_from=identity.friction_mesh(name, F.thinnest_layer(r, EVERY), "made up"))


def fake(r):
    r = make_mesh.with_winner(r); name = make_mesh.mesh_name(r); out = ROOT / "results/runs" / r["run_id"]; arg.meshes_only or out.mkdir(parents=True, exist_ok=True); m, a, b = float(r["mach"]), float(r["alpha_deg"]), float(r["beta_deg"] or 0); rans = r["solver"] == "RANS"; craft = "ONERA" if r["aircraft"] == "F8" else r["aircraft"]
    X, T, c0, c2, g = skin(craft); (ROOT / "meshes").mkdir(exist_ok=True); mesh = ROOT / "meshes" / f"{name}.su2"; made = make_mesh.fingerprint(r) if not rans else None
    if made and identity.current(name, made): sha, info = identity.sha(mesh), identity.report(name)
    else:
        if made and (rid := run_case.flown_elsewhere(name, made)): print(f"COPY FIRST {name} : flown by {rid}"); return False
        if arg.no_build: print("NOT BUILT HERE", name); return False
        mesh.unlink(missing_ok=True); mesh.write_bytes((KEEP / f"{craft}.su2").read_bytes() + f"% built on {ROOT.name}\n".encode())          # every computer builds a slightly different file, as could really happen
        sha = identity.sha(mesh); info = report(r, name, g, sha); (ROOT / "meshes" / f"{name}.json").write_text(json.dumps(info))
    if arg.meshes_only: return True
    text, _, _ = run_case.settings(r, f"../../../meshes/{name}.su2"); (out / "run.cfg").write_text(text, encoding="utf-8")
    s = dict(run_id=r["run_id"], computer="Linux" if arg.computer == "AWS" else "Windows", FAKE="made-up rehearsal numbers", status="CONVERGED", minutes=1, threads=8, peak_memory_GB=1.0, mesh=name + ".su2", mesh_sha256=sha, mesh_report=info, input_row=r, C_roll=0.0, Cm=0.0, C_yaw=0.0, CY=0.0)
    if r["aircraft"] == "F8":
        t = [{k: float(x) if x else 0 for k, x in q.items()} for q in csv.DictReader(open(ROOT / "validation/f8_owra/wind_tunnel_points.csv"))]; t = min((q for q in t if q["mach"] == m and q["sweep_deg"] == float(r["sweep_deg"])), key=lambda q: abs(q["alpha_deg"] - a)); w = WOBBLE[r["mesh"]]
        s.update(CL=(t["CL"] + 0.003) * w, CD=t["CD"] * w - (0 if rans else 0.0145), Cm=t["Cm"], C_roll=-t["C_roll"] * 58.524 * 0.0254 / run_case.REF["F8"]["chord_m"])
    else:
        if craft == "Oblique" and float(r["sweep_deg"]) != 60: X = turned(X, g, float(r["sweep_deg"]))
        if craft == "ONERA": cp = c0 * WOBBLE[r["mesh"]]
        else: cp = (c0 + (c2 - c0) * a / 2) * WOBBLE[r["mesh"]] - 0.05 * b * np.sign(X[:, 1]) * (np.abs(X[:, 1]) < 0.3) * (X[:, 0] > 22)          # air from the side pushes on the fin
        if craft == "ONERA" and rans: X, T, cp = np.vstack([X, X * [1, -1, 1]]), np.vstack([T, T[:, ::-1] + len(X)]), np.r_[cp, cp]
        N = np.cross(X[T[:, 1]] - X[T[:, 0]], X[T[:, 2]] - X[T[:, 0]]) / 2; f = (-cp[T].mean(1)[:, None] * N).sum(0) / float(text.split("REF_AREA=")[1].split()[0]); t = math.radians(a)
        s.update(CL=float(f[2] * math.cos(t) - f[0] * math.sin(t)), CD=float(f[0] * math.cos(t) + f[2] * math.sin(t)) - bonus(r), CY=0.0 if not b else float(f[1]))
        v = np.zeros((len(X), 9)); v[:, 0], v[:, 1:4], v[:, 4], v[:, 5], v[:, 8] = np.arange(len(X)), X, 1, 1, (cp * 0.5 + air(m)) / 0.4 + 0.5
        np.savetxt(out / "surface_flow.csv", v, delimiter=",", fmt=["%d"] + ["%.9g"] * 8, header="PointID,x,y,z,Density,Momentum_x,Momentum_y,Momentum_z,Energy", comments="")
        (out / "surface_triangles.csv").write_text("marker,point_1,point_2,point_3\n" + "".join(f"BODY,{i},{j},{k}\n" for i, j, k in T.tolist()))
        if rans: s["CD"] += 0.0115 if craft == "ONERA" else 0.0068 + 0.0001 * (craft == "Oblique")
    if rans: vtk(out, X, T)
    (out / "summary.json").write_text(json.dumps(s, indent=1) + "\n"); return True


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("ids", nargs="*"); ap.add_argument("--stage"); ap.add_argument("--computer"); ap.add_argument("--mesh-level"); ap.add_argument("--share"); ap.add_argument("--accept-copied", action="store_true"); ap.add_argument("--no-build", action="store_true"); ap.add_argument("--meshes-only", action="store_true")
    for o in ("--threads", "--jobs", "--mesh-jobs"): ap.add_argument(o)
    arg = ap.parse_args(); EVERY = run_list.rows(); n = bad = 0; mine = None
    if arg.share: mine = {r["run_id"] for r in run_case.share_of([r for r in EVERY if arg.stage in (r["stage"], r["first_needed"]) and r["computer"] == arg.computer and wing_design.ready(r)], arg.share, arg.stage)}
    for r in EVERY:
        if not (r["run_id"] in arg.ids or arg.stage and arg.stage in (r["stage"], r["first_needed"])) or arg.computer and r["computer"] != arg.computer or arg.mesh_level and r["mesh"] != arg.mesh_level or r["mesh"] == "tutorial": continue
        if not wing_design.ready(r): print("SKIPPED (Stage 3 has not picked this wing yet):", r["run_id"]); continue
        if mine is not None and r["run_id"] not in mine or arg.accept_copied and run_case.copied(r): continue
        ok = fake(r); n += bool(ok); bad += not ok
    print(n, "made-up runs written"); sys.exit(1 if bad and arg.meshes_only else 0)
