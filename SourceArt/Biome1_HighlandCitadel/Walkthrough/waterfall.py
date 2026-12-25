"""The Weeping Falls (views 12 to 14, Step 4 polish): moving water over the real rock, in place of the flat strips of falls.py.
blender -b --factory-startup --python waterfall.py -- <Saved/HighCitadel>
Writes for run.ps1 arch (HC_ARCH=meshes,place): Arch/SM_HA_FallsLedges, _FallsUpper, _FallsLower (.fbx, .json) and Architecture/step4_water.json; and the two
textures T_HC_Falls (R falling plumes, G strands, B froth, A wide patches) and T_HC_Falls_N next to the trim sheets.

The rock behind the falls (Landscape and SM_VX_PassRock) is a smooth wall, so wet ledges come first (LEDGES). Then the water is worked out column by column, from
the top down: it leaps off the crest, speeds up, slides where the wall comes out to meet it, and where it lands on a ledge it slows, turns white and mostly runs off
to both sides, so that dark rock shows below. What the material (falls.hlsl) reads:
  UV            metres across the fall, seconds since the crest: patterns that move evenly in it speed up and stretch as falling water does
  vertex colour R how much water, G foam, B soft meeting with rock and pools, A unbroken water (stream, crest, pool)
Metres of the walkthrough (x east, y north)."""
import bpy, bmesh, json, math, sys, time
from pathlib import Path
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
root = Path(sys.argv[sys.argv.index('--') + 1:][0]).resolve(); here = Path(__file__).resolve().parent; t0 = time.time(); S = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
_src = (here / 'crag_rock.py').read_text(encoding='utf-8'); exec(compile(_src[_src.index('G = np.random.default_rng(7)'):_src.index('for name in NAMES:')], 'crag_rock.py', 'exec'), globals())       # its noise, carve and refine


class Frame:
    """A fall seen from its front: u metres to the right of C (seen from behind), out metres away from the rock."""
    def __init__(s, C, turn): s.C = np.array(C, float); s.a = np.array((math.cos(turn), math.sin(turn))); s.o = np.array((math.sin(turn), -math.cos(turn)))
    def at(s, u, out, z): u, out, z = np.broadcast_arrays(u, out, z); return np.concatenate([s.C + u[..., None] * s.a + out[..., None] * s.o, z[..., None]], -1)


UPPER, LOWER = Frame((16., 416.), 0.), Frame((26.57, 398.), .53); POOL = 266.02
# frame, middle (u), top (z), width, how far it stands out of the wall, height, seed
LEDGES = ((UPPER, 5.9, 285.6, 4.2, 1.5, 2.6, 1), (UPPER, 2.4, 279.4, 3.4, 2.0, 3.2, 2), (UPPER, 7.6, 274.6, 3.8, 2.3, 3.4, 3), (UPPER, 3.7, 269.6, 3.6, 2.6, 3.8, 4), (UPPER, -5.2, 282.4, 2.6, 1.3, 2.4, 5), (UPPER, -6.9, 274.9, 3., 1.9, 3.2, 6), (UPPER, -4.4, 269.2, 2.6, 2.4, 3.4, 7),
          (LOWER, 2.9, 256.2, 4.8, 2.6, 4.4, 11), (LOWER, -3.4, 249.0, 4.2, 3.3, 5.2, 12), (LOWER, 4.6, 240.6, 5.2, 4.2, 6.2, 13), (LOWER, -1.3, 230.5, 5.8, 4.6, 6.4, 14), (LOWER, -5.4, 215., 5.6, 5.2, 8., 15), (LOWER, 3.4, 203., 7., 6., 8., 16), (LOWER, -2.2, 181., 7., 6.6, 9., 17))


def mesh_of(V, F, name='m'): m = bpy.data.meshes.new(name); m.from_pydata(np.asarray(V).tolist(), [], np.asarray(F).tolist()); return m


