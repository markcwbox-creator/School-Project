"""Do the shares for several computers cover every run exactly once, and are copied results recognised?   python -X utf8 scripts/tests/test_shares.py

Lists only. Nothing is built or flown."""
import csv, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "scripts")); import make_mesh, run_case, wing_design
wing_design.resolve = lambda r: dict(r, aspect_ratio="10" if r["aspect_ratio"] == "WIN" else r["aspect_ratio"], pivot_pct="60" if r["pivot_pct"] in ("WIN", "TOP") else r["pivot_pct"], wing="T.OW.W.0") if r["aircraft"] == "Oblique" else r      # a made-up wing choice
rows = [r for r in csv.DictReader(open(ROOT / "runs/planned/experiment_matrix.csv", encoding="utf-8")) if r["computer"] == "PC"]; bad = 0


def say(ok, text):
    global bad; bad += not ok; print("PASS" if ok else "FAIL", text)


for stage in ("2B", "3A1", "3A3", "3P", "3", "3T", "4"):
    pick = [r for r in rows if stage in (r["stage"], r["first_needed"])]; want = sorted(r["run_id"] for r in pick if not r["copy"] and r["first_needed"] == stage)
    for n in (1, 2, 4, 7):
        parts = [run_case.share_of(pick, f"{k}/{n}", stage) for k in range(1, n + 1)]; got = sorted(r["run_id"] for p in parts for r in p); size = [len(p) for p in parts]
        say(got == want and all(abs(s - len(want) / n) <= 4 for s in size), f"Stage {stage}, {n} computers: {len(want)} runs, each once; shares of {size}")
print("SHARES:", "FAIL" if bad else "PASS"); sys.exit(bool(bad))
