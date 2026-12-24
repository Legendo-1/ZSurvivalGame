"""Realism Step 3b: tree textures, and the Megaplant pines as plain static meshes (no experimental plugin).
blender -b --factory-startup --python prepare_trees.py -- <raw/trees> <prep> <Meshes> [textures,atlas,pines,snags]
  textures  T_FAB_<id>_D/N/M of the spruce, hemlock and pines: 2K, leaves with opacity in the alpha of D
  atlas     T_FAB_pineneedles_D/N/M: every needle branch of the Baltic pine seen from three sides (the branches are real
            needles, 2,000 to 60,000 triangles each, far too heavy for a tree with 500 of them)
  pines     SM_HC_Pine_*: highland pines with a low crown, made from the forest pines; each needle branch as three crossed cards; lower LODs as *_LOD1, *_LOD2
  snags     SM_HC_Snag_*: the dead pines, trunk, branches and loose bark joined, for Nanite
A Megaplant tree is a Nanite assembly: a trunk and a list of parts with a transform each (Unreal cm, left-handed)."""
import json, math, re, sys
from pathlib import Path
import bpy, bmesh
import numpy as np
from mathutils import Matrix, Vector, Quaternion
a = sys.argv[sys.argv.index('--') + 1:]
raw, prep, listing = (Path(p).resolve() for p in a[:3]); stages = a[3].split(',') if len(a) > 3 else ['textures', 'atlas', 'pines', 'snags']
RECORD = listing / 'fab_meshes.json'; info = json.loads(RECORD.read_text())
FLIP = Matrix.Diagonal((1, -1, 1, 1))


def pixels(path):
    img = bpy.data.images.load(str(path)); img.colorspace_settings.name = 'Non-Color'
    w, h = img.size; x = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(x); bpy.data.images.remove(img); return x.reshape(h, w, 4)


