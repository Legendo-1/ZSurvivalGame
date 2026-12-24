"""Realism Step 3b: turn the chosen Fab scans into game meshes and game textures.
blender -b --factory-startup --python prepare_fab.py -- <raw> <prep> <Meshes> [ids, comma separated]
Reads what the fabexport stage (Walkthrough/step3b_export.py) wrote to <raw>, and writes
  <prep>/SM_HC_*.fbx        at most 250,000 triangles, +Z up, pivot at the base centre, UCX_ hulls (rocks) or a trunk hull (trees)
  <prep>/T_FAB_<id>_D/N/M   2K (4K for the cliffs R1 and R2); plants get opacity in the alpha of D, and M = 1, roughness, translucency
  <Meshes>/fab_meshes.json  the same record per mesh as meshes.json, plus the trunk capsule of the trees
<raw> and <prep> stay in Saved: the Fab licence covers the game, not the loose files."""
import json, math, sys, time
from pathlib import Path
args = sys.argv[sys.argv.index('--') + 1:]
raw, prep, listing = (Path(p).resolve() for p in args[:3]); only = args[3].split(',') if len(args) > 3 and args[3] else []
prep.mkdir(parents=True, exist_ok=True)
# The helpers of prepare_models.py (everything above its first asset), pointed at our folders.
code = (Path(__file__).with_name('prepare_models.py')).read_text(encoding='utf-8').split("\no, = load('rock_face_01')")[0]
sys.argv = sys.argv[:sys.argv.index('--') + 1] + [str(raw), str(prep)]
exec(compile(code, 'prepare_models.py', 'exec'), globals())
RECORD = listing / 'fab_meshes.json'
info.update(json.loads(RECORD.read_text()) if RECORD.exists() else {})
# id: mesh, palette slot, triangles (a back doubles them), hull grid, sink (m at scale 1), texture size
SCANS = {
    'wfhkbgwbw': ('SM_HC_SeaStack', 'R3', 120000, (1, 1, 3), .25, 2048),
    'vefkehbva': ('SM_HC_Slab_Coast', 'R5', 280000, (3, 3, 2), 1.2, 2048),
    'uchoab3fa': ('SM_HC_Cliff_Quarry', 'R1', 145000, (4, 1, 2), .4, 4096),
    'yicqdew': ('SM_HC_Cliff_Basalt', 'R2', 150000, (3, 1, 1), .3, 4096),
    'ydyqbjds': ('SM_HC_Debris', 'R6', 20000, None, .02, 2048),
    'xfplcbf': ('SM_HC_Boulder_Nordic', 'R4', 60000, (2, 2, 1), .15, 2048),
    'rlthg': ('SM_HC_DeadTree_Tall', 'T3', 120000, 'trunk', .15, 2048),
    'qlEtl': ('SM_HC_DeadTree_Forked', 'T3', 100000, 'trunk', .15, 2048),
    'vdeled3va': ('SM_HC_DeadTree_Pruned', 'T3', 100000, 'trunk', .15, 2048),
    'ximcbcns': ('SM_HC_Stump_Gnarled', 'D3', 60000, (2, 1, 1), .06, 2048),
}
CUTS = {'vefkehbva': 1.5}      # a block cut out of a bigger scan: open across the flat rear (largest y), which gets a rough rock cap that bulges this many metres
BACKS = {'uchoab3fa': 1.4, 'yicqdew': .7}     # open sheets, scanned from the front: a back that bulges this many metres, in a second material slot
PLANTS = ('wmqlahuqx', 'seEoW', 'rhDso', 'wlykecdia', 'vdknafgha', 'sjllX', 'rbdoo', 'slBjG', 'wk2oaeyqx', 'tdcrdbur')


def pixels(path):
    img = bpy.data.images.load(str(path)); img.colorspace_settings.name = 'Non-Color'
    w, h = img.size; a = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(a); bpy.data.images.remove(img); return a.reshape(h, w, 4)


