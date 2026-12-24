"""Realism Step 3c: scanned rock on the wall beside the cliff walk (views 12 to 15), fitted offline.
blender -b --factory-startup --python cliff_walk.py -- <Saved/HighCitadel>
Reads Probe/survey.json (step3c.py, stage survey: the route and the collision wall), the script rock skins and the prepared
scans in Step3b/prep. Writes cliff_walk.json beside this file: mesh, position, axes and scale of every block (numbers only).
Each block is tried with many turns, leans and sizes, pushed towards the lane until its hulls are CLEAR metres from the
centre line, and the one that covers most of the wall in front of the old skin wins. Two rows: from the lane's edge up, and above it."""
import bpy, json, math, sys
from pathlib import Path
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
root = Path(sys.argv[sys.argv.index('--') + 1]).resolve(); here = Path(__file__).resolve().parent
CLEAR = 1.85            # the route check walks 1.5 m to either side of the centre line
rng = np.random.default_rng(12)
rows = [r for r in json.loads((root / 'Probe/survey.json').read_text())['rows'] if 230 < r['p'][1] < 396 and r['p'][0] < 30]
P = np.array([r['p'] for r in rows]); arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[:, :2], axis=0), axis=1))]
fine = np.arange(0, arc[-1], .4); C = np.stack([np.interp(fine, arc, P[:, i]) for i in range(3)], 1)
k = np.ones(9) / 9; T = np.gradient(C[:, :2], axis=0); T = np.stack([np.convolve(np.pad(T[:, i], 4, 'edge'), k, 'valid') for i in range(2)], 1); T /= np.linalg.norm(T, axis=1)[:, None]
NW = np.stack([-T[:, 1], T[:, 0]], 1)                                                  # towards the wall (left of the walk, uphill)


def load(path, box=None):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=str(path), axis_forward='-Y', axis_up='Z'); V, F, hulls = [], [], []; n = 0
    for o in bpy.context.scene.objects:
        if o.type != 'MESH': continue
        me = o.data; me.calc_loop_triangles(); c = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', c); M = np.array(o.matrix_world); c = c.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        if o.name.startswith('UCX'): hulls.append(c); continue
        t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', t); t = t.reshape(-1, 3)
        if box is not None: q = c[t]; t = t[(q[..., 1].max(1) > 225) & (q[..., 1].min(1) < 402) & (q[..., 0].min(1) < 40) & (q[..., 0].max(1) > -30)]
        V.append(c); F.append(t + n); n += len(c)
    V, F = np.concatenate(V), np.concatenate(F); return V, F, (np.concatenate(hulls) if hulls else V)


def tree(V, F): i, q = np.unique(F, return_inverse=True); return BVHTree.FromPolygons(V[i].tolist(), q.reshape(-1, 3).tolist())


skins = [tree(*load(root / (n + '.fbx'), True)[:2]) for n in ('SM_TP_Rock_GorgeW', 'SM_VX_PassRock')]
HS = np.array([.4, .9, 1.4, 2., 2.6, 3.2, 3.9, 4.6, 5.4, 6.2, 7.])
soft = np.array([[(h and math.hypot(h[1] - r['p'][0], h[2] - r['p'][1])) or 16. for h in r['L']] for r in rows])        # the landscape behind the skins
wall = np.empty((len(C), len(HS)))
for i in range(len(C)):
    j = int(np.argmin(np.abs(arc - fine[i])))
    for q, h in enumerate(HS):
        d = [t.ray_cast(Vector((C[i, 0], C[i, 1], C[i, 2] + h)), Vector((NW[i, 0], NW[i, 1], 0)), 16)[3] for t in skins]; wall[i, q] = min([x for x in d if x] + [float(np.interp(h, (.6, 1.6, 3., 5., 8., 12.), soft[j]))])
