"""Recreates every silent failure found by the audit of 22 December in a finished rehearsal, and checks that each one is now noticed.
  python -X utf8 scripts/tests/test_silent_failures.py REHEARSAL_FOLDER [--no-docker]        (the folder of a rehearsal.py run that passed)
Every damage is done to the made-up "PC" copy and undone afterwards. The real project is never touched."""
import csv, json, math, os, shutil, subprocess, sys
from pathlib import Path
PC = Path(sys.argv[1]).resolve() / "pc"; assert (PC / "THIS_IS_A_REHEARSAL.txt").exists(), "give the folder of a finished rehearsal"; R, RUNS = PC / "results", PC / "results/runs"; bad = 0
BIN = PC.parent / "bin"; ENV = dict(os.environ, PATH=f"{BIN}{os.pathsep}{os.environ['PATH']}", PYTHONIOENCODING="utf-8")


def say(number, what, ok, detail=""):
    global bad; bad += not ok; print("PASS" if ok else "FAIL", f"[{number}]", what, "" if ok else f"  <- {detail[-400:]}", flush=True)


def py(script, *a):
    p = subprocess.run([sys.executable, "-X", "utf8", f"scripts/{script}", *a], cwd=PC, env=ENV, capture_output=True, text=True, encoding="utf-8", errors="replace"); return p.returncode, p.stdout + p.stderr


class damage:
    """Keeps copies of files or folders and puts them back."""
    def __init__(self, *paths): self.paths = [Path(p) for p in paths]; self.safe = PC.parent / "undo"
    def __enter__(self):
        shutil.rmtree(self.safe, ignore_errors=True); self.safe.mkdir()
        for i, p in enumerate(self.paths):
            if p.exists(): (shutil.copytree if p.is_dir() else shutil.copy2)(p, self.safe / str(i))
    def __exit__(self, *e):
        for i, p in enumerate(self.paths):
            if p.is_dir(): shutil.rmtree(p)
            elif p.exists(): p.unlink()
            s = self.safe / str(i)
            if s.exists(): (shutil.copytree if s.is_dir() else shutil.copy2)(s, p)


def table(p): return list(csv.DictReader(open(p, encoding="utf-8")))
def write(p, rows):
    with open(p, "w", newline="", encoding="utf-8") as f: w = csv.DictWriter(f, list(rows[0])); w.writeheader(); w.writerows(rows)
def edit(run, **what): f = RUNS / run / "summary.json"; s = json.loads(f.read_text()); s.update(what); f.write_text(json.dumps(s))


chosen = lambda m: next(r for r in table(R / "aero/sweep_choice.csv") if r["aircraft"] == "Oblique" and float(r["mach"]) == m and r["chosen"])
name = lambda m, a, sw: next(r["run_id"] for r in table(PC / "runs/planned/experiment_matrix.csv") if r["stage"] == "4" and r["aircraft"] == "Oblique" and float(r["mach"]) == m and float(r["alpha_deg"]) == a and float(r["sweep_deg"]) == sw and not float(r["beta_deg"] or 0))
c, t = py("gate.py", "7"); say(0, "undamaged rehearsal: the last gate is open", c == 0, t)

# 2 missing and unusable Stage 4 runs
best = float(chosen(1.4)["sweep_deg"]); one = name(1.4, 2, best)
with damage(RUNS / one, R / "aero"):
    shutil.rmtree(RUNS / one); c, t = py("aero_tables.py"); say(2, "a Stage 4 run that was never flown stops the tables, and no older table is left", c != 0 and one in t and not (R / "aero/Oblique.csv").exists(), t); c, t = py("gate.py", "6"); say(2, "Stage 6 stays closed without tables", c != 0, t)
with damage(R / "aero", *(RUNS / name(1.4, a, best) for a in (2, 4))):
    for a in (2, 4): edit(name(1.4, a, best), status="NOT_CONVERGED")
    c, t = py("aero_tables.py"); row = [r for r in table(R / "aero/sweep_choice.csv") if r["aircraft"] == "Oblique" and float(r["mach"]) == 1.4 and float(r["sweep_deg"]) == best]; say(2, "a sweep with 2 unusable runs is INCOMPLETE, is never chosen, and is warned about", c == 0 and row[0]["result"] == "INCOMPLETE" and not row[0]["chosen"] and "WARNING Oblique" in t, t)
every = [name(1.05, a, s) for s in (0, 30, 45, 60) for a in (2, 4)]
with damage(R / "aero", *(RUNS / n for n in every)):
    for n in every: edit(n, status="NOT_CONVERGED")
    c, t = py("aero_tables.py"); say(1, "Mach 1.05 without any usable sweep gives no tables, instead of a gap that is read across", c != 0 and "Mach 1.05" in t and not (R / "aero/Oblique.csv").exists(), t)

