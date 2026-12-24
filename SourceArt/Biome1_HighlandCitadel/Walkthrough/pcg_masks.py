"""Realism Step 3: the mask the PCG graphs read (Specs/STEP3_ORGANIC_PALETTE.md).
blender -b --factory-startup --python pcg_masks.py -- <Saved/HighCitadel>
Reads Ground/land.r16 and Ground/masks.png (ground_layers.py first), and the script meshes for what must stay clear.
Writes Ground/pcg_masks.png, 2048 x 2048 over the 2 km landscape, one texel about 1 m:
  R  exclusion (PCG_BuildPad_Exclusion): route, roads and streets, pads and buildings, ruins and fences, water, and a
     few metres round the player start and the review cameras; .2 = free, but too far from any route for grass to be seen
  G  driftwood: the band a storm reaches on the loch shore, strongest on the beach of view 01
  B  slab outcrops: 0 = none, otherwise .2 + .8 * yaw / 360, so every slab of one outcrop leans the same way
     below that .07 = Scots pines, .13 = reeds, .03 = the old fir sites of the gate
  A  cliff faces: the sea stack and the rocky headland = .42, patches of the steep river gorge = .5; the spire on the stack = .7 at its foot to 1 at its middle;
     .12 = young trees only (12 m beside the valley fence, and the line of sight to the gate, view 04); .3 = the river's banks;
     .2 = the loose pebbles of SM_Shingle, which lie about 15 cm deep on the beach; .02 = none (0 would make the PNG import
     rewrite the colours)"""
import json, math, sys
from pathlib import Path
import bpy
import numpy as np

root, meshes = (Path(p).resolve() for p in (sys.argv[sys.argv.index('--') + 1:] * 2)[:2])
G = root / 'Ground'; N = 2017; S = 2000. / 2016; LOCH = 60.0
H = np.fromfile(G / 'land.r16', '<u2').reshape(N, N).astype(np.float32) * (1100. / 65536.)
ax = -1000. + np.arange(N, dtype=np.float32) * S; X, Y = np.meshgrid(ax, ax)      # UE metres; walkthrough y = -Y
gy, gx = np.gradient(H, S); slope = np.degrees(np.arctan(np.hypot(gx, gy)))


def ss(a, b, v): t = np.clip((v - a) / (b - a), 0., 1.); return t * t * (3. - 2. * t)


def dilate(m, radius):
    out = m.copy(); r = int(math.ceil(radius / S))
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if math.hypot(dx, dy) * S > radius: continue
            out |= np.roll(np.roll(m, dy, 0), dx, 1)
    return out


def image(path):
    img = bpy.data.images.load(str(path)); img.colorspace_settings.name = 'Non-Color'
    w, h = img.size; a = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(a); return a.reshape(h, w, 4)[::-1]


def world(name):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(root / (name + '.fbx')), axis_forward='-Y', axis_up='Z')
    obs = [o for o in bpy.context.scene.objects if o.type == 'MESH']; out = []
    for o in obs:
        v = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get('co', v); M = np.array(o.matrix_world)
        out.append(v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3])
    return obs, np.concatenate(out)


def raster(v):
    m = np.zeros((N, N), bool)
    c = np.rint((v[:, 0] + 1000) / S).astype(int); r = np.rint((1000 - v[:, 1]) / S).astype(int)
    ok = (c >= 0) & (c < N) & (r >= 0) & (r < N); c, r, z = c[ok], r[ok], v[ok, 2]
    near = np.abs(z - H[r, c]) < 6.; m[r[near], c[near]] = True
    return m


grid = np.clip(((np.arange(N)) * 2048 / 2016.).astype(int), 0, 2047)
path = image(G / 'masks.png')[grid][:, grid, 1]
out = dilate(path > .08, 1.6); verge = out & ~dilate(path > .35, .35)              # the grown-over edge of a track: grass may stand there, nothing else
report = {'route and roads': int(out.sum())}
CLEAR = {'SM_MR_Ruins': 1.4, 'SM_FellFence': .8, 'SM_RG_Gate': 3., 'SM_RG_Iron': 1., 'SM_TH_Overlook': 2., 'SM_TH_Cloister': 2., 'SM_TH_Hall': 2.,
         'SM_VX_Street': 2., 'SM_VX_CliffLane': 2., 'SM_VX_GorgeWalk': 2., 'SM_VX_AscentWalk': 2., 'SM_VX_CitadelGate': 2., 'SM_VX_CitadelBridge': 2.,
         'SM_VX_EastGate': 2., 'SM_VX_Refuge': 2., 'SM_VX_Ironwork': 1.}
