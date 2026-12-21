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

PHASE = {0.40: "Approach (reported only)", 0.50: "Initial climb", 0.80: "Climb and descent", 0.90: "Subsonic cruise", 0.95: "Transonic", 1.05: "Transonic", 1.10: "Transonic", 1.20: "Supersonic acceleration", 1.40: "Supersonic cruise"}


def design():
    """The run matrix as a designed experiment: factors and levels, the main grid, runs per resolution, and the runs that are added only if a check fails."""
    import sys; sys.path.insert(0, str(ROOT / "scripts")); import swap_speed
    E = json.loads((ROOT / "config/experiment.json").read_text(encoding="utf-8"))
    main = [r for r in rows if r["aircraft"] in ("Baseline", "Oblique") and float(r["beta_deg"] or 0) == 0 and not r["note"].startswith("repeat") and r["solver"] == "Euler" and r["mesh"] == "medium"
            and (r["stage"] == "4" or (r["stage"] == "2B" and r["aircraft"] == "Baseline"))]          # Stage 2B's oblique runs carry the starting wing, so they are not Stage 4 runs
    machs = sorted({float(r["mach"]) for r in rows if r["stage"] == "4"}); sweeps = sorted({int(float(r["sweep_deg"])) for r in rows if r["stage"] == "4" and r["sweep_deg"] != ""})
    out = ["## The design", "", "**Question:** does the oblique C608 burn less fuel than the original on the 800-mile flight? **Measured result:** fuel difference in % (Stages 6 and 7).", "",
           "| Factor | Levels | Where |", "|---|---|---|",
           f"| Aircraft | Original C608; oblique C608 | Every stage on the C608 |",
           f"| Mach number (with its altitude) | " + "; ".join(f"{m:.2f} ({altitude(dict(aircraft='Baseline', mach=str(m)))} m)" for m in machs) + " | Stage 4 |",
           f"| Oblique sweep (°) | " + ", ".join(map(str, sweeps)) + ", depending on speed (see the grid) | Stage 4 |",
           f"| Angle of attack (°) | −2, 0, +2, +4 | Every condition of Stages 3 and 4 |",
           f"| Sideslip (°) | 0; 2 at +2° for the balance check | Stage 4 |",
           f"| Aspect ratio | " + ", ".join(sorted({num(r["aspect_ratio"]) for r in rows if r["stage"] in ("3", "3T")}, key=float)) + " | Stage 3 |",
           f"| Pivot (% of the center chord) | 50, 60, 75 | Stage 3 |",
           f"| Wing shape | airfoil, outline, twist, mounting angle | Stage 3 |",
           f"| Resolution | low (Euler + friction formula, PC); high (RANS with boundary layer, AWS) | Stages 1, 2, 2B, 5 |",
           f"| Mesh | coarse, between, medium, fine (extra-fine on the ONERA wing); four boundary-layer meshes for the high resolution | Mesh tests |",
           "", "**Controlled (the same for both aircraft):** engine, start weight 11,340 kg, 200 kg cargo, 800 statute miles, flight path and climb rates, balance point, control surfaces and limits, mesh rules, SU2 settings, finishing rule.", "",
           "**Fixed by Stage 3, not a factor in Stage 4:** the oblique wing's aspect ratio, pivot and shape. Stage 3 chooses one wing (\"Chosen\" in the tables below); every Stage 4 and 5 run of the oblique C608 uses it.", "",
           "### Main grid, Stage 4 (low resolution, runs per cell = angles of attack)", "",
           "| Phase | Mach | Altitude (m) | Original C608 | " + " | ".join(f"Oblique, {w}° sweep" for w in sweeps) + " |", "|" + "---|" * (4 + len(sweeps))]
    for m in machs:
        cell = lambda craft, w=None: sum(1 for r in main if r["aircraft"] == craft and abs(float(r["mach"]) - m) < 1e-9 and (w is None or (r["sweep_deg"] != "" and int(float(r["sweep_deg"])) == w)))
        out.append(f"| {PHASE.get(m, '')} | {m:.2f} | {altitude(dict(aircraft='Baseline', mach=str(m)))} | {cell('Baseline')} | " + " | ".join(str(cell('Oblique', w) or "–") for w in sweeps) + " |")
    n4 = sum(1 for r in main); out += ["", f"{n4} runs in this grid (the original C608 runs come from Stage 2B where it already flies them). \"–\" = that sweep is not flown at that speed (decision D3: every sweep from the draft plus the added ones). Sideslip and repeat runs are in Matrices B and C.", ""]
    tiers = {}
    for r in rows:
        if r["copy"]: continue
        k = "High (RANS, AWS)" if r["solver"] == "RANS" else "Euler mesh check (AWS)" if r["computer"] == "AWS" else "Low (Euler, PC)"
        st = r["first_needed"] if r["first_needed"] == "2B" else ("3" if r["stage"].startswith("3") else r["stage"]); tiers.setdefault(st, {}).setdefault(k, 0); tiers[st][k] += 1
    cols = ["Low (Euler, PC)", "Euler mesh check (AWS)", "High (RANS, AWS)"]
    out += ["### Runs per resolution", "", "| Stage | " + " | ".join(cols) + " | Total |", "|" + "---|" * (len(cols) + 2)]
    for st in ("1", "2", "2B", "3", "4", "5"):
        v = [tiers.get(st, {}).get(c, 0) for c in cols]; out.append(f"| {st} | " + " | ".join(map(str, v)) + f" | {sum(v)} |")
    tot = [sum(tiers[s].get(c, 0) for s in tiers) for c in cols]; out += [f"| **Total** | " + " | ".join(f"**{x}**" for x in tot) + f" | **{sum(tot)}** |", "",
           f"Copies (the same run used twice, flown once): {sum(1 for r in rows if r['copy'])}.", ""]
    plan = rows; cases = [("Mach 0.50 fails in Stage 2B", dict(speeds={0.5}, aspect_ratios=set())), ("Mach 0.80 fails", dict(speeds={0.8}, aspect_ratios=set())), ("Mach 1.20 fails", dict(speeds={1.2}, aspect_ratios=set())),
                          ("Mach 1.05 fails (0.95, 1.05 and 1.10 are swapped together)", dict(speeds=set(swap_speed.NEAR_SOUND), aspect_ratios=set())), ("Aspect ratio 1 fails", dict(speeds=set(), aspect_ratios={1.0})), ("Aspect ratio 20 fails", dict(speeds=set(), aspect_ratios={20.0}))]
    out += ["### Runs added only if a check fails (Stage 2B swap)", "", "| If this happens | Extra runs (PC) | Extra runs (AWS) |", "|---|---|---|"]
    for say, act in cases:
        x = swap_speed.extra_runs(plan, act); out.append(f"| {say} | {sum(r['computer'] == 'PC' for r in x)} | {sum(r['computer'] == 'AWS' for r in x)} |")
    out += ["", "If Mach 0.90 or 1.40 fails, the low resolution has failed for the whole study: Stages 3 and 4 stop (Stage 2B, step 4).", ""]
    return out