def rock_mesh():
    """Landscape and crags round the falls."""
    lo, hi = np.array((-20., 370., 100.)), np.array((80., 440., 312.)); H_ = np.fromfile(root / 'Ground/land.r16', '<u2').reshape(2017, 2017) * 1100. / 65536; q = 2000 / 2016; c0, c1, r0, r1 = int((lo[0] + 1000) / q), int((hi[0] + 1000) / q), int((1000 - hi[1]) / q), int((1000 - lo[1]) / q)
    X, Y = np.meshgrid(-1000 + np.arange(c0, c1) * q, 1000 - np.arange(r0, r1) * q); ny, nx = X.shape; i = np.arange(nx * ny).reshape(ny, nx); Q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); VV, FF = [np.stack([X, Y, H_[r0:r1, c0:c1]], -1).reshape(-1, 3)], [np.concatenate([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]])]
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=str(root / 'SM_VX_PassRock.fbx'), axis_forward='-Y', axis_up='Z'); o = next(o for o in bpy.data.objects if o.type == 'MESH'); o.data.transform(o.matrix_world); o.data.calc_loop_triangles()
    v = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3); f = np.empty(len(o.data.loop_triangles) * 3, int); o.data.loop_triangles.foreach_get('vertices', f); f = f.reshape(-1, 3); f = f[((v > lo) & (v < hi)).all(1)[f].any(1)]; k, f = np.unique(f, return_inverse=True); VV.append(v[k]); FF.append(f.reshape(-1, 3) + len(VV[0]))
    bpy.ops.wm.read_factory_settings(use_empty=True); return np.concatenate(VV), np.concatenate(FF)


def ledge(fr, u, z, w, out, h, seed, front):
    """Layered rock that stands out of the wall: a few tilted slabs, joined and then carved like the crags."""
    g = np.random.default_rng(seed); b = bmesh.new(); top = z; wall = front(u, z - h / 2)
    while top > z - h:
        t = g.uniform(.5, 1.25) * (1 if w < 5 else 1.7); k = 1 - .30 * ((z - top) / h) ** 1.5; W, D = w * k * g.uniform(.72, 1.05), out * k * g.uniform(.72, 1.08); c = u + g.uniform(-.16, .16) * w; q = []
        for z_ in (top - t, top):
            for x_, y_ in ((-.5, -1.6), (.5, -1.6), (.5 * g.uniform(.6, 1.), g.uniform(.72, 1.)), (g.uniform(-.2, .2), 1.05), (-.5 * g.uniform(.6, 1.), g.uniform(.72, 1.))): p = fr.at(np.array(c + x_ * W), np.array(wall + (y_ * D if y_ > 0 else y_)), np.array(z_ - .10 * max(y_, 0) * D + .16 * x_ * W * .4)); q.append(b.verts.new(p))
        b.faces.new(q[4::-1]); b.faces.new(q[5:]); [b.faces.new((q[i], q[(i + 1) % 5], q[5 + (i + 1) % 5], q[5 + i])) for i in range(5)]; top -= t * .93
    bmesh.ops.recalc_face_normals(b, faces=b.faces); m = bpy.data.meshes.new('L'); b.to_mesh(m); b.free(); o = bpy.data.objects.new('L', m); bpy.context.scene.collection.objects.link(o); size = .13 if w < 5 and fr is UPPER else .24
    md = o.modifiers.new('R', 'REMESH'); md.mode = 'VOXEL'; md.voxel_size = size; dg = bpy.context.evaluated_depsgraph_get(); r = bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg); r.calc_loop_triangles(); V = np.array([v.co for v in r.vertices]); F = np.array([t.vertices for t in r.loop_triangles]); bpy.data.objects.remove(o)
    N, inset, open_ = carve(V, F, np.zeros(len(V))); V = V - N * (inset * .75)[:, None] + N * (.10 * fbm(V / .9, 3, seed))[:, None]; return V, F, open_


