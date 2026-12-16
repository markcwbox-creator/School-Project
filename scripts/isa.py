"""
isa.py - International Standard Atmosphere (ISA / US Standard Atmosphere 1976, 0-32 km)
plus the flow numbers every later step needs (speed of sound, Reynolds number,
first-cell height for a RANS mesh).

FEEDS INTO:
  * SU2 config files  -> FREESTREAM_PRESSURE, FREESTREAM_TEMPERATURE, MACH_NUMBER
  * Gmsh RANS meshes  -> first-layer height (from target y+)
  * friction-drag estimate -> Reynolds number
  * mission integrator / JSBSim cross-check (JSBSim has the same atmosphere built in)

Usage examples (run from the repo root):
  python scripts/isa.py --alt 16800 --mach 1.4 --length 1.0
  python scripts/isa.py --table            # prints every flight condition in config/study.json
"""
import argparse
import json
import math
from pathlib import Path

# ---- ISA constants (ICAO Doc 7488 / US Std. Atm. 1976) ----
G0 = 9.80665          # m/s^2
R_AIR = 287.05287     # J/(kg K)
GAMMA = 1.4
R_EARTH = 6356766.0   # m, used for geometric -> geopotential altitude
# Layers: (base geopotential altitude m, base temperature K, lapse rate K/m)
LAYERS = [(0.0, 288.15, -0.0065),
          (11000.0, 216.65, 0.0),
          (20000.0, 216.65, 0.0010),
          (32000.0, 228.65, None)]   # top of the model
P0 = 101325.0


def isa(h_geometric_m):
    """Return T [K], p [Pa], rho [kg/m^3], a [m/s], mu [Pa s] at geometric altitude h."""
    if not 0.0 <= h_geometric_m <= 32000.0:
        raise ValueError("this ISA implementation covers 0-32 km only")
    H = R_EARTH * h_geometric_m / (R_EARTH + h_geometric_m)   # geopotential altitude
    T, p = LAYERS[0][1], P0
    for (Hb, Tb, L), (Hn, _, _) in zip(LAYERS[:-1], LAYERS[1:]):
        top = min(H, Hn)
        if L == 0.0:
            T = Tb
            p = p * math.exp(-G0 * (top - Hb) / (R_AIR * Tb))
        else:
            T = Tb + L * (top - Hb)
            p = p * (T / Tb) ** (-G0 / (L * R_AIR))
        if H <= Hn:
            break
    rho = p / (R_AIR * T)
    a = math.sqrt(GAMMA * R_AIR * T)
    mu = 1.458e-6 * T ** 1.5 / (T + 110.4)        # Sutherland's law
    return T, p, rho, a, mu


def flow(h_m, mach, length_m=1.0, y_plus=1.0):
    """Flow quantities for one flight condition and a reference length."""
    T, p, rho, a, mu = isa(h_m)
    V = mach * a
    re = rho * V * length_m / mu
    # Flat-plate turbulent skin friction (Schlichting) -> wall shear -> first cell height.
    # This is an ESTIMATE for sizing the mesh; check the real y+ in SU2 output afterwards.
    cf = (2.0 * math.log10(re) - 0.65) ** -2.3
    tau_w = 0.5 * cf * rho * V ** 2
    u_tau = math.sqrt(tau_w / rho)
    y1 = y_plus * mu / (rho * u_tau)
    delta = 0.37 * length_m / re ** 0.2           # turbulent boundary-layer thickness estimate
    q = 0.5 * rho * V ** 2
    return dict(alt_m=h_m, mach=mach, T_K=T, p_Pa=p, rho=rho, a_ms=a, V_ms=V,
                V_kmh=V * 3.6, q_Pa=q, mu=mu, Re=re, Re_per_m=re / length_m,
                first_cell_m=y1, bl_thickness_m=delta)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--alt", type=float, help="geometric altitude [m]")
    ap.add_argument("--mach", type=float)
    ap.add_argument("--length", type=float, default=1.0, help="reference length for Re [m]")
    ap.add_argument("--yplus", type=float, default=1.0)
    ap.add_argument("--table", action="store_true", help="print all conditions from config/study.json")
    args = ap.parse_args()

    if args.table:
        study = json.loads((Path(__file__).resolve().parent.parent / "config" / "study.json").read_text())
        L = study["reference"]["length_m"]["value"] or 1.0
        print(f"{'alt m':>7} {'Mach':>5} {'T K':>7} {'p Pa':>9} {'V km/h':>7} {'Re (L=%.2fm)' % L:>14} {'y1 m (y+=1)':>12}")
        for c in study["flight_conditions"]:
            f = flow(c["alt_m"], c["mach"], L)
            print(f"{f['alt_m']:7.0f} {f['mach']:5.2f} {f['T_K']:7.2f} {f['p_Pa']:9.1f} {f['V_kmh']:7.0f} "
                  f"{f['Re']:14.3e} {f['first_cell_m']:12.3e}")
        return
    if args.alt is None or args.mach is None:
        ap.error("give --alt and --mach, or --table")
    for k, v in flow(args.alt, args.mach, args.length, args.yplus).items():
        print(f"{k:>15} = {v:.6g}")


if __name__ == "__main__":
    main()