def shrink(x, size=2048):
    k = max(x.shape[:2]) // size
    return x if k <= 1 else x.reshape(x.shape[0] // k, k, x.shape[1] // k, k, 4).mean((1, 3))


def write(x, name, alpha=False):
    h, w = x.shape[:2]; img = bpy.data.images.new(name, w, h, alpha=alpha, float_buffer=False); img.colorspace_settings.name = 'Non-Color'
    x = x.astype(np.float32).copy()
    if not alpha: x[..., 3] = 1
    img.pixels.foreach_set(x.ravel()); img.filepath_raw = str(prep / (name + '.png')); img.file_format = 'PNG'; img.save(); bpy.data.images.remove(img)


def linear(p): return np.where(p <= .04045, p / 12.92, ((p + .055) / 1.055) ** 2.4)


def full_normal(n):
    v = n[..., :2] * 2 - 1; z = np.sqrt(np.clip(1 - (v ** 2).sum(-1), .01, 1)); o = np.ones_like(n); o[..., :2] = n[..., :2]; o[..., 2] = z * .5 + .5; return o


def put(sid, d, n, rough, ao=None, trans=0., alpha=None):
    m = np.ones_like(d); m[..., 0] = 1. if ao is None else ao; m[..., 1] = rough; m[..., 2] = trans
    if alpha is not None:
        d = d.copy(); solid = alpha > .5; mean = d[solid][:, :3].mean(0); d[..., :3] = np.where((alpha > .08)[..., None], d[..., :3], mean); d[..., 3] = np.maximum(alpha, .005)
        info['leaf_' + sid] = dict(albedo=[round(float(x), 4) for x in linear(d[solid][:, :3]).mean(0)], cover=round(float(solid.mean()), 3))
    else: info['bark_' + sid] = dict(albedo=[round(float(x), 4) for x in linear(d[..., :3].reshape(-1, 3)[::7]).mean(0)])
    write(d, 'T_FAB_%s_D' % sid, alpha is not None); write(full_normal(n), 'T_FAB_%s_N' % sid); write(m, 'T_FAB_%s_M' % sid); print('TEXTURE', sid, info.get('leaf_' + sid, info.get('bark_' + sid)), flush=True)


if 'textures' in stages:
    P = lambda n: shrink(pixels(raw / (n + '.png')))
    o = P('spruceleaf_O'); put('spruceleaf', P('spruceleaf_B'), P('spruceleaf_N'), .75, alpha=o[..., 0])     # the pack's AO map has another layout than its colours, so it's left out
    for k in ('sprucebark', 'sprucebranch'): x = P(k + '_X'); put(k, P(k + '_B'), P(k + '_N'), 1 - .4 * x[..., 1], x[..., 0])
    x = P('hemlockleaf_X'); put('hemlockleaf', P('hemlockleaf_B'), P('hemlockleaf_N'), np.clip(x[..., 1], .5, 1), alpha=x[..., 3])
    x = P('hemlockbark_X'); put('hemlockbark', P('hemlockbark_B'), P('hemlockbark_N'), x[..., 1], x[..., 0])
    for k, c, n in (('pinebark', 'Baltic_PineBark_02_C', 'Baltic_PineBark_02_NAH'), ('pinenubs', 'Baltic_Pine_Nubs_CA', 'Baltic_Pine_Nubs_NAH'), ('deadpinebark', 'Tree_Dead_Pine_tiling_C', 'Tree_Dead_Pine_tiling_NAH'),
                    ('deadpineplates', 'Dead_Pine_Barkplates_C', 'Dead_Pine_Barkplates_NAH'), ('deadpinebroken', 'Dead_Pine_Broken_Branches_C', 'Dead_Pine_Broken_Branches_NAH')):
        x = P('mega_T_' + n); put(k, P('mega_T_' + c), x, .85, x[..., 2])
    RECORD.write_text(json.dumps(info, indent=1))

SID = {'MI_Baltic_Pine_01_Bark': 'pinebark', 'MI_Baltic_Pine_01_Bark_A': 'pinebark', 'MI_Baltic_Pine_01_Bark_Young': 'pinebark', 'MI_Baltic_Pine_01_Bark_Nubs': 'pinenubs', 'MI_Baltic_Pine_01_Foliage': 'needle',
       'MI_Dead_Pine_Bark_01': 'deadpinebark', 'MI_Dead_Pine_Barkplates_01': 'deadpineplates', 'MI_Dead_Pine_BrokenBranch_01': 'deadpinebroken'}


def bring(name):
    """One exported mesh, in metres, as a mesh datablock; its materials named after our textures."""
    before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=str(raw / (name + '.fbx'))); new = [o for o in bpy.data.objects if o not in before]
    o = max((o for o in new if o.type == 'MESH'), key=lambda x: len(x.data.polygons)); me = o.data.copy(); me.transform(o.matrix_world)
    names = [s.material.name if s.material else '' for s in o.material_slots]; me.materials.clear()
    for n in names:
        k = next((v for q, v in sorted(SID.items(), key=lambda t: -len(t[0])) if n.startswith(q)), None); assert k, (name, n)
        me.materials.append(bpy.data.materials.get(k) or bpy.data.materials.new(k))
    for x in new: bpy.data.objects.remove(x)
    while len(me.uv_layers) > 1: me.uv_layers.remove(me.uv_layers[-1])
    me.uv_layers[0].name = 'UVMap'
    for c in list(me.color_attributes): me.color_attributes.remove(c)
    return me


def nodes(text):
    parts = [p.split('.')[0].rsplit('/', 1)[1] for p in re.findall(r'MeshObjectPath="([^"]+)', text)]; out = []
    for m in re.finditer(r'\(PartIndex=(\d+),Transform=\((.*?)\)\),?BoneInfl|\(PartIndex=(\d+),Transform=\((.*?\))\)', text):
        i = int(m.group(1) or m.group(3)); t = (m.group(2) or m.group(4)) + ')'
        g = lambda k, d: tuple(float(x) for x in re.findall(r'=(-?[\d.eE+-]+)', re.search(k + r'=\(([^)]*)\)', t).group(1))) if re.search(k + r'=\(', t) else d
        q, p, s = g('Rotation', (0, 0, 0, 1)), g('Translation', (0, 0, 0)), g('Scale3D', (1, 1, 1))
        M = Matrix.Translation(Vector(p) / 100) @ Quaternion((q[3], q[0], q[1], q[2])).to_matrix().to_4x4() @ Matrix.Diagonal((*s, 1))
        out.append((parts[i], FLIP @ M @ FLIP))
    return out


