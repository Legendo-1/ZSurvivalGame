"""Realism Step 3: turn the Poly Haven scans into game meshes (Docs/Biomes/Biome1_HighlandCitadel/Specs/STEP3_ORGANIC_PALETTE.md).
blender -b --factory-startup --python prepare_models.py -- <PolyHaven> <Meshes>
Reads what fetch_models.py downloaded, LOD0 only, and writes to <Meshes>:
  SM_HC_*.fbx     one mesh per file, real size, +Z up, pivot at the base centre (middle of the footprint, lowest point),
                  with UCX_ convex hulls where the player can bump into it
  T_HC_*_D.png    fern only: colour + opacity in alpha
  meshes.json     per mesh: triangles, size, hulls, metres per UV unit (for the detail normal) and mean albedo
Changes to the scans: R4 is split into its six rocks and the fern into its four plants. R5 is an open sheet seen from
one side, so it gets a back that meets the front exactly along its edge, box-mapped (3 m per UV unit) in a second material
slot for a tiling rock. D4 is assembled into a pile from its three branches."""
import json, math, sys
from pathlib import Path
import bpy, bmesh
import numpy as np
from mathutils import Matrix, Vector

src, dst = (Path(p) for p in sys.argv[sys.argv.index('--') + 1:][:2])
dst.mkdir(parents=True, exist_ok=True)
info = {}


def load(sid):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(src / sid / (sid + '.fbx')))
    obs = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    keep = [o for o in obs if 'LOD' not in o.name or o.name.endswith('LOD0')]
    for o in list(bpy.context.scene.objects):
        if o not in keep: bpy.data.objects.remove(o)
    for o in keep:
        o.data.transform(o.matrix_world); o.matrix_world = Matrix.Identity(4); o.parent = None
    return sorted(keep, key=lambda o: o.name)


def verts(me):
    v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); return v.reshape(-1, 3)


def albedo(sid):
    img = bpy.data.images.load(str(src / sid / (sid + '_diff.jpg'))); img.colorspace_settings.name = 'Non-Color'
    w, h = img.size; a = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(a); bpy.data.images.remove(img)
    a = a.reshape(-1, 4)[::7, :3]
    return np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)


def used_albedo(me, sid):
    """Mean linear albedo at the mesh's own UVs (the unused parts of an atlas don't count)."""
    img = bpy.data.images.load(str(src / sid / (sid + '_diff.jpg'))); img.colorspace_settings.name = 'Non-Color'
    w, h = img.size; a = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(a); bpy.data.images.remove(img)
    a = a.reshape(h, w, 4)
    uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)[front_loops(me)] % 1.
    p = a[(uv[:, 1] * (h - 1)).astype(int), (uv[:, 0] * (w - 1)).astype(int), :3]
    return np.where(p <= .04045, p / 12.92, ((p + .055) / 1.055) ** 2.4).mean(0)


def front_loops(me):
    """Loops of the scanned faces (material slot 0)."""
    return np.array([i for p in me.polygons if p.material_index == 0 for i in p.loop_indices])


def metres_per_uv(me):
    me.calc_loop_triangles()
    t = np.array([(l.loops[0], l.loops[1], l.loops[2]) for l in me.loop_triangles if l.material_index == 0][::5]); v = verts(me)
    vi = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', vi)
    uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
    p = v[vi[t]]; q = uv[t]
    a3 = np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1).sum()
    d1, d2 = q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]
    return float(math.sqrt(a3 / max(np.abs(d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]).sum(), 1e-9)))


def directions(n):
    i = np.arange(n) + .5; z = 1 - 2 * i / n; a = math.pi * (1 + 5 ** .5) * i; r = np.sqrt(1 - z * z)
    return np.stack([r * np.cos(a), r * np.sin(a), z], 1)


def hull(points, n=40):
    """A convex hull of the outermost points in n directions: few faces, never outside the rock."""
    pts = points[np.unique(np.argmax(points @ directions(n).T, axis=0))]
    bm = bmesh.new()
    for p in pts: bm.verts.new(p)
    r = bmesh.ops.convex_hull(bm, input=bm.verts)
    bmesh.ops.delete(bm, geom=list({g for g in r['geom_interior'] + r['geom_unused'] if isinstance(g, bmesh.types.BMVert)}), context='VERTS')
    me = bpy.data.meshes.new('ucx'); bm.to_mesh(me); bm.free()
    return me


def cells(v, nx, ny, nz):
    """Split points into a grid, with a little overlap, for one hull per cell."""
    lo, hi = v.min(0), v.max(0); out = []
    for i in range(nx):
        for j in range(ny):
            for k in range(nz):
                f0 = np.array([i / nx, j / ny, k / nz]); f1 = np.array([(i + 1) / nx, (j + 1) / ny, (k + 1) / nz])
                a = lo + (hi - lo) * f0 - .04; b = lo + (hi - lo) * f1 + .04
                p = v[((v >= a) & (v <= b)).all(1)]
                if len(p) > 12 and (np.ptp(p, 0) > .03).all(): out.append(p)
    return out


