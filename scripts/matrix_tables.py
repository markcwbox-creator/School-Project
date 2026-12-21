"""Writes the run matrices into docs/12_Full_Procedure.md from runs/planned/experiment_matrix.csv, so the document always agrees with the run list.
It replaces everything between the headings "Full run matrix" and "Sources (APA 7)".   Usage: python scripts/matrix_tables.py"""
import csv, json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent; DOC = ROOT / "docs/12_Full_Procedure.md"
ALT = json.loads((ROOT / "config/reference_values.json").read_text(encoding="utf-8"))["_altitude_m"]
rows = list(csv.DictReader(open(ROOT / "runs/planned/experiment_matrix.csv", encoding="utf-8")))
MESH = {"tutorial": "SU2's own", "coarse": "Coarse", "between": "Between", "medium": "Medium", "fine": "Fine", "extrafine": "Extra-fine", "rans": "Boundary layer", "rans_coarse": "Boundary layer, coarse skin", "rans_between": "Boundary layer, between skin", "rans_fine": "Boundary layer, fine skin"}
SHAPE = {"T.OW.W.0": "Starting wing", "T.SC.W.0": "Airfoil SC(2)", "BEST:outline=E": "Ellipse", "BEST:twist=0": "No twist", "BEST:twist=F": "Twist −2° to +1°",
         "BEST:mount=2": "Mounted at 2°", "BEST:mount=4": "Mounted at 4°", "BEST": "Shaped wing", "": "–"}
STEP = {"3A1": "3 (5a)", "3A2": "3 (5b)", "3A3": "3 (5c)", "3A4": "3 (5d)", "3P": "3 (6)", "3": "3 (7)", "3T": "3 (8)"}
CRAFT = {"ONERA": "ONERA M6 wing", "F8": "F-8 model", "Baseline": "Original C608", "Oblique": "Oblique C608"}
num = lambda v: f"{float(v):g}"
angle = lambda v: ("+" if float(v) > 0 else "−" if float(v) < 0 else "") + num(abs(float(v)))


def altitude(r):
    if r["aircraft"] in ("ONERA", "F8"): return "Wind tunnel"
    h = ALT[f"{float(r['mach']):.2f}"]; return f"{h:,}"


def table(pick):
    """One line for each condition. Returns the table and the number of runs that are really flown."""
    groups, total = {}, 0
    for r in pick:
        same = [r[k] for k in ("first_needed", "stage", "aircraft", "solver", "mesh", "mach", "sweep_deg", "beta_deg", "wing", "pivot_pct", "copy")] + [r["note"].startswith("repeat"), "" if r["stage"] in ("3", "3T") else r["aspect_ratio"]]
        groups.setdefault(tuple(same), []).append(r)
    out = ["| Run in stage | Computer | Aircraft | Resolution | Mesh | Mach | Altitude (m) | Sweep (°) | Angles of attack (°) | Sideslip (°) | Wing shape | Aspect ratio | Pivot (%) | Runs |", "|" + "---|" * 14]
    for g in groups.values():
        r, n = g[0], len(g); total += 0 if r["copy"] else n; own = r["aircraft"] == "Oblique"; win = r["aspect_ratio"] == "WIN"; craft = r["aircraft"]
        stage = STEP[r["stage"]] if r["stage"] in STEP and r["first_needed"] != "2B" else r["first_needed"]
        kind = "High (RANS)" if r["solver"] == "RANS" else "Euler, mesh check" if r["computer"] == "AWS" else "Low (Euler)"
        mach = f"{float(r['mach']):.4g}" if craft == "ONERA" else f"{float(r['mach']):.2f}"
        sweep = "30 (fixed)" if craft == "ONERA" else "Fixed" if craft == "Baseline" else r["sweep_deg"]
        ratio = "–" if not own else "Chosen" if win else ", ".join(dict.fromkeys(num(x["aspect_ratio"]) for x in g))
        pivot = "–" if not own else "Chosen" if win or r["pivot_pct"] == "TOP" else r["pivot_pct"]
        out.append("| " + " | ".join([stage, r["computer"], CRAFT[craft] + (", 2 repeats" if r["note"].startswith("repeat") else ""), kind, MESH[r["mesh"]], mach, altitude(r), sweep,
                   ", ".join(dict.fromkeys(angle(x["alpha_deg"]) for x in g)), num(r["beta_deg"]), "Chosen" if win else SHAPE[r["wing"]] if own else "–", ratio, pivot, f"{n} (copied)" if r["copy"] else str(n)]) + " |")
    return "\n".join(out + ["| **Total** |" + " |" * 12 + f" **{total}** |"]), total


PARTS = [("Matrix A: Does the software match real measurements? (Stages 1 and 2)", lambda r: r["stage"] in ("1", "2"), "Every condition was measured in a wind tunnel."),
         ("Matrix B: Is the low resolution good enough on this aircraft? (Stage 2B)", lambda r: r["first_needed"] == "2B",
          "Low and high resolution fly the same conditions. The hard cases are Mach 1.05, +4°, and aspect ratios 1 and 20. The rest is regular flight."),
         ("Matrix C: The experiment (Stages 3 and 4)", lambda r: r["stage"][0] in "34" and r["first_needed"] != "2B",
          "All at low resolution, on the PC. The original C608 at Mach 0.50, 0.80, 0.90, 1.05, 1.20 and 1.40 is in Matrix B, because Stage 2B already flies it."),
         ("Matrix D: High-resolution check of the chosen wing (Stage 5)", lambda r: r["stage"] == "5", "The original C608 was already flown at high resolution in Stage 2B.")]

if __name__ == "__main__":
    text = ["# Full run matrix", "", "Each row is one condition. Runs = wings × angles × repeats. The number in brackets is the step of Stage 3. \"Copied\" means the same run was already flown in Stage 3, so it takes no time. "
            "The same list, with one row for each run, is in `runs/planned/experiment_matrix.csv`.", ""]
    seen = 0
    for title, rule, say in PARTS:
        pick = [r for r in rows if rule(r)]; seen += len(pick); t, n = table(pick); text += [f"## {title}", "", say, "", t, ""]; print(n, title)
    assert seen == len(rows), "a run is missing from the matrices, or is in two of them"
    doc = DOC.read_text(encoding="utf-8"); a, b = doc.index("# Full run matrix"), doc.index("# Sources (APA 7)")
    DOC.write_text(doc[:a] + "\n".join(text) + "\n" + doc[b:], encoding="utf-8", newline="\n")
