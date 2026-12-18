"""Finds places where a skin mesh cuts through itself. Called by make_mesh.py when 3-D meshing fails."""
import numpy as np


def crossings(P, tri):
    """Centre points of skin edges that pierce a triangle they do not belong to, with the triangle numbers."""
    c = P[tri].mean(1); size = np.linalg.norm(P[tri] - c[:, None], axis=2).max(1)
    order = {}; h = 2 * np.percentile(size, 99.5)
    for i, key in enumerate(map(tuple, np.floor(c / h).astype(int))): order.setdefault(key, []).append(i)
    hits = []
    for (a, b, d), mine in order.items():
        near = [j for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1) for j in order.get((a + x, b + y, d + z), [])]
        M, Q = np.array(mine), np.array(near); T = P[tri[Q]]
        for e in ((0, 1), (1, 2), (2, 0)):
            for m in M:
                p, q = tri[m, e[0]], tri[m, e[1]]
                if p > q: continue
                free = ~((tri[Q] == p) | (tri[Q] == q)).any(1); V = T[free]
                if not len(V): continue
                o, r = P[p], P[q] - P[p]; e1, e2 = V[:, 1] - V[:, 0], V[:, 2] - V[:, 0]
                h1 = np.cross(r, e2); det = np.einsum("ij,ij->i", e1, h1); good = np.abs(det) > 1e-14
                with np.errstate(all="ignore"):
                    s = o - V[:, 0]; u = np.einsum("ij,ij->i", s, h1) / det; g = np.cross(s, e1)
                    v = g @ r / det; t = np.einsum("ij,ij->i", e2, g) / det
                ok = good & (u > 1e-9) & (v > 1e-9) & (u + v < 1 - 1e-9) & (t > 1e-9) & (t < 1 - 1e-9)
                for j in Q[free][ok]: hits.append((m, j, *(P[p] + r / 2)))
    return hits