def shrink(a, size):
    k = a.shape[0] // size
    return a if k <= 1 else a.reshape(a.shape[0] // k, k, a.shape[1] // k, k, 4).mean((1, 3))


def write(a, name, alpha=False):
    h, w = a.shape[:2]; img = bpy.data.images.new(name, w, h, alpha=alpha, float_buffer=False); img.colorspace_settings.name = 'Non-Color'
    if not alpha: a = a.copy(); a[..., 3] = 1
    img.pixels.foreach_set(a.astype(np.float32).ravel()); img.filepath_raw = str(prep / (name + '.png')); img.file_format = 'PNG'; img.save(); bpy.data.images.remove(img)


colour = {}


def textures(sid, size, plant=False):
    d = shrink(pixels(raw / (sid + '_B.png')), size); n = shrink(pixels(raw / (sid + '_N.png')), size)
    m = shrink(pixels(raw / (sid + ('_ORT.png' if plant else '_ORM.png'))), size)
    v = n[..., :3] * 2 - 1; v[..., 2] = np.sqrt(np.clip(1 - v[..., 0] ** 2 - v[..., 1] ** 2, .01, 1)); n[..., :3] = v / np.linalg.norm(v, axis=2, keepdims=True) * .5 + .5
    if plant:
        a = m[..., 0].copy(); solid = a > .5; mean = d[solid][:, :3].mean(0)
        if a.shape != d.shape[:2]: raise SystemExit('sizes differ ' + sid)
        d[..., :3] = np.where((a > .08)[..., None], d[..., :3], mean)       # no dark fringe in the mips
        d[..., 3] = np.maximum(a, .005); m[..., 0] = 1.
        lin = np.where(d[solid][:, :3] <= .04045, d[solid][:, :3] / 12.92, ((d[solid][:, :3] + .055) / 1.055) ** 2.4).mean(0)
        info['plant_' + sid] = dict(albedo=[round(float(x), 4) for x in lin], cover=round(float(solid.mean()), 3))
    write(d, 'T_FAB_%s_D' % sid, plant); write(n, 'T_FAB_%s_N' % sid); write(m, 'T_FAB_%s_M' % sid); colour[sid] = d


def used_albedo(me, sid):
    a = colour[sid]; h, w = a.shape[:2]; uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)[front_loops(me)][::3] % 1.
    p = a[(uv[:, 1] * (h - 1)).astype(int), (uv[:, 0] * (w - 1)).astype(int), :3]
    return np.where(p <= .04045, p / 12.92, ((p + .055) / 1.055) ** 2.4).mean(0)


def mesh(sid):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=str(raw / (sid + '.fbx')))
    obs = [o for o in bpy.context.scene.objects if o.type == 'MESH' and not o.name.startswith(('UCX', 'UCP', 'UBX'))]; o = max(obs, key=lambda x: len(x.data.polygons))
    o.data.transform(o.matrix_world); o.parent = None; o.matrix_world = Matrix.Identity(4)
    for x in list(bpy.context.scene.objects):
        if x is not o: bpy.data.objects.remove(x)
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    if o.data.has_custom_normals: bpy.ops.mesh.customdata_custom_splitnormals_clear()
    while len(o.data.uv_layers) > 1: o.data.uv_layers.remove(o.data.uv_layers[-1])
    for a in list(o.data.color_attributes): o.data.color_attributes.remove(a)
    return o


def cap_cut(o, bulge, step=.3):
    """Close the flat rear of a cut-out scan with a rock face of its own, in the material slot 'back'."""
    from mathutils import geometry, noise, Vector
    bm = bmesh.new(); bm.from_mesh(o.data); near = {}
    for e in bm.edges:
        if e.is_boundary:
            a, b = e.verts; near.setdefault(a, []).append(b); near.setdefault(b, []).append(a)
    seen, loop = set(), []
    for v in near:
        if v in seen: continue
        run = [v]; seen.add(v)
        while True:
            n = next((x for x in near[run[-1]] if x not in seen), None)
            if n is None: break
            run.append(n); seen.add(n)
        if len(run) > len(loop): loop = run
    top = max(v.co.y for v in loop); rear = [v.co.y > top - .35 for v in loop]; k = next(i for i in range(len(loop)) if rear[i] and not rear[i - 1])
    rim = []
    for i in range(len(loop)):       # the run of the loop that lies in the cut, from one bottom corner over the top to the other
        if not rear[(k + i) % len(loop)]:
            if len(rim) > 40: break
            rim = []; continue
        rim.append(loop[(k + i) % len(loop)])
    P = [Vector((v.co.x, v.co.z)) for v in rim]; m = len(P); X = [p.x for p in P]; Z = [p.y for p in P]
    seg = np.array([(*P[i], *P[(i + 1) % m]) for i in range(m)])
    def off(x, z):
        d = seg[:, 2:] - seg[:, :2]; t = np.clip(((x - seg[:, 0]) * d[:, 0] + (z - seg[:, 1]) * d[:, 1]) / np.maximum((d ** 2).sum(1), 1e-12), 0, 1); return float(np.hypot(seg[:, 0] + t * d[:, 0] - x, seg[:, 1] + t * d[:, 1] - z).min())
    inner = []; rng = np.random.default_rng(3)
    for x in np.arange(min(X), max(X), step):
        for z in np.arange(min(Z), max(Z), step):
            q = Vector((x, z)) + Vector(rng.uniform(-.3, .3, 2) * step)
            if off(*q) > step * .5: inner.append(q)
    co, _, faces, ov, _, _ = geometry.delaunay_2d_cdt(P + inner, [], [list(range(m))], 1, 1e-6); verts_ = []
    for c, src in zip(co, ov):
        i = next((j for j in src if j < m), None)
        if i is not None: verts_.append(rim[i]); continue
        d = off(*c); rise = math.sqrt(1 - (1 - min(d / 3., 1.)) ** 2); q = Vector((c.x * .35, 3., c.y * .8))
        rough = noise.fractal(q, 1., 2., 5) * .55 + abs(noise.noise(Vector((c.x * 1.1 + c.y * .5, 9., c.y * .35)))) * .5          # broken faces with steep joints
        verts_.append(bm.verts.new((c.x, top + rise * (bulge * .75 + rough), c.y)))
    uv = bm.loops.layers.uv.active; n = 0
    for f in faces:
        vs = [verts_[i] for i in f]
        if len(set(vs)) < 3: continue
        try: g = bm.faces.new(vs)
        except ValueError: continue
        g.normal_update()
        if g.normal.y < 0: g.normal_flip()
        g.material_index = 1; g.smooth = True; n += 1
        for l in g.loops: l[uv].uv = (l.vert.co.x / 3., l.vert.co.z / 3.)
    bm.to_mesh(o.data); bm.free(); o['backed'] = 1
    while len(o.data.materials) < 2: o.data.materials.append(None)
    print('CAPPED', m, 'rim points', n, 'faces', [round(x, 1) for x in (min(X), max(X), min(Z), max(Z))], flush=True)
    assert n > 500


