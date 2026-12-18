"""Gives RCAIDE its lift and drag from a plain-text SU2 table.

No RCAIDE file is changed. The mission solver asks for lift and drag at a Mach
number and angle of attack; this class looks them up and returns them.

Table columns (CSV): mach, alpha_deg, CL, CD   (whole aircraft, vehicle.reference_area)
Between table points: straight-line interpolation.
Outside the table: NaN (no answer). It never extrapolates.
"""
import csv
import numpy as np
from scipy.interpolate import RegularGridInterpolator
from RCAIDE.Framework.Analyses.Aerodynamics import Aerodynamics
from RCAIDE.Framework.Analyses import Process


def read_table(path):
    with open(path, encoding="utf-8", newline="") as f:
        rows = [{k: float(v) for k, v in r.items()} for r in csv.DictReader(f)]
    machs = sorted({r["mach"] for r in rows})
    alphas = sorted({r["alpha_deg"] for r in rows})
    lookup = {(r["mach"], r["alpha_deg"]): r for r in rows}
    if len(rows) != len(lookup) or len(lookup) != len(machs) * len(alphas):
        raise ValueError("Table must have exactly one row for every Mach/angle pair")
    grid = lambda name: np.array([[lookup[(m, a)][name] for a in alphas] for m in machs])
    return np.array(machs), np.array(alphas), grid("CL"), grid("CD")


class SU2TableAerodynamics(Aerodynamics):
    def __defaults__(self):
        self.tag = "aerodynamics"
        self.process = Process()      # RCAIDE looks for this; it stays empty
        self.table_file = None
        self.lift_lookup = None
        self.drag_lookup = None

    def initialize(self, vehicle, **unused):
        machs, alphas, CL, CD = read_table(self.table_file)
        opts = dict(method="linear", bounds_error=False, fill_value=np.nan)
        self.lift_lookup = RegularGridInterpolator((machs, alphas), CL, **opts)
        self.drag_lookup = RegularGridInterpolator((machs, alphas), CD, **opts)

    def evaluate(self, segment, vehicle):
        c = segment.state.conditions
        mach = c.freestream.mach_number[:, 0]
        alpha_deg = np.degrees(c.aerodynamics.angles.alpha[:, 0])
        points = np.column_stack([mach, alpha_deg])
        c.aerodynamics.coefficients.lift.total = self.lift_lookup(points)[:, None]
        c.aerodynamics.coefficients.drag.total = self.drag_lookup(points)[:, None]
        for name in ("Y", "L", "M", "N"):     # side force and moments: not modelled
            c.static_stability.coefficients[name] = np.zeros((len(mach), 1))
