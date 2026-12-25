"""Turn raw Tripo .glb files into game props (realism rule 14: AI meshes for props only, never walkable buildings).

    blender -b --factory-startup --python prep_tripo_props.py -- [Lamp,Cart]     every Tripo/Raw/<Name>.glb, or the named ones
    blender -b --factory-startup --python prep_tripo_props.py -- selftest        a cart with painted-on shadows, to prove the cleaning

For each prop: real size, pivot on the ground (or on the wall it hangs on), triangle budget; the shadows painted into the colour are
fitted against the real sky exposure of the mesh and divided out; albedo levelled like the trim sheets; roughness, normal, metal and AO
maps made or cleaned; the kit's baked weather in the vertex colours; glass and coals moved to their own glowing materials; convex
collision. Writes Tripo/Processed/SM_HA_<Name>.fbx, .json and T_HC_Tripo_<Name>_{D,N,M}.png. arch.py takes these before the stand-ins of
highland_props.py. They are Nanite meshes (dense, no LOD pops, cheap in the virtual shadow maps); props under 1 m stay out of ray tracing."""
import sys, json, math
from pathlib import Path
import numpy as np
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import highland_kit as K
RAW, DONE = HERE / 'Tripo/Raw', HERE / 'Tripo/Processed'
# src: the kept roll in Tripo/Raw (Tripo/README.md lists every roll). fit: axis and length in metres after the turn; yaw turns the model so
# that its front looks along -y, like every kit part; wall: it hangs on a wall, pivot in the middle of its back, sink metres of it inside
# the wall. hulls: slabs along the longest axis. metal: a number, or 'map' for Tripo's own mask. glow: glass between these shares of the
# height that is brighter than the third number. ember: coals, faces within this radius (m) between two heights. bright: how light bare metal is. lie: a hide that was modelled standing lies down, its front up, its thickness times this number. rt: seen by ray tracing.
STONE = dict(rough=.74, metal=0., albedo=(.128, .137, .150), desat=.55, wet=.5, tris=90000)
OAK = dict(rough=.78, metal='map', albedo=(.078, .068, .058), desat=.45)
IRON = dict(rough=.5, metal='map', albedo=(.040, .039, .039), desat=.4)
HIDE = dict(rough=.92, metal=0., snow=0., wet=0., hulls=0, tris=60000)
PROPS = {
    # Stage 1: the lower village (views 07 to 12)
    'StreetLamp':   dict(IRON, src='Lamp_a1', fit=('z', 3.95), hulls=4, metal=1., albedo=(.024, .023, .023), bright=1.7, rough=.56, glow=(.60, .90, .30)),
    'Cart':         dict(OAK, src='Cart_a1', fit=('x', 2.95), yaw=180, hulls=4, desat=.62, rt=True),
    'Wagon':        dict(OAK, src='Wagon_a1', fit=('x', 4.7), hulls=5, tris=80000, desat=.66, albedo=(.088, .080, .070), rt=True),
    'Cresset':      dict(IRON, src='Brazier_b1', fit=('z', 1.1), hulls=1, stray=True, ember=(.195, .24, .66), bright=3.),
    'Crest':        dict(STONE, src='Crest_a1', fit=('z', 1.25), yaw=-90, hulls=1, wall=True, sink=.11, albedo=(.150, .158, .170)),
    'Anvil':        dict(OAK, src='Anvil_b1', fit=('z', 1.02), yaw=-90, hulls=2, albedo=(.066, .060, .056)),
    'TavernSign':   dict(OAK, src='TavernSign_a1', fit=('z', 1.35), hulls=1, wall=True, albedo=(.080, .072, .062)),
    'SmithySign':   dict(IRON, src='SmithySign_a1', fit=('z', 1.4), yaw=180, hulls=1, wall=True, albedo=(.050, .050, .051)),
    'GargoyleA':    dict(STONE, src='GargoyleSpout_a1', fit=('y', 1.3), hulls=1, wall=True, sink=.12, rt=True),
    'MarketGoods':  dict(OAK, src='MarketGoods_a1', fit=('x', 2.0), yaw=-90, hulls=2, desat=.5, metal=0., albedo=(.105, .092, .072), rt=True),
    'Fountain':     dict(STONE, src='Fountain_a1', fit=('z', 2.35), hulls=3, tris=80000, rt=True),
    # Stage 2: moor ruins, outer gate, chasm
    'CelticCross':  dict(STONE, src='CelticCross_a1', fit=('z', 3.1), yaw=-90, hulls=2, rt=True),
    'BrokenCross':  dict(STONE, src='BrokenCross_a2', fit=('z', 1.9), yaw=-90, hulls=2, rt=True),
    'GravestoneA':  dict(STONE, src='GravestoneA_a1', fit=('z', 1.2), yaw=-90, hulls=1, tris=50000, rt=True),
    'GravestoneB':  dict(STONE, src='GravestoneB_a1', fit=('z', 1.05), yaw=-90, hulls=1, tris=50000, rt=True),
    'Guardian':     dict(STONE, src='Guardian_a2', fit=('z', 3.6), yaw=-90, hulls=2, size=2048, rt=True),
    'Shrine':       dict(STONE, src='Shrine_a1', fit=('z', 2.7), yaw=-90, hulls=2, rt=True),
    'GateRelief':   dict(STONE, src='GateRelief_a1', fit=('x', 2.8), yaw=-90, hulls=1, wall=True, sink=.06, size=2048, rt=True),
    'GravestoneC':  dict(STONE, src='GravestoneC_a1', fit=('z', 1.25), yaw=-90, hulls=1, tris=50000, rt=True),
    'AbbeyRelief':  dict(STONE, src='AbbeyRelief_a1', fit=('x', 2.2), yaw=-90, hulls=1, wall=True, sink=.06, size=2048, desat=.75, rt=True),
    'Tomb':         dict(STONE, src='Tomb_a1', fit=('x', 2.5), yaw=-90, hulls=1, size=2048, rt=True),
    'WatchBell':    dict(OAK, src='WatchBell_a1', fit=('z', 2.9), yaw=-90, hulls=2, rt=True),
    'Cauldron':     dict(IRON, src='Cauldron_b1', fit=('z', 1.9), hulls=1, albedo=(.045, .044, .043)),
    'Ballista':     dict(OAK, src='Ballista_b1', fit=('x', 2.9), hulls=2, rt=True),
    'SpearRack':    dict(OAK, src='SpearRack_a1', fit=('x', 2.2), yaw=-90, hulls=2, rt=True),
    'ApothecarySign': dict(OAK, src='ApothecarySign_a1', fit=('z', 1.25), hulls=1, wall=True, albedo=(.070, .063, .056)),
    'WeaponRack':   dict(OAK, src='WeaponRack_a1', fit=('z', 1.95), yaw=-90, hulls=2, rt=True),
    # Stage 3: the citadel and the throne hall
    'StatueSaint':  dict(STONE, src='StatueSaint_a1', fit=('z', 2.5), yaw=-90, hulls=1, wall=True, sink=.05, rt=True),
    'StatueKnight': dict(STONE, src='StatueKnight_a1', fit=('z', 2.5), yaw=-90, hulls=1, rt=True),
    'StatueWarden': dict(STONE, src='StatueWarden_a1', fit=('z', 2.5), yaw=-90, hulls=1, rt=True),
    'StatueQueen':  dict(STONE, src='StatueQueen_a1', fit=('z', 2.5), yaw=-90, hulls=1, rt=True),
    'GargoyleB':    dict(STONE, src='GargoyleB_a1', fit=('z', 1.5), yaw=-90, hulls=1, rt=True),
    'Tympanum':     dict(STONE, src='Tympanum_a1', fit=('x', 3.4), yaw=-90, hulls=1, wall=True, sink=.05, tris=120000, size=2048, rt=True),
    'CitadelCrest': dict(STONE, src='CitadelCrest_a1', fit=('z', 2.2), yaw=-90, hulls=1, wall=True, sink=.08, size=2048, rt=True),
    'Urn':          dict(STONE, src='Urn_a1', fit=('z', 2.3), hulls=2, tris=70000, rt=True),
    'CloisterBrazier': dict(IRON, src='CloisterBrazier_a1', fit=('z', 1.75), hulls=2, tris=80000, ember=(.25, 1.59, 1.76), bright=3., rt=True),
    'Candelabra':   dict(IRON, src='Candelabra_a1', fit=('z', 2.25), hulls=1, tris=90000, snow=0., wet=0., rt=True),
    'WarTable':     dict(OAK, src='WarTable_a1', fit=('x', 2.6), yaw=-90, hulls=2, tris=100000, size=2048, desat=.4, albedo=(.135, .108, .082), snow=0., wet=0., rt=True),
    'WarChest':     dict(OAK, src='WarChest_a1', fit=('x', 1.15), yaw=-90, hulls=1, snow=0., wet=0., rt=True),
    'ArmourStand':  dict(OAK, src='ArmourStand_a1', fit=('z', 1.95), yaw=-90, hulls=1, tris=80000, snow=0., wet=0., rt=True),
    'MasterForge':  dict(STONE, src='MasterForge_a1', fit=('z', 3.1), yaw=-90, hulls=3, tris=110000, size=2048, metal='map', albedo=(.110, .112, .118), snow=0., wet=0., rt=True, ember=(.44, 1.08, 1.34), flame=.62, light_z=1.8),
    'Capital':      dict(STONE, src='Capital_a1', fit=('x', 1.1), hulls=1, tris=80000, wet=.2, rt=True),
    'Finial':       dict(STONE, src='Finial_a1', fit=('z', 1.5), yaw=-90, hulls=1, tris=60000),
    'Reliquary':    dict(STONE, src='Reliquary_a1', fit=('z', 2.3), yaw=-90, hulls=1, rt=True),
    'DoorKnocker':  dict(IRON, src='DoorKnocker_a1', fit=('z', .85), yaw=-90, hulls=1, wall=True, sink=.03, tris=50000, metal=1., desat=1., bright=4., rough=.44),
    'Grindstone':   dict(OAK, src='Grindstone_a1', fit=('z', 1.35), yaw=-90, hulls=2, snow=0., wet=0., rt=True),
    'Alchemy':      dict(OAK, src='Alchemy_a1', fit=('z', 2.3), yaw=-90, hulls=2, tris=110000, size=2048, desat=.35, albedo=(.085, .070, .060), snow=0., wet=0., rt=True),
    'GunBench':     dict(OAK, src='GunBench_a1', fit=('x', 2.5), yaw=-90, hulls=2, tris=110000, size=2048, desat=.35, albedo=(.125, .100, .078), snow=0., wet=0., rt=True),
    'Bookshelf':    dict(OAK, src='Bookshelf_a1', fit=('z', 2.9), yaw=-90, hulls=1, tris=90000, size=2048, desat=.3, albedo=(.082, .066, .054), snow=0., wet=0., rt=True),
    'Lectern':      dict(OAK, src='Lectern_a1', fit=('z', 1.75), yaw=-90, hulls=1, desat=.4, albedo=(.070, .062, .054), snow=0., wet=0., rt=True),
    'FirePit':      dict(STONE, src='FirePit_a1', fit=('x', 3.2), hulls=1, tris=110000, size=2048, desat=1., rough=.82, snow=0., wet=0., rt=True),
    'Throne':       dict(OAK, src='Throne_a1', fit=('z', 3.0), yaw=-90, hulls=2, tris=140000, size=2048, desat=.35, rough=.62, albedo=(.060, .046, .040), snow=0., wet=0., rt=True),
    # Stage 3: more furniture for the throne hall
    'AltarTable':   dict(OAK, src='AltarTable_b1', fit=('x', 2.35), yaw=-90, hulls=1, tris=90000, size=2048, metal=0., desat=.75, albedo=(.058, .047, .039), snow=0., wet=0., rt=True),
    'MapCabinet':   dict(OAK, src='MapCabinet_a1', fit=('z', 2.45), yaw=-90, hulls=1, tris=100000, size=2048, desat=.35, albedo=(.115, .092, .070), snow=0., wet=0., rt=True),
    'ScrollBarrel': dict(OAK, src='ScrollBarrel_a1', fit=('z', 1.35), yaw=-90, hulls=1, tris=50000, desat=.4, albedo=(.092, .080, .064), snow=0., wet=0., rt=True),
    'Books':        dict(OAK, src='Books_a1', fit=('z', .40), yaw=-90, hulls=1, tris=36000, metal=0., desat=.4, albedo=(.160, .130, .095), snow=0., wet=0.),
    'HerbCrate':    dict(OAK, src='HerbCrate_a1', fit=('x', .95), yaw=-90, hulls=1, tris=50000, metal=0., desat=.3, albedo=(.066, .068, .050), snow=0., wet=0.),
    'MusketStand':  dict(OAK, src='MusketStand_a1', fit=('z', 1.55), yaw=-90, hulls=1, tris=60000, desat=.4, albedo=(.052, .046, .041), snow=0., wet=0., rt=True),
    'Backpack':     dict(OAK, src='Backpack_a1', fit=('z', .70), yaw=-90, hulls=1, tris=45000, desat=.45, albedo=(.110, .085, .065), snow=0., wet=0.),
    'Armchair':     dict(OAK, src='Armchair_a1', fit=('z', 1.45), yaw=-90, hulls=2, desat=1., albedo=(.064, .050, .040), snow=0., wet=0., rt=True),
    'PeltBear':     dict(HIDE, src='PeltBear_a1', fit=('y', 2.15), yaw=-90, lie=.3, desat=.45, albedo=(.150, .108, .072)),
    'DeerHide':     dict(HIDE, src='DeerHide_a1', fit=('x', 2.3), desat=.5, albedo=(.370, .315, .240)),
}
SIZE = 1024
LUM = np.array([.2126, .7152, .0722])
to_lin = lambda c: np.where(c <= .04045, c / 12.92, ((np.maximum(c, 0) + .055) / 1.055) ** 2.4)
to_srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 0) ** (1 / 2.4) - .055)


