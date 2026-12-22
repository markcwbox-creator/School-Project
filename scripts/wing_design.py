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
STEP_BEFORE = {"3A2": 1, "3A3": 2, "3A4": 3}             # which shape step a stage builds on. Every other stage uses the shape after step 4
load = lambda name: json.loads((ROOT / "config" / name).read_text(encoding="utf-8"))


def parts(code):
    p = dict(zip(PARTS, code.split(".", 3))); assert all(p[k] in v for k, v in OPTIONS.items()), f"unknown wing {code}"; p["mount"] = float(p["mount"]); return p


def needs(row):
    """The choice file a run waits for, or None."""
    w, a = row.get("wing", ""), str(row["aspect_ratio"])
    return "winning_wing.json" if "WIN" in (a, row["pivot_pct"]) else "mounting_point.json" if row["pivot_pct"] == "TOP" else "wing_shape.json" if w.startswith("BEST") else None


def shape_after(row):
    """The shape this run builds on: the winner of the step BEFORE it, not of the latest step. None if that step is not chosen yet."""
    return load("wing_shape.json")["steps"].get(str(STEP_BEFORE.get(row["stage"], 4)))


def ready(row):
    f = needs(row)
    if f is None: return True
    if not (ROOT / "config" / f).exists(): return False
    return f == "winning_wing.json" or not row.get("wing", "").startswith("BEST") or ((ROOT / "config/wing_shape.json").exists() and shape_after(row) is not None)


def resolve(row):
    """Fills in the wing that earlier stages chose. Rows that name their wing are returned as they are."""
    if row["aircraft"] != "Oblique": return row
    row = dict(row); a = str(row["aspect_ratio"]); row.setdefault("wing", "")
    if "WIN" in (a, row["pivot_pct"]): w = load("winning_wing.json"); return dict(row, aspect_ratio=str(w["aspect_ratio"]), pivot_pct=str(w["pivot_pct"]), wing=w["wing"])
    if row["pivot_pct"] == "TOP": row["pivot_pct"] = str(load("mounting_point.json")["pivot_pct"])
    if row["wing"].startswith("BEST"):                       # BEST = the shape chosen so far;  BEST:twist=F = the same with one part changed
        best = shape_after(row).split(".", 3)
        for change in row["wing"].split(":")[1:]: k, v = change.split("="); best[PARTS.index(k)] = v
        row["wing"] = ".".join(best)
    return row
