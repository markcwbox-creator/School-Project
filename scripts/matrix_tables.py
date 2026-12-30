"""Writes the run matrix into docs/12_Full_Procedure.md from runs/planned/experiment_matrix.csv and pilot_runs.csv, so the document always agrees with the run list.
Every number in a row comes from the same functions that write that run's SU2 settings file (run_case.settings), so the table and the real runs cannot differ.
It replaces everything between the headings "Full run matrix" and "Sources (APA 7)", and also writes the same rows to runs/planned/run_matrix_full.csv.
Usage: python scripts/matrix_tables.py"""
import csv, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent; DOC = ROOT / "docs/12_Full_Procedure.md"; sys.path.insert(0, str(ROOT / "scripts"))
import run_case, wing_design, swap_speed
from make_mesh import LEVEL, mesh_name, with_winner
from make_friction_mesh import first_layer, C as BL

ALT = run_case.REF["_altitude_m"]
rows = list(csv.DictReader(open(ROOT / "runs/planned/experiment_matrix.csv", encoding="utf-8")))
pilot = [dict(r, first_needed="0B") for r in csv.DictReader(open(ROOT / "runs/planned/pilot_runs.csv", encoding="utf-8"))]
onera_coarse = next(dict(r, first_needed="0B") for r in rows if r["run_id"] == "1_ONERA_M0.84_A+3.06_coarse")
import json; MAIN = json.loads((ROOT / "config/experiment.json").read_text(encoding="utf-8"))["main_mesh"]
CRAFT = {"ONERA": "ONERA M6 wing (half model)", "F8": "NASA F-8 oblique-wing model", "Baseline": "Original C608", "Oblique": "Oblique C608"}
MESH = {"tutorial": "SU2's own ONERA mesh", "coarse": "coarse", "between": "between", "medium": "medium", "semifine": "semi-fine", "fine": "fine", "extrafine": "extra-fine"}
AIRFOIL = {"OW": "NASA OW 70-10 (14% thick at the center, 12% outboard)", "SC": "NASA SC(2)-0714 thinned (12% center, 10% halfway, 8% tips)"}
OUTLINE = {"T": "straight taper, break at 85%", "E": "ellipse, straight quarter-chord line"}
TWIST = {"W": "tips 2° nose-down", "0": "none", "F": "−2° at the forward tip to +1° at the rear tip"}
CHOSEN_IN = {"3A2": "step 5a", "3A3": "step 5b", "3A4": "step 5c", "3P": "step 5d", "3": "step 5d", "3T": "step 5d"}
STEP = {"3A1": "3, step 5a (airfoil)", "3A2": "3, step 5b (outline)", "3A3": "3, step 5c (twist)", "3A4": "3, step 5d (mounting angle)", "3P": "3, step 6 (pivot)", "3": "3, step 7 (aspect ratio, Mach 1.40)", "3T": "3, step 8 (aspect ratio, Mach 0.90)"}
num = lambda v: f"{float(v):g}"
angle = lambda v: ("+" if float(v) > 0 else "−" if float(v) < 0 else "") + num(abs(float(v)))
sig = lambda v, n=5: f"{v:.{n}g}"


def altitude(r):
    if r["aircraft"] in ("ONERA", "F8"): return "wind tunnel"
    return f"{ALT[f'{float(r['mach']):.2f}']:,} m"


