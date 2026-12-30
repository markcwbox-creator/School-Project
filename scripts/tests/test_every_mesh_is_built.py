"""Every planned run must get a mesh, and every friction mesh must have the Euler mesh it grows from. Lists them for a made-up wing choice, without building anything."""
import csv, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); import identity, make_mesh, run_case
ROOT = run_case.ROOT; import wing_design; FAKE = {"winning_wing.json": dict(aspect_ratio="8", pivot_pct="75", wing="T.SC.F.2"), "mounting_point.json": dict(pivot_pct="75"), "wing_shape.json": dict(wing="T.SC.F.2", steps={"1": "T.SC.W.0", "2": "T.SC.W.0", "3": "T.SC.F.0", "4": "T.SC.F.2"})}; wing_design.load = lambda n: FAKE[n]; wing_design.ready = lambda r: True
asked = []; run_case.subprocess.run = lambda cmd, **k: asked.append(cmd) or type("done", (), {"returncode": 0}); built = set()
identity.current = lambda name, made: name in built and made is not None; identity.set_aside = lambda name: None; identity.report = lambda name: {"su2_sha256": name}          # pretend: a mesh is there once it was asked for
class A: no_build = False; dry_run, mesh_jobs, jobs = False, 1, 1
real_open = open; run_case.open = lambda f, *a, **k: real_open("nul" if run_case.WIN else "/dev/null", "w") if str(f).endswith(".log") else real_open(f, *a, **k); bad = 0
for stage in "1 2 2B 3A1 3A2 3A3 3A4 3P 3 3T 4 5".split():                # in the order of the procedure
    rows = [r for r in csv.DictReader(real_open(ROOT / "runs/planned/experiment_matrix.csv", encoding="utf-8")) if r["stage"] == stage or r["first_needed"] == stage]
    for level in ("fine", "rans", None, "rans_coarse", "rans_between", "rans_fine"):      # a friction mesh is asked for after the Euler mesh it grows from
        pick = [r for r in rows if level is None or r["mesh"] == level]; asked.clear(); run_case.build_meshes(pick, A)
        for cmd in asked:
            row = make_mesh.with_winner(next(r for r in rows if r["run_id"] == cmd[cmd.index("--run") + 1])); friction = "make_friction" in cmd[1]; name = make_mesh.mesh_name(row if friction else dict(row, mesh=cmd[cmd.index("--mesh") + 1]))
            if friction: base = make_mesh.mesh_name(dict(row, mesh=cmd[cmd.index("--skin") + 1])); bad += base not in built; print(stage, name, "grows from", base, "" if base in built else "MISSING")
            built.add(name)
    for r in rows:
        n = make_mesh.mesh_name(make_mesh.with_winner(r))
        if r["mesh"] != "tutorial" and n not in built: print("NO MESH FOR", r["run_id"]); bad += 1
print(len(built), "different meshes.", "PASS" if not bad else "FAIL"); sys.exit(bool(bad))
