"""Builds the solid shape of every aircraft in the study with Gmsh's CAD kernel. Units: metres.

x points aft from the nose, y to the right wing, z up.
Each function returns a dictionary: solid, reference length, half model or not, centre of the air region,
and a function that names special faces (engine intake and exhaust).
"""
import json, math
from pathlib import Path
import gmsh
import numpy as np
import wing_design

ROOT = Path(__file__).resolve().parent.parent
DESIGN = json.loads((ROOT / "config/design.json").read_text(encoding="utf-8"))
occ = gmsh.model.occ
INCH = 0.0254
# NACA 65A006 half-thickness (% chord). Checked 2026-12-19 against NACA Report 903 (Loftin, 1948), p. 6, Figure 2(d): every point matches. The tail end is closed (0 instead of 0.013).
TAIL = np.array([[0, 0], [.5, .464], [1.25, .718], [2.5, .981], [5, 1.313], [10, 1.824], [20, 2.474], [30, 2.842], [40, 2.996],
                 [50, 2.925], [60, 2.602], [70, 2.087], [80, 1.437], [90, .727], [100, 0]]) / 100


def wire(upper, lower):
    """Closed airfoil outline. Both lists run from the nose to the same sharp tail point."""
    u = [occ.addPoint(*p) for p in upper]
    l = [u[0]] + [occ.addPoint(*p) for p in lower[1:-1]] + [u[-1]]
    return occ.addCurveLoop([occ.addSpline(u), occ.addSpline(l)])


def loft(wires):
    return [v for v in occ.addThruSections(wires, makeSolid=True, makeRuled=True) if v[0] == 3]


def one(parts):
    """Joins overlapping solids and insists the result is a single solid."""
    out = occ.fuse(parts[:1], parts[1:])[0] if len(parts) > 1 else parts
    assert len(out) == 1, f"parts did not join into one solid ({len(out)} pieces)"
    return out


# ---------------------------------------------------------------- ONERA M6
def onera_m6(**_):
    """Half wing. Section: NASA Glenn foilmod.txt (sharp trailing edge). Rounded tip."""
    xz = np.loadtxt(ROOT / "validation/onera_m6/nasa_glenn/foilmod.txt")
    semispan, taper, root = 1.1963, 0.562, 0.8059     # NASA Glenn Table 2; root chord gives its mean chord, 0.64607 m
    sweep = math.tan(math.radians(30.0))

    def section(y, chord):
        x0 = y * sweep
        up = [occ.addPoint(x0 + x * chord, y, z * chord) for x, z in xz]
        lo = [up[0]] + [occ.addPoint(x0 + x * chord, y, -z * chord) for x, z in xz[1:-1]] + [up[-1]]
        return occ.addSpline(up), occ.addSpline(lo), up[0], up[-1]

    ru, rl, _, _ = section(0.0, root)
    tu, tl, nose, tail = section(semispan, root * taper)
    main = occ.addThruSections([occ.addCurveLoop([ru, rl]), occ.addCurveLoop([tu, tl])], makeSolid=True, makeRuled=True)
    half_tip = occ.addPlaneSurface([occ.addCurveLoop([tu, occ.addLine(nose, tail)])])
    cap = occ.revolve([(2, half_tip)], semispan * sweep, semispan, 0, 1, 0, 0, -math.pi)   # rounded tip
    return dict(solid=one([v for v in main + cap if v[0] == 3]), half=True, centre=(root / 2, 0, 0), far=20 * root,
                sizes=dict(surface=0.0147 * root, edge=0.00410 * root, growth=0.18, curved_skin=25))


# ---------------------------------------------------------------- oblique wing (F-8 Ames wing, NASA/TM-1999-209579)
def airfoil(name):
    x, up, lo = np.loadtxt(ROOT / f"validation/f8_owra/{name}.txt").T
    fade = np.clip((x - 0.7) / 0.3, 0, 1) * (up[-1] - lo[-1]) / 2    # closes the 0.5%-thick tail to a sharp edge
    return x, up - fade, lo + fade


