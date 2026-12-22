"""Fit a camera to painting <-> world correspondences (pixel coords in the 1376x768 painting).

python fit_camera.py  -> prints, per view, the camera that best reproduces the painting's
layout given the current world positions, and the residual for each point. A large residual
means the world (not the camera) has to change there.
"""
import math
import sys

import numpy as np

W_, H_ = 1376, 768


def project(cam, P):
    """cam = (x, y, z, yaw, pitch, f) or, with 7 values, a level camera with a vertical lens
    shift: (x, y, z, yaw, 0, f, v0) where v0 is the image row of the horizon (paintings keep
    verticals parallel, so they are level views with a shifted lens)."""
    if len(cam) == 7:
        x, y, z, yaw, _, f, v0 = cam
        d = np.asarray(P, float) - np.array([x, y, z])
        cy_, sy_ = math.cos(yaw), math.sin(yaw)
        zc = d @ np.array([cy_, sy_, 0.0])
        u = W_ / 2 + f * (d @ np.array([sy_, -cy_, 0.0])) / zc
        return np.stack([u, v0 - f * d[..., 2] / zc], -1), zc
    x, y, z, yaw, pitch, f = cam
    d = np.asarray(P, float) - np.array([x, y, z])
    cp, sp, cy, sy = math.cos(pitch), math.sin(pitch), math.cos(yaw), math.sin(yaw)
    fwd = np.array([cp * cy, cp * sy, sp])
    right = np.array([sy, -cy, 0.0])
    up = np.cross(right, fwd)
    zc = d @ fwd
    return np.stack([W_ / 2 + f * (d @ right) / zc, H_ / 2 - f * (d @ up) / zc], -1), zc


def fit(pairs, start, bounds, iters=40000, seed=0):
    px = np.array([p for p, _, _ in pairs], float)
    P = np.array([w for _, w, _ in pairs], float)
    wt = np.array([w for _, _, w in pairs], float)
    rng = np.random.default_rng(seed)

    def cost(c):
        uv, zc = project(c, P)
        if np.any(zc <= 1):
            return 1e12
        return float(np.sum(wt * np.sum((uv - px) ** 2, 1)))
    best = np.array(start, float)
    bc = cost(best)
    lo, hi = np.array(bounds, float).T
    if len(best) == 7:
        if len(lo) == 6:
            lo, hi = np.append(lo, -400), np.append(hi, 1200)
        lo[4] = hi[4] = 0.0
    scale = (hi - lo) / 4
    for i in range(iters):
        c = np.clip(best + rng.normal(0, 1, len(best)) * scale * (0.997 ** (i / 40)), lo, hi)
        cc = cost(c)
        if cc < bc:
            best, bc = c, cc
    uv, _ = project(best, P)
    return best, uv, px


def report(name, pairs, start, bounds):
    cam, uv, px = fit(pairs, start, bounds)
    x, y, z, yaw, pitch, f = cam[:6]
    fov = 2 * math.degrees(math.atan(W_ / 2 / f))
    extra = ""
    if len(cam) == 7:
        extra = f" shift={(cam[6] - H_ / 2) / W_:.3f} (horizon row {cam[6]:.0f})"
    print(f"{name}: eye=({x:.0f},{y:.0f},{z:.0f}) yaw={math.degrees(yaw):.1f} pitch={math.degrees(pitch):.1f} hfov={fov:.1f}{extra}")
    for (p, w, _), q in zip(pairs, uv):
        print(f"   paint {p} -> {np.round(q).astype(int).tolist()}  err {np.hypot(*(q - np.array(p))):.0f}px  world {w}")
    return cam


