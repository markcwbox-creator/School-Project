"""Checks the 1% cap on the mesh error of drag (decision D9, 22 December) with made-up numbers.   python -X utf8 scripts/tests/test_mesh_cap.py
Runs in a few seconds and changes nothing in the project."""
import csv, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import math, mesh_error, overlap, swap_speed
import numpy as np
bad = 0


def check(what, ok): global bad; bad += not ok; print("PASS" if ok else "FAIL", what)


M = overlap._M; asked = lambda word: (overlap.TUNNEL["mesh_error_cap"]["CD_with_mentor_permission"] if word is True else overlap.TUNNEL["mesh_error_cap"]["CD"])
check("the settings file says 1%, or 3% with the mentor's written permission, and the cap follows it", M["CD"] == 0.01 and M["CD_with_mentor_permission"] == 0.03 and isinstance(M["mentor_permission"], bool) and overlap.CAP == asked(M["mentor_permission"]))
overlap.CAP = 0.03; check("with permission, 3% passes and 3.01% fails", overlap.cap_check(0.03)[2] and not overlap.cap_check(0.0301)[2]); overlap.CAP = 0.01      # the rest is tested without permission
check("0.99% and exactly 1% pass", overlap.cap_check(0.0099)[2] and overlap.cap_check(0.01)[2])
check("1.01% fails", not overlap.cap_check(0.0101)[2])
check("an unfinished mesh test fails", not overlap.cap_check(None)[2])
check("infinity and 'not a number' fail", not overlap.cap_check(float("inf"))[2] and not overlap.cap_check(float("nan"))[2])
cells = np.array([1.0, 1.6, 2.744, 7.53]) * 1e6; h = cells ** (-1 / 3); h /= h[2]                       # coarse, between, medium, fine
for share, want in ((0.008, True), (0.012, False)):                                                       # the true error of the medium mesh is share / 1.25
    f = 0.02 * (1 + share / 1.25 * h ** 1.5); u = mesh_error.uncertainty(f, cells)["U"][2] / f[2]; check(f"made-up meshes with an error of {100 * u:.2f}%: {'passes' if want else 'fails'}", overlap.cap_check(u)[2] == want)
row = dict(run="2B_mesh_error_Oblique_Euler", group="mesh cap", check="mesh error of drag (95%), Oblique, low resolution", value="4.00%", limit="1% or less", result="FAIL"); act = swap_speed.decide([row])
check("a mesh error above the cap stops the study: it cannot be handed over to the high resolution", len(act["stop"]) == 1 and not act["speeds"] and not swap_speed.handled(row))
own = lambda c: math.hypot(c / 2, c / 2); whole = lambda c: 2 * math.hypot(own(c), own(c))              # measured_errors.py (two resolutions), then two aircraft and coverage factor 2 (uncertainty.py)
check(f"at the cap, mesh errors alone add {100 * whole(0.01):.1f}% to the fuel interval if fuel follows drag one to one (3%: {100 * whole(0.03):.1f}%, 10%: {100 * whole(0.10):.1f}%)", abs(whole(0.01) - 0.02) < 1e-9)
check(f"going from 3% to 1% needs {3 ** (3 / 2):.1f} times the cells at order 2 and {3 ** 3} times at order 1", abs(3 ** 1.5 - 5.196) < 1e-3)
text = lambda f: (overlap.ROOT / "scripts" / f).read_text(encoding="utf-8"); check("Stages 1, 2, 2B and 5 all use the cap", all("cap_check(" in text(f) for f in ("compare_onera.py", "compare_f8.py", "mesh_check.py", "qualify.py")))
print("MESH CAP:", "FAIL" if bad else "PASS"); sys.exit(bool(bad))