SCANS = {}
for name in ('SM_HC_Cliff_Quarry', 'SM_HC_Cliff_Basalt'):
    V, F, H = load(root / 'Step3b/prep' / (name + '.fbx')); SCANS[name] = (tree(V, F), np.concatenate([V[::max(1, len(V) // 2500)], H]), np.ptp(V, 0)); print('SCAN', name, len(V), len(H), np.ptp(V, 0).round(2), 'front depth', V[:, 1].min().round(2), flush=True)


def matrix(phi, lean, roll, s): return Matrix.Rotation(phi, 3, 'Z') @ Matrix.Rotation(lean, 3, 'X') @ Matrix.Rotation(roll, 3, 'Y') @ Matrix.Diagonal((s, s, s))


def near(p):
    """Distance from the centre line and height above it, for points n x 3."""
    d = np.hypot(p[:, None, 0] - C[None, :, 0], p[:, None, 1] - C[None, :, 1]); i = d.argmin(1); side = ((p[:, :2] - C[i, :2]) * NW[i]).sum(1)
    return np.where(side > 0, d[np.arange(len(p)), i], -d[np.arange(len(p)), i]), p[:, 2] - C[i, 2]


def fit(at, row, name, tries, taken):
    t, pts, size = SCANS[name]; i = int(np.argmin(np.abs(fine - at))); best = None
    n = NW[i]; face = math.atan2(-n[0], n[1])                                          # turns the scan's front (-y) to the lane
    # The first 60 m are seen end-on from the stairs of painting 12: turned towards them, so the scan's cut end is buried in the wall.
    for _ in range(tries):
        s = rng.uniform(*((.5, .74) if 'Quarry' in name else (.95, 1.4))) * (1.12 if row else 1.); phi = face + math.radians(rng.uniform(-30, -15) if at < 62 else rng.uniform(-11, 11)); lean = -math.radians(rng.uniform(2, 20) if row else rng.uniform(-2, 11)); roll = math.radians(rng.uniform(-7, 7))
        M = matrix(phi, lean, roll, s); R = np.array(M); q = pts @ R.T; low = q[:, 2].min(); foot = C[i, 2] + (rng.uniform(2.3, 3.1) if row else rng.uniform(-.7, -.3)) - low; back = 3.; o = None
        for _ in range(7):                                                             # push it in until the hulls reach the limit
            o = np.array([C[i, 0] + n[0] * back, C[i, 1] + n[1] * back, foot]); d, h = near(q + o); low_ = (h > .05) & (h < 2.5); gap = min(d[low_].min() - CLEAR if low_.any() else 9., (d[h >= 2.5].min() - (2.05 if row else 1.7)) if (h >= 2.5).any() else 9.)
            if abs(gap) < .02: break
            back -= gap
        if gap < -.03: continue
        inv = np.linalg.inv(R); half = size[0] * s / 2; js = np.nonzero(np.abs(fine - at) < half)[0][::2]; score = 0; cells = []
        for j in js:
            for c, hh in enumerate(HS):
                a = (np.array([C[j, 0], C[j, 1], C[j, 2] + hh]) - o); hit = t.ray_cast(Vector(inv @ a), Vector(inv @ np.array([NW[j, 0], NW[j, 1], 0.])).normalized(), 40.)
                if not hit[0]: continue
                w = np.linalg.norm(R @ np.array(hit[0]) - a); front = wall[j, c] - w
                if front > .04 and (j // 2, c) not in taken: score += 1. - .35 * max(front - 1., 0.); cells.append((j // 2, c))
        if best is None or score > best[0]: best = (score, name, o, R / s, s, cells, gap)
    return best


out, taken = [], set()
for row, step in ((0, 4.6), (1, 5.4)):
    at = 6. if row == 0 else 24.
    while at < fine[-1] - 2:
        # Basalt only on the upper half: seen edge-on from the stairs of painting 12 its slabs look like gravestones.
        a, b = (fit(at, row, n, 26, taken) for n in ('SM_HC_Cliff_Quarry', 'SM_HC_Cliff_Basalt' if at > 105 else 'SM_HC_Cliff_Quarry')); pick = max([x for x in (a, b) if x], key=lambda x: x[0], default=None)
        if pick and pick[0] > 9:
            _, name, o, R, s, cells, gap = pick; taken.update(cells); F_ = np.diag([1, -1, 1]); out.append(dict(mesh=name, row=row, at=round(at, 1), p=[round(float(x), 3) for x in o], x=[round(float(v), 4) for v in F_ @ R[:, 0]], z=[round(float(v), 4) for v in F_ @ R[:, 2]], scale=round(float(s), 3)))
            print('BLOCK', row, round(at, 1), name[12:], 'covers', round(pick[0], 1), 'scale', round(s, 2), 'y', round(float(o[1]), 1), flush=True)
        at += step * rng.uniform(.9, 1.1)
seen = (fine > 6) & (fine < fine[-1] - 3); print('COVER', len(out), 'blocks, share of the wall up to 7 m:', round(len(taken) / (len(range(0, len(C), 2)) * len(HS)), 2), flush=True)
(here / 'cliff_walk.json').write_text(json.dumps(out, indent=0))