def pixels(img, size):
    """An image as rows from the bottom (like UV), 0..1, resized."""
    img = img.copy(); img.scale(size, size); a = np.empty(size * size * 4, 'f'); img.pixels.foreach_get(a); return a.reshape(size, size, 4).astype(float)


def save(name, rgb):
    im = bpy.data.images.new(name, rgb.shape[1], rgb.shape[0], alpha=False); im.colorspace_settings.name = 'Non-Color'
    im.pixels.foreach_set(np.dstack([np.clip(rgb, 0, 1), np.ones(rgb.shape[:2])]).astype('f').ravel()); im.filepath_raw = str(DONE / (name + '.png')); im.file_format = 'PNG'; im.save()


def linked(mat, socket):
    """The image that feeds a socket of the Principled shader, through a normal map or separate-colour node."""
    b = next((n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None) if mat and mat.use_nodes else None
    todo = [l.from_node for l in b.inputs[socket].links] if b else []
    while todo:
        n = todo.pop()
        if n.type == 'TEX_IMAGE': return n.image
        todo += [l.from_node for i in n.inputs for l in i.links]


def load(path, o):
    for x in list(bpy.data.objects): bpy.data.objects.remove(x)
    bpy.ops.import_scene.gltf(filepath=str(path)); obs = [x for x in bpy.context.scene.objects if x.type == 'MESH']; assert obs, path
    bpy.ops.object.select_all(action='DESELECT'); [x.select_set(True) for x in obs]; bpy.context.view_layer.objects.active = obs[0]
    if len(obs) > 1: bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active; bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM'); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); me = ob.data
    maps = {k: linked(me.materials[0], s) if me.materials else None for k, s in (('D', 'Base Color'), ('N', 'Normal'), ('R', 'Roughness'))}; raw = sum(len(p.vertices) - 2 for p in me.polygons)
    tris = o.get('tris', 60000); thin = raw > tris * 1.03
    if thin: m = ob.modifiers.new('d', 'DECIMATE'); m.ratio = tris / raw; m.use_collapse_triangulate = True
    m = ob.modifiers.new('t', 'TRIANGULATE'); dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    V = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3); T = np.empty(len(me.polygons) * 3, int); me.polygons.foreach_get('vertices', T); T = T.reshape(-1, 3)
    UV = np.empty(len(me.loops) * 2); me.uv_layers[0].data.foreach_get('uv', UV); UV = UV.reshape(-1, 3, 2); CN = np.empty(len(me.loops) * 3); me.corner_normals.foreach_get('vector', CN); CN = CN.reshape(-1, 3, 3)
    if o.get('stray'):                                               # pieces that lie beside the prop: their middle is outside the box round the largest piece
        _, key = np.unique(np.round(V * 20000).astype(np.int64), axis=0, return_inverse=True); K3 = key.ravel()[T]; c = np.arange(K3.max() + 1)
        while True:
            m = c[K3].min(1); d = c.copy(); [np.minimum.at(d, K3[:, k], m) for k in range(3)]; d = d[d]
            if (d == c).all(): break
            c = d
        a = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1); g = c[K3[:, 0]]; area = np.bincount(g, a); C = V[T].mean(1); main = V[T[g == area.argmax()]].reshape(-1, 3); lo, hi = main.min(0) - .01, main.max(0) + .01; keep = np.ones(len(T), bool)
        for piece in np.unique(g): q = g == piece; m = C[q].mean(0); keep[q] = ((m > lo) & (m < hi)).all()
        print('STRAY', path.stem, 'pieces', len(np.unique(g)), 'dropped', len(np.unique(g[~keep])), 'triangles', int((~keep).sum())); T, UV, CN = T[keep], UV[keep], CN[keep]
    return V, T, UV, maps, raw, None if thin else CN


