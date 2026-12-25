"""Carved rock for the smooth cones of SM_NorthernRanges (Saved/HighCitadel/<name>.fbx, imported by arch_rock.py):
  SM_VX_EastPeaks    beyond the eastern valley (view 19, realism Step 4c)
  SM_VX_NorthPeaks   north of the citadel: the peaks over the village and the bridge (views 00b, 08 and 16, Step 4 polish)
blender -b --factory-startup --python far_peaks.py -- <Saved/HighCitadel> <EastPeaks | NorthPeaks>
Takes the heights of the Landscape and, past its border, of SM_NorthernRanges, raises the mountains a little with jagged shoulders and lets water cut its gullies
(stream power: every point flows to its lowest neighbour, and the more ground drains through a point, the faster it sinks). The new rock always lies above the old
mesh, which stays as the ground in between. NorthPeaks first gets sharp summits with aretes (SUMMITS), since erosion alone leaves a round cone round.
Colours as crag_rock.py: R snow, G wet, B moss, A how open."""
import bpy, math, sys, time
from pathlib import Path
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
args = sys.argv[sys.argv.index('--') + 1:]; root = Path(args[0]).resolve(); t0 = time.time(); EAST = args[1] == 'EastPeaks'; NAME = 'SM_VX_' + args[1]; assert args[1] in ('EastPeaks', 'NorthPeaks')
D = 4.5 if EAST else 3.; X, Y = np.meshgrid(np.arange(930., 2930., D), np.arange(560., 2380., D)) if EAST else np.meshgrid(np.arange(-900., 420., D), np.arange(925., 1740., D)); ny, nx = X.shape
# x, y, how much the summit stands above the old cone (m), slope of its faces (rise over run), aretes, their turn (degrees), how sharp they are
SUMMITS = () if EAST else ((-296., 1406., 70., 1.75, 3, 20., .36), (-496., 1230., 70., 1.40, 4, 65., .32), (72., 1110., 58., 1.80, 3, 75., .36), (-405., 1330., 50., 1.50, 3, 100., .3), (-190., 1320., 50., 1.60, 3, 45., .3), (150., 1190., 90., 1.60, 3, 10., .3), (-80., 1180., 70., 1.60, 4, 20., .3))
S = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))


def lattice(s, seed, turn=0.):
    """Value noise with cells of s metres, -1 to 1."""
    g = np.random.default_rng(seed).uniform(-1, 1, (256, 256)); c, n = math.cos(turn), math.sin(turn); u, v = (X * c - Y * n) / s + 40, (X * n + Y * c) / s + 40; i, j = np.floor(u).astype(int), np.floor(v).astype(int); a, b = S(0, 1, u - i), S(0, 1, v - j)
    return (g[j & 255, i & 255] * (1 - a) + g[j & 255, i + 1 & 255] * a) * (1 - b) + (g[j + 1 & 255, i & 255] * (1 - a) + g[j + 1 & 255, i + 1 & 255] * a) * b


ridged = lambda s, seed, n=4: sum((1 - 2 * np.abs(lattice(s / 1.93 ** k, seed + k, .7 * k))) * .5 ** k for k in range(n)) / sum(.5 ** k for k in range(n))


def blur(h, r):
    for ax in (0, 1):
        for _ in range(2): c = np.cumsum(np.concatenate([np.repeat(h.take([0], ax), r + 1, ax), h, np.repeat(h.take([-1], ax), r, ax)], ax), ax, dtype=float); n = h.shape[ax]; h = (c.take(range(2 * r + 1, 2 * r + 1 + n), ax) - c.take(range(n), ax)) / (2 * r + 1)
    return h


