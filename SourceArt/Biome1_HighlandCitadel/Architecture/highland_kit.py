"""Highland building kit (Specs/STEP4_ARCHITECTURE.md): dark rubble ground storeys, jettied oak frames, steep slate gables.

Runs inside Blender; lower_village.py builds the pilot with it. Units are metres, x right, y away, z up.
Part collects faces with their own corner data (position, normal, UV0, UV1, colour), then bake() and export() finish the mesh.

Bevels (realism rule 13): solid() chamfers every edge of any closed solid. Each big face keeps its flat normal and the chamfer
blends between its two faces, which is what Blender's Weighted Normal modifier gives, without running modifiers.
UV0: trim strips from trims.json (512 px per metre), tiling surfaces in their own repeat, slates row by row.
UV1: 0 to 1 over each window pane, for the room behind the glass; on everything else U is the height above the ground in metres (9: none).
Vertex colour: R lying snow (sky seen from above, none on edges under 2 cm), G damp and splash, B occlusion (0 open, 1 closed), A tone (0.5 neutral, chamfers lighter).
Glass has its own meaning: R lit, G seed, B frost.
"""
import json, math
from math import cos, sin, pi, radians, hypot
from pathlib import Path
import numpy as np
import bpy, bmesh
from mathutils.bvhtree import BVHTree
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
TRIM = json.loads((ROOT / 'SourceArt/Environment/Shared/Architecture/trims.json').read_text())
STRIP = {}
for _s, _m in (('stone', 'TrimStone'), ('timber', 'TrimTimber')):
    for _k, _v in TRIM[_s]['strips'].items(): STRIP[_k] = (_m, *_v)
TILE = dict(Rubble=1.75, Plaster=2.2, Planks=2.0, Snow=2.0, Drift=3.0, Wool=1.0, Vault=1.5, Cobble=2.4, Canvas=1.0, Ice=1.0, Brick=1.7, Dark=1.0, Ember=1.0, Glow=1.0, Flags=3.4, Cloth=.9, Hide=.8)
SLATES = [np.array(r) for r in TRIM['slates']]                              # the upright joints of every row of roof_slates_03
SLATE_ROW, SLATE_TOP, SLATE_ROWS, SLATE_TILE = .03459, .0665, 27, 6.0     # roof_slates_03: 27 even rows under its ridge row
COURSE = SLATE_ROW * SLATE_TILE                                          # 0.2075 m of slate shows per course
STONE_B, WOOD_B = .026, .013                                             # bevel widths (m)


def unit(v): v = np.asarray(v, float); return v / max(np.linalg.norm(v), 1e-12)


def value_noise(x, y, seed):
    """Smooth 2D noise 0..1 on arrays."""
    x = np.asarray(x, float); y = np.asarray(y, float); i = np.floor(x).astype(int); j = np.floor(y).astype(int); fx = x - i; fy = y - j
    def h(a, b):
        n = (a * 374761393 + b * 668265263 + seed * 1442695041) & 0x7fffffff; n = ((n ^ (n >> 13)) * 1274126177) & 0x7fffffff
        return ((n ^ (n >> 16)) & 0xffff) / 65535.
    fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy)
    return (h(i, j) * (1 - fx) + h(i + 1, j) * fx) * (1 - fy) + (h(i, j + 1) * (1 - fx) + h(i + 1, j + 1) * fx) * fy


def bend(pts, k=3):
    """The same path with k pieces per stretch, rounded through every point (Catmull-Rom)."""
    p = np.asarray(pts, float); q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); out = []
    for a, b, c, d in zip(q, q[1:], q[2:], q[3:]): out += [.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - 3 * c + d - a) * t ** 3) for t in np.arange(k) / k]
    return np.array(out + [p[-1]])


def fbm(x, y, seed): return .55 * value_noise(x, y, seed) + .3 * value_noise(x * 2.1, y * 2.1, seed + 1) + .15 * value_noise(x * 4.3, y * 4.3, seed + 2)