def raster(UV, val, size):
    """Paint corner values (triangles, 3, channels) into the texture, then grow the edges by 8 pixels."""
    out = np.zeros((size, size, val.shape[2])); hit = np.zeros((size, size), bool); Q = (UV % 1.0001) * size - .5
    for q, v in zip(Q, val):
        x0, y0 = np.floor(q.min(0)).astype(int).clip(0, size - 1); x1, y1 = np.ceil(q.max(0)).astype(int).clip(0, size - 1); d = (q[1, 1] - q[2, 1]) * (q[0, 0] - q[2, 0]) + (q[2, 0] - q[1, 0]) * (q[0, 1] - q[2, 1])
        if abs(d) < 1e-9: continue
        X, Y = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1)); a = ((q[1, 1] - q[2, 1]) * (X - q[2, 0]) + (q[2, 0] - q[1, 0]) * (Y - q[2, 1])) / d; b = ((q[2, 1] - q[0, 1]) * (X - q[2, 0]) + (q[0, 0] - q[2, 0]) * (Y - q[2, 1])) / d
        ok = (a > -.02) & (b > -.02) & (a + b < 1.02); yy, xx = Y[ok], X[ok]; w = np.stack([a[ok], b[ok], 1 - a[ok] - b[ok]], 1); out[yy, xx] = w @ v; hit[yy, xx] = True
    for _ in range(8):
        for ax, st in ((0, 1), (0, -1), (1, 1), (1, -1)): h = np.roll(hit, st, ax); new = h & ~hit; out[new] = np.roll(out, st, ax)[new]; hit = hit | new
    out[~hit] = out[hit].mean(0); return out, hit


