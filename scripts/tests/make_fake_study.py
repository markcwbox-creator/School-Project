"""REHEARSAL ONLY. Fills a throwaway copy of the project with MADE-UP finished runs, so every script after SU2 can be tested before any real run exists.
The skin pressures are stretched from four preliminary PC runs, and everything else is invented. Nothing that comes out means anything.

  python scripts/tests/make_fake_study.py PILOT_PROJECT TEST_COPY STAGE [STAGE ...]      the test copy's path must contain the word "test"."""
import csv, json, math, os, sys
from pathlib import Path
import numpy as np
src, dst = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(); assert "test" in str(dst).lower() and src != dst, "only for a throwaway test copy"
sys.path.insert(0, str(dst / "scripts")); import su2_output, wing_design; from make_mesh import mesh_name, with_winner
rng, GAMMA = np.random.default_rng(1), 1.4; (dst / "results/runs").mkdir(parents=True, exist_ok=True); air = lambda m: 1 / (GAMMA * m * m)


def load(craft, a):
    d = next((src / "results/runs").glob(f"P_{craft}*M1.40_A+{a}_coarse")); s = json.loads((d / "summary.json").read_text()); v = np.loadtxt(d / "surface_flow.csv", delimiter=",", skiprows=1)
    rho, mom, e = v[:, 4], v[:, 5:8], v[:, 8]; p = 0.4 * (e - (mom ** 2).sum(1) / rho / 2); return d, s, v, (p - air(1.4)) / 0.5


P = {}
for craft in ("Baseline", "Oblique"):
    d, s, v, c0 = load(craft, 0); _, _, v2, c2 = load(craft, 2); assert np.array_equal(v[:, 0], v2[:, 0]); row = {int(i): j for j, i in enumerate(v[:, 0])}; mesh = (src / "meshes" / s["mesh"]).read_text()
    tri = su2_output.triangles(mesh, "BODY", row); X = v[:, 1:4][tri]; N = np.cross(X[:, 1] - X[:, 0], X[:, 2] - X[:, 0]) / 2
    F = -c0[tri].mean(1)[:, None] * N; sign = 1 if F[:, 2].sum() * s["CL"] > 0 else -1; node = np.zeros((len(v), 3)); np.add.at(node, tri.ravel(), np.repeat(sign * N, 3, 0)); node /= np.linalg.norm(node, axis=1)[:, None] + 1e-30
    P[craft] = dict(s=s, v=v, c0=c0, c2=c2, tri=tri, N=sign * N, out=node, cfg=(d / "run.cfg").read_text(), head=open(d / "surface_flow.csv").readline(), mesh=src / "meshes" / s["mesh"])


def link(name, source):
    """The same mesh file stands in for every size, but its report gets a believable cell count."""
    t, f = dst / "meshes" / (name + ".su2"), source.with_suffix(".su2")
    if not (t.exists() and os.path.samefile(t, f)): t.unlink(missing_ok=True); os.link(f, t)
    j = json.loads(source.with_suffix(".json").read_text()); j["cells"] = int(j["cells"] * {"between": (1.4 / 1.2) ** 3, "medium": 1.4 ** 3, "fine": 1.4 ** 6}.get(name.rsplit("_", 1)[1], 1)); t = t.with_suffix(".json"); t.unlink(missing_ok=True); t.write_text(json.dumps(j))


def turned(q, sweep):
    """The pilot's oblique wing is at 60 degrees. Turns its outer parts about the pivot, so that the ailerons are where the label says."""
    X = q["v"][:, 1:4].copy(); g = json.loads(q["mesh"].with_suffix(".json").read_text()); t = math.radians(60 - sweep); dx, y = X[:, 0] - 20.68, X[:, 1]; s, c = math.sin(math.radians(60)), math.cos(math.radians(60))
    wing = (abs(dx * c + y * s) < g["root_chord_m"]) & (abs(-dx * s + y * c) < g["span_m"] / 2 * 1.02) & (abs(-dx * s + y * c) > 1.5) & (X[:, 2] < g["wing_height_m"] + 0.75)
    X[wing, 0], X[wing, 1] = 20.68 + (dx * math.cos(t) + y * math.sin(t))[wing], (-dx * math.sin(t) + y * math.cos(t))[wing]; return X