class Part:
    def __init__(s, name, seed=1):
        s.name = name; s.rng = np.random.default_rng(seed); s.faces = []; s.hulls = []; s.M = [np.eye(4)]; s.lights = []
        s.sf = 1.; s.slates = True; s.contact = True                     # snow share of the faces made now; separate slates; stands on the ground

    # ---------------------------------------------------------------- frames
    def at(s, x=0., y=0., z=0., yaw=0.):
        """with part.at(...): move and turn (yaw in degrees, counter-clockwise from above)."""
        c, n = cos(radians(yaw)), sin(radians(yaw)); T = np.array([[c, -n, 0, x], [n, c, 0, y], [0, 0, 1, z], [0, 0, 0, 1.]])
        class F:
            def __enter__(q): s.M.append(s.M[-1] @ T)
            def __exit__(q, *a): s.M.pop()
        return F()

    def world(s, P): P = np.asarray(P, float); return P @ s.M[-1][:3, :3].T + s.M[-1][:3, 3]

    def face(s, P, N, UV, mat, tone=.5, uv1=None, fixed=None):
        """One polygon, counter-clockwise from outside. N: one normal or one per corner."""
        P = s.world(P); N = np.asarray(N, float); N = np.broadcast_to(N, P.shape) @ s.M[-1][:3, :3].T
        UV = np.asarray(UV, float); uv1 = np.zeros((len(P), 2)) if uv1 is None else np.asarray(uv1, float); c = sum(np.cross(P[k] - P[0], P[k + 1] - P[0]) for k in range(1, len(P) - 1))
        if c @ N.sum(0) < 0: P, N, UV, uv1 = P[::-1], N[::-1], UV[::-1], uv1[::-1]           # the winding always follows the normal
        s.faces.append((P, N, UV, uv1, np.full(len(P), float(tone)), mat, fixed, s.sf))

    def hull(s, P): s.hulls.append(s.world(P))
    def hull_box(s, x0, x1, y0, y1, z0, z1): s.hull([(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)])

    # ---------------------------------------------------------------- UV mapping
    def mapping(s, pts, n, axis, look):
        """A function from points on a face to UV. look: a strip name, a list of strips to pick from, or a tiling material."""
        if isinstance(look, (list, tuple)): look = look[s.rng.integers(len(look))]
        n = unit(n); ax = np.asarray(axis, float); ax = ax - n * (ax @ n)
        if np.linalg.norm(ax) < .2:                                      # looking along the piece: its end
            ax = np.cross(n, (0, 0, 1) if abs(n[2]) < .9 else (1, 0, 0))
            if look in ('beam_a', 'beam_b', 'beam_peg', 'frame', 'barge', 'siding'): look = 'end'
        ax = unit(ax); up = np.cross(n, ax)
        if look in STRIP:
            mat, v0, v1, H = STRIP[look]; t = pts @ up; lo, hi = t.min(), t.max(); k = min(1., (H - .004) / max(hi - lo, 1e-6))
            slack = (H - .004) - (hi - lo) * k; off = s.rng.uniform(0, 1) * slack if look in ('beam_a', 'beam_b', 'dress_a', 'dress_b', 'iron', 'rust', 'end') else slack / 2
            u0 = s.rng.uniform(0, 4)
            def f(q): return np.stack([(q @ ax + u0) / 4., 1 - (v0 + ((hi - q @ up) * k + off + .002) / 4.)], -1)
            return mat, f
        tile = TILE[look]; w = s.M[-1]
        def f(q):                                                        # tiling surfaces keep their courses level across a whole building
            p = q @ w[:3, :3].T + w[:3, 3]; a = w[:3, :3] @ ax; b = w[:3, :3] @ up
            return np.stack([p @ a, p @ b], -1) / tile
        return look, f

    # ---------------------------------------------------------------- solids
    def solid(s, P, F, look, b=None, axis=(1, 0, 0), skip=(), tone=None, hull=False, spread=.13):
        P = np.asarray(P, float); b = (STONE_B if (look[0] if isinstance(look, (list, tuple)) else look) in TRIM['stone']['strips'] or look == 'Rubble' else WOOD_B) if b is None else b
        tone = s.rng.uniform(.5 - spread, .5 + spread) if tone is None else tone
        if hull: s.hull(P)
        c = P.mean(0)
        if sum(np.dot(P[f[0]] - c, np.cross(P[f[k]] - c, P[f[k + 1]] - c)) for f in F for k in range(1, len(f) - 1)) < 0: F = [tuple(reversed(f)) for f in F]
        edge = {}
        for i, f in enumerate(F):
            for k in range(len(f)): edge[f[k], f[(k + 1) % len(f)]] = i
        nrm = []; q = []; maps = []
        for i, f in enumerate(F):
            p = P[list(f)]; n = unit(sum(np.cross(p[k] - p[0], p[(k + 1) % len(f)] - p[0]) for k in range(1, len(f) - 1))); nrm.append(n)
            m = len(f); r = np.empty_like(p)
            def cut(k):                                                  # how far this face steps back from edge k
                g = edge.get((f[(k + 1) % m], f[k])); return 0. if g is None or g in skip else b
            for k in range(m):
                d0 = unit(p[k - 1] - p[k]); d1 = unit(p[(k + 1) % m] - p[k]); sn = max(np.linalg.norm(np.cross(d0, d1)), .25)
                r[k] = p[k] + d1 * cut(k - 1 if k else m - 1) / sn + d0 * cut(k) / sn
            q.append(r); maps.append(None if i in skip else s.mapping(p, n, axis, look))
        for i, f in enumerate(F):
            if i in skip: continue
            mat, uv = maps[i]; s.face(q[i], nrm[i], uv(q[i]), mat, tone)
        if b <= 0: return
        at = {(i, v): q[i][k] for i, f in enumerate(F) for k, v in enumerate(f)}
        light = min(1., tone + .2)
        for (a, c), i in edge.items():
            g = edge.get((c, a))
            if g is None or i in skip or g in skip or i > g: continue
            mat, uv = maps[i]; p = np.array([at[i, c], at[i, a], at[g, a], at[g, c]])
            s.face(p, np.array([nrm[i], nrm[i], nrm[g], nrm[g]]), uv(p), mat, light)
        for v in range(len(P)):
            fs = [i for i, f in enumerate(F) if v in f]
            if len(fs) < 3 or any(i in skip for i in fs): continue
            o = sum(nrm[i] for i in fs); o = unit(o); e = unit(np.cross(o, (1, 0, 0) if abs(o[0]) < .8 else (0, 1, 0))); g = np.cross(o, e); c = sum(at[i, v] for i in fs) / len(fs)
            fs.sort(key=lambda i: math.atan2((at[i, v] - c) @ g, (at[i, v] - c) @ e))
            mat, uv = maps[fs[0]]; p = np.array([at[i, v] for i in fs]); s.face(p, np.array([nrm[i] for i in fs]), uv(p), mat, light)

    SIDES = {'z-': 0, 'z+': 1, 'y-': 2, 'x+': 3, 'y+': 4, 'x-': 5}
    def box(s, x0, x1, y0, y1, z0, z1, look, axis=None, skip='', **k):
        """skip: faces nobody sees, e.g. 'y+ z-'."""
        P = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        if axis is None: axis = np.eye(3)[int(np.argmax((x1 - x0, y1 - y0, z1 - z0)))]
        s.solid(P, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], look, axis=axis, skip=[s.SIDES[t] for t in skip.split()], **k)

    def prism(s, profile, y0, y1, look, axis=(1, 0, 0), skip='', **k):
        """A convex outline in x, z (counter-clockwise seen from the front, -y) pushed from y0 to y1. skip: 'front', 'back'."""
        n = len(profile); P = [(x, y0, z) for x, z in profile] + [(x, y1, z) for x, z in profile]
        F = [tuple(range(n)), tuple(reversed(range(n, 2 * n)))] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)]
        s.solid(P, F, look, axis=axis, skip=[{'front': 0, 'back': 1}[t] for t in skip.split()], **k)

    def beam(s, a, c, w, y0, y1, look=('beam_a', 'beam_b'), skip='back', **k):
        """A straight timber from (x, z) a to c, w wide, between y0 and y1 (front first)."""
        a = np.asarray(a, float); c = np.asarray(c, float); d = unit(c - a); m = np.array([-d[1], d[0]]) * w / 2
        s.prism([a - m, c - m, c + m, a + m], y0, y1, look, axis=(d[0], 0, d[1]), skip=skip, **k)

    def curve(s, pts, w, y0, y1, look=('beam_a', 'beam_b'), skip='back', **k):
        """A bent timber (brace, arch rib) as short straight pieces that meet at their mitres."""
        p = np.asarray(pts, float); d = np.diff(p, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; m = np.vstack([d[:1], (d[:-1] + d[1:]), d[-1:]]); m /= np.linalg.norm(m, axis=1)[:, None]
        o = np.stack([-m[:, 1], m[:, 0]], 1) * w / 2; tone = s.rng.uniform(.4, .6)
        for i in range(len(d)): s.prism([p[i] - o[i], p[i + 1] - o[i + 1], p[i + 1] + o[i + 1], p[i] + o[i]], y0, y1, look, axis=(d[i][0], 0, d[i][1]), skip=skip, tone=tone, **k)

    def tube(s, p, q, r0, r1, look, n=8, caps=(True, True), tone=None, fixed=None):
        """A round bar or cone with smooth sides."""
        s.lathe([(0., r0), (np.linalg.norm(np.subtract(q, p)), r1)], look, n, p, np.subtract(q, p), caps, tone, fixed)

    def lathe(s, prof, look, n=12, base=(0, 0, 0), axis=(0, 0, 1), caps=(True, True), tone=None, fixed=None, sharp=.55):
        """A turned shape: prof = [(height along the axis, radius), ...]."""
        z = unit(axis); x = unit(np.cross(z, (0, 1, 0) if abs(z[1]) < .9 else (1, 0, 0))); y = np.cross(z, x); base = np.asarray(base, float); prof = np.asarray(prof, float)
        look = look[s.rng.integers(len(look))] if isinstance(look, (list, tuple)) else look; legs, n = s.legs(look, prof[:, 1].max(), n)
        tone = s.rng.uniform(.38, .62) if tone is None else tone; a = np.arange(n + 1) * 2 * pi / n; ring = np.cos(a)[:, None] * x + np.sin(a)[:, None] * y
        d = np.diff(prof, axis=0); sl = np.stack([-d[:, 1], d[:, 0]], 1); sl /= np.maximum(np.linalg.norm(sl, axis=1), 1e-9)[:, None]      # (axial, radial) normal of each band
        R = prof[:, 1].max(); run = 0.
        if look in STRIP: mat = STRIP[look][0]; off = s.rng.uniform(0, 4)
        else: mat = look; tl = TILE[look]
        for i in range(len(d)):
            h0, r0 = prof[i]; h1, r1 = prof[i + 1]; l = float(np.linalg.norm(d[i])); n0 = sl[i] + (sl[i - 1] if i and sl[i] @ sl[i - 1] > sharp else 0); n1 = sl[i] + (sl[i + 1] if i + 1 < len(d) and sl[i] @ sl[i + 1] > sharp else 0)
            for j in range(n):
                P = [base + z * h0 + ring[j] * r0, base + z * h0 + ring[j + 1] * r0, base + z * h1 + ring[j + 1] * r1, base + z * h1 + ring[j] * r1]
                N = [unit(z * m[0] + ring[t] * m[1]) for m, t in ((n0, j), (n0, j + 1), (n1, j + 1), (n1, j))]
                if look in STRIP: c = s.across(look, R, n, legs, j); UV = [((run + off) / 4, c[0]), ((run + off) / 4, c[1]), ((run + l + off) / 4, c[1]), ((run + l + off) / 4, c[0])]
                else: UV = [(t / n * 2 * pi * R / tl, h / tl) for t, h in ((j, run), (j + 1, run), (j + 1, run + l), (j, run + l))]
                keep = [0, 1, 2] if r1 < 1e-4 else [0, 2, 3] if r0 < 1e-4 else [0, 1, 2, 3]
                s.face(np.array(P)[keep], np.array(N)[keep], np.array(UV)[keep], mat, tone, fixed=fixed)
            run += l
        for on, (h, r), sg in ((caps[0], prof[0], -1), (caps[1], prof[-1], 1)):
            if on and r > 1e-3:
                P = base + z * h + ring[:n] * r; P = P if sg > 0 else P[::-1]; m, uv = s.mapping(P, z * sg, x, look); s.face(P, z * sg, uv(P), m, tone, fixed=fixed)

    @staticmethod
    def legs(look, R, n):
        """How often a strip runs back and forth round a shaft of radius R (0: once round, squeezed to fit), and the sides that needs."""
        if look not in STRIP or 2 * pi * R < 1.6 * STRIP[look][3]: return 0, n
        k = 2 * math.ceil(pi * R / (STRIP[look][3] - .01)); return k, k * max(1, round(n / k))

    @staticmethod
    def across(look, R, n, legs, j):
        """V of the two edges of side j of n."""
        _, v0, _, H = STRIP[look]
        if not legs: k = min(1., (H - .01) / max(2 * pi * R, 1e-3)); return [1 - (v0 + (.005 + t / n * 2 * pi * R * k) / 4) for t in (j, j + 1)]
        i = j * legs // n; g = [t * legs / n - i for t in (j, j + 1)]; return [1 - (v0 + (.005 + (q if i % 2 == 0 else 1 - q) * 2 * pi * R / legs) / 4) for q in g]

    def sweep(s, pts, r, look, n=8, caps=(True, True), tone=None, closed=False):
        """A round bar bent along points, its rings shared at the bends: pipes, scrolls, chain links. closed: a flat loop."""
        p = np.asarray(pts, float); m = len(p); r = np.interp(np.linspace(0, 1, m), np.linspace(0, 1, np.size(r)), np.ravel(r)); tone = s.rng.uniform(.4, .6) if tone is None else tone; look = look[s.rng.integers(len(look))] if isinstance(look, (list, tuple)) else look
        seg = np.diff(np.vstack([p, p[:1]]) if closed else p, axis=0); L = np.linalg.norm(seg, axis=1); d = seg / L[:, None]; k = len(d); a = np.arange(n + 1) * 2 * pi / n; c = p.mean(0)
        X = [unit(sum(np.cross(p[i] - c, p[(i + 1) % m] - c) for i in range(m))) if closed else unit(np.cross(d[0], (0, 0, 1) if abs(d[0][2]) < .9 else (1, 0, 0)))]
        for i in range(1, k):                                            # carry the frame round every bend without twisting it
            w = np.cross(d[i - 1], d[i]); sn, cs = np.linalg.norm(w), d[i - 1] @ d[i]; w = w / max(sn, 1e-9); q = X[-1]; X.append(unit(q * cs + np.cross(w, q) * sn + w * (w @ q) * (1 - cs)))
        o = [np.cos(a)[:, None] * x + np.sin(a)[:, None] * np.cross(e, x) for x, e in zip(X, d)]; ring, nrm = [], []
        for i in range(k + (0 if closed else 1)):
            j = (i - 1) % k if (i or closed) else 0; h = i % k if (i < k or closed) else k - 1; f = unit(d[j] + d[h]); u = o[j] * r[i % m]; ring.append(p[i % m] + u - d[j] * ((u @ f) / max(d[j] @ f, .2))[:, None]); q = o[j] + o[h]; nrm.append(q / np.linalg.norm(q, axis=1)[:, None])
        if closed: ring.append(ring[0]); nrm.append(nrm[0])
        run = s.rng.uniform(0, 4); R = float(r.max()); mat = STRIP[look][0] if look in STRIP else look
        for i in range(k):
            for j in range(n):
                v = s.across(look, R, n, 0, j) if look in STRIP else [t / n * 2 * pi * R / TILE[look] for t in (j, j + 1)]; e = 4. if look in STRIP else TILE[look]
                s.face([ring[i][j], ring[i][j + 1], ring[i + 1][j + 1], ring[i + 1][j]], [nrm[i][j], nrm[i][j + 1], nrm[i + 1][j + 1], nrm[i + 1][j]], [(run / e, v[0]), (run / e, v[1]), ((run + L[i]) / e, v[1]), ((run + L[i]) / e, v[0])], mat, tone)
            run += L[i]
        for on, q, z in ((caps[0], ring[0], -d[0]), (caps[1], ring[-1], d[-1])):
            if on and not closed: P = q[:n]; h, uv = s.mapping(P, z, X[0], look); s.face(P, z, uv(P), h, tone)

    def chain(s, p, q, link=.17, w=.1, r=.0145, look='iron', n=6):
        """Forged links between two points, every second one turned by 90 degrees."""
        p, q = np.asarray(p, float), np.asarray(q, float); L = np.linalg.norm(q - p); d = (q - p) / L; m = max(1, round(L / (link - 2.4 * r))); e = unit(np.cross(d, (0, 1, 0) if abs(d[1]) < .9 else (1, 0, 0))); f = np.cross(d, e); a, b = link / 2 - w / 2, w / 2 - r
        for i in range(m):
            c = p + (q - p) * (i + .5) / m; u = e if i % 2 else f; t = np.linspace(-pi / 2, pi / 2, 5); s.sweep([c + d * (a + b * cos(x)) + u * b * sin(x) for x in t] + [c - d * (a + b * cos(x)) - u * b * sin(x) for x in t], r, look, n, closed=True)

    def block(s, x0, x1, y0, y1, z0, z1, look='Rubble', tone=.5, sides='SENW', top=True, hull=True, cell=1.1):
        """A big masonry mass with enough vertices for the baked masks. sides: which walls to build."""
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        for k, c in enumerate('SENW'):
            if c not in sides: continue
            L, D = ((x1 - x0) / 2, (y1 - y0) / 2) if k % 2 == 0 else ((y1 - y0) / 2, (x1 - x0) / 2)
            with s.at(cx, cy, 0, 90 * k):
                with s.at(0, -D): s.wall(-L, L, z0, z1, [], look, cell, tone)
        if top: s.floor(x0, x1, y0, y1, z1, look, tone, cell)
        if hull: s.hull_box(x0, x1, y0, y1, z0, z1)

    def floor(s, x0, x1, y0, y1, z, look, tone=.5, cell=1.1):
        nx, ny = max(1, math.ceil((x1 - x0) / cell)), max(1, math.ceil((y1 - y0) / cell)); X, Y = np.linspace(x0, x1, nx + 1), np.linspace(y0, y1, ny + 1); m, f = s.mapping(np.array([(x0, y0, z), (x1, y1, z)]), (0, 0, 1), (1, 0, 0), look)
        for a, b in zip(X, X[1:]):
            for c, d in zip(Y, Y[1:]): q = np.array([(a, c, z), (b, c, z), (b, d, z), (a, d, z)]); s.face(q, (0, 0, 1), f(q), m, tone)

    # ---------------------------------------------------------------- walls with openings
    def wall(s, x0, x1, z0, z1, holes, look, cell=1.1, tone=.5, reveal=None):
        """A wall in the plane y = 0, seen from -y. holes: dicts x0, x1, z0, z1, depth, rise (height of an arched head inside z0..z1)."""
        def lines(a, b, cuts):
            t = sorted({a, b, *[c for c in cuts if a < c < b]}); r = []
            for p, q in zip(t, t[1:]): m = max(1, math.ceil((q - p) / cell)); r += [p + (q - p) * i / m for i in range(m)]
            return r + [b]
        X = lines(x0, x1, [h[k] for h in holes for k in ('x0', 'x1')]); Z = lines(z0, z1, [h[k] for h in holes for k in ('z0', 'z1')])
        _, uv = s.mapping(np.array([(x0, 0, z0), (x1, 0, z1)]), (0, -1, 0), (1, 0, 0), look); N = (0, -1, 0)
        def put(q): q = np.array([(x, 0, z) for x, z in q]); s.face(q, N, uv(q), _, tone)
        for a, b in zip(X, X[1:]):
            for c, d in zip(Z, Z[1:]):
                mx, mz = (a + b) / 2, (c + d) / 2
                if not any(h['x0'] < mx < h['x1'] and h['z0'] < mz < h['z1'] for h in holes): put([(a, c), (b, c), (b, d), (a, d)])
        for h in holes:
            line = s.outline(h); top = h['z1']; arch = line[1:-1] if h.get('rise') else []
            for p, q in zip(arch, arch[1:]):                             # wall above an arched head; outline runs up the right jamb and back down the left
                if p[0] - q[0] > 1e-6: put([q, p, (p[0], top), (q[0], top)] if p[1] < top - 1e-6 and q[1] < top - 1e-6 else [q, p, (q[0], top)] if p[1] >= top - 1e-6 else [q, p, (p[0], top)])
            D = h.get('depth', .25); lk = reveal or look; run = 0.
            if not D: continue                                           # the back of a wall: its front already made the reveal
            loop = line + ([line[0]] if h.get('floor', True) else [])
            for p, q in zip(loop, loop[1:]):
                d = unit((q[0] - p[0], 0, q[1] - p[1])); n = np.array([-d[2], 0, d[0]]); P = np.array([(p[0], 0, p[1]), (p[0], D, p[1]), (q[0], D, q[1]), (q[0], 0, q[1])])
                m, f = s.mapping(P, n, (0, 1, 0) if lk in TILE else d, lk); s.face(P, n, f(P), m, tone)

    @staticmethod
    def outline(h, n=12):
        """The opening from its lower right corner, up, over and down to the lower left."""
        a, b, c, d = h['x0'], h['x1'], h['z0'], h['z1']; r = h.get('rise', 0.)
        if not r: return [(b, c), (b, d), (a, d), (a, c)]
        m = (a + b) / 2; w = (b - a) / 2; pt = h.get('pointed')
        t = [i / n for i in range(n + 1)]
        if pt: arc = [(m + w * cos(pi * u), d - r + r * (1 - abs(cos(pi * u)) ** 1.75)) for u in t]
        else: arc = [(m + w * cos(pi * u), d - r + r * sin(pi * u)) for u in t]
        return [(b, c)] + arc + [(a, c)]

    def ring(s, h, t, y0, y1, n=11, look=('dress_a', 'dress_b'), key=1.22, jamb=True, block=.42, grow=0., bond=(1.35, .85), keep=None):
        """Voussoirs round an arched opening, and quoined jambs under them. bond: how far long and short jamb stones reach; keep(i): False leaves a stone out (ruins)."""
        a, b, c, d, r = h['x0'], h['x1'], h['z0'], h['z1'], h['rise']; m, w, sp = (a + b) / 2, (b - a) / 2, d - r
        def p(u, e):
            if h.get('pointed'): return (m + (w + e) * cos(pi * u), sp + (r + e) * (1 - abs(cos(pi * u)) ** 1.75))
            return (m + (w + e) * cos(pi * u), sp + (r + e) * sin(pi * u))
        for i in range(n):
            if keep and not keep(i): continue
            u0, u1 = (i + .015) / n, (i + .985) / n; e = t * (key if i == n // 2 else 1 + .1 * (i % 2)); q = [p(u0, -grow), p(u0, e), p(u1, e), p(u1, -grow)]
            s.prism(q, y0 - (.03 if i == n // 2 else .012 * (i % 2)), y1, look, axis=np.array((cos(pi * (u0 + u1) / 2), 0, sin(pi * (u0 + u1) / 2))), skip='back')
        if jamb:
            k = max(1, round((sp - c) / block)); H = (sp - c) / k
            for i in range(k):
                e = t * bond[1 - i % 2]
                for x, g in ((a, -1), (b, 1)): s.box(*sorted((x - g * grow, x + g * e)), y0 - .01 * (i % 2), y1, c + i * H + .004, c + (i + 1) * H - .004, look, axis=(1, 0, 0), skip='y+')

    def quoins(s, x, y, z0, z1, sx, sy, look=('dress_a', 'dress_b'), out=.03, H=.36, long=.52, short=.3):
        """Corner stones at (x, y), long and short by turns. sx, sy: the way out."""
        n = max(1, round((z1 - z0) / H)); h = (z1 - z0) / n
        for i in range(n):
            a, b = (long, short) if i % 2 else (short, long); j = s.rng.uniform(0, .012)
            s.box(*sorted((x + sx * (out + j), x - sx * a)), *sorted((y + sy * (out + j), y - sy * b)), z0 + i * h + .004, z0 + (i + 1) * h - .004, look, axis=(1, 0, 0))

    def studs(s, x0, x1, z0, z1, holes, n, look=('dress_a', 'dress_b')):
        """Single stones standing 2 to 5 cm out of a rubble wall, on its courses: the flat texture gets a real silhouette."""
        for _ in range(n):
            w, h = s.rng.uniform(.26, .5), s.rng.uniform(.17, .25); x = s.rng.uniform(x0 + w / 2, x1 - w / 2); z = z0 + .02 + round((s.rng.uniform(z0, z1 - h) - z0) / .27) * .27
            if z + h > z1 or any(o['x0'] - w / 2 - .32 < x < o['x1'] + w / 2 + .32 and o['z0'] - h - .3 < z < o['z1'] + .4 for o in holes): continue
            s.box(x - w / 2, x + w / 2, -s.rng.uniform(.018, .05), .05, z, z + h, look, axis=(1, 0, 0), skip='y+', tone=s.rng.uniform(.26, .4))

    # ---------------------------------------------------------------- snow and ice
    def snow(s, A, B, C, D, thick=.1, cover=.5, cell=.22, seed=None, lip=0., base=.0, grow=.12, sag=0.):
        """Lying snow on the quad A B C D (A B the low edge). A height field: where it dips under the surface the ground shows,
        so its edge is always a natural line. cover 0..1; lip: how much thicker it hangs over the low edge."""
        A, B, C, D = (np.asarray(p, float) for p in (A, B, C, D)); seed = int(s.rng.integers(1 << 20)) if seed is None else seed
        nu = max(2, math.ceil(np.linalg.norm(B - A) / cell)); nv = max(2, math.ceil(np.linalg.norm(D - A) / cell)); u, v = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1), indexing='ij')
        P = (A * ((1 - u) * (1 - v))[..., None] + B * (u * (1 - v))[..., None] + C * (u * v)[..., None] + D * ((1 - u) * v)[..., None]); n = unit(np.cross(B - A, D - A)); W = s.world(P.reshape(-1, 3)).reshape(P.shape)
        a, b = W[..., 0] + .37 * W[..., 2], W[..., 1] + .61 * W[..., 2]
        if sag: P = P - np.stack([0 * u, 0 * u, sag * np.sin(pi * u) * (.35 + .65 * v)], 2)      # with the slates under it
        f = fbm(a / 1.15, b / 1.15, seed); f = (f - .5) * 1.9 + .5; lu, lv = np.linalg.norm(B - A), np.linalg.norm(D - A)
        e = np.minimum(np.minimum(u, 1 - u) * lu, (1 - v) * lv if not lip else 9.) ; e = np.minimum(e, v * lv + (9. if lip else 0.)); e = np.clip(e / grow, 0, 1)
        h = np.clip((f - (1 - cover)) / .28 + (lip * np.exp(-v * lv / .5) if lip else 0.), -.35, 1.) * thick * (.4 + .6 * e) - (1 - e) * thick * .55
        Q = P + n * (h + base)[..., None]; G = np.cross(np.gradient(Q, axis=0), np.gradient(Q, axis=1)); G /= np.maximum(np.linalg.norm(G, axis=2), 1e-9)[..., None]
        for i in range(nu):
            for j in range(nv):
                k = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
                if max(h[t] for t in k) < -.004: continue
                q = np.array([Q[t] for t in k]); s.face(q, np.array([G[t] for t in k]), np.array([(W[t][0], W[t][1] + W[t][2]) for t in k]) / 2., 'Snow', .5)
        if lip:                                                          # the front of the hanging edge
            for i in range(nu):
                if h[i, 0] < .02 and h[i + 1, 0] < .02: continue
                o = unit(A - D); p = np.array([P[i, 0] - n * .02, P[i + 1, 0] - n * .02, Q[i + 1, 0], Q[i, 0]]); s.face(p, unit(o + n * .5), np.array([(W[i, 0][0], 0), (W[i + 1, 0][0], 0), (W[i + 1, 0][0], .05), (W[i, 0][0], .05)]), 'Snow', .5)

    def loaf(s, x0, x1, y0, y1, z, thick=.06, cover=.75):
        """Snow on a level ledge."""
        s.snow((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), thick, cover, max(.07, min(.2, (y1 - y0) / 3)), grow=min(.1, (y1 - y0) / 3))

    def icicles(s, a, b, n, longest=.42):
        a, b = np.asarray(a, float), np.asarray(b, float); seed = int(s.rng.integers(9999))
        for t in np.sort(s.rng.uniform(0, 1, n)):
            g = float(value_noise(t * 7, 0, seed)); L = longest * max(.0, g * 1.5 - .35) * s.rng.uniform(.55, 1.1)
            if L < .05: continue
            p = a + (b - a) * t; r = .009 + L * .034; s.lathe([(0, r), (L * .35, r * .62), (L, 0)], 'Ice', 5, p, (0, 0, -1), (False, False), .5)

    # ---------------------------------------------------------------- roofs
    def slope(s, A, B, C, D, lift=.03, sag=.05, jitter=.007, seg=.62):
        """Slate courses from the eave A B up to the ridge D C, every course a real step on the row of the texture. With s.slates every slate
        of the picture is cut free along its own joints and gets its own lift, tilt and tone; without, a course is one bent strip."""
        A, B, C, D = (np.asarray(p, float) for p in (A, B, C, D)); L = np.linalg.norm(B - A); S = np.linalg.norm(D - A); K = max(1, round(S / COURSE)); m = max(1, round(L / seg)); n = unit(np.cross(B - A, D - A)); up = (D - A) / S; R = s.rng; ex = unit(B - A)
        U = np.linspace(0, 1, m + 1); off = R.uniform(0, 1); r0 = int(R.integers(SLATE_ROWS)); front = unit(n * .35 - up)
        def at(u, k, h): u = np.asarray(u, float); t = min(k / K, 1.); return A + (B - A) * u[..., None] * (1 - t) + (C - D) * u[..., None] * t + (D - A) * t + n * np.asarray(h, float)[..., None] - np.array([0, 0, 1.]) * (sag * np.sin(pi * u) * (.35 + .65 * t))[..., None]      # it sags straight down, so both slopes still meet at the ridge
        for k in range(K):
            row = (r0 - k) % SLATE_ROWS; vb = 1 - (SLATE_TOP + (row + 1) * SLATE_ROW); vt = vb + SLATE_ROW * 1.12; tn = R.uniform(.44, .56)
            if s.slates:
                e = off + L / SLATE_TILE; j = np.concatenate([SLATES[row] + q for q in range(int(e) + 1)]); j = np.concatenate([[off], np.sort(j[(j > off + .009) & (j < e - .009)]), [e]]); u = (j - off) / (e - off); g = .0022 / L
                for a, b, ja, jb in zip(u, u[1:], j, j[1:]):
                    h = lift + R.uniform(-.007, .008); w = R.uniform(-.0035, .0035); d = R.uniform(-.055, .045); t = tn + R.uniform(-.1, .1); x = np.array([a + g, b - g])
                    if R.uniform() < .012: d -= R.uniform(.12, .4); h += .012; w *= 3                                  # one in eighty has slipped
                    lo = at(x, k + d, h + np.array([-w, w])); hi = at(x, k + 1.12, np.full(2, .001)); ft = at(x, k + d, np.full(2, -.012)); nn = unit(np.cross(lo[1] - lo[0], hi[0] - lo[0]))
                    s.face([lo[0], lo[1], hi[1], hi[0]], nn, [(ja, vb + .002), (jb, vb + .002), (jb, vt), (ja, vt)], 'Slate', t); s.face([ft[0], ft[1], lo[1], lo[0]], front, [(ja, vb), (jb, vb), (jb, vb + .004), (ja, vb + .004)], 'Slate', t - .1)
                    for i, sg, q in ((0, -1, ja), (1, 1, jb)): s.face([ft[i], lo[i], hi[i]], ex * sg, [(q, vb), (q + .004, vb), (q, vt)], 'Slate', t - .1)
                continue
            lo = at(U, k, lift + R.uniform(-jitter, jitter, m + 1)); hi = at(U, k + 1.12, np.full(m + 1, .001)); ft = at(U, k, np.full(m + 1, -.012))
            for i in range(m):
                u = [(off + L * U[j] / SLATE_TILE) for j in (i, i + 1)]; t = tn + R.uniform(-.05, .05); nn = unit(np.cross(lo[i + 1] - lo[i], hi[i] - lo[i]))
                s.face([lo[i], lo[i + 1], hi[i + 1], hi[i]], nn, [(u[0], vb + .002), (u[1], vb + .002), (u[1], vt), (u[0], vt)], 'Slate', t); s.face([ft[i], ft[i + 1], lo[i + 1], lo[i]], front, [(u[0], vb), (u[1], vb), (u[1], vb + .004), (u[0], vb + .004)], 'Slate', t - .1)
        if s.slates: return
        for _ in range(int(L * S / 9)):                                  # slipped and lifted slates
            x, y = s.rng.uniform(.05, .95), s.rng.uniform(.08, .9); c = A + (B - A) * x + (D - A) * y; ex = unit(B - A); w, h = s.rng.uniform(.09, .15), s.rng.uniform(.12, .17); a = s.rng.uniform(-.22, .22); e, f = ex * cos(a) + up * sin(a), up * cos(a) - ex * sin(a)
            q = [c + e * i * w + f * j * h + n * z - np.array([0, 0, sag * sin(pi * x) * (.35 + .65 * y)]) for z in (.02, .045) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; s.solid(q, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], 'dress_a', b=.004, axis=e, tone=.2, skip=(0,))

    def gable_roof(s, half, y0, y1, ze, rise, eave=.42, front=.4, back=.4, snow=.5, barge=True, sag=.05, ice=1., rafters=True, stone_ridge=True, thick=.16):
        """A steep pitched roof, ridge along y: walls at x = +-half, plates at ze. front/back: how far the verge stands out (None: runs into another roof)."""
        k = rise / half; ex = half + eave; zl = ze - eave * k; zr = ze + rise; f = y0 - (front or 0); g = y1 + (back or 0); L = g - f; nl = hypot(1, k); t = thick * nl
        for sx in (-1, 1):
            E0, E1, R1, R0 = (sx * ex, f, zl + t), (sx * ex, g, zl + t), (0, g, zr + t), (0, f, zr + t)
            q = (E0, E1, R1, R0) if sx > 0 else (E1, E0, R0, R1); s.slope(*q, sag=sag if L > 4 else 0.)
            if snow > 0: s.snow(*q, thick=.11, cover=snow, lip=.55 if snow > .3 else 0., base=.022, cell=.24, sag=sag if L > 4 else 0.)
            n = np.array([-sx * k, 0, -1]) / nl; P = np.array([(sx * ex, f, zl), (sx * ex, g, zl), (0, g, zr), (0, f, zr)]); P = P[::-1] if sx > 0 else P       # boarding seen from below
            m, uv = s.mapping(P, n, (0, 1, 0), 'Planks'); s.face(P, n, uv(P), m, .3); s.face(P - n * .05, -n, uv(P), m, .1)               # and a second skin under the slates
            s.box(*sorted((sx * (ex - .035), sx * (ex + .012))), f + .02, g - .02, zl - .035, zl + t + .006, 'frame', axis=(0, 1, 0))                             # fascia at the eave
            if rafters:
                c = max(2, round(L / .62)); d = np.array([-sx, k]) / nl; o = np.array([sx * k, 1]) / nl * .062
                for i in range(c):
                    y = f + .25 + (L - .5) * i / (c - 1); a = np.array([sx * (ex - .05), zl + .05 * k]) - o; b = np.array([sx * (half - .12), ze + .12 * k]) - o
                    if front is None and y < y0 or back is None and y > y1: continue
                    with s.at(0, y): s.prism([a - o, b - o, b + o, a + o] if sx < 0 else [b - o, a - o, a + o, b + o], -.055, .055, ('beam_a', 'beam_b'), axis=(d[0], 0, d[1]))
            if ice: s.icicles((sx * (ex + .005), f, zl - .01), (sx * (ex + .005), g, zl - .01), int(L * 7 * ice))
            for on, y, sg in ((front, f, -1), (back, g, 1)):             # carved bargeboards, and the purlin ends that carry them
                if on is None or not barge: continue
                w = .3; o = np.array([sx * k, 1]) / nl; a = np.array([sx * (ex + .03), zl - .03 * k]); b = np.array([0, zr]); hi, lo = t / nl + .045, w - t / nl - .045
                pr = [a - o * lo, np.array([0, zr - lo * nl]), np.array([0, zr + hi * nl]), a + o * hi]; pr = pr if sx < 0 else pr[::-1]
                with s.at(0, y): s.prism(pr, *((-.045, .02) if sg < 0 else (-.02, .045)), 'barge', axis=(-sx, 0, k), tone=.5)
                for q in (.34, .72):
                    x = sx * half * (1 - q); z = ze + rise * q - .13
                    s.box(x - .08, x + .08, *sorted((y + sg * .0, (y0 if sg < 0 else y1) + .1 * -sg)), z - .2, z, ('beam_a', 'beam_b'), axis=(0, 1, 0))
        n = max(1, round(L / .46)); h = L / n
        for i in range(n):                                               # ridge stones, saddled over the top course
            y = f + i * h; j = s.rng.uniform(-.008, .008); c = -(sag if L > 4 else 0) * sin(pi * (i + .5) / n); z = zr + t + c
            for sx in (-1, 1):                                           # the mortar bed under them closes the joints
                P = np.array([(0, y, zr + .03), (0, y + h, zr + .03), (0, y + h, z + .06), (0, y, z + .06)]); P = P[::-1] if sx < 0 else P; m, uv = s.mapping(P, (sx, 0, 0), (0, 1, 0), 'Planks'); s.face(P, (sx, 0, 0), uv(P), m, .1)      # a board under the ridge
                u0, u1 = y - (.01 if i else -.012), y + h + (.01 if i < n - 1 else -.012); P = np.array([(0, u0, z + .072), (0, u1, z + .072), (sx * .17, u1, z + .072 - .17 * k), (sx * .17, u0, z + .072 - .17 * k)]); P = P if sx < 0 else P[::-1]; m, uv = s.mapping(P, (sx * k / nl, 0, 1 / nl), (0, 1, 0), 'dress_a'); s.face(P, (sx * k / nl, 0, 1 / nl), uv(P), m, .25)
            for sx in (-1, 1):
                q = [(0, .03), (sx * .18, .03 - .18 * k), (sx * .18, .095 - .18 * k), (0, .105 + j)]
                with s.at(0, 0, z): s.prism(q if sx < 0 else q[::-1], y + .004, y + h - .004, ('dress_a', 'dress_b'), axis=(0, 1, 0), b=.014)
        if snow > .2: s.loaf(-.1, .1, f + .1, g - .1, zr + t + .075, .06, .55)
        for on, y in ((front, f), (back, g)):
            if on is not None and barge:                                 # a turned finial where the bargeboards meet
                s.box(-.06, .06, y - .06, y + .06, zr - .42, zr + t + .16, 'beam_peg', axis=(0, 0, 1)); s.lathe([(0, .055), (.05, .085), (.1, .05), (.18, .07), (.3, .035), (.52, .0)], 'iron', 8, (0, y, zr + t + .16))

    def gable_wall(s, half, z0, rise, look, hole=None, tone=.5):
        """The triangle under a roof, in the plane y = 0. hole: a window centred on x = 0."""
        k = rise / half; xs = lambda z: half - (z - z0) / k; _, uv = s.mapping(np.array([(-half, 0, z0), (half, 0, z0 + rise)]), (0, -1, 0), (1, 0, 0), look)
        def cut(poly, i, v):                                             # one convex outline into the parts below and above v
            r = ([], [])
            for p, q in zip(poly, poly[1:] + poly[:1]):
                if p[i] <= v + 1e-9: r[0].append(p)
                if p[i] >= v - 1e-9: r[1].append(p)
                if (p[i] - v) * (q[i] - v) < -1e-12: t = (v - p[i]) / (q[i] - p[i]); m = tuple(p[j] + (q[j] - p[j]) * t for j in (0, 1)); r[0].append(m); r[1].append(m)
            return [a for a in r if len(a) > 2 and max(p[i] for p in a) - min(p[i] for p in a) > 1e-6]
        def put(q):
            parts = [[tuple(map(float, p)) for p in q]]
            for i in (0, 1):
                for v in np.arange(math.ceil(min(p[i] for p in q) / 1.1), max(p[i] for p in q) / 1.1) * 1.1: parts = [c for p in parts for c in cut(p, i, float(v))]
            for p in parts: p = np.array([(x, 0, z) for x, z in p]); s.face(p, (0, -1, 0), uv(p), _, tone)
        if not hole: put([(-half, z0), (half, z0), (0, z0 + rise)]); return
        a, h0, h1 = hole['x1'], hole['z0'], hole['z1']; assert xs(h1) > a, ('gable window too wide', half, rise, hole)
        put([(-half, z0), (half, z0), (xs(h0), h0), (-xs(h0), h0)]); put([(-xs(h1), h1), (xs(h1), h1), (0, z0 + rise)]); put([(-xs(h0), h0), (-a, h0), (-a, h1), (-xs(h1), h1)]); put([(a, h0), (xs(h0), h0), (xs(h1), h1), (a, h1)])
        D = hole.get('depth', .16); q = s.outline(hole); q.append(q[0])
        for p, r in zip(q, q[1:]):
            d = unit((r[0] - p[0], 0, r[1] - p[1])); P = np.array([(p[0], 0, p[1]), (p[0], D, p[1]), (r[0], D, r[1]), (r[0], 0, r[1])]); m, f = s.mapping(P, (-d[2], 0, d[0]), d, 'frame'); s.face(P, (-d[2], 0, d[0]), f(P), m, tone)

    # ---------------------------------------------------------------- windows and doors
    def glass(s, x0, x1, z0, z1, y, lit=0., frost=.5):
        w, h = x1 - x0, z1 - z0; seed = s.rng.uniform(); P = [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]
        s.face(P, (0, -1, 0), [(0, 0), (w, 0), (w, h), (0, h)], 'Glass', .5, uv1=[(0, 0), (1, 0), (1, 1), (0, 1)], fixed=(lit, seed, frost, 1.))

    def window(s, h, lights=2, lit=0., stone=False, transom=.68, arched=False, lintel=True, shutters=False):
        """Fill the opening h (made by wall()): oak casing, mullions, leaded glass set back, sill and head."""
        a, b, c, d = h['x0'], h['x1'], h['z0'], h['z1']; D = h.get('depth', .16); y = D - .06; f = .055; F = 'frame'
        s.glass(a, b, c, d, D, lit, s.rng.uniform(.3, .9))
        for x in (a + f / 2, b - f / 2): s.box(x - f / 2, x + f / 2, y - .03, D + .01, c, d, F, axis=(0, 0, 1), skip='y+ z- z+', b=.008)
        for z in (c + f / 2, d - f / 2): s.box(a + f, b - f, y - .03, D + .01, z - f / 2, z + f / 2, F, axis=(1, 0, 0), skip='y+ x- x+', b=.008)
        for i in range(1, lights): x = a + (b - a) * i / lights; s.box(x - .035, x + .035, y - .045, D + .01, c + f, d - f, F, axis=(0, 0, 1), skip='y+', b=.012)
        if transom: z = c + (d - c) * transom; s.box(a + f, b - f, y - .04, D + .01, z - .028, z + .028, F, axis=(1, 0, 0), skip='y+', b=.01)
        if arched:                                                       # small pointed heads in every light, cut from the solid
            W = (b - a) / lights
            for i in range(lights):
                m = a + W * (i + .5); w = W / 2 - .03; r = w * 1.15; z = d - f - r; t = [j / 8 for j in range(9)]; q = [(m + w * cos(pi * u), z + r * (1 - abs(cos(pi * u)) ** 1.75)) for u in t]
                for p, o in zip(q, q[1:]):
                    s.prism([o, p, (p[0], d - f + .002), (o[0], d - f + .002)] if min(p[1], o[1]) < d - f - .01 else [o, p, (p[0], p[1] + .01), (o[0], o[1] + .01)], y - .02, D + .005, F, skip='back', b=0., tone=.5)
        if stone:
            s.box(a - .16, b + .16, -.11, .06, c - .15, c, 'sill', axis=(1, 0, 0), skip='y+'); s.loaf(a - .13, b + .13, -.1, .06, c + .002, .05, .8)
            if lintel: s.box(a - .22, b + .22, -.045, .06, d, d + .26, ('dress_a', 'dress_b'), axis=(1, 0, 0), skip='y+'); s.box(a - .27, b + .27, -.1, .06, d + .26, d + .34, 'sill', skip='y+')
            n = max(2, round((d - c) / .32))
            for i in range(n):
                for x, g in ((a, -1), (b, 1)): e = .24 if i % 2 else .14; s.box(*sorted((x, x + g * e)), -.035, .06, c + (d - c) * i / n + .004, c + (d - c) * (i + 1) / n - .004, ('dress_a', 'dress_b'), axis=(1, 0, 0), skip='y+')
        else:
            s.box(a - .12, b + .12, -.12, .04, c - .09, c, 'frame', skip='y+'); s.loaf(a - .1, b + .1, -.11, .03, c + .002, .035, .75)
            s.box(a - .1, b + .1, -.1, .04, d, d + .1, 'frame', skip='y+')
            for x, g in ((a, -1), (b, 1)): s.box(*sorted((x, x + g * .085)), -.065, .04, c, d, 'frame', axis=(0, 0, 1), skip='y+')
        if shutters:
            for x, g in ((a, -1), (b, 1)):
                w = (b - a) * .5; x0, x1 = sorted((x + g * .1, x + g * (.1 + w))); s.box(x0, x1, -.085, -.04, c + .02, d - .02, 'door', axis=(1, 0, 0), b=.006)
                for z in (.18, .82): s.box(x0 + .02, x1 - .01, -.1, -.08, c + (d - c) * z - .035, c + (d - c) * z + .035, 'strap', b=.004)

    def door(s, h, leaf='door'):
        """Oak planks, iron straps and a ring in the opening h."""
        a, b, c, d = h['x0'], h['x1'], h['z0'], h['z1']; D = h['depth']; q = s.outline(h); n = (0, -1, 0); P = np.array([(x, D - .03, z) for x, z in q[::-1]]); m = STRIP['door']; seed = s.rng.uniform(0, 4)
        rows = np.linspace(c, d, 4)                                      # the plank strip is 0.8 m high: stack it, grain upright
        def clip(poly, lo, hi):
            for sg, lim in ((1, lo), (-1, hi)):
                out = []
                for p, r in zip(poly, poly[1:] + poly[:1]):
                    ip, ir = sg * (p[1] - lim) >= -1e-9, sg * (r[1] - lim) >= -1e-9
                    if ip: out.append(p)
                    if ip != ir: t = (lim - p[1]) / (r[1] - p[1]); out.append((p[0] + t * (r[0] - p[0]), lim))
                poly = out
            return poly
        for lo, hi in zip(rows, rows[1:]):
            k = clip([(p[0], p[1]) for p in q[::-1]], lo, hi)
            if len(k) > 2: s.face([(x, D - .03, z) for x, z in k], n, [((x + seed) / 4, 1 - (m[1] + .002 + (hi - z) / (hi - lo) * (m[2] - m[1] - .004))) for x, z in k], 'TrimTimber', .42)
        w = b - a; top = d - h.get('rise', 0) - .12
        for z in (c + .32, (c + top) / 2 + .1, top): s.box(a + .02, b - w * .16, D - .055, D - .02, z - .045, z + .045, 'strap', b=.005, skip='y+')
        x = b - w * .13; s.lathe([(0, .04), (.02, .035)], 'iron', 8, (x, D - .03, c + 1.05), (0, -1, 0)); r = .075
        for i in range(8): t0, t1 = 2 * pi * i / 8, 2 * pi * (i + 1) / 8; s.tube((x + r * cos(t0), D - .065, c + .98 + r * sin(t0)), (x + r * cos(t1), D - .065, c + .98 + r * sin(t1)), .011, .011, 'iron', 5, (False, False))

    def steps(s, x, w, top, ground, run=.3, look='tread', cheek=True, y=0.):
        """Stone steps from a threshold at `top` down to `ground`, coming out of a wall at y (towards -y)."""
        n = max(1, math.ceil((top - ground) / .185 - .01)); r = (top - ground) / n; H = []
        for i in range(n):
            z = top - i * r; y0 = y - (i + 1) * run - .28; y1 = y - i * run - (.28 if i else 0)
            s.box(x - w / 2, x + w / 2, y0, y1, z - .19, z, look, axis=(1, 0, 0), skip='y+'); s.box(x - w / 2 + .03, x + w / 2 - .03, y0 + .05, y1, ground - .6, z - .17, 'dress_a', axis=(1, 0, 0), skip='y+ z- z+', b=0.); s.hull_box(x - w / 2, x + w / 2, y0, y, ground - .6, z)
            for g in (-1, 1): s.loaf(*sorted((x + g * (w / 2 - .02), x + g * (w / 2 - .34))), y0 + .02, y1, z + .001, .04, .7)
        L = n * run + .28
        if cheek and n > 1:
            for g in (-1, 1):
                x0, x1 = sorted((x + g * w / 2, x + g * (w / 2 + .3)))
                P = [(yy, zz) for yy, zz in ((y - L - .12, ground - .6), (y, ground - .6), (y, top + .42), (y - L - .12, ground + .42))]
                Q = [(xx, a, b) for xx in (x0, x1) for a, b in P]; s.solid(Q, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], 'ashlar', axis=(0, 1, 0), hull=True)
                c = np.array([(y - L - .17, ground + .42), (y, top + .42)]); s.solid([(xx, a, b + e) for xx in (x0 - .05, x1 + .05) for (a, b), e in ((c[0], 0), (c[1], 0), (c[1], .12), (c[0], .12))], [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], 'coping', axis=(0, 1, 0))
                s.snow((x0, y - L - .15, ground + .545), (x1, y - L - .15, ground + .545), (x1, y, top + .545), (x0, y, top + .545), .07, .8, .12)

    # ---------------------------------------------------------------- timber framing
    def bracket(s, x, y, z, out, drop=.62, w=.13, look=('beam_a', 'beam_b')):
        """A solid carved console under a jetty, in the plane x, standing out along -y: a cyma curve that ends in a small roll."""
        look = look[s.rng.integers(2)]; tone = s.rng.uniform(.38, .58); b = .014; T = np.linspace(0, 1, 9); O = T * out; Z = -drop * (1 - T) ** 1.35 - .085 + .055 * np.sin(T * 2 * pi) * drop / .62; Z[-1] = Z[-2] = -.1
        with s.at(x, y, z, -90):                                         # local x runs out of the wall, local z up
            for g in (-1, 1):
                P = np.array([(o, g * w / 2, q) for o, q in zip(O, Z + b)] + [(out, g * w / 2, 0), (0, g * w / 2, 0)]); m, f = s.mapping(P, (0, g, 0), (1, 0, 0), look)
                for i in range(8): q = np.array([(O[i], g * w / 2, Z[i] + b), (O[i + 1], g * w / 2, Z[i + 1] + b), (O[i + 1], g * w / 2, 0), (O[i], g * w / 2, 0)]); s.face(q, (0, g, 0), f(q), m, tone)
            nn = [unit((-(Z[min(i + 1, 8)] - Z[max(i - 1, 0)]) * -1, 0, -(O[min(i + 1, 8)] - O[max(i - 1, 0)]))) for i in range(9)]; P = np.array([(0, -w / 2, 0), (out, -w / 2, 0), (out, w / 2, 0), (0, w / 2, 0)]); m, f = s.mapping(P, (0, 0, -1), (1, 0, 0), look); s.face(P, (0, 0, 1), f(P), m, tone)      # the top shows between two joists
            for i in range(8):
                for y0, z0, y1, z1, e0, e1 in ((-w / 2, b, -w / 2 + b, 0, -1, 0), (-w / 2 + b, 0, w / 2 - b, 0, 0, 0), (w / 2 - b, 0, w / 2, b, 0, 1)):
                    q = np.array([(O[i], y0, Z[i] + z0), (O[i + 1], y0, Z[i + 1] + z0), (O[i + 1], y1, Z[i + 1] + z1), (O[i], y1, Z[i] + z1)]); N = [nn[i] if not e0 else (0, e0, 0), nn[i + 1] if not e0 else (0, e0, 0), nn[i + 1] if not e1 else (0, e1, 0), nn[i] if not e1 else (0, e1, 0)]; s.face(q, N, f(q), m, tone + (.12 if e0 or e1 else 0))
            q = np.array([(out, -w / 2 + b, -.1), (out, w / 2 - b, -.1), (out, w / 2, -.1 + b), (out, w / 2, 0), (out, -w / 2, 0), (out, -w / 2, -.1 + b)]); m, f = s.mapping(q, (1, 0, 0), (0, 1, 0), 'end'); s.face(q, (1, 0, 0), f(q), m, tone); s.box(-.0, .085, -w / 2 - .012, w / 2 + .012, -drop - .16, .0, look, axis=(0, 0, 1), skip='x-', b=.012)

    def beam_out(s, x, z, out, drop, w=.14):
        """A straight strut from the wall (plane y = 0) up to a beam that stands out by `out` at height z."""
        with s.at(x, 0, z, -90): s.beam((.02, -drop), (out, -.02), .13, -w / 2, w / 2, skip='')

    def framing(s, x0, x1, z0, z1, holes, bay=1.35, brace='rake', rail=True, ends=True, seed=0):
        """Posts, plates, rails and braces on the wall plane y = 0; the infill lies 5 cm behind their faces."""
        A = ('beam_a', 'beam_b'); f, bk = -.055, .05; W = .2
        s.box(x0, x1, f - .02, bk, z0, z0 + .2, 'beam_peg', skip='y+'); s.box(x0, x1, f - .015, bk, z1 - .2, z1, 'beam_peg', skip='y+')
        posts = [x0 + W / 2, x1 - W / 2] if ends else []
        for h in holes: posts += [h['x0'] - .085 - W * .42, h['x1'] + .085 + W * .42]
        posts = sorted(p for p in posts if x0 + W * .4 <= p <= x1 - W * .4); out = []
        for p in posts:
            if not out or p - out[-1] > W * 1.05: out.append(p)
        full = [out[0]]
        for a, b in zip(out, out[1:]):
            if not any(h['x0'] < (a + b) / 2 < h['x1'] for h in holes):
                n = max(1, round((b - a) / bay)); full += [a + (b - a) * i / n for i in range(1, n)]
            full.append(b)
        for p in full: w = W if p in (full[0], full[-1]) else .17; s.box(p - w / 2, p + w / 2, f, bk, z0 + .2, z1 - .2, A, axis=(0, 0, 1), skip='y+ z- z+')
        zm = z0 + (z1 - z0) * .4; k = 0
        for a, b in zip(full, full[1:]):
            a, b = a + .085, b - .085; h = next((h for h in holes if h['x0'] < (a + b) / 2 < h['x1']), None)
            if b - a < .16: continue
            if h:
                lo, hi = h['z0'] - .09, h['z1'] + .1
                if lo - z0 - .2 > .32:                                   # under the sill: a crossed panel
                    s.beam((a, z0 + .2), (b, lo), .12, f + .015, bk); s.beam((a, lo), (b, z0 + .2), .12, f + .02, bk)
                if z1 - .2 - hi > .3: s.beam(((a + b) / 2, hi), ((a + b) / 2, z1 - .2), .12, f + .01, bk)
                continue
            if rail: s.box(a, b, f + .008, bk, zm - .075, zm + .075, A, skip='y+ x- x+')
            k += 1; side = (k + seed) % 2; top = z1 - .2
            if brace == 'rake': p, q = ((a, zm + .07), (b, top)) if side else ((b, zm + .07), (a, top)); s.beam(p, q, .14, f + .012, bk)
            elif brace == 'curve': p, q = ((a, z0 + .25), (b, top - .1)) if side else ((b, z0 + .25), (a, top - .1)); m = ((p[0] * .25 + q[0] * .75), (p[1] * .55 + q[1] * .45)); s.curve([p, ((p[0] + m[0]) / 2 + (m[0] - p[0]) * .12, (p[1] + m[1]) / 2 - .08), m, q], .14, f + .012, bk)
            elif brace == 'cross': s.beam((a, z0 + .2), (b, zm - .07), .12, f + .015, bk); s.beam((a, zm - .07), (b, z0 + .2), .12, f + .02, bk); s.beam((a, zm + .07) if side else (b, zm + .07), (b, top) if side else (a, top), .13, f + .012, bk)
            elif b - a > .5: s.beam(((a + b) / 2, z0 + .2), ((a + b) / 2, top), .12, f + .01, bk)

    # ---------------------------------------------------------------- fortress (Step 4b): towers, battlements, deep gates, ruins, ironwork
    def bent(s, cx, cy, W, radius, sides=0, turn=0.):
        """with part.bent(cx, cy, W, r): what is built inside as a flat wall (x along it, out = -y) is wrapped once round the point (cx, cy), so
        every wall part of the kit also works on a tower. x = 0 looks along -y, turned by `turn` degrees; W: the length that goes once round
        (girth()); radius: a number, or [(z, r), ...] for a battered wall; sides: a polygon whose side 0 is centred on x = 0."""
        zr = np.array(radius if np.ndim(radius) else [(0., radius), (1., radius)], float); up = np.array([0, 0, 1.])
        def put(P, N=None):
            P = np.asarray(P, float); rho = np.interp(P[:, 2], zr[:, 0], zr[:, 1]) - P[:, 1]; u = np.zeros(len(P)); th = 2 * pi * P[:, 0] / W
            if sides: w = W / sides; k = np.round(P[:, 0].mean() / w); th = np.full(len(P), 2 * pi * k / sides); u = (P[:, 0] - k * w) / (w / 2) * math.tan(pi / sides)
            th = th + radians(turn); o = np.stack([np.sin(th), -np.cos(th), 0 * th], 1); t = np.stack([np.cos(th), np.sin(th), 0 * th], 1); Q = np.array([cx, cy, 0.]) + rho[:, None] * (o + t * u[:, None]); Q[:, 2] = P[:, 2]
            return Q, None if N is None else N[:, :1] * t - N[:, 1:2] * o + N[:, 2:] * up
        class F:
            def __enter__(q): q.n, q.h, q.l = len(s.faces), len(s.hulls), len(s.lights); s.M.append(np.eye(4))
            def __exit__(q, *a):
                s.M.pop(); R, T = s.M[-1][:3, :3], s.M[-1][:3, 3]
                for i in range(q.n, len(s.faces)): f = s.faces[i]; P, N = put(f[0], f[1]); s.faces[i] = (P @ R.T + T, N @ R.T, *f[2:])
                for i in range(q.h, len(s.hulls)): s.hulls[i] = put(s.hulls[i])[0] @ R.T + T
                for l in s.lights[q.l:]: l['at'] = [float(v) for v in (put([l['at']])[0] @ R.T + T)[0]]
        return F()

    @staticmethod
    def girth(r, sides=0, tile=1.75):
        """The length of the flat wall for a tower of radius r (a polygon: to the middle of its sides), so that the texture meets itself."""
        return max(1, round((2 * sides * r * math.tan(pi / sides) if sides else 2 * pi * r) / tile)) * tile

    @staticmethod
    def span(W, sides=0):
        """From where to where x runs once round."""
        return (-W / sides / 2, W - W / sides / 2) if sides else (-W / 2, W / 2)

    def bar(s, prof, x0, x1, look, skip=(), **k):
        """A convex outline in y, z pushed along x. skip: 0 and 1 the ends, 2.. the sides in the order of the outline."""
        n = len(prof); s.solid([(x, y, z) for x in (x0, x1) for y, z in prof], [tuple(range(n)), tuple(reversed(range(n, 2 * n)))] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)], look, axis=(1, 0, 0), skip=skip, **k)

    def stone(s, c, size, yaw=0., tilt=(0., 0.), look=('dress_a', 'dress_b'), rough=.06, b=.035, tone=None, hull=False):
        """One loose block: a box with uneven corners, turned and tilted (degrees)."""
        q = np.array([(x, y, z) for z in (-.5, .5) for x, y in ((-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5))]) + s.rng.uniform(-rough, rough, (8, 3)); a, e, f = radians(yaw), radians(tilt[0]), radians(tilt[1])
        R = np.array([[cos(a), -sin(a), 0], [sin(a), cos(a), 0], [0, 0, 1.]]) @ np.array([[1., 0, 0], [0, cos(e), -sin(e)], [0, sin(e), cos(e)]]) @ np.array([[cos(f), 0, sin(f)], [0, 1., 0], [-sin(f), 0, cos(f)]])
        s.solid(np.asarray(c, float) + (q * np.asarray(size, float)) @ R.T, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], look, b=b, axis=R[:, 0], tone=tone, hull=hull)

    def belt(s, x0, x1, z, t=.26, out=.12, look='cornice', piece=.9, snow=.7, inn=.05, n=None, skip='y+'):
        """A string course in stones of about `piece` metres."""
        n = n or max(1, round((x1 - x0) / piece))
        for i in range(n):
            a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n; s.box(a + .003, b - .003, -out, inn, z, z + t, look, axis=(1, 0, 0), skip=skip)
            if snow: s.loaf(a, b, -out + .012, max(0., inn - .06), z + t + .002, .05 + .04 * (inn > .2), snow)

    def corbels(s, x0, x1, z, out=.5, h=1.3, step=.95, w=.3, wall='Rubble', look=('dress_a', 'dress_b'), closed=False, cell=.6, arch=True, back=None):
        """Machicolation: three rounded stones over one another, little arches from corbel to corbel. The wall it carries stands `out` in front of
        the plane y = 0 and starts at z + h (returned). back: also the wall behind the little arches (a round tower's own wall ends at z)."""
        n = max(1, round((x1 - x0) / step)); p = (x1 - x0) / n; g = h * .56; holes = []
        for i in range(n + (not closed)):
            x = x0 + i * p; x = min(max(x, x0 + w / 2), x1 - w / 2) if not closed else x
            for j in range(3):
                a, b = out * j / 3 + (.03 if j else 0), out * (j + 1) / 3 + (.02 if j == 2 else 0); lo, hi = z + g * j / 3, z + g * (j + 1) / 3
                s.bar([(.05, lo), (-a, lo), (-a - (b - a) * .72, lo + (hi - lo) * .3), (-b, lo + (hi - lo) * .72), (-b, hi), (.05, hi)], x - w / 2 - .008 * j, x + w / 2 + .008 * j, look, skip=(7,), b=.016)
            if i < n and arch: a = x0 + i * p + w / 2 + .01; b = x0 + (i + 1) * p - w / 2 - .01; r = min((b - a) / 2, h - g - .16); holes.append(dict(x0=a, x1=b, z0=z + g, z1=z + g + r, rise=r, depth=out, floor=False))
        with s.at(0, -out): s.wall(x0, x1, z + g, z + h, holes, wall, cell, reveal=wall)
        if closed if back is None else back: s.wall(x0, x1, z, z + h, [], wall, cell)
        return z + h

    def battlement(s, x0, x1, z, t=.5, low=.8, high=1.75, merlon=1.1, gap=.72, look='Rubble', snow=.85, closed=False, back=True, cap=.06, hull=True):
        """A crenellated parapet on z, its outer face in the plane y = 0, t thick."""
        L = x1 - x0; n = max(1, round(L / (merlon + gap)) if closed else round((L + gap) / (merlon + gap))); f = L / (n * (merlon + gap) - (0 if closed else gap)); m, g = merlon * f, gap * f; x = x0 + (g / 2 if closed else 0)
        s.wall(x0, x1, z, z + low, [], look, .6)
        if back:
            with s.at(0, t, 0, 180): s.wall(-x1, -x0, z, z + low, [], look, .6)
        for i in range(n):
            a, b = x + i * (m + g), x + i * (m + g) + m; k = max(2, round((high - low) / .33)); c = (high - low) / k
            for j in range(k):                                           # the merlon: courses of one and two stones by turns
                cut = [a, a + m * s.rng.uniform(.4, .6), b] if j % 2 else [a, b]
                for p, q in zip(cut, cut[1:]): s.box(p + .003, q - .003, -.004 * (j % 2), t + .004 * (j % 2), z + low + j * c + .003, z + low + (j + 1) * c - .003, ('ashlar', 'dress_a', 'dress_b'), axis=(1, 0, 0), b=.022)
            s.box(a + .03, b - .03, .03, t - .03, z + low - .02, z + high + .02, 'dress_b', b=0.)
            s.box(a - cap, b + cap, -cap, t + cap, z + high, z + high + .13, 'coping', axis=(1, 0, 0)); s.loaf(a - cap * .7, b + cap * .7, -cap * .7, t + cap * .7, z + high + .132, .13, snow)
            if hull: s.hull_box(a, b, 0, t, z, z + high)
        for i in range(n + 1 if not closed else n):                       # the low part between two merlons
            a, b = (x + i * (m + g) - g, x + i * (m + g)); a, b = (a + (x1 - x0), b + (x1 - x0)) if closed and a < x0 - 1e-6 and False else (a, b)
            if not closed and i in (0, n): continue
            for p, q in ([(a, b)] if a >= x0 - 1e-6 else [(x0, b), (a + L, x1)]): s.box(p, q, -cap * .6, t + cap * .6, z + low, z + low + .1, 'coping', axis=(1, 0, 0)); s.loaf(p, q, -cap * .4, t + cap * .4, z + low + .102, .11, snow)
        if hull and not closed: s.hull_box(x0, x1, 0, t, z, z + low + .1)

    def spire(s, cx, cy, prof, sides=8, turn=0., snow=.5, hip=.045, wall=None, finial=1.7, ice=.8, look='Slate', start=0, hips='iron'):
        """A many-sided slate roof. prof: (z, distance from the middle to a side) from the eave up. Long slopes are cut into bands, so that the
        slates get fewer towards the tip, not thinner. wall: how far out the wall under the eave stands (makes the soffit)."""
        k = math.tan(pi / sides); q = [prof[0]]
        for a, b in zip(prof, prof[1:]):
            r = max(b[1] / a[1], .02); m = max(1, math.ceil(math.log(max(r, .06)) / math.log(.62) - 1e-6)); q += [(a[0] + (b[0] - a[0]) * (1 - f) / (1 - r) if r < .999 else a[0] + (b[0] - a[0]) * (i + 1) / m, a[1] * f if r < .999 else a[1]) for i in range(m) for f in [r ** ((i + 1) / m)]]
        for i in range(start, sides):
            with s.at(cx, cy, 0, turn + 360 * i / sides):
                for j, ((z0, a0), (z1, a1)) in enumerate(zip(q, q[1:])):
                    P = (-a0 * k, -a0, z0), (a0 * k, -a0, z0), (a1 * k, -a1, z1), (-a1 * k, -a1, z1); s.slope(*P, sag=0.)
                    if snow and a0 > .5: s.snow(*P, thick=.1, cover=snow * (1. if (z1 - z0) < 1.9 * (a0 - a1) else .72), lip=.5 if j == 0 else 0., base=.024, cell=.24, grow=.1 if j == 0 else .02)
                z, a = q[0]; s.box(-a * k, a * k, -a - .01, -a + .05, z - .13, z + .03, 'frame', axis=(1, 0, 0), b=.008)
                if ice: s.icicles((-a * k, -a - .012, z - .12), (a * k, -a - .012, z - .12), int(a * k * 9 * ice))
                if wall: P = np.array([(-a * k, -a, z - .1), (a * k, -a, z - .1), (wall * k, -wall, z - .02), (-wall * k, -wall, z - .02)]); m, uv = s.mapping(P, (0, 0, -1), (1, 0, 0), 'Planks'); s.face(P, (0, 0, -1), uv(P), m, .3)
            t = radians(turn + 360 * (i + .5) / sides)
            if hip: s.sweep([(cx + sin(t) * a / cos(pi / sides), cy - cos(t) * a / cos(pi / sides), z + .035) for z, a in q], hip, hips, 6)
        z, a = q[-1]; s.lathe([(-.35, a + .1), (-.1, a + .11), (.0, a + .03), (.1, .07), (.18, .15), (.3, .17), (.42, .13), (.5, .05), (finial * .7, .032), (finial, 0)], 'iron', 10, (cx, cy, z + .05), sharp=.75)
        for e in (0, 90):                                                # a small wrought cross on the rod
            with s.at(cx, cy, z + .05 + finial * .74, e + turn): s.tube((-.24, 0, 0), (.24, 0, 0), .017, .017, 'iron', 6); [s.lathe([(0, .0), (.02, .035), (.05, .035), (.07, 0)], 'iron', 6, (g * .2, 0, 0), (g, 0, 0)) for g in (-1, 1)]

    def orders(s, w, z0, spring, rise, steps, y=0., n=15, pointed=True, roll=.075, shafts=True, look=('dress_a', 'dress_b'), base=.55):
        """A deep doorway: each step (width, depth), from the outside in, is a ring of cut stones with a roll on its edge and a slim shaft in the
        corner under it. w: half the clear width at the back. Returns the opening that the wall in the plane y needs, and the depth."""
        W = w + sum(a for a, _ in steps); grow = lambda v: dict(x0=-v, x1=v, z0=z0, z1=spring + rise + v - w, rise=rise + v - w, pointed=pointed, floor=False); first = grow(W)
        for t, d in steps:
            v = W - t; h = grow(v); s.ring(h, t, y, y + d + .06, n, look, key=1.04, block=.46, bond=(1.14, 1.04))
            arc = [(x, y + roll * .25, z) for x, z in s.outline(h, 26)[1:-1]]; s.sweep(arc, roll, look[0], 8, caps=(False, False))
            if shafts:
                for g in (-1, 1):
                    x = g * (v + roll * .2); s.lathe([(z0, roll * 2.1), (z0 + base * .5, roll * 2.1), (z0 + base * .55, roll * 1.9), (z0 + base * .7, roll * 1.7), (z0 + base * .78, roll * 1.25), (z0 + base * .9, roll * 1.5), (z0 + base, roll * 1.05), (spring - .5, roll * 1.), (spring - .46, roll * 1.35), (spring - .42, roll * 1.05), (spring - .16, roll * 1.9), (spring - .14, roll * 2.2), (spring - .02, roll * 2.3), (spring, roll * 1.9)], look, 10, (x, y + roll * .25, 0), caps=(False, True), sharp=.8)
            y += d; W = v
        return first, y

    def lancet(s, h, lit=0., t=.2, sill=True, hood=True, bars=.45, n=9, frost=None, out=.05, back=.08):
        """A narrow pointed light in the opening h: leaded glass, iron saddle bars, dressed stones round it, a hood mould and a sloped sill."""
        a, b, c, d = h['x0'], h['x1'], h['z0'], h['z1']; D = h.get('depth', .3); s.glass(a, b, c, d, D, lit, s.rng.uniform(.2, .6) if frost is None else frost)
        for i in range(1, max(2, round((d - h.get('rise', 0) - c) / bars) + 1)): z = c + i * bars; s.box(a, b, D - .045, D - .02, z - .014, z + .014, 'iron', b=0., skip='y+ x- x+')
        if b - a > .55: s.box((a + b) / 2 - .014, (a + b) / 2 + .014, D - .05, D - .02, c, d - .02, 'iron', b=0., skip='y+ z-', axis=(0, 0, 1))
        s.ring(h, t, -out, back, n, key=1.2, block=.34)
        if hood: s.ring(dict(h, x0=a - t, x1=b + t, z1=d + t, rise=h['rise'] + t), .085, -out - .075, back, max(9, n), look=('dress_b',), key=1., jamb=False); [s.box(*sorted((x, x + g * .17)), -out - .09, back, d - h['rise'] - .13, d - h['rise'], 'dress_a', skip='y+') for x, g in ((a - t, -1), (b + t, 1))]
        if sill: s.bar([(.06, c - .2), (-.1, c - .2), (-.13, c - .1), (.06, c)], a - t - .06, b + t + .06, 'sill', skip=(5,)); s.loaf(a - t, b + t, -.12, .0, c - .06, .07, .8)

    def buttress(s, x, w, z0, stages, look=('ashlar', 'dress_a', 'dress_b'), course=.5, snow=.8, hull=True, inn=.05):
        """A buttress on the plane y = 0. stages: (top, how far it stands out) from the ground up; each one ends in a sloped, snowy set-off."""
        for i, (z1, o) in enumerate(stages):
            nxt = stages[i + 1][1] if i + 1 < len(stages) else 0.; n = max(1, round((z1 - z0) / course)); ww = w - .06 * i
            for j in range(n): e = .015 * (j % 2); s.box(x - ww / 2 - e, x + ww / 2 + e, -o, inn, z0 + (z1 - z0) * j / n + .003, z0 + (z1 - z0) * (j + 1) / n - .003, look, axis=(1, 0, 0), skip='y+')
            r = max(.25, (o - nxt) * 1.35); s.bar([(inn, z1), (-o - .06, z1), (-o - .06, z1 + .07), (-nxt - .0, z1 + r), (inn, z1 + r)], x - ww / 2 - .06, x + ww / 2 + .06, 'coping')
            if snow: s.snow((x - ww / 2 - .04, -o - .05, z1 + .078), (x + ww / 2 + .04, -o - .05, z1 + .078), (x + ww / 2 + .04, -nxt - .02, z1 + r), (x - ww / 2 - .04, -nxt - .02, z1 + r), .08, snow, .12)
            if hull: s.hull_box(x - ww / 2, x + ww / 2, -o, inn, z0, z1)
            z0 = z1 + r * .6

    def ruin(s, x0, x1, z0, top, t=.9, look='Rubble', col=.52, course=.27, loose=.8, hull=True, ends='WE'):
        """A broken wall, t thick round the plane y = 0. top(x): where it ends; every column stops on a course of its stones and loose blocks lie on it."""
        n = max(1, round((x1 - x0) / col)); X = np.linspace(x0, x1, n + 1); m = [(a + b) / 2 for a, b in zip(X, X[1:])]; H = [z0 + max(1, round((top(x) + s.rng.uniform(-.12, .12) - z0) / course)) * course for x in m]
        for i in range(n):
            a, b, h = X[i], X[i + 1], H[i]
            with s.at(0, -t / 2): s.wall(a, b, z0, h, [], look, .55)
            with s.at(0, t / 2, 0, 180): s.wall(-b, -a, z0, h, [], look, .55)
            s.floor(a, b, -t / 2, t / 2, h, look, cell=.5)
            for x, yaw, j, e in ((a, -90, i - 1, 'W'), (b, 90, i + 1, 'E')):
                lo = H[j] if 0 <= j < n else (z0 if e in ends else None)
                if lo is None or lo >= h: continue
                with s.at(x, 0, 0, yaw): s.wall(-t / 2, t / 2, lo, h, [], look, .55)
                if h - lo > .2 and s.rng.uniform() < .8: s.stone((x + (-.02 if e == 'W' else .02), s.rng.uniform(-.18, .18) * t, h - s.rng.uniform(.1, .2)), (s.rng.uniform(.24, .4), t * s.rng.uniform(.4, .75), .24), s.rng.uniform(-8, 8), look=look, rough=.09)
            w = b - a
            for y in (-t * .27, t * .27):                                # the last stones: some gone, some turned
                if s.rng.uniform() < loose: g = s.rng.uniform(.15, .27); s.stone(((a + b) / 2 + s.rng.uniform(-.07, .07), y, h + g * .42), (w * s.rng.uniform(.72, 1.08), t * s.rng.uniform(.4, .58), g), s.rng.uniform(-11, 11), s.rng.uniform(-4, 4, 2), look, .09)
            if hull: s.hull_box(a, b, -t / 2, t / 2, z0, h)

    def coursed(s, x0, x1, z0, top, ops=(), t=.9, band=.34, course=(.22, .34), length=(.36, .82), look=('ashlar', 'dress_a', 'dress_b', 'ashlar'), gone=.25, jut=.022, b=.028, ground=None, hull=1.1):
        """A broken wall of single bevelled stones in two leaves, t thick round the plane y = 0. top(x): where it ends. ops: pointed openings
        (middle, half width, springing, rise) with `band` metres of dressed stone round them (gothic()). ground(x): stones deep under it are left out."""
        r = s.rng; tops = max(top(x) for x in np.linspace(x0, x1, 80)); z = z0; below = [(x0, x1)]
        def reach(o, zz): w, ri = o[1] + band, o[3] + band; q = (zz - o[2]) / ri; return w if q <= 0 else 0. if q >= 1 else w * (1 - q) ** (1 / 1.75)
        def clip(P, p, q):                                               # what lies left of the line p -> q
            side = [(q[0] - p[0]) * (v[1] - p[1]) - (q[1] - p[1]) * (v[0] - p[0]) for v in P]; Q = []
            for i, v in enumerate(P):
                j = (i + 1) % len(P)
                if side[i] >= -1e-9: Q.append(v)
                if side[i] * side[j] < -1e-14: f = side[i] / (side[i] - side[j]); Q.append((v[0] + (P[j][0] - v[0]) * f, v[1] + (P[j][1] - v[1]) * f))
            return Q
        def size(P): return abs(sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1] for i in range(len(P)))) / 2 if len(P) > 2 else 0.
        while z < tops:
            h = r.uniform(*course); zt = z + h; laid = []
            under = below + [(o[0] - q, o[0] + q) for o in ops for q in [reach(o, max(z - .12, o[2]))] if o[2] < z < o[2] + o[3] + band + .12 and q > .1]      # what this course can lie on
            for g in (-1, 1):
                mid = r.uniform(-.06, .06); ya, yb = (-t / 2, mid) if g < 0 else (mid, t / 2); x = x0 - r.uniform(0, .4)
                while x < x1 - .05:
                    L = r.uniform(*length); a, c = max(x, x0), min(x + L, x1); x += L
                    if x1 - c < .18: c = x = x1
                    if c - a < .13: continue
                    mx = (a + c) / 2; end = top(mx)
                    if z + h * .5 > end or (end - zt < .4 and r.uniform() < gone) or (ground and zt < ground(mx) - .35): continue
                    if not any(p <= mx <= q for p, q in under): continue
                    P = [[(a, z), (c, z), (c, zt), (a, zt)]]
                    for o in ops:
                        lo, hi = reach(o, z), reach(o, zt)
                        if lo <= 0: continue
                        P = [q for p in P for q in (clip(p, (o[0] - lo, z), (o[0] - hi, zt)), clip(p, (o[0] + hi, zt), (o[0] + lo, z)))]
                    loose = end - zt < .5
                    for p in P:
                        if size(p) < .022 or max(v[0] for v in p) - min(v[0] for v in p) < .1: continue
                        m = np.mean(p, 0); e = [(m[0] + (v[0] - m[0]) * (1 - .006 / max(abs(v[0] - m[0]), .06)), m[1] + (v[1] - m[1]) * (1 - .006 / max(abs(v[1] - m[1]), .06))) for v in p]; o1, o2 = r.uniform(-jut, jut, 2) * (2.2 if loose else 1.)
                        laid.append((min(v[0] for v in p) - .02, max(v[0] for v in p) + .02)); s.prism(e, ya + (o1 if g < 0 else .0), yb + (0. if g < 0 else o2), look[int(r.integers(len(look)))], axis=(1, 0, 0), skip='', b=b, tone=float(np.clip(r.normal(.5, .12), .2, .8)))
            z = zt; below = laid if not ground or z > max(ground(x) for x in np.linspace(x0, x1, 12)) else [(x0, x1)]
        if hull:
            cuts = sorted({x0, x1, *[c + e * w for c, w, *_ in ops for e in (-1, 1) if x0 < c + e * w < x1]})
            for p, q in zip(cuts, cuts[1:]):
                n = max(1, round((q - p) / hull))
                for i in range(n):
                    a, c = p + (q - p) * i / n, p + (q - p) * (i + 1) / n; m = (a + c) / 2; lo = z0; hi = min(top(m), max(top(a + .02), top(c - .02)))
                    for o in ops:
                        if abs(m - o[0]) < o[1]: far = max(abs(a - o[0]), abs(c - o[0])); lo = o[2] + o[3] * (1 - min(1., far / o[1]) ** 1.75); hi = max(hi, o[2] + o[3] + band * .9 if abs(m - o[0]) < .5 * o[1] else lo + .5)
                    if hi - lo > .15: s.hull_box(a, c, -t / 2, t / 2, lo, hi)

    def gothic(s, o, z0, t=.9, band=.34, inner=.15, cusps=False, keep=None, n=11, look=('dress_a', 'dress_b'), sides=(0, 1)):
        """The dressed stones of a free-standing pointed opening o = (middle, half width, springing, rise): two orders seen from both sides, with rolls."""
        c, w, zs, ri = o; H = dict(x0=c - w, x1=c + w, z0=z0, z1=zs + ri, rise=ri, pointed=True); v = w - inner; I = dict(x0=c - v, x1=c + v, z0=z0, z1=zs + ri - inner, rise=ri - inner, pointed=True)
        for k in sides:
            with s.at(0, 0, 0, 180 * k):
                e = -1 if k else 1; h, i = (dict(q, x0=min(e * q['x0'], e * q['x1']), x1=max(e * q['x0'], e * q['x1'])) for q in (H, I))
                s.ring(h, band, -t / 2 - .035, 0., n, look, 1.04, block=.4, bond=(1.05, .97), keep=keep); s.ring(i, inner + .015, -t * .27, 0., n, look, 1., block=.4, bond=(1., 1.), keep=keep)
                for q, y, r in ((h, -t / 2 - .01, .05), (i, -t * .27, .036)):
                    line = [(x, y, z) for x, z in s.outline(q, 24)]
                    if not keep: s.sweep(line, r, look[0], 7, caps=(False, False))
                for x in (h['x0'] - band / 2, h['x1'] + band / 2): s.box(x - band * .62, x + band * .62, -t / 2 - .085, 0., zs - .17, zs - .02, 'cornice', axis=(1, 0, 0), b=.02, skip='y+')      # impost
        if cusps:
            q = lambda u, d=0.: (c + (v - d) * cos(pi * u), zs + (ri - inner - d) * (1 - abs(cos(pi * u)) ** 1.75))
            for u in (.12, .31, .69, .88): a, m, d = q(u - .075), q(u, .27 * v), q(u + .075); s.prism([a, d, m] if (d[0] - a[0]) * (m[1] - a[1]) - (d[1] - a[1]) * (m[0] - a[0]) > 0 else [a, m, d], -.1, .1, look[0], skip='', b=.018)

    def fence(s, p, q, H=1.12, gap=.19, look='iron', heads=True, rails=(.16, .92), r=.0125, posts=2.1, stays=False):
        """A wrought-iron railing with spear heads between two points on the ground (its line may climb)."""
        p, q = np.asarray(p, float), np.asarray(q, float); L = hypot(*(q - p)[:2]); d = q[2] - p[2]; n = max(2, round(L / gap)); m = max(1, round(L / posts))
        with s.at(p[0], p[1], p[2], math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))):
            for z in rails: s.beam((0, z), (L, z + d), .042, -.012, .012, look, skip='', b=.004)
            for i in range(1, n):
                x = L * i / n; z = d * i / n; t = H + s.rng.uniform(-.012, .012); s.tube((x, 0, z + .05), (x, 0, z + t), r, r, look, 5, (False, False))
                if heads: s.lathe([(0, r * 1.2), (.02, r * 2.5), (.05, r * 2.2), (.15, 0)], look, 4, (x, 0, z + t - .01), caps=(False, False), sharp=.9)
            for i in range(m + 1):
                x = L * i / m; z = d * i / m; s.box(x - .024, x + .024, -.024, .024, z - .08, z + H + .1, look, axis=(0, 0, 1), b=.005); s.lathe([(0, .02), (.02, .042), (.055, .046), (.09, .03), (.12, .0)], look, 8, (x, 0, z + H + .1), caps=(False, False))
                if stays: s.tube((x, .02, z + H * .8), (x, .42, z), .014, .014, look, 5)

    def tracery_rail(s, p, q, H=1.1, bay=.44, look='iron', posts=1):
        """A cast-iron railing of pointed arches with rings over them (paintings 15 to 19)."""
        p, q = np.asarray(p, float), np.asarray(q, float); L = hypot(*(q - p)[:2]); d = q[2] - p[2]; n = max(1, round(L / bay)); w = L / n; r = .013
        with s.at(p[0], p[1], p[2], math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))):
            for z, t in ((.1, .035), (H * .74, .022), (H, .055)): s.beam((0, z), (L, z + d), t, -t * .42, t * .42, look, skip='', b=.005)
            for i in range(n):
                x = w * i; z = d * (i + .5) / n; c = x + w / 2; a = w / 2 - r
                if i: s.box(x - r, x + r, -r, r, d * i / n + .1, d * i / n + H, look, axis=(0, 0, 1), b=0., skip='z+ z-')
                s.sweep([(c + a * cos(pi * u), 0, z + H * .74 - .02 - a * 1.25 + a * 1.25 * (1 - abs(cos(pi * u)) ** 1.75)) for u in np.linspace(0, 1, 9)], .010, look, 5, (False, False)); s.box(c - .009, c + .009, -.009, .009, z + .1, z + H * .74 - .03, look, axis=(0, 0, 1), b=0., skip='z+ z-')
                s.sweep([(c + H * .105 * cos(t), 0, z + H * .87 + H * .105 * sin(t)) for t in np.linspace(0, 2 * pi, 13)[:-1]], .009, look, 5, closed=True)
            for i in range(posts + 1):
                x = L * i / max(posts, 1); z = d * i / max(posts, 1); s.box(x - .035, x + .035, -.035, .035, z - .06, z + H + .06, look, axis=(0, 0, 1), b=.007); s.lathe([(0, .045), (.02, .055), (.04, .03), (.07, .05), (.11, .05), (.16, .022), (.26, 0)], look, 8, (x, 0, z + H + .06), caps=(False, False))

    def girder(s, p, q, h=1.1, w=.26, bay=None, look='iron', rivets=True):
        """A riveted lattice girder with its lower edge from p to q."""
        p, q = np.asarray(p, float), np.asarray(q, float); L = hypot(*(q - p)[:2]); d = q[2] - p[2]; n = max(1, round(L / (bay or h * 1.05))); b = L / n; z = lambda x: d * x / L
        with s.at(p[0], p[1], p[2], math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))):
            for e in (0., h - .05): s.beam((0, e + .025), (L, e + .025 + d), .05, -w / 2, w / 2, look, skip='', b=.006)
            for y in (-w / 2 + .03, w / 2 - .03):
                for e in (.1, h - .1): s.beam((0, e), (L, e + d), .13, y - .012, y + .012, look, skip='', b=.004)
            for i in range(n + 1):
                x = min(max(i * b, .06), L - .06)
                for y in (-w / 2 + .02, w / 2 - .02): s.box(x - .06, x + .06, y - .02, y + .02, z(x) + .04, z(x) + h - .04, look, axis=(0, 0, 1), b=.005)
                if i < n:
                    for y, (a, c) in ((-w / 2 + .055, (.1, h - .1)), (w / 2 - .055, (h - .1, .1))): s.beam((i * b, a + z(i * b)), ((i + 1) * b, c + z((i + 1) * b)), .085, y - .012, y + .012, look, skip='', b=.004)
                if rivets:
                    for e in (.075, .125, h - .125, h - .075):
                        for o in (-.035, .035): s.lathe([(0, .016), (.007, .013), (.011, 0)], 'rust', 6, (x + o, -w / 2 + .015, z(x) + e), (0, -1, 0), caps=(False, False))

    # ---------------------------------------------------------------- paths, stairs and square towers (Step 4b)
    CUBE = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    def rail(s, p, q, w, h, look, up=0., side=0., cut=.003, skip=(), **k):
        """A stone or timber laid along p -> q, w wide, h high, its foot `up` above that line. Its ends stay upright, so a row of them follows a
        slope. side: moves it to the right of the way. skip: 0 bottom, 1 top, 2 right, 3 far end, 4 left, 5 near end."""
        p, q = np.asarray(p, float), np.asarray(q, float); d = q - p; L = max(hypot(d[0], d[1]), 1e-6); n = np.array([d[1], -d[0], 0.]) / L; p, q = p + d / L * cut + n * side, q - d / L * cut + n * side
        s.solid([v + n * g * w / 2 + (0, 0, z) for z in (up, up + h) for v, g in ((p, 1), (q, 1), (q, -1), (p, -1))], s.CUBE, look, axis=d, skip=skip, **k)

    def course(s, p, q, w, h, look, piece=.8, up=0., side=0., snow=0., thick=.07, **k):
        """rail() in stones of about `piece` metres, with snow on them."""
        p, q = np.asarray(p, float), np.asarray(q, float); L = np.linalg.norm(q - p); n = max(1, round(L / piece)); d = (q - p) / n
        for i in range(n): s.rail(p + d * i, p + d * (i + 1), w, h, look, up, side, **k)
        if snow: s.crest(p, q, w * .94, up + h + .002, side, thick, snow)

    def crest(s, p, q, w, up, side=0., thick=.08, cover=.8):
        """Lying snow along the line p -> q (which may slope)."""
        p, q = np.asarray(p, float), np.asarray(q, float); d = q - p; n = np.array([d[1], -d[0], 0.]) / max(hypot(d[0], d[1]), 1e-6); r, l = n * (side + w / 2) + (0, 0, up), n * (side - w / 2) + (0, 0, up)
        s.snow(p + r, q + r, q + l, p + l, thick, cover, max(.07, min(.24, w / 3)), grow=min(.12, w / 3))

    def panel(s, p, q, low, look='Rubble', cell=1.1, tone=.5):
        """A wall face from the line p -> q (which may slope) down to the height `low` (or one for each end), seen from the right of the way."""
        p, q = np.asarray(p, float), np.asarray(q, float); d = q - p; L = hypot(d[0], d[1]); n = np.array([d[1], -d[0], 0.]) / L; lo = np.broadcast_to(np.asarray(low, float), 2); m, uv = s.mapping(np.array([p, q]), n, (d[0], d[1], 0.), look)
        nu, nv = max(1, math.ceil(L / cell)), max(1, math.ceil(max(p[2] - lo[0], q[2] - lo[1]) / cell))
        def at(i, j): u, v = i / nu, j / nv; b = lo[0] + (lo[1] - lo[0]) * u; r = p + d * u; r[2] = b + (r[2] - b) * v; return r
        for i in range(nu):
            for j in range(nv): P = np.array([at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)]); s.face(P, n, uv(P), m, tone)

    def pier(s, x, y, z, yaw=0., w=.46, H=1.25, low=-1.2, cap=.17, over=.075, snow=.85, hull=True, lean=0.):
        """A square post of rough blocks under a thick coping."""
        with s.at(x, y, z, yaw):
            n = max(2, round((H - low) / .28)); h = (H - low) / n; r = w / 2
            for i in range(n):
                a, b, j = low + i * h + .003, low + (i + 1) * h - .003, s.rng.uniform(-.014, .014, 4); c = s.rng.uniform(-.12, .12) * w; k = i % 3
                for q in ([(-r, r, -r, r)] if k == 0 else [(-r, c - .003, -r, r), (c + .003, r, -r, r)] if k == 1 else [(-r, r, -r, c - .003), (-r, r, c + .003, r)]): s.box(q[0] + (j[0] if q[0] == -r else 0), q[1] + (j[1] if q[1] == r else 0), q[2] + (j[2] if q[2] == -r else 0), q[3] + (j[3] if q[3] == r else 0), a, b, ('ashlar', 'dress_a', 'dress_b'), axis=(1, 0, 0) if k != 2 else (0, 1, 0), b=.024, skip='z- z+')
            s.stone((0, 0, H + cap / 2), (w + 2 * over, w + 2 * over, cap), look='coping', rough=.022, b=.045, tilt=(s.rng.uniform(-1, 1) * lean, s.rng.uniform(-1, 1) * lean)); s.loaf(-r, r, -r, r, H + cap + .012, .1, snow)
            if hull: s.hull_box(-r, r, -r, r, low, H + cap)

    def festoon(s, p, q, sag=.26, link=.16, w=.09, r=.0125, look='iron', n=5):
        """A chain that hangs between two points."""
        p, q = np.asarray(p, float), np.asarray(q, float); L = np.linalg.norm(q - p); m = max(3, round((L + 2.7 * sag * sag / L) / (link - 2.4 * r))); a, b = link / 2 - w / 2, w / 2 - r
        P = [p + (q - p) * t - (0, 0, 4 * sag * t * (1 - t)) for t in np.linspace(0, 1, m + 1)]; o = unit(np.cross(q - p, (0, 0, 1.)))
        for i in range(m):
            c, d = (P[i] + P[i + 1]) / 2, unit(P[i + 1] - P[i]); v = o if i % 2 else np.cross(d, o); t = np.linspace(-pi / 2, pi / 2, 4); s.sweep([c + d * (a + b * cos(x)) + v * b * sin(x) for x in t] + [c - d * (a + b * cos(x)) - v * b * sin(x) for x in t], r, look, n, closed=True)

    def way(s, line, half, steps, lift=.034, first=None, last=None, look='Cobble', tread=('tread', 'dress_a'), width=1.05, snow=(.85, .15), deep=.6, cell=.6, rough=.014, nose=.02, across=None):
        """A path along points (x, y, z): paving on the ramps, stone treads on the stairs, mitred at every bend.
        half(i, t): how far it reaches to the left and right of the line at the part t of segment i. steps(i): the steps of segment i (0: a ramp).
        across: one direction (x, y) for every edge between two pieces, in place of the mitres (the widths are measured along it).
        snow: how much lies at the edges and in the middle. Every piece gets its own convex hull. Returns {'L': [...], 'R': [...]}: the edge lines, one
        list of points (on the slope of the stairs, not on their treads) for each segment, for walls and railings."""
        P = np.asarray(line, float); d = np.diff(P, axis=0); L = np.hypot(d[:, 0], d[:, 1]); n = np.stack([d[:, 1], -d[:, 0]], 1) / L[:, None]; m = [np.asarray(first, float) if first is not None else n[0]] + [(a + b) / (1 + a @ b) for a, b in zip(n, n[1:])] + [np.asarray(last, float) if last is not None else n[-1]]
        if across is not None: m = [np.asarray(across, float)] * len(P)
        def at(i, t, o, z=None): q = P[i] + d[i] * t; v = m[i] * (1 - t) + m[i + 1] * t; return np.array([q[0] + o * v[0], q[1] + o * v[1], (q[2] if z is None else z) + lift])
        def share(o, h): return float(np.clip(snow[1] + (snow[0] - snow[1]) * (abs(o) / h) ** 2.2, 0, 1))
        run = 0.; edge = dict(L=[], R=[]); old = s.sf
        for i in range(len(d)):
            k = steps(i); ts = [j / k for j in range(k + 1)] if k else np.linspace(0, 1, max(1, math.ceil(L[i] / 1.25)) + 1); lr = [half(i, t) for t in ts]; dh = d[i][2] / k if k else 0.
            for g, e in ((-1, 'L'), (1, 'R')): edge[e].append([at(i, t, g * h[g > 0]) for t, h in zip(ts, lr)])
            for j, (t, u) in enumerate(zip(ts, ts[1:])):
                (l0, r0), (l1, r1) = lr[j], lr[j + 1]
                if k:                                                    # one step: a few long stones side by side
                    z = P[i][2] + dh * (j + 1); c = max(1, round((l0 + r0) / width)); cut = np.r_[0, np.sort((np.arange(1, c) + s.rng.uniform(-.27, .27, c - 1)) / c), 1.]; e = nose / L[i]
                    for a, b in zip(cut, cut[1:]):
                        o = [(at(i, t - e, -l0 + (l0 + r0) * f, z), at(i, u, -l1 + (l1 + r1) * f, z)) for f in (a, b)]; w = s.rng.uniform(-.005, .004); s.sf = share(-l0 + (l0 + r0) * (a + b) / 2, max(l0, r0)); g = (o[1][0] - o[0][0]) / np.linalg.norm(o[1][0] - o[0][0]) * .003
                        q = [o[0][0] + g, o[1][0] - g, o[1][1] - g, o[0][1] + g]; s.solid([v - (0, 0, abs(dh) + .05) for v in q] + [v + (0, 0, w) for v in q], s.CUBE, tread, axis=o[1][0] - o[0][0], skip=(0, 4), b=.022)
                else:                                                    # paving: a net of points with a little unevenness
                    nu, nv = max(1, math.ceil(L[i] * (u - t) / cell)), max(2, math.ceil((l0 + r0) / cell)); G = np.zeros((nu + 1, nv + 1, 3)); O = np.zeros((nu + 1, nv + 1)); S = np.zeros(nu + 1)
                    for a in range(nu + 1):
                        f = a / nu; q = t + (u - t) * f; l, r = l0 + (l1 - l0) * f, r0 + (r1 - r0) * f; S[a] = run + L[i] * q
                        for b in range(nv + 1): O[a, b] = -l + (l + r) * b / nv; G[a, b] = at(i, q, O[a, b]); G[a, b, 2] += rough * 2 * (fbm(G[a, b, 0] * 1.3, G[a, b, 1] * 1.3, 77) - .5) if 0 < b < nv else 0.
                    N = np.cross(np.gradient(G, axis=1), np.gradient(G, axis=0)) if nu else 0; N = N / np.linalg.norm(N, axis=2)[..., None]
                    for a in range(nu):
                        for b in range(nv): s.sf = share((O[a, b] + O[a, b + 1]) / 2, max(l0, r0)); c = [(a, b), (a, b + 1), (a + 1, b + 1), (a + 1, b)]; s.face(np.array([G[v] for v in c]), np.array([N[v] for v in c]), np.array([(O[v] / TILE[look], S[v[0]] / TILE[look]) for v in c]), look, .5)
                q = [at(i, t, -l0, P[i][2] + dh * (j + 1) if k else None), at(i, t, r0, P[i][2] + dh * (j + 1) if k else None), at(i, u, r1, P[i][2] + dh * (j + 1) if k else None), at(i, u, -l1, P[i][2] + dh * (j + 1) if k else None)]; s.hull(q + [v - (0, 0, deep) for v in q])
            run += L[i]
        s.sf = old; return edge

    def square_head(s, r, z, out=.55, h=1.4, step=.9, low=1., high=2.2, corner=1.3, tall=3., merlon=1.25, gap=1., t=.5, look='Rubble', snow=.9, cell=.6, w=.3, floor='Cobble', gone=()):
        """The head of a square tower, r its half width: a corbel table, a parapet that stands `out`, merlons, and four taller corner blocks.
        gone: corners (0 to 3) whose top has fallen. Returns the height of the parapet's foot."""
        R = r + out; g = h * .56; z1 = z + h
        for k in range(4):
            with s.at(0, 0, 0, 90 * k):
                with s.at(0, -r): s.corbels(-r + .05, r - .05, z, out, h, step, w, look, cell=cell, back=True)
                with s.at(0, -R):
                    for a, b in ((-R, -r + .05), (r - .05, R)): s.wall(a, b, z + g, z1, [], look, cell)
                    c, d = -R + corner, R - corner; n = max(1, round((d - c - gap) / (merlon + gap))); m = (d - c - gap * (n + 1)) / n; s.wall(-R, R, z1, z1 + low, [], look, .7)
                    with s.at(0, t, 0, 180): s.wall(-R + t, R - t, z1, z1 + low, [], look, .7)
                    for i in range(n):
                        a = c + gap + i * (m + gap); b = a + m; q = max(2, round((high - low) / .34)); e = (high - low) / q
                        for j in range(q):
                            v = [a, a + m * s.rng.uniform(.38, .62), b] if j % 2 else [a, b]
                            for x0, x1 in zip(v, v[1:]): s.box(x0 + .003, x1 - .003, -.006 * (j % 2), t + .006 * (j % 2), z1 + low + j * e + .003, z1 + low + (j + 1) * e - .003, ('ashlar', 'dress_a', 'dress_b'), axis=(1, 0, 0), b=.026)
                        s.box(a + .03, b - .03, .03, t - .03, z1 + low - .02, z1 + high + .02, 'dress_b', b=0.)      # no light through the joints
                        s.box(a - .06, b + .06, -.06, t + .06, z1 + high, z1 + high + .14, 'coping', axis=(1, 0, 0), b=.035); s.loaf(a - .03, b + .03, -.03, t + .03, z1 + high + .142, .13, snow)
                    for i in range(n + 1): a = c + i * (m + gap); s.box(a, a + gap, -.04, t + .04, z1 + low, z1 + low + .1, 'coping', axis=(1, 0, 0)); s.loaf(a, a + gap, 0, t, z1 + low + .102, .12, snow)
                P = np.array([(r - .02, -R, z + g), (R, -R, z + g), (R, -r + .02, z + g), (r - .02, -r + .02, z + g)]); u, uv = s.mapping(P, (0, 0, -1), (1, 0, 0), 'dress_a'); s.face(P, (0, 0, -1), uv(P), u, .3)
                with s.at(r - .12, -r + .12, 0, 45):                      # the corbel under the corner stands on the diagonal
                    o = out * 1.36 + .1
                    for j in range(3): a, b = o * j / 3 + .04, o * (j + 1) / 3; lo, hi = z - .12 + (g + .12) * j / 3, z - .12 + (g + .12) * (j + 1) / 3; s.bar([(.1, lo), (-a, lo), (-a - (b - a) * .72, lo + (hi - lo) * .3), (-b, lo + (hi - lo) * .72), (-b, hi), (.1, hi)], -w * .62, w * .62, ('dress_a', 'dress_b'), skip=(7,), b=.016)
                H = tall * (.55 if k in gone else 1.); a, b = R - corner, R; n = max(2, round((H - low) / .36)); e = (H - low) / n; s.box(a + .03, b - .03, -b + .03, -a - .03, z1 + low - .02, z1 + H + .02, 'dress_b', b=0.)
                for j in range(n):                                       # the corner block, in courses
                    v = a + corner * s.rng.uniform(.38, .62); m = j % 3; zz = z1 + low + j * e
                    for q in ([(a, b, -b, -a)] if m == 0 else [(a, v - .003, -b, -a), (v + .003, b, -b, -a)] if m == 1 else [(a, b, -b, -v - .003), (a, b, -v + .003, -a)]): i = .008 * (j % 2); s.box(q[0] - i, q[1] + i, q[2] - i, q[3] + i, zz + .003, zz + e - .003, ('ashlar', 'dress_a', 'dress_b'), axis=(1, 0, 0) if m != 2 else (0, 1, 0), b=.026, skip='z-' if j == 0 else 'z- z+')
                s.block(a, b, -b, -a, z1, z1 + low + .05, look, sides='SENW', top=False, cell=.7, hull=False); s.stone(((a + b) / 2, -(a + b) / 2, z1 + H + .07), (corner + .14, corner + .14, .16), look='coping', rough=.014, b=.04); s.loaf(a, b, -b, -a, z1 + H + .152, .16, snow); s.hull_box(a, b, -b, -a, z1, z1 + H)
        s.floor(-R + t, R - t, -R + t, R - t, z1 + .02, floor, cell=1.1); s.loaf(-R + t, R - t, -R + t, R - t, z1 + .03, .16, .9); return z1

    # ---------------------------------------------------------------- finish
    def arrays(s):
        """Corner arrays, with vertices merged by place."""
        n = [len(f[0]) for f in s.faces]; P = np.vstack([f[0] for f in s.faces]); key = np.round(P * 5000).astype(np.int64); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.ravel()
        return P[first], inv, np.array(n), np.vstack([f[1] for f in s.faces]), np.vstack([f[2] for f in s.faces]), np.vstack([f[3] for f in s.faces]), np.concatenate([f[4] for f in s.faces])

    def bake(s, foot=None, extra=None, inside=None):
        """Vertex colours by ray casts. foot(x, y) -> ground height (local); extra: other Parts that stand in the way of the sky; inside(x, y, z) -> True for sheltered rooms."""
        V, I, n, N, UV, UV1, tone = s.arrays(); st = np.concatenate([[0], np.cumsum(n)]); polys = [I[a:b].tolist() for a, b in zip(st, st[1:])]
        VV, PP = [V], list(polys); base = len(V)
        for o in extra or []:
            v, i, m, *_ = o.arrays(); t = np.concatenate([[0], np.cumsum(m)]); VV.append(v); PP += [(i[a:b] + base).tolist() for a, b in zip(t, t[1:])]; base += len(v)
        tree = BVHTree.FromPolygons(np.vstack(VV).tolist(), PP); P = V[I]; fine = np.where(np.repeat([f[5] == 'Slate' for f in s.faces], n), 9, 40)[:, None]; key = np.round(np.hstack([P * fine, N * 2])).astype(np.int64); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.ravel()
        up = [Vector((sin(t) * cos(a), sin(t) * sin(a), cos(t))) for t, c in ((.0, 1), (.42, 5), (.85, 6)) for a in [2 * pi * (i + .3) / c for i in range(c)]]
        near = [(sin(t) * cos(a), sin(t) * sin(a), cos(t)) for t, c in ((.5, 4), (1.1, 6)) for a in [2 * pi * (i + .2) / c for i in range(c)]]; col = np.zeros((len(first), 3)); hit = tree.ray_cast; gz = np.zeros(len(first)); room = np.zeros(len(first), bool)
        FP, FN = P[first], N[first]; O = (FP + FN * .02 + np.array([0, 0, .004])).tolist(); e = np.cross(FN, np.where((np.abs(FN[:, 2]) < .9)[:, None], (0., 0., 1.), (1., 0., 0.))); e /= np.linalg.norm(e, axis=1)[:, None]; g = np.cross(FN, e); near = np.array(near)
        lim = np.clip((FN[:, 2] - .3) / .45, 0, 1); flat = np.clip(1 - FN[:, 2], 0, 1); up = [tuple(d) for d in up]
        for k0 in range(0, len(first), 4096):
            K = slice(k0, k0 + 4096); D = (e[K, None] * near[None, :, :1] + g[K, None] * near[None, :, 1:2] + FN[K, None] * near[None, :, 2:]).tolist()
            for k, (p, o, dirs) in enumerate(zip(FP[K].tolist(), O[K], D), k0):
                gz[k] = h = foot(p[0], p[1]) if foot else 0.; z = p[2] - h; wet = min(max(1 - z / .9, 0.), 1.) if foot else 0.; sky = 1.
                if inside and inside(*p): sky = 0.; wet = 0.; room[k] = True
                elif lim[k] > 0 or z < 1.5: sky = sum(hit(o, d, 14.)[0] is None for d in up) / len(up)      # only lying snow and damp feet ask for the sky
                occ = 0.
                for d in dirs:
                    r = hit(o, d, 1.1)
                    if r[0] is not None: occ += 1 - r[3] / 1.1
                col[k] = (lim[k] * sky ** 1.5, max(wet, .35 * (1 - sky) * flat[k] * (z < 1.5)), min(1., occ / len(near) * 1.5))
        C = np.empty((len(P), 4)); C[:, :3] = col[inv]; C[:, 3] = tone; s.H = np.where(room[inv], 9., np.clip(P[:, 2] - gz[inv], -2., 9.)) if s.contact else np.full(len(P), 9.)
        for i, f in enumerate(s.faces):
            if f[6] is not None: C[st[i]:st[i + 1]] = f[6]; continue
            Q = f[0]; e = max(np.linalg.norm(Q - np.roll(Q, 1, 0), axis=1)); c = np.zeros(3)
            for k in range(1, len(Q) - 1): c += np.cross(Q[k] - Q[0], Q[k + 1] - Q[0])
            C[st[i]:st[i + 1], 0] *= (f[7] if len(f) > 7 else 1.) * (np.linalg.norm(c) * .5 / max(e, 1e-9) > .02)
        s.C = C; return tree

    def leaks(s, tree=None, rays=6000):
        """Rays from outside must meet a face from its front. A ray that meets a back is a gap when at least 6 of 60 rays within
        about 2 mm of it do the same; fewer is rounding along an edge. Returns gaps, rays that hit something, where."""
        V, I, n, *_ = s.arrays(); st = np.concatenate([[0], np.cumsum(n)]); tree = BVHTree.FromPolygons(V.tolist(), [I[a:b].tolist() for a, b in zip(st, st[1:])]); lo, hi = V.min(0), V.max(0); R = np.linalg.norm(hi - lo); g = np.random.default_rng(5); near = np.random.default_rng(9); bad = []; total = 0
        skip = {i for i, f in enumerate(s.faces) if f[5] in ('Snow', 'Drift', 'Ice', 'Canvas', 'Flame')}
        def back(o, w):                                                  # None: nothing there; else (meets a back, where, slot)
            o, w = Vector(o), Vector(w)
            for _ in range(14):
                p, m, i, dist = tree.ray_cast(o, w, R * 2)
                if p is None or i not in skip: break
                o = p + w * 2e-5
            if p is None or i in skip: return None
            f = s.faces[i]; m = np.cross(f[0][1] - f[0][0], f[0][2] - f[0][0]); return m @ np.array(w) > np.linalg.norm(m) * .02, tuple(round(float(v), 2) for v in p), f[5]
        for _ in range(rays):
            a, e = g.uniform(0, 2 * pi), g.uniform(-.05, 1.1); d = np.array([cos(a) * cos(e), sin(a) * cos(e), sin(e)]); o = np.array([g.uniform(lo[0], hi[0]), g.uniform(lo[1], hi[1]), g.uniform(max(lo[2], -.3), hi[2])]) + d * R; q = back(o, -d)
            if q is None: continue
            total += 1
            if q[0] and sum(bool((z := back(o + near.normal(0, .002, 3), -d)) and z[0]) for _ in range(60)) >= 6: bad.append(q[1:])
        return len(bad), total, bad

    def export(s, folder):
        for o in list(bpy.data.objects): bpy.data.objects.remove(o)
        for m in list(bpy.data.meshes): bpy.data.meshes.remove(m)
        for m in list(bpy.data.materials): bpy.data.materials.remove(m)
        V, I, n, N, UV, UV1, tone = s.arrays(); st = np.concatenate([[0], np.cumsum(n)]); mats = sorted({f[5] for f in s.faces}); mi = {m: i for i, m in enumerate(mats)}
        tri, src, mat = [], [], []                                       # fan triangles: every polygon here is convex
        for i, f in enumerate(s.faces):
            for k in range(1, n[i] - 1): t = (st[i], st[i] + k, st[i] + k + 1); tri.append(t); mat.append(mi[f[5]])
        tri = np.array(tri); mat = np.array(mat); T = I[tri]; ok = (T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2]); area = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1); ok &= area > 1e-7
        key = np.sort(T, axis=1); _, u = np.unique(key, axis=0, return_index=True); uniq = np.zeros(len(T), bool); uniq[u] = True; ok &= uniq; tri, mat, T = tri[ok], mat[ok], T[ok]; L = tri.ravel()
        me = bpy.data.meshes.new(s.name); me.from_pydata(V.tolist(), [], T.tolist())
        for m in mats: me.materials.append(bpy.data.materials.new(m))
        me.polygons.foreach_set('material_index', mat); me.update(); assert len(me.loops) == len(L), (s.name, len(me.loops), len(L))
        pane = np.repeat([f[5] in ('Glass', 'Glow', 'Flame') for f in s.faces], n); UV1 = np.where(pane[:, None], UV1, np.stack([s.H, np.zeros(len(s.H))], 1))
        for name, a in (('UV', UV), ('Pane', UV1)): me.uv_layers.new(name=name).data.foreach_set('uv', a[L].astype('f').ravel())
        me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER').data.foreach_set('color', np.clip(s.C[L], 0, 1).astype('f').ravel())
        me.polygons.foreach_set('use_smooth', np.ones(len(T), bool)); nn = N[L]; nn = nn / np.maximum(np.linalg.norm(nn, axis=1), 1e-9)[:, None]; me.normals_split_custom_set(nn.tolist()); me.update()
        ob = bpy.data.objects.new(s.name, me); bpy.context.scene.collection.objects.link(ob)
        for i, h in enumerate(s.hulls):
            bm = bmesh.new(); [bm.verts.new(p) for p in h]; r = bmesh.ops.convex_hull(bm, input=bm.verts); bmesh.ops.delete(bm, geom=list({g for g in r['geom_interior'] + r['geom_unused'] if isinstance(g, bmesh.types.BMVert)}), context='VERTS')
            m = bpy.data.meshes.new('UCX_%s_%02d' % (s.name, i)); bm.to_mesh(m); bm.free(); bpy.context.scene.collection.objects.link(bpy.data.objects.new(m.name, m))
        f = Path(folder) / (s.name + '.fbx')
        assert bpy.ops.export_scene.fbx(filepath=str(f), object_types={'MESH'}, axis_forward='-Y', axis_up='Z', use_triangles=False, bake_anim=False, mesh_smooth_type='OFF', use_tspace=False, apply_scale_options='FBX_SCALE_UNITS', colors_type='LINEAR') == {'FINISHED'}
        lo, hi = V.min(0), V.max(0)
        return dict(name=s.name, triangles=len(T), hulls=len(s.hulls), slots=mats, size=[round(float(x), 3) for x in hi - lo], low=[round(float(x), 3) for x in lo], high=[round(float(x), 3) for x in hi], lights=s.lights)


