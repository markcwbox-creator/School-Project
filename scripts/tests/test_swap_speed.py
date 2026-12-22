"""Tests the plan for a failed Stage 2B with made-up check results, in a throwaway folder.   python scripts/tests/test_swap_speed.py"""
import csv, json, shutil, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "scripts"))
import finished, run_list, swap_speed as S, aero_tables as A, wing_design
bad = 0; tmp = Path(tempfile.mkdtemp(prefix="swap_test_")); plan = list(csv.DictReader(open(ROOT / "runs/planned/experiment_matrix.csv", encoding="utf-8"))); high = [r for r in plan if r["stage"] == "2B" and r["solver"] == "RANS"]


def check(what, ok): global bad; bad += not ok; print("PASS" if ok else "FAIL", what)
def fail(mach, alpha=2, ar=None, what="drag at the same lift, low against high"):
    r = next(r for r in high if float(r["mach"]) == mach and float(r["alpha_deg"]) == alpha and r["aircraft"] == "Oblique" and (ar is None or float(r["aspect_ratio"]) == ar) and (ar or r["aspect_ratio"] == "10")); return dict(run=r["run_id"], group=r["note"], check=what, value="+30%", limit="10%", result="FAIL")


S.CFG, S.RUNS = tmp / "high.json", tmp / "swap_runs.csv"; run_list.FOLDER = tmp; shutil.copyfile(ROOT / "runs/planned/experiment_matrix.csv", tmp / "experiment_matrix.csv")
wing_design.ready = lambda r: True; wing_design.resolve = lambda r: dict(r, aspect_ratio="10", pivot_pct="60", wing="T.OW.W.0") if r["aspect_ratio"] == "WIN" else r; finished.outdated = lambda *a: ""          # whether a result is up to date is tested in test_silent_failures.py
check("a pass changes nothing", S.decide([dict(fail(1.2), result="PASS")])["speeds"] == set())
for m in (0.9, 1.4): check(f"a failure at Mach {m} in regular flight stops the study", bool(S.decide([fail(m)])["stop"]))
check("Mach 1.20 swaps Mach 1.20 only", S.decide([fail(1.2)])["speeds"] == {1.2})
check("Mach 1.05 swaps 0.95, 1.05 and 1.10", S.decide([fail(1.05)])["speeds"] == {0.95, 1.05, 1.1})
check("a failure at +4 degrees removes +4 degrees", S.decide([fail(1.4, 4)])["largest_angle"] == 2)
check("a lift failure alone needs a written reason, not a swap", S.decide([fail(1.2, what="lift at the same angle, low minus high")])["reason_needed"] != [])
act = S.decide([fail(1.2), fail(1.4, 2, 20)]); runs = S.extra_runs(plan, act); four = [r for r in runs if r["stage"] == "4H"]; x = [r for r in runs if r["stage"] == "2BX"]
here = [r for r in plan if r["stage"] == "4" and r["mach"] == "1.2"]
check(f"the swap flies every Stage 4 condition at Mach 1.20 again, for both aircraft ({len(four)} runs)", len(four) == len(here) and {r["aircraft"] for r in four} == {"Baseline", "Oblique"} and all(r["solver"] == "RANS" and r["computer"] == "AWS" for r in four))
check("every new run has its own name", len({r["run_id"] for r in runs + plan}) == len(runs) + len(plan))
check(f"aspect ratio 20 failing checks aspect ratio 13 ({len(x)} runs)", {r["aspect_ratio"] for r in x} == {"13"} and sum(r["solver"] == "RANS" for r in x) == 1 and sum(r["solver"] == "Euler" for r in x) == 3)
check("not handled before it is accepted", not S.handled(fail(1.2)))
S.CFG.write_text(json.dumps(dict(speeds=[1.2], largest_angle=None, aspect_ratios=[20.0]))); check("handled after it is accepted, and other speeds are not", S.handled(fail(1.2)) and not S.handled(fail(1.05)) and not S.handled(fail(1.4)))
check("aspect ratios above 13 can no longer win", S.allowed_aspect_ratios(0.5, 20) == (0.5, 13))
with open(S.RUNS, "w", newline="") as h: w = csv.DictWriter(h, list(plan[0])); w.writeheader(); w.writerows(runs)
folder = tmp / "runs"
def put(r, cd): d = folder / r["run_id"]; d.mkdir(parents=True); (d / "summary.json").write_text(json.dumps(dict(run_id=r["run_id"], status="CONVERGED", CL=0.1, CD=cd, mesh="x.su2", mesh_report=dict(aircraft_skin_m2=300.0), input_row=dict(r, aspect_ratio=r["aspect_ratio"] if r["aspect_ratio"] not in ("WIN", "BEST") else "10"))))
for r in plan:
    if r["stage"] == "4" and not r["note"]: put(r, 0.02)
for r in four[:-1]: put(r, 0.05)
try: A.collect(folder); check("tables refuse to be made while one swapped run is missing", False)
except SystemExit as e: check("tables refuse to be made while one swapped run is missing", four[-1]["run_id"] in str(e))
put(four[-1], 0.05); rows = A.collect(folder)[0]; a, b = ([r for r in rows if r["mach"] == m] for m in (1.2, 0.8))
check("at the swapped speed only high-resolution runs are used, without adding friction twice", len(a) == len(four) and all(r["CD"] == 0.05 and r["run_id"].startswith("4H_") for r in a))
check("other speeds still use the low resolution with friction added", len(b) > 0 and all(r["run_id"].startswith("4_") and r["CD"] > 0.02 for r in b))
shutil.rmtree(tmp); print("SWAP PLAN:", "FAIL" if bad else "PASS"); sys.exit(bool(bad))
