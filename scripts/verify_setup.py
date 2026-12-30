"""Stage 0B: does the setup make sense on THIS computer? Run it on the PC and on AWS before any real run there.

Reads the 8 verification runs (7 in runs/planned/pilot_runs.csv and the coarse ONERA wing) and the small tests. Writes results/verification/pc.csv or aws.csv (or <name>.csv on an extra computer: --name lab1).
Each rule is something that must be true if the setup is right, whichever aircraft turns out better."""
import csv, json, math, platform, subprocess, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import finished, identity, su2_output

NAME = "pc" if "--pc" in sys.argv else sys.argv[sys.argv.index("--name") + 1] if "--name" in sys.argv else "aws"; ROOT = su2_output.ROOT; RUNS = ROOT / "results/runs"; out = []
ONE = "ONERA coarse lift and drag"; TOL = 0.005


def compare():
    """check 0B, on the PC after AWS's results are copied back: both computers must give the same ONERA lift and drag within 0.5%. Writes results/verification/both.csv."""
    got = {}
    for who in ("pc", "aws"):
        f = ROOT / f"results/verification/{who}.csv"
        if f.exists(): got[who] = next((r["value"] for r in csv.DictReader(open(f, encoding="utf-8")) if r["check"] == ONE), None)
    if got.get("pc") and got.get("aws"):
        (a, b), (c, d) = (map(float, got["pc"].split(",")), map(float, got["aws"].split(","))); ok = abs(c / a - 1) <= TOL and abs(d / b - 1) <= TOL
        row = ["both computers", ONE, f"PC {a:.6f}, {b:.6f}; AWS {c:.6f}, {d:.6f}", "the same within 0.5%", "PASS" if ok else "FAIL"]
    else: row = ["both computers", ONE, f"missing from: {', '.join(w for w in ('pc', 'aws') if not got.get(w))}", "the same within 0.5%", "NOT DONE"]
    rows = [row]                                       # extra computers (step 10): each must also have passed its own checks and agree with the PC
    for f in sorted((ROOT / "results/verification").glob("*.csv")):
        if f.stem in ("pc", "aws", "both") or not got.get("pc"): continue
        t = list(csv.DictReader(open(f, encoding="utf-8"))); v = next((r["value"] for r in t if r["check"] == ONE), None); a, b = map(float, got["pc"].split(","))
        if not v: rows.append([f.stem, ONE, "missing", "the same within 0.5%", "NOT DONE"]); continue
        c, d = map(float, v.split(",")); ok = abs(c / a - 1) <= TOL and abs(d / b - 1) <= TOL and all(r["result"] == "PASS" for r in t)
        rows.append([f"PC and {f.stem}", ONE, f"PC {a:.6f}, {b:.6f}; {f.stem} {c:.6f}, {d:.6f}", "the same within 0.5%, and its own checks passed", "PASS" if ok else "FAIL"])
    with open(ROOT / "results/verification/both.csv", "w", newline="", encoding="utf-8") as fh: csv.writer(fh).writerows([["group", "check", "value", "rule", "result"], *rows])
    identity.record_inputs(ROOT / "results/verification/both.csv", [f for f in (ROOT / "results/verification").glob("*.csv") if f.stem != "both"])
    for r in rows: print(*r, sep=" | ")
    sys.exit(0 if all(r[4] == "PASS" for r in rows) else 1)


if "--compare" in sys.argv: compare()
add = lambda group, what, value, rule, ok: out.append([group, what, value, rule, "NOT DONE" if ok is None else "PASS" if ok else "FAIL"])
load = lambda f: json.loads(f.read_text(encoding="utf-8")) if f.exists() else None


def script(name, *args):
    p = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "scripts" / name), *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8"); return p.returncode == 0, (p.stdout.strip().splitlines() or [p.stderr.strip()[-100:]])[-1][:110]


for what, name in (("security rules", "tests/test_security_rules.py"), ("audit controls (mistakes found 19 December)", "tests/test_audit_controls.py"), ("mesh-error method gives known answers", "mesh_error.py"), ("friction formula matches standard charts", "friction.py"), ("control method reproduces NASA's published aircraft", "control_design.py")):
    ok, text = script(name); add("small tests", what, text, "passes", ok)