# -------------------------------------------------------------------- houses
def door_at(L, g):
    """Where the street comes closest to the floor of a house with a front of L metres; g(x): ground along that front."""
    X = np.linspace(-L / 2 + 1.1, L / 2 - 1.1, 40); return float(X[np.argmin([abs(g(x) - .05) + .05 * abs(x) for x in X])])


def _clear(x, no, lim, far=.85):
    """The place nearest to x, at most far away, outside every span in no. None: there is none."""
    c = [x] + [e for a, b in no for e in (a - .01, b + .01)]; c = [p for p in c if abs(p) <= lim and abs(p - x) <= far and not any(a < p < b for a, b in no)]
    return min(c, key=lambda p: abs(p - x)) if c else None


def house(name, w, d, ground, seed, street=1, hg=3., storeys=(2.7,), ridge='y', pitch=47., infill='Plaster', brace='rake', jetty=.45, limits=(.9, .9, .9, .9), door=None, forge=None, masonry=0.,
          bays=(), oriels=(), dormers=(), balcony=None, awning=None, chimneys=((.2, .3),), lit=.4, snow=.5, arched=True, blind=(), pipe=True, sign=None, studs=14, lantern=True, cheap=False, deep=None, breast=None):
    """One Highland house on its exact plot. Local frame: x east, y north, z 0 at the lot's height; the walls stand on w x d.
    ground(x, y): height of the landscape there. street: +1 east, -1 west. limits: how far anything may stand out to the south, east, north, west.
    ridge 'y': gables to the south and north; 'x': gables to the street. Positions along a wall are metres from its middle, seen from outside.
    bays: (x, half width) gabled bays over the street; oriels: (side, x, half width); dormers: (side, x). blind: sides without windows (a neighbour stands there).
    chimneys: (along the ridge, across it, 'Brick', extra height). breast: (side, x, width, depth, height over the ridge) of a brick chimney outside a wall.
    forge: place of a smith's hearth with its chimney breast on the street front. masonry: height of a second stone storey. pipe: True (at the corner), a place, or False."""
    import highland_props as props
    s = Part(name, seed); R = s.rng; ks = 1 if street > 0 else 3; front = R.uniform; s.slates = s.contact = not cheap
    half = lambda k: (d / 2 if k % 2 == 0 else w / 2); length = lambda k: (w if k % 2 == 0 else d)
    turn = lambda k, dist: _Pair(s.at(0, 0, 0, 90 * k), lambda: s.at(0, -dist))
    def g(k, x, out=.6):
        c, n = [(1, 0), (0, 1), (-1, 0), (0, -1)][k]; q = half(k) + out; return ground(x * c + q * n, x * n - q * c)
    low = min(g(k, x, .2) for k in range(4) for x in np.linspace(-length(k) / 2, length(k) / 2, 9)) - .9; low = min(low, -.6) if deep is None else -deep
    is_lit = lambda: float(R.uniform(.55, 1.)) if R.uniform() < lit else 0.
    fixed = {k: [x + g * (hw - .12) for x, hw in bays for g in (-1, 1) if k == ks] + [x + g * (hw - .16) for q, x, hw in oriels for g in (-1, 1) if q == k] for k in range(4)}
    if balcony and not masonry: m = max(2, round(balcony[2] / 1.7)) + 1; fixed[balcony[0]] += [balcony[1] - balcony[2] / 2 + .08 + (balcony[2] - .16) * i / (m - 1) for i in range(m)]
    below = {}; h1 = hg; hg = hg + masonry; wall_tone = R.uniform(.40, .62); stack = [(forge, .62)] if forge is not None else []       # h1: head of the ground storey; hg: top of all the stone
    # ------------------------------------------------------------ ground storey
    for k in range(4):
        L = length(k); holes = []; solid = [dict(x0=x - 1.02, x1=x + 1.02, kind='forge') for x, _ in stack] if k == ks else []; solid += [dict(x0=breast[1] - breast[2] / 2 - .1, x1=breast[1] + breast[2] / 2 + .1, kind='forge')] if breast and breast[0] == k else []
        if k == ks:
            if door is None: door = door_at(L, lambda x: g(k, x))
            zt = max(g(k, door) + .17, -.1); holes.append(dict(x0=door - .56, x1=door + .56, z0=zt, z1=min(zt + 2.3, h1 - .3), rise=.42, depth=.3, kind='door'))
        if k not in blind or k == ks:
            for x in np.arange(-L / 2 + 1.35, L / 2 - 1.2, 2.05 if k == ks else 3.4):
                x = _clear(float(x + (L - 2.55) % 2.05 / 2 if k == ks else x + .6), [(p - .80, p + .80) for p in fixed[k]], L / 2 - 1., .75)
                if x is None: continue
                gz = max(g(k, x - .5), g(k, x + .5)); z0 = max(.95, gz + 1.0); z1 = min(z0 + 1.3, h1 - .5)
                if abs(x) > L / 2 - 1. or z1 - z0 < .7 or any(h['x0'] - .95 < x < h['x1'] + (1.5 if h['kind'] == 'door' and lantern else .95) for h in holes + solid) or k != ks and R.uniform() < .35: continue
                holes.append(dict(x0=x - .48, x1=x + .48, z0=z0, z1=z1, depth=.24, kind='window'))
            if masonry:                                                  # the second stone storey, with a door on to the balcony
                if balcony and balcony[0] == k: holes.append(dict(x0=balcony[1] - .5, x1=balcony[1] + .5, z0=h1 + .12, z1=h1 + 2.15, depth=.26, kind='window'))
                for x in np.linspace(-L / 2 + 1.25, L / 2 - 1.25, max(2, round(L / 2.5))):
                    if not any(h['x0'] - 1.0 < x < h['x1'] + 1.0 for h in solid + [h for h in holes if h['z0'] >= h1]): holes.append(dict(x0=float(x) - .46, x1=float(x) + .46, z0=h1 + .85, z1=h1 + min(masonry - .35, 2.2), depth=.24, kind='window'))
        below[k] = holes + solid
        with turn(k, half(k)):
            s.wall(-L / 2, L / 2, low, hg, holes, 'Rubble'); s.studs(-L / 2 + .55, L / 2 - .55, max(low, min(g(k, -L / 2), g(k, L / 2), hg - .8) - .1), hg - .3, holes, 0 if cheap else studs)
            if masonry: s.box(-L / 2 - .06, L / 2 + .06, -.09, .05, h1 - .06, h1 + .14, 'cornice', axis=(1, 0, 0), skip='y+'); s.loaf(-L / 2, L / 2, -.085, 0., h1 + .142, .05, .65)
            for h in holes:
                if h['kind'] == 'window': s.window(h, 2, is_lit(), stone=True, transom=.62)
                elif h['kind'] == 'door':
                    s.ring(h, .24, -.045, .1, 9, grow=0.); s.door(h); s.box(h['x0'] - .02, h['x1'] + .02, -.12, h['depth'], h['z0'] - .16, h['z0'], 'tread', axis=(1, 0, 0), skip='y+'); gz = min(g(k, door, 1.), g(k, door, .4))
                    if h['z0'] - .16 - gz > .12: s.steps(door, 1.5, h['z0'] - .16, gz, y=-.1)
                    if lantern: left = any(0 < x - door < 3 for x, _ in stack); props.wall_lantern(s, h['x0'] - .52 if left else h['x1'] + .52, 0., h['z0'] + 1.95)
            for x, _ in stack if k == ks else (): props.smithy(s, x, g(k, x, .9) + .02, hg + sum(storeys) + 2.1)
            if masonry and balcony and balcony[0] == k: _balcony(s, balcony[1], balcony[2], h1)
            n = max(3, round(L / 1.45))                                  # a battered foot that follows the street
            for i in range(n):
                a, b = -L / 2 + L * i / n, -L / 2 + L * (i + 1) / n; z = max(g(k, a), g(k, b), g(k, (a + b) / 2)) + .42; z = min(z, hg - .5); lo = min(g(k, a), g(k, b)) - .5
                parts = [(a, b)]
                for h in holes + solid:
                    if h['kind'] != 'window': parts = [(p, q) for u, v in parts for p, q in ((u, min(v, h['x0'] - .3)), (max(u, h['x1'] + .3), v)) if q - p > .12]
                for p, q in parts:
                    c = max(1, round((z - lo) / .46)); H = (z - lo) / c
                    for e in range(c): s.box(p + .003, q - .003, -.085 - .012 * ((e + i) % 2), .05, lo + e * H + .003, lo + (e + 1) * H - .003, ('plinth', 'dress_a', 'dress_b'), axis=(1, 0, 0), skip='y+')
                    (R.uniform() < .8) and s.loaf(p + .02, q - .02, -.083, .0, z + .002, .05, .6)
    for sx in (-1, 1):
        for sy in (-1, 1): s.quoins(sx * w / 2, sy * d / 2, max(low, ground(sx * (w / 2 + .3), sy * (d / 2 + .3)) - .4), hg, sx, sy)
    s.hull_box(-w / 2, w / 2, -d / 2, d / 2, low, hg)
    # ------------------------------------------------------------ jettied storeys
    lim = list(limits); jet = [min(jetty, l * .45) for l in lim]; jet[(ks + 2) % 4] = min(.12, jet[(ks + 2) % 4])
    ext = lambda k: half(k) + (jet[k] if storeys else 0.); z = hg; X0, X1, Y0, Y1 = -ext(3), ext(1), -ext(0), ext(2); top = hg + sum(storeys)
    bay_side = ks
    for n, h in enumerate(storeys):
        if n: jet[ks] = min(jet[ks] + .16, lim[ks] * .6); X0, X1 = -ext(3), ext(1)
        P = np.array([(X0, Y0, z), (X0, Y1, z), (X1, Y1, z), (X1, Y0, z)]); m, f = s.mapping(P, (0, 0, -1), (0, 1, 0), 'Planks'); s.face(P, (0, 0, -1), f(P), m, .3)
        for k in range(4):
            a, b = [(X0, X1), (Y0, Y1), (-X1, -X0), (-Y1, -Y0)][k]; dist = [-Y0, X1, Y1, -X0][k]; L = b - a; holes = []; mine = [(x, hw) for x, hw in bays] if k == ks else []; ors = [(x, hw) for q, x, hw in oriels if q == k] if n == 0 else []
            if k not in blind:
                step = 2.15; c = max(1, int((L - .9) / step))
                for i in range(c):
                    x = (a + b) / 2 + (i - (c - 1) / 2) * L / (c + .15)
                    if any(abs(x - p) < hw + .85 for p, hw in mine + ors + (stack if k == ks else []) + ([(breast[1], breast[2] / 2)] if breast and breast[0] == k else [])) or x - .7 < a or x + .7 > b: continue
                    holes.append(dict(x0=x - .52, x1=x + .52, z0=z + .95, z1=z + min(h - .42, 2.25), depth=.13, lit=is_lit()))
            with turn(k, dist):
                s.wall(a, b, z, z + h, holes, infill, tone=wall_tone); s.framing(a, b, z, z + h, holes, brace=brace if not cheap else 'rake', seed=n + k, bay=1.35 if not cheap else 1.8)
                for q in holes: s.window(q, 2, q['lit'], arched=arched and n == 0, transom=0 if arched and n == 0 else .68, shutters=(n == 1 and R.uniform() < .3))
                out = jet[k] if n == 0 else .16 if k == ks else 0.
                if out > .08:                                            # joist ends and consoles under the overhang
                    c = max(3, round(L / .58))
                    for i in range(c): x = a + .16 + (L - .32) * i / (c - 1); s.box(x - .075, x + .075, .015, out + .06, z - .2, z + .01, ('beam_a', 'beam_b'), axis=(0, 1, 0), skip='z+' if i in (0, c - 1) else 'y+ z+')
                    if n == 0 and out > .2 and not cheap:
                        HL = (w if k % 2 == 0 else d) / 2 - .1; lamp = any(0 < x - door < 3 for x, _ in stack); at = []
                        no = [(q['x0'] - (.95 if q['kind'] == 'door' and lantern and lamp else .33), q['x1'] + (.95 if q['kind'] == 'door' and lantern and not lamp else .33)) for q in below[k] if q.get('z1', 99.) > hg - .95]
                        no += [(breast[1] - breast[2] / 2 - .1, breast[1] + breast[2] / 2 + .1)] if breast and breast[0] == k else []; no += [(p - .45, p + .45) for p in fixed[k]] + [(p - .32, p + .32) for p in (sign, pipe) if k == ks and p is not None and not isinstance(p, bool)]
                        for x in np.clip(np.linspace(a + .35, b - .35, max(2, round(L / 2.6))), -HL, HL):
                            x = _clear(float(x), no, HL)
                            if x is not None and all(abs(x - q) > .6 for q in at): at.append(x); s.bracket(x, out + .02, z - .2, out + .05, .55, .15)
                for x, hw in ors: _oriel(s, x, hw, z + .28, min(z + h - .1, z + 2.75), .62, infill, is_lit() or (.8 if lit > .3 else 0.))
                if n == 0 and balcony and balcony[0] == k and not masonry: _balcony(s, balcony[1], balcony[2], z)
        s.hull_box(X0, X1, Y0, Y1, z, z + h); z += h
    # ------------------------------------------------------------ roof
    tg = math.tan(radians(pitch)); alongy = ridge == 'y'; hs = (X1 - X0) / 2 if alongy else (Y1 - Y0) / 2; cx, cy = (X0 + X1) / 2, (Y0 + Y1) / 2; rise = hs * tg; L0, L1 = (Y0, Y1) if alongy else (-X1, -X0)
    s_of = lambda k: max(.16, min(.5, lim[k] - (jet[k] if storeys else 0.) - .05))
    # ridge 'x' turns the roof by 90 degrees: its local -y looks east
    ends = (0, 2) if alongy else (1, 3); eaves = (1, 3) if alongy else (2, 0); fr, bk = s_of(ends[0]), s_of(ends[1]); ev = min(s_of(eaves[0]), s_of(eaves[1]), .45)
    base = s.at(cx, 0) if alongy else _Pair(s.at(0, cy, 0, 90), lambda: s.at(0, 0))
    with base:
        s.gable_roof(hs, L0, L1, z, rise, ev, fr, bk, snow, sag=.07, ice=.8 if not cheap else .4, rafters=not cheap)
        with s.at(0): s.hull([(sx * (hs + ev), y, z - ev * tg) for sx in (-1, 1) for y in (L0, L1)] + [(0, y, z + rise + .16) for y in (L0, L1)])
    for k in ends:
        dist = [-Y0, X1, Y1, -X0][k]; mid = [cx, cy, -cx, -cy][k]; hole = dict(x0=-.45, x1=.45, z0=z + .55, z1=z + 1.7, depth=.13) if k not in blind or True else None
        with turn(k, dist):
            with s.at(mid): s.gable_wall(hs, z, rise, infill if k != (ks + 2) % 4 else 'Planks', hole); s.window(hole, 2, is_lit(), transom=.66); _gable_frame(s, hs, z, rise, hole)
    # ------------------------------------------------------------ bays and dormers over the eaves
    for x, hw in bays:
        k = ks; dist = [-Y0, X1, Y1, -X0][k]
        with turn(k, dist): _bay(s, x, hw, hg, z, tg, ev, infill, brace, is_lit, snow, storeys)
    for k, x in dormers:
        dist = [-Y0, X1, Y1, -X0][k]
        with turn(k, dist): _dormer(s, x, .72, .55, z + .55 * tg, tg, is_lit(), snow)
    for u, v, *how in chimneys:                                          # u along the ridge, v across it, in shares of half the plan
        x, y = (cx + v * hs, (Y0 + Y1) / 2 + u * (L1 - L0) / 2) if alongy else ((X0 + X1) / 2 + u * (L1 - L0) / 2, cy + v * hs); _chimney(s, x, y, z + rise * (1 - abs(v)) - 1.1, z + rise + R.uniform(.75, 1.15) + (how[1] if len(how) > 1 else 0.), how[0] if how else 'Rubble')
    if breast:
        k, x, bw, bd, over = breast; e = min(g(k, x + o, .5) for o in (-.8, 0, .8))
        with turn(k, half(k)): _breast(s, x, bw, bd, e - .6, e, hg + (storeys[0] * .45 if storeys else -.2), z + rise + over)
    if awning:
        with turn(ks, half(ks)): _awning(s, awning[0], awning[1], lambda x, o: g(ks, x, o))
    if sign is not None:
        with turn(ks, half(ks)): props.sign(s, sign, g(ks, sign, .6) + 3.15)
    if pipe and not cheap:
        e = (d / 2 - .22) * (1 if street > 0 else -1) if pipe is True else pipe
        with turn(ks, half(ks)): _downpipe(s, e, g(ks, e, .2), hg, jet[ks] if storeys else 0., top)
    s.meta = dict(ridge_m=round(z + rise + .4, 2), door=round(door, 2), eave_m=round(z, 2)); return s