def finish(name, ob, sid, slot, split=None, n=40, sink=0.):
    """Pivot to the base centre, hulls, export, record."""
    me = ob.data; v = verts(me)
    lo, hi = v.min(0), v.max(0); c = Vector(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]))
    me.transform(Matrix.Translation(-c)); v = verts(me)
    ob.name = name; me.name = name
    back = np.array([p.material_index for p in me.polygons]) == 1 if ob.get('backed') else np.zeros(len(me.polygons), bool)
    me.materials.clear(); me.materials.append(bpy.data.materials.new(sid))
    if back.any(): me.materials.append(bpy.data.materials.new('back'))
    for p, k in zip(me.polygons, back): p.material_index = int(k); p.use_smooth = True
    hulls = []
    if split:
        for k, p in enumerate(cells(v, *split)):
            h = bpy.data.objects.new('UCX_%s_%02d' % (name, k + 1), hull(p, n)); bpy.context.scene.collection.objects.link(h); hulls.append(h)
    bpy.ops.object.select_all(action='DESELECT')
    for o in [ob] + hulls: o.select_set(True)
    bpy.context.view_layer.objects.active = ob
    assert bpy.ops.export_scene.fbx(filepath=str(dst / (name + '.fbx')), use_selection=True, object_types={'MESH'}, axis_forward='-Y', axis_up='Z',
                                    use_triangles=True, bake_anim=False, mesh_smooth_type='FACE', use_tspace=False,
                                    apply_scale_options='FBX_SCALE_UNITS') == {'FINISHED'}
    me.calc_loop_triangles()
    alb = used_albedo(me, sid)
    info[name] = dict(slot=slot, source=sid, triangles=len(me.loop_triangles), size=[round(float(x), 3) for x in np.ptp(v, 0)], hulls=len(hulls),
                      hull_triangles=sum(len(h.data.polygons) for h in hulls), metres_per_uv=round(metres_per_uv(me), 3),
                      albedo=[round(float(x), 4) for x in alb], sink=sink)
    print('MESH', name, json.dumps(info[name]), flush=True)
    for h in hulls: bpy.data.objects.remove(h)


def close_sheet(ob, k=.34, body=1.5, gap=None):
    """Close an open scan sheet: weld, then add a back whose depth is mirrored about the smooth surface through the edge and
    bulges body metres away from it in the middle, so the slab has mass when seen from its narrow side.
    gap: the back stays at least this far behind the front, also behind a cave."""
    bm = bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    # Keep the largest connected piece.
    left = set(bm.verts); best = []
    while left:
        stack = [next(iter(left))]; piece = []; left.discard(stack[0])
        while stack:
            x = stack.pop(); piece.append(x)
            for e in x.link_edges:
                y = e.other_vert(x)
                if y in left: left.discard(y); stack.append(y)
        if len(piece) > len(best): best = piece
    keep = set(best); bmesh.ops.delete(bm, geom=[x for x in bm.verts if x not in keep], context='VERTS')
    bm.verts.index_update(); bm.normal_update()
    v = np.array([x.co for x in bm.verts], np.float64)
    nrm = np.array([f.normal * f.calc_area() for f in bm.faces]).sum(0); nrm /= np.linalg.norm(nrm)   # the way the sheet faces
    depth = v @ nrm
    edge = np.zeros(len(v), bool)
    for e in bm.edges:
        if len(e.link_faces) == 1:
            for x in e.verts: edge[x.index] = True
    E = np.array([(e.verts[0].index, e.verts[1].index) for e in bm.edges])
    deg = np.bincount(E.ravel(), minlength=len(v)).astype(float)
    b = np.where(edge, depth, depth[edge].mean())
    for _ in range(6000):      # relax to the smooth (harmonic) surface that hangs from the edge
        s = np.bincount(E[:, 0], b[E[:, 1]], len(v)) + np.bincount(E[:, 1], b[E[:, 0]], len(v))
        b = np.where(edge, depth, s / np.maximum(deg, 1))
    t = np.zeros(len(v))        # a dome over the sheet: 0 at the edge, 1 in the middle
    for _ in range(9000):
        s = np.bincount(E[:, 0], t[E[:, 1]], len(v)) + np.bincount(E[:, 1], t[E[:, 0]], len(v))
        t = np.where(edge, 0., s / np.maximum(deg, 1) + 1.)
    t = np.sqrt(t / t.max())
    to = b - k * np.abs(depth - b) - body * t
    if gap: to = np.minimum(to, depth - gap * np.minimum(1., t * 4.))
    back = v + (to - depth)[:, None] * nrm
    uv = bm.loops.layers.uv.active
    front = [([l.vert.index for l in f.loops], [l[uv].uv.copy() for l in f.loops]) for f in bm.faces]   # before any new vertex shifts the indices
    new = [x if edge[i] else bm.verts.new(back[i]) for i, x in enumerate(list(bm.verts))]
    for ids, uvs in front:
        vs = [new[i] for i in ids]
        try: g = bm.faces.new(vs[::-1])
        except ValueError: continue
        g.material_index = 1; g.normal_update(); ax = max(range(3), key=lambda i: abs(g.normal[i])); i, j = [(1, 2), (0, 2), (0, 1)][ax]
        for l in g.loops: l[uv].uv = (l.vert.co[i] / 3., l.vert.co[j] / 3.)
    bm.normal_update()
    holes = sum(1 for e in bm.edges if len(e.link_faces) == 1)
    me = bpy.data.meshes.new('closed'); bm.to_mesh(me); bm.free()
    me.uv_layers[0].name = ob.data.uv_layers[0].name
    me.materials.append(None); me.materials.append(None)
    o = bpy.data.objects.new('closed', me); o['backed'] = 1; bpy.context.scene.collection.objects.link(o); bpy.data.objects.remove(ob)
    print('CLOSED', len(v), 'edge vertices', int(edge.sum()), 'open edges left', holes, 'faces', [round(float(x), 2) for x in nrm], flush=True)
    return o


