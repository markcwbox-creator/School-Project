"""Automatic check of docs/08_Security_and_Liability_Rules.md.

Fails (exit code 1) if:
  S1  any project .py file calls a function that can execute code hidden in a file
      (pickle/joblib/torch/dill/shelve loaders, numpy allow_pickle=True, unsafe yaml,
      eval/exec), or
  S2  a downloaded file is missing from docs/downloads_log.csv, a logged file is
      missing, or a file's SHA-256 no longer matches the logged value.

Run:  python -X utf8 scripts/tests/test_security_rules.py
"""
import csv
import hashlib
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
THIS = Path(__file__).resolve()
SKIP_DIRS = {"tools", ".venv", "venv", ".git", "__pycache__", "python37_suave"}

# (pattern, reason)
FORBIDDEN = [
    (r"\bpickle\s*\.\s*loads?\s*\(", "pickle.load / pickle.loads"),
    (r"\bcPickle\b", "cPickle"),
    (r"\bjoblib\s*\.\s*load\s*\(", "joblib.load (CVE-2020-13092)"),
    (r"allow_pickle\s*=\s*True", "numpy allow_pickle=True"),
    (r"\bread_pickle\s*\(", "pandas.read_pickle"),
    (r"\btorch\s*\.\s*load\s*\(", "torch.load"),
    (r"\b(dill|cloudpickle)\s*\.\s*loads?\s*\(", "dill/cloudpickle load"),
    (r"\bshelve\s*\.\s*open\s*\(", "shelve.open"),
    (r"\byaml\s*\.\s*(load|load_all|unsafe_load)\s*\((?![^)]*SafeLoader)", "yaml.load without SafeLoader"),
    (r"(?<![\w.])(eval|exec)\s*\(", "eval/exec"),
]

DOWNLOAD_DIRS = [ROOT / "docs" / "papers", ROOT / "data" / "downloads"]
LOG = ROOT / "docs" / "downloads_log.csv"


def project_py_files():
    for p in ROOT.rglob("*.py"):
        if p.resolve() == THIS:
            continue
        if any(part in SKIP_DIRS for part in p.relative_to(ROOT).parts):
            continue
        yield p


def check_s1():
    problems = []
    for p in project_py_files():
        for n, line in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            code = line.split("#", 1)[0]
            for pat, why in FORBIDDEN:
                if re.search(pat, code):
                    problems.append(f"S1 {p.relative_to(ROOT)}:{n}: {why}: {line.strip()}")
    return problems


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def check_s2():
    problems = []
    logged = {}
    if not LOG.exists():
        return [f"S2 missing log file {LOG.relative_to(ROOT)}"]
    with open(LOG, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            logged[row["local_path"].replace("\\", "/")] = row
    on_disk = set()
    for d in DOWNLOAD_DIRS:
        if d.exists():
            for p in d.rglob("*"):
                if p.is_file() and p.name.lower() not in {"readme.md", ".gitkeep"}:
                    on_disk.add(p.relative_to(ROOT).as_posix())
    for rel in sorted(on_disk - logged.keys()):
        problems.append(f"S2 not in downloads_log.csv: {rel}")
    for rel, row in logged.items():
        p = ROOT / rel
        if not p.exists():
            if rel.startswith("tools/"):   # local-only installers, not in git; checked where present
                continue
            if "not uploaded" in row["licence_or_status"].lower():   # read for the study, but its licence does not let us put it on GitHub, so another computer does not have it
                print(f"NOTE S2 not on this computer, because it may not be republished: {rel}")
                continue
            problems.append(f"S2 logged file missing: {rel}")
            continue
        if not row.get("source_url", "").startswith("https://"):
            problems.append(f"S2 no https source URL logged: {rel}")
        if sha256(p) != row["sha256"].strip().lower():
            problems.append(f"S2 SHA-256 mismatch (file changed since download): {rel}")
    return problems


def main():
    problems = check_s1() + check_s2()
    n_py = sum(1 for _ in project_py_files())
    if problems:
        print("SECURITY RULES: FAIL")
        for p in problems:
            print("  " + p)
        return 1
    print(f"SECURITY RULES: PASS ({n_py} project .py files scanned; downloads log verified)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