def scan(tree, fr, us, zs, start):
    """How far the rock stands out (m) at every column and height; -9 where there is none."""
    R = np.full((len(zs), len(us)), -9.); d = Vector((*-fr.o, 0))
    for j, z in enumerate(zs):
        for i, u in enumerate(us):
            h = tree.ray_cast(Vector(fr.at(np.array(u), np.array(start), np.array(z)).tolist()), d, start + 9)
            if h[0]: R[j, i] = (np.array(h[0][:2]) - fr.C) @ fr.o
    return R


def across(x, s):
    """Gaussian blur along the columns, s in columns."""
    n = int(3 * s) + 1; k = np.exp(-.5 * (np.arange(-n, n + 1) / max(s, 1e-3)) ** 2); return np.stack([np.convolve(np.pad(r, n, mode='edge'), k / k.sum(), 'valid') for r in np.atleast_2d(x)]).reshape(x.shape)


def flow(tree, fr, us, z0, z1, dz, water, leap, clear, start, vt=17., back=3.6, seed=0, mix=.5, jet=1.):
    """The water of one fall: rows from upstream of the crest to z1. water: amount per column at the crest; leap: speed at the crest (m/s)."""
    g = np.random.default_rng(seed); du = us[1] - us[0]; zs = np.arange(z0, z1 - dz / 2, -dz); R = scan(tree, fr, us, zs, start); R = np.where(R > -8, across(np.maximum(R, -4.), .22 / du), R)
    crest = np.maximum(R[min(len(zs) - 1, int(1.2 / dz))], R[0]); crest = across(np.where(crest > -8, crest, np.median(crest[crest > -8])), .5 / du); rows = []; n = len(us); wob = across(g.normal(size=n), .45 / du); wob = wob / np.abs(wob).max()
    for b_ in np.linspace(back, .25, 9): rows.append((crest - b_, np.full(n, z0 + .10 + .02 * b_), np.full(n, -b_ / leap), water, .10 + 0 * us, np.ones(n), np.ones(n)))
    o, vo, vz, T, den, foam = crest + .0, leap * (1 + .22 * wob), np.full(n, .7), np.zeros(n), water.copy(), np.full(n, .12)
    for k in range(len(zs) - 1):
        dt = dz / np.maximum(vz, 1.1); vz = vz + 9.8 * (1 - (vz / vt) ** 2) * dt; new = o + vo * dt * jet; vo = vo * np.exp(-.38 * dt); r = np.where(R[k + 1] > -8, R[k + 1] + clear, -9.); r = np.where(r - o > 2.9, -9., r); up = np.where(R[k] > -8, R[k] + clear, r); hit = new < r; land = hit & (r - np.maximum(up, o) > .28); step = np.where(land, r - np.maximum(up, new), 0.)
        o = np.maximum(new, r); vz = np.where(land, np.maximum(vz * .35, 1.6), np.where(hit, vz * .985, vz)); vo = np.where(land, leap * .75 + .8 * g.uniform(size=n), np.where(hit, np.maximum(vo * .6, .35), vo)); T = T + dt
        q = S(.25, 1.1, step) * .55; gone = den * q; den = den - gone; i = 0
        while i < n:                                                     # what lands on a ledge runs off at both of its ends
            if q[i] <= .05: i += 1; continue
            j = i
            while j < n and q[j] > .05: j += 1
            m = gone[i:j].sum() / 2; w = max(2, int(.8 / du)); l, r_ = slice(max(0, i - w), i), slice(j, min(n, j + w)); a_, b_ = len(den[l]), len(den[r_])
            if a_: den[l] += (m if b_ else 2 * m) / a_
            if b_: den[r_] += (m if a_ else 2 * m) / b_
            i = j
        den = across(den, mix * math.sqrt(dz) * .55 / du); den = np.minimum(den, 1.6); foam = np.maximum(foam + (1 - foam) * (1 - np.exp(-dt / .65)), S(.1, .8, step)); wide = int(.55 / du); near = np.max([np.roll(np.where(R[k + 1] > -8, R[k + 1], -9.), s) for s in range(-wide, wide + 1)], 0) - o
        rows.append((o.copy(), np.full(n, zs[k + 1]), T.copy(), den.copy(), foam.copy(), 1 - .55 * S(0, .6, near) * ~hit, np.exp(-(z0 - zs[k + 1]) / 2.2) * np.ones(n)))
    return [np.array(x) for x in zip(*rows)]                              # out, z, seconds, water, foam, fade, unbroken


