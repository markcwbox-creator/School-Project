"""Does the averaging rule (D25) count and refuse the right runs?   python -X utf8 scripts/tests/test_averaging_rule.py

Uses the saved drag histories of the design tests of 28 and 29 December, plus made-up ones. The design tests are not study data."""
import csv, json, math, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "scripts")); import run_case
RULE = json.loads((ROOT / "config/averaging_rule.json").read_text(encoding="utf-8")); NAMES = ["CL", "CD", "CSF", "CMx", "CMy", "CMz"]; bad = 0; D = ROOT / "results_pc/drag_map_mesh_test_26dec/evening_tests"


def say(ok, text):
    global bad; bad += not ok; print("PASS" if ok else "FAIL", text)


def judge(cd, cl=None): return run_case.averages([[str(l), str(d), "0", "0", "0", "0"] for d, l in zip(cd, cl or [0.4] * len(cd))], NAMES, RULE)


def saved(folder):
    r = list(csv.DictReader(open(D / folder / "drag_history.csv", encoding="utf-8"))); return judge([float(x["CD"]) for x in r], [float(x["CL"]) for x in r])


for folder, want in (("study_meshes/Baseline_coarse_steady", True), ("streamlined_mount", True), ("averaging_check", True), ("closed_gap", True), ("study_meshes/Oblique_coarse_steady", False), ("turntable", False)):
    a = saved(folder); d = a["forces"]["CD"]; say(a["meets_the_limits"] == want, f"{folder}: average drag {d['mean']:.7f}, standard deviation {1e4 * d['standard_deviation']:.2f} counts, averages differ by {1e4 * d['largest_difference_between_averages']:.2f} counts -> {'meets' if want else 'misses'} the limits")
wave = lambda i, size, drift=0.0: 0.04 + size * math.sin(i / 7) + drift * i
say(judge([wave(i, 1e-4) for i in range(3000)])["meets_the_limits"], "a small steady swing meets the limits")
say(not judge([wave(i, 4e-4) for i in range(3000)])["meets_the_limits"], "a large steady swing misses them")
say(not judge([wave(i, 0, 4e-7) for i in range(3000)])["meets_the_limits"], "a slow drift without any swing misses them")
say(not judge([wave(i, 0) if i < 2999 else float("nan") for i in range(3000)])["meets_the_limits"], "a run with a missing number misses them")
say(judge([wave(i, 0) for i in range(1999)]) is None, "a run shorter than 2,000 steps is not averaged")
print("AVERAGING RULE:", "FAIL" if bad else "PASS"); sys.exit(bool(bad))
