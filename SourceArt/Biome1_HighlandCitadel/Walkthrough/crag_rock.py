"""Realism Step 4b: turns the script crags of the town, gorge and chasm (SM_VX_PassRock, ChasmWall, CragPines, CitadelRock)
and the cliffs of the river gorge (SM_RG_Cliffs, views 04 to 06) into one closed rock each.
  blender -b --factory-startup --python crag_rock.py -- <Saved/HighCitadel> [fresh] [PassRock ChasmWall ...]
They were built from thousands of overlapping closed blocks: 88% of their surface lay inside other blocks. Nanite drew all of it (the red bars of the
overdraw view in 07 to 11) and every block kept its flat sides. This script takes the exact union (the visible surface stays where it was, so the
trees keep their footing), leaves out most of the loose scree on the snow slope of view 15, and near the route splits the faces finely and carves
beds, joints and chips into the steep ones, only ever inwards (the route keeps its clearance; tops move at most 5 cm).
Vertex colour, read by crag.hlsl: R snow, G wet, B moss, A how open the spot is (0 in a crack).
Run it after town_meshes.py and cone_firs.py (then with fresh); the sources are kept in Step4b/Crags_before. arch.py, stage rock, imports the result."""
import bpy, bmesh, json, shutil, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
args = sys.argv[sys.argv.index('--') + 1:]; root = Path(args[0]).resolve(); fresh = 'fresh' in args; NAMES = [a for a in args[1:] if a != 'fresh'] or ['PassRock', 'ChasmWall', 'CragPines', 'CitadelRock', 'RG_Cliffs']
keep = root / 'Step4b/Crags_before'; keep.mkdir(parents=True, exist_ok=True)
ROUTE = np.array([p[:3] for p in json.loads((root / 'site.json').read_text())['road']], float); road = ROUTE
# Longest edge allowed (m) by distance from the route; three times that on sides that face away from it.
NEAR, EDGE = [0, 8, 18, 32, 60, 100, 160], [.3, .3, .5, .95, 2., 5., 10.]
CUT = {'CragPines': (281., 306.)}                                        # y from, to: here a crag stood right across the gorge walk, at metre 1,488 to 1,503
HF = np.fromfile(root / 'HighCitadel.r16', '<u2').reshape(2017, 2017)
S = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


def ground(x, y): c = np.clip((x + 1000) * 1.008, 0, 2015.99); r = np.clip((1000 - y) * 1.008, 0, 2015.99); i, j = r.astype(int), c.astype(int); f, g = r - i, c - j; return ((HF[i, j] * (1 - g) + HF[i, j + 1] * g) * (1 - f) + (HF[i + 1, j] * (1 - g) + HF[i + 1, j + 1] * g) * f) * 1100 / 65536


def buried(V): return np.min([ground(V[:, 0] + a, V[:, 1] + b) for a in (-1.2, 0, 1.2) for b in (-1.2, 0, 1.2)], 0) - V[:, 2] > .5


def from_route(P, near=False):
    out = np.full(len(P), 1e9, np.float32); where = np.zeros((len(P), 3), np.float32)
    for k in range(0, len(P), 200000):
        q = P[k:k + 200000]; best = np.full(len(q), 1e9); spot = np.zeros((len(q), 3))
        for a, b in zip(road, road[1:]):
            d = b - a; t = np.clip(((q - a) @ d) / max(d @ d, 1e-9), 0, 1); r = q - a - t[:, None] * d; e = np.einsum('ij,ij->i', r, r); n = e < best; best = np.where(n, e, best)
            if near: spot[n] = (a + t[:, None] * d)[n]
        out[k:k + 200000] = np.sqrt(best); where[k:k + 200000] = spot
    return (out, where) if near else out


G = np.random.default_rng(7).normal(size=(4096, 3)); G /= np.linalg.norm(G, axis=1)[:, None]; U = np.random.default_rng(8).uniform(size=(4096, 4))
H = lambda i, j, k, s=0: (i * 73856093 ^ j * 19349663 ^ k * 83492791 ^ s * 2654435761) >> 3 & 4095


def noise(P, seed=0):
    """Gradient noise, about -0.7 to 0.7."""
    i = np.floor(P).astype(np.int64); f = (P - i).astype(np.float32); w = f * f * f * (f * (f * 6 - 15) + 10); out = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1): g = G[H(i[:, 0] + a, i[:, 1] + b, i[:, 2] + c, seed)]; out = out + ((f - (a, b, c)) * g).sum(1) * (w[:, 0] if a else 1 - w[:, 0]) * (w[:, 1] if b else 1 - w[:, 1]) * (w[:, 2] if c else 1 - w[:, 2])
    return out * 1.6


