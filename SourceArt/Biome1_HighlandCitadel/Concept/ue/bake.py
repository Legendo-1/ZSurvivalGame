"""Bake the concept world for Unreal (run through Blender in background mode; needs bpy for the FBX).

blender -b --factory-startup --python ue/bake.py

Writes Saved/HighlandConcept/ue/:
  concept.r16                 2017 x 2017 landscape heights, row 0 = north (y 2000), 0..1100 m
  T_HC_Heightmap_Concept.png  the same as a 16-bit PNG (for inspection)
  M_HC_<mask>.png             ground-material masks (same layout as the Phase 3B ones)
  water.json                  water bodies for HCCheckpointLib.SetWater: label -> [x, y, z, width, depth]
  falls.json                  the Weeping Chasm curtain (vertices in design metres, triangles, uvs)
  SM_HC_VistaSkirt.fbx        the land beyond the 2 km map, out to 4 km, from the same world function
"""
import json
import math
import struct
import sys
import zlib
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import concept_world as W  # noqa: E402

REPO = HERE.parents[3]
OUT = REPO / "Saved/HighlandConcept/ue"
OUT.mkdir(parents=True, exist_ok=True)
N = 2017
SP = 2000 / 2016
ZMAX = 1100.0


def write_png(file, samples, bits):
    def chunk(name, payload):
        return struct.pack(">I", len(payload)) + name + payload + struct.pack(">I", zlib.crc32(name + payload))
    h, w = samples.shape
    header = struct.pack(">IIBBBBB", w, h, bits, 0, 0, 0, 0)
    pixels = samples.astype(">u2" if bits == 16 else "u1")
    lines = b"".join(b"\x00" + row.tobytes() for row in pixels)
    Path(file).write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(lines, 6))
                           + chunk(b"IEND", b""))


def grid(fn):
    xs = np.arange(N) * SP
    out = np.empty((N, N))
    for r0 in range(0, N, 96):
        rows = np.arange(r0, min(r0 + 96, N))
        X, Y = np.meshgrid(xs, 2000 - rows * SP)
        out[rows] = fn(X, Y)
    return out


def polyline_distance(X, Y, pts):
    d = np.full(X.shape, 1e9)
    for dd, t, along, k in W.segments(X, Y, pts):
        d = np.minimum(d, dd)
    return d


# ------------------------------------------------------------------ heights
print("heights ...", flush=True)
H = np.clip(grid(W.height), 0, ZMAX)
code = np.rint(H / ZMAX * 65536).clip(0, 65535).astype("<u2")
(OUT / "concept.r16").write_bytes(code.tobytes())
write_png(OUT / "T_HC_Heightmap_Concept.png", code.astype(np.uint16), 16)
Hq = code * (ZMAX / 65536)
print(f"  min {H.min():.1f}  max {H.max():.1f}", flush=True)

# ------------------------------------------------------------------ masks
print("masks ...", flush=True)
xs = np.arange(N) * SP
X, Y = np.meshgrid(xs, 2000 - np.arange(N) * SP)
dy, dx = np.gradient(Hq, SP)
dy = -dy                                    # rows run south
steep = np.hypot(dx, dy)
nz = 1 / np.sqrt(1 + steep ** 2)
sm, mix = W.smooth, W.mix


def mask(name, v):
    write_png(OUT / f"M_HC_{name}.png", np.rint(255 * np.clip(v, 0, 1)), 8)


cx, cy = W.LAKE["c"]
rx, ry = W.LAKE["r"]
bx, by = W.LAKE["bay"]["c"]
e = np.minimum(np.hypot((X - cx) / rx, (Y - cy) / ry),
               np.hypot((X - bx) / W.LAKE["bay"]["r"][0], (Y - by) / W.LAKE["bay"]["r"][1]))
river_d = np.minimum(polyline_distance(X, Y, W.RIVER), polyline_distance(X, Y, W.TRIB))
water = (Hq < W.LAKE["z"] + 0.3) * (e < 1.3)
flow = np.maximum(sm((14 - river_d) / 10), sm((1.12 - e) / 0.1)) * (1 - water)
fens = np.maximum(sm((X - W.FENS["x0"]) / 140) * sm((W.FENS["y1"] - Y) / 120),
                  sm((X - 880) / 120) * sm((1750 - X) / 120) * sm((150 - Y) / 60) * sm((Y + 260) / 80))