def trunk(v):
    """The capsule of a trunk: centre and radius of the stem between .3 and 1.5 m, for a tree whose base is at 0."""
    lo = v[:, 2].min(); s = v[(v[:, 2] > lo + .3) & (v[:, 2] < lo + 1.0)]; c = np.median(s[:, :2], 0); r = float(np.percentile(np.hypot(*(s[:, :2] - c).T), 80))
    return c, r


for sid, (name, slot, target, split, sink, size) in SCANS.items():
    if only and sid not in only: continue
    t0 = time.time(); textures(sid, size); o = mesh(sid); o.data.calc_loop_triangles(); before = len(o.data.loop_triangles)
    if sid in BACKS or sid in CUTS:        # weld the UV seams first: reduced unwelded, the sheet tears along them and close_sheet would keep one scrap of it
        w = o.modifiers.new('w', 'WELD'); w.merge_threshold = 2e-4; bpy.ops.object.modifier_apply(modifier='w')
    if before > target:
        m = o.modifiers.new('d', 'DECIMATE'); m.ratio = target / before; m.use_collapse_triangulate = True; bpy.ops.object.modifier_apply(modifier='d')
    if sid in BACKS:
        bm = bmesh.new(); bm.from_mesh(o.data); n = len(bm.faces); bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=120); print('FILLED', sid, len(bm.faces) - n, 'pinholes', flush=True)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3]); bm.to_mesh(o.data); bm.free()
        area = sum(f.area for f in o.data.polygons); o = close_sheet(o, .25, BACKS[sid], .4); kept = sum(f.area for f in o.data.polygons if f.material_index == 0) / area
        print('KEPT', sid, round(kept, 4), flush=True)
        if kept < .97: raise SystemExit('close_sheet lost part of ' + sid)
    if sid in CUTS: cap_cut(o, CUTS[sid])
    if split == 'trunk':
        v = verts(o.data); c, r = trunk(v); o.data.transform(Matrix.Translation((-c[0], -c[1], -v[:, 2].min())))
        # finish() centres on the footprint; a tree must stand on its trunk, so keep our own pivot.
        v = verts(o.data); own = (v.min(0) + v.max(0)) / 2; finish(name, o, sid, slot, None, sink=sink)
        o.data.transform(Matrix.Translation((own[0], own[1], 0))); bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
        bpy.ops.export_scene.fbx(filepath=str(prep / (name + '.fbx')), use_selection=True, object_types={'MESH'}, axis_forward='-Y', axis_up='Z', use_triangles=True, bake_anim=False,
                                 mesh_smooth_type='FACE', use_tspace=False, apply_scale_options='FBX_SCALE_UNITS')
        info[name]['capsule'] = [round(r, 3), 2.6]
    else: finish(name, o, sid, slot, split, sink=sink)
    info[name]['scan_triangles'] = before; info[name]['fab'] = True; colour.clear()
    RECORD.write_text(json.dumps(info, indent=1)); print('TIME', sid, before, round(time.time() - t0), 's', flush=True)
for sid in PLANTS:
    if only and sid not in only: continue
    if not (raw / (sid + '_ORT.png')).exists(): continue
    textures(sid, 2048, True); colour.clear(); RECORD.write_text(json.dumps(info, indent=1)); print('PLANT', sid, info['plant_' + sid], flush=True)
for sid in ('smkmagnb', 'smokagcp'):      # tiling moss and cliff rock for M_HC_Rock, 1K: they repeat every metre or so
    if (only and sid not in only) or not (raw / (sid + '_B.png')).exists(): continue
    textures(sid, 1024); a = colour[sid][..., :3].reshape(-1, 3); info['surface_' + sid] = dict(albedo=[round(float(x), 4) for x in np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4).mean(0)])
    colour.clear(); RECORD.write_text(json.dumps(info, indent=1)); print('SURFACE', sid, info['surface_' + sid], flush=True)
print('DONE')