def fbm(P, n=3, seed=0): return sum(noise(P * 2.03 ** k, seed + k) * .5 ** k for k in range(n)) / sum(.5 ** k for k in range(n))


def cells(P, seed=0):
    """Distance to the border of the 2D cell (about 0 at a joint) and a random number of the cell; P: (x, y, layer)."""
    i = np.floor(P[:, :2]).astype(np.int64); L = P[:, 2].astype(np.int64); d1 = np.full(len(P), 9.); d2 = d1.copy(); own = np.zeros(len(P))
    for a in (-1, 0, 1):
        for b in (-1, 0, 1): h = H(i[:, 0] + a, i[:, 1] + b, L, seed); q = np.stack([i[:, 0] + a + U[h, 0], i[:, 1] + b + U[h, 1]], 1); d = np.hypot(*(P[:, :2] - q).T); n = d < d1; d2 = np.where(n, d1, np.minimum(d2, d)); own = np.where(n, U[h, 2], own); d1 = np.where(n, d, d1)
    return d2 - d1, own


def beside(V):
    """Level distance to the route and the height of the route there, for the flight that runs at about this height."""
    best = np.full(len(V), 1e9); D = best.copy(); Z = np.zeros(len(V))
    for a, b in zip(road, road[1:]):
        d = (b - a)[:2]; t = np.clip(((V[:, :2] - a[:2]) @ d) / max(d @ d, 1e-9), 0, 1); z = a[2] + t * (b[2] - a[2]); e = np.hypot(*(V[:, :2] - a[:2] - t[:, None] * d).T); m = e + .35 * np.abs(V[:, 2] - z); n = m < best; best = np.where(n, m, best); D = np.where(n, e, D); Z = np.where(n, z, Z)
    return D, Z


def way_half(y): return np.interp(y, [277, 302, 320, 353, 374, 391, 402, 415, 432, 442], [3., 2.08, 1.98, 1.91, 1.93, 2.21, 2.51, 2.18, 2.88, 2.8])   # the inner half of the gorge walk (chasm_pass.py)


def clear(V):
    """Nothing of the rock may stand on the way or stick through its masonry; beside the climb it stays low (painting 15)."""
    k = np.nonzero((V[:, 1] > 270) & (from_route(V) < 9))[0]; D, Z = beside(V[k]); y = V[k, 1]; climb = (V[k, 0] > 104) & (y > 449); half = np.where(climb, 3.1, way_half(y) + .15)
    low = Z - .4; up = V[k, 2] - low; t = S(0, 1, (D - half) / np.where(climb, 3.4, .12)); t = np.maximum(t, S(2.6, 4.6, up) * climb); z = np.where(up > 0, low + up * t, V[k, 2]); V[k, 2] = np.where((up < 7.), z, V[k, 2]); return V


def cutting(y0, y1):
    """The room of the gorge walk between y0 and y1 as a closed body, to be taken out of a crag that stands across it: open to the sky and to the gorge, the wall on the left leans back in rough steps."""
    way = ROUTE[(ROUTE[:, 1] > 270) & (ROUTE[:, 1] < 330)]; Y = np.arange(y0, y1 + .1, .7); up = np.concatenate([[-.6], np.arange(.3, 16., .7), np.arange(17., 70., 4.)]); y, h = np.meshgrid(Y, up, indexing='ij'); x = np.interp(y, way[:, 1], way[:, 0]); z = np.interp(y, way[:, 1], way[:, 2]) + h
    rough = noise(np.stack([y / 3.3, z / 4.6, y * 0], -1).reshape(-1, 3), 61) * .9 + noise(np.stack([y / 1.4, z / 1.1, y * 0], -1).reshape(-1, 3), 62) * .35; left = x - 1.13 * (way_half(y) + .3 + .17 * np.maximum(h, 0) + np.maximum(rough.reshape(y.shape) + .4, 0))
    n, m = y.shape; V = np.concatenate([np.stack([a, y, z], -1).reshape(-1, 3) for a in (left, x + 16.)]); k = np.arange(n * m).reshape(n, m); o = n * m; F = []
    for i in range(n - 1):
        for j in range(m - 1): q = [k[i, j], k[i, j + 1], k[i + 1, j + 1], k[i + 1, j]]; F += [q, [v + o for v in q[::-1]]]
    rim = [(k[i, 0], k[i + 1, 0]) for i in range(n - 1)] + [(k[-1, j], k[-1, j + 1]) for j in range(m - 1)] + [(k[i, -1], k[i - 1, -1]) for i in range(n - 1, 0, -1)] + [(k[0, j], k[0, j - 1]) for j in range(m - 1, 0, -1)]
    me = bpy.data.meshes.new('Cut'); me.from_pydata(V.tolist(), [], [[int(v) for v in q] for q in F + [(b, a, a + o, b + o) for a, b in rim]]); b = bmesh.new(); b.from_mesh(me); bmesh.ops.triangulate(b, faces=b.faces); bmesh.ops.recalc_face_normals(b, faces=b.faces); assert all(e.is_manifold for e in b.edges); b.to_mesh(me); b.free()
    return me