fens = fens * sm((90 - Hq) / 25)
alpine = sm((Hq - 380) / 140)
lake = sm((1.25 - e) / 0.15)
boreal = np.maximum(sm((780 - X) / 160) * sm((Y - 300) / 150), sm((40 - river_d) / 25) * sm((X - 600) / 40) * (Y > 700))
moors = sm((X - 1200) / 140) * sm((Y - 380) / 120) * sm((1250 - Y) / 200)
weights = dict(AlpineMassif=alpine, PeatFens=fens * (1 - alpine), LakeBasin=lake * (1 - fens) * (1 - alpine),
               BorealRavines=boreal * (1 - alpine) * (1 - lake), EastMoors=moors * (1 - fens) * (1 - alpine) * (1 - lake))
rest = np.clip(1 - sum(weights.values()), 0, 1)
weights["GlacialValley"] = rest
total = sum(weights.values()) + 1e-6
for k, v in weights.items():
    mask("Biome_" + k, v / total)
mask("Slope", np.arctan(steep) / (np.pi / 2))
mask("Flow_Wetness", flow)
lee = sm((0.12 - dx) / 0.5)
snow = sm((Hq - 450) / 140) + 0.23 * lee * sm((Hq - 190) / 70)
mask("Snow", snow * sm((nz - 0.65) / 0.23) * (1 - flow))
mask("SoilMoisture", 0.12 + 0.74 * fens + 0.57 * flow + 0.2 * lake)
del X, Y, dx, dy, steep, nz, e, river_d, water, flow, fens, alpine, lake, boreal, moors, weights, rest, total

# ------------------------------------------------------------------ water
print("water ...", flush=True)


def ground(x, y):
    return float(W.height(np.array([float(x)]), np.array([float(y)]))[0])


def lake_outline(n=96, grow=1.06):
    ox, oy = 1120.0, 215.0                  # a point that sees the whole lake and its bay
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        r = np.linspace(5, 700, 1400)
        px, py = ox + r * math.cos(a), oy + r * math.sin(a)
        ee = np.minimum(np.hypot((px - cx) / rx, (py - cy) / ry),
                        np.hypot((px - bx) / W.LAKE["bay"]["r"][0], (py - by) / W.LAKE["bay"]["r"][1]))
        j = int(np.argmax(ee > grow)) if np.any(ee > grow) else len(r) - 1
        pts.append([float(px[j]), float(py[j]), float(W.LAKE["z"]), 10, 5])
    return pts


def ellipse(c, r, z, n=48, grow=1.06):
    return [[c[0] + r[0] * grow * math.cos(2 * math.pi * i / n), c[1] + r[1] * grow * math.sin(2 * math.pi * i / n),
             float(z), 10, 5] for i in range(n)]