def join(obs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]; bpy.ops.object.join(); return obs[0]


o, = load('rock_face_01'); finish('SM_HC_Cliff_Tall', o, 'rock_face_01', 'R1', (4, 2, 3))
o, = load('mountainside'); finish('SM_HC_Cliff_Ledge', o, 'mountainside', 'R2', (3, 2, 4))
o, = load('boulder_01'); finish('SM_HC_Boulder_Large', o, 'boulder_01', 'R3', (2, 2, 1), sink=.12)
names = [o.name for o in load('rock_moss_set_01')]
for i, n in enumerate(names):
    for o in load('rock_moss_set_01'):
        if o.name != n: bpy.data.objects.remove(o)
        else: keep = o
    finish('SM_HC_Rock_Moss_%s' % 'ABCDEF'[i], keep, 'rock_moss_set_01', 'R4', (1, 1, 1), 48, sink=.45)
o, = load('rock_face_02'); finish('SM_HC_Slab', close_sheet(o), 'rock_face_02', 'R5', (3, 1, 3), sink=.35)
o, = load('dead_tree_trunk_02'); finish('SM_HC_Log', o, 'dead_tree_trunk_02', 'D1', (5, 1, 1), 24, sink=.08)
o, = load('dead_tree_trunk'); finish('SM_HC_Driftwood', o, 'dead_tree_trunk', 'D2', (3, 1, 1), 24, sink=.04)
o, = load('tree_stump_01'); finish('SM_HC_Stump', o, 'tree_stump_01', 'D3', (1, 1, 1), 40, sink=.14)
parts = load('dry_branches_medium_01'); rng = np.random.default_rng(5); pile = []
for i in range(9):
    s = parts[(0, 1, 0, 2, 1, 0, 1, 2, 0)[i]]; c = s.copy(); c.data = s.data.copy(); bpy.context.scene.collection.objects.link(c)
    v = verts(c.data); mid = (v.min(0) + v.max(0)) / 2
    k = rng.uniform(.85, 1.2)
    T = (Matrix.Translation((rng.normal(0, .22), rng.normal(0, .16), .05 + .035 * i)) @ Matrix.Rotation(rng.uniform(0, 6.283), 4, 'Z')
         @ Matrix.Rotation(rng.normal(0, .14), 4, 'X') @ Matrix.Rotation(rng.normal(0, .14), 4, 'Y') @ Matrix.Scale(k, 4) @ Matrix.Translation(-Vector(mid)))
    c.data.transform(T); pile.append(c)
for s in parts: bpy.data.objects.remove(s)
finish('SM_HC_BranchPile', join(pile), 'dry_branches_medium_01', 'D4', sink=.03)
names = [o.name for o in load('fern_02')]
for i, n in enumerate(names):
    for o in load('fern_02'):
        if o.name != n: bpy.data.objects.remove(o)
        else: keep = o
    finish('SM_HC_Fern_%s' % 'ABCD'[i], keep, 'fern_02', 'G3 stand-in', sink=.02)
(dst / 'meshes.json').write_text(json.dumps(info, indent=1))
# Fern colour + opacity in one texture.
bpy.ops.wm.read_factory_settings(use_empty=True)
d = bpy.data.images.load(str(src / 'fern_02/fern_02_diff.jpg')); d.colorspace_settings.name = 'Non-Color'
a = bpy.data.images.load(str(src / 'fern_02/fern_02_alpha.png')); a.colorspace_settings.name = 'Non-Color'
w, h = d.size; x = np.empty(w * h * 4, np.float32); d.pixels.foreach_get(x); y = np.empty(w * h * 4, np.float32); a.pixels.foreach_get(y)
x = x.reshape(-1, 4); al = y.reshape(-1, 4)[:, 0]; x[:, 3] = np.maximum(al, .005)
img = bpy.data.images.new('T_HC_fern_02_D', w, h, alpha=True, float_buffer=False); img.colorspace_settings.name = 'Non-Color'
img.pixels.foreach_set(x.ravel()); img.filepath_raw = str(dst / 'T_HC_fern_02_D.png'); img.file_format = 'PNG'; img.save()
print('DONE', len(info))