def islands(n, E):
    """The connected part each vertex belongs to."""
    L = np.arange(n)
    while True:
        a, b = L[E[:, 0]], L[E[:, 1]]; m = np.minimum(a, b); new = L.copy(); np.minimum.at(new, a, m); np.minimum.at(new, b, m); new = new[new]; new = new[new]
        if (new == L).all(): return L
        L = new


def edges(F): e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); u, inv = np.unique(e[:, 0].astype(np.int64) << 32 | e[:, 1], return_inverse=True); return np.stack([u >> 32, u & 0xffffffff], 1).astype(np.int64), inv.reshape(3, -1).T


def refine(V, F, A, rounds=9):
    """Splits every edge that is too long for its distance from the route; the longest edge of a triangle goes first, so slivers do not breed."""
    for r in range(rounds):
        E, I = edges(F); d = V[E[:, 1]] - V[E[:, 0]]; L = np.sqrt((d * d).sum(1)); mark = L > EDGE[0] * 1.35; seen = np.zeros(len(E), bool)
        if r == 0: c = V[F].mean(1); D, at = from_route(c, True); n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); face = (n * (at + (0, 0, 1.7) - c)).sum(1) > -.15 * np.linalg.norm(n, axis=1) * D
        seen[I[face].ravel()] = True; k = np.nonzero(mark)[0]; mark[k] = L[k] > np.interp(from_route((V[E[k, 0]] + V[E[k, 1]]) / 2), NEAR, EDGE) * 1.35 * np.where(seen[k], 1, 3)
        for _ in range(6):
            m = mark[I]; long_ = I[np.arange(len(I)), L[I].argmax(1)]; need = m.any(1) & ~mark[long_]
            if not need.any(): break
            mark[long_[need]] = True
        if not mark.any(): break
        new = np.full(len(E), -1); new[mark] = len(V) + np.arange(mark.sum()); V = np.concatenate([V, (V[E[mark, 0]] + V[E[mark, 1]]) / 2]); A = np.concatenate([A, A[E[mark, 0]]]); m = mark[I]; n = m.sum(1); M = new[I]; out = [F[n == 0]]; W_ = [face[n == 0]]; put = lambda T, k: (out.append(T), W_.append(face[k]))
        k = n == 3; a, b, c = F[k].T; x, y, z = M[k].T; [put(np.stack(t, 1), k) for t in ((a, x, z), (x, b, y), (z, y, c), (x, y, z))]
        for s in range(3):                                               # one or two marked edges: turn the triangle so that the pattern is the same
            R = [(s + j) % 3 for j in range(3)]; f, q, g = F[:, R], M[:, R], m[:, R]
            k = (n == 1) & g[:, 0]; a, b, c = f[k].T; x = q[k, 0]; [put(np.stack(t, 1), k) for t in ((a, x, c), (x, b, c))]
            k = (n == 2) & g[:, 0] & g[:, 1]; a, b, c = f[k].T; x, y = q[k, 0], q[k, 1]; put(np.stack((x, b, y), 1), k); w = ((V[x] - V[c]) ** 2).sum(1) < ((V[a] - V[y]) ** 2).sum(1); k = np.nonzero(k)[0]
            [put(np.stack(t, 1)[w], k[w]) for t in ((a, x, c), (x, y, c))]; [put(np.stack(t, 1)[~w], k[~w]) for t in ((a, x, y), (a, y, c))]
        F = np.concatenate(out); face = np.concatenate(W_)
    return V, F, A


