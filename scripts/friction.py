"""Friction drag of a smooth, fully turbulent skin. Added to SU2's friction-free drag.

Flat plate, Prandtl-Schlichting formula, with Eckert's reference temperature for compressibility (White, Viscous Fluid Flow).
"""
import math


def viscosity(T): return 1.716e-5 * (T / 273.15) ** 1.5 * (273.15 + 110.4) / (T + 110.4)      # Sutherland


def coefficient(mach, T, reynolds):
    """Average friction coefficient, based on the undisturbed air. reynolds uses the same air."""
    wall = 1 + 0.72 ** (1 / 3) * 0.2 * mach ** 2                                                # insulated wall temperature / air temperature
    t = 0.5 * (1 + wall) + 0.22 * (wall - 1)                                                    # Eckert reference temperature / air temperature
    re = reynolds / t * viscosity(T) / viscosity(T * t)
    return 0.455 / math.log10(re) ** 2.58 / t


def drag_coefficient(parts, mach, T, reynolds_per_m, reference_area, sweep_deg=0.0):
    total = 0.0
    for p in parts:
        length = p["length_m"] / (math.cos(math.radians(sweep_deg)) if p["part"] == "wing" else 1.0)   # air crosses a swept wing at a slant
        total += coefficient(mach, T, reynolds_per_m * length) * p["skin_m2"] / reference_area
    return total


if __name__ == "__main__":
    c = coefficient(0.0, 288.15, 1e7); print("Cf at Re 10 million, Mach 0:", round(c, 5), "(standard chart value: 0.0030)"); assert abs(c - 0.0030) < 0.00005
    r = coefficient(2.0, 216.65, 1e7) / c; print("Mach 2 / Mach 0 ratio:", round(r, 3), "(published charts: about 0.75)"); assert 0.70 < r < 0.80