def wing(r):
    """Every part of the wing, in words. A part that an earlier step chooses is named by that step."""
    if r["aircraft"] != "Oblique": return CRAFT[r["aircraft"]]
    code, st = r["wing"], r["stage"]
    if code.startswith("BEST") or "WIN" in (r["aspect_ratio"], r["pivot_pct"]):
        src = "Stage 3" if "WIN" in (r["aspect_ratio"], r["pivot_pct"]) else CHOSEN_IN.get(st, "Stage 3")
        p = {k: f"chosen in {src}" for k in wing_design.PARTS}
        for change in code.split(":")[1:]: k, v = change.split("="); p[k] = v
    else: p = wing_design.parts(code); p["mount"] = num(p["mount"])
    say = lambda k, table: table.get(p[k], p[k])
    ar = "chosen in Stage 3" if r["aspect_ratio"] == "WIN" else num(r["aspect_ratio"])
    pv = "chosen in Stage 3" if r["pivot_pct"] == "WIN" else "chosen in step 6" if r["pivot_pct"] == "TOP" else r["pivot_pct"] + "%"
    mount = p["mount"] if p["mount"].startswith("chosen") else p["mount"] + "° nose-up"
    return f"Oblique C608. Airfoil {say('airfoil', AIRFOIL)}; outline {say('outline', OUTLINE)}; twist {say('twist', TWIST)}; mounting angle {mount}; aspect ratio {ar}; pivot {pv}"


def purpose(r):
    st, m, rans, mesh = r["first_needed"], float(r["mach"]), r["solver"] == "RANS", r["mesh"]
    if st == "0B": return "0B: setup check (" + ("ONERA M6; the two computers' answers are compared" if r["aircraft"] == "ONERA" and not rans else "high-resolution setup" if rans else "C608 forces make sense") + ")"
    if st == "1": return "1: validation against measured pressures" + ("; mesh family for the high resolution's own mesh error" if rans else "; mesh family for the mesh error")
    if st == "2":
        if rans: return "2: validation against tunnel forces, high resolution" + ("" if mesh == "rans" else "; its own mesh error")
        return "2: validation against tunnel forces" if mesh == MAIN else "2: mesh error of the low resolution (Mach 1.40, 1.99°)"
    if st == "2B":
        if rans and mesh != "rans": return "2B: high resolution's own mesh error"
        if rans: return "2B: " + ("hard case, near the speed of sound" if m == 1.05 else "hard case, large angle" if float(r["alpha_deg"]) == 4 else "hard case, end of the aspect-ratio range" if r["aspect_ratio"] in ("1", "20") else "regular flight speed") + ", high resolution"
        if r["computer"] == "AWS": return "2B: low resolution's mesh error (fine mesh)"
        if mesh != MAIN: return "2B: low resolution's mesh error"
        return "2B: low resolution, compared with the high resolution" + ("; also used in Stage 4" if r["stage"] == "4" else "")
    if st.startswith("3"): return STEP[r["stage"]]
    if r["note"] == "opengap": return "4: open-gap control, a round post instead of the strut (reported only)"
    if st == "4": return "4: " + ("repeat of the same run" if r["note"].startswith("repeat") else "sideslip, for the fin and balance" if float(r["beta_deg"] or 0) else "main test") + (" (Mach 0.40 is reported only)" if m == 0.40 else "")
    if st == "5": return "5: chosen wing, " + ("high resolution" if rans else "mesh error of the low resolution")
    return st


def starts_after(r):
    st, aws = r["first_needed"], r["computer"] == "AWS"
    if st == "0B": return "Stage 0 passed"
    if st in ("1", "2"): return ("Stage 0B passed on AWS" if aws else "Stage 0B passed on the PC") + "; cheaper mesh levels done"
    if st == "2B": return "Stage 0B passed on both computers, and they agree; Stages 1 and 2 passed"
    if st == "3A1": return "Stage 2B passed"
    if st.startswith("3"): return {"3A2": "step 5a chosen", "3A3": "step 5b chosen", "3A4": "step 5c chosen", "3P": "step 5d chosen", "3": "step 6 chosen", "3T": "step 6 chosen"}[st]
    if st == "4": return "Stage 2B passed" + ("; Stage 3 wing chosen" if r["aircraft"] == "Oblique" else "")
    if st == "5": return "Stage 3 wing chosen" + ("; wing files copied to AWS" if aws else "")
    return ""


def computer(r):
    if r["first_needed"] == "0B": return "PC and AWS, each (8 threads)" if r["solver"] == "Euler" else "PC and AWS, each (all threads)"
    if r["computer"] == "PC": return "PC, 8 threads, 1 run at a time"
    return "AWS, all threads, 1 run at a time" if r["solver"] == "RANS" else "AWS, 8 threads, up to 4 runs at a time"