SHEETS = {'SM_HA_FallsUpper': [], 'SM_HA_FallsLower': []}
def sheet(name, fr, us, f, end, ends, shift=0., thin=1., push=0., lane=0., layer=1):
    """One layer of water as a grid. end: height where it meets water, ends: over how many metres it fades there; push: how far it stands before the first layer, more with the drop.
    layer: its place from the rock to the eye, for the order it is drawn in."""
    out, z, T, den, foam, fade, whole = f; drop = np.maximum(z.max() - z, 0); span = us[-1] - us[0]; wild = min(2.2, .16 * span); y_ = np.zeros(len(z)); rag = [wild * np.clip(.5 + 1.1 * noise(np.stack([z[:, 0] / 6.5, y_ + 3.7 * k + lane, y_], 1), 40 + k) + .5 * noise(np.stack([z[:, 0] / 2.1, y_ + 1.3 * k, y_ + lane], 1), 50 + k), 0, 1)[:, None] for k in (0, 1)]
    side = S(0, .4 + .12 * span / 2, np.minimum(us[None] - us[0] - rag[0], us[-1] - us[None] - rag[1])); cover = np.clip(den * thin, 0, 1) * side; P = fr.at(np.broadcast_to(us, z.shape), out + push * (.35 + .035 * drop), z); keep = (cover > .015) & (z > end - .4)
    C = np.stack([cover, np.clip(foam, 0, 1), np.clip(fade * S(end - .05, end + ends, z), 0, 1), np.clip(whole * (thin > .9), 0, 1)], -1); UV = np.stack([np.broadcast_to(us + lane, z.shape), T + shift], -1); SHEETS[name].append((P, C, UV, keep, layer))


def grid_faces(keep): i = np.arange(keep.size).reshape(keep.shape); q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); return q[keep.ravel()[q].any(1)]


def export(name, V, F, C, UV, slots, sharp=None, part=None, **more):
    k, i = np.unique(F, return_inverse=True); V, C, F = V[k], C[k], i.reshape(F.shape); UV = UV[k] if UV is not None else V[:, :2] / 8; bpy.ops.wm.read_factory_settings(use_empty=True); m = mesh_of(V, F, name); [m.materials.append(bpy.data.materials.new(q)) for q in slots]; L = np.empty(len(m.loops), 'i'); m.loops.foreach_get('vertex_index', L)
    m.uv_layers.new(name='UV').data.foreach_set('uv', UV[L].astype('f').ravel()); m.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER').data.foreach_set('color', np.clip(C[L], 0, 1).astype('f').ravel()); m.polygons.foreach_set('use_smooth', np.ones(len(F), bool)); m.polygons.foreach_set('material_index', np.zeros(len(F), 'i') if part is None else part.astype('i'))
    if sharp: m.set_sharp_from_angle(angle=sharp)
    o = bpy.data.objects.new(name, m); bpy.context.scene.collection.objects.link(o); m.calc_loop_triangles(); lo, hi = V.min(0), V.max(0); f = root / 'Arch' / (name + '.fbx')
    assert bpy.ops.export_scene.fbx(filepath=str(f), object_types={'MESH'}, axis_forward='-Y', axis_up='Z', use_triangles=True, bake_anim=False, mesh_smooth_type='OFF', use_tspace=False, apply_scale_options='FBX_SCALE_UNITS', colors_type='LINEAR') == {'FINISHED'}
    info = dict(name=name, triangles=len(m.loop_triangles), hulls=0, slots=slots, size=[round(float(x), 3) for x in hi - lo], low=[round(float(x), 3) for x in lo], high=[round(float(x), 3) for x in hi], lights=[], leaks=0, leak_rays=0, meta={}, folder='WeepingChasm', **more); f.with_suffix('.json').write_text(json.dumps(info)); print('FALLS', name, info['triangles'], 'triangles', '%.0f s' % (time.time() - t0), flush=True)


