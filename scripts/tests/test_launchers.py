"""Do the two stage launchers really start every planned flow run?   python -X utf8 scripts/tests/test_launchers.py

Runs the real pc/run_stage.sh and aws/run_stage.sh in a temporary copy, with stand-ins for python and docker that only write down
what they were asked to do. No flow run starts. Then it applies run_case.py's own selection rule to those requests.
Guards against: a new mesh level in the run list that no launcher asks for (found 21 December: 13 runs would have been skipped).
Also checks that the gate blocks Stages 6 and 7 until Stages 4, 5 and 6 have passed."""
import csv, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "scripts")); bad = 0
rows = list(csv.DictReader(open(ROOT / "runs/planned/experiment_matrix.csv", encoding="utf-8"))); picked = {}


def say(ok, text):
    global bad; bad += not ok; print("PASS" if ok else "FAIL", text)


with tempfile.TemporaryDirectory() as t:
    t = Path(t); fake = t / "fake"; fake.mkdir(); log = t / "asked.txt"
    for d in ("pc", "aws"): shutil.copytree(ROOT / d, t / d)
    (t / "config").mkdir(); (t / "config/winning_wing.json").write_text("{}")
    for name in ("python", "docker"):
        (fake / name).write_text(f'#!/bin/sh\necho "{name} $*" >> "$ASKED"\n', newline="\n"); (fake / name).chmod(0o755)
    env = dict(os.environ, PATH=f"{fake}{os.pathsep}{os.environ['PATH']}", ASKED=log.as_posix())
    for computer, script, stages in (("PC", "pc/run_stage.sh", ("1", "2", "2B", "3", "4", "5")), ("AWS", "aws/run_stage.sh", ("1", "2", "2B", "5"))):
        for stage in stages:
            log.write_text(""); p = subprocess.run(["sh", script, stage], cwd=t, env=env, capture_output=True, text=True)
            say(p.returncode == 0, f"{script} {stage} runs to its end {p.stderr.strip()[-150:]}")
            for line in log.read_text().splitlines():
                if "run_case.py" not in line: continue
                get = lambda k: (re.search(rf"--{k} (\S+)", line) or [None, None])[1]; s, c, m = get("stage"), get("computer"), get("mesh-level")
                for r in rows:
                    if s in (r["first_needed"], r["stage"]) and c in (None, r["computer"]) and m in (None, r["mesh"]): picked.setdefault(r["run_id"], set()).add(computer)
lost = [r["run_id"] for r in rows if r["computer"] not in picked.get(r["run_id"], ())]
wrong = [r["run_id"] for r in rows if picked.get(r["run_id"], set()) - {r["computer"]}]
say(not lost, f"every one of the {len(rows)} planned runs is started by its own computer {lost[:5]}"); say(not wrong, f"no run is started by the wrong computer {wrong[:5]}")
import gate
with tempfile.TemporaryDirectory() as t:
    gate.R = Path(t); six, seven = (" ".join(gate.problems(s)) for s in ("6", "7"))
    say(all(w in six for w in ("Stage 4, repeat", "Stage 5, chosen wing", "Stage 5, high")) and "Stage 6" not in six, "Stage 6 waits for Stages 4 and 5"); say("Stage 6, fuel" in seven, "Stage 7 waits for the check of Stage 6")
print("LAUNCHERS:", "FAIL" if bad else "PASS"); sys.exit(bool(bad))