here = lambda s: s if s and s.get("computer", "Windows") == platform.system() else None      # files from another computer do not count
s = here(load(RUNS / "1_ONERA_M0.84_A+3.06_coarse/summary.json"))          # recorded here, compared between the two computers by check 0B (compare above)
if s: add("record for check 0B", ONE, f"{s['CL']:.6f}, {s['CD']:.6f}", "recorded; PC and AWS must agree within 0.5%", s["status"] == "CONVERGED")
else: add("record for check 0B", ONE, "", "finished", None)
ids = [r["run_id"] for r in csv.DictReader(open(ROOT / "runs/planned/pilot_runs.csv", encoding="utf-8"))]; done = {i: here(load(RUNS / i / "summary.json")) for i in ids}
for i, s in done.items():
    add("run finished", i, s["status"] if s else "", "CONVERGED", s and s["status"] == "CONVERGED" if s else None)
    if not s: continue
    m = identity.mesh_facts(s); bad = [k for k, v in m["checks"].items() if v != "PASS"]; add("mesh", i, ", ".join(bad) or "all checks pass", "all pass", not bad)
    r = s["input_row"]
    if "fan_face" in s: add("engine", f"{i}: Mach at the fan face", s["fan_face"]["fan_face_mach"], "0.40 within 0.05", abs(s["fan_face"]["fan_face_mach"] - 0.40) <= 0.05)
    if r["aircraft"] in ("Baseline", "ONERA") and not float(r["beta_deg"] or 0): add("symmetry", f"{i}: side force on a symmetric shape, as a share of lift", f"{100 * abs(s['CY'] / s['CL']):.2f}%", "1% or less", abs(s["CY"] / s["CL"]) <= 0.01)
    try: su2_output.read(RUNS / i); add("sums", f"{i}: pressures add up to SU2's own lift and drag", "yes", "yes", True)
    except FileNotFoundError: add("sums", f"{i}: pressures add up", "surface file missing", "yes", None)
    except AssertionError as e: add("sums", f"{i}: pressures add up", str(e)[:90], "yes", False)
g = lambda i, k: done.get(i) and done[i][k]
for craft, tag in (("original C608", "P_Baseline_M1.40"), ("oblique C608", "P_Oblique_AR8_P50_S60_M1.40")):
    a, b, c = (f"{tag}_A+0_coarse", f"{tag}_A+2_coarse", f"{tag}_A+2_B+2_coarse")
    if done.get(a) and done.get(b): k = (g(b, "CL") - g(a, "CL")) / math.radians(2); add("sense", f"{craft}: lift rises with angle of attack (per radian, body area)", round(k, 2), "between 0.5 and 4", 0.5 < k < 4); add("sense", f"{craft}: drag rises with lift", f"{g(a, 'CD'):.4f} to {g(b, 'CD'):.4f}", "rises", g(b, "CD") > g(a, "CD"))
    if done.get(b) and done.get(c): d = g(c, "CY") - g(b, "CY"); add("sense", f"{craft}: air from the left pushes it to the right", round(d, 4), "above 0", d > 0)
ok, text = script("friction_check.py"); f = ROOT / "results/friction_runs/checks.csv"
if f.exists():
    for r in csv.DictReader(open(f, encoding="utf-8")):
        if r["run"].startswith("P_"): add("friction run", r["check"], r["value"], r["limit"], r["result"] == "PASS")
t = [(i, s) for i, s in done.items() if s]
if t: i, s = max(t, key=lambda x: x[1]["peak_memory_GB"]); add("size", f"largest memory: {i}", f"{s['peak_memory_GB']} GB, {s['minutes']} min on {s['threads']} threads", "recorded", True)
(ROOT / "results/verification").mkdir(parents=True, exist_ok=True)
with open(ROOT / f"results/verification/{NAME}.csv", "w", newline="", encoding="utf-8") as fh: csv.writer(fh).writerows([["group", "check", "value", "rule", "result"]] + out)
identity.record_inputs(ROOT / f"results/verification/{NAME}.csv", finished.summaries(("P",)))
for o in out: print(*o, sep=" | ")
n = {k: sum(o[4] == k for o in out) for k in ("PASS", "FAIL", "NOT DONE")}; print(n, "Do not start Stage 1 until everything passes" if n["FAIL"] + n["NOT DONE"] else "SETUP VERIFIED"); sys.exit(0 if not n["FAIL"] + n["NOT DONE"] else 1)
