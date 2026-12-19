"""Writes docs/14_Change_Log.md from two sources: GitHub's own history (exact times) and docs/change_notes.csv (what and why, errors included).
Run it before every commit. A commit cannot list itself, so the newest one appears after the next run."""
import csv, subprocess
from datetime import datetime
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; REPO = "https://github.com/markcwbox-creator/School-Project/commit/"
raw = subprocess.run(["git", "log", "--format=@%H|%ad|%s", "--date=format:%Y-%m-%d %H:%M:%S", "--shortstat"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8").stdout; commits = []
for l in raw.splitlines():
    if l.startswith("@"): commits.append(l[1:].split("|", 2) + [""])
    elif l.strip(): commits[-1][3] = l.strip().replace(" changed", "").replace("(+)", "").replace("(-)", "")
notes = list(csv.DictReader(open(ROOT / "docs/change_notes.csv", encoding="utf-8"))); cell = lambda t: t.replace("|", "/")
late = [n["time"] for n in notes if n["time"] > f"{datetime.now():%Y-%m-%d %H:%M}"]; assert not late, f"times in the future: {late}"
out = ["# Change log", "", "Times are US Eastern. The project owner makes the decisions. Claude, an AI assistant, writes the scripts and documents.", "",
       "**How to audit a change:** click a commit in the second table. GitHub shows every line before and after. To see the whole project as it was at that moment, click *Browse files* on that page.", "",
       "## What changed and why", "", "Entries before 18 December 17:20 were written down afterwards, from the commit history and test records. Where no separate time was kept, they carry the time of the commit that contains them.", "",
       "| Time | Kind | What | Why | Results affected |", "|---|---|---|---|---|"] + [f"| {n['time']} | {n['kind']} | {cell(n['what'])} | {cell(n['why'])} | {cell(n['results affected'])} |" for n in reversed(notes)]
out += ["", "## Every saved version on GitHub", "", "| Time | Commit | Message | Size of change |", "|---|---|---|---|"] + [f"| {t} | [{h[:7]}]({REPO}{h}) | {cell(m)} | {z} |" for h, t, m, z in commits]
(ROOT / "docs/14_Change_Log.md").write_text("\n".join(out) + "\n", encoding="utf-8"); print(len(notes), "notes,", len(commits), "commits")
