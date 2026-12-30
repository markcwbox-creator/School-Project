"""Automatic checks for mistakes found in the 19 December 2026 audit, so they cannot happen again unnoticed.

Each check is named after the mistake it guards against. Fails (exit code 1) if any check fails.

  A1  Numbers quoted in the documents must match the raw result files (docs/claims.csv lists each one).
      Guards against: reporting a summary line or a target instead of the measured number.
  A2  Stages 1, 2B and 5 must use the same mesh-error function (Eca and Hoekstra, 2014).
      Guards against: two stages quietly using two different rules.
  A3  The ONERA mesh-error result is recomputed from the raw run files and must match what is saved.
      Guards against: a summary that does not follow from the raw numbers.
  A4  The memory measurement reads the program it starts (checked with a program of known size).
      Guards against: measuring the wrong process.
  A5  The F-8 wing pivot reproduces NASA's stated geometry: 10 deg bank and 0 deg incidence at 65 deg sweep,
      0 deg incidence at 0 deg sweep (NASA/TM-1999-209579, pp. 4-5).
  A6  Verified input files (airfoils, wind-tunnel points) have not changed since they were checked by hand
      against the NASA report. If one changes on purpose, check it again and update the fingerprint here.
  A7  The wind-tunnel points can be re-extracted from the NASA PDF and give the same file.
  A8  Run counts in the procedure's summary table match the run list.
  A9  Every script the procedure names exists.
  A10 Every reference is cited, and every "Name (year)" citation has a reference.
  A11 The highlighted decision codes in the procedure match the open list in document 16.
  A12 Saved mesh reports must say how far the real cell count is from the target, and the procedure's mesh
      table must call its counts targets.
  A13 The stage launchers really start every planned run, and every stage of the procedure says what goes in,
      what it optimizes, its software, what it saves and which stage uses it.
      Guards against: 13 mesh-test runs that no launcher asked for (found 21 December).

Run:  python -X utf8 scripts/tests/test_audit_controls.py           (add --quick to skip A4, A5 and A7)
"""
import csv, hashlib, json, math, os, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
QUICK = "--quick" in sys.argv
results = []


def check(code, name, ok, detail=""):
    results.append((code, name, bool(ok), detail))


def text(p):
    return (ROOT / p).read_text(encoding="utf-8")


# ---- A1 quoted numbers against raw files
def value_of(source, key):
    data = json.loads(text(source))
    for k in key.split("."): data = data[k]
    return data


for c in csv.DictReader(open(ROOT / "docs/claims.csv", encoding="utf-8")):
    v = value_of(c["source"], c["key"]) * float(c.get("scale") or 1)
    v = int(v) if c["format"] == "," else v
    want = format(v, c["format"])
    lines = [l for l in text(c["document"]).splitlines() if c["anchor"] in l]
    check("A1", f"{c['document']}: '{c['anchor']}' quotes {c['key']} = {want}", lines and any(want in l for l in lines),
          "anchor not found" if not lines else f"document line: {lines[0][:120]}")

