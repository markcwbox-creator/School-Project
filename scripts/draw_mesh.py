"""Draws the aircraft skin of a mesh from the top, front and side, so a person can check the shape.
Usage: python scripts/draw_mesh.py meshes/<name>.su2  ->  meshes/<name>.png"""
import sys
import numpy as np
from PIL import Image, ImageDraw

COLOUR = {"BODY": (120, 150, 190), "DUCT": (230, 190, 60), "FAN_FACE": (210, 60, 50), "ENGINE_EXHAUST": (240, 120, 30), "BYPASS_EXHAUST": (160, 60, 160)}
lines = open(sys.argv[1]).read().split("\n")
i = next(k for k, l in enumerate(lines) if l.startswith("NPOIN")); n = int(lines[i].split("=")[1].split()[0])
P = np.array([l.split()[:3] for l in lines[i + 1:i + 1 + n]], float); T, C = [], []
for k, l in enumerate(lines):
    if l.startswith("MARKER_TAG") and (name := l.split("=")[1].strip()) in COLOUR:
        m = int(lines[k + 1].split("=")[1]); e = np.array([x.split()[1:4] for x in lines[k + 2:k + 2 + m]], int)
        T.append(P[e]); C += [COLOUR[name]] * m
T, C = np.vstack(T), np.array(C); N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); N /= np.linalg.norm(N, axis=1)[:, None]
lo, hi = T.reshape(-1, 3).min(0), T.reshape(-1, 3).max(0); k = 1300 / max(hi - lo); views = []
for a, b, depth, sign in ((0, 1, 2, 1), (0, 1, 2, -1), (0, 2, 1, 1), (1, 2, 0, -1)):     # top, bottom, side, front
    im = Image.new("RGB", (int((hi[a] - lo[a]) * k) + 20, int((hi[b] - lo[b]) * k) + 20), "white"); d = ImageDraw.Draw(im)
    for t in np.argsort(sign * T[:, :, depth].mean(1)):
        d.polygon([((p[a] - lo[a]) * k + 10, (hi[b] - p[b]) * k + 10) for p in T[t]], fill=tuple((C[t] * (0.4 + 0.6 * abs(N[t, depth]))).astype(int)))
    views.append(im)
W, H = max(v.width for v in views), sum(v.height for v in views); sheet = Image.new("RGB", (W, H), "white"); y = 0
for v in views: sheet.paste(v, (0, y)); y += v.height
sheet.save(sys.argv[1].replace(".su2", ".png"))
