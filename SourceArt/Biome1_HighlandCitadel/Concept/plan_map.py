"""Top-down plan of the concept world: shaded relief, box footprints, river, and view cones.

python plan_map.py out.png [x0 y0 x1 y1 [px_per_m]]
Boxes are red (houses grey-red, landmarks bright), cameras yellow with their view cone.
"""
import math
import sys

import numpy as np

sys.path.insert(0, ".")
import concept_world as W  # noqa: E402
import concept_layout as L  # noqa: E402
from img import write_png, relief  # noqa: E402


def main():
    out = sys.argv[1]
    x0, y0, x1, y1 = (float(a) for a in sys.argv[2:6]) if len(sys.argv) > 5 else (750, 550, 1500, 1800)
    s = float(sys.argv[6]) if len(sys.argv) > 6 else 1.0
    nx, ny = int((x1 - x0) * s), int((y1 - y0) * s)
    xs = x0 + (np.arange(nx) + 0.5) / s
    ys = y1 - (np.arange(ny) + 0.5) / s
    X, Y = np.meshgrid(xs, ys)
    H = W.height(X, Y)
    img = relief(H, 1 / s, zmin=0, zmax=900)
    # contour lines every 25 m
    c = np.floor(H / 25)
    edge = (np.abs(np.diff(c, axis=0, prepend=c[:1])) + np.abs(np.diff(c, axis=1, prepend=c[:, :1]))) > 0
    img[edge] *= 0.6

    def to_px(x, y):
        return (x - x0) * s, (y1 - y) * s

    def fill_poly(pts, col, alpha=1.0):
        P = np.array([to_px(*p) for p in pts])
        mnx, mny = np.floor(P.min(0)).astype(int)
        mxx, mxy = np.ceil(P.max(0)).astype(int)
        mnx, mny = max(mnx, 0), max(mny, 0)
        mxx, mxy = min(mxx, nx - 1), min(mxy, ny - 1)
        if mnx > mxx or mny > mxy:
            return
        gx, gy = np.meshgrid(np.arange(mnx, mxx + 1) + 0.5, np.arange(mny, mxy + 1) + 0.5)
        inside = np.ones(gx.shape, bool)
        for (ax, ay), (bx, by) in zip(P, np.roll(P, -1, 0)):
            inside &= (bx - ax) * (gy - ay) - (by - ay) * (gx - ax) >= 0
        inside2 = np.ones(gx.shape, bool)
        for (ax, ay), (bx, by) in zip(P, np.roll(P, -1, 0)):
            inside2 &= (bx - ax) * (gy - ay) - (by - ay) * (gx - ax) <= 0
        m = inside | inside2
        sub = img[mny:mxy + 1, mnx:mxx + 1]
        sub[m] = sub[m] * (1 - alpha) + np.array(col) * alpha

    def line(p, q, col, w=1.0):
        n = int(max(abs(q[0] - p[0]), abs(q[1] - p[1])) * s * 2) + 2
        for t in np.linspace(0, 1, n):
            u, v = to_px(p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
            r = max(int(w), 0)
            iu, iv = int(u), int(v)
            if not (0 <= iu < nx and 0 <= iv < ny):
                continue
            img[max(iv - r, 0):min(iv + r + 1, ny), max(iu - r, 0):min(iu + r + 1, nx)] = col

    for b in L.BOXES:
        cx, cy = b["c"]
        sz = b["size"]
        sx, sy = sz[0], sz[1]
        a = math.radians(b["yaw"])
        ca, sa = math.cos(a), math.sin(a)
        corners = [(cx + ca * u - sa * v, cy + sa * u + ca * v)
                   for u, v in ((-sx / 2, -sy / 2), (sx / 2, -sy / 2), (sx / 2, sy / 2), (-sx / 2, sy / 2))]
        col = (0.95, 0.2, 0.15) if b.get("always") else (0.75, 0.45, 0.4)
        if "zc" in b:
            col = (0.3, 0.6, 1.0)
        fill_poly(corners, col, 0.85)
    for p, q in zip(W.RIVER, W.RIVER[1:]):
        line(p[:2], q[:2], (0.1, 0.4, 0.95), 1)
    for k, V in W.VIEWS.items():
        ex, ey = V["eye"][:2]
        yaw = math.radians(V["yaw"])
        hf = math.radians(V["fov"] / 2)
        for d in (-hf, 0, hf):
            line((ex, ey), (ex + 400 * math.cos(yaw + d), ey + 400 * math.sin(yaw + d)),
                 (1, 0.9, 0.1) if d == 0 else (0.9, 0.8, 0.2), 0)
        line((ex - 4, ey), (ex + 4, ey), (1, 1, 0), 2)
    write_png(out, img)
    print("plan", out, img.shape)


main()
