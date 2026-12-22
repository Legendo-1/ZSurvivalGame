"""Stamp the Gate 2 routes into a copy of the Phase 3 heightmap.

Reads Terrain/T_HC_Heightmap.png (left untouched), writes Terrain/T_HC_Heightmap_Gate2.png,
Saved/HighlandGate2/gate2.r16 (for the editor) and a report. Pad cores, the river bed and
banks, and the tarn are never written, and the script proves it.
Run with Blender's Python (needs numpy).
"""
import json, math, sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
BIOME = HERE.parent
REPO = BIOME.parents[1]
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(BIOME))
import gate2_layout as L
from verify_terrain import read_png
from prepare_constraints import write_png

OUT = REPO / "Saved/HighlandGate2"
N, SP = 2017, 2000 / 2016
TO_M, TO_CODE = 1100 / 65536, 65536 / 1100

codes = read_png(BIOME / "Terrain/T_HC_Heightmap.png", 16).astype(np.int64)
orig = codes * TO_M
axis = np.arange(N) * SP
X, Y = axis[None, :].repeat(N, 0), (2000 - axis)[:, None].repeat(N, 1)

# Work only inside the route area.
r0, r1 = int((2000 - 1730) / SP), int((2000 - 1140) / SP) + 1
c0, c1 = int(730 / SP), int(1330 / SP) + 1
x, y, z0 = X[r0:r1, c0:c1], Y[r0:r1, c0:c1], orig[r0:r1, c0:c1]

def ground(px, py, r=2.5):
    m = np.hypot(X - px, Y - py) <= r
    return float(orig[m].mean())

features = []  # (core distance array, half width, z array)
resolved = {}
for name, route in L.ROUTES.items():
    w = route["half_width"]
    pts = [(px, py, pz if pz is not None else round(ground(px, py), 2), land) for px, py, pz, land in L.route_points(name)]
    resolved[name] = pts
    for (ax, ay, az, al), (bx, by, bz, bl) in zip(pts, pts[1:]):
        Lseg = math.hypot(bx - ax, by - ay)
        ux, uy = (bx - ax) / Lseg, (by - ay) / Lseg
        s = np.clip((x - ax) * ux + (y - ay) * uy, 0, Lseg)
        d = np.hypot(x - (ax + ux * s), y - (ay + uy * s))
        s0, s1 = (5.0 if al else 0.0), (5.0 if bl else 0.0)
        zp = np.where(s <= s0, az, np.where(s >= Lseg - s1, bz, az + (bz - az) * (s - s0) / (Lseg - s0 - s1)))
        features.append((d, w, zp))
    for px, py, pz, land in pts:
        if land:
            features.append((np.hypot(x - px, y - py), 5.0, np.full(x.shape, float(pz))))

core_d = np.full(x.shape, np.inf); core_z = np.zeros(x.shape)
lo = np.full(x.shape, -np.inf); hi = np.full(x.shape, np.inf)
near_d = np.full(x.shape, np.inf); near_lo = np.zeros(x.shape); near_hi = np.zeros(x.shape)
for d, w, zp in features:
    core = (d <= w) & (d < core_d)
    core_d = np.where(core, d, core_d); core_z = np.where(core, zp, core_z)
    e = np.maximum(d - w, 0)
    f_lo, f_hi = zp - e * L.BANK_TAN, zp + e * L.BANK_TAN
    valid = e <= L.BANK_REACH
    lo = np.where(valid, np.maximum(lo, f_lo), lo); hi = np.where(valid, np.minimum(hi, f_hi), hi)
    nearer = valid & (d < near_d)
    near_d = np.where(nearer, d, near_d); near_lo = np.where(nearer, f_lo, near_lo); near_hi = np.where(nearer, f_hi, near_hi)

consistent = lo <= hi
banked = np.where(consistent, np.clip(z0, lo, hi), np.clip(z0, near_lo, near_hi))
new = np.where(np.isfinite(core_d), core_z, np.where(np.isfinite(near_d), banked, z0))

# Protected areas.
protect = np.zeros(x.shape, bool)
for _, cx, cy, wd, dp, _ in L.PAD_CORES:
    protect |= (abs(x - cx) <= wd / 2 + 0.01) & (abs(y - cy) <= dp / 2 + 0.01)
ry, rx = np.array(L.RIVER).T
river = (y > 1000) & (y < 1640) & (abs(x - np.interp(y, ry, rx)) < L.RIVER_KEEP_OUT)
protect |= river | (np.hypot((x - 800) / 64, (y - 1620) / 38) < 1.25)
new = np.where(protect, z0, new)

out_codes = codes.copy()
out_codes[r0:r1, c0:c1] = np.where(protect, codes[r0:r1, c0:c1], np.clip(np.rint(new * TO_CODE), 0, 65535))
out = out_codes.astype(np.uint16)