def textures(folder):
    """Both tile. Every channel is spread evenly over 0 to 1, so a threshold leaves exactly that share of the surface."""
    w, h = 512, 1024; g = np.random.default_rng(11); fx, fy = np.abs(np.fft.fftfreq(w) * w)[None], np.abs(np.fft.fftfreq(h) * h)[:, None]
    def even(x): r = np.empty(x.size); r[np.argsort(x, axis=None)] = np.linspace(0, 1, x.size); return r.reshape(x.shape)
    def field(ax, ay, p): n = np.fft.fft2(g.normal(size=(h, w))); q = 1 / (1 + (np.hypot(fx / ax, fy / ay)) ** p); q[0, 0] = 0; return np.fft.ifft2(n * q).real
    strand = even((lambda p, q: p / p.std() + .4 * q / q.std())(field(22, 2.6, 3.), field(56, 7, 3.))); froth = even(field(80, 46, 2.6)); wide = even(field(3.4, 3., 4.)); c = np.zeros((h, w)); y, x = np.mgrid[0:h, 0:w]
    for _ in range(620):                                                 # a falling plume: a soft point below, wider and thinner towards its long tail
        cx, cy, wd, ln, a = g.uniform(0, w), g.uniform(0, h), g.uniform(7, 30), g.uniform(110, 420), g.uniform(.3, 1.); dx = np.abs((x[0] - cx + w / 2) % w - w / 2)[None]; s = (((cy - y[:, 0]) % h) / ln)[:, None] - .11 * np.minimum(dx / wd, 3.) ** 2
        c += a * S(-.02, .16, s) * np.clip(1 - s, 0, 1) ** 1.6 * np.exp(-.5 * (dx / (wd * (.5 + 1.1 * np.clip(s, 0, 1)))) ** 2)
    clump = even(c * (.88 + .18 * strand) + .05 * c.std() * strand); rgba = np.stack([clump, strand, froth, wide], -1)
    H_ = .62 * clump + .26 * strand + .12 * froth; k = np.exp(-.5 * ((fx / 120) ** 2 + (fy / 120) ** 2)); H_ = np.fft.ifft2(np.fft.fft2(H_) * k).real; nx, ny = (np.roll(H_, 1, 1) - np.roll(H_, -1, 1)) * 7., (np.roll(H_, 1, 0) - np.roll(H_, -1, 0)) * 7.; nz = 1 / np.sqrt(1 + nx * nx + ny * ny); normal = np.stack([nx * nz, ny * nz, nz, nz * 0 + 1], -1) * (.5, .5, .5, 1) + (.5, .5, .5, 0)
    for name, a in (('T_HC_Falls', rgba), ('T_HC_Falls_N', normal)):
        im = bpy.data.images.new(name, w, h, alpha=True); im.colorspace_settings.name = 'Non-Color'; im.alpha_mode = 'CHANNEL_PACKED'; im.pixels.foreach_set(a[::-1].astype('f').ravel()); im.filepath_raw = str(folder / (name + '.png')); im.file_format = 'PNG'; im.save()