def welded(me, thinnest=0.):
    """The mesh with its split seams joined (the decimator can't cross them), without loose pieces shorter than thinnest metres."""
    me = me.copy(); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-4); left = set(bm.verts); drop = []; count = 0
    while left:
        stack = [left.pop()]; piece = list(stack)
        while stack:
            for e in stack.pop().link_edges:
                for y in e.verts:
                    if y in left: left.discard(y); stack.append(y); piece.append(y)
        c = np.array([x.co for x in piece]); count += 1
        if np.linalg.norm(np.ptp(c, 0)) < thinnest: drop += piece
    bmesh.ops.delete(bm, geom=drop, context='VERTS'); bm.to_mesh(me); bm.free(); me.calc_loop_triangles(); print('WELD', me.name, 'pieces', count, 'triangles', len(me.loop_triangles), flush=True); return me


def decimated(me, target):
    me = me.copy(); me.calc_loop_triangles(); n = len(me.loop_triangles)
    if n <= target: return me
    o = bpy.data.objects.new('d', me); bpy.context.scene.collection.objects.link(o); m = o.modifiers.new('d', 'DECIMATE'); m.ratio = target / n
    r = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o); return r


def joined(name, pieces):
    """pieces: (mesh, matrix). One object with the materials merged."""
    obs = []
    for me, M in pieces:
        c = me.copy(); c.transform(M); o = bpy.data.objects.new('p', c); bpy.context.scene.collection.objects.link(o); obs.append(o)
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]; bpy.ops.object.join(); o = obs[0]; o.name = name; o.data.name = name; return o


def export(o, name):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    assert bpy.ops.export_scene.fbx(filepath=str(prep / (name + '.fbx')), use_selection=True, object_types={'MESH'}, axis_forward='-Y', axis_up='Z', use_triangles=True, bake_anim=False,
                                    mesh_smooth_type='FACE', use_tspace=False, apply_scale_options='FBX_SCALE_UNITS') == {'FINISHED'}


def co(me): v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); return v.reshape(-1, 3)


NEEDLES = ['SKM_Branch01', 'SKM_Branch02', 'SKM_Branch03', 'SKM_Branch04', 'SKM_Branch05']; VIEWS = 3; CELL = 512; ATLAS = 2048
CARDS = prep / 'pine_cards.json'

