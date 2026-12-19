"""Stage 0: runs SU2's official ONERA M6 example with its own mesh and its own settings file, unchanged.   Usage: python scripts/su2_example.py [threads]"""
import csv, json, os, platform, shutil, subprocess, sys
from pathlib import Path
from run_case import ROOT, SU2
src = ROOT / "validation/onera_m6/su2_tutorial_euler"; out = ROOT / "results/benchmark/onera_m6_tutorial"; out.mkdir(parents=True, exist_ok=True)
shutil.copy(src / "inv_ONERAM6.cfg", out); shutil.copy(src / "mesh_ONERAM6_inv_ffd.su2", out)
with open(out / "run.log", "w") as log: code = subprocess.run([str(SU2), "-t", sys.argv[1] if len(sys.argv) > 1 else "8", "inv_ONERAM6.cfg"], cwd=out, stdout=log, stderr=subprocess.STDOUT).returncode
(out / "mesh_ONERAM6_inv_ffd.su2").unlink(); rows = list(csv.reader(open(out / "history.csv"))); names = [n.strip().strip('"') for n in rows[0]]; first, last = ({n: float(v) for n, v in zip(names, r)} for r in (rows[1], rows[-1]))
fall = first["rms[Rho]"] - last["rms[Rho]"]; ok = code == 0 and fall >= 6; print(json.dumps(dict(computer=platform.system(), steps=len(rows) - 1, density_error_fell_by_orders=round(fall, 2), limit=6, CL=last.get("CL"), CD=last.get("CD"), result="PASS" if ok else "FAIL"), indent=2)); sys.exit(0 if ok else 1)