def exposure(V, T):
    """Per vertex: normal, share of the sky it sees (cosine weighted) and near occlusion. What a baked shadow follows."""
    tree = BVHTree.FromPolygons(V.tolist(), T.tolist()); fn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); N = np.zeros_like(V); [np.add.at(N, T[:, k], fn) for k in range(3)]; L = np.linalg.norm(N, axis=1)[:, None]; N = np.where(L > 1e-12, N / np.maximum(L, 1e-12), (0., 0., 1.))
    g = np.random.default_rng(3); D = g.normal(size=(48, 3)); D /= np.linalg.norm(D, axis=1)[:, None]; ao = np.empty(len(V)); r = np.ptp(V, axis=0).max()
    for i, (p, n) in enumerate(zip(V, N)):
        d = np.where((D @ n)[:, None] < 0, -D, D); o = Vector(p + n * r * .004); w = d @ n; free = np.array([tree.ray_cast(o, Vector(x), r * .5)[0] is None for x in d]); ao[i] = (w * free).sum() / w.sum()
    return N, ao


def weather_fit(lum, chroma, N, ao):
    """How much of the brightness follows occlusion and facing up, within groups of the same colour (so dark wood stays dark)."""
    k = 5; g = np.random.default_rng(1); c = chroma[g.choice(len(chroma), k, False)]
    for _ in range(12): lab = np.argmin(((chroma[:, None] - c[None]) ** 2).sum(2), 1); c = np.array([chroma[lab == j].mean(0) if (lab == j).any() else c[j] for j in range(k)])
    y = np.log(np.maximum(lum, .004)); X = np.stack([np.log(np.maximum(ao, .12)), N[:, 2]], 1); yc, Xc = y.copy(), X.copy()
    for j in range(k):
        m = lab == j
        if m.any(): yc[m] -= y[m].mean(); Xc[m] -= X[m].mean(0)
    beta = np.linalg.lstsq(Xc.T @ Xc + np.eye(2) * 1e-3 * len(y), Xc.T @ yc, rcond=None)[0].clip(0, (1.4, .8)); shade = X @ beta; corr = lambda q: float(np.corrcoef(q, Xc[:, 0])[0, 1])
    return shade - np.percentile(shade, 85), beta, corr(yc), corr(yc - Xc @ beta)


