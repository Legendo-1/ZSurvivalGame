"""Realism Step 3c: takes the script-made paper firs out of the rock meshes of the town, gorge and chasm (views 07 to 18), with the six of the citadel terrace, and lists
those of the far belts (SM_PineBelts, all over the valley).
blender -b --factory-startup --python cone_firs.py -- <Saved/HighCitadel> [write] [fresh]
The firs (stacked cones, slot Pine, on an Oak trunk) are part of SM_VX_CragPines, SM_VX_ChasmWall, SM_VX_PassRock and SM_VX_CitadelRock. Finds every one,
writes cone_firs.json beside this file (foot, height, width, distance from the route, metres) and, with write, saves the meshes
without them over the FBX in Saved/HighCitadel. The originals are kept in Step3c/With_firs; fresh takes new ones, after town_meshes.py
has rebuilt the rock (it runs this itself). step3c.py, stage chasmfirs, imports the meshes and stands real trees on the same spots."""
import bpy, json, math, shutil, sys
from pathlib import Path
import numpy as np
args = sys.argv[sys.argv.index('--') + 1:]; root = Path(args[0]).resolve(); here = Path(__file__).resolve().parent; write, fresh = 'write' in args, 'fresh' in args
NAMES = ('SM_VX_CragPines', 'SM_VX_ChasmWall', 'SM_VX_PassRock', 'SM_VX_CitadelRock')
keep = root / 'Step3c/With_firs'; keep.mkdir(parents=True, exist_ok=True)
road = np.array([p[:3] for p in json.loads((root / 'site.json').read_text())['road']], float)


def from_route(x, y):
    a, b = road[:-1, :2], road[1:, :2]; d = b - a; t = np.clip(((np.array([x, y]) - a) * d).sum(1) / np.maximum((d * d).sum(1), 1e-9), 0, 1); return float(np.hypot(*(a + d * t[:, None] - (x, y)).T).min())


def pieces(me, tris, vert_id):
    """Connected parts of the given triangles, by welded position."""
    parent = {}
    def find(a):
        while parent.setdefault(a, a) != a: parent[a] = parent[parent[a]]; a = parent[a]
        return a
    for t in vert_id[tris]:
        r = find(int(t[0]))
        for k in t[1:]: parent[find(int(k))] = r
    root_ = np.array([find(int(k)) for k in vert_id[tris][:, 0]]); return [np.nonzero(root_ == r)[0] for r in np.unique(root_)]


firs = []
for name in NAMES:
    src = keep / (name + '.fbx')
    if fresh or not src.exists(): shutil.copy2(root / (name + '.fbx'), src)
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=str(src), axis_forward='-Y', axis_up='Z', colors_type='LINEAR'); before = after = 0
    for o in [o for o in bpy.context.scene.objects if o.type == 'MESH']:
        me = o.data; M = np.array(o.matrix_world); v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        slots = [m.name.split('.')[0] if m else '' for m in me.materials]; poly = np.array([p.material_index for p in me.polygons]); before += len(poly); gone = np.zeros(len(poly), bool)
        ids = np.unique(np.round(v / .002).astype(np.int64), axis=0, return_inverse=True)[1].ravel(); corner = [list(p.vertices) for p in me.polygons]
        def parts(slot):
            idx = np.nonzero(poly == slot)[0]
            if not len(idx): return []
            T, own = [], []
            for i in idx:
                c = corner[i]
                for k in range(1, len(c) - 1): T.append((c[0], c[k], c[k + 1])); own.append(i)
            T, own = np.array(T), np.array(own); return [(np.unique(own[g]), v[np.unique(T[g])]) for g in pieces(me, T, ids)]
        cones = [(f, q) for i, s in enumerate(slots) if 'Pine' in s for f, q in parts(i)]; trunks = [(f, q) for i, s in enumerate(slots) if 'Oak' in s for f, q in parts(i)]; used = [False] * len(trunks); trees = {}; loose = 0
        for k, (f, q) in enumerate(trunks):
            c = (q.min(0) + q.max(0)) / 2; w = np.ptp(q[:, :2], 0).max(); h = np.ptp(q[:, 2])
            if h > 3 and w < h * .25: trees[k] = dict(x=float(np.median(q[q[:, 2] < q[:, 2].min() + .3 * h][:, 0])), y=float(np.median(q[q[:, 2] < q[:, 2].min() + .3 * h][:, 1])), z0=float(q[:, 2].min()), top=float(q[:, 2].max()), faces=[f], cones=0, wide=0.)
        for f, q in cones:
            c = q.mean(0); best = min(trees.values(), key=lambda t: math.hypot(t['x'] - c[0], t['y'] - c[1]) + (0 if t['z0'] - 2 < c[2] < t['top'] + 3 else 99), default=None)
            if best is None or math.hypot(best['x'] - c[0], best['y'] - c[1]) > 4 or not best['z0'] - 2 < c[2] < best['top'] + 4: gone[f] = True; loose += 1; continue
            best['faces'].append(f); best['cones'] += 1; best['wide'] = max(best['wide'], float(np.ptp(q[:, :2], 0).max()) / 2); best['top'] = max(best['top'], float(q[:, 2].max()))
        for t in trees.values():
            if not t['cones']: continue
            for f in t['faces']: gone[f] = True
            foot = t['z0'] + 2.; firs.append(dict(mesh=name, x=round(t['x'], 2), y=round(t['y'], 2), z=round(foot, 2), h=round(t['top'] - foot, 2), w=round(t['wide'], 2), route=round(from_route(t['x'], t['y']), 1)))
        # The two trees at the lip of the falls are built from beams (crossing_meshes.py): the windswept pine, and a dead one beside it.
        for x, y, h, kind in ((35.65, 251.3, 8.5, 'dead'), (34.3, 249.3, 5.6, 'lip')) if name == 'SM_VX_ChasmWall' else ():
            wood = [(f, q) for f, q in trunks if not gone[f].all() and np.hypot(*((q.min(0) + q.max(0))[:2] / 2 - (x, y))) < (3.6 if kind == 'lip' else 1.6)]
            for f, q in wood: gone[f] = True
            foot = min(q[:, 2].min() for f, q in wood) + 1.; firs.append(dict(mesh=name, x=x, y=y, z=round(float(foot), 2), h=h, w=2.4, route=round(from_route(x, y), 1), kind=kind)); print('  beams of the', kind, 'tree', len(wood))
        rest = [q for f, q in trunks if not gone[f].all()]; print('  loose cones', loose, '| Oak pieces left', len(rest), '| Pine faces left', int((~gone & np.isin(poly, [i for i, s in enumerate(slots) if 'Pine' in s])).sum()), [q.mean(0).round(1).tolist() for q in rest[:4]])
        after += int((~gone).sum())
        if write and gone.any():
            import bmesh
            b = bmesh.new(); b.from_mesh(me); b.faces.ensure_lookup_table(); bmesh.ops.delete(b, geom=[b.faces[i] for i in np.nonzero(gone)[0]], context='FACES'); b.to_mesh(me); b.free()
    print('MESH', name, 'objects', len(bpy.context.scene.objects), 'faces', before, '->', after, 'slots', slots, 'trees', sum(f['mesh'] == name for f in firs), flush=True)
    if write: bpy.ops.export_scene.fbx(filepath=str(root / (name + '.fbx')), use_selection=False, object_types={'MESH'}, axis_forward='-Y', axis_up='Z', use_triangles=True, bake_anim=False,
                                       mesh_smooth_type='FACE', use_tspace=False, apply_scale_options='FBX_SCALE_UNITS', colors_type='LINEAR')      # as town_meshes.py
