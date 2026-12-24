"""Realism Step 2: masks and layer weightmaps for HighCitadel_Biome1 (Specs/STEP2_LANDSCAPE_MATERIAL.md).
blender -b --factory-startup --python ground_layers.py -- <Saved/HighCitadel>

Reads the heights as they stand in the map (Ground/land.r16, from run.ps1 landscape with HC_LAND=export),
the path mask the bake wrote (T_HighCitadel_Path.png), the water meshes (SM_LochAndRiver, SM_GorgeRiver)
and the script trees (their footprint is the forest floor until PCG trees replace them).
Recomputes every mask from those heights and writes, in Ground/:
  weights/<Layer>.raw   2017 x 2017 uint8 per layer, all layers summing to 255 (HC_LAND=weights imports them)
  masks.png             2048 x 2048 RGB for the material: R wetness, G path, B snow shelter
  masks/*.png           slope, wetness, scree, snow, ... for review
  layers.png            the dominant layer per vertex, layers.json the per-component layer counts
Grid: vertex (row r, column c) is at UE x = -1000 + c*0.99206 m, UE y = -1000 + r*0.99206 m (row = UE y,
which is minus the walkthrough y). All rules are in UE metres, like ground.hlsl was."""
import sys, json, math
from pathlib import Path
import numpy as np
import bpy

root = Path(sys.argv[sys.argv.index('--') + 1:][0])
G = root / 'Ground'
N = 2017
S = 2000. / 2016.                                   # metres per quad
H = np.fromfile(G / 'land.r16', dtype='<u2').reshape(N, N).astype(np.float32) * (1100. / 65536.)
axis = -1000. + np.arange(N, dtype=np.float32) * S
X, Y = np.meshgrid(axis, axis)                      # UE metres; Y[r, c] = axis[r]
LAYERS = ['Rock', 'Scree', 'Turf', 'Forest', 'Mud', 'Snow', 'Shingle', 'Cobble']


def ss(a, b, v):
    t = np.clip((v - a) / (b - a), 0., 1.)
    return t * t * (3. - 2. * t)


def vnoise(scale, seed):
    """Value noise in [0, 1] with features of about `scale` metres."""
    g = np.random.default_rng(seed).random((257, 257)).astype(np.float32)
    u = (X + 5000.) / scale; v = (Y + 5000.) / scale
    i = np.floor(u).astype(np.int64); j = np.floor(v).astype(np.int64)
    fu = u - i; fv = v - j
    fu = fu * fu * (3 - 2 * fu); fv = fv * fv * (3 - 2 * fv)
    i %= 256; j %= 256
    return (g[j, i] * (1 - fu) + g[j, i + 1] * fu) * (1 - fv) + (g[j + 1, i] * (1 - fu) + g[j + 1, i + 1] * fu) * fv


def fbm(scale, seed, octaves=4):
    out = np.zeros_like(X); amp = 1.; tot = 0.
    for k in range(octaves):
        out += amp * vnoise(scale / 2 ** k, seed + k); tot += amp; amp *= .5
    return out / tot


def blur(a, radius_m):
    """Box blur, three passes (close to a Gaussian), radius in metres."""
    r = max(1, int(round(radius_m / S)))
    for _ in range(3):
        for ax in (0, 1):
            c = np.cumsum(np.pad(a, [(r + 1, r) if k == ax else (0, 0) for k in (0, 1)], mode='edge'), axis=ax, dtype=np.float64)
            a = ((np.take(c, range(2 * r + 1, c.shape[ax]), axis=ax) - np.take(c, range(0, c.shape[ax] - 2 * r - 1), axis=ax)) / (2 * r + 1)).astype(np.float32)
    return a


def dilate(mask, radius_m):
    r = max(1, int(round(radius_m / S)))
    out = mask.copy()
    for _ in range(r):
        m = out.copy()
        m[1:] |= out[:-1]; m[:-1] |= out[1:]; m[:, 1:] |= out[:, :-1]; m[:, :-1] |= out[:, 1:]
        out = m
    return out


def image(path):
    img = bpy.data.images.load(str(path))
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32); img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    return px.reshape(h, w, 4)[::-1]                  # top row first, like the file