def _downpipe(s, x, gz, hg, j, top):
    """Hopper under the eave, cast pipe with sleeves, swan neck under the jetty and a shoe at the street."""
    r, w = .05, .115; z1 = top - .42; path = [(x, -j - w, z1)] + ([(x, -j - w, hg + .22), (x, -j * .55 - w, hg - .06), (x, -w, hg - .42)] if j > .1 else []) + [(x, -w, gz + .36), (x, -w - .05, gz + .22), (x, -w - .2, gz + .1)]
    s.sweep(path, r, 'iron', 12, tone=.46); s.lathe([(-.02, r + .004), (.0, r + .03), (.16, .115), (.26, .125), (.27, .11)], 'iron', 12, (x, -j - w, z1), caps=(True, True), tone=.44); s.box(x - .1, x + .1, -j - w, -j + .02, z1 + .1, z1 + .2, 'iron', b=.004)
    for y, a, b in ((-j - w, hg + .3, z1 - .3), (-w, gz + .5, hg - .55)):
        n = max(1, round((b - a) / 1.7))
        if b - a < .3: continue
        for i in range(n + 1): z = a + (b - a) * i / n; s.lathe([(0, r + .004), (.0, r + .016), (.075, r + .016), (.075, r + .004)], 'iron', 12, (x, y, z), caps=(False, False), tone=.5); s.box(x - .11, x + .11, y + .035, y + w + .01, z + .02, z + .055, 'iron', b=.004)


