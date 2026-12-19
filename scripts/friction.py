"""Friction drag of a smooth, fully turbulent skin. Added to SU2's friction-free drag.

Flat plate, Van Driest II method, which NASA recommends (Hopkins, 1972, NASA TN D-6945). The equations are on pp. 2-3 of that report
and, step by step, in a free course text:
Mason, W. H., Applied Computational Aerodynamics, Appendix D, pp. D-33 to D-35. https://archive.aoe.vt.edu/mason/Mason_f/CAtxtAppD5.pdf
"""
import math


def viscosity(T): return 1.716e-5 * (T / 273.15) ** 1.5 * (273.15 + 110.4) / (T + 110.4)      # Sutherland


def coefficient(mach, T, reynolds):
    """Average friction coefficient of one side of a smooth, insulated flat plate, based on the undisturbed air. Symbols as in Mason, p. D-34."""
    m = 0.2 * mach ** 2; r = 0.88; F = 1 + r * m                     # F = wall temperature / air temperature
    if mach > 0.1:
        A = math.sqrt(r * m / F); B = (1 + r * m - F) / F; root = math.sqrt(4 * A * A + B * B)
        Fc = r * m / (math.asin((2 * A * A - B) / root) + math.asin(B / root)) ** 2
    else: Fc = ((1 + math.sqrt(F)) / 2) ** 2
    x = reynolds * viscosity(T) / viscosity(T * F) / Fc; c = 0.074 / x ** 0.2
    for _ in range(200): c = (0.242 / math.log10(x * c)) ** 2         # solves 0.242 / sqrt(c) = log10(x c)
    return c / Fc


def simple_check(mach, T, reynolds):
    """A second, independent formula (Prandtl-Schlichting with Eckert's reference temperature). Only used to check the method above."""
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
    worst = max(abs(coefficient(M, T, R) / simple_check(M, T, R) - 1) for M, T in ((0, 288.15), (0.5, 268.7), (0.9, 216.65), (1.4, 216.65)) for R in (3e6, 1e7, 3e7, 1e8))
    print(f"largest difference from a second formula, Mach 0 to 1.4: {100 * worst:.1f}% (limit 3%)"); assert worst < 0.03
    r = coefficient(2.0, 216.65, 1e7) / coefficient(0.0, 288.15, 1e7); print("Mach 2 / Mach 0 ratio:", round(r, 3), "(published charts: about 0.75)"); assert 0.70 < r < 0.80