# 3 and 4 meshes
with damage(PC / "config/design.json"):
    f = PC / "config/design.json"; s = f.read_text(encoding="utf-8"); assert '"mesh_rule"' in s; d = json.loads(s); k = next(k for k, v in d["mesh_sizes_medium_m"]["C608"].items() if isinstance(v, (int, float))); d["mesh_sizes_medium_m"]["C608"][k] *= 1.1; f.write_text(json.dumps(d), encoding="utf-8")
    c, t = py("run_case.py", "4_Baseline_M1.40_A+0_medium", "--dry-run"); say(3, "after a mesh setting changes, the old mesh with the same name is built again", "Baseline_medium" in t.split("\n")[0] and "1 meshes" in t, t)
    c, t = py("gate.py", "6"); say(3, "and results flown on the old mesh close the gate", c != 0 and "flown on an older mesh" in t, t)
mesh = PC / "meshes/Baseline_medium.su2"
with damage(mesh, mesh.with_suffix(".json")):
    mesh.write_bytes(mesh.read_bytes() + b"\n"); mesh.with_suffix(".json").write_text('{"cells": 1, "aircraft_skin_m2": 1}'); c, t = py("run_case.py", "4_Baseline_M1.40_A+0_medium", "--dry-run"); say(4, "a mesh file with other contents is not accepted, and the finished run is not reused", "1 meshes" in t and "would run" in t, t)
    out = PC.parent / "aero_check"; shutil.rmtree(out, ignore_errors=True); c, t = py("-c", "") if False else subprocess.run([sys.executable, "-X", "utf8", "-c", "import sys; sys.path.insert(0, 'scripts'); import identity, json; print(identity.mesh_facts(json.load(open('results/runs/4_Baseline_M1.40_A+0_medium/summary.json')))['cells'])"], cwd=PC, capture_output=True, text=True).stdout, ""
    say(4, "a run keeps the facts of the mesh it was really flown on", c.strip() == "3300000", c)
with damage(PC / "config/su2_euler_template.cfg"):
    f = PC / "config/su2_euler_template.cfg"; f.write_text(f.read_text(encoding="utf-8") + "% changed\n", encoding="utf-8"); c, t = py("gate.py", "6"); say(4, "results flown with other solver settings close the gate", c != 0 and "older settings" in t, t)
import tarfile
with tarfile.open(PC / "from_aws.tgz") as z: names = z.getnames()
aws = {r["run_id"] for r in table(PC / "runs/planned/experiment_matrix.csv") if r["computer"] == "AWS"}; inside = {n.split("/")[2] for n in names if n.startswith("results/runs/")}
say(4, "the AWS package holds only AWS runs, and no mesh report with a PC name", inside and inside <= aws and not any(n.startswith("meshes/") for n in names), str(inside - aws))

# 5 to 10
q = table(R / "qualification/checks.csv"); say(5, "Stage 2B finds the mesh errors of both aircraft and judges drag, lift and gap", not any("not finished" in r["value"] for r in q) and {r["check"][:3] for r in q if r["run"].startswith("2B")} >= {"dra", "lif", "gap"})
borrowed = {r["value"] for r in q if r["run"] in ("2B_mesh_error_Baseline_RANS", "2B_mesh_error_Oblique_RANS")}; say(5, f"both aircraft borrow one high-resolution mesh error from the F-8 {borrowed}", len(borrowed) == 1 and "not finished" not in borrowed)
s = json.loads((PC / "config/wing_shape.json").read_text())["steps"]; say(6, f"Stage 3 finishes when every step has a new winner {list(s.values())}", len({s["1"], s["2"], s["3"], s["4"]}) == 4 and s["3"].split(".")[2] != "W")
with damage(PC / "config", R / "stage3"):
    c, t = py("pick_wing.py", "shape1"); say(6, "choosing step 1 again forgets every later choice", c == 0 and not (PC / "config/winning_wing.json").exists() and not (PC / "config/mounting_point.json").exists() and list(json.loads((PC / "config/wing_shape.json").read_text())["steps"]) == ["1"], t)
o = table(R / "validation/onera_m6/summary.csv"); say(7, "Stage 1 reads AWS's friction runs on the PC, where their mesh does not exist", not (PC / "meshes/ONERA_rans.su2").exists() and any(r["check"].startswith("rans: measured points") for r in o))
with damage(R / "engine"):
    f = R / "engine/engine_checks.csv"; e = table(f); e[-1]["result"] = "FAIL"; write(f, e); c, t = py("gate.py", "0B"); say(8, "a failed engine check closes the next stage", c != 0 and "engine table" in t, t)
code = (PC / "scripts/engine_table.py").read_text(encoding="utf-8"); say(8, "engine_table.py stops the stage when a check fails", 'if any(r[-1] == "FAIL" for r in report): sys.exit(' in code)
with damage(R / "stage0_checks.csv"): (R / "stage0_checks.csv").unlink(); c, t = py("gate.py", "0B"); say(8, "an unfinished Stage 0 closes the next stage", c != 0 and "Stage 0, software tests" in t, t)
f = [r["check"] for r in table(R / "friction_runs/checks.csv") if r["run"] == "1_ONERA_M0.84_A+3.06_rans" and r["check"].startswith("drag")]; say(9, "high resolution is compared with the medium mesh, which the study uses", f and "ONERA_medium" in f[0], str(f))
e = {r["source"]: float(r["fraction"]) for r in table(R / "stage7/error_sources.csv")}; want = math.sqrt((e["largest mesh error, drag"] / 2) ** 2 + (e["largest high-resolution mesh error, drag"] / 2) ** 2 + (e["low-against-high drag error, oblique minus original"] / 2) ** 2)
say(10, f"the high-resolution mesh error counts in the fuel uncertainty ({e['USED: drag_own']} = {want:.5f} by hand)", e["largest high-resolution mesh error, drag"] > 0 and abs(e["USED: drag_own"] - want) < 3e-5)