def save_png(path, arr):
    """arr: (h, w) or (h, w, 3) in [0, 1], top row first."""
    arr = np.clip(arr, 0, 1).astype(np.float32)
    if arr.ndim == 2: arr = np.repeat(arr[..., None], 3, axis=2)
    h, w, _ = arr.shape
    rgba = np.concatenate([arr, np.ones((h, w, 1), np.float32)], axis=2)[::-1]
    img = bpy.data.images.new(path.stem, w, h, alpha=False, float_buffer=False)
    img.colorspace_settings.name = 'Non-Color'
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw = str(path); img.file_format = 'PNG'; img.save()
    bpy.data.images.remove(img)


def mesh_points(name):
    """World vertices and triangles of a walkthrough FBX, in UE metres (x, -y_walk, z)."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    assert bpy.ops.import_scene.fbx(filepath=str(root / (name + '.fbx')), axis_forward='-Y', axis_up='Z') == {'FINISHED'}
    pts, tris = [], []
    base = 0
    for ob in bpy.context.scene.objects:
        if ob.type != 'MESH': continue
        me = ob.data
        me.calc_loop_triangles()
        v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v)
        v = v.reshape(-1, 3) @ np.array(ob.matrix_world)[:3, :3].T + np.array(ob.matrix_world)[:3, 3]
        t = np.empty(len(me.loop_triangles) * 3, np.int64); me.loop_triangles.foreach_get('vertices', t)
        pts.append(v); tris.append(t.reshape(-1, 3) + base); base += len(v)
    v = np.concatenate(pts); t = np.concatenate(tris)
    span = v[:, 0].max() - v[:, 0].min()
    if span > 20000: v /= 100.                         # imported in centimetres
    v[:, 1] *= -1.                                     # walkthrough y (north) -> UE y
    return v, t


def cell(v):
    return (v[:, 0] + 1000.) / S, (v[:, 1] + 1000.) / S   # column, row (float)


# ------------------------------------------------------------------ base fields
gy, gx = np.gradient(H, S)
slope = np.degrees(np.arctan(np.hypot(gx, gy))).astype(np.float32)
nz = (1. / np.sqrt(1. + gx * gx + gy * gy)).astype(np.float32)
lap = (blur(H, 6.) - H)                                # > 0 in hollows, < 0 on ridges and crests
n_big = fbm(60., 11); n_mid = fbm(22., 23); n_fine = fbm(6., 37); n_patch = fbm(30., 51, 5)
pm = image(root / 'T_HighCitadel_Path.png')[..., 0]
assert pm.shape == (N, N), pm.shape
path = pm * (1. - ss(35., 45., slope))                # the road mask never streaks down a cliff face

# Zones from ground.hlsl (UE metres).
south = ss(420., 550., Y)                                                   # the moor, 01-03
valley = ss(23., 54., Y) * (1 - ss(390., 414., Y)) * (1 - ss(178., 256., np.abs(X)))   # 04-06
lane = ss(33., 48., Y) * (1 - ss(147., 169., Y))
village = ss(-282., -272., Y) * (1 - ss(42., 48., Y)) * (1 - ss(17., 27., np.abs(X)))
village *= ss(.57, .92, nz) * ss(116., 135., H)
chasm = ss(205., 230., -Y) * (1 - ss(494., 554., -Y)) * ss(6., 27., X)
east = ss(262., 330., X) * ss(430., 520., -Y)                                # 19
walls = ss(-25., 0., -Y) * (1 - east) * (1 - village)                        # north of the valley
court = ss(181., 185., X) * (1 - ss(214., 218., X)) * ss(634., 637., -Y) * (1 - ss(666., 670., -Y))
court *= ss(.9, .97, nz) * ss(336., 337.5, H) * (1 - ss(343., 345., H))
stack = 1 - ss(18., 34., np.hypot(X + 424., Y - 677.))

# ------------------------------------------------------------------ water
wz = np.full((N, N), -1e4, np.float32)
for name in ('SM_LochAndRiver', 'SM_GorgeRiver'):
    v, t = mesh_points(name)
    c, r = cell(v)
    for a, b, d in t:
        cs = c[[a, b, d]]; rs = r[[a, b, d]]; zs = v[[a, b, d], 2]
        c0 = max(int(np.floor(cs.min())), 0); c1 = min(int(np.ceil(cs.max())), N - 1)
        r0 = max(int(np.floor(rs.min())), 0); r1 = min(int(np.ceil(rs.max())), N - 1)
        if c1 < c0 or r1 < r0: continue
        cc, rr = np.meshgrid(np.arange(c0, c1 + 1), np.arange(r0, r1 + 1))
        den = (rs[1] - rs[2]) * (cs[0] - cs[2]) + (cs[2] - cs[1]) * (rs[0] - rs[2])
        if abs(den) < 1e-9: continue
        l0 = ((rs[1] - rs[2]) * (cc - cs[2]) + (cs[2] - cs[1]) * (rr - rs[2])) / den
        l1 = ((rs[2] - rs[0]) * (cc - cs[2]) + (cs[0] - cs[2]) * (rr - rs[2])) / den
        l2 = 1 - l0 - l1
        inside = (l0 >= -.02) & (l1 >= -.02) & (l2 >= -.02)
        z = l0 * zs[0] + l1 * zs[1] + l2 * zs[2]
        sub = wz[r0:r1 + 1, c0:c1 + 1]
        sub[inside] = np.maximum(sub[inside], z[inside])
    print('WATER', name, len(t), flush=True)
wet_cell = wz > H + .03                                # under water
near_water = dilate(wet_cell, 6.)
level = blur(np.where(wet_cell, wz, 0.), 8.) / np.maximum(blur(wet_cell.astype(np.float32), 8.), 1e-4)
shore = near_water & ~wet_cell & (H - level < 1.6) & (slope < 25.)

# ------------------------------------------------------------------ trees (script meshes) -> forest floor
trees = np.zeros((N, N), np.float32)
for name in ('SM_PineBelts', 'SM_LochPines', 'SM_GorgeFir', 'SM_RG_Firs', 'SM_MR_Trees', 'SM_TH_Forest', 'SM_TH_Firs'):
    if not (root / (name + '.fbx')).exists(): continue
    v, _ = mesh_points(name)
    c, r = cell(v)
    ok = (c >= 0) & (c < N - 1) & (r >= 0) & (r < N - 1)
    np.add.at(trees, (np.rint(r[ok]).astype(int), np.rint(c[ok]).astype(int)), 1.)
    print('TREES', name, int(ok.sum()), flush=True)
canopy = ss(.05, .3, blur(np.minimum(trees, 6.) / 6., 3.))   # any tree vertex within about 3 m

# ------------------------------------------------------------------ flow wetness (D8 accumulation)
Hf = blur(H, 1.5)
pad = np.pad(Hf, 1, mode='edge')
best = np.zeros((N, N), np.float32); rcv = np.full((N, N), -1, np.int64)
idx = np.arange(N * N).reshape(N, N)
for dr, dc in ((-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)):
    drop = (Hf - pad[1 + dr:1 + dr + N, 1 + dc:1 + dc + N]) / math.hypot(dr, dc)
    nb = np.clip(idx + dr * N + dc, 0, N * N - 1)
    take = drop > best
    best = np.where(take, drop, best); rcv = np.where(take, nb, rcv)
order = np.argsort(-Hf, axis=None).tolist()
acc = [1.] * (N * N); rl = rcv.ravel().tolist()
for i in order:
    j = rl[i]
    if j >= 0: acc[j] += acc[i]
acc = np.array(acc, np.float32).reshape(N, N)
flow = ss(math.log(120.), math.log(4000.), np.log(acc)) * (1 - ss(6., 14., slope))
flow = blur(flow, 1.5)

# ------------------------------------------------------------------ layer strengths
jit = n_fine - .5
rock = ss(33., 40., slope + 8. * jit)
rock = np.maximum(rock, walls * ss(22., 30., slope + 8. * jit))              # dark walls round the town and gorge
rock = np.maximum(rock, east * ss(24., 32., slope + 8. * jit))
rock = np.maximum(rock, ss(1.2, 3.5, -lap) * ss(300., 360., H + 40. * (n_mid - .5)) * ss(15., 25., slope))  # bare ridges
rock = np.maximum(rock, stack)
rock = blur(rock, 1.)
rock *= 1. - ss(.15, .45, path)

cliff = blur((slope > 40.).astype(np.float32), 8.)
scree = ss(26., 31., slope + 5. * jit) * (1 - ss(38., 43., slope + 5. * jit))
scree *= ss(.08, .3, cliff) * ss(.3, .55, .6 * n_patch + .4 * n_fine)
scree = np.maximum(scree, chasm * ss(14., 20., slope) * (1 - ss(36., 42., slope)) * ss(.35, .6, n_patch))
scree *= 1. - ss(.15, .45, path)

shingle = shore.astype(np.float32) * ss(.25, .5, .7 * n_fine + .3 * n_mid + .25)
shingle = blur(shingle, 1.)

track = np.maximum(south, valley) * ss(.16, .52, path + .08 * (n_mid - .5))
fen = south * ss(5., 1.5, slope) * (1 - ss(70., 90., H)) * ss(.45, .7, n_patch)
mud = np.maximum.reduce([track, .85 * flow * (1 - ss(.0, .5, rock)), fen])
mud = np.where(wet_cell, 1., mud)                     # loch and river beds (under opaque water)

forest = canopy * (1 - ss(250., 290., H + 30. * (n_mid - .5)))
forest = np.maximum(forest, east * ss(.82, .92, nz) * (1 - ss(250., 300., H + 40. * (n_mid - .5))) * ss(.3, .55, n_patch))

cobble = np.maximum(village, court)
# The alpine path above about 250 m (13-17): dark stone under packed snow, no moor turf.
alpine = ss(236., 252., H) * (1. - np.maximum(south, valley))

snow = ss(225., 255., H + 30. * (n_mid - .5)) * ss(.6, .72, nz + .08 * jit)                   # heavy from about 240 m
# Painting 19: the peaks east of the overlook are dark rock, with snow in streaks on ledges and in gullies.
snow *= 1. - east * (1. - .8 * ss(.8, .93, nz + .1 * jit) * ss(.4, .62, n_patch))
# Patches from 130-160 m that close up towards the heavy snow at 240 m.
thin = .58 - .34 * ss(140., 235., H)
patchy = ss(128., 165., H + 30. * (n_mid - .5)) * ss(.72, .85, nz) * ss(thin - .1, thin + .1, .5 * n_patch + .5 * n_mid) * (1. - .7 * east)
# 04-06: the snowline of the sheltered river valley drops from 148 m on the highland to about 106 m at the gate.
line = 148. - 42. * (1 - ss(102., 334., Y)) + 40. * ss(170., 290., Y)
drift = ss(line - 32., line + 35., H + 50. * (n_mid - .5) + 18. * jit) * ss(.6, .84, nz + .1 * jit)
drift = np.maximum(drift, .8 * ss(.56, .68, .5 * n_patch + .5 * n_fine) * ss(262., 300., Y) * ss(.68, .95, nz))
drift *= valley * (.4 + .5 * ss(.4, .6, .5 * n_patch + .5 * n_fine))        # grass shows through
ledge = np.maximum(walls, chasm) * ss(150., 210., H + 40. * (n_mid - .5)) * ss(.62, .82, nz + .13 * jit) * ss(.35, .6, n_patch)
snow = np.maximum.reduce([snow, patchy, drift, ledge])
snow *= 1. - .75 * ss(.1, .6, path) * south                                # the moor track stays dark mud
snow *= 1. - ss(.08, .4, path) * valley * (.95 - .4 * ss(.52, .66, n_fine))  # the valley track: mud with slush
trodden = (.85 - .45 * ss(.48, .62, n_fine)) * (1. - alpine) + (.72 - .55 * ss(.42, .56, n_fine)) * alpine   # packed snow up high
snow *= 1. - ss(.1, .6, path) * (1 - np.maximum(south, valley)) * trodden    # gorge path and court
snow *= 1. - .6 * ss(.0, .4, mud * south)
# The village streets: trodden setts with snow in patches, deeper away from the ruts and along the walls.
street = .75 * ss(.5, .64, .55 * n_fine + .45 * n_mid + .13 * (1 - path))
snow = snow * (1 - village) + street * village
snow = np.where(wet_cell | shore, 0., snow)
shelter = blur(ss(0., 2.5, lap) * ss(.8, .95, nz), 3.)                     # hollows fill with snow first (material)

# ------------------------------------------------------------------ compose
rem = np.ones((N, N), np.float32)
w = {}
for name, s in (('Cobble', cobble), ('Rock', rock), ('Shingle', shingle), ('Scree', scree), ('Mud', mud), ('Forest', forest)):
    s = np.clip(s, 0., 1.)
    w[name] = rem * s; rem = rem * (1 - s)
bare = alpine * np.maximum(ss(.02, .15, path), ss(.02, .2, blur((path > .1).astype(np.float32), 5.)))   # and about 10 m beside it
w['Rock'] = w['Rock'] + rem * bare
w['Turf'] = rem * (1. - bare)
cover = np.clip(blur(snow, 1.2), 0., 1.)            # no single-vertex speckle
for name in list(w): w[name] = w[name] * (1 - cover)
w['Snow'] = cover
W = np.stack([w[n] for n in LAYERS])
# Thin layers cost a weightmap channel and a permutation for little to see: drop them (layer budget).
MIN = {'Rock': .05, 'Scree': .2, 'Turf': .05, 'Forest': .2, 'Mud': .18, 'Snow': .06, 'Shingle': .2, 'Cobble': .1}
for i, n in enumerate(LAYERS): W[i][W[i] < MIN[n]] = 0.
W /= np.maximum(W.sum(0, keepdims=True), 1e-6)
q = np.floor(W * 255.).astype(np.int32)
rest = 255 - q.sum(0)
frac = W * 255. - q
rank = np.argsort(-frac, axis=0)
for k in range(len(LAYERS)):
    add = (rest > k)
    np.put_along_axis(q, rank[k:k + 1], np.take_along_axis(q, rank[k:k + 1], 0) + add[None], 0)
assert (q.sum(0) == 255).all()
(G / 'weights').mkdir(exist_ok=True)
for i, name in enumerate(LAYERS):
    q[i].astype(np.uint8).tofile(G / 'weights' / (name + '.raw'))

# ------------------------------------------------------------------ material masks (2048 x 2048, power of two)
wet = np.maximum.reduce([flow, track * ss(.45, .7, path), blur(near_water.astype(np.float32), 5.) * (1 - ss(1., 4., H - level)), fen])
grid = (np.arange(2048) + .5) * (2016. / 2048.)       # texel centre in quads


def resample(a):
    i0 = np.floor(grid).astype(int); f = (grid - i0).astype(np.float32); i1 = np.minimum(i0 + 1, N - 1)
    a = a[i0] * (1 - f)[:, None] + a[i1] * f[:, None]
    return a[:, i0] * (1 - f)[None] + a[:, i1] * f[None]


wet = np.maximum(wet, .55 * village * ss(.3, .8, path))   # wet setts in the ruts
save_png(G / 'masks.png', np.stack([resample(np.clip(wet, 0, 1)), resample(path), resample(shelter)], axis=2))

# How snowy the ground is, about 4 m per texel: M_HC_Rock, M_HC_Bark and M_HC_Foliage put snow on what stands there (Step 3c).
def ground_snow(cover):
    m = cover[:2016, :2016].reshape(504, 4, 504, 4).mean((1, 3)); i = np.minimum((np.arange(512) * 504 / 512).astype(int), 503); m = m[i][:, i]
    for _ in range(2): m = (m + np.roll(m, 1, 0) + np.roll(m, -1, 0) + np.roll(m, 1, 1) + np.roll(m, -1, 1)) / 5
    return np.stack([m] * 3, 2)


save_png(G / 'ground_snow.png', ground_snow(w['Snow']))

# ------------------------------------------------------------------ review
(G / 'masks').mkdir(exist_ok=True)
for name, a in (('slope', slope / 60.), ('wetness', wet), ('flow', flow), ('scree', scree), ('snow', snow), ('rock', rock),
                ('trees', canopy), ('shore', shore.astype(np.float32)), ('water', wet_cell.astype(np.float32)), ('path', path)):
    save_png(G / 'masks' / (name + '.png'), a[::2, ::2])
colours = np.array([(.32, .33, .36), (.55, .52, .45), (.55, .45, .2), (.12, .3, .12), (.25, .16, .08), (.95, .95, 1.), (.2, .5, .7), (.8, .3, .3)], np.float32)
dom = q.argmax(0)
save_png(G / 'layers.png', colours[dom][::2, ::2] * (.75 + .25 * (q.max(0) / 255.))[::2, ::2, None])
counts = {}
comp = {}
for cy in range(16):
    for cx in range(16):
        blk = q[:, cy * 126:cy * 126 + 127, cx * 126:cx * 126 + 127]
        used = [LAYERS[i] for i in range(len(LAYERS)) if blk[i].any()]
        comp['%d,%d' % (cx, cy)] = used
        counts[len(used)] = counts.get(len(used), 0) + 1
share = {n: round(float((dom == i).mean()) * 100, 2) for i, n in enumerate(LAYERS)}
(G / 'layers.json').write_text(json.dumps({'counts': counts, 'dominant_percent': share, 'components': comp}, indent=1))
print('LAYERS', json.dumps(counts), json.dumps(share), flush=True)
