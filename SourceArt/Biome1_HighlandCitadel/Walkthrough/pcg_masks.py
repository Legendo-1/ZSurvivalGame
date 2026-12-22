"""Realism Step 3: the mask the PCG graphs read (Specs/STEP3_ORGANIC_PALETTE.md), and a stand-in tree for testing Pass 1.
blender -b --factory-startup --python pcg_masks.py -- <Saved/HighCitadel> <SourceArt/Environment/Shared/Meshes>
Reads Ground/land.r16 and Ground/masks.png (ground_layers.py first), and the script meshes for what must stay clear.
Writes Ground/pcg_masks.png, 2048 x 2048 over the 2 km landscape, one texel about 1 m:
  R  exclusion (PCG_BuildPad_Exclusion): route, roads and streets, pads and buildings, ruins and fences, water, and a
     few metres round the player start and the review cameras
  G  driftwood: the band a storm reaches on the loch shore, strongest on the beach of view 01
  B  slab outcrops: 0 = none, otherwise .2 + .8 * yaw / 360, so every slab of one outcrop leans the same way
  A  cliff faces (the sea stack and the rocky headland) = .5; the spire on the stack = .7 at its foot to 1 at its middle;
     .2 = the loose pebbles of SM_Shingle, which lie about 15 cm deep on the beach; .02 = none (0 would make the PNG import
     rewrite the colours)
and Meshes/SM_HC_TestFir.fbx: one of the script firs, only to try the tree pass until the Fab conifers arrive."""
import json, math, sys
from pathlib import Path
import bpy
import numpy as np

root, meshes = (Path(p) for p in sys.argv[sys.argv.index('--') + 1:][:2])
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
out = dilate(path > .08, 1.6)
report = {'route and roads': int(out.sum())}
CLEAR = {'SM_MR_Ruins': 1.4, 'SM_FellFence': .8, 'SM_RG_Gate': 3., 'SM_RG_Iron': 1., 'SM_TH_Overlook': 2., 'SM_TH_Cloister': 2., 'SM_TH_Hall': 2.,
         'SM_VX_Street': 2., 'SM_VX_CliffLane': 2., 'SM_VX_GorgeWalk': 2., 'SM_VX_AscentWalk': 2., 'SM_VX_CitadelGate': 2., 'SM_VX_CitadelBridge': 2.,
         'SM_VX_EastGate': 2., 'SM_VX_Refuge': 2., 'SM_VX_Ironwork': 1.}
for name, radius in CLEAR.items():
    if not (root / (name + '.fbx')).exists(): print('no file for', name, flush=True); continue
    m = dilate(raster(world(name)[1]), radius); report[name] = int(m.sum()); out |= m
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
excl = out | under
# Slab outcrops: where the script slabs of the moor stood (moor_meshes.py, SLABS): x, y, radius, lean (x, y north).
SLABS = [(-56.2, -650, 11., (.64, .31)), (-47, -656, 7., (.55, .48)), (-62, -608, 10., (-.31, .95)), (-43, -605, 6.5, (-.31, .95)), (-91, -586, 7.5, (-.2, 1.))]
slab = np.zeros((N, N), np.float32); rng = np.random.default_rng(7)
wob = np.sin(X * .9 + 1.7 * np.sin(Y * .5)) * np.cos(Y * .8 - X * .3)
for x, y, r, (lx, ly) in SLABS:
    d = np.hypot(X - x, Y + y) * (1 + .14 * wob)
    yaw = (math.degrees(math.atan2(-ly, lx)) + 90.) % 360.                        # turns the slab so its top leans that way
    slab = np.where((d < r) & (slab == 0), .2 + .8 * yaw / 360., slab)
