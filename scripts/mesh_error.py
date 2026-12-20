"""How far could a result be off because the mesh has a limited number of cells?

Method: Eça, L., & Hoekstra, M. (2014). A procedure for the estimation of the numerical uncertainty of CFD calculations based on grid refinement studies.
Journal of Computational Physics, 262, 104-130. https://doi.org/10.1016/j.jcp.2014.01.006      The steps below follow Appendix A (p. 125) and Appendix B (pp. 126-128).

  1. Fit  result = exact + a h^p  through 4 or more meshes by least squares, once with equal weights and once with more weight on fine meshes (h = cell size).
     If p is between 0.5 and 2, use the best such fit. If p is above 2, fit h and h^2 instead. If p is below 0.5 or cannot be found (zig-zag), fit h, h^2 and (h with h^2).
     "Best" = smallest standard deviation of the fit, s.
  2. Data range D = (largest result - smallest result) / (number of meshes - 1).
  3. Safety factor F = 1.25 if 0.5 <= p < 2.1 and s < D, otherwise 3.
  4. Uncertainty U = F e + s + |result - fit|  if s < D,  otherwise 3 (s / D) (e + s + |result - fit|).     e = the fitted error of that mesh.
The exact answer should lie within result +- U with 95% coverage (p. 108, Eq. 18).

Usage: python scripts/mesh_error.py      checks the script with made-up results whose exact answer is known"""
import sys
import numpy as np


def _linear(h, f, w, powers):
    """Weighted least squares for  f = f0 + sum(a_k h^k).  Returns the fitted error of each mesh, the fit, and the standard deviation with the paper's n x w weights."""
    M = np.column_stack([np.ones_like(h)] + [h ** k for k in powers]); r = np.sqrt(w); x = np.linalg.lstsq(M * r[:, None], f * r, rcond=None)[0]; fit = M @ x
    free = len(h) - len(x); return fit - x[0], fit, x[0], lambda less=0: float(np.sqrt((len(h) * w * (f - fit) ** 2).sum() / (free - less)))


def _power(h, f, w):
    """The same with an unknown power p: tries every p and refines the best one. Returns None if the best p is not above zero."""
    miss = lambda p: float((w * (f - _linear(h, f, w, [p])[1]) ** 2).sum()); grid = np.concatenate([np.arange(-10, -0.01, 0.05), np.arange(0.05, 10.001, 0.05)]); p = float(min(grid, key=miss))
    if p <= 0: return None
    step = 0.05
    while step > 1e-9: p = min((q for q in (p - step, p, p + step) if q > 0), key=miss); step *= 0.5
    e, fit, f0, dev = _linear(h, f, w, [p]); return dict(p=p, error=e, fit=fit, exact=f0, s=dev(1), kind="power p")


def uncertainty(results, cells):
    """results and cells: one value for each mesh, in any order, 4 or more. Returns U for every mesh in the same order, and how it was found."""
    f, h = np.array(results, float), np.array(cells, float) ** (-1 / 3); assert len(f) == len(h) >= 4, "Eca and Hoekstra (2014) ask for 4 or more meshes"; h = h / h.min(); n = len(h)
    D = float(np.ptp(f)) / (n - 1)
    if D == 0: return dict(U=np.zeros(n), p=None, kind="all equal", s=0.0, D=0.0, F=1.25, exact=float(f[0]), good=True)
    weights = {"equal": np.full(n, 1 / n), "fine": (1 / h) / (1 / h).sum()}
    powers = [q for q in (_power(h, f, w) for w in weights.values()) if q]; inside = [q for q in powers if 0.5 <= q["p"] <= 2]; p = min(powers, key=lambda q: q["s"])["p"] if powers else None
    if inside: best = min(inside, key=lambda q: q["s"]); p = best["p"]
    else:
        tries = []
        for ks in ([1], [2]) if p is not None and p > 2 else ([1], [2], [1, 2]):
            for w in weights.values(): e, fit, f0, dev = _linear(h, f, w, ks); tries.append(dict(error=e, fit=fit, exact=f0, s=dev(), kind=" + ".join("h" if k == 1 else "h^2" for k in ks)))
        best = min(tries, key=lambda q: q["s"])
    good = best["s"] < D; F = 1.25 if p is not None and 0.5 <= p < 2.1 and good else 3.0; parts = np.abs(best["error"]), best["s"], np.abs(f - best["fit"])
    U = F * parts[0] + parts[1] + parts[2] if good else 3 * best["s"] / D * sum(parts)
    return dict(U=U, p=p, kind=best["kind"], s=best["s"], D=D, F=F, exact=float(best["exact"]), good=good)


def lines(name, results, levels, cells, which, limit):
    """Report lines for one quantity: [check, value, limit, result]. which = the mesh that is judged."""
    u = uncertainty(results, cells); i = levels.index(which); share = float(u["U"][i] / abs(results[i]))
    return share, [[f"{name} " + " / ".join(levels), " / ".join(f"{x:.6f}" for x in results), "information", ""], [f"{name} observed order p", "none" if u["p"] is None else round(u["p"], 3), "information", ""],
                   [f"{name} fit used", u["kind"], "information", ""], [f"{name} scatter smaller than the data range", "yes" if u["good"] else "no", "information", ""], [f"{name} safety factor", u["F"], "information", ""],
                   [f"{name} {which}-mesh uncertainty (95%)", f"{100 * share:.2f}%", f"{100 * limit:g}% or less", "PASS" if share <= limit else "FAIL"]]


if __name__ == "__main__":
    cells = np.array([0.2, 0.32, 0.52, 1.38, 3.75]) * 1e6; h = cells ** (-1 / 3); h /= h.min(); bad = 0

    def check(what, ok): global bad; bad += not ok; print("PASS" if ok else "FAIL", what)
    for p in (0.8, 1.5, 2.0):                                                # perfect data: the paper says the method becomes the Grid Convergence Index, 1.25 x error
        u = uncertainty(0.28 + 0.004 * h ** p, cells); check(f"perfect data of order {p}: p = {u['p']:.4f}, U = 1.25 x true error, exact answer {u['exact']:.6f}", abs(u["p"] - p) < 1e-3 and np.allclose(u["U"], 1.25 * 0.004 * h ** p, rtol=1e-3) and abs(u["exact"] - 0.28) < 1e-5)
    u = uncertainty(0.28 + 0.004 * h ** 3, cells); check(f"order 3 is above 2: uses {u['kind']} and safety factor {u['F']:g}", u["kind"] in ("h", "h^2") and u["F"] == 3)
    u = uncertainty(0.28 + 0.02 * h - 0.005 * h ** 2, cells); check(f"results that turn around: uses {u['kind']}, exact answer {u['exact']:.5f}", u["kind"] == "h + h^2" and abs(u["exact"] - 0.28) < 1e-6)
    rng = np.random.default_rng(1); inside = total = 0
    for _ in range(400):
        p = rng.uniform(1, 2); f = 0.28 + 0.004 * h ** p * (1 + rng.normal(0, 0.1, 5)); u = uncertainty(f, cells); inside += (np.abs(f - 0.28) <= u["U"]).sum(); total += 5
    print(f"INFO 400 noisy sets: the exact answer is inside the range in {100 * inside / total:.1f}% of cases (95% is the paper's aim. A larger sample gave 95.7% to 100%, see docs/18)")
    try: uncertainty([1, 2, 3], [1, 2, 3]); check("three meshes are refused", False)
    except AssertionError: check("three meshes are refused", True)
    print("MESH ERROR METHOD:", "FAIL" if bad else "PASS"); sys.exit(bool(bad))