def every_run():
    out = ["## Every run, one row each", "", "Numbered in the order the stages run. The run ID is the folder name in `results/runs`.", "",
           "| # | Run ID | Stage | Computer | Aircraft | Solver | Mesh | Mach | Sweep (°) | Angle (°) | Sideslip (°) | Aspect ratio | Pivot (%) | Copy of |", "|" + "---|" * 14]
    for i, r in enumerate(rows, 1):
        out.append("| " + " | ".join([str(i), r["run_id"].replace("_", "\\_"), r["first_needed"], r["computer"], CRAFT[r["aircraft"]], r["solver"], MESH[r["mesh"]], r["mach"], r["sweep_deg"] or "–", angle(r["alpha_deg"]),
                                     num(r["beta_deg"] or 0), "Chosen" if r["aspect_ratio"] == "WIN" else r["aspect_ratio"] or "–", "Chosen" if r["pivot_pct"] in ("WIN", "TOP") else r["pivot_pct"] or "–", r["copy"].replace("_", "\\_") or "–"]) + " |")
    return out + [""]


if __name__ == "__main__":
    text = ["# Full run matrix", "", *design(), "Each row is one condition. Runs = wings × angles × repeats. The number in brackets is the step of Stage 3. \"Copied\" means the same run was already flown in Stage 3, so it takes no time. "
            "The same list, with one row for each run, is in `runs/planned/experiment_matrix.csv`.", ""]
    seen = 0
    for title, rule, say in PARTS:
        pick = [r for r in rows if rule(r)]; seen += len(pick); t, n = table(pick); text += [f"## {title}", "", say, "", t, ""]; print(n, title)
    assert seen == len(rows), "a run is missing from the matrices, or is in two of them"
    text += every_run()
    doc = DOC.read_text(encoding="utf-8"); a, b = doc.index("# Full run matrix"), doc.index("# Sources (APA 7)")
    DOC.write_text(doc[:a] + "\n".join(text) + "\n" + doc[b:], encoding="utf-8", newline="\n")