# The far belts: three cones per tree, no trunk (bake.py). The mesh stays as it is; step3c.py hides its actor once real trees stand there.
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=str(root / 'SM_PineBelts.fbx'), axis_forward='-Y', axis_up='Z'); o = next(o for o in bpy.context.scene.objects if o.type == 'MESH'); me = o.data
M = np.array(o.matrix_world); v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; ids = np.unique(np.round(v / .002).astype(np.int64), axis=0, return_inverse=True)[1].ravel()
T = np.array([list(p.vertices)[:3] for p in me.polygons]); belt = {}
for g in pieces(me, T, ids): q = v[np.unique(T[g])]; belt.setdefault(tuple(np.round((q.min(0) + q.max(0))[:2] / 2).astype(int)), []).append(q)
belts = []
for q in belt.values(): q = np.concatenate(q); c = (q.min(0) + q.max(0)) / 2; belts.append(dict(mesh='SM_PineBelts', x=round(float(c[0]), 2), y=round(float(c[1]), 2), z=round(float(q[:, 2].min()), 2), h=round(float(np.ptp(q[:, 2])), 2), w=round(float(np.ptp(q[:, :2], 0).max()) / 2, 2), route=round(from_route(c[0], c[1]), 1)))
b = np.array([f['route'] for f in belts]); print('BELTS', len(belts), 'within 350 m', int((b < 350).sum()), 'within 512 m', int((b < 512).sum())); near = len(firs); firs += belts
# Where the trunk really comes out: the top of the rock or the landscape at that spot, at most 5 m above the old foot. (The rock skins have no collision in the
# editor, so this can't be traced there.) up = how level the surface is.
from mathutils.bvhtree import BVHTree
from mathutils import Vector
land = np.frombuffer((root / 'Ground/land.r16').read_bytes(), '<u2').reshape(2017, 2017) * (1100. / 65536) if (root / 'Ground/land.r16').exists() else np.fromfile(root / 'HighCitadel.r16', '<u2').reshape(2017, 2017) * (1100. / 65536)
def ground(x, y): c, r = min(max((x + 1000) * 1.008, 0), 2015.9), min(max((1000 - y) * 1.008, 0), 2015.9); i, j = int(c), int(r); f, g = c - i, r - j; return float((land[j, i] * (1 - f) + land[j, i + 1] * f) * (1 - g) + (land[j + 1, i] * (1 - f) + land[j + 1, i + 1] * f) * g)
for f in firs: f['top'] = ground(f['x'], f['y']); f['land'] = round(f['top'], 2); f['up'] = 1.; f['rock'] = ''
pts = np.array([(f['x'], f['y']) for f in firs])
for name in NAMES + ('SM_RG_Cliffs', 'SM_Basalt', 'SM_TP_Rock_Spire', 'SM_TP_Rock_Northwest', 'SM_TP_Rock_GorgeW', 'SM_TP_Rock_GorgeE', 'SM_TP_Rock_Exit', 'SM_TP_Rock_Ascent'):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=str(root / (name + '.fbx')), axis_forward='-Y', axis_up='Z')
    for o in [o for o in bpy.context.scene.objects if o.type == 'MESH']:
        me = o.data; M = np.array(o.matrix_world); v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; box = (pts > v[:, :2].min(0)).all(1) & (pts < v[:, :2].max(0)).all(1)
        if not box.any(): continue
        tree = BVHTree.FromPolygons(v.tolist(), [tuple(p.vertices) for p in me.polygons])
        for i in np.nonzero(box)[0]:
            f = firs[i]; hit, n, _, _ = tree.ray_cast(Vector((f['x'], f['y'], max(f['land'], f['z']) + 5.)), Vector((0, 0, -1)), 60.)
            if hit is not None and hit.z > f['top']: f['top'] = hit.z; f['up'] = round(abs(n.z), 2); f['rock'] = name
