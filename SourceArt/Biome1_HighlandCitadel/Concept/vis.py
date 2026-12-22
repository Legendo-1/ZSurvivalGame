"""python vis.py <view> x,y,z ... : is each point hidden from the concept camera by terrain? (and where it is in frame)"""
import math
import sys
import numpy as np
from raycast import W, eye_of


def seen(V, p, margin=1.5):
    e = eye_of(V)
    p = np.asarray(p, float)
    t = np.linspace(0.0, 1.0, 1500)[1:-40]
    P = e[None] + (p - e)[None] * t[:, None]
    g = W.height(P[:, 0], P[:, 1])
    return bool(np.all(P[:, 2] > g + margin * 0)), float((g - P[:, 2]).max())


def frame(V, p):
    e = eye_of(V)
    d = np.asarray(p, float) - e
    yaw = math.radians(V["yaw"])
    fwd = d[0] * math.cos(yaw) + d[1] * math.sin(yaw)
    right = d[0] * math.sin(yaw) - d[1] * math.cos(yaw)
    if fwd <= 0:
        return None
    f = 0.5 / math.tan(math.radians(V["fov"]) / 2)
    u = 0.5 + f * right / fwd
    v = 0.5 - (f * d[2] / fwd - V.get("shift", 0.0)) * 1376 / 768
    return u, v


if __name__ == "__main__":
    V = W.VIEWS[sys.argv[1]]
    for a in sys.argv[2:]:
        p = tuple(map(float, a.split(",")))
        s, worst = seen(V, p)
        fr = frame(V, p)
        inf = fr is not None and 0 <= fr[0] <= 1 and 0 <= fr[1] <= 1
        print(p, "VISIBLE" if s and inf else ("hidden by terrain" if not s else "out of frame"),
              f"(worst {worst:+.1f} m)", "" if fr is None else f"u {fr[0]:.2f} v {fr[1]:.2f}")