THIN = {}
def boundary_layer(r):
    """The first cell height the mesh really uses: the thinnest needed by any run of the same stage that shares this mesh (make_friction_mesh.py)."""
    if not wing_design.ready(r): return f"for y+ = {BL['y_plus_target']:g} (height set when the wing is chosen)"
    me = mesh_name(with_winner(r)); key = (r["stage"], r["aircraft"], me)
    if key not in THIN: THIN[key] = min(first_layer(with_winner(q)) for q in rows + pilot if q["solver"] == "RANS" and q["stage"] == r["stage"] and q["aircraft"] == r["aircraft"] and wing_design.ready(q) and mesh_name(with_winner(q)) == me)
    return f"{1e6 * THIN[key]:.2f} µm (y+ = {BL['y_plus_target']:g})"


def details(r):
    """Every value that differs between runs, worked out by the same code that writes the run's settings file."""
    rr = with_winner(r) if wing_design.ready(r) else r
    text, v, air = run_case.settings(rr, "mesh.su2")
    a = f"{altitude(r)}; {air['pressure_Pa']:,.1f} Pa; {air['temperature_K']:.2f} K; {sig(air['density_kg_m3'], 4)} kg/m³; {air['speed_m_s']:.1f} m/s; {sig(air['reynolds_per_m'], 4)}"
    ref = f"{num(v['SREF'])} m²; {num(v['CREF'])} m; x {num(v['XREF'])} m, z {num(v['ZREF'])} m"
    eng = "–"
    if m := re.search(r"MARKER_INLET= \( (.*?) \)", v["EXTRA_MARKERS"]):
        x = [s.strip() for s in m[1].split(",")]; fan = re.search(r"MARKER_ENGINE_INFLOW= \( (\w+), ([\d.]+) \)", v["EXTRA_MARKERS"])
        name = {"ENGINE_EXHAUST": "core", "BYPASS_EXHAUST": "bypass"}
        eng = f"fan {float(fan[2]):,.0f} Pa; " + "; ".join(f"{name.get(x[i], x[i])} {float(x[i + 2]):,.0f} Pa, {float(x[i + 1]):.1f} K" for i in range(0, len(x), 6))
    rans = r["solver"] == "RANS"
    finish = ("stop: lift and drag change < 1e-6 over 500 steps (from step 1,000); counts if density error 4 orders down" if rans else
              f"stop: {v['STOP_ON'].lower().replace('rel_rms_density', 'density error').replace(', ', ', ')} change < 1e-6 over {v['CAUCHY']} steps (from step 25), or density error 6 orders down"
              + ("; counts if density error ≥ 2.699 orders below its peak, or by its average (step 24, draft)" if r["aircraft"] in ("Baseline", "Oblique") else ""))
    solver = f"{'RANS, Spalart-Allmaras' if rans else 'Euler'}; CFL {num(v['CFL'])}, {'fixed' if v['CFL_ADAPT'] == 'NO' else 'no maximum' if float(v['CFL_MAX']) >= 1e9 else 'maximum ' + num(v['CFL_MAX'])}; at most {int(v['ITER']):,} steps; {finish}"
    if r["mesh"] == "tutorial": mesh = "SU2's own ONERA M6 mesh, unchanged (flown in Stage 0)"
    elif rans:
        skin = "coarse" if r["stage"] == "P" else r["mesh"].split("_", 1)[1] if "_" in r["mesh"] else BL["skin_from_mesh"]
        mesh = f"boundary layer on the {skin} skin (size factor {LEVEL[skin]:.4g}); first layer {boundary_layer(r)}; at most {BL['most_layers']} layers, growth at most {BL['layer_growth_max']:g}"
    else: mesh = f"{MESH[r['mesh']]}, size factor {LEVEL[r['mesh']]:.4g}; target {num(r['cells_millions'])} million cells"
    if r["mesh"] != "tutorial": mesh += f"; meshes/{mesh_name(with_winner(r))}.su2" if wing_design.ready(r) else "; file named after the chosen wing"
    sweep = "–" if r["aircraft"] in ("Baseline", "ONERA") else r["sweep_deg"]
    copy = f"copy of {r['copy']} (not flown again)" if r["copy"] else "flown twice: the second run of the same settings" if r["note"].startswith("repeat") else "–"
    return dict(run_id=r["run_id"], stage=purpose(r), computer=computer(r), starts_after=starts_after(r), aircraft_and_wing=wing(r), reference=ref, sweep_deg=sweep, mach=f"{float(r['mach']):.4g}" if r["aircraft"] == "ONERA" else f"{float(r['mach']):.2f}",
                alpha_deg=angle(r["alpha_deg"]), sideslip_deg=num(r["beta_deg"] or 0), air=a, engine=eng, solver=solver, mesh=mesh, copy_or_repeat=copy)


