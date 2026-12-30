"""Stops a stage from starting until the validation before it has passed, so no time or money is spent on a setup that does not work.
Usage: python scripts/gate.py 3          (pc/run_stage.sh does this by itself)
A check counts only if it is newer than everything it judged: each check file keeps the contents of its inputs (identity.py), and every run
of the stages before must still belong to today's wing, mesh and settings (finished.py).
To go on after a failure on purpose, give a reason. It is written to results/gate_overrides.csv and must be reported:
       OVERRIDE="my reason" sh pc/run_stage.sh 3"""
import csv, json, os, sys
from datetime import datetime
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import identity, run_list, swap_speed

ROOT = Path(__file__).resolve().parent.parent; R = ROOT / "results"
# name, check file, first letters of the rows that count, stages whose runs it judges (or a list of files)
ZERO = [("Stage 0, software tests", "stage0_checks.csv", "", None), ("Stage 0, engine table", "engine/engine_checks.csv", "", None)]
PC = [("Stage 0B, setup of the PC", "verification/pc.csv", "", ("P",))]
AWS = [("Stage 0B, setup of AWS", "verification/aws.csv", "", None), ("Stage 0B, PC and AWS give the same answer", "verification/both.csv", "", ["verification/pc.csv", "verification/aws.csv", *(f"verification/{f.name}" for f in sorted((R / "verification").glob("*.csv")) if f.stem not in ("pc", "aws", "both"))])]      # the last ones: extra computers (step 3)
ONERA = [("Stage 1, ONERA M6 wing", "validation/onera_m6/summary.csv", "", ("1",)), ("Stage 1, high resolution", "friction_runs/checks.csv", "1_", ("1",))]
F8 = [("Stage 2, F-8 aircraft", "validation/f8_owra/checks.csv", "", ("2",)), ("Stage 2, high resolution", "friction_runs/checks.csv", "2_", ("2",))]
LOW = [("Stage 2B, low against high", "qualification/checks.csv", "2B_", ("2B",)), ("Stage 2B, high resolution", "friction_runs/checks.csv", "2B_", ("2B",))]
BEST = [("Stage 4, repeat of the same run", "stage4/repeat_check.csv", "", ("4",)), ("Stage 5, chosen wing, low against high", "qualification/checks.csv", "5_", ("2B", "4", "5")), ("Stage 5, high resolution", "friction_runs/checks.csv", "5_", ("5",))]
FUEL = [("Stage 6, fuel checked without RCAIDE", "mission/independent_checks.csv", "", ["mission/missions.csv", "aero/Baseline.csv", "aero/Oblique.csv", "aero/Baseline_speeds.csv", "aero/Oblique_speeds.csv", "engine/engine_table.csv"])]
WING = [("Stage 3, choice of the wing", "stage3/final_choice.csv", None, ("3A1", "3A2", "3A3", "3A4", "3P", "3", "3T"))]                                  # start None: it must exist and be up to date. What it says is a result, not a pass or fail
TABLES = [("Stage 4, control", "control/control_checks.csv", None, ("4",)), ("Stage 4, lift and drag tables", "aero/sweep_choice.csv", None, ("4", "4H"))]
BASE = ZERO + PC + AWS + ONERA + F8
NEEDS = {"0": [], "0B": ZERO, "1": ZERO + PC, "2": ZERO + PC, "2B": BASE, "2BX": BASE, "3": BASE + LOW, "4": BASE + LOW + WING, "5": BASE + LOW + WING, "6": BASE + LOW + WING + TABLES + BEST, "7": BASE + LOW + WING + TABLES + BEST + FUEL}
EARLIER = {"0": (), "0B": (), "1": (), "2": (), "2B": ("1", "2"), "2BX": ("1", "2", "2B"), "3": ("1", "2", "2B", "2BX"), "4": ("1", "2", "2B", "2BX")}                    # runs that must still be up to date


def out_of_date(stage):
    import finished; every = ("1", "2", "2B", "2BX", "3A1", "3A2", "3A3", "3A4", "3P", "3", "3T", "4", "4H", "5"); bad = []
    for r in finished.of_stages(EARLIER.get(stage, every), R / "runs"):
        problem = finished.look_up(r, R / "runs")[2]
        if problem: bad.append(f"{r['run_id']}: {problem}. Start its stage again")
    return bad[:20] + ([f"... and {len(bad) - 20} more"] if len(bad) > 20 else [])