def oblique_wing(span_scale, chord_scale, pivot_from_nose_of_chord):
    """Unswept wing with its pivot point at (0, 0, 0). Scales of INCH give the wind-tunnel model itself.
    Returns the solid and the highest and lowest point of the root section."""
    root, inner, outer = airfoil("OW_70-10-14"), airfoil("OW_70-10-12"), airfoil("OW_70-10-12")
    wires = []
    for y in (-29.262, -24.873, 0.0, 24.873, 29.262):                # model inches, Table 1 and Figure 2
        a = abs(y); foil = root if a == 0 else inner
        chord = 8.193 if a == 0 else 3.933 if a < 25 else 1.844
        nose = a * math.tan(math.radians(4.0)) - pivot_from_nose_of_chord * 8.193
        rise = a * math.tan(math.radians(0.67)); twist = math.radians(0.0 if a == 0 else -2.0)
        x, up, lo = foil
        def place(z):
            dx, dz = (x - 0.4) * chord, z * chord                     # twist about 40% chord, nose-down is negative
            X = nose + 0.4 * chord + dx * math.cos(twist) + dz * math.sin(twist)
            Z = rise - dx * math.sin(twist) + dz * math.cos(twist)
            return [(p * chord_scale, y * span_scale, q * chord_scale) for p, q in zip(X, Z)]
        wires.append(wire(place(up), place(lo)))
    return loft(wires), root[1].max() * 8.193 * chord_scale, root[2].min() * 8.193 * chord_scale


def shaped_wing(span, area, pivot_from_nose_of_chord, code):
    """The study's oblique wing: one of the published shapes in wing_design.py, with any span and outline area. Pivot at (0, 0, 0), metres."""
    w = wing_design.parts(code); half = 58.524 / 2; brk = 24.873 / half
    ys = [-1, -brk, 0, brk, 1] if w["outline"] == "T" else [-.975, -.93, -.85, -.7, -.5, -.25, 0, .25, .5, .7, .85, .93, .975]      # share of the half-span; the ellipse is cut square at 97.5%
    if w["outline"] == "T" and w["airfoil"] == "SC": ys = [-1, -brk, -.5, 0, .5, brk, 1]
    def chord(y):
        a = abs(y); return math.sqrt(1 - a * a) if w["outline"] == "E" else (np.interp(a, [0, brk, 1], [8.193, 3.933, 1.844]) / 8.193)
    root = float(area / span / (sum((chord(a) + chord(b)) / 2 * (b - a) for a, b in zip(ys, ys[1:])) / 2))
    def foil(y):
        a = abs(y)
        if w["airfoil"] == "OW": x, up, lo = airfoil("OW_70-10-14"); _, u2, l2 = airfoil("OW_70-10-12"); k = min(a / brk, 1.0); return x, up + k * (u2 - up), lo + k * (l2 - lo)
        x, up, lo = airfoil("SC2-0714"); mid, t = (up + lo) / 2, (up - lo) / 2 * np.interp(a, [0, .5, 1], [.12, .10, .08]) / (up - lo).max(); return x, mid + t, mid - t
    wires = []
    for y in ys:
        a, c = abs(y), chord(y) * root; x, up, lo = foil(y); Y = y * span / 2
        nose = a * half * math.tan(math.radians(4.0)) / 8.193 * root if w["outline"] == "T" else 0.25 * (root - c)
        twist = math.radians({"W": -2.0 * min(a / brk, 1.0), "0": 0.0, "F": -0.5 - 1.5 * y}[w["twist"]])                              # right tip (y = +1) is the forward one
        rise = a * half * math.tan(math.radians(0.67)) / 8.193 * root
        def place(z):
            dx, dz = (x - 0.4) * c, z * c
            return list(zip(nose - pivot_from_nose_of_chord * root + 0.4 * c + dx * math.cos(twist) + dz * math.sin(twist), [Y] * len(x), rise - dx * math.sin(twist) + dz * math.cos(twist)))
        wires.append(wire(place(up), place(lo)))
    _, up, lo = foil(0); return loft(wires), up.max() * root, lo.min() * root, root


def swing(wing, sweep_deg, forward_deg, right_deg):
    """Turns the wing about its pivot, right tip forward. The pivot axis may lean forward and to the right."""
    ax = (-math.tan(math.radians(forward_deg)), math.tan(math.radians(right_deg)), 1.0)
    occ.rotate(wing, 0, 0, 0, *ax, math.radians(sweep_deg))