# the ground as it is
L = np.fromfile(root / 'Ground/land.r16', np.uint16).reshape(2017, 2017) * 1100. / 65536; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=str(root / 'SM_NorthernRanges.fbx'), axis_forward='-Y', axis_up='Z')
o = next(o for o in bpy.data.objects if o.type == 'MESH'); o.data.transform(o.matrix_world); T = BVHTree.FromPolygons([v.co for v in o.data.vertices], [p.vertices for p in o.data.polygons]); down = Vector((0, 0, -1))
base = np.array([(T.ray_cast(Vector((x, y, 4000.)), down)[0] or (0, 0, 0.))[2] for x, y in zip(X.flat, Y.flat)]).reshape(ny, nx); inside = (np.abs(X) < 996) & (np.abs(Y) < 996); base = np.where(inside, L[np.clip(((1000 - Y) * 1.008).astype(int), 0, 2016), np.clip(((X + 1000) * 1.008).astype(int), 0, 2016)], base)
if EAST: GX, GY = np.meshgrid(np.arange(900., 2700., 10.), np.arange(200., 1800., 10.)); np.savez_compressed(root / 'Arch/ranges.npz', x0=900., y0=200., d=10., h=np.array([(T.ray_cast(Vector((x, y, 4000.)), down)[0] or (0, 0, 0.))[2] for x, y in zip(GX.flat, GY.flat)], 'f').reshape(GX.shape))       # for valley_woods.py
print('PEAKS grid', nx, ny, 'heights', base.min().round(), base.max().round(), '%.0f s' % (time.time() - t0), flush=True)

# the mountains, higher and with shoulders; nothing changes on the valley floor and at the border of the grid
rim = np.minimum.reduce([X - X.min(), X.max() - X, Y - Y.min(), Y.max() - Y])
if EAST:
    mask = S(185., 330., blur(base, 6)) * S(0, 170., rim); lift = mask * (72. + 46. * lattice(420., 3)); tall = S(260., 460., base)
    h = base + lift + mask * (150. * np.maximum(ridged(430., 22), -.1) * tall + 34. * ridged(150., 31, 3) * tall + 9. * ridged(70., 31))
else:
    edge = S(0, 130., rim); wx, wy = 34. * lattice(120., 5) + 12. * lattice(47., 6), 34. * lattice(120., 7) + 12. * lattice(47., 8); peak = np.full(X.shape, -1e9)
    for x, y, up, slope, n, turn, sharp in SUMMITS:                      # a pyramid with n aretes round the old cone; the warped plan keeps the edges from running straight
        c = np.unravel_index(np.argmin(np.hypot(X - x, Y - y)), X.shape); dx, dy = X - x + wx - wx[c], Y - y + wy - wy[c]; r = np.hypot(dx, dy); a = np.abs(((np.arctan2(dy, dx) - math.radians(turn)) * n / (2 * math.pi)) % 1 - .5) * 2      # 1 on an arete, 0 half-way between two
        top = base[np.hypot(X - x, Y - y) < 40.].max() + up; peak = np.maximum(peak, top - slope * r ** .94 * 1.36 * (1 + sharp - 2 * sharp * a) + 7. * lattice(60., 9))
    peak = np.maximum(base, np.minimum(peak, base + 420.) * edge + base * (1 - edge)); mask = S(300., 480., blur(peak, 8)) * edge; lift = mask * (30. + 22. * lattice(260., 3)); tall = S(420., 620., peak)
    h = np.maximum(base + lift, peak) + mask * (46. * ridged(240., 22) * (.45 + .55 * tall) + 34. * ridged(105., 31, 3) + 15. * ridged(48., 41, 2))
idx = np.arange(nx * ny); STEP, CUT, ROUNDS = (1.9, .011, 70) if EAST else (2.8, .0012, 40)      # the steepest rock face (rise over run), how fast water cuts; the north has less rock to cut away before the old cones show
for r in range(ROUNDS):
    best = np.zeros((ny, nx)); rec = idx.reshape(ny, nx).copy(); dist = np.full((ny, nx), D)
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            if a or b: q = np.full((ny, nx), 1e9); q[max(0, -a):ny - max(0, a), max(0, -b):nx - max(0, b)] = h[max(0, a):ny - max(0, -a), max(0, b):nx - max(0, -b)]; d = D * math.hypot(a, b); s = (h - q) / d; u = s > best; best = np.where(u, s, best); rec = np.where(u, idx.reshape(ny, nx) + a * nx + b, rec); dist = np.where(u, d, dist)
    order = np.argsort(h.ravel()).tolist(); R = rec.ravel().tolist(); A = [D * D] * (nx * ny)
    for i in reversed(order):
        if R[i] != i: A[R[i]] += A[i]
    k = (CUT * mask.ravel() * np.array(A) ** .5 / dist.ravel()).tolist(); H = h.ravel().tolist(); far = (dist.ravel() * STEP).tolist()
    for i in order:
        j = R[i]
        if j != i: v = (H[i] + k[i] * H[j]) / (1 + k[i]); H[i] = min(v, H[j] + far[i])
    h = np.maximum(np.array(H).reshape(ny, nx), base + .12 * lift)
