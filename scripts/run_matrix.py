"""
run_matrix.py - builds the full run list for every fidelity tier from config/study.json
and writes one CSV per tier to runs/planned/. Prints run counts and a compute estimate.

FEEDS FROM: config/study.json
FEEDS INTO: runs/planned/*.csv  -> batch scripts (run_vspaero.py, run_su2.py - to be written once
            the open questions are answered) read these files row by row.

Each row gets a unique case_id, e.g.  OW_AR09.5_P50_S45_M1.40_A2.5
   OW = oblique wing, BL = baseline C608, AR = aspect ratio, P = pivot (% root chord),
   S = sweep (deg), M = Mach, A = angle of attack (deg)

Usage:  python scripts/run_matrix.py
"""
import csv
import itertools
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
S = json.loads((ROOT / "config" / "study.json").read_text())

ARS = S["oblique_wing"]["aspect_ratios"]["value"]
PIVOTS = S["oblique_wing"]["pivot_positions_frac_root_chord"]["value"]
SWEEPS = S["oblique_wing"]["sweep_angles_deg"]["value"]
CONDS = S["flight_conditions"]
A_VSP = S["angles_of_attack_deg"]["vspaero"]["value"]
A_SU2 = S["angles_of_attack_deg"]["su2_placeholder_for_run_matrix"]["value"]
TRANSONIC = (0.95, 1.05, 1.1)   # linear VSPAERO theory is not valid here -> SU2 only

# ---- PROPOSED promotion sizes (see docs/01_Procedure.md section 5.6) ----
N_CANDIDATES_T2A = 4        # configs promoted from VSPAERO to SU2 screening
N_AR_NEIGHBOURS = 2         # neighbouring ARs run around the chosen AR in the main SU2 dataset
N_BEST_SWEEPS_NEIGHBOUR = 2 # sweeps per Mach for the neighbour-AR runs

# ---- PROPOSED cost per run (replace with timed pilot runs, step B5/E4) ----
HOURS = {"vspaero": 0.05, "euler_L2": 1.0, "euler_L3": 3.0, "rans_L2": 8.0, "rans_L3": 20.0}


def cid(kind, ar=None, piv=None, sw=None, m=None, a=None):
    parts = [kind]
    if ar is not None: parts.append(f"AR{ar:04.1f}")
    if piv is not None: parts.append(f"P{int(round(piv * 100)):02d}")
    if sw is not None: parts.append(f"S{sw:02d}")
    if m is not None: parts.append(f"M{m:.2f}")
    if a is not None: parts.append(f"A{a:+.1f}")
    return "_".join(parts)


def write(name, rows):
    out = ROOT / "runs" / "planned"
    out.mkdir(parents=True, exist_ok=True)
    if rows:
        with open(out / f"{name}.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader(); w.writerows(rows)
    return len(rows)


def main():
    counts = {}
    # ---------------- Tier 1: VSPAERO screening ----------------
    vsp_conds = [c for c in CONDS if c["mach"] not in TRANSONIC]
    t1 = []
    for ar, piv, sw in itertools.product(ARS, PIVOTS, SWEEPS):
        for c in vsp_conds:
            for a in A_VSP:
                t1.append(dict(tier="T1", solver="vspaero", case_id=cid("OW", ar, piv, sw, c["mach"], a),
                               ar=ar, pivot=piv, sweep=sw, mach=c["mach"], alt_m=c["alt_m"], alpha=a, mesh="VLM-M"))
    for c in vsp_conds:
        for a in A_VSP:
            t1.append(dict(tier="T1", solver="vspaero", case_id=cid("BL", m=c["mach"], a=a), ar="", pivot="",
                           sweep="", mach=c["mach"], alt_m=c["alt_m"], alpha=a, mesh="VLM-M"))
    counts["T1 VSPAERO flow conditions"] = write("T1_vspaero", t1)
    # one VSPAERO execution handles all Machs and alphas for one geometry
    counts["T1 VSPAERO executions (one per geometry)"] = len(ARS) * len(PIVOTS) * len(SWEEPS) + 1
    counts["T1 VSPAERO panel-convergence (3 levels x 2 aircraft)"] = 6

    # ---------------- Validation (gates G1, G2) ----------------
    counts["G1 ONERA M6 Euler (3 Gmsh levels + SU2 tutorial mesh)"] = 4
    counts["G1 ONERA M6 RANS (3 levels)"] = 3
    counts["G2 oblique wing-body Euler (OPEN: depends on data in TM X-62,256)"] = 3 * 3 * 4 + 2

    # ---------------- Tier 2: SU2 Euler, medium mesh ----------------
    n2a = N_CANDIDATES_T2A * 2 * 3 * len(A_SU2)   # 2 Machs (0.9, 1.4) x 3 sweeps around VSPAERO optimum
    counts["T2a SU2 Euler candidate screening"] = n2a
    t2b = []
    for sw, c, a in itertools.product(SWEEPS, CONDS, A_SU2):
        t2b.append(dict(tier="T2b", solver="su2_euler", case_id=cid("OW", None, None, sw, c["mach"], a),
                        ar="CHOSEN", pivot="CHOSEN", sweep=sw, mach=c["mach"], alt_m=c["alt_m"], alpha=a, mesh="L2"))
    for c, a in itertools.product(CONDS, A_SU2):
        t2b.append(dict(tier="T2b", solver="su2_euler", case_id=cid("BL", m=c["mach"], a=a), ar="", pivot="",
                        sweep="", mach=c["mach"], alt_m=c["alt_m"], alpha=a, mesh="L2"))
    counts["T2b SU2 Euler main dataset (chosen config + baseline)"] = write("T2b_su2_euler", t2b)
    counts["T2c SU2 Euler neighbour-AR sensitivity"] = N_AR_NEIGHBOURS * len(CONDS) * N_BEST_SWEEPS_NEIGHBOUR * len(A_SU2)
    counts["G3 C608 mesh convergence, Euler L1/L3 extra runs (2 aircraft)"] = 4

    # ---------------- Tier 3: SU2 RANS spot checks ----------------
    counts["T3 RANS C608: mesh study 3 + 2 extra alpha + 5 spot + 2 baseline"] = 12

    total_su2_euler = (4 + counts["G2 oblique wing-body Euler (OPEN: depends on data in TM X-62,256)"] + n2a
                       + counts["T2b SU2 Euler main dataset (chosen config + baseline)"]
                       + counts["T2c SU2 Euler neighbour-AR sensitivity"] + 4)
    for k, v in counts.items():
        print(f"{v:8d}  {k}")
    print("-" * 70)
    print(f"{total_su2_euler:8d}  SU2 Euler runs in total")
    print(f"{3 + 12:8d}  SU2 RANS runs in total")
    est_vsp = counts["T1 VSPAERO executions (one per geometry)"] * HOURS["vspaero"] * len(vsp_conds)
    est_eul = (total_su2_euler - 2) * HOURS["euler_L2"] + 2 * HOURS["euler_L3"]
    print(f"\nRough compute (PROPOSED per-run hours, replace with pilot timings):")
    print(f"  VSPAERO  ~{est_vsp:6.0f} h on PC")
    print(f"  Euler    ~{est_eul:6.0f} h on 8 cores (PC + Kaggle)")
    print(f"  RANS     ~{10 * HOURS['rans_L2'] + 5 * HOURS['rans_L3']:6.0f} h on a large AWS instance")


if __name__ == "__main__":
    main()
