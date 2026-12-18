"""Reads the F-8 oblique-wing wind-tunnel points out of NASA/TM-1999-209579.

The report's graphs are stored as line drawings, so each data point is an exact
position on the page. Nothing is read by eye. Only the square symbols are used:
on these pages they are the basic model with the low pivot ("L").

Output: validation/f8_owra/wind_tunnel_points.csv
Check:  lift / drag from the points must match the report's own L/D graph.
"""
import csv, re
from pathlib import Path
import pypdf

ROOT = Path(__file__).resolve().parent.parent
PDF = ROOT / "docs/papers/nasa_owra/NTRS_20050243387.pdf"
OUT = ROOT / "validation/f8_owra/wind_tunnel_points.csv"
# Mach, sweep, tunnel run number printed on the page, first of 7 PDF pages
CASES = [(0.80, 30, 14, 79), (1.20, 45, 16, 121), (1.40, 60, 32, 149)]
# The 7 graphs, in page order, with the axis limits printed on them. Lift is always the vertical axis.
GRAPHS = [("alpha_deg", -5, 20), ("CD", 0, 0.5), ("CY", -0.15, 0.15), ("C_roll", -0.08, 0.08),
          ("Cm", -1.0, 0.5), ("C_yaw", -0.03, 0.03), ("L_over_D", 0, 20)]
CL_MIN, CL_MAX = -0.2, 1.6


def lines_on(page):
    """Every line on the page as a list of (x, y) points."""
    text = page["/Contents"].get_object().get_data().decode("latin1")
    m, saved, nums, current, done = (1, 0, 0, 1, 0, 0), [], [], [], []
    for t in re.findall(r"\((?:\\.|[^\\)])*\)|[-+]?\d*\.?\d+|/?[A-Za-z*]+", text):
        if re.fullmatch(r"[-+]?\d*\.?\d+", t):
            nums.append(float(t)); continue
        if t == "q": saved.append(m)
        elif t == "Q": m = saved.pop()
        elif t == "cm":
            a, b = nums[-6:], m
            m = (a[0]*b[0]+a[1]*b[2], a[0]*b[1]+a[1]*b[3], a[2]*b[0]+a[3]*b[2], a[2]*b[1]+a[3]*b[3],
                 a[4]*b[0]+a[5]*b[2]+b[4], a[4]*b[1]+a[5]*b[3]+b[5])
        elif t in "ml" and len(nums) >= 2:
            x, y = nums[-2:]; p = (x*m[0]+y*m[2]+m[4], x*m[1]+y*m[3]+m[5])
            if t == "m": current.append([p])
            else: current[-1].append(p)
        elif t == "S": done += current; current = []
        nums = []
    return done


def squares(page, lo, hi):
    """(CL, value) at the centre of every square symbol, lowest lift first."""
    lines = lines_on(page)
    grid = [c for c in lines if len(c) == 2 and (abs(c[0][0]-c[1][0]) > 300) != (abs(c[0][1]-c[1][1]) > 300)
            and (c[0][0] == c[1][0] or c[0][1] == c[1][1])]
    xs, ys = [p[0] for c in grid for p in c], [p[1] for c in grid for p in c]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    found = []
    for c in lines:
        if len(c) != 5 or c[0] != c[4]: continue
        cx, cy = {round(p[0], 2) for p in c}, {round(p[1], 2) for p in c}
        if len(cx) == 2 and len(cy) == 2 and 4 < max(cx)-min(cx) < 7 and max(cy) < y1 + 5:
            X, Y = sum(cx)/2, sum(cy)/2
            found.append((CL_MIN + (Y-y0)/(y1-y0)*(CL_MAX-CL_MIN), lo + (X-x0)/(x1-x0)*(hi-lo)))
    return sorted(set(found))


if __name__ == "__main__":
    reader, rows = pypdf.PdfReader(PDF), []
    for mach, sweep, run, first in CASES:
        data = {g[0]: squares(reader.pages[first-1+i], g[1], g[2]) for i, g in enumerate(GRAPHS)}
        print(f"Mach {mach}, sweep {sweep}: points per graph", {k: len(v) for k, v in data.items()})
        worst = 0
        for cl, alpha in data["alpha_deg"]:
            if cl < -0.19: continue                       # symbols clipped at the graph edge
            row = dict(mach=mach, sweep_deg=sweep, tunnel_run=run, alpha_deg=round(alpha, 2), CL=round(cl, 4))
            for name, *_ in GRAPHS[1:]:
                near = min(data[name], key=lambda p: abs(p[0]-cl))
                assert abs(near[0]-cl) < 0.002, (mach, name, cl, near)
                row[name] = round(near[1], 5)
            if cl > 0.02: worst = max(worst, abs(row["CL"]/row["CD"] - row["L_over_D"]))
            else: row["L_over_D"] = ""                    # the report does not plot negative L/D
            rows.append(row)
        print(f"   largest difference from the report's own L/D graph: {worst:.2f}")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