for f in firs: f['top'] = round(f['top'], 2)
# Room beside the walks, walls and buildings, in 3D: the flat mask of step3_pcg.py can't tell a fir on a rock from the path far below it.
for f in firs: f['free'] = 99.
walls = []
for name in ('Street', 'CliffLane', 'GorgeWalk', 'AscentWalk', 'CitadelGate', 'CitadelBridge', 'EastGate', 'Ironwork', 'TurnStairs', 'WatchHouse', 'Gallery', 'CathedralFront'):
    if not (root / ('SM_VX_%s.fbx' % name)).exists(): continue
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=str(root / ('SM_VX_%s.fbx' % name)), axis_forward='-Y', axis_up='Z')
    for o in [o for o in bpy.context.scene.objects if o.type == 'MESH']:
        me = o.data; M = np.array(o.matrix_world); v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; tree = BVHTree.FromPolygons(v.tolist(), [tuple(p.vertices) for p in me.polygons]); walls.append(tree)
        for i in np.nonzero(((pts > v[:, :2].min(0) - 4) & (pts < v[:, :2].max(0) + 4)).all(1))[0]:
            f = firs[i]
            for k in np.arange(0., max(f['h'] * .7, 2.), .7):
                d = tree.find_nearest(Vector((f['x'], f['y'], f['top'] + k)), 4.)[3]
                if d is not None and d < f['free']: f['free'] = round(d, 2)
# The firs of the citadel terrace grew through its balustrade: each moves to the nearest spot with room, on the same level.
def room(x, y, z, h): return min((d for t in walls for k in np.arange(0., h * .7, .7) for d in [t.find_nearest(Vector((x, y, z + k)), 4.)[3]] if d is not None), default=4.)
for f in firs:
    if f['mesh'] != 'SM_VX_CitadelRock' or f['free'] >= 1.4: continue
    spot = next(((x, y, d) for r in np.arange(.4, 3.6, .2) for a in np.arange(0, 6.28, .26) for x, y in [(f['x'] + r * math.cos(a), f['y'] + r * math.sin(a))] if abs(ground(x, y) - f['land']) < .4 and from_route(x, y) > 3. for d in [room(x, y, f['land'], f['h'])] if d >= 1.4), None)
    if spot: print('  moved', (f['x'], f['y']), '->', [round(float(s), 2) for s in spot]); f.update(x=round(float(spot[0]), 2), y=round(float(spot[1]), 2), free=round(float(spot[2]), 2), route=round(from_route(*spot[:2]), 1)); f['land'] = f['top'] = round(ground(f['x'], f['y']), 2)
print('ROOM', 'closer than 1.3 m to a structure', sum(f['free'] < 1.3 for f in firs), 'under 4 m', sum(f['free'] < 4 for f in firs))
lift = np.array([f['top'] - f['land'] for f in firs]); print('TOP', 'on rock', sum(bool(f['rock']) for f in firs), 'lift median and most', round(float(np.median(lift[lift > 0])), 1), round(float(lift.max()), 1), 'old foot against the landscape', np.percentile([f['z'] - f['land'] for f in firs[:near]], (0, 50, 100)).round(2))
(here / 'cone_firs.json').write_text('[\n' + ',\n'.join(json.dumps(f) for f in sorted(firs, key=lambda f: f['mesh'] == 'SM_VX_CitadelRock')) + '\n]\n')
d = np.array([f['route'] for f in firs[:near]]); h = np.array([f['h'] for f in firs[:near]]); print('FIRS', near, 'height', np.percentile(h, (0, 50, 100)).round(1), 'from the route', np.percentile(d, (0, 25, 50, 75, 100)).round(0), 'within 350 m', int((d < 350).sum()), flush=True)