class _Pair:
    """Two nested frames in one with."""
    def __init__(s, a, b): s.a, s.b = a, b
    def __enter__(s): s.a.__enter__(); s.c = s.b(); s.c.__enter__()
    def __exit__(s, *e): s.c.__exit__(); s.a.__exit__()


def _gable_frame(s, half, z0, rise, h):
    A = ('beam_a', 'beam_b'); f, b = -.055, .05; k = rise / half; at = lambda z: half - (z - z0) / k; a, lo, hi = h['x1'], h['z0'], h['z1']; top = hi + .12
    s.box(-half + .05, half - .05, f - .02, b, z0 - .02, z0 + .17, 'beam_peg', skip='y+')
    wide = half > 2.6; xs = at(top) - .2
    for g in (-1, 1):
        x = g * (a + .17); s.box(x - .085, x + .085, f, b, z0 + .17, min(top, z0 + (half - a - .3) * k), A, axis=(0, 0, 1), skip='y+ z-')
        if not wide: s.beam((g * (at(z0 + .2) - .55), z0 + .17), (g * (a + .27), z0 + min(rise * .5, 1.7)), .14, f + .01, b)
        else:                                                            # studs under a full collar, raking braces, struts to the rafters over it
            n = max(1, round((xs - a - .5) / 1.15)); w = (xs - a - .17) / n
            for i in range(1, n + 1):
                q = a + .17 + w * i; h1 = min(top, z0 + (half - q) * k - .1)
                if h1 - z0 > .55: s.box(*sorted((g * (q - .08), g * (q + .08))), f, b, z0 + .17, h1, A, axis=(0, 0, 1), skip='y+ z-')
                if i % 2 and h1 - z0 > 1.: s.beam((g * (q - .1), z0 + .2), (g * (q - w + .1), top - .02), .13, f + .012, b)
            r2 = z0 + rise - top; z2 = top + .16 + r2 * .42
            s.beam((g * .1, top + .2), (g * (at(z2) - .3), z2 - .05), .13, f + .012, b)
            if r2 > 2.: s.box(*sorted((g * .08, g * (at(z2) - .16))), f - .002, b, z2, z2 + .14, A, axis=(1, 0, 0), skip='y+')
        s.beam((g * (half - .1), z0 + .02), (g * .02, z0 + rise - .12), .19, f + .004, b)                                                   # rafters flat on the wall
    c = xs if wide else a + .27 + min(.7, at(top) - a - .3); s.box(-c, c, f - .008, b, top, top + .16, 'beam_peg', skip='y+')
    s.box(-.08, .08, f, b, top + .16, z0 + rise - .2, A, axis=(0, 0, 1), skip='y+ z-'); s.box(-a, a, f + .006, b, lo - .26, lo - .1, A, skip='y+')