if 'atlas' in stages:
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.engine = 'BLENDER_EEVEE'; s.render.film_transparent = True
    s.render.resolution_x = s.render.resolution_y = CELL * 2; s.view_settings.view_transform = 'Raw'; s.render.image_settings.file_format = 'PNG'; s.render.image_settings.color_mode = 'RGBA'; s.render.dither_intensity = 0
    c = bpy.data.objects.new('c', bpy.data.cameras.new('c')); s.collection.objects.link(c); s.camera = c; c.data.type = 'ORTHO'; c.data.clip_end = 50
    looks = {}
    for k, f in (('needle', 'mega_T_Baltic_Pine_Foliage_CA'), ('pinenubs', 'mega_T_Baltic_Pine_Nubs_CA')):
        for kind in 'DN':
            m = bpy.data.materials.new(k + kind); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); e = t.nodes.new('ShaderNodeEmission'); o = t.nodes.new('ShaderNodeOutputMaterial'); t.links.new(e.outputs[0], o.inputs[0])
            if kind == 'D': i = t.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(str(raw / (f + '.png'))); i.image.colorspace_settings.name = 'Non-Color'; t.links.new(i.outputs[0], e.inputs[0])
            else:
                # Seen from -y: right = +x, up = +z, towards the viewer = -y. Unreal's normal maps have green pointing down.
                g = t.nodes.new('ShaderNodeNewGeometry'); d = t.nodes.new('ShaderNodeSeparateXYZ'); j = t.nodes.new('ShaderNodeCombineXYZ'); t.links.new(g.outputs['Normal'], d.inputs[0])
                for src_, dst_, sign in ((0, 0, .5), (2, 1, -.5), (1, 2, -.5)):
                    q = t.nodes.new('ShaderNodeMath'); q.operation = 'MULTIPLY_ADD'; q.inputs[1].default_value = sign; q.inputs[2].default_value = .5; t.links.new(d.outputs[src_], q.inputs[0]); t.links.new(q.outputs[0], j.inputs[dst_])
                t.links.new(j.outputs[0], e.inputs[0])
            looks[k + kind] = m
    sheets = {k: np.zeros((ATLAS, ATLAS, 4), np.float32) for k in 'DN'}; cards = {}; tmp = str(prep / '_cell.png'); cell = 0
    for name in NEEDLES:
        me = bring(name); base = [m.name.split('.')[0] for m in me.materials]; v = co(me); w = float(np.percentile(np.hypot(v[:, 0], v[:, 1]), 99.7)); z0, z1 = float(v[:, 2].min()), float(v[:, 2].max()); half = max(w, (z1 - z0) / 2)
        o = bpy.data.objects.new(name, me); s.collection.objects.link(o); me.calc_loop_triangles(); cards[name] = dict(half=half, z0=(z0 + z1) / 2 - half, triangles=len(me.loop_triangles), cells=[])
        c.data.ortho_scale = 2 * half; c.location = (0, -20, (z0 + z1) / 2); c.rotation_euler = (math.pi / 2, 0, 0)
        for k in range(VIEWS):
            o.rotation_euler = (0, 0, -math.pi * k / VIEWS); r, q = divmod(cell, ATLAS // CELL)
            for kind in 'DN':
                for i, b in enumerate(base): me.materials[i] = looks[b + kind]
                s.render.filepath = tmp; bpy.ops.render.render(write_still=True); x = pixels(tmp); x = x.reshape(CELL, 2, CELL, 2, 4); al = x[..., 3:4]; y = np.concatenate([(x[..., :3] * al).sum((1, 3)) / np.maximum(al.sum((1, 3)), 1e-4), al.mean((1, 3))], -1)
                sheets[kind][r * CELL:(r + 1) * CELL, q * CELL:(q + 1) * CELL] = y
            cards[name]['cells'].append([q, r]); cell += 1
        bpy.data.objects.remove(o); print('BAKED', name, cards[name], flush=True)
    d, n = sheets['D'], sheets['N']; al = np.clip(d[..., 3] * 1.7, 0, 1)        # needles are about a pixel wide: keep their cover in the mips
    # fill the empty texels with the mean, so the mips don't darken at the edges
    n = np.where(d[..., 3:4] > .05, n, np.array([.5, .5, 1, 1], np.float32)); n[..., :3] = .5 + (n[..., :3] - .5) * .9
    put('pineneedles', d, n, .7, alpha=al); Path(tmp).unlink(); CARDS.write_text(json.dumps(cards)); RECORD.write_text(json.dumps(info, indent=1))

if 'pines' in stages or 'snags' in stages: built = json.loads((raw / 'assemblies.json').read_text())


def trunk_axis(me):
    v = co(me); lo = v[:, 2].min(); s = v[(v[:, 2] > lo + .3) & (v[:, 2] < lo + 1.2)]; c = np.median(s[:, :2], 0); return c, float(np.percentile(np.hypot(*(s[:, :2] - c).T), 80)), float(lo)


def record(name, o, sid, radius, **more):
    me = o.data; me.calc_loop_triangles(); v = co(me)
    info[name] = dict(slot='T1' if 'Pine' in name else 'T3', source=sid, triangles=len(me.loop_triangles), size=[round(float(x), 3) for x in np.ptp(v, 0)], hulls=0, hull_triangles=0, metres_per_uv=1., albedo=info['bark_' + sid]['albedo'],
                      sink=.12, fab=True, capsule=[round(max(radius, .1), 3), 3.], slots=[m.name.split('.')[0] for m in me.materials], **more); print('TREE', name, json.dumps(info[name]), flush=True)


def centre_line(me, origin):
    """The trunk's middle and radius per metre of height, in the tree's own space."""
    v = co(me) @ np.array(origin)[:3, :3].T + np.array(origin)[:3, 3]; top = v[:, 2].max(); zs, mid, rad = [], [], []; last = np.zeros(2)
    for z in np.arange(.5, top, 1.):
        s = v[np.abs(v[:, 2] - z) < .5][:, :2]; near = s[np.hypot(*(s - last).T) < .7]
        if len(near) < 8: continue
        c = np.median(near, 0); r = np.percentile(np.hypot(*(near - c).T), 60); last = c; zs.append(z); mid.append(c); rad.append(min(r, .45))
    return np.array(zs), np.array(mid), np.minimum.accumulate(np.array(rad))


def part_of(me, keep_face):
    """A copy of the mesh with only the faces whose middle passes keep_face(points)."""
    me = me.copy(); c = np.empty(len(me.polygons) * 3, np.float32); me.polygons.foreach_get('center', c); ok = keep_face(c.reshape(-1, 3)); bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.faces[i] for i in np.nonzero(~ok)[0]], context='FACES'); bm.to_mesh(me); bm.free(); return me