PHASE = {0.40: "Approach (reported only)", 0.50: "Initial climb", 0.80: "Climb and descent", 0.90: "Subsonic cruise", 0.95: "Transonic", 1.05: "Transonic", 1.10: "Transonic", 1.20: "Supersonic acceleration", 1.40: "Supersonic cruise"}


def design():
    """Factors and levels (a list), then the Stage 4 grid, runs per stage and computer, and the runs added only if a check fails."""
    main = [r for r in rows if r["aircraft"] in ("Baseline", "Oblique") and float(r["beta_deg"] or 0) == 0 and not r["note"].startswith("repeat") and r["solver"] == "Euler" and r["mesh"] == MAIN
            and (r["stage"] == "4" or (r["stage"] == "2B" and r["aircraft"] == "Baseline"))]          # Stage 2B's oblique runs carry the starting wing, so they are not Stage 4 runs
    machs = sorted({float(r["mach"]) for r in rows if r["stage"] == "4"}); sweeps = sorted({int(float(r["sweep_deg"])) for r in rows if r["stage"] == "4" and r["sweep_deg"] != ""})
    ars = ", ".join(sorted({num(r["aspect_ratio"]) for r in rows if r["stage"] in ("3", "3T")}, key=float))
    out = ["## Factors and levels", "",
           "1. **Aircraft:** original C608; oblique C608. Every stage on the C608.",
           "2. **Mach number, each with its altitude:** " + "; ".join(f"{m:.2f} at {ALT[f'{m:.2f}']:,} m" for m in machs) + ". Stage 4.",
           f"3. **Oblique wing sweep:** {', '.join(map(str, sweeps))}° (which ones depends on the speed: see the grid). Stage 4.",
           "4. **Angle of attack:** −2°, 0°, +2°, +4° at every condition of Stages 3 and 4.",
           "5. **Sideslip:** 0°, and 2° at +2° for the fin and balance. Stage 4.",
           f"6. **Aspect ratio:** {ars}. Stage 3.",
           "7. **Pivot:** 50%, 60% and 75% of the center chord from the back edge. Stage 3.",
           "8. **Wing shape:** airfoil, outline, twist and mounting angle, one at a time. Stage 3.",
           "9. **Resolution:** low (Euler + friction formula, PC); high (RANS with a boundary layer, AWS). Stages 1, 2, 2B, 5.",
           "10. **Mesh:** coarse, between, medium, fine (and extra-fine on the ONERA wing); four boundary-layer meshes for the high resolution. Mesh tests.",
           "11. **Wing mount:** streamlined strut on every oblique wing; plain round post on the two open-gap controls. Stage 4.",
           "", "**Fixed by Stage 3, not a factor in Stage 4:** the oblique wing's aspect ratio, pivot and shape. Every Stage 4 and 5 run of the oblique C608 uses the wing Stage 3 chooses.", "",
           "## Main grid of Stage 4 (low resolution; each number is the angles of attack flown)", "",
           "| Phase | Mach | Altitude (m) | Original C608 | " + " | ".join(f"Oblique, {w}° sweep" for w in sweeps) + " |", "|" + "---|" * (4 + len(sweeps))]
    for m in machs:
        cell = lambda craft, w=None: sum(1 for r in main if r["aircraft"] == craft and abs(float(r["mach"]) - m) < 1e-9 and (w is None or (r["sweep_deg"] != "" and int(float(r["sweep_deg"])) == w)))
        out.append(f"| {PHASE.get(m, '')} | {m:.2f} | {ALT[f'{m:.2f}']:,} | {cell('Baseline')} | " + " | ".join(str(cell('Oblique', w) or "–") for w in sweeps) + " |")
    out += ["", f"{len(main)} runs in this grid. The original C608's runs at Mach 0.50, 0.80, 0.90, 1.05, 1.20 and 1.40 are flown in Stage 2B and used again here. \"–\" means that sweep is not flown at that speed. Sideslip, repeat and open-gap control runs are in the full list.", ""]
    tiers = {}
    for r in rows:
        if r["copy"]: continue
        k = "High (RANS, AWS)" if r["solver"] == "RANS" else "Euler mesh check (AWS)" if r["computer"] == "AWS" else "Low (Euler, PC)"
        st = r["first_needed"] if r["first_needed"] == "2B" else ("3" if r["stage"].startswith("3") else "4" if r["stage"] == "4G" else r["stage"]); tiers.setdefault(st, {}).setdefault(k, 0); tiers[st][k] += 1
    cols = ["Low (Euler, PC)", "Euler mesh check (AWS)", "High (RANS, AWS)"]
    out += ["## Runs per stage and computer (copies not counted)", "", "| Stage | " + " | ".join(cols) + " | Total |", "|" + "---|" * (len(cols) + 2)]
    for st in ("1", "2", "2B", "3", "4", "5"):
        v = [tiers.get(st, {}).get(c, 0) for c in cols]; out.append(f"| {st} | " + " | ".join(map(str, v)) + f" | {sum(v)} |")
    tot = [sum(tiers[s].get(c, 0) for s in tiers) for c in cols]; out += [f"| **Total** | " + " | ".join(f"**{x}**" for x in tot) + f" | **{sum(tot)}** |", "",
           f"Copies (the same run used twice, flown once): {sum(1 for r in rows if r['copy'])}. Stage 0B adds {len(pilot) + 1} setup runs on each computer.", ""]
    pc = [r for r in rows if r["computer"] == "PC"]; copies = sum(bool(r["copy"]) for r in pc); eu = sum(r["solver"] == "Euler" for r in rows)
    out += [f"Total: **{len(rows)}** ({eu} Euler, {len(rows) - eu} RANS) flow runs. Of the {len(rows)}, {len(pc)} are PC runs ({copies} of them copies of earlier runs, so {len(pc) - copies} fly) and {len(rows) - len(pc)} are AWS runs.", ""]
    cases = [("Mach 0.50 fails in Stage 2B", dict(speeds={0.5}, aspect_ratios=set())), ("Mach 0.80 fails", dict(speeds={0.8}, aspect_ratios=set())), ("Mach 1.20 fails", dict(speeds={1.2}, aspect_ratios=set())),
             ("Mach 1.05 fails (0.95, 1.05 and 1.10 are swapped together)", dict(speeds=set(swap_speed.NEAR_SOUND), aspect_ratios=set())), ("Aspect ratio 1 fails", dict(speeds=set(), aspect_ratios={1.0})), ("Aspect ratio 20 fails", dict(speeds=set(), aspect_ratios={20.0}))]
    out += ["## Runs added only if a check fails (Stage 2B)", "", "| If this happens | Extra runs (PC) | Extra runs (AWS) |", "|---|---|---|"]
    for say, act in cases:
        x = swap_speed.extra_runs(rows, act); out.append(f"| {say} | {sum(r['computer'] == 'PC' for r in x)} | {sum(r['computer'] == 'AWS' for r in x)} |")
    out += ["", "If Mach 0.90 or 1.40 fails, the low resolution has failed for the whole study: Stages 3 and 4 stop (Stage 2B).", ""]
    return out