def _boxwall(s, x, hw, dp, z0, z1, look, hole=None, side=None):
    """Front (at y = -dp) and two cheeks of a box standing out of a wall; returns nothing, windows are the caller's."""
    with s.at(x, -dp): s.wall(-hw, hw, z0, z1, [hole] if hole else [], look)
    for g in (-1, 1):
        P = np.array([(x + g * hw, 0, z0), (x + g * hw, -dp, z0), (x + g * hw, -dp, z1), (x + g * hw, 0, z1)]); P = P if g < 0 else P[::-1]; m, f = s.mapping(P, (g, 0, 0), (0, 1, 0), look); s.face(P, (g, 0, 0), f(P), m, .48)
    P = np.array([(x - hw, -dp, z0), (x - hw, 0, z0), (x + hw, 0, z0), (x + hw, -dp, z0)]); m, f = s.mapping(P, (0, 0, -1), (1, 0, 0), 'Planks'); s.face(P, (0, 0, -1), f(P), m, .3)


def _bay(s, x, hw, z0, ze, tg, ev, infill, brace, is_lit, snow, storeys):
    """A gabled bay over the street, from the first jetty into the roof."""
    dp = ev + .1; zd = ze + .35; rise = hw * max(tg, 1.05); h = dict(x0=-hw * .56, x1=hw * .56, z0=z0 + .85, z1=z0 + min(storeys[0] - .3, 2.45), depth=.13); lit = max(is_lit(), .5 if s.rng.uniform() < .6 else 0.)
    _boxwall(s, x, hw, dp, z0, zd, infill, h); deep = (zd + rise - ze) / tg + .5
    with s.at(x, -dp):
        s.window(h, 3, lit, arched=True, transom=0); hs = [h]
        s.framing(-hw, hw, z0, zd, hs, brace=brace, bay=1.2)
        for g in (-1, 1): s.box(*sorted((g * hw, g * (hw + .05))), -.05, .14, z0, zd, 'beam_a', axis=(0, 0, 1)); s.bracket(g * (hw - .12), .0 + dp, z0, dp + .02, .75, .17)
        s.box(-hw - .04, hw + .04, -.1, .05, z0 - .16, z0 + .1, 'barge', axis=(1, 0, 0)); q = dict(x0=-.36, x1=.36, z0=zd + .4, z1=zd + 1.25, depth=.13)
        s.gable_wall(hw, zd, rise, infill, q); s.window(q, 2, is_lit(), transom=0); _gable_frame(s, hw, zd, rise, q); s.gable_roof(hw, 0, dp + deep, zd, rise, .26, .34, None, snow, sag=0, ice=.8, rafters=False)
    s.hull_box(x - hw, x + hw, -dp, .1, z0, zd)