V, F = rock_mesh(); bare = BVHTree.FromPolygons([Vector(p) for p in V.tolist()], F.tolist()); print('FALLS rock', len(F), 'faces', '%.0f s' % (time.time() - t0), flush=True)
def front_of(fr): return lambda u, z: float(np.median([x for x in scan(bare, fr, np.linspace(u - .8, u + .8, 5), [z], 9.)[0] if x > -8] or [0.]))
VL, FL, CL, base = [], [], [], 0
for fr, u, z, w, out, h, seed in LEDGES:
    v, f, op = ledge(fr, u, z, w, out, h, seed, front_of(fr)); n = normals(v, f, 1); VL.append(v); FL.append(f + base); base += len(v)
    CL.append(np.stack([0 * op, np.clip(.72 + .4 * noise(v / 1.7, 5), .4, 1), np.clip(.5 * noise(v / 2.1, 9) * (n[:, 2] > .3), 0, .4), np.clip(op, 0, 1)], -1))
VL, FL, CL = np.concatenate(VL), np.concatenate(FL), np.concatenate(CL); A = np.concatenate([V, VL]); B = np.concatenate([F, FL + len(V)]); tree = BVHTree.FromPolygons([Vector(p) for p in A.tolist()], B.tolist()); print('FALLS ledges', len(FL), 'faces', '%.0f s' % (time.time() - t0), flush=True)

# upper falls: the wide channel and the narrow one, each with a thin torn layer in front; then threads of water over the rock beside them
for u0, u1, seed, amount in ((.6, 9.6, 1, 1.), (-8.6, -2.6, 2, .85)):
    us = np.arange(u0, u1 + .01, .2); r = np.random.default_rng(seed); body = np.clip(amount * (.86 + .5 * across(r.normal(size=len(us)), 3.) * 2.2), .3, 1.25) * S(0, 1.1, np.minimum(us - u0, u1 - us)); f = flow(tree, UPPER, us, 292.25, POOL - .3, .28, body, 1.9, .16, 9., seed=seed)
    sheet('SM_HA_FallsUpper', UPPER, us, f, POOL, .9); sheet('SM_HA_FallsUpper', UPPER, us, f, POOL, 1.2, shift=1.37, thin=.46, push=1., lane=3.7, layer=2)
