"""Stops a stage from starting until the validation before it has passed, so no time or money is spent on a setup that does not work.
Usage: python scripts/gate.py 3          (pc/run_stage.sh does this by itself)
To go on after a failure on purpose, give a reason. It is written to results/gate_overrides.csv and must be reported:
       OVERRIDE="my reason" sh pc/run_stage.sh 3"""
import csv, os, sys
from datetime import datetime
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import swap_speed

ROOT = Path(__file__).resolve().parent.parent; R = ROOT / "results"
PC = [("Stage 0B, setup of the PC", "verification/pc.csv", "")]
AWS = [("Stage 0B, setup of AWS", "verification/aws.csv", ""), ("Stage 0B, PC and AWS give the same answer", "verification/both.csv", "")]
ONERA = [("Stage 1, ONERA M6 wing", "validation/onera_m6/summary.csv", ""), ("Stage 1, high resolution", "friction_runs/checks.csv", "1_")]
F8 = [("Stage 2, F-8 aircraft", "validation/f8_owra/checks.csv", ""), ("Stage 2, high resolution", "friction_runs/checks.csv", "2_")]
LOW = [("Stage 2B, low against high", "qualification/checks.csv", "2B_"), ("Stage 2B, high resolution", "friction_runs/checks.csv", "2B_")]
BEST = [("Stage 4, repeat of the same run", "stage4/repeat_check.csv", ""), ("Stage 5, chosen wing, low against high", "qualification/checks.csv", "5_"), ("Stage 5, high resolution", "friction_runs/checks.csv", "5_")]
FUEL = [("Stage 6, fuel checked without RCAIDE", "mission/independent_checks.csv", "")]
BASE = PC + AWS + ONERA + F8
NEEDS = {"0": [], "0B": [], "1": PC, "2": PC, "2B": BASE, "2BX": BASE, "6": BASE + LOW + BEST, "7": BASE + LOW + BEST + FUEL}       # Stages 3, 4 and 5 need BASE + LOW

def problems(stage):
    bad = []
    for name, file, start in NEEDS.get(stage, NEEDS["2B"] + LOW):
        f = R / file
        if not f.exists(): bad.append(f"{name}: not done yet (results/{file} is missing)"); continue
        rows = [r for r in csv.DictReader(open(f, encoding="utf-8")) if next(iter(r.values())).startswith(start)]
        if not any(r["result"] == "PASS" for r in rows): bad.append(f"{name}: no passed checks")
        for r in rows:
            v = list(r.values())
            if file == "qualification/checks.csv" and r["result"] == "FAIL" and swap_speed.handled(r): continue       # this speed, angle or aspect ratio was handed over to the high resolution
            if r["result"] == "SKIPPED": continue          # a flight that could not be flown is a result, reported in missions.csv, not a failed check
            if "information" not in v and r["result"] != "PASS": bad.append(f"{name}: {v[0]} | {v[1]} | {v[2]} | {r['result'] or 'NOT DONE'}")
    if stage not in ("0", "0B", "1", "2", "2B", "2BX") and (R / "validation/f8_owra/comparison.csv").exists():
        n = sum(r["status"] == "CONVERGED" for r in csv.DictReader(open(R / "validation/f8_owra/comparison.csv", encoding="utf-8")))
        want = sum(r["stage"] == "2" for r in csv.DictReader(open(ROOT / "runs/planned/experiment_matrix.csv", encoding="utf-8")))
        if n < want: bad.append(f"Stage 2, F-8 aircraft: only {n} of {want} runs can be used")
        have = {r["run"] for r in csv.DictReader(open(R / "qualification/checks.csv", encoding="utf-8"))} if (R / "qualification/checks.csv").exists() else set()
        lost = [r["run_id"] for r in csv.DictReader(open(ROOT / "runs/planned/experiment_matrix.csv", encoding="utf-8")) if r["stage"] == "2B" and r["solver"] == "RANS" and r["run_id"] not in have]
        if lost: bad.append(f"Stage 2B: {len(lost)} high-resolution runs are missing: {', '.join(lost)}")
    if stage not in ("0", "0B", "1", "2", "2B", "2BX") and swap_speed.settings()["aspect_ratios"]:
        f = R / "qualification/checks.csv"; rows = [r for r in csv.DictReader(open(f, encoding="utf-8")) if r["run"].startswith("2BX_")] if f.exists() else []
        want = {r["run_id"] for r in csv.DictReader(open(swap_speed.RUNS, encoding="utf-8")) if r["stage"] == "2BX" and r["solver"] == "RANS"}
        if want - {r["run"] for r in rows}: bad.append("Stage 2BX: not done yet")
        bad += [f"Stage 2BX: {r['run']} | {r['check']} | {r['value']}" for r in rows if r["result"] == "FAIL"]
    return bad


if __name__ == "__main__":
    stage = sys.argv[1]; bad = problems(stage); why = os.environ.get("OVERRIDE", "").strip()
    if not bad: print(f"GATE: OPEN. Everything needed before Stage {stage} has passed."); sys.exit(0)
    print(f"GATE: CLOSED. Stage {stage} was not started. Fix these first:", *bad, sep="\n  ")
    if not why: sys.exit(1)
    f = R / "gate_overrides.csv"; new = not f.exists()
    with open(f, "a", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh); w.writerows(([["time", "stage", "reason", "failed_checks"]] if new else []) + [[datetime.now().isoformat(timespec="seconds"), stage, why, " ; ".join(bad)]])
    print(f"OVERRIDDEN by the person running it: {why}. Saved in results/gate_overrides.csv. Report this with the results.")