keep_out = []
for name, radius in CLEAR.items():
    if not (root / (name + '.fbx')).exists(): print('no file for', name, flush=True); continue
    m = dilate(raster(world(name)[1]), radius); keep_out.append(m); report[name] = int(m.sum()); out |= m
site = json.loads((root / 'site.json').read_text())
views = json.loads((root / 'views.json').read_text())
for _, x, y, *_ in views: out |= np.hypot(X - x, Y + y) < 3.5
out |= np.hypot(X + 310, Y - 893) < 5.                                            # player start
# Village, street and court: the plots, with their yards.
v = site['village']; print('village keys', list(v)[:12], flush=True)
out |= (np.abs(X) < 60) & (Y > -290) & (Y < 60) & (H > 130)
out |= (X > 150) & (X < 262) & (Y < -540) & (Y > -770) & (H > 315)                # citadel rock and terraces
# Water: under the loch or the rivers.
under = np.zeros((N, N), bool)
for name in ('SM_LochAndRiver', 'SM_GorgeRiver'):
    obs, _ = world(name)
    for o in obs:
        o.data.calc_loop_triangles(); M = np.array(o.matrix_world)
        p = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get('co', p); p = p.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        for t in o.data.loop_triangles:
            a = p[list(t.vertices)]; cs = (a[:, 0] + 1000) / S; rs = (1000 - a[:, 1]) / S
            c0, c1 = max(int(cs.min()), 0), min(int(cs.max()) + 1, N - 1); r0, r1 = max(int(rs.min()), 0), min(int(rs.max()) + 1, N - 1)
            if c1 < c0 or r1 < r0: continue
            cc, rr = np.meshgrid(np.arange(c0, c1 + 1), np.arange(r0, r1 + 1))
            den = (rs[1] - rs[2]) * (cs[0] - cs[2]) + (cs[2] - cs[1]) * (rs[0] - rs[2])
            if abs(den) < 1e-9: continue
            l0 = ((rs[1] - rs[2]) * (cc - cs[2]) + (cs[2] - cs[1]) * (rr - rs[2])) / den
            l1 = ((rs[2] - rs[0]) * (cc - cs[2]) + (cs[0] - cs[2]) * (rr - rs[2])) / den
            inside = (l0 >= 0) & (l1 >= 0) & (l0 + l1 <= 1)
            z = l0 * a[0, 2] + l1 * a[1, 2] + (1 - l0 - l1) * a[2, 2]
            under[r0:r1 + 1, c0:c1 + 1] |= inside & (z > H[r0:r1 + 1, c0:c1 + 1] + .02)