print('FALLS foot of the upper falls', [np.round(s[0][-1][len(s[0][-1]) // 2], 1).tolist() for s in SHEETS['SM_HA_FallsUpper'][::2]])
for u, z, w, seed in ((-1.2, 288.5, .55, 21), (10.6, 289.5, .7, 22), (12.2, 284., .45, 23), (-10.4, 287., .6, 24), (11.4, 277., .5, 25)):
    us = np.linspace(u - w, u + w, 7); f = flow(tree, UPPER, us, z, POOL - .3, .3, .8 * np.ones(7) * S(0, .45, np.minimum(us - us[0], us[-1] - us) + .12), .5, .07, 9., back=.4, seed=seed, mix=.12, vt=6.); sheet('SM_HA_FallsUpper', UPPER, us, f, POOL, .5, shift=seed * .7, lane=seed * 1.3)
# lower falls: from under the causeway, over the lip and 145 m down
us = np.arange(-7.2, 7.21, .28); r = np.random.default_rng(5); body = np.clip(.95 + across(r.normal(size=len(us)), 2.6) * 1.1, .4, 1.3) * S(0, 1.6, np.minimum(us - us[0], us[-1] - us)); f = flow(tree, LOWER, us, 265.75, 121., .5, body, 1.55, .22, 40., vt=23., back=2.4, seed=5, mix=.42)
sheet('SM_HA_FallsLower', LOWER, us, f, 122., 9.); sheet('SM_HA_FallsLower', LOWER, us, f, 122., 9., shift=2.21, thin=.5, push=1.5, lane=5.1, layer=2); sheet('SM_HA_FallsLower', LOWER, us * 1.12, f, 122., 9., shift=4.6, thin=.28, push=3.4, lane=9.3, layer=3)
print('FALLS lower falls, middle, every 15 m', [np.round(q, 1).tolist() for q in SHEETS['SM_HA_FallsLower'][0][0][9::30, len(us) // 2]])
for u, z, w, seed in ((-8.1, 262., .8, 31), (7.9, 262.5, .9, 32), (9.6, 258., .6, 33), (-9.8, 252., .7, 34), (12.4, 263., .7, 35)):
    us = np.linspace(u - w, u + w, 7); f = flow(tree, LOWER, us, z, 140., .6, .75 * np.ones(7) * S(0, .5, np.minimum(us - us[0], us[-1] - us) + .12), .7, .10, 40., back=.4, seed=seed, mix=.12, vt=9.); sheet('SM_HA_FallsLower', LOWER, us, f, 141., 14., shift=seed * .7, lane=seed * 1.3)

# the pool under the upper falls: unbroken water, foam where the falls come down
x, y = np.meshgrid(np.arange(3., 25., .4), np.arange(400., 417.5, .4)); ground_ = np.array([(lambda h: h[0].z if h[0] else -9.)(tree.ray_cast(Vector((a, b, 266.9)), Vector((0, 0, -1)))) for a, b in zip(x.flat, y.flat)]).reshape(x.shape); depth = POOL - ground_; foot = SHEETS['SM_HA_FallsUpper'][0][0][-1], SHEETS['SM_HA_FallsUpper'][2][0][-1]; foot = np.concatenate(foot)[:, :2]
away = np.min(np.hypot(x[..., None] - foot[:, 0], y[..., None] - foot[:, 1]), -1); C = np.stack([np.ones_like(x), .95 * np.exp(-(away / 3.1) ** 1.3) + .10, S(.0, .22, depth), np.ones_like(x)], -1); SHEETS['SM_HA_FallsUpper'].append((np.stack([x, y, np.full(x.shape, POOL)], -1), C, np.stack([x * .8, away / 1.15 + .35 * noise(np.stack([x, y, x * 0], -1).reshape(-1, 3) / 2.2, 3).reshape(x.shape)], -1), depth > -.05, 0))

# See-through surfaces have to be drawn from the back to the front. Unreal shuffles the triangles of a slot, but draws the slots in their order: one for the pool (0) and one for each layer.
for name, parts in SHEETS.items():
    P, C, U_, Q, D, n0 = [], [], [], [], [], 0
    for p, c, uv, keep, layer in parts: q = grid_faces(keep) + n0; Q.append(q); D.append(np.full(len(q), layer)); P.append(p.reshape(-1, 3)); C.append(c.reshape(-1, 4)); U_.append(uv.reshape(-1, 2)); n0 += keep.size
    P, C, U_, Q = (np.concatenate(k) for k in (P, C, U_, Q)); used, D = np.unique(np.concatenate(D), return_inverse=True); export(name, P, Q, C, U_, ['Falls%d' % k for k in used], part=D, nanite=False, rt=False, fallback=1., field=.1, water=True)
np.savez_compressed(root / 'Arch/falls_preview.npz', rock_v=A, rock_f=B, ledges=len(F)); export('SM_HA_FallsLedges', VL, FL, CL, None, ['Crag'], sharp=.75, nanite=True, rt=False, fallback=.1, field=.2)
textures(here.parents[1] / 'Environment/Shared/Architecture'); actor = lambda mesh: dict(mesh=mesh, at=[0., 0., 0.], yaw=0., scale=[1., 1., 1.], group='WeepingChasm')
(here.parent / 'Architecture/step4_water.json').write_text(json.dumps(dict(about='Written by Walkthrough/waterfall.py', actors={'Falls_Upper': actor('SM_HA_FallsUpper'), 'Falls_Lower': actor('SM_HA_FallsLower'), 'Falls_Ledges': actor('SM_HA_FallsLedges')}, owned=['SM_WeepingFalls', 'Falls_Upper', 'Falls_Lower', 'Falls_Ledges'], lights={}, portals={}), indent=0)); print('FALLS DONE %.0f s' % (time.time() - t0))