print('PEAKS eroded', '%.0f s' % (time.time() - t0), 'lift m', np.percentile((h - base)[mask > .5], (1, 25, 50, 75, 99)).round(), flush=True)

# broken rock on the steep faces, then the mesh of all that stands out of the old ground
gy, gx = np.gradient(h, D); slope = np.hypot(gx, gy); steep = S(.6, 1.3, slope) * mask; band = (h + 26. * lattice(190., 81) + 7. * lattice(45., 82) + .12 * X) / 31.; part = band - np.floor(band)
h = h + steep * (7. * ridged(46., 51, 3) + 3.4 * ridged(17., 61, 2) + 31. * (S(.30, .86, part) - part) * .55 * S(.05, .75, lattice(95., 83))); h = np.where(mask > .02, np.maximum(h, base + .6 * mask), base - 6.); keep = h > base + .02
gy, gx = np.gradient(h, D); n = 1 / np.sqrt(1 + gx * gx + gy * gy); hollow = h - blur(h, 5); cell = keep[:-1, :-1] | keep[1:, :-1] | keep[:-1, 1:] | keep[1:, 1:]; q = np.nonzero(cell.ravel())[0]; q = q + q // (nx - 1); F = np.stack([q, q + 1, q + nx + 1, q + nx], 1); used = np.unique(F); at = np.zeros(nx * ny, int); at[used] = np.arange(len(used)); F = at[F]
P = np.stack([X, Y, h], -1).reshape(-1, 3)[used]; n1, n2 = lattice(38., 71), lattice(11., 72); high = S(260., 620., h); snow = np.clip((n - ((.80 if EAST else .69) - (.16 if EAST else .20) * high) + .10 * n1 + .05 * n2 - (.010 if EAST else .028) * np.clip(hollow, -8, 8)) / .13, 0, 1) * (.35 + .65 * high)
col = np.stack([snow, np.clip(.12 + .2 * n1, 0, 1) * (1 - snow), np.zeros_like(h), np.clip(1 + hollow / 26., .3, 1), ], -1).reshape(-1, 4)[used].astype('f')
m = bpy.data.meshes.new('Crag'); m.from_pydata(P.tolist(), [], F.tolist()); m.materials.append(bpy.data.materials.new('Crag')); lv = np.empty(len(m.loops), 'i'); m.loops.foreach_get('vertex_index', lv); m.uv_layers.new(name='Surface').data.foreach_set('uv', (P[lv][:, :2] / 8).astype('f').ravel()); m.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER').data.foreach_set('color', col[lv].ravel()); m.polygons.foreach_set('use_smooth', np.ones(len(F), bool))
bpy.data.objects.remove(o); o = bpy.data.objects.new(NAME, m); m.name = o.name; bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.objects.active = o; o.select_set(True)
assert bpy.ops.export_scene.fbx(filepath=str(root / (NAME + '.fbx')), object_types={'MESH'}, axis_forward='-Y', axis_up='Z', use_triangles=True, bake_anim=False, mesh_smooth_type='OFF', use_tspace=False, apply_scale_options='FBX_SCALE_UNITS', colors_type='LINEAR') == {'FINISHED'}
np.savez_compressed(root / ('Arch/%s.npz' % NAME), x0=X.min(), y0=Y.min(), d=D, h=np.maximum(h, base).astype('f')); print('PEAKS DONE', len(F) * 2, 'triangles', 'snow', float(snow[mask > .5].mean().round(2)), 'highest', h.max().round(), '%.0f s' % (time.time() - t0))
