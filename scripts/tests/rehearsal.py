"""Rehearses the WHOLE study, Stage 0 to Stage 7, in two throwaway copies (a "PC" and an "AWS machine"), with the real launchers, gates, checks, choices and flights.
Only the flow runs are made up (make_fake_study.py), and RCAIDE's own example is not repeated. Needs Docker for the flights.   python -X utf8 scripts/tests/rehearsal.py EMPTY_FOLDER
Given the folder of a rehearsal that stopped, it copies the changed scripts again and goes on after the last finished step.
A made-up number may fail an accuracy check. Such a FAIL is turned into a PASS here, counted and printed, only so that the next stage can be rehearsed.
Every other stop is an error of the scripts. No result of this means anything."""
import csv, json, os, shutil, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
REAL = Path(__file__).resolve().parents[2]; base = Path(sys.argv[1]).resolve(); assert "test" in str(base).lower() and (not list(base.glob("*")) or (base / "pc/THIS_IS_A_REHEARSAL.txt").exists()), "give an empty folder with 'test' in its path"
PC, AWS, BIN = base / "pc", base / "aws", base / "bin"; begin = time.time(); forced = count = 0; DONE = base / "done.txt"; done = DONE.read_text().split("\n") if DONE.exists() else []


def copy(to):
    again = to.exists()
    if not again: subprocess.run(["git", "clone", "-q", "--local", "--no-hardlinks", str(REAL), str(to)], check=True)
    for f in subprocess.run(["git", "ls-files", "-m", "-o", "--exclude-standard"], cwd=REAL, capture_output=True, text=True).stdout.split("\n"):
        if f and (REAL / f).exists(): (to / f).parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(REAL / f, to / f)
    for f in subprocess.run(["git", "ls-files", "-d"], cwd=REAL, capture_output=True, text=True).stdout.split("\n"):
        if f: (to / f).unlink(missing_ok=True)
    if again: return
    for f in (REAL / "geometry").glob("*.st*p"): shutil.copyfile(f, to / "geometry" / f.name)
    for d in (REAL / "results_pc/runs").glob("*"):
        if (d.name.startswith("P_") and d.name.endswith("_coarse") or d.name == "1_ONERA_M0.84_A+3.06_coarse") and (d / "surface_flow.csv").exists(): shutil.copyfile(d / "surface_flow.csv", to / "results_pc/runs" / d.name / "surface_flow.csv")
    (to / "THIS_IS_A_REHEARSAL.txt").write_text("Every result in this folder is made up.\n"); (to / "rehearsal_skins").mkdir(); s = json.loads((REAL / "results_pc/runs/1_ONERA_M0.84_A+3.06_coarse/summary.json").read_text())
    import hashlib; m = next(f for d in ("meshes", "meshes/old_tests") for f in (REAL / d).glob("ONERA_coarse.su2") if hashlib.sha256(f.read_bytes()).hexdigest() == s["mesh_sha256"]); shutil.copyfile(m, to / "rehearsal_skins/ONERA_coarse.su2")


def shims():
    """Stand-ins that are found before the real programs: flow runs become made-up runs, everything else goes through."""
    BIN.mkdir(exist_ok=True); py = Path(sys.executable).as_posix(); docker = Path(shutil.which("docker")).as_posix()
    (BIN / "python").write_text(f'''#!/bin/sh
case "$*" in
  *scripts/run_case.py*) while [ "$1" != scripts/run_case.py ]; do shift; done; shift; exec "{py}" -X utf8 scripts/tests/make_fake_study.py "$@";;
  *scripts/su2_example.py*) mkdir -p results/benchmark/onera_m6_tutorial; echo made-up > results/benchmark/onera_m6_tutorial/history.csv; echo "SU2 example: not repeated";;
  *) exec "{py}" -X utf8 "$@";;
esac
''', newline="\n")
    (BIN / "docker").write_text(f'''#!/bin/sh
case "$*" in
  *run_in_container.sh*) mkdir -p results/first_test; echo "exit code 0" > results/first_test/A_tutorial_log.txt; for i in 1 2 3 4 5 6 7 8 9 10 11; do echo "$i,PASS,"; done > results/first_test/summary.csv;;
  *school-su2:8.6.0*) while [ "$1" != school-su2:8.6.0 ]; do shift; done; shift; exec "$@";;
  *) exec "{docker}" "$@";;
esac
''', newline="\n")
    for f in BIN.iterdir(): f.chmod(0o755)


def sh(where, *command, ok=(0,), key=None):
    global count
    if key is None: count += 1; key = count
    key = f"{key} {where.name} {' '.join(command)}"
    if key in done: return None
    t = time.time(); p = subprocess.run(["sh", *command], cwd=where, env=dict(os.environ, PATH=f"{BIN}{os.pathsep}{os.environ['PATH']}", STOP_WHEN_DONE="0", PYTHONIOENCODING="utf-8"), capture_output=True, text=True, encoding="utf-8", errors="replace"); name = f"{where.name}: {' '.join(command)}"
    with open(base / "log.txt", "a", encoding="utf-8") as f: f.write(f"\n===== {name} (exit {p.returncode})\n{p.stdout}\n{p.stderr}\n")
    print(f"{time.time() - begin:5.0f} s  exit {p.returncode}  {name}  ({time.time() - t:.0f} s)", flush=True)
    if p.returncode not in ok: print("\n".join((p.stdout + p.stderr).splitlines()[-25:])); sys.exit(f"REHEARSAL: FAIL at {name}. Full log: {base / 'log.txt'}")
    with open(DONE, "a") as f: f.write(key + "\n")
    return p.stdout