def normals(V, F, soft=0):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); N = np.zeros_like(V)
    for k in range(3): np.add.at(N, F[:, k], n)
    for _ in range(soft): q = N[F].sum(1); q = q / 6; W = np.zeros_like(N); [np.add.at(W, F[:, k], q) for k in range(3)]; N = N * .3 + W
    return N / np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]


def carve(V, F, d):
    """How far each vertex moves into the rock (m), and how open it stays (0 to 1). Beds dip a little to the north-east; each bed is broken into blocks."""
    N = normals(V, F, 2); bed = np.array((.17, .24, .955)); u, v = np.array((.83, -.55, -.01)), np.array((.52, .80, -.29)); g = np.random.default_rng(5); edge = np.cumsum(g.choice((.38, .55, .8, 1.15, 1.7, 2.5), 900, p=(.2, .24, .22, .18, .11, .05))) - 20.
    s = V @ bed + 1.7 * noise(V / 17., 1) + .32 * noise(V / 3.7, 2); i = np.searchsorted(edge, s); i = np.clip(i, 1, len(edge) - 1); lo, hi = edge[i - 1], edge[i]; t = np.minimum(s - lo, hi - s); size = np.clip((hi - lo) * 1.9, 1., 3.6)
    P = np.stack([(V @ u + .5 * noise(V / 2.6, 3)) / size + i * 7.3, (V @ v + .5 * noise(V / 2.6, 4)) / size + i * 3.1, i], 1); q, own = cells(P, 11); q = q * size
    side = S(.2, .62, 1 - np.abs(N @ bed) ** 2); massive = S(-.12, .3, noise(V / 23., 6))                # some faces are massive, others broken small
    out = side * ((.34 * own + .2 * U[i & 4095, 3]) * (1 - .55 * massive) + .17 * (1 - S(0, .11, t)) * (1 - .5 * massive) + .2 * (1 - S(0, .15, q)) + .1 * (fbm(V / 1.5, 3, 20) + .45)) + .05 * np.clip(noise(V / .8, 30) + .4, 0, 1) * (1 - side)
    fade = 1 - S(45., 95., d); crack = np.maximum(1 - S(0, .16, t), 1 - S(0, .2, q)) * side
    return N, np.maximum(out, 0) * fade, 1 - .8 * crack * fade - .25 * np.clip(-fbm(V / 2.2, 2, 40), 0, .5) * fade