# ---------------------------------------------------------------- F-8 wind-tunnel model
def f8(sweep=0.0, **_):
    # Body outline read from Figure 2 (station, top, bottom, half width), inches. APPROXIMATE: the report gives no sections.
    body = [(0.25, -0.05, -0.65, 0.35), (1.35, 0.40, -1.65, 0.75), (3.5, 1.20, -2.40, 1.25), (5.7, 2.33, -3.00, 1.55),
            (7.8, 2.90, -3.30, 1.80), (10.0, 3.13, -3.43, 2.00), (11.85, 3.14, -3.449, 2.14), (16.0, 3.07, -3.449, 2.36),
            (21.3, 2.80, -3.449, 2.52), (26.7, 2.64, -3.449, 2.62), (32.828, 2.56, -3.44, 2.639), (38.5, 2.53, -3.40, 2.60),
            (45.6, 2.37, -2.91, 2.43), (51.0, 2.00, -2.37, 2.24), (55.677, 1.62, -1.84, 2.05)]
    rings = []
    for s, top, bot, w in body:
        m, h = (top + bot) / 2, (top - bot) / 2; pts = []
        for k in range(24):                                            # rounded-square outline (exponent 2.8)
            c, d = math.cos(2 * math.pi * k / 24), math.sin(2 * math.pi * k / 24)
            pts.append(occ.addPoint(s * INCH, math.copysign(abs(c) ** (2 / 2.8), c) * w * INCH, (m + math.copysign(abs(d) ** (2 / 2.8), d) * h) * INCH))
        rings.append(occ.addCurveLoop([occ.addBSpline(pts + pts[:1])]))
    parts = [v for v in occ.addThruSections(rings, makeSolid=True, makeRuled=False, maxDegree=3) if v[0] == 3]

    def tail(root, tip):                                               # each: nose x, y, z, chord, thickness direction
        ws = []
        for X, Y, Z, C, (ny, nz) in (root, tip):
            side = lambda s: [((X + x * C) * INCH, (Y + s * t * C * ny) * INCH, (Z + s * t * C * nz) * INCH) for x, t in TAIL]
            ws.append(wire(side(1), side(-1)))
        return loft(ws)
    parts += tail((38.491, 0, 0, 13.570, (1, 0)), (38.491 + 12.608 * math.tan(math.radians(50.2)), 0, 12.608, 3.539, (1, 0)))
    for s in (1, -1):
        rise = 9.434 * math.tan(math.radians(6.0))
        parts += tail((43.432, 0, -0.421, 9.396, (0, 1)), (43.432 + 9.434 * math.tan(math.radians(50.0)), s * 9.434, -0.421 + rise, 1.388, (0, 1)))
    wing, _, _ = oblique_wing(INCH, INCH, 0.40)
    swing(wing, sweep, 7.894, 5.0)                                     # the model's tilted pivot axis
    occ.translate(wing, 31.783 * INCH, 0, 3.536 * INCH); wing_box = occ.getBoundingBox(*wing[0])
    post = [(3, occ.addCylinder(31.783 * INCH, 0, 2.0 * INCH, 0, 0, 1.4 * INCH, 0.48 * INCH))]
    size = DESIGN["mesh_sizes_medium_m"]["F8_OWRA"]
    def faces(tags):                                                   # flat rear end: the tunnel's drag assumes outside air pressure there, so it is not counted
        return {t: "BASE" for t in tags if gmsh.model.getType(2, t) == "Plane" and abs(occ.getCenterOfMass(2, t)[0] - 55.677 * INCH) < 1e-3}
    return dict(solid=one(parts + post + wing), half=False, faces=faces, centre=(28 * INCH, 0, 0), far=20 * 55.677 * INCH, sizes=size, wing_faces=faces_inside(wing_box))


# ---------------------------------------------------------------- C608
def faces_inside(box, tol=1e-3):
    """Skin panels lying wholly inside a box (the wing's own box, measured before it is joined to the body). Used for the mesh rule (D16)."""
    def pick(tags):
        return [t for t in tags if all(a >= lo - tol for a, lo in zip(gmsh.model.getBoundingBox(2, t)[:3], box[:3])) and all(a <= hi + tol for a, hi in zip(gmsh.model.getBoundingBox(2, t)[3:], box[3:]))]
    return pick