# ---------------------------------------------------------------- proofs and report
full_protect = np.zeros((N, N), bool); full_protect[r0:r1, c0:c1] = protect
for _, cx, cy, wd, dp, _ in L.PAD_CORES:
    full_protect |= (abs(X - cx) <= wd / 2 + 0.01) & (abs(Y - cy) <= dp / 2 + 0.01)
assert np.array_equal(out[full_protect], codes[full_protect].astype(np.uint16)), "protected vertices changed"
outside = np.ones((N, N), bool); outside[r0:r1, c0:c1] = False
assert np.array_equal(out[outside], codes[outside].astype(np.uint16)), "vertices outside the route area changed"
changed = out != codes.astype(np.uint16)
delta = (out.astype(float) - codes) * TO_M

hm = out.astype(float) * TO_M
gy, gx = np.gradient(hm, SP)
slope = np.degrees(np.arctan(np.hypot(gx, gy)))
def zat(px, py):
    c, r = px / SP, (2000 - py) / SP; i, j = int(c), int(r); fc, fr = c - i, r - j
    return (hm[j, i] * (1 - fc) * (1 - fr) + hm[j, i + 1] * fc * (1 - fr) + hm[j + 1, i] * (1 - fc) * fr + hm[j + 1, i + 1] * fc * fr)
report = {"changed_vertices": int(changed.sum()), "max_raise_m": round(float(delta.max()), 2),
          "max_lower_m": round(float(-delta.min()), 2), "routes": {}}
for name, pts in resolved.items():
    w = L.ROUTES[name]["half_width"]
    worst_grade = worst_floor = 0.0; length = 0.0; legs = []
    for (ax, ay, az, al), (bx, by, bz, bl) in zip(pts, pts[1:]):
        Lseg = math.hypot(bx - ax, by - ay); length += Lseg
        ts = np.arange(0, Lseg, 1.0)
        zs = [zat(ax + (bx - ax) * t / Lseg, ay + (by - ay) * t / Lseg) for t in ts]
        g = max((math.degrees(math.atan2(abs(zs[i + 5] - zs[i]), 5)) for i in range(len(zs) - 5)), default=0)
        fl = 0.0
        for t in ts:
            px, py = ax + (bx - ax) * t / Lseg, ay + (by - ay) * t / Lseg
            for o in (-w / 2, 0, w / 2):
                qx, qy = px - (by - ay) / Lseg * o, py + (bx - ax) / Lseg * o
                fl = max(fl, slope[int(round((2000 - qy) / SP)), int(round(qx / SP))])
        worst_grade, worst_floor = max(worst_grade, g), max(worst_floor, fl)
        legs.append(dict(to=[bx, by, round(bz, 1)], length_m=round(Lseg, 1), max_grade_5m=round(g, 1), max_floor_slope=round(fl, 1)))
    report["routes"][name] = dict(points=[[px, py, round(pz, 2), land] for px, py, pz, land in pts], horizontal_m=round(length, 1),
                                  max_grade_5m=round(worst_grade, 1), max_floor_slope=round(worst_floor, 1), legs=legs)
# Cable cage: cage bottom 5 m under a straight cable, ignoring the last 15 m at the lower station.
(ax, ay, az), (bx, by, bz) = L.CABLE
D = math.hypot(bx - ax, by - ay); clear = []
for t in np.linspace(0, 1, 2000):
    if t * D > D - 15: continue
    px, py = ax + (bx - ax) * t, ay + (by - ay) * t
    clear.append((az + (bz - az) * t - 5 - zat(px, py), round(px), round(py)))
report["cable_cage_min_clearance_m"] = [round(min(clear)[0], 1), min(clear)[1], min(clear)[2]]
report["winch_top_z"] = round(zat(988, 1376), 2)

OUT.mkdir(parents=True, exist_ok=True)
(OUT / "gate2.r16").write_bytes(out.astype("<u2").tobytes())
write_png(BIOME / "Terrain/T_HC_Heightmap_Gate2.png", out, 16)
(OUT / "stamp_report.json").write_text(json.dumps(report, indent=1))
# Shaded relief of the route area, with the changed vertices tinted, for the handoff.
crop = (slice(r0, r1), slice(c0, c1))
pz = hm[crop]; dy_, dx_ = np.gradient(pz, SP)
light = (0.64 - 0.58 * dy_ - 0.51 * dx_) / np.sqrt(1 + dx_ ** 2 + dy_ ** 2)
shade = np.clip(0.21 + 0.61 * light + 0.18 * (pz - 200) / 700, 0, 1)
write_png(HERE / "Gate2_RouteRelief.png", np.rint(255 * shade), 8)
print(json.dumps({k: v for k, v in report.items() if k != "routes"}))
for name, r in report["routes"].items():
    print(name, r["horizontal_m"], "m, max grade", r["max_grade_5m"], "deg, max floor slope", r["max_floor_slope"])