report['water'] = int(under.sum())
loch = under & (Y > 520)
# Driftwood: 0 to 1.7 m above the loch, within 12 m of the water.
band = dilate(loch, 12.) & ~under & (H - LOCH > .02) & (H - LOCH < 1.7) & (slope < 18)
beach = np.exp(-(np.hypot(X + 311, Y - 879) / 34.) ** 2)
drift = band * (.25 + .75 * beach); drift[out] = 0
keep_out += [(np.abs(X) < 60) & (Y > -290) & (Y < 60) & (H > 130), (X > 150) & (X < 262) & (Y < -540) & (Y > -770) & (H > 315)] + [np.hypot(X - w[1], Y + w[2]) < 1.5 for w in views]
for m in keep_out: verge &= ~m
excl = out | under; verge &= ~under
# Grass is culled at 50 m, so it only grows within about 90 m of a route or of the beach: the rest of the open ground reads .2.
small = (path > .08)[:N // 8 * 8, :N // 8 * 8].reshape(N // 8, 8, N // 8, 8).any((1, 3)); reach = small.copy(); k = int(90 / (8 * S))
for dy in range(-k, k + 1):
    for dx in range(-k, k + 1):
        if math.hypot(dx, dy) <= k: reach |= np.roll(np.roll(small, dy, 0), dx, 1)
near = np.zeros((N, N), bool); near[:N // 8 * 8, :N // 8 * 8] = reach.repeat(8, 0).repeat(8, 1); near |= np.hypot(X + 311, Y - 879) < 90.
# Slab outcrops: where the script slabs of the moor stood (moor_meshes.py, SLABS): x, y, radius, lean (x, y north).
SLABS = [(-56.2, -650, 11., (.64, .31)), (-47, -656, 7., (.55, .48)), (-62, -608, 10., (-.31, .95)), (-43, -605, 6.5, (-.31, .95)), (-91, -586, 7.5, (-.2, 1.))]
slab = np.zeros((N, N), np.float32); rng = np.random.default_rng(7)
wob = np.sin(X * .9 + 1.7 * np.sin(Y * .5)) * np.cos(Y * .8 - X * .3)
for x, y, r, (lx, ly) in SLABS:
    d = np.hypot(X - x, Y + y) * (1 + .14 * wob)
    yaw = (math.degrees(math.atan2(-ly, lx)) + 90.) % 360.                        # turns the slab so its top leans that way
    slab = np.where((d < r) & (slab == 0), .2 + .8 * yaw / 360., slab)
# The ruined arch on the crest is the landmark of painting 02: nothing large between it and the camera.
_w = next(w for w in views if w[0] == '02'); _az = math.radians(_w[4]) + math.atan(.221 * math.tan(math.radians(_w[6] / 2))); _dx, _dy = X - _w[1], -Y - _w[2]
_along = _dx * math.sin(_az) + _dy * math.cos(_az); _side = np.abs(_dx * math.cos(_az) - _dy * math.sin(_az)); arch_view = (_along > 5) & (_along < 190) & (_side < 7 + .045 * _along)
print('slab cells cleared for the arch', int(((slab > 0) & arch_view).sum())); slab[arch_view] = 0
slab[under | dilate(out, 5.)] = 0                                                  # the slabs reach 5 m from their middle
# Below the slabs' .2: .07 = Scots pines (the headland of painting 01), .13 = reeds (round the peat pools, where the script reeds stood).
reeds = dilate(raster(world('SM_MR_Reeds')[1]) | (raster(world('SM_FellGrass')[1]) | raster(world('SM_Tussocks')[1])) & (np.hypot(X + 311, Y - 879) < 45), 1.8) & ~out
# Not on the shingle, and a gap round the driftwood root of painting 01 (step3c.py, heroes) and in front of it, so the camera sees it.
_s = np.clip(((X + 316.2) * 6.2 + (Y - 887) * 6.) / (6.2 ** 2 + 6. ** 2), 0, 1); reeds &= ~raster(world('SM_Shingle')[1]) & (np.hypot(X + 316.2 - 6.2 * _s, Y - 887 - 6. * _s) > 1.9)
pines = (X > -400) & (X < -150) & (Y > 535) & (Y < 665) & ~under & (H > 62)
sites = dilate(raster(world('SM_RG_Firs')[1]), .6) & ~out & ~under              # .03 = trees may stand here whatever the ground (snow, rock): the script firs of the gate did
slab = np.where(slab > 0, slab, np.where(reeds, .13, np.where(pines, .07, np.where(sites, .03, 0.))))
# Cliff faces: the sea stack in the loch and the rock faces of the headland (SM_LochStrata before).
cliff = ((np.hypot(X + 423, Y - 677) < 40) & (slope > 34) & (H > 56)) | ((X > -392) & (X < -160) & (Y > 545) & (Y < 652) & (slope > 33) & (H > 58))
# River gate: scanned faces in patches on the steep ground, 9 m clear of every route and building (half the longest block).
# The gorge behind it keeps its fast rock skins; only the wall beside the cliff walk has scans (cliff_walk.py).
steep = (np.abs(X) < 260) & (Y > 20) & (Y < 535) & (slope > 42) & ~under & near & ~dilate(out, 9.)
patch = np.sin(X * .071 + 2.1 * np.sin(Y * .043)) * np.cos(Y * .063 - 1.7 * np.sin(X * .037 + 1.))
gorge = steep & (patch > .45); cliff |= gorge
cliff &= ~out
spire = np.clip(1 - np.hypot(X + 423, Y - 677) / 17., 0, 1); pebbles = dilate(raster(world('SM_Shingle')[1]), .8); alpha = np.where(cliff, np.where(gorge, .5, .42), np.where(pebbles, .2, .02)); alpha = np.where(spire > 0, .7 + .3 * spire, alpha)
# No tree in front of a review camera: 14 m deep over the whole picture, 45 m in its middle, so trees can still frame it. .06 = open ground without trees.
cone = np.zeros((N, N), bool)
for w in views:
    dx, dy = X - w[1], -Y - w[2]; off = np.abs((np.degrees(np.arctan2(dx, dy)) - w[4] + 180) % 360 - 180); dist = np.hypot(dx, dy); cone |= ((dist < 14) & (off < w[6] / 2 + 6)) | ((dist < 45) & (off < w[6] * .3))
cone |= arch_view; alpha = np.where(cone & (alpha < .05), .06, alpha)
# .12 = young trees only: 12 m on the right of the valley track and its fence, and a wedge towards the gate, so painting 04 can see it.
_w = next(w for w in views if w[0] == '04'); _dx, _dy = X - _w[1], -Y - _w[2]; _off = (np.degrees(np.arctan2(_dx, _dy)) - _w[4] + 180) % 360 - 180; _dist = np.hypot(_dx, _dy)
fence = raster(world('SM_RG_Timber')[1]) & (Y > 225) & (Y < 372); young = (dilate(fence, 12.) & (Y > 225) & (Y < 372) & (_off > -4)) | ((_off > -5) & (_off < np.interp(_dist, (0, 150, 200, 285), (9.5, 9.5, 5.5, 5.))) & (_dist > 14) & (_dist < 285))
alpha = np.where(young & (alpha < .1), np.where(dilate(fence, 3.) | (_dist < 12), .06, .12), alpha)      # nothing taller than grass within 3 m of the fence itself
# .3 = the stones of the river below the gate: 3 m into the water and 2.5 m up the bank.
river = under & (Y < 520); bank = ((dilate(~under, 3.) & river) | (dilate(river, 2.5) & ~under)) & ~out; alpha = np.where(bank & (alpha < .15), .3, alpha)
print('river bank', int(bank.sum()), 'old fir sites', int(sites.sum()), flush=True)
q = (np.arange(2048) + .5) * (2016. / 2048.); i = np.rint(q).astype(int)
rgba = np.stack([np.where(verge, .6, np.where(excl, 1., np.where(near, 0., .2))), drift.astype(np.float32), slab, alpha.astype(np.float32)], 2)[i][:, i]
img = bpy.data.images.new('pcg', 2048, 2048, alpha=True, float_buffer=False); img.colorspace_settings.name = 'Non-Color'
img.pixels.foreach_set(rgba[::-1].astype(np.float32).ravel()); img.filepath_raw = str(G / 'pcg_masks.png'); img.file_format = 'PNG'; img.save()
np.stack([rgba[..., 0], np.where(verge, .4, out.astype(np.float32))[i][:, i], rgba[..., 3]], 2).__mul__(255).astype(np.uint8).tofile(G / 'pcg_check.raw')   # exclusion, routes and buildings only, cliffs: step3_pcg.py checks the instances against it
print('CELLS', json.dumps(report), 'driftwood', int((drift > .1).sum()), 'slab', int((slab > .15).sum()), 'young trees', int(young.sum()), 'near a route', round(float((near & ~excl).mean()), 3), 'reeds', int(reeds.sum()), 'shore off the shingle', int(((drift > .12) & ~pebbles).sum()), 'pines', int(pines.sum()), 'cliff', int(cliff.sum()), 'of them in the gate and gorge', int(gorge.sum()), 'of steep', int(steep.sum()), flush=True)
# Level ground for the test clusters: turf, slope under 9 degrees over 50 x 34 m, inside the test patch (x -375..0, y -1000..-625).
best = []
for r in range(1660, 1990, 8):
    for c in range(640, 1000, 8):
        s = slope[r - 17:r + 17, c - 25:c + 25]; e = excl[r - 17:r + 17, c - 25:c + 25]
        if s.shape == (34, 50) and e.mean() < .02 and (H[r - 17:r + 17, c - 25:c + 25] > 61).all(): best.append((float(np.percentile(s, 90)), round(float(ax[c]), 1), round(float(-ax[r]), 1), round(float(H[r, c]), 1)))
print('LEVEL', sorted(best)[:4], flush=True)