if 'pines' in stages:
    # The Megaplant pines are 27 to 30 m forest trees with 12 to 16 m of bare trunk: on an open skyline they read as telephone poles. A highland pine keeps its
    # lower limbs. So the lowest limbs, wood and needles, are used again lower down (SKIRT: metres down, turned by, longer by), the bare foot is cut off
    # and the crown is pressed to leeward (+x; step3_pcg.py turns every pine the same way).
    cards = json.loads(CARDS.read_text()); SKIRT = ((2.6, 137., 1.12), (5.0, 251., 1.2), (7.2, 23., 1.12)); BAND, FOOT = 5.5, 1.7
    for letter in 'BC':
        bpy.ops.wm.read_factory_settings(use_empty=True); src = 'Baltic_Pine_01_' + letter; base = bring(src); c, radius, lo = trunk_axis(base); origin = Matrix.Translation((-c[0], -c[1], -lo))
        leaf = bpy.data.materials.new('pineneedles'); parts = nodes(built[src]['assembly']); twigs = {p: bring(p) for p in {p for p, _ in parts} if 'DecoBranch' in p or 'Dead0' in p or 'Decay' in p}; tris = []
        green = [(p, origin @ M) for p, M in parts if p in cards]; twig = [(p, origin @ M) for p, M in parts if p in twigs]; zs, mids, rads = centre_line(base, origin)
        middle = lambda z: np.stack([np.interp(z, zs, mids[:, 0]), np.interp(z, zs, mids[:, 1])], -1)
        low = float(np.percentile([M.translation.z for _, M in green], 6)); cut = low - SKIRT[-1][0] - FOOT; high = max(M.translation.z for _, M in green) + 1.5; tall = high - cut
        thick = lambda q: np.hypot(*(q[:, :2] - middle(q[:, 2])).T) > 1.35 * np.interp(q[:, 2], zs, rads)
        def lowered(down, turn, longer):
            z = low + BAND / 2; a, b = middle(z), middle(z - down); return Matrix.Translation((b[0], b[1], low - down)) @ Matrix.Rotation(math.radians(turn), 4, 'Z') @ Matrix.Diagonal((longer, longer, 1, 1)) @ Matrix.Translation((-a[0], -a[1], -low))
        skirt = [lowered(*k) for k in SKIRT]; inside = lambda M: low - .4 < M.translation.z < low + BAND; far = lambda M: bool(thick(np.array([M.translation]))[0])
        green += [(p, T @ M) for T in skirt for p, M in green if inside(M) and far(M)]; twig = [(p, M) for p, M in twig if M.translation.z > cut + .5] + [(p, T @ M) for T in skirt for p, M in twig if inside(M) and far(M)]
        crown = sum((M @ Vector((0, 0, .2)) for _, M in green), Vector()) / len(green)
        def windswept(q):
            """Leans the tree, shortens the limbs to windward and spreads the foot of the trunk."""
            q = q.copy(); m = middle(q[:, 2]); d = q[:, :2] - m; t = np.clip((q[:, 2] - cut) / tall, 0, 1.1); flare = 1 + .5 * np.exp(-np.clip(q[:, 2] - cut, 0, None) / .55); d[:, 0] *= np.where(d[:, 0] > 0, 1.16, .74); d *= flare[:, None]
            foot = middle(np.array([cut]))[0]; q[:, 0] = m[:, 0] - foot[0] + d[:, 0] + .075 * tall * t ** 1.7; q[:, 1] = m[:, 1] - foot[1] + d[:, 1]; q[:, 2] -= cut; return q
        for lod, (trunk_t, limb_t, twig_t, planes, every, grow) in enumerate(((9000, 2600, 60, 3, 1, 1.), (3000, 900, 0, 2, 1, 1.08), (800, 0, 0, 2, 2, 1.45))):
            wood = welded(base, (0., .7, 1.6)[lod]); wood.transform(origin); limbs = part_of(wood, lambda q: (q[:, 2] > low - .4) & (q[:, 2] < low + BAND) & thick(q)); pieces = [(decimated(part_of(wood, lambda q: q[:, 2] > cut - .1), trunk_t), Matrix.Identity(4))]
            if limb_t: limbs = decimated(limbs, limb_t // len(skirt)); pieces += [(limbs, T) for T in skirt]
            if twig_t: small = {p: decimated(part_of(m, lambda q, m=m: np.array([m.materials[f.material_index].name.split('.')[0] != 'needle' for f in m.polygons])), twig_t) for p, m in twigs.items()}; pieces += [(small[p], M) for p, M in twig]
            V, F, U = [], [], []
            for i, (p, T) in enumerate(green):
                if i % every: continue
                k = cards[p]
                for q in range(planes):
                    q_ = q if planes == VIEWS else (q * 2 + i) % VIEWS; ang = math.pi * q_ / VIEWS; h = Vector((math.cos(ang), math.sin(ang), 0)); x0, y0 = k['cells'][q_]; f = len(V); b, z = k['half'] * grow, k['z0'] * grow
                    for sx, sz in ((-1, 0), (1, 0), (1, 1), (-1, 1)):
                        V.append(T @ (h * sx * b + Vector((0, 0, z + 2 * b * sz)))); U.append(((x0 + (sx + 1) / 2) / 4, (y0 + sz) / 4))
                    F.append((f, f + 1, f + 2, f + 3))
            me = bpy.data.meshes.new('cards'); me.from_pydata(V, [], F); me.uv_layers.new(name='UVMap'); me.uv_layers[0].data.foreach_set('uv', np.array(U, np.float32).ravel()); me.materials.append(leaf)
            pieces.append((me, Matrix.Identity(4))); name = 'SM_HC_Pine_' + letter + ('_LOD%d' % lod if lod else ''); o = joined(name, pieces); me = o.data; me.vertices.foreach_set('co', windswept(co(me)).astype(np.float32).ravel()); me.update()
            used = {f.material_index for f in me.polygons}
            for i in reversed(range(len(me.materials))):
                if i not in used: me.materials.pop(index=i)
            assert {m.name.split('.')[0] for m in me.materials} <= {'pinebark', 'pinenubs', 'pineneedles'}, [m.name for m in me.materials]
            # Shade the crown as one soft volume: normals point away from its middle. (foliage.hlsl therefore never takes snow from these normals alone.)
            for f in me.polygons: f.use_smooth = True
            idx = next(i for i, m in enumerate(me.materials) if m.name.startswith('pineneedles')); me.calc_loop_triangles(); nor = [Vector(n.vector) for n in me.corner_normals]; mid = Vector(windswept(np.array([crown]))[0]) - Vector((0, 0, 1.5))
            for f in me.polygons:
                if f.material_index == idx:
                    for l in f.loop_indices: nor[l] = (me.vertices[me.loops[l].vertex_index].co - mid).normalized()
            me.normals_split_custom_set(nor); export(o, name); tris.append(len(me.loop_triangles))
            if lod == 0:
                record(name, o, 'pinebark', float(np.interp(cut + 1., zs, rads)) * 1.1); q = co(me); n = q[[me.loops[l].vertex_index for f in me.polygons if f.material_index == idx for l in f.loop_indices]]
                info[name].update(crown_from=round(float(np.percentile(n[:, 2], 3)), 2), crown_radius=round(float(np.percentile(np.hypot(*(n[:, :2] - n[:, :2].mean(0)).T), 90)), 2))
            bpy.data.objects.remove(o)
        info['SM_HC_Pine_' + letter]['lods'] = tris; print('LODS', letter, tris, 'needle branches', len(green), 'cut at', round(cut, 1), 'crown from', info['SM_HC_Pine_' + letter]['crown_from'], 'of', info['SM_HC_Pine_' + letter]['size'], flush=True); RECORD.write_text(json.dumps(info, indent=1))

if 'snags' in stages:
    for letter in 'AC':
        bpy.ops.wm.read_factory_settings(use_empty=True); src = 'Tree_Dead_Pine_' + letter; base = bring(src); c, radius, lo = trunk_axis(base); origin = Matrix.Translation((-c[0], -c[1], -lo)); parts = nodes(built[src]['assembly'])
        small = {p: decimated(bring(p), 260) for p in {p for p, _ in parts}}; o = joined('SM_HC_Snag_' + letter, [(decimated(welded(base), 45000), origin)] + [(small[p], origin @ M) for p, M in parts])
        for f in o.data.polygons: f.use_smooth = True
        export(o, 'SM_HC_Snag_' + letter); record('SM_HC_Snag_' + letter, o, 'deadpinebark', radius); RECORD.write_text(json.dumps(info, indent=1))
print('DONE')