def made_up():
    """Rehearsal results may never be mixed with real ones."""
    if (ROOT / "THIS_IS_A_REHEARSAL.txt").exists(): return []
    return [f"{f.parent.name} is a MADE-UP rehearsal result" for f in (R / "runs").glob("*/summary.json") if "FAKE" in json.loads(f.read_text(encoding="utf-8"))]


def problems(stage):
    bad = made_up() + out_of_date(stage)
    for name, file, start, judged in NEEDS[stage]:
        f = R / file
        if not f.exists(): bad.append(f"{name}: not done yet (results/{file} is missing)"); continue
        if judged:
            import finished; now = [R / p for p in judged if (R / p).exists()] if isinstance(judged, list) else finished.summaries(judged, R / "runs"); changed = identity.inputs_changed(f, now)
            if changed: bad.append(f"{name}: out of date, do this check again ({changed[0]}{f', and {len(changed) - 1} more' if len(changed) > 1 else ''})")
        if start is None: continue
        rows = [r for r in csv.DictReader(open(f, encoding="utf-8")) if next(iter(r.values())).startswith(start)]
        if not any(r["result"] == "PASS" for r in rows): bad.append(f"{name}: no passed checks")
        for r in rows:
            v = list(r.values())
            if file == "qualification/checks.csv" and r["result"] == "FAIL" and swap_speed.handled(r): continue       # this speed, angle or aspect ratio was handed over to the high resolution
            if r["result"] in ("SKIPPED", "input"): continue          # SKIPPED: a flight that could not be flown is a result, reported in missions.csv. input: a number the engine was set to, so not a check
            if "information" not in v and r["result"] != "PASS": bad.append(f"{name}: {v[0]} | {v[1]} | {v[2]} | {r['result'] or 'NOT DONE'}")
    if stage not in ("0", "0B", "1", "2", "2B", "2BX"):
        plan = run_list.rows(("experiment_matrix",))
        if (R / "validation/f8_owra/comparison.csv").exists():
            n = sum(r["status"] == "CONVERGED" for r in csv.DictReader(open(R / "validation/f8_owra/comparison.csv", encoding="utf-8"))); want = sum(r["stage"] == "2" for r in plan)
            if n < want: bad.append(f"Stage 2, F-8 aircraft: only {n} of {want} runs can be used")
        judged = {r["run"] for r in csv.DictReader(open(R / "qualification/checks.csv", encoding="utf-8"))} if (R / "qualification/checks.csv").exists() else set()
        for st in ("2B",) + (("5",) if stage in ("6", "7") else ()):
            lost = [r["run_id"] for r in plan if r["stage"] == st and r["solver"] == "RANS" and r["run_id"] not in judged]
            if lost: bad.append(f"Stage {st}: {len(lost)} high-resolution runs are missing: {', '.join(lost)}")
    if stage not in ("0", "0B", "1", "2", "2B", "2BX") and swap_speed.settings()["aspect_ratios"]:
        f = R / "qualification/checks.csv"; rows = [r for r in csv.DictReader(open(f, encoding="utf-8")) if r["run"].startswith("2BX_")] if f.exists() else []
        want = {r["run_id"] for r in csv.DictReader(open(swap_speed.RUNS, encoding="utf-8")) if r["stage"] == "2BX" and r["solver"] == "RANS"}
        if want - {r["run"] for r in rows}: bad.append("Stage 2BX: not done yet")
        bad += [f"Stage 2BX: {r['run']} | {r['check']} | {r['value']}" for r in rows if r["result"] == "FAIL"]
    return bad


if __name__ == "__main__":
    stage = sys.argv[1]
    if stage not in NEEDS: sys.exit(f"unknown stage {stage}")
    bad = problems(stage); why = os.environ.get("OVERRIDE", "").strip()
    if not bad: print(f"GATE: OPEN. Everything needed before Stage {stage} has passed."); sys.exit(0)
    print(f"GATE: CLOSED. Stage {stage} was not started. Fix these first:", *bad, sep="\n  ")
    if not why: sys.exit(1)
    R.mkdir(exist_ok=True); f = R / "gate_overrides.csv"; new = not f.exists()
    with open(f, "a", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh); w.writerows(([["time", "stage", "reason", "failed_checks"]] if new else []) + [[datetime.now().isoformat(timespec="seconds"), stage, why, " ; ".join(bad)]])
    print(f"OVERRIDDEN by the person running it: {why}. Saved in results/gate_overrides.csv. Report this with the results.")
