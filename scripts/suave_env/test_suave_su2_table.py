"""Test: does UNMODIFIED official SUAVE 2.5.2 read an SU2 lift/drag table?

Runs ONLY in the quarantined Python 3.7.9 environment (rule S4):
    tools\\python37_suave\\python.exe -I scripts\\suave_env\\test_suave_su2_table.py

What it does
  1. Writes a plain-text table (AoA [rad], Mach, CL, CD) from a known synthetic
     aerodynamic model, in the exact format SUAVE's training_file expects.
  2. Loads it through SUAVE's own SU2_inviscid_Super analysis (training_file
     option) - no SUAVE file is edited.
  3. Checks: (a) SUAVE starts and builds its surrogate with scikit-learn 0.19.2,
     (b) CL at the table points is reproduced, (c) what SUAVE returns for drag,
     (d) whether SUAVE returns values outside the table's angle band.
Results are written to results/suave_env/test_report.txt.
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SUAVE_DIR = ROOT / "tools" / "suave-2.5.2" / "SUAVE-2.5.2" / "trunk"
OUT = ROOT / "results" / "suave_env"
OUT.mkdir(parents=True, exist_ok=True)
os.environ["MPLBACKEND"] = "Agg"          # SUAVE calls plt.show(); make it non-blocking
sys.path.insert(0, str(SUAVE_DIR))
os.chdir(str(OUT))                         # SUAVE writes <tag>_data.txt to the working folder

import numpy as np
import sklearn
import SUAVE
from SUAVE.Core import Data, Units
from SUAVE.Analyses.Aerodynamics.SU2_inviscid_Super import SU2_inviscid_Super

lines = []
def log(s=""):
    print(s); lines.append(s)

# 1. synthetic "SU2" table (same truth model as scripts/tests/test_aoa_and_reachability.py)
def cl_true(a_deg, m):  return 0.02 + 0.07 * a_deg + 0.0008 * a_deg ** 2 - 0.01 * (m - 1.0)
def cd_true(cl, m):     return 0.015 + 0.002 * cl + 0.25 * cl ** 2 + 0.004 * max(m - 1.0, 0.0)

aoa_deg = [0.0, 3.0, 6.0]
machs = [0.8, 0.95, 1.2, 1.4]
rows = []
for m in machs:
    for a in aoa_deg:
        cl = cl_true(a, m)
        rows.append([a * Units.deg, m, cl, cd_true(cl, m)])
table = OUT / "synthetic_su2_table.txt"
np.savetxt(str(table), np.array(rows), fmt="%.10f", header="AoA_rad Mach CL CD")

log("SUAVE environment test")
log("  python        %s" % sys.version.split()[0])
log("  scikit-learn  %s" % sklearn.__version__)
log("  SUAVE source  %s" % SUAVE_DIR)

# 2. load through SUAVE's own analysis
inv = SU2_inviscid_Super()
inv.geometry.tag = "synthetic"
inv.training_file = str(table)
inv.initialize()
log("  [PASS] SUAVE read the plain-text table and built its surrogate")

# 3. evaluate at table points, between points, and outside the band
def evaluate(a_deg, m):
    st = Data()
    st.conditions = Data()
    st.conditions.freestream = Data()
    st.conditions.aerodynamics = Data()
    st.conditions.aerodynamics.lift_breakdown = Data()
    st.conditions.aerodynamics.lift_breakdown.inviscid_wings_lift = Data()
    st.conditions.freestream.mach_number = np.array([[m]])
    st.conditions.aerodynamics.angle_of_attack = np.array([[a_deg * Units.deg]])
    cl, cd = inv.evaluate(st, None, None)
    return float(cl[0, 0]), float(cd[0, 0])

ok = True
log("")
log("  Check (b): CL at table points (SUAVE vs table)")
for m in [0.8, 1.4]:
    for a in aoa_deg:
        cl_s, _ = evaluate(a, m)
        err = abs(cl_s - cl_true(a, m))
        flag = "PASS" if err < 1e-3 else "FAIL"
        ok &= err < 1e-3
        log("    M=%.2f a=%4.1f  SUAVE CL=%.5f  table CL=%.5f  |err|=%.1e  [%s]" % (m, a, cl_s, cl_true(a, m), err, flag))

log("")
log("  Check (c): drag returned by SUAVE's SU2 analysis")
_, cd_s = evaluate(3.0, 1.4)
log("    M=1.40 a=3.0  SUAVE inviscid CD = %.6f   table CD = %.6f" % (cd_s, cd_true(cl_true(3.0, 1.4), 1.4)))
if cd_s == 0.0:
    log("    FINDING: SUAVE 2.5.2 returns inviscid drag = 0 (the code comments this as a")
    log("    'placeholder for possible future implementation'). SU2 drag in the table is NOT used;")
    log("    SU2_Euler_Super builds drag from SUAVE's own empirical methods instead.")

log("")
log("  Check (d): angle outside the table band (table covers 0-6 deg)")
for a in [-4.0, 10.0]:
    cl_s, _ = evaluate(a, 1.4)
    log("    M=1.40 a=%5.1f  SUAVE CL=%.5f  (true model %.5f) -> SUAVE returns a value; band check needed" % (a, cl_s, cl_true(a, 1.4)))

log("")
log("RESULT: %s" % ("PASS - unmodified SUAVE 2.5.2 runs and reads SU2 lift from a plain-text table" if ok else "FAIL"))
(OUT / "test_report.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
sys.exit(0 if ok else 1)