for name in NAMES:
    t0 = time.time(); gate = name.startswith('RG_'); SM = 'SM_' + (name if gate else 'VX_' + name); src = keep / (SM + '.fbx'); road = ROUTE[(ROUTE[:, 1] > -430) & (ROUTE[:, 1] < 60)] if gate else ROUTE[ROUTE[:, 1] > -60]
    if fresh or not src.exists(): shutil.copy2(root / src.name, src)
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=str(src), axis_forward='-Y', axis_up='Z', colors_type='LINEAR'); o = next(o for o in bpy.context.scene.objects if o.type == 'MESH'); me = o.data; me.transform(o.matrix_world); o.matrix_world.identity()
    slot = next(i for i, m in enumerate(me.materials) if m.name.split('.')[0] == ('Rock' if gate else 'Crag')); rest = o.copy(); rest.data = me.copy(); bpy.context.scene.collection.objects.link(rest)
    for ob, crag in ((rest, False), (o, True)):
        b = bmesh.new(); b.from_mesh(ob.data); bmesh.ops.delete(b, geom=[f for f in b.faces if (f.material_index == slot) != crag or name == 'CitadelRock' and not crag], context='FACES')      # the old posts, chains and railing by the path: citadel_high.py has its own
        if crag and name == 'CitadelRock':                               # the rock under the new cathedral and the terraces
            import citadel_rock
            for V_, F_ in citadel_rock.bodies(fbm, ground):
                v_ = [b.verts.new(q) for q in V_]
                for f_ in F_: b.faces.new([v_[k] for k in f_]).material_index = slot
        if crag:
            bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-5); bmesh.ops.triangulate(b, faces=[f for f in bmesh.ops.holes_fill(b, edges=[e for e in b.edges if len(e.link_faces) == 1], sides=0)['faces'] if len(f.verts) > 3]); bmesh.ops.recalc_face_normals(b, faces=b.faces)
            bad = {v for e in b.edges if len(e.link_faces) != 2 for v in e.verts}; stack = list(bad)
            while stack:                                                 # a part that will not close would spoil the union
                for e in stack.pop().link_edges:
                    for w in e.verts:
                        if w not in bad: bad.add(w); stack.append(w)
            print('ROCK', name, 'faces', len(b.faces), 'of parts that stay open', len({f for v in bad for f in v.link_faces})); bmesh.ops.delete(b, geom=list(bad), context='VERTS')
        else:                                                            # the old snow bank beside the climb: the new stairs (chasm_pass.py) have their own snow
            f = [f for f in b.faces if me.materials[f.material_index].name.split('.')[0] == 'Track']; c = np.array([f_.calc_center_median() for f_ in f], float).reshape(-1, 3)
            if len(f): D_ = beside(c)[0]; gone_ = (c[:, 0] > 104) & (c[:, 1] > 449) & (D_ < 7); bmesh.ops.delete(b, geom=[x for x, k_ in zip(f, gone_) if k_], context='FACES'); print('ROCK', name, 'old snow bank left out', int(gone_.sum()), 'of', len(f))
        b.to_mesh(ob.data); b.free()
    area0 = sum(p.area for p in me.polygons)
    ng = bpy.data.node_groups.new('U', 'GeometryNodeTree'); [ng.interface.new_socket('Geometry', in_out=w, socket_type='NodeSocketGeometry') for w in ('INPUT', 'OUTPUT')]; N_ = ng.nodes; i, out, sp, isn, bo = (N_.new(k) for k in ('NodeGroupInput', 'NodeGroupOutput', 'GeometryNodeSplitToInstances', 'GeometryNodeInputMeshIsland', 'GeometryNodeMeshBoolean'))
    bo.operation = 'UNION'; bo.solver = 'MANIFOLD'; sp.domain = 'FACE'; L_ = ng.links; L_.new(i.outputs[0], sp.inputs[0]); L_.new(isn.outputs[0], sp.inputs['Group ID']); L_.new(sp.outputs[0], [s for s in bo.inputs if s.name in ('Mesh 2', 'Mesh') and s.type == 'GEOMETRY' and s.enabled][-1]); L_.new(bo.outputs[0], out.inputs[0])
    md = o.modifiers.new('U', 'NODES'); md.node_group = ng; dg = bpy.context.evaluated_depsgraph_get(); r = bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg); o.modifiers.clear()
    if name in CUT:
        tool = bpy.data.objects.new('Cut', cutting(*CUT[name])); bpy.context.scene.collection.objects.link(tool); o.data = r; md = o.modifiers.new('C', 'BOOLEAN'); md.operation, md.solver, md.object = 'DIFFERENCE', 'MANIFOLD', tool; dg = bpy.context.evaluated_depsgraph_get(); r = bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg); o.modifiers.clear(); o.data = me; bpy.data.objects.remove(tool)
    b = bmesh.new(); b.from_mesh(r); bmesh.ops.remove_doubles(b, verts=b.verts, dist=.004); bmesh.ops.dissolve_degenerate(b, edges=b.edges, dist=.01); bmesh.ops.dissolve_limit(b, angle_limit=.012, verts=b.verts, edges=b.edges); bmesh.ops.triangulate(b, faces=b.faces); b.verts.index_update()
    V = np.array([v.co for v in b.verts], float); F = np.array([[v.index for v in f.verts] for f in b.faces]); b.free(); print('ROCK', name, 'union: area', round(area0), '->', round(float(np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1).sum() / 2)), 'faces', len(F), '%.0f s' % (time.time() - t0), flush=True)
    # Loose stones on the snow slope of view 15: the painting has a few large ones.
    I = islands(len(V), edges(F)[0]); lo = np.full((len(V), 3), 1e9); hi = -lo; [np.minimum.at(lo[:, k], I, V[:, k]) or np.maximum.at(hi[:, k], I, V[:, k]) for k in range(3)]; root_ = np.unique(I); size = (hi - lo)[root_].max(1); mid = ((hi + lo) / 2)[root_]; dice = np.random.default_rng(3).uniform(size=len(root_))
    slope = (mid[:, 0] > 104) & (mid[:, 1] > 452) & (mid[:, 1] < 600); gone = slope & (size < 9) & (dice < np.where(size < 1.3, .55, .9)); print('ROCK', name, 'parts', len(root_), 'on the slope of 15', int(slope.sum()), 'sizes', np.round(np.percentile(size[slope], (10, 50, 90)), 1) if slope.any() else '', 'left out', int(gone.sum()))
    F = F[~np.isin(I[F[:, 0]], root_[gone])]; n0 = len(F); F = F[~buried(V)[F].all(1)]; print('ROCK', name, 'faces under the ground left out', n0 - len(F)); wide = np.zeros(len(V)); wide[root_] = size; V, F, wide = refine(V, F, wide[I]); used = np.unique(F); at = np.zeros(len(V), int); at[used] = np.arange(len(used)); V, F, wide = V[used], at[F], wide[used]; d = from_route(V); print('ROCK', name, 'split', len(F), 'faces', '%.0f s' % (time.time() - t0), flush=True)
    N, inset, open_ = carve(V, F, d); whole = S(1.3, 5., wide); inset *= whole; open_ = 1 - (1 - open_) * whole; V = clear(V - N * inset[:, None]); n = normals(V, F, 1); y = V[:, 1]
    # The colours, as town_meshes.py: a dusting on the ledges, thinnest in the spray of the gorge.
    amount = np.interp(y, [0, 150, 250, 290, 330, 430, 460, 560], [.72, .8, .88, .55, .42, .48, .95, 1.]) if not gate else .36 + .52 * S(-300, -175, y); n1, n2, n4 = noise(V / 2.3, 21) * 1.4, noise(V / .6, 22) * 1.4, noise(V / 8., 24) * 1.4
    snow = np.clip(np.clip((n[:, 2] - .5 + .2 * n1 + .1 * n2) / .3, 0, 1) * np.clip(1.3 * amount - .2, 0, 1) * np.clip(.45 + .8 * n1 + .5 * n2, 0, 1), 0, 1); gorge = np.clip((y - 280) / 20, 0, 1) * np.clip((455 - y) / 20, 0, 1) if not gate else .45 * S(-190, -150, y); streak = noise(np.stack([V[:, 0] / 1.3, y / 1.3, V[:, 2] / 14.], 1), 50)
    wet = np.clip(.12 + .3 * noise(V / 3.1, 23) + .5 * gorge + .5 * np.clip(streak, 0, 1) * (1 - np.abs(n[:, 2])), 0, 1) * (1 - snow); moss = np.clip((.15 + .7 * n4) * (y < 455) * S(.05, .4, n[:, 2]), 0, 1) * (1 - snow); col = np.stack([snow, wet, moss, np.clip(open_, 0, 1)], 1).astype('f')
    m = bpy.data.meshes.new('Crag'); m.vertices.add(len(V)); m.vertices.foreach_set('co', V.astype('f').ravel()); m.loops.add(len(F) * 3); m.loops.foreach_set('vertex_index', F.astype('i').ravel()); m.polygons.add(len(F)); m.polygons.foreach_set('loop_start', np.arange(0, len(F) * 3, 3, 'i')); m.update(calc_edges=True); m.materials.append(o.data.materials[slot])
    m.uv_layers.new(name='Surface').data.foreach_set('uv', (V[F.ravel()][:, :2] / 8).astype('f').ravel()); m.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER').data.foreach_set('color', col[F.ravel()].ravel()); m.polygons.foreach_set('use_smooth', np.ones(len(F), bool)); m.set_sharp_from_angle(angle=.75); o.data = m; o.name = 'Crag'
    join = [x for x in (o, rest) if len(x.data.polygons)]; bpy.ops.object.select_all(action='DESELECT'); [x.select_set(True) for x in join]; bpy.context.view_layer.objects.active = join[0]
    if len(join) > 1: bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active; ob.name = ob.data.name = SM; [bpy.data.objects.remove(x) for x in list(bpy.data.objects) if x != ob]
    assert bpy.ops.export_scene.fbx(filepath=str(root / src.name), object_types={'MESH'}, axis_forward='-Y', axis_up='Z', use_triangles=True, bake_anim=False, mesh_smooth_type='OFF', use_tspace=False, apply_scale_options='FBX_SCALE_UNITS', colors_type='LINEAR') == {'FINISHED'}
    print('ROCK DONE', name, len(ob.data.polygons), 'faces', [m.name for m in ob.data.materials], 'inset mean %.2f max %.2f' % (inset[d < 30].mean() if (d < 30).any() else 0, inset.max()), '%.0f s' % (time.time() - t0), flush=True)