# ---- A13 launchers and stage descriptions
r = subprocess.run([sys.executable, "-X", "utf8", "scripts/tests/test_launchers.py"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8"); check("A13", "the launchers start every planned run", r.returncode == 0, r.stdout[-300:])
steps_text = text("docs/12_Full_Procedure.md").split("# Every variable recorded")[0]
nums = [int(m) for m in re.findall(r"^(\d+)\. ", steps_text, re.M)]
check("A13", f"the procedure is one chronological list: steps 1 to {len(nums)} numbered without a gap", nums == list(range(1, len(nums) + 1)) and len(nums) > 50)
loose = [l for l in steps_text.splitlines()[1:] if l.strip() and not re.match(r"(#+ |\d+\. |\s+- )", l)]
check("A13", "every line of the procedure is a heading, a numbered step or a list item inside a step", not loose, (loose or [""])[0][:80])
one_step = re.split(r"^(?=\d+\. )", steps_text, flags=re.M)[1:]; IO_LINE = r"^   - \*\*Software:\*\* .+\.\n   - \*\*Input:\*\* .+\.\n   - \*\*Output:\*\* .+\.\n   - \*\*Optimizes:\*\* .+\.$"
bare = [s.split("\n")[0][:60] for s in one_step if len(re.findall(IO_LINE, s, re.M)) != 1]
check("A13", f"each of the {len(one_step)} steps states its software, input, output and what it optimizes", one_step and not bare, "; ".join(bare)[:200])
known = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True).stdout + "\n".join(f.read_text(encoding="utf-8", errors="replace") for d in ("scripts", "pc", "aws", "config") for f in (ROOT / d).rglob("*") if f.suffix in (".py", ".sh", ".cfg") and f.resolve() != Path(__file__).resolve())
named = {n.split("/")[-1] for l in re.findall(IO_LINE, steps_text, re.M) for n in re.findall(r"`([\w./\-]+\.(?:csv|json|step|stp|tec|txt|tgz|cfg|log|dat|vtk|py|sh))`", l)}
PATTERN = {"Baseline.csv": "{craft}.csv", "Oblique.csv": "{craft}.csv", "restart_flow.dat": "RESTART_FILENAME= restart_flow", **{f"shape_step{n}.csv": "/shape_step{n}.csv" for n in (1, 2, 3, 4)}}      # names a script or SU2 puts together from a pattern
lost = sorted(n for n in named if PATTERN.get(n, n) not in known)
check("A13", f"every one of the {len(named)} files named in those lines is in the project or written by a script", len(named) > 60 and not lost, ", ".join(lost)[:300])
steps_part = text("docs/12_Full_Procedure.md").split("# Full run matrix")[0]; boxes = [l for l in steps_part.splitlines() if l.lstrip().startswith("|")]
check("A13", "the procedure has no tables outside the run matrix (steps are numbered lists)", not boxes, boxes[0][:80] if boxes else "")
check("A13", "the procedure quotes no design-test result", not re.search(r"design test|rehears|\(measured ", text("docs/12_Full_Procedure.md").split("# Sources (APA 7)")[0], re.I))

# ---- A2 / A3 mesh-error method
check("A2", "Stages 1, 2B and 5 all use mesh_error.py", all("mesh_error" in text(f"scripts/{f}") for f in ("compare_onera.py", "mesh_check.py")) and "def gci" not in text("scripts/compare_onera.py"))
import mesh_error
LV = ["coarse", "between", "medium", "fine"]; runs = [json.loads(text(f"results_pc/runs/1_ONERA_M0.84_A+3.06_{l}/summary.json")) for l in LV]; cells = [json.loads(text(f"meshes/old_tests/ONERA_{l}.json"))["cells"] for l in LV]
saved = {r["check"]: r["value"] for r in csv.DictReader(open(ROOT / "results_pc/validation/onera_m6/summary.csv", encoding="utf-8"))}
for q in ("CL", "CD"):
    got = f"{100 * mesh_error.lines(q, [r[q] for r in runs], LV, cells, 'fine', 0.02)[0]:.2f}%"
    check("A3", f"ONERA {q} fine-mesh uncertainty recomputed from raw runs = {got}", saved.get(f"{q} fine-mesh uncertainty (95%)") == got, f"saved: {saved.get(f'{q} fine-mesh uncertainty (95%)')}")
r = subprocess.run([sys.executable, "-X", "utf8", "scripts/mesh_error.py"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8"); check("A3", "the mesh-error method gives known answers", r.returncode == 0, r.stdout[-200:])
r = subprocess.run([sys.executable, "-X", "utf8", "scripts/tests/test_swap_speed.py"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8"); check("A3", "a failed Stage 2B leads to the planned high-resolution swap", r.returncode == 0, r.stdout[-200:])
r = subprocess.run([sys.executable, "-X", "utf8", "scripts/tests/test_uncertainty_nist.py"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8"); check("A3", "the Stage 7 uncertainty matches a hand-worked answer (NIST method)", r.returncode == 0, r.stdout[-200:])

# ---- A4 memory measurement
if not QUICK:
    import run_case
    child = [sys.executable, "-c", "import time; b = bytearray(400_000_000); b[::4096] = b'x' * len(b[::4096]); time.sleep(0.5)"]
    p = subprocess.Popen(child)
    if os.name == "nt": p.wait()
    else: _, state, p.usage = os.wait4(p.pid, 0)
    gb = run_case.peak_memory_gb(p)
    check("A4", f"memory reading of a 0.40 GB test program = {gb:.2f} GB", 0.38 <= gb <= 0.60)

# ---- A5 F-8 pivot geometry
if not QUICK:
    import gmsh, shapes
    gmsh.initialize(); gmsh.option.setNumber("General.Terminal", 0); occ = gmsh.model.occ

    def after(sweep):
        pts = [(0, occ.addPoint(*xyz)) for xyz in ((0, 0, 0), (1, 0, 0), (0, 1, 0))]
        shapes.swing(pts, sweep, 7.894, 5.0); occ.synchronize()
        o, c, s = (gmsh.model.getValue(0, t, []) for _, t in pts)
        c = [a - b for a, b in zip(c, o)]; s = [a - b for a, b in zip(s, o)]
        n = [c[1] * s[2] - c[2] * s[1], c[2] * s[0] - c[0] * s[2], c[0] * s[1] - c[1] * s[0]]
        d = [n[2], 0.0, -n[0]]; d = d if d[0] > 0 else [-x for x in d]          # wing plane, cut along the flow
        return math.degrees(math.atan2(-d[2], d[0])), math.degrees(math.atan2(-s[2], s[1]))   # incidence, bank (right tip down +)
    i0, _ = after(0); i65, b65 = after(65); gmsh.finalize()
    check("A5", f"F-8 pivot: incidence {i0:+.3f} deg at 0 sweep, {i65:+.3f} deg and bank {b65:.2f} deg at 65 sweep (NASA: 0, 0, 10)",
          abs(i0) < 0.05 and abs(i65) < 0.05 and abs(b65 - 10) < 0.1)

# ---- A6 verified inputs unchanged
VERIFIED = {k: v["sha256"] for k, v in json.loads(text("scripts/tests/verified_inputs.json")).items() if not k.startswith("_")}
for f, want in VERIFIED.items():
    got = hashlib.sha256((ROOT / f).read_bytes()).hexdigest()
    check("A6", f"{f} unchanged since it was checked by hand", got == want, f"now {got[:12]}, checked {str(want)[:12]}")

# ---- A7 tunnel points reproducible
if not QUICK:
    before = (ROOT / "validation/f8_owra/wind_tunnel_points.csv").read_bytes()
    r = subprocess.run([sys.executable, "scripts/f8_wind_tunnel_data.py"], cwd=ROOT, capture_output=True, text=True)
    after_ = (ROOT / "validation/f8_owra/wind_tunnel_points.csv").read_bytes()
    if after_ != before: (ROOT / "validation/f8_owra/wind_tunnel_points.csv").write_bytes(before)   # leave the checked file in place
    check("A7", "wind-tunnel points re-extracted from the NASA PDF give the same file", r.returncode == 0 and after_.replace(b"\r", b"") == before.replace(b"\r", b""), r.stderr[-200:])

# ---- A8 run counts
proc = text("docs/12_Full_Procedure.md")
plan = list(csv.DictReader(open(ROOT / "runs/planned/experiment_matrix.csv", encoding="utf-8")))
def group(stage): return "3" if re.fullmatch(r"3(A\d|T|P)?", stage) else stage
counts = {}
for r in plan: counts[group(r["first_needed"])] = counts.get(group(r["first_needed"]), 0) + 1
stated = {re.findall(r"^## Stage (\w+):", proc[:m.start()], re.M)[-1] for m in re.finditer(r"This stage has \d+ runs \(\d+ PC, \d+ AWS\)", proc)}
for st in counts:
    check("A8", f"Stage {st} states its run count (runs, PC, AWS)", st in stated)
pcs = [r for r in plan if r["computer"] == "PC"]; copies = sum(bool(r["copy"]) for r in pcs)
split_ = re.search(r"Of the (\d+), (\d+) are PC runs \((\d+) of them copies of earlier runs, so (\d+) fly\) and (\d+) are AWS runs", proc)
want = (len(plan), len(pcs), copies, len(pcs) - copies, len(plan) - len(pcs))
check("A8", f"overview split {split_ and split_.groups()} = run list {want}", split_ and tuple(map(int, split_.groups())) == want)
total = re.search(r"\*\*(\d+)\*\* \((\d+) Euler, (\d+) RANS\)", proc)
eu = sum(r["solver"] == "Euler" for r in plan)
check("A8", f"total {total and total.group(1)} = {len(plan)} runs, Euler {total and total.group(2)} = {eu}", total and int(total.group(1)) == len(plan) and int(total.group(2)) == eu and int(total.group(3)) == len(plan) - eu)

before = proc; subprocess.run([sys.executable, "scripts/matrix_tables.py"], cwd=ROOT, capture_output=True); after = (ROOT / "docs/12_Full_Procedure.md").read_text(encoding="utf-8")
if after != before: (ROOT / "docs/12_Full_Procedure.md").write_text(before, encoding="utf-8", newline="\n")
check("A8", "the run matrices in the procedure are exactly the run list", after == before, "run scripts/matrix_tables.py")
for m in re.finditer(r"This stage has (\d+) runs \((\d+) PC, (\d+) AWS\)", proc):
    st = re.findall(r"^## Stage (\w+):", proc[:m.start()], re.M)[-1]; mine = [r["computer"] for r in plan if group(r["first_needed"]) == st]
    check("A8", f"Stage {st} text says {m[1]} runs, {m[2]} PC and {m[3]} AWS", (int(m[1]), int(m[2]), int(m[3])) == (len(mine), mine.count("PC"), mine.count("AWS")), f"run list: {len(mine)}, {mine.count('PC')}, {mine.count('AWS')}")

# ---- A13 every high-resolution run on the C608 has low-resolution runs to be compared with, at 3 or more angles on both sides of it
same = lambda r: tuple(r[k] for k in ("aircraft", "mach", "sweep_deg", "aspect_ratio", "pivot_pct", "wing"))
for r in plan:
    if r["solver"] != "RANS" or r["aircraft"] not in ("Baseline", "Oblique"): continue
    low = {float(q["alpha_deg"]) for q in plan if q["solver"] == "Euler" and q["mesh"] == "medium" and not float(q["beta_deg"] or 0) and not q["note"].startswith("repeat") and same(q) == same(r)}
    check("A13", f"{r['run_id']} has low-resolution partners at {sorted(low)}", len(low) >= 3 and min(low) < float(r["alpha_deg"]) <= max(low))
for f in ("pc/run_stage.sh", "aws/run_stage.sh"):
    check("A13", f"{f}: every stage in it exists in the procedure", all(f"## Stage {st}:" in proc or st[:1] == "3" and len(st) > 1 and f"`{st}`" in proc for st in re.findall(r"^  (?:(\w+)\))", text(f), re.M) if st))

# ---- A9 scripts exist
tracked = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True).stdout.split()
for s in sorted(set(re.findall(r"`([a-z_0-9]+\.(?:py|sh))`", proc))):
    check("A9", f"script {s} exists", any(t.endswith("/" + s) or t == s for t in tracked))

# ---- A10 citations
body, refs = proc.split("# Sources (APA 7)")
entries = [e.strip() for e in refs.split("\n\n") if re.match(r"\s*[A-Z]", e.strip())]
def year(e): m = re.search(r"\((n\.d\.|\d{4})", e); return m and m.group(1)
for e in entries:
    author = e.split(" (")[0]; y = year(e); key = author.split(",")[0].rstrip(".")
    cited = re.search(re.escape(key) + r"[^()\n]{0,40}\(" + re.escape(y), body) or re.search(re.escape(key) + r"[^()\n]{0,40}\(\d{4}, " + re.escape(y), body)
    cited = cited or re.search(r"\([^()]*" + re.escape(key) + r"[^();\n]{0,40}, " + re.escape(y), body)          # parenthetical form: (Name et al., year)
    check("A10", f"reference '{key} ({y})' is cited in the text", cited)
for name, ys in re.findall(r"([A-Z][\w\-]+)(?: et al\.| & [A-Z][\w\-]+)? \(((?:n\.d\.(?:-[ab])?|\d{4})(?:, \d{4})?)\)", body):
    for y in ys.split(", "):
        y = "n.d." if y.startswith("n.d") else y
        ok = any((e.startswith(name) or name in e.split(" (")[0]) and year(e) == y for e in entries)
        if name in {"Stage", "Mach", "Table", "Figure", "Section", "Step"}: continue
        check("A10", f"citation '{name} ({y})' has a reference", ok)

for group_ in re.findall(r"\(([^()]*\b(?:\d{4}|n\.d\.)[^()]*)\)", body):        # every parenthetical citation (Name, year; Name, year) has a reference
    for c in group_.split("; "):
        m = re.match(r"(?:[^:]*: )?(?:as stated by |also |found [^()]* by )?([A-Z][\w\-]+)[^,]*?, (\d{4}|n\.d\.)", c.strip())
        if not m or m[1] in {"Stage", "Mach", "Table", "Figure", "Section", "Step", "MIL", "Level"}: continue
        check("A10", f"citation '({m[1]}, {m[2]})' has a reference", any((e.startswith(m[1]) or m[1] in e.split(" (")[0]) and year(e) == m[2] for e in entries))

# ---- A11 decision codes
d16 = text("docs/16_Your_Decisions.md").split("## Already decided by you")[0]
open16 = set(re.findall(r"^\| (D\d+) \|", d16, re.M)); in12 = set(re.findall(r"\((D\d+)\)", body))
check("A11", f"codes highlighted in the procedure {sorted(in12, key=lambda x: int(x[1:]))} are open in document 16", in12 <= open16, f"missing in 16: {sorted(in12 - open16)}")
check("A11", "every open code in document 16 is used in the procedure", open16 <= in12, f"not used: {sorted(open16 - in12)}")

# ---- A12 mesh counts
for f in sorted((ROOT / "meshes").rglob("*.json")):
    m = json.loads(f.read_text())
    if m.get("target_cells"): check("A12", f"{f.name}: report gives the real count ({m['cells']:,}) and its gap from the target ({m.get('off_target_pct')}%)", "off_target_pct" in m)
check("A12", "the procedure's mesh table says its counts are targets", all(f"Target: {k}" in proc for k in ("coarse", "between", "medium", "fine", "extra-fine")))

# ---- report
check("M1", "edge cells never set the cell size across a skin panel (mistake found on 23 December), and the procedure says so", '"Mesh.MeshSizeExtendFromBoundary": -3 if curved else 0' in text("scripts/make_mesh.py") and "MeshSizeExtendFromBoundary`: −3" in text("docs/12_Full_Procedure.md"))
check("M2", "the memory rule uses the same number in the script and the procedure", '(1.2 if r["aircraft"] in ("Baseline", "Oblique") else 2.4) * m["cells"]' in text("scripts/run_case.py") and "without: 1.2 GB on the C608, 2.4 GB on the wind-tunnel wings" in text("docs/12_Full_Procedure.md"))
bad = [r for r in results if not r[2]]
for code, name, ok, detail in results:
    print(f"{'PASS' if ok else 'FAIL'}  {code:4s} {name}" + ("" if ok or not detail else f"   [{detail}]"))
print(f"\nAUDIT CONTROLS: {'PASS' if not bad else 'FAIL'} ({len(results) - len(bad)} of {len(results)} checks passed)")
sys.exit(1 if bad else 0)