# the 1% cap on the mesh error of drag (decided 22 December)
want = {"2B_mesh_error_Baseline_Euler", "2B_mesh_error_Baseline_RANS", "2B_mesh_error_Oblique_Euler", "2B_mesh_error_Oblique_RANS", "5_mesh_error_chosen_wing_Euler"}; say("cap", "the mesh error of drag is judged for both aircraft, both resolutions and the chosen wing", {r["run"] for r in q if r["group"] == "mesh cap"} == want)
with damage(PC / "config/validation_uncertainty.json", R / "qualification"):
    f = PC / "config/validation_uncertainty.json"; d = json.loads(f.read_text(encoding="utf-8")); d["mesh_error_cap"]["CD"] = 0.0001; f.write_text(json.dumps(d), encoding="utf-8"); py("qualify.py", "2B"); c, t = py("gate.py", "3"); say("cap", "a mesh error above the cap keeps Stage 3 closed", c != 0 and t.count("mesh error of drag (95%)") == 4, t)

# checks older than what they judged, made-up results, removing and adding runs
one = "2B_Oblique_AR10_P60_S60_M1.40_A+2_rans_coarse_regular"; one = one if (RUNS / one).exists() else next(r["run_id"] for r in table(PC / "runs/planned/experiment_matrix.csv") if r["stage"] == "2B" and r["solver"] == "RANS")
with damage(RUNS / one): edit(one, minutes=2); c, t = py("gate.py", "3"); say("+", "a check older than a run it judged does not count", c != 0 and "out of date" in t, t)
with damage(PC / "THIS_IS_A_REHEARSAL.txt"): (PC / "THIS_IS_A_REHEARSAL.txt").unlink(); c, t = py("gate.py", "3"); say("+", "made-up results are refused in a real study", c != 0 and "MADE-UP" in t, t)
with damage(R / "aero", PC / "runs/planned/removed_runs.csv", PC / "runs/planned/added_runs.csv"):
    c, t = py("run_list.py", "remove-mach-0.40", "test"); c2, t2 = py("aero_tables.py"); say("+", "after removing Mach 0.40 on purpose (step 44) the tables are made without it", c == 0 and c2 == 0 and not any(float(r["mach"]) == 0.4 for r in table(R / "aero/sweep_choice.csv")), t + t2)
    c, t = py("run_list.py", "add-angle", name(0.9, 4, 30), "test"); c2, t2 = py("aero_tables.py"); say("+", "an added +6 degree run (step 66) is asked for until it is flown", c == 0 and c2 != 0 and "_A+6_" in t2, t + t2)

if "--no-docker" not in sys.argv:                 # 1 flights in the real RCAIDE box
    def fly(tag, change):
        a, o = R / f"aero_{tag}", R / f"mission_{tag}"; shutil.rmtree(a, ignore_errors=True); shutil.rmtree(o, ignore_errors=True); shutil.copytree(R / "aero", a); change(a)
        p = subprocess.run(["sh", "scripts/mission/box.sh", "fly.py", f"results/mission_{tag}", "--aero", f"results/aero_{tag}"], cwd=PC, env=ENV, capture_output=True, text=True, encoding="utf-8", errors="replace"); f = o / "missions.csv"
        return (table(f)[1] if f.exists() else {}), p.stdout + p.stderr
    def without(m):
        def change(a):
            write(a / "Oblique.csv", [r for r in table(a / "Oblique.csv") if float(r["mach"]) != m]); s = table(a / "Oblique_speeds.csv"); [r.update(status="NO TRIM", sweep_deg="") for r in s if float(r["mach"]) == m]; write(a / "Oblique_speeds.csv", s)
        return change
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor() as pool: a, b = pool.map(lambda x: fly(*x), (("no140", without(1.4)), ("no105", without(1.05))))
    say(1, f"an oblique aircraft that cannot fly level at Mach 1.40 is not reported as cruising there: {a[0].get('cannot_reach')}", a[0] and float(a[0]["top_mach"]) <= 1.2 and "SPEED_NOT_FLYABLE" in a[0]["tried"] and "CANNOT REACH" in a[0]["cannot_reach"], a[1])
    say(1, f"nor one that cannot fly level at Mach 1.05 on the way: {b[0].get('cannot_reach')}", b[0] and (float(b[0]["top_mach"]) <= 0.95) and "SPEED_NOT_FLYABLE" in b[0]["tried"], b[1])
print("SILENT FAILURES:", "FAIL" if bad else "PASS"); sys.exit(bool(bad))