def together(*jobs):
    """The PC and the AWS machine work at the same time, as in the real study."""
    global count; keys = [count + i + 1 for i in range(len(jobs))]; count += len(jobs)
    with ThreadPoolExecutor() as pool: [f.result() for f in [pool.submit(sh, *j[0], key=k, **j[1]) for j, k in zip(jobs, keys)]]


def force(where, *files):
    """Accuracy checks on made-up numbers: FAIL -> PASS, counted."""
    global forced
    for name in files:
        f = where / "results" / name; rows = list(csv.reader(open(f, encoding="utf-8"))); n = 0
        for r in rows[1:]:
            if r[-1] in ("FAIL", "NOT DONE") or r[-1] == "" and "information" not in r: print("        forced:", name, "|", " | ".join(r)[:150]) if n < 3 else None; r[-1] = "PASS"; n += 1       # only the word; the measured values stay
        forced += n
        with open(f, "w", newline="", encoding="utf-8") as h: csv.writer(h).writerows(rows)
        if n: print(f"        {n} of {len(rows) - 1} rows of {name} forced to PASS")


def bring_back():
    sh(AWS, "aws/box.sh", "python", "scripts/pack_results.py"); shutil.copyfile(AWS / "from_aws.tgz", PC / "from_aws.tgz"); before = {f: f.read_bytes() for f in (PC / "results/runs").glob("*/summary.json")}
    subprocess.run(["tar", "-xzf", "from_aws.tgz"], cwd=PC, check=True); changed = [f.parent.name for f, b in before.items() if f.read_bytes() != b and f.parent.name not in theirs]; assert not changed, f"AWS files replaced PC results: {changed[:5]}"


def expect_closed(stage, why):
    out = sh(PC, "-c", f"python scripts/gate.py {stage}", ok=(1,)); assert out is None or why in out, f"gate {stage} did not say '{why}':\n{out}"


if __name__ == "__main__":
    base.mkdir(exist_ok=True); copy(PC); copy(AWS); shims(); pc = lambda *a, **k: sh(PC, "pc/run_stage.sh", *a, **k); aws = lambda *a, **k: sh(AWS, "aws/run_stage.sh", *a, **k); P = lambda *a, **k: ((PC, "pc/run_stage.sh", *a), k); A = lambda *a, **k: ((AWS, "aws/run_stage.sh", *a), k)
    theirs = {r["run_id"] for r in csv.DictReader(open(PC / "runs/planned/experiment_matrix.csv", encoding="utf-8")) if r["computer"] == "AWS"}
    expect_closed("0B", "Stage 0, software tests"); pc("0"); together(P("0B", ok=(0, 1)), A("0B", ok=(0, 1))); force(PC, "verification/pc.csv"); force(AWS, "verification/aws.csv"); bring_back(); pc("check", "0B", ok=(0, 1)); force(PC, "verification/both.csv")
    for st, files in (("1", ("validation/onera_m6/summary.csv",)), ("2", ("validation/f8_owra/checks.csv",))):
        together(P(st), A(st)); bring_back(); pc("check", st, ok=(0, 1)); force(PC, "friction_runs/checks.csv", *files)
    pc("2B"); expect_closed("3", "Stage 2B, low against high"); aws("2B"); bring_back(); pc("check", "2B", ok=(0, 1)); force(PC, "friction_runs/checks.csv", "qualification/checks.csv")
    pc("3"); print("        chosen:", (PC / "config/winning_wing.json").read_text().replace("\n", " ")); pc("4"); pc("5")
    for f in ("wing_shape", "mounting_point", "winning_wing"): shutil.copyfile(PC / f"config/{f}.json", AWS / f"config/{f}.json")
    aws("5"); bring_back(); pc("check", "5", ok=(0, 1)); force(PC, "friction_runs/checks.csv", "qualification/checks.csv", "stage4/repeat_check.csv")
    pc("6"); pc("7"); c = json.loads((PC / "results/mission/conclusion.json").read_text()); print(json.dumps(c, indent=1)); plan = list(csv.DictReader(open(PC / "runs/planned/experiment_matrix.csv", encoding="utf-8"))); have = {d.name for d in (PC / "results/runs").iterdir()}
    lost = [r["run_id"] for r in plan if r["run_id"] not in have and r["mesh"] != "tutorial"]; print("planned runs without a result:", lost)
    good = not lost and "interval_95_pct" in c; print(f"REHEARSAL: {'PASS' if good else 'FAIL'} in {time.time() - begin:.0f} s. {forced} accuracy checks on made-up numbers were forced"); sys.exit(not good)