def _dormer(s, x, hw, back, zb, tg, lit, snow):
    """A small gabled dormer standing on the slope, its front `back` metres behind the wall below."""
    zd = zb + 1.12; rise = hw * 1.12; L = (zd - zb) / tg + .25; deep = (zd + rise - zb) / tg + .4; h = dict(x0=-.43, x1=.43, z0=zb + .22, z1=zd - .1, depth=.12)
    with s.at(x, back):
        s.wall(-hw, hw, zb - .25, zd, [h], 'Planks'); s.window(h, 2, lit, transom=0)
        for g in (-1, 1):
            P = np.array([(g * hw, L, zb - .3), (g * hw, 0, zb - .3), (g * hw, 0, zd), (g * hw, L, zd)]); P = P if g < 0 else P[::-1]; m, f = s.mapping(P, (g, 0, 0), (0, 1, 0), 'Planks'); s.face(P, (g, 0, 0), f(P), m, .45); s.box(*sorted((g * (hw + .02), g * (hw - .13))), -.05, .08, zb - .2, zd, ('beam_a', 'beam_b'), axis=(0, 0, 1))
        s.gable_wall(hw, zd, rise, 'Planks'); s.box(-hw, hw, -.05, .05, zd - .02, zd + .1, 'frame', skip='y+'); s.gable_roof(hw, 0, deep, zd, rise, .2, .24, None, snow + .08, sag=0, ice=.9, rafters=False)