def c608_wing_faces(tags):
    """The original C608's wing panels: between 12.3 m and 25.5 m from the nose and reaching past the body side (0.52 m from the centreline), not the start of the tail.
    The same region scripts/c608_geometry.py uses to cut the wing away."""
    def wing(t):
        b = gmsh.model.getBoundingBox(2, t); y = max(abs(b[1]), abs(b[4]))
        return b[0] >= 12.3 - 0.1 and b[3] <= 25.5 + 0.1 and y > 0.52 and not (b[3] > 24.5 and y < 1.0)
    return [t for t in tags if wing(t)]


def engine_faces(tags):
    """Names the C608's fan face, exhausts and inside walls (DUCT). Inside walls are not counted as aircraft drag.
    The list of inside panels is in config/engine_panels.json, made by scripts/find_engine_panels.py."""
    names, listed = {}, json.loads((ROOT / "config/engine_panels.json").read_text(encoding="utf-8"))["inside"]
    known = [(np.array(p["centre_m"]), p["area_m2"]) for p in listed] + [(np.array(p["centre_m"]) * [1, 0, 1], 2 * p["area_m2"]) for p in listed if p["centre_m"][1] > 1e-3]      # a left and right panel may be merged into one
    for t in tags:
        c = np.array(occ.getCenterOfMass(2, t)); a = occ.getMass(2, t)
        if gmsh.model.getType(2, t) == "Plane" and abs(a - 0.487) < 0.01:
            if abs(c[0] - 23.90) < 0.05: names[t] = "FAN_FACE"; continue
            if abs(c[0] - 26.42) < 0.05: names[t] = "ENGINE_EXHAUST"; continue
        if gmsh.model.getType(2, t) == "Plane" and abs(c[0] - 27.013) < 0.02 and abs(c[2] + 0.55) < 0.05: names[t] = "BYPASS_EXHAUST"; continue
        if any(np.abs(c - q).max() < 0.004 and abs(a - k) < 0.002 for q, k in known): names[t] = "DUCT"
    total = lambda n: sum(occ.getMass(2, t) for t, k in names.items() if k == n); want = sum(p["area_m2"] for p in listed)
    assert abs(total("DUCT") / want - 1) < 0.002 and abs(total("BYPASS_EXHAUST") - 0.0179) < 0.001 and total("FAN_FACE") and total("ENGINE_EXHAUST"), f"engine panels not all found: inside area {total('DUCT'):.4f}, expected {want:.4f}"
    return names


def c608_baseline(**_):
    halves = occ.importShapes(str(ROOT / "geometry/c608_boomworkshop_v5_whole.stp"))
    return dict(solid=one(halves), half=False, centre=(14.3, 0, 0), far=20 * 28.6, sizes=DESIGN["mesh_sizes_medium_m"]["C608"], faces=engine_faces, wing_faces=c608_wing_faces)


def streamlined_mount(xp, low, high, root, pivot_pct, wing):
    """The teardrop strut between body and wing (D4). Symmetric NACA four-digit section, widest at the pivot (30% of its length), fixed to the body and in line with the flight; the wing turns underneath it.
    Its lower end follows the wing's top surface, a little inside the wing, so nothing hangs in the air at any sweep, twist or mounting angle."""
    s = DESIGN["oblique_wing"]["strut"]; width = min(s["width_fraction_of_root_chord"] * root, s["width_limit_m"])
    length = min(s["length_over_width"] * width, s["rear_end_limit_fraction"] * pivot_pct / 100 * root / 0.7)      # 70% of the strut lies behind the pivot; it must end before the wing's back edge
    x = (1 - np.cos(np.linspace(0, np.pi, 41))) / 2; y = 5 * width * (.2969 * np.sqrt(x) - .1260 * x - .3516 * x**2 + .2843 * x**3 - .1036 * x**4); X = xp + (x - 0.3) * length      # NACA four-digit thickness, closed back edge
    nose, back = occ.addPoint(X[0], 0, low), occ.addPoint(X[-1], 0, low)
    side = lambda k: occ.addSpline([nose] + [occ.addPoint(a, k * b, low) for a, b in zip(X[1:-1], y[1:-1])] + [back])
    block = [t for t in occ.extrude([(2, occ.addPlaneSurface([occ.addCurveLoop([side(1), side(-1)])]))], 0, 0, high - low) if t[0] == 3]
    lowered = occ.copy(wing); occ.translate(lowered, 0, 0, -s["depth_in_wing_fraction_of_root_chord"] * root); pieces = [t for t in occ.cut(block, lowered)[0] if t[0] == 3]
    assert len(pieces) == 2, f"the strut reaches past the edge of the wing ({len(pieces)} pieces)"
    pieces.sort(key=lambda t: occ.getCenterOfMass(*t)[2]); occ.remove(pieces[:1], recursive=True); return pieces[1:]