if __name__ == "__main__" and "--all" not in __import__("sys").argv:
    import sys
    sys.path.insert(0, ".")
    sys.path.insert(0, ".")
    import concept_world as Wd
    cx, cy = Wd.CITADEL["c"]
    cz = Wd.CITADEL["z"]
    pairs01 = [
        ((832, 318), (cx - 10, cy - 28, cz), 3),          # cathedral facade foot (centre)
        ((832, 175), (cx - 10, cy - 28, cz + 100), 2),    # facade gable top
        ((860, 72), (cx + 18, cy - 25, cz + 168), 1),     # east facade spire tip
        ((1048, 150), (cx + 92, cy - 8, cz + 118), 1),   # east bell tower top
        ((578, 105), Wd.TWIN_PEAKS[0][:3], 2),            # west horn
        ((658, 118), Wd.TWIN_PEAKS[1][:3], 2),            # east horn
        ((690, 400), (1000, 1430, 395), 1),               # upper village, centre
        ((1030, 650), (1185, 1300, 215), 1),              # East Chasm, far down
    ]
    report("01 free", pairs01, (950, 1050, 330, math.radians(70), math.radians(5), 950),
           [(700, 1300), (700, 1350), (150, 600), (0, math.pi), (-0.6, 0.6), (500, 1600)])
    for nm, box_ in (("SW quarter", [(880, 980), (860, 1000)]), ("mid village", [(980, 1120), (1000, 1150)]),
                     ("east rim", [(1120, 1180), (900, 1150)])):
        g = lambda x, y: float(Wd.height(np.array([x]), np.array([y]))[0])
        cam = report("01 " + nm, pairs01, (np.mean(box_[0]), np.mean(box_[1]), 300, math.radians(75), 0.1, 950),
                     box_ + [(150, 600), (0, math.pi), (-0.6, 0.6), (500, 1600)])
        print("      ground there", round(g(cam[0], cam[1])))


def all_views():
    sys.path.insert(0, ".")
    import concept_world as Wd
    cx, cy = Wd.CITADEL["c"]
    cz = Wd.CITADEL["z"]
    R = Wd.RIVER
    g = lambda x, y: float(Wd.height(np.array([x]), np.array([y]))[0])
    out = {}
    B = lambda xr, yr, zr: [xr, yr, zr, (-math.pi, math.pi), (-0.7, 0.7), (500, 1600)]
    views = {
        # 00b from the Outer Gate's wall-walk / turret, looking up the village
        "00b": ([((832, 318), (cx - 10, cy - 28, cz), 3), ((832, 175), (cx - 10, cy - 28, cz + 100), 2),
                ((860, 72), (cx + 18, cy - 25, cz + 168), 1), ((1048, 150), (cx + 92, cy - 8, cz + 118), 1),
                ((578, 105), Wd.TWIN_PEAKS[0][:3], 2), ((658, 118), Wd.TWIN_PEAKS[1][:3], 2),
                ((690, 400), (1000, 1430, 395), 1), ((1030, 650), (1185, 1300, 215), 1)],
               B((980, 1070), (680, 860), (150, 260))),
        # 11 from the Pinch path
        "11": ([((560, 175), R[4][:3], 2), ((640, 650), R[5][:3], 1), ((868, 178), (1090, 1548, 433), 2),
                ((900, 305), (1092, 1538, 396), 2), ((1000, 300), (1100, 1487, 396), 2)],
               B((850, 1000), (1380, 1480), (395, 440))),
        # 05 on the road south of the gate
        "05": ([((860, 520), (1013, 697, 150), 3), ((860, 300), (1013, 697, 163), 2),
                ((748, 10), (999, 698, 202), 1), ((980, 10), (1027, 698, 202), 1),
                ((240, 290), (888, 709, 168), 2), ((380, 560), (945, 690, 128), 1)],
               B((960, 1060), (560, 680), (148, 160))),
        # 14 from the Citadel's south-west balcony
        "14": ([((1060, 410), (1130, 240, 45), 2), ((640, 100), (2150, -1250, 1450), 1),
                ((1300, 200), (650, 1250, 640), 1)],
               B((1020, 1060), (1540, 1560), (456, 460))),
        # 01 on the lake's south shore
        "01": ([((505, 300), Wd.STACK["c"] + (Wd.STACK["top"],), 3), ((505, 352), Wd.STACK["c"] + (46,), 2),
                ((660, 255), (Wd.BLUFF["c"][0] - 150, Wd.BLUFF["c"][1] - 40, 98), 2),
                ((405, 140), Wd.TWIN_PEAKS[0][:3], 1), ((440, 152), Wd.TWIN_PEAKS[1][:3], 1)],
               B((900, 1600), (-50, 120), (46, 50))),
        # 03 on the moors, looking at the lake and the stack past the ribs
        "03": ([((820, 255), Wd.STACK["c"] + (Wd.STACK["top"],), 3), ((1060, 230), (1440 - 60, 690 + 40, 205), 1)],
               B((1500, 1900), (600, 1000), (180, 260))),
    }
    for k, (pairs, bounds) in views.items():
        x0 = [np.mean(bounds[0]), np.mean(bounds[1]), np.mean(bounds[2]), 0.0, 0.0, 950]
        cam = report(k, pairs, x0, bounds)
        print(f"      ground {g(cam[0], cam[1]):.0f}")
        out[k] = cam
    return out


if __name__ == "__main__" and "--all" in sys.argv:
    all_views()