HEAD = [("#", None, 2), ("Run ID", "run_id", 9.5), ("Stage and purpose", "stage", 8), ("Computer", "computer", 4.5), ("Starts after", "starts_after", 6.5), ("Aircraft and wing", "aircraft_and_wing", 11),
        ("Reference area; length; moment point", "reference", 5), ("Sweep (°)", "sweep_deg", 2.5), ("Mach", "mach", 3), ("Angle of attack (°)", "alpha_deg", 2.5), ("Sideslip (°)", "sideslip_deg", 2),
        ("Air: altitude; pressure; temperature; density; speed; Reynolds number per m", "air", 8), ("Engine: fan face static pressure; exhausts' total pressure and temperature", "engine", 7.5),
        ("Solver, step size (CFL), steps, finishing test", "solver", 11.5), ("Mesh: level, size factor, cells or boundary layer, file", "mesh", 12.5), ("Copy or repeat", "copy_or_repeat", 4)]          # the last number is the column's share of the page width (%)


def every_run():
    full = [details(r) for r in [onera_coarse] + pilot] + [details(r) for r in rows]
    with open(ROOT / "runs/planned/run_matrix_full.csv", "w", newline="", encoding="utf-8") as f: w = csv.DictWriter(f, list(full[0])); w.writeheader(); w.writerows(full)
    out = ["## Every run, one row each", "",
           "Numbered in the order the stages run. Rows 1 to 8 are the Stage 0B setup check, flown on each computer. Row 1 is the same run as row 10, and row 8 the same as Stage 1's boundary-layer run on the coarse skin: Stage 1 uses those results again instead of flying them twice. The run ID is the folder name in `results/runs`. Every value that differs between runs is in its row. These are the same for every run and are not repeated:",
           "", "1. SU2 8.6.0, settings files `config/su2_euler_template.cfg` and `config/su2_rans_template.cfg`: JST scheme (sensor values 0.5 and 0.02), weighted least-squares gradients, implicit Euler time steps, FGMRES linear solver (error 1e-6, at most 10 steps). Friction-free wind-tunnel wings: ILU, multigrid with 3 levels. Friction-free C608: Q_LU_SGS, no multigrid. RANS: ILU, no multigrid.",
           "2. Air: ideal gas, γ = 1.4, R = 287.05 J/(kg·K); viscosity by Sutherland's law (RANS only). The C608 flies in the 1976 U.S. Standard Atmosphere at the altitude shown.",
           "3. Mesh settings: steps 20 to 22. Each cell size there is multiplied by the size factor in the row.",
           "4. Wind-tunnel runs without friction (Euler) use standard sea-level air: without viscosity only the Mach number matters, so their air values are not the tunnel's.",
           "5. Every run saves the records in \"Every variable recorded\".", "6. The same rows, as a spreadsheet: `runs/planned/run_matrix_full.csv`.", "",
           "<!-- landscape start widths=" + ",".join(f"{w:g}" for _, _, w in HEAD) + " -->", "", "| " + " | ".join(h for h, _, _ in HEAD) + " |", "|" + "---|" * len(HEAD)]
    for i, d in enumerate(full, 1):
        out.append("| " + " | ".join([str(i)] + [str(d[k]).replace("_", "\\_") if k == "run_id" else str(d[k]).replace("|", "/") for _, k, _ in HEAD[1:]]) + " |")
    return out + ["", "<!-- landscape end -->", ""]


if __name__ == "__main__":
    text = ["# Full run matrix", "", *design(), *every_run()]
    doc = DOC.read_text(encoding="utf-8"); a, b = doc.index("# Full run matrix"), doc.index("# Sources (APA 7)")
    DOC.write_text(doc[:a] + "\n".join(text) + "\n" + doc[b:], encoding="utf-8", newline="\n")
    print(len(rows) + len(pilot) + 1, "rows written")