def vtk(folder, v, tri):
    used, c = np.unique(tri, return_inverse=True); c = c.reshape(-1, 3); y = rng.uniform(0.5, 1.1, len(used)); j = lambda a: "\n".join(" ".join(map(str, r)) for r in a)
    (folder / "surface_flow.vtk").write_text(f"# vtk DataFile Version 3.0\nFAKE\nASCII\nDATASET UNSTRUCTURED_GRID\nPOINTS {len(used)} double\n{j(v[used, 1:4])}\n\nCELLS {len(c)} {4 * len(c)}\n{j(np.column_stack([np.full(len(c), 3), c]))}\n\nCELL_TYPES {len(c)}\n" + "5\n" * len(c) + f"\nPOINT_DATA {len(used)}\nSCALARS Y_Plus double 1\nLOOKUP_TABLE default\n" + "\n".join(map(str, y)) + "\n")


n = 0
for r in csv.DictReader(open(dst / "runs/planned/experiment_matrix.csv", encoding="utf-8")):
    if not {r["stage"], r["first_needed"]} & set(sys.argv[3:]) or r["mesh"] == "tutorial" or r["aircraft"] == "ONERA" or not wing_design.ready(r): continue
    r = with_winner(r); name = mesh_name(r); out = dst / "results/runs" / r["run_id"]; out.mkdir(exist_ok=True); m, a = float(r["mach"]), float(r["alpha_deg"]); rans = r["solver"] == "RANS"; wobble = {"coarse": 1.03, "between": 1.0216, "medium": 1.015, "fine": 1.0075}.get(r["mesh"], 1.0)
    s = dict(run_id=r["run_id"], computer="Linux", FAKE="made-up rehearsal numbers", status="CONVERGED", minutes=0, threads=0, peak_memory_GB=0, mesh=name + ".su2", mesh_sha256=name, input_row=r, C_roll=0.0, Cm=0.0, C_yaw=0.0, CY=0.0)
    if r["aircraft"] == "F8":
        link(name, src / "meshes/F8_S60_coarse.su2"); t = [{k: float(x) if x else 0 for k, x in q.items()} for q in csv.DictReader(open(dst / "validation/f8_owra/wind_tunnel_points.csv"))]; t = min((q for q in t if q["mach"] == m and q["sweep_deg"] == float(r["sweep_deg"])), key=lambda q: abs(q["alpha_deg"] - a))
        s.update(CL=t["CL"] * 1.02 + 0.005, CD=t["CD"] - 0.014, Cm=t["Cm"], C_roll=-t["C_roll"])
        if rans: s["CD"] += 0.015
    else:
        q = P[r["aircraft"]]; link(name, q["mesh"]); cp = (q["c0"] + (q["c2"] - q["c0"]) * a / 2) * wobble - 0.05 * float(r["beta_deg"] or 0) * q["out"][:, 1]
        v = q["v"].copy(); N = q["N"]
        if r["aircraft"] == "Oblique" and float(r["sweep_deg"]) != 60: v[:, 1:4] = turned(q, float(r["sweep_deg"])); Y = v[:, 1:4][q["tri"]]; M = np.cross(Y[:, 1] - Y[:, 0], Y[:, 2] - Y[:, 0]) / 2; N = M * np.sign((np.cross(*(lambda Z: (Z[:, 1] - Z[:, 0], Z[:, 2] - Z[:, 0]))(q["v"][:, 1:4][q["tri"]])) * q["N"]).sum())
        F = -cp[q["tri"]].mean(1)[:, None] * N; area = 74.32; t = math.radians(a); f = F.sum(0) / area; s.update(CL=float(f[2] * math.cos(t) - f[0] * math.sin(t)), CD=float(f[0] * math.cos(t) + f[2] * math.sin(t)), CY=float(f[1]))
        v[:, 8] = (cp * 0.5 + air(m)) / 0.4 + (v[:, 5:8] ** 2).sum(1) / v[:, 4] / 2; np.savetxt(out / "surface_flow.csv", v, delimiter=",", fmt=["%d"] + ["%.9g"] * (v.shape[1] - 1), header=q["head"].strip(), comments=""); (out / "run.cfg").write_text(q["cfg"])
        if rans: s["CD"] += 0.004 + 0.0002 * (r["aircraft"] == "Oblique"); vtk(out, v, q["tri"])
    (out / "summary.json").write_text(json.dumps(s, indent=1)); n += 1
print(n, "made-up runs written to", dst)