def river(points, step=12.0, lift=1.0):
    """Resample a channel polyline every ~step m; the surface sits `lift` above the carved bed."""
    rows = []
    for (x0, y0, z0, w0, _), (x1, y1, z1, w1, _) in zip(points, points[1:]):
        L = math.hypot(x1 - x0, y1 - y0)
        n = max(1, int(L // step))
        for i in range(n):
            t = i / n
            rows.append([x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, z0 + (z1 - z0) * t + lift,
                         2 * (w0 + (w1 - w0) * t), 2.0])
    x, y, z, w, _ = points[-1]
    rows.append([x, y, z + lift, 2 * w, 2.0])
    return rows


R = W.RIVER
water = {
    "Sunken Mirror": lake_outline(),
    "High Glacial Tarn": ellipse(W.TARN["c"], W.TARN["r"], W.TARN["z"]),
    "Upper Gorge Cascade": river(R[0:6]),
    "Weeping Chasm": river(R[5:7], step=8),
    "Valley Artery": river(R[6:]),
    "Western Boreal Tributary": river(W.TRIB),
}
(OUT / "water.json").write_text(json.dumps(water, indent=0))

# the falls curtain: from the lip down the gorge-head wall to the plunge pool, 3 m off the rock
# the true lip is the cliff edge upstream of RIVER[5] (which lies part-way down the drop, about 390 m)
lip, pool = np.array((842.0, 1460.0)), np.array(R[6][:2], float)
fwd = (pool - lip) / np.linalg.norm(pool - lip)
side = np.array([-fwd[1], fwd[0]])
verts, uvs, tris = [], [], []
NI, NK = 80, 17
for i in range(NI):
    t = i / (NI - 1)
    c = lip + (pool - lip) * t
    half = 24 + (18 - 24) * t   # broad cascade (11: ~50 m wide), draped over the rock steps beside the bed
    for k in range(NK):
        s = (k / (NK - 1) - 0.5) * 2 * half
        p = c + side * s
        z = max(ground(*p), ground(*c)) + 3.0   # clear of the rock, else ribs poke through the foam
        verts.append([float(p[0]), float(p[1]), z])
        uvs.append([k / (NK - 1), t])
        if i and k:
            d = i * NK + k
            tris += [[d - NK - 1, d, d - NK], [d - NK - 1, d - 1, d]]   # one winding: the foam material is two-sided
(OUT / "falls.json").write_text(json.dumps(dict(vertices=verts, uvs=uvs, triangles=tris)))

# ------------------------------------------------------------------ vista skirt
print("skirt ...", flush=True)
import bpy  # noqa: E402


def perimeter(n):
    t = np.arange(n) * 2 / n - 1
    one = np.ones(n)
    return np.concatenate((t, one, -t, -one)), np.concatenate((-one, t, one, -t))


def ring(n, radius):
    u_, v_ = perimeter(n)
    x, y = u_ * radius, v_ * radius
    if radius == 1000:
        cxi, cyi = np.rint((u_ + 1) * 1008).astype(int), np.rint((1 - v_) * 1008).astype(int)
        z = Hq[cyi, cxi]
    else:
        z = W.height(1000 + x, 1000 + y)
    return np.column_stack((x, y, z))


def stitch(inner, outer, a, b):
    faces = []
    stride = len(inner) // len(outer)
    assert stride in (1, 2) and len(inner) == stride * len(outer)
    for i in range(len(outer)):
        k = i * stride
        left, right = b + i, b + (i + 1) % len(outer)
        faces.append((a + k, left, right))
        if stride == 2:
            faces.append((a + k, right, a + k + 1))
        faces.append((a + k + stride - 1, right, a + (k + stride) % len(inner)))
    return faces


spec = [(1000, 2016), (1003, 1008), (1009, 504), (1021, 252)]
spec += [(r, 252) for r in np.arange(1040, 1700, 20)]       # 252 per side (8 m) near the map
spec += [(1700, 126)] + [(r, 126) for r in np.arange(1725, 4001, 25)]
spec += [(r, 126) for r in np.arange(4100, 8001, 100)] + [(r, 126) for r in np.arange(8400, 24001, 400)]
rings = [ring(n, r) for r, n in spec]
faces, off = [], 0
for a_, b_ in zip(rings, rings[1:]):
    faces.extend(stitch(a_, b_, off, off + len(a_)))
    off += len(a_)
verts = np.vstack(rings)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'
mesh = bpy.data.meshes.new("SM_HC_VistaSkirt")
mesh.from_pydata(verts.tolist(), [], faces)
mesh.update()
obj = bpy.data.objects.new("SM_HC_VistaSkirt", mesh)
scene.collection.objects.link(obj)
for f in mesh.polygons:
    f.use_smooth = True
fbx = str(OUT / "SM_HC_VistaSkirt.fbx")
assert bpy.ops.export_scene.fbx(filepath=fbx, object_types={'MESH'}, axis_forward='-Y', axis_up='Z',
                                use_triangles=True, bake_anim=False, use_custom_props=False,
                                apply_scale_options='FBX_SCALE_UNITS') == {'FINISHED'}
print(f"  skirt {len(verts)} vertices, {len(faces)} triangles, z {verts[:, 2].min():.0f}..{verts[:, 2].max():.0f}")
print("bake done", flush=True)
