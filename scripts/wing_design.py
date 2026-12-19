"""Names and rules for the oblique wing's shape, and how later stages find the wing that earlier stages chose.

A wing is written as four parts, for example  T.SC.W.2
  outline   T = straight taper with a break at 85% of the half-span (NASA/TM-1999-209579, p. 3)      E = ellipse with a straight quarter-chord line (NASA TM X-62,273, p. 4)
  airfoil   OW = NASA OW 70-10, 14% thick at the center and 12% from 85% outward (TM-1999-209579, p. 3)
            SC = NASA SC(2)-0714 thinned to 12% at the center, 10% halfway and 8% at the tips (points: TM-102230, Figure 3; thickness: Liu et al., 2026, Section 2)
  twist     W = tips 2 degrees nose-down (TM-1999-209579, p. 3)    0 = none (TM-102230, p. 4)    F = from -2 degrees at the forward tip to +1 at the rear tip (Liu et al., 2026, Section 2)
  mount     angle of the whole wing on the body in degrees, nose-up. It leans the pivot axis back, so it is the same at every sweep.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent; START = "T.OW.W.0"; PARTS = ("outline", "airfoil", "twist", "mount")
OPTIONS = dict(outline=("T", "E"), airfoil=("OW", "SC"), twist=("W", "0", "F"))
load = lambda name: json.loads((ROOT / "config" / name).read_text(encoding="utf-8"))


def parts(code):
    p = dict(zip(PARTS, code.split(".", 3))); assert all(p[k] in v for k, v in OPTIONS.items()), f"unknown wing {code}"; p["mount"] = float(p["mount"]); return p


def needs(row):
    """The choice file a run waits for, or None."""
    w, a = row.get("wing", ""), str(row["aspect_ratio"])
    return "winning_wing.json" if "WIN" in (a, row["pivot_pct"]) else "shortlist.json" if a.startswith("TOP") else "wing_shape.json" if w.startswith("BEST") else None


def ready(row): return needs(row) is None or (ROOT / "config" / needs(row)).exists()


def resolve(row):
    """Fills in the wing that earlier stages chose. Rows that name their wing are returned as they are."""
    if row["aircraft"] != "Oblique": return row
    row = dict(row); a = str(row["aspect_ratio"]); row.setdefault("wing", "")
    if "WIN" in (a, row["pivot_pct"]): w = load("winning_wing.json"); return dict(row, aspect_ratio=str(w["aspect_ratio"]), pivot_pct=str(w["pivot_pct"]), wing=w["wing"])
    if a.startswith("TOP"): row["aspect_ratio"] = str(load("shortlist.json")["aspect_ratios"][int(a[3:]) - 1])
    if row["wing"].startswith("BEST"):                       # BEST = the shape chosen so far;  BEST:twist=F = the same with one part changed
        best = load("wing_shape.json")["wing"].split(".", 3)
        for change in row["wing"].split(":")[1:]: k, v = change.split("="); best[PARTS.index(k)] = v
        row["wing"] = ".".join(best)
    return row
