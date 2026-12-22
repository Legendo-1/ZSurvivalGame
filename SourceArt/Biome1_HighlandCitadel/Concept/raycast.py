"""What does a concept camera see at a pixel?  python raycast.py <view> u,v [u,v ...]   (u, v in 0..1 of the painting)
Marches the ray over concept_world.height (terrain only, no greybox) and prints the first hit."""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import concept_world as W  # noqa: E402


def eye_of(V):
    x, y, z = V["eye"]
    if z is None:
        z = float(W.height(np.array([x]), np.array([y]))[0]) + 1.7
    return np.array([x, y, z], float)


def ray(V, u, v):
    """Direction for painting pixel (u, v): level camera, horizontal fov, vertical lens shift."""
    f = 0.5 / math.tan(math.radians(V["fov"]) / 2)            # in units of image width
    a = 768 / 1376
    px = (u - 0.5)
    py = (0.5 - v) * a + V.get("shift", 0.0)                  # shift moves the frame up
    yaw = math.radians(V["yaw"])
    fwd = np.array([math.cos(yaw), math.sin(yaw), 0.0])
    right = np.array([math.sin(yaw), -math.cos(yaw), 0.0])
    d = f * fwd + px * right + np.array([0, 0, py])
    return d / np.linalg.norm(d)


def hit(V, u, v, far=30000.0):
    e = eye_of(V)
    d = ray(V, u, v)
    t = np.concatenate([np.arange(1, 400, 0.5), np.arange(400, 3000, 2.0), np.arange(3000, far, 20.0)])
    P = e[None] + t[:, None] * d[None]
    g = W.height(P[:, 0], P[:, 1])
    below = np.nonzero(P[:, 2] <= g)[0]
    if not len(below):
        return None
    i = below[0]
    return P[i], t[i]


if __name__ == "__main__":
    V = W.VIEWS[sys.argv[1]]
    print("eye", eye_of(V).round(1))
    for a in sys.argv[2:]:
        u, v = map(float, a.split(","))
        r = hit(V, u, v)
        print(f"u {u:.3f} v {v:.3f}:", "sky" if r is None else f"hit ({r[0][0]:.0f}, {r[0][1]:.0f}, {r[0][2]:.0f}) at {r[1]:.0f} m")


def skyline(V, u, lo=-0.3, hi=1.0, it=14):
    """Topmost v at column u where terrain is hit (binary search; assumes sky above, ground below)."""
    if hit(V, u, lo) is not None:
        return lo, hit(V, u, lo)
    for _ in range(it):
        mid = (lo + hi) / 2
        if hit(V, u, mid) is None:
            lo = mid
        else:
            hi = mid
    return hi, hit(V, u, hi)
