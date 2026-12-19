"""Downloads the data files that are too large for GitHub, from the official addresses in docs/downloads_log.csv, and checks every fingerprint.
Usage: python scripts/get_files.py PATH_START [PATH_START ...]     (only files whose path in the log starts like this)"""
import csv, hashlib, sys, urllib.request
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; OFFICIAL = ("https://lbpw-ftp.larc.nasa.gov/", "https://raw.githubusercontent.com/su2code/", "https://raw.githubusercontent.com/leadsgroup/")
rows = [r for r in csv.DictReader(open(ROOT / "docs/downloads_log.csv", encoding="utf-8")) if r["local_path"].startswith(tuple(sys.argv[1:]))]; assert rows, "nothing in the log matches"
for r in rows:
    f = ROOT / r["local_path"]
    if not f.exists():
        assert r["source_url"].startswith(OFFICIAL), f"not an official address: {r['source_url']}"; f.parent.mkdir(parents=True, exist_ok=True); part = f.with_name(f.name + ".part")
        with urllib.request.urlopen(r["source_url"], timeout=300) as web, open(part, "wb") as fh:
            for block in iter(lambda: web.read(1 << 20), b""): fh.write(block)
        part.replace(f)
    ok = hashlib.sha256(f.read_bytes()).hexdigest() == r["sha256"]; print("fingerprint matches" if ok else "WRONG FINGERPRINT", r["local_path"])
    if not ok: sys.exit(1)