def _oriel(s, x, hw, z0, z1, dp, infill, lit):
    """A box window on carved consoles, with its own small slate roof."""
    zs = z0 + .62; h = dict(x0=-hw + .14, x1=hw - .14, z0=zs, z1=z1 - .12, depth=.12); _boxwall(s, x, hw, dp, z0, z1, 'Planks', h)
    with s.at(x, -dp):
        s.window(h, 3, lit, arched=True, transom=0); n = 3
        for i in range(n): a = -hw + .12 + (2 * hw - .24) * i / n; b = a + (2 * hw - .24) / n; s.box(a + .03, b - .03, -.05, .03, z0 + .15, zs - .14, 'barge', axis=(1, 0, 0), skip='y+')
        for z, t in ((z0 - .06, .2), (zs - .1, .09), (z1 - .1, .16)): s.box(-hw - .06, hw + .06, -.08, dp, z, z + t, 'beam_peg', axis=(1, 0, 0), skip='y+')
        for g in (-1, 1): s.box(*sorted((g * (hw + .035), g * (hw - .12))), -.045, .1, z0, z1, ('beam_a', 'beam_b'), axis=(0, 0, 1))
    for g in (-1, 1): s.bracket(x + g * (hw - .16), 0, z0 - .05, dp + .04, .7, .16)
    a, b = x - hw - .16, x + hw + .16; rz = z1 + .06; s.slope((a, -dp - .2, rz), (b, -dp - .2, rz), (b, .05, rz + .55), (a, .05, rz + .55), sag=0); s.snow((a, -dp - .2, rz), (b, -dp - .2, rz), (b, .05, rz + .55), (a, .05, rz + .55), .1, .72, .16, lip=.4, base=.03); s.icicles((a, -dp - .2, rz), (b, -dp - .2, rz), 12, .3)
    s.box(a, b, -dp - .225, -dp - .16, rz - .1, rz + .045, 'barge', axis=(1, 0, 0))
    P = np.array([(a, -dp - .2, rz - .02), (a, .05, rz - .02), (b, .05, rz - .02), (b, -dp - .2, rz - .02)]); m, f = s.mapping(P, (0, 0, -1), (1, 0, 0), 'Planks'); s.face(P, (0, 0, -1), f(P), m, .3)
    P = np.array([(a, -dp - .2, rz - .018), (b, -dp - .2, rz - .018), (b, .05, rz + .532), (a, .05, rz + .532)]); n = unit((0, -.55, dp + .25)); m, f = s.mapping(P, n, (1, 0, 0), 'Planks'); s.face(P, n, f(P), m, .1)      # a skin under the slates
    for xx, g in ((a, -1), (b, 1)): q = [(xx, -dp - .2, rz - .02), (xx, .05, rz - .02), (xx, .05, rz + .56)]; q = q if g > 0 else q[::-1]; m, f = s.mapping(np.array(q), (g, 0, 0), (0, 1, 0), 'Planks'); s.face(q, (g, 0, 0), f(np.array(q)), m, .3)


def _balcony(s, x, L, z):
    dp = 1.05; A = ('beam_a', 'beam_b'); s.box(x - L / 2, x + L / 2, -dp, .02, z - .02, z + .07, 'siding', axis=(1, 0, 0), skip='y+'); s.hull_box(x - L / 2, x + L / 2, -dp, 0, z - .1, z + 1.05); s.loaf(x - L / 2 + .05, x + L / 2 - .05, -dp + .1, -.1, z + .072, .06, .55)
    s.box(x - L / 2 - .04, x + L / 2 + .04, -dp - .06, -dp + .08, z - .14, z + .06, 'barge', axis=(1, 0, 0))
    for i in range(n := max(2, round(L / 1.7)) + 1): a = x - L / 2 + .08 + (L - .16) * i / (n - 1); s.box(a - .06, a + .06, -dp - .02, -dp + .1, z + .05, z + 1.12, A, axis=(0, 0, 1), skip='z-'); s.bracket(a, .0, z - .02, dp, .85, .14)
    s.box(x - L / 2 - .05, x + L / 2 + .05, -dp - .04, -dp + .12, z + 1.0, z + 1.1, 'frame', axis=(1, 0, 0)); s.loaf(x - L / 2, x + L / 2, -dp - .03, -dp + .11, z + 1.102, .05, .8)
    for i in range(m := round(L / .15)): a = x - L / 2 + .15 + (L - .3) * i / (m - 1); s.box(a - .022, a + .022, -dp + .02, -dp + .062, z + .07, z + 1.0, 'frame', axis=(0, 0, 1), skip='z- z+', b=.006)
    for g in (-1, 1):
        a = x + g * (L / 2 - .06); s.box(a - .05, a + .05, -dp + .1, .0, z + 1.0, z + 1.09, 'frame', axis=(0, 1, 0))
        for i in range(6): y = -dp + .2 + i * .15; s.box(a - .02, a + .02, y - .022, y + .022, z + .07, z + 1.0, 'frame', axis=(0, 0, 1), skip='z- z+', b=.006)


def _chimney(s, x, y, z0, z1, look='Rubble', size=None):
    a, b = size or (s.rng.uniform(.42, .52), s.rng.uniform(.4, .48))
    with s.at(x, y):
        for k in range(4):
            q, r = (a, b) if k % 2 == 0 else (b, a)
            with s.at(0, 0, 0, 90 * k):
                with s.at(0, -r): s.wall(-q, q, z0, z1, [], look, tone=.45)
        if look == 'Brick':                                              # courses that step out, a stone slab, clay pots
            for z, h, o in ((z1 - 1.02, .085, .03), (z1 - .40, .13, .035), (z1 - .27, .13, .075), (z1 - .14, .14, .115)): s.box(-a - o, a + o, -b - o, b + o, z, z + h, 'Brick', b=.012, tone=.5)
            s.box(-a - .16, a + .16, -b - .16, b + .16, z1, z1 + .09, 'dress_b', b=.02); n = max(2, round(2 * a / .42))
            for i in range(n): h = s.rng.uniform(.34, .56); s.lathe([(0, .15), (.06, .155), (.09, .125), (h - .12, .105), (h - .1, .135), (h - .03, .14), (h, .12), (h, .09), (h - .2, .08)], 'Brick', 12, (-a + a * (2 * i + 1) / n, 0, z1 + .09), tone=.42)
            s.loaf(-a - .14, a + .14, -b - .14, b + .14, z1 + .092, .07, .8); s.hull_box(-a, a, -b, b, z0, z1 + .3); return
        for sx in (-1, 1):
            for sy in (-1, 1): s.quoins(sx * a, sy * b, z0, z1, sx, sy, out=.02, H=.3, long=.34, short=.2)
        s.box(-a - .09, a + .09, -b - .09, b + .09, z1 - .42, z1 - .3, 'dress_a'); s.box(-a - .08, a + .08, -b - .08, b + .08, z1, z1 + .13, 'cornice'); s.box(-a - .14, a + .14, -b - .14, b + .14, z1 + .13, z1 + .24, 'dress_b')
        for g in (-1, 1): s.lathe([(0, .15), (.08, .15), (.1, .12), (.44, .1), (.47, .13), (.54, .13)], 'rust', 10, (g * a * .5, 0, z1 + .24), tone=.35)
        s.loaf(-a - .12, a + .12, -b - .12, b + .12, z1 + .242, .09, .85); s.hull_box(-a, a, -b, b, z0, z1 + .3)


def _breast(s, x, w, dp, low, foot, zs, top):
    """A brick chimney breast on the outside of a wall (painting 12): stone foot, broad shaft, stepped shoulders, a stack over the ridge."""
    h = w / 2; q = h * .6; d2 = min(dp, .84); ledge = .95
    with s.at(x, 0):
        with s.at(0, -dp): s.wall(-h, h, low, zs, [], 'Brick', tone=.5)
        for g in (-1, 1):
            with s.at(g * h, 0, 0, 90 * g): s.wall(*sorted((-g * dp, 0.)), low, zs, [], 'Brick', tone=.48)
        n = max(1, round((foot + .75 - low) / .3)); H = (foot + .75 - low) / n      # rough stones round its foot
        for i in range(n):
            for c, e in zip(cut := [-h - .07, s.rng.uniform(-.3, .3) * h, h + .07], cut[1:]): s.box(c + .003, e - .003, -dp - .075 - .012 * (i % 2), .05, low + i * H + .003, low + (i + 1) * H - .003, ('ashlar', 'dress_a', 'dress_b'), axis=(1, 0, 0), skip='y+', b=.03)
        s.loaf(-h - .05, h + .05, -dp - .07, -dp + .02, low + n * H + .002, .06, .7)
        for i in range(4):                                               # the shoulders: four steps of brick under stone slabs
            a, b = h - (h - q) * i / 4, zs + ledge * i / 4; s.box(-a, a, -dp, .0, b, b + ledge / 4 + .01, 'Brick', b=.012, tone=.5, skip='y+ z-')
            for g in (-1, 1): s.box(*sorted((g * (a + .045), g * (a - (h - q) / 4 - .02))), -dp - .045, .0, b + ledge / 4, b + ledge / 4 + .055, 'dress_b', b=.014, skip='y+'); s.loaf(*sorted((g * (a + .03), g * (a - (h - q) / 4))), -dp - .02, .0, b + ledge / 4 + .057, .055, .85)
        _chimney(s, 0, -dp + d2 / 2, zs + ledge, top, 'Brick', (q, d2 / 2)); s.hull_box(-h, h, -dp, 0, low, zs + .3)


def _awning(s, x, L, g, dp=1.75):
    """Ragged canvas on poles in front of a shop."""
    A = ('beam_a', 'beam_b'); z = g(x, .1) + 2.85; nu, nv = 10, 6; P = np.empty((nu + 1, nv + 1, 3)); sd = int(s.rng.integers(9999))
    for i in range(nu + 1):
        for j in range(nv + 1): u, v = i / nu, j / nv; P[i, j] = (x + (u - .5) * L, -v * dp - (.12 * value_noise(u * 6, 1, sd) if j == nv else 0), z - .62 * v - .16 * sin(pi * v) * (.6 + .4 * sin(pi * u * 2) ** 2) - .05 * sin(u * pi * 4) * v)
    G = np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)); G /= np.linalg.norm(G, axis=2)[..., None]; G *= np.sign(G[..., 2:3])
    for i in range(nu):
        for j in range(nv):
            k = [(i, j + 1), (i + 1, j + 1), (i + 1, j), (i, j)]; uv = [(P[t][0], t[1] / nv * 2) for t in k]; s.face([P[t] for t in k], [G[t] for t in k], uv, 'Canvas', .5); s.face([P[t] - (0, 0, .012) for t in k[::-1]], [-G[t] for t in k[::-1]], uv[::-1], 'Canvas', .35)
    for t in (-.47, .47):
        px = x + t * L; e = z - .66; s.tube((px, -dp + .04, g(px, dp) - .15), (px + t * .1, -dp + .06, e + .12), .045, .038, 'beam_a', 7); s.tube((px, 0, z - .06), (px, -dp, e), .03, .03, 'beam_b', 6)
    s.tube((x - L / 2, -dp + .03, z - .64), (x + L / 2, -dp + .03, z - .64), .032, .032, 'beam_a', 7); s.snow((x - L / 2 + .1, -dp * .55, z - .47), (x + L / 2 - .1, -dp * .55, z - .47), (x + L / 2 - .1, -.05, z - .01), (x - L / 2 + .1, -.05, z - .01), .07, .6, .16)