slab[under | dilate(out, 3.)] = 0                                                  # the slabs reach 4 m from their middle
# Cliff faces: the sea stack in the loch and the rock faces of the headland (SM_LochStrata before).
cliff = ((np.hypot(X + 423, Y - 677) < 40) & (slope > 34) & (H > 56)) | ((X > -392) & (X < -160) & (Y > 545) & (Y < 652) & (slope > 33) & (H > 58))
cliff &= ~out
spire = np.clip(1 - np.hypot(X + 423, Y - 677) / 17., 0, 1); pebbles = dilate(raster(world('SM_Shingle')[1]), .8); alpha = np.where(cliff, .5, np.where(pebbles, .2, .02)); alpha = np.where(spire > 0, .7 + .3 * spire, alpha)
q = (np.arange(2048) + .5) * (2016. / 2048.); i = np.rint(q).astype(int)
rgba = np.stack([excl.astype(np.float32), drift.astype(np.float32), slab, alpha.astype(np.float32)], 2)[i][:, i]
img = bpy.data.images.new('pcg', 2048, 2048, alpha=True, float_buffer=False); img.colorspace_settings.name = 'Non-Color'
img.pixels.foreach_set(rgba[::-1].astype(np.float32).ravel()); img.filepath_raw = str(G / 'pcg_masks.png'); img.file_format = 'PNG'; img.save()
np.stack([rgba[..., 0], out[i][:, i].astype(np.float32), rgba[..., 3]], 2).__mul__(255).astype(np.uint8).tofile(G / 'pcg_check.raw')   # exclusion, routes and buildings only, cliffs: step3_pcg.py checks the instances against it
print('CELLS', json.dumps(report), 'driftwood', int((drift > .1).sum()), 'slab', int((slab > 0).sum()), 'cliff', int(cliff.sum()), flush=True)
# Level ground for the test clusters: turf, slope under 9 degrees over 50 x 34 m, inside the test patch (x -375..0, y -1000..-625).
best = []
for r in range(1660, 1990, 8):
    for c in range(640, 1000, 8):
        s = slope[r - 17:r + 17, c - 25:c + 25]; e = excl[r - 17:r + 17, c - 25:c + 25]
        if s.shape == (34, 50) and e.mean() < .02 and (H[r - 17:r + 17, c - 25:c + 25] > 61).all(): best.append((float(np.percentile(s, 90)), round(float(ax[c]), 1), round(float(-ax[r]), 1), round(float(H[r, c]), 1)))
print('LEVEL', sorted(best)[:4], flush=True)
# A stand-in tree: the script fir with the most vertices near its own trunk.
obs, v = world('SM_TH_Firs'); o = obs[0]
import bmesh
bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); bm.verts.ensure_lookup_table()
p = np.array([w.co for w in bm.verts]); c = np.round(p[:, :2] / 1.5).astype(int); keys, inv, cnt = np.unique(c, axis=0, return_inverse=True, return_counts=True)
for k in np.argsort(-cnt):                                                        # one tree: nothing else above or below it on the cliff
    centre = keys[k] * 1.5; near = np.hypot(p[:, 0] - centre[0], p[:, 1] - centre[1]) < 2.6
    if 9. < np.ptp(p[near, 2]) < 22.: break
bmesh.ops.delete(bm, geom=[w for w, k in zip(list(bm.verts), near) if not k], context='VERTS')
p = np.array([w.co for w in bm.verts]); lo, hi = p.min(0), p.max(0); trunk = p[p[:, 2] < lo[2] + .6][:, :2].mean(0)
bmesh.ops.translate(bm, verts=bm.verts, vec=(-trunk[0], -trunk[1], -lo[2]))
me = bpy.data.meshes.new('SM_HC_TestFir'); bm.to_mesh(me); bm.free()
for m in o.data.materials: me.materials.append(m)
t = bpy.data.objects.new('SM_HC_TestFir', me); bpy.context.scene.collection.objects.link(t); bpy.data.objects.remove(o)
bpy.ops.object.select_all(action='DESELECT'); t.select_set(True); bpy.context.view_layer.objects.active = t
bpy.ops.export_scene.fbx(filepath=str(meshes / 'SM_HC_TestFir.fbx'), use_selection=True, object_types={'MESH'}, axis_forward='-Y', axis_up='Z', use_triangles=True,
                         bake_anim=False, mesh_smooth_type='FACE', apply_scale_options='FBX_SCALE_UNITS', colors_type='LINEAR')
me.calc_loop_triangles(); print('FIR', len(me.loop_triangles), 'triangles', (hi - lo).round(2), [m.name for m in me.materials], flush=True)