def c608_oblique(sweep, aspect_ratio, pivot_pct, position=None, wing=wing_design.START, open_gap=False, **_):
    d = DESIGN["oblique_wing"]; position = position or d["position"]; code = wing; mount = math.radians(wing_design.parts(code)["mount"])
    body = occ.importShapes(str(ROOT / "geometry/c608_body_no_wing.step"))
    plan = d["wetted_area_m2"] / 2.02                                   # first guess of the outline area, then corrected with the wing's real skin
    for _ in range(4):
        span = math.sqrt(aspect_ratio * plan)
        wing, top, bottom, root = shaped_wing(span, plan, 1 - pivot_pct / 100, code)  # pivot is given from the trailing edge
        occ.synchronize(); skin = sum(occ.getMass(2, t) for _, t in gmsh.model.getBoundary(wing, oriented=False))
        if abs(skin / d["wetted_area_m2"] - 1) < 1e-4: break
        occ.remove(wing, recursive=True); plan *= d["wetted_area_m2"] / skin
    else: raise AssertionError("wing skin area did not settle")
    gap = min(d["gap_to_body_fraction_of_root_chord"] * root, d["gap_limit_m"]); xp = d["pivot_station_m_from_nose"]
    wing_volume = occ.getMass(*wing[0]); swing(wing, sweep, *d["pivot_tilt_deg"])
    # body surface height over the wing's footprint on the body
    box = occ.getBoundingBox(*wing[0]); probe = []
    reach = root * max(pivot_pct, 100 - pivot_pct) / 100 / math.cos(math.radians(sweep))
    if mount: occ.rotate(wing, 0, 0, 0, 0, 1, 0, mount); gap += reach * math.tan(abs(mount))      # nose-up; room so the turned wing still clears the body
    occ.synchronize()
    for _, t in gmsh.model.getBoundary(body, oriented=False):
        b = gmsh.model.getParametrizationBounds(2, t)
        uv = [v for u in np.linspace(b[0][0], b[1][0], 9) for w in np.linspace(b[0][1], b[1][1], 9) for v in (u, w)]
        probe.append(np.array(gmsh.model.getValue(2, t, uv)).reshape(-1, 3))
    P = np.vstack(probe); P = P[(np.abs(P[:, 0] - xp) < reach) & (np.abs(P[:, 1]) < 0.6)]
    if position == "below": z = P[:, 2].min() - gap - top; post = (z + (top + bottom) / 2, P[:, 2].min() + 0.25)
    else: z = P[:, 2].max() + gap - bottom; post = (P[np.abs(P[:, 0] - xp) < 0.6][:, 2].max() - 0.25, z + (top + bottom) / 2)
    occ.translate(wing, xp, 0, z)
    wing_box = occ.getBoundingBox(*wing[0])
    if open_gap or position != "below": stem = [(3, occ.addCylinder(xp, 0, post[0], 0, 0, post[1] - post[0], min(0.48 / 8.193 * root, d["post_radius_limit_m"])))]      # open-gap controls (D23): only a round post
    else: stem = streamlined_mount(xp, wing_box[2] - 0.5, post[1], root, pivot_pct, wing)
    return dict(solid=one(body + stem + wing), half=False, centre=(14.3, 0, 0), far=20 * 28.6, faces=engine_faces, wing_faces=faces_inside(wing_box),
                sizes=DESIGN["mesh_sizes_medium_m"]["C608"], info=dict(wing=code, mount="round post, open gap" if open_gap else "streamlined strut", mount_deg=math.degrees(mount), span_m=round(span, 3), wing_wetted_area_m2=round(skin, 3), wing_outline_area_m2=round(plan, 3), wing_volume_m3=round(wing_volume, 3), root_chord_m=round(root, 3), wing_height_m=round(float(z), 3)))