def blur(a, r):
    for ax in (0, 1):
        q = np.cumsum(np.concatenate([np.take(a, range(-r - 1, 0), ax), a, np.take(a, range(0, r), ax)], ax), ax); n = a.shape[ax]; a = (np.take(q, range(2 * r + 1, 2 * r + 1 + n), ax) - np.take(q, range(0, n), ax)) / (2 * r + 1)
    return a


def process(name, path, o):
    size = o.get('size', SIZE); V, T, UV, maps, raw, CN = load(path, o); assert maps['D'], (name, 'has no colour texture'); ax = 'xyz'.index(o['fit'][0]); used = np.unique(T); wall = o.get('wall')
    a = math.radians(o.get('yaw', 0)); turn = np.array([[math.cos(a), math.sin(a), 0], [-math.sin(a), math.cos(a), 0], [0, 0, 1]]); V = V @ turn; CN = None if CN is None else CN @ turn
    if o.get('lie'):
        turn = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0.]]); V = V @ turn * (1, 1, o['lie'])
        if CN is not None: CN = CN @ turn / (1, 1, o['lie']); CN /= np.maximum(np.linalg.norm(CN, axis=2), 1e-9)[..., None]
    lo, hi = V[used].min(0), V[used].max(0); k = o['fit'][1] / (hi - lo)[ax]
    V = (V - [(lo[0] + hi[0]) / 2, hi[1] - o.get('sink', 0.) / k if wall else (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2 if wall else lo[2]]) * k
    N, ao = exposure(V, T); D = pixels(maps['D'], size)[..., :3]; D = to_lin(D) if maps['D'].colorspace_settings.name == 'sRGB' else D
    px = ((UV % 1.0001) * (size - 1)).round().astype(int); at = D[px[..., 1], px[..., 0]]; vc = np.zeros((len(V), 3)); cnt = np.zeros(len(V)); [(np.add.at(vc, T[:, k], at[:, k]), np.add.at(cnt, T[:, k], 1)) for k in range(3)]; vc /= np.maximum(cnt, 1)[:, None]
    lum = vc @ LUM; shade, beta, before, after = weather_fit(lum[used], (vc / np.maximum(vc.sum(1), 1e-4)[:, None])[used], N[used], ao[used]); full = np.zeros(len(V)); full[used] = shade; shade = full
    m, hit = raster(UV, np.dstack([shade[T], ao[T]]), size); clean = D / np.exp(np.clip(m[..., :1], -1.6, .25)); mean = clean[hit].mean(0); clean = clean * .22 / (mean @ LUM); y = clean @ LUM; clean = np.clip(clean, .012, .9)
    # Small relief from the colour's own detail; Tripo's normal map wins when there is one (glTF is OpenGL: turn green over).
    fine = np.log(np.maximum(y, .01)); fine = fine - blur(fine, 6 * size // 1024); gy, gx = np.gradient(fine); n = np.dstack([-gx * 1.1, gy * 1.1, np.ones_like(gx)])
    if maps['N']: q = pixels(maps['N'], size)[..., :3] * 2 - 1; q[..., 1] *= -1; n = np.dstack([q[..., 0] + n[..., 0] * .3, q[..., 1] + n[..., 1] * .3, np.maximum(q[..., 2], .2)])
    n /= np.linalg.norm(n, axis=2)[..., None]; rough = o['rough'] + np.clip(-fine * .35, -.16, .16); src = 'made'; metal = np.full_like(rough, 0. if o['metal'] == 'map' else o['metal'])
    if maps['R']:
        rm = pixels(maps['R'], size); r = rm[..., 1]
        if r[hit].std() > .02: rough = .5 * rough + .5 * np.clip(r + o['rough'] - r[hit].mean(), 0, 1); src = 'half Tripo'
        if o['metal'] == 'map': metal = np.clip((rm[..., 2] - .35) / .3, 0, 1)
    tex = 'T_HC_Tripo_' + name; save(tex + '_D', to_srgb(clean)); save(tex + '_N', n * .5 + .5); save(tex + '_M', np.dstack([np.clip(blur(m[..., 1], 1), 0, 1) ** .8, np.clip(rough, .1, 1), metal]))
    s = K.Part('SM_HA_' + name, 7); fn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); area = np.linalg.norm(fn, axis=1); fn /= np.maximum(area, 1e-12)[:, None]; hot = at.mean(1); lo, hi = V[used].min(0), V[used].max(0); H = hi[2] - lo[2]; C = V[T].mean(1); slot = np.full(len(T), 'Tripo', object); uv1 = np.zeros((len(T), 3, 2))
    if o.get('glow'):
        a, b, bright = o['glow']; g = (C[:, 2] > lo[2] + a * H) & (C[:, 2] < lo[2] + b * H) & (hot @ LUM > bright); g0, g1 = V[T[g]][..., 2].min(), V[T[g]][..., 2].max(); slot[g] = 'Glow'; uv1[g, :, 0] = .5; uv1[g, :, 1] = 1 - (V[T[g]][..., 2] - g0) / (g1 - g0)
    if o.get('ember'): r, z0, z1 = o['ember']; g = (np.hypot(C[:, 0], C[:, 1]) < r) & (C[:, 2] > z0) & (C[:, 2] < z1) & (fn[:, 2] > -.2); slot[g] = 'Ember'
    for i, t in enumerate(T):
        if area[i] > 1e-10: s.faces.append((V[t], CN[i] if CN is not None else np.where((N[t] @ fn[i])[:, None] > .62, N[t], fn[i]), UV[i], uv1[i], np.full(3, .5), slot[i], None))
    P = V[used]; long = int(np.argmax(np.ptp(P, axis=0))); e = np.linspace(P[:, long].min(), P[:, long].max(), o['hulls'] + 1); G = np.random.default_rng(2).normal(size=(13, 3)); G = np.vstack([G, -G, np.eye(3), -np.eye(3)])
    for p, q in zip(e, e[1:]): c = P[(P[:, long] >= p - 1e-6) & (P[:, long] <= q + 1e-6)]; len(c) > 3 and s.hull(c[np.unique((c @ G.T).argmax(0))])
    s.contact = not wall; s.bake(None, inside=(lambda x, y, z: True) if o.get('snow') == 0. else None); f = s.export(DONE); lit = {k: [round(float(v), 3) for v in (C[slot == t][:, 2].min(), C[slot == t][:, 2].max())] for k, t in (('glow_z', 'Glow'), ('ember_z', 'Ember')) if (slot == t).any()}
    f.update(leaks=0, source='Tripo', roll=o.get('src', name), raw_triangles=raw, nanite=True, rt=bool(o.get('rt')), fallback=.02, texture=tex, texture_size=size, albedo=o['albedo'], metal=1. if o['metal'] == 'map' else o['metal'], desat=o.get('desat', .2), snow=o.get('snow', .8), wet=o.get('wet', .3), bright=o.get('bright', 6.), **{k: o[k] for k in ('flame', 'light_z') if k in o}, delight=dict(occlusion=round(float(beta[0]), 3), up=round(float(beta[1]), 3), shadow_correlation_before=round(before, 3), after=round(after, 3)), roughness=src, normals='Tripo' if CN is not None else 'made', **lit); (DONE / (s.name + '.json')).write_text(json.dumps(f, indent=1))
    print('PREP', name, raw, '->', f['triangles'], 'tris', f['hulls'], 'hulls size', f['size'], 'delight', f['delight'], 'roughness', src, 'metal share %.2f' % metal[hit].mean(), lit, flush=True); return f, V, T, UV, clean


def selftest():
    """Export the kit's cart as a .glb with shadows painted into its colours; the cleaned colours must be closer to the true ones."""
    global RAW, DONE
    import tempfile, highland_props as Q
    tmp = Path(tempfile.mkdtemp(prefix='hc_prep_')); RAW = DONE = tmp; s = K.Part('Test', 5); Q.cart(s); s.bake(None); s.export(tmp)
    ob = bpy.data.objects['Test']; bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob; me = ob.data; slots = np.empty(len(me.polygons), int); me.polygons.foreach_get('material_index', slots)
    while len(me.uv_layers) > 1: me.uv_layers.remove(me.uv_layers[-1])
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(island_margin=.004); bpy.ops.object.mode_set(mode='OBJECT')
    V = np.array([v.co for v in me.vertices]); T = np.array([list(p.vertices) for p in me.polygons]); UV = np.empty(len(me.loops) * 2); me.uv_layers[0].data.foreach_get('uv', UV); UV = UV.reshape(-1, 3, 2); N, ao = exposure(V, T); col = np.array([[.16, .10, .06], [.09, .09, .095], [.5, .52, .55], [.2, .12, .05], [.13, .11, .1], [.3, .2, .1]])
    true, hit = raster(UV, np.repeat(col[slots % 6][:, None], 3, 1), SIZE); shade, _ = raster(UV, (np.maximum(ao, .12) ** .9 * np.exp(.35 * N[:, 2]))[T][..., None], SIZE); grain = np.random.default_rng(4).normal(1, .08, (SIZE, SIZE, 1)); im = bpy.data.images.new('baked', SIZE, SIZE); im.pixels.foreach_set(np.dstack([to_srgb(np.clip(true * shade * grain, 0, 1)), np.ones((SIZE, SIZE))]).astype('f').ravel()); im.pack()
    me.materials.clear(); mt = bpy.data.materials.new('m'); mt.use_nodes = True; tn = mt.node_tree.nodes.new('ShaderNodeTexImage'); tn.image = im; mt.node_tree.links.new(tn.outputs[0], next(n for n in mt.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color']); me.materials.append(mt); me.polygons.foreach_set('material_index', np.zeros(len(me.polygons), int))
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.ops.export_scene.gltf(filepath=str(tmp / 'Cart.glb'), use_selection=True); f, V2, T2, UV2, clean = process('Cart', tmp / 'Cart.glb', dict(PROPS['Cart'], yaw=0, metal=0., tris=14000))
    # Compare in texture space: the glb keeps the UVs, so both images line up.
    lev = lambda a: np.log(np.maximum(a @ LUM, .003)) - np.log(np.maximum(a @ LUM, .003))[hit].mean(); err = lambda a: float(np.sqrt(((lev(blur(a, 2)) - lev(blur(true, 2)))[hit] ** 2).mean())); e0, e1 = err(true * shade * grain), err(clean); print('SELFTEST error against the true colours: with baked shadows %.3f, cleaned %.3f' % (e0, e1), tmp); assert e1 < .6 * e0 and abs(f['size'][0] - PROPS['Cart']['fit'][1]) < .02 and f['hulls'] == 4 and abs(f['low'][2]) < .01; print('SELFTEST OK')


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    if args[:1] == ['selftest']: selftest()
    else:
        found = {p.stem: p for p in sorted(RAW.glob('*.glb'))}; pick = args[0].split(',') if args else [n for n, o in PROPS.items() if o.get('src', n) in found]; [process(n, found[PROPS[n].get('src', n)], PROPS[n]) for n in pick]
