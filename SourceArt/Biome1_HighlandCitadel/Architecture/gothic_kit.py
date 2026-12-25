"""Alpine Gothic pieces on top of highland_kit.py, for the citadel and the throne hall (Phase 4c): mouldings, clustered piers, ribbed vaults,
tracery, rose windows, crocketed pinnacles and gables, flying buttresses, pierced parapets, the great door.

import gothic_kit adds them to Part as methods. Same frame and rules as the kit: x right, y away, z up; a wall lies in y = 0 and is seen from -y.
Every arch of the biome is z = springing + rise * (1 - |x / half|^1.75); f(t) below. Shapes that repeat are drawn in whole arrays (quads()), so a
nave with thousands of stones still builds in a minute.
"""
import math
from math import cos, sin, pi, radians, hypot, tan, atan2, degrees
import numpy as np
from highland_kit import Part, STRIP, TILE, TRIM, unit, fbm

DRESS = ('dress_a', 'dress_b'); ASH = ('ashlar', 'dress_a', 'dress_b'); Z = np.array((0, 0, 1.))


def f(t): return 1 - np.minimum(np.abs(t), 1.) ** 1.75


def arch(c, w, zs, r, n=24, e=0.):
    """Points (x, z) of a pointed arch from its right springing over the top to the left one; e: that far outside it."""
    u = np.linspace(0, 1, n + 1); return np.stack([c + (w + e) * np.cos(pi * u), zs + (r + e) * f(np.cos(pi * u))], 1)


def on(p, y=0.): p = np.asarray(p, float); return np.stack([p[:, 0], np.full(len(p), float(y)), p[:, 1]], 1)      # (x, z) -> (x, y, z)


# -------------------------------------------------------------------- arrays
def quads(s, P, N, UV, mat, tone):
    """Many faces at once: P, N (n, 4, 3), UV (n, 4, 2), one tone or one per face."""
    P = np.array(P, float).reshape(-1, 4, 3); N = np.array(np.broadcast_to(N, P.shape), float); UV = np.array(UV, float).reshape(-1, 4, 2); R, T = s.M[-1][:3, :3], s.M[-1][:3, 3]; P = P @ R.T + T; N = N @ R.T
    c = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]) + np.cross(P[:, 2] - P[:, 0], P[:, 3] - P[:, 0]); g = (c * N.sum(1)).sum(1) < 0
    P[g], N[g], UV[g] = P[g][:, ::-1], N[g][:, ::-1], UV[g][:, ::-1]; tone = np.broadcast_to(tone, len(P)); big = np.linalg.norm(c, axis=1) > 1e-7; same = np.linalg.norm(P - np.roll(P, -1, 1), axis=2) < 1e-6; o = np.zeros((4, 2))
    for i in np.nonzero(big)[0]:
        if same[i].any(): k = ~same[i]; s.faces.append((P[i][k], N[i][k], UV[i][k], o[k], np.full(int(k.sum()), float(tone[i])), mat, None, s.sf))
        else: s.faces.append((P[i], N[i], UV[i], o, np.full(4, float(tone[i])), mat, None, s.sf))


def outline_uv(look, Q, closed):
    """The outline with extra points where a strip has to turn back, its V, and the material. A strip is as wide as its texture; wider outlines run back and forth over it."""
    Q = np.asarray(Q, float); W = np.vstack([Q, Q[:1]]) if closed else Q; c = np.r_[0, np.cumsum(np.linalg.norm(np.diff(W, axis=0), axis=1))]
    if look not in STRIP: return W, c / TILE[look], look
    mat, v0, _, H = STRIP[look]; L = H - .012
    if c[-1] <= L: return W, 1 - (v0 + (.006 + (L - c[-1]) / 2 + c) / 4), mat
    if closed: L = c[-1] / (2 * math.ceil(c[-1] / 2 / L))
    cut = [k * L for k in range(1, int(c[-1] / L + 1)) if np.abs(c - k * L).min() > 1e-6]; t = np.sort(np.r_[c, cut]); W = np.stack([np.interp(t, c, W[:, k]) for k in range(2)], 1); m = (t / L) % 2; return W, 1 - (v0 + (.006 + L * (1 - np.abs(1 - m))) / 4), mat


def _split(E, hard, closed):
    """Normals at both ends of every edge of an outline: shared where the edges meet softly. E: unit edge normals."""
    A, B = E.copy(), E.copy(); k = len(E)
    for i in range(k):
        j = (i + 1) % k
        if (closed or i + 1 < k) and E[i] @ E[j] > hard: m = E[i] + E[j]; m = m / np.linalg.norm(m); B[i] = m; A[j] = m
    return A, B


def mold(s, path, prof, look='dress_a', side=(0, 1, 0), out=None, closed=False, stones=0, tone=None, hard=.55, ends=False, joint=.006, loop=True):
    """A moulding: the outline prof [(across, out), ...] drawn along path. side: the direction `across`; out: a direction that `out` has to follow at the
    middle of the path (default: away from the middle of the path). loop: the outline is closed. stones: how many stones it is cut into."""
    p = np.asarray(path, float); look = look[s.rng.integers(len(look))] if isinstance(look, (list, tuple)) else look; c0 = p.mean(0)
    if closed: p = np.vstack([p, p[:1]])
    d = np.diff(p, axis=0); L = np.linalg.norm(d, axis=1); d = d[L > 1e-9]; p = p[np.r_[True, L > 1e-9]]; L = L[L > 1e-9]; d = d / L[:, None]; run = np.r_[0, np.cumsum(L)]; B = np.asarray(side, float)
    def frame(t): b = B - t * (B @ t); b = b / np.linalg.norm(b); return b, np.cross(b, t)
    k = len(d); i = k // 2; b, n = frame(d[i]); w = np.asarray(out, float) if out is not None else (p[i] + p[i + 1]) / 2 - (c0 if closed else (p[0] + p[-1]) / 2 - 1e-3 * n); B = B if n @ w >= 0 else -B
    F = [frame(t) for t in d]; pos, nb, nn, scale, seg = [], [], [], [], []                               # rings; a sharp bend gets its ring twice, once for each side
    for i in range(k + 1):
        a, c = (i - 1) % k if (i or closed) else 0, i % k if (i < k or closed) else k - 1; g = float(d[a] @ d[c]); m = unit(F[a][1] + F[c][1]); q = min(1 / max(m @ F[a][1], .3), 2.4)
        if g > .9: pos.append(p[i]); nb.append(F[c][0]); nn.append(m * q); scale.append(m); seg.append(run[i])
        else:
            for u in ((a, c) if 0 < i < k else (c,) if i == 0 else (a,)): pos.append(p[i]); nb.append(F[u][0]); nn.append(m * q); scale.append(F[u][1]); seg.append(run[i])
    pos, nb, nn, sm, seg = (np.array(v) for v in (pos, nb, nn, scale, seg)); inset = np.zeros(len(pos)); piece = np.zeros(len(pos))
    if stones:
        e = np.linspace(0, run[-1], stones + 1); h = min(.012, run[-1] / stones / 5); at = np.sort(np.r_[seg, *[(v, v) for v in e[1:-1]], *[(v - h, v + h) for v in e[1:-1]], h, run[-1] - h]); keep = np.r_[True, (np.diff(at) > 1e-6) | np.isin(at[1:], e) | np.isin(at[1:], seg)]; at = at[keep]
        lift = lambda V: np.stack([np.interp(at, seg + np.arange(len(seg)) * 1e-9, V[:, j]) for j in range(3)], 1); pos, nb, nn, sm = lift(pos), lift(nb), lift(nn), lift(sm); sm /= np.linalg.norm(sm, axis=1)[:, None]; inset = np.where(np.abs(at[:, None] - e).min(1) < 1e-7, joint, 0.); seg = at
    W, V, mat = outline_uv(look, prof, loop); E = np.diff(W, axis=0); E = E / np.maximum(np.linalg.norm(E, axis=1), 1e-9)[:, None]; area = float(np.sum(W[:-1, 0] * W[1:, 1] - W[1:, 0] * W[:-1, 1]) + (0 if loop else W[-1, 0] * W[0, 1] - W[0, 0] * W[-1, 1])); E = np.stack([E[:, 1], -E[:, 0]], 1) * (1 if area > 0 else -1); A, C = _split(E, hard, loop)
    G = A.copy(); G = np.vstack([A, C[-1:]]); G[1:-1] = [unit(x + y) for x, y in zip(C[:-1], A[1:])]
    R = pos[:, None] + (W[None, :, 0] - inset[:, None] * G[None, :, 0])[..., None] * nb[:, None] + (W[None, :, 1] - inset[:, None] * G[None, :, 1])[..., None] * nn[:, None]; r = np.arange(len(pos) - 1); r = r[np.diff(seg) > 1e-7]; j = np.arange(len(W) - 1); I, J = (v.ravel() for v in np.meshgrid(r, j, indexing='ij'))
    nor = lambda X, q, m: X[m][:, :1] * nb[q] + X[m][:, 1:] * sm[q]; o = s.rng.uniform(0, 4); e = 4. if look in STRIP else TILE[look]; u = (seg + o) / e
    if stones: number = np.clip(np.searchsorted(np.linspace(0, run[-1], stones + 1), (seg[I] + seg[I + 1]) / 2) - 1, 0, stones - 1); tn = s.rng.uniform(.36, .64, stones)[number]; off = s.rng.uniform(0, 1, stones)[number]
    else: tn = np.full(len(I), s.rng.uniform(.42, .58) if tone is None else tone); off = np.zeros(len(I))
    quads(s, np.stack([R[I, J], R[I, J + 1], R[I + 1, J + 1], R[I + 1, J]], 1), np.stack([nor(A, I, J), nor(C, I, J), nor(C, I + 1, J), nor(A, I + 1, J)], 1), np.stack([np.stack([u[I] + off, V[J]], 1), np.stack([u[I] + off, V[J + 1]], 1), np.stack([u[I + 1] + off, V[J + 1]], 1), np.stack([u[I + 1] + off, V[J]], 1)], 1), mat, tn)
    if ends:
        for q, t in ((0, -d[0]), (-1, d[-1])): P = R[q][:-1] if loop else R[q]; m, uv = s.mapping(P, t, B, look); s.face(P, t, uv(P), m, .5)


# profiles: (across, out); `out` points away from the opening, so an arch moulding hangs at out < 0
def rib(w=.26, d=.28, r=.07, n=6):
    """A vault rib: a square body, a hollow, and a roll at the bottom."""
    a = np.radians(np.linspace(-35, -145, n + 1)); half = [(w / 2, .03), (w / 2, -d * .34), (w / 2 - .02, -d * .42), (w * .3, -d * .52), (w * .24, -d * .6)]
    return half + [(r * cos(x) * 1.05, -d + r + r * sin(x)) for x in a] + [(-x, y) for x, y in reversed(half)]


def roll(r=.06, n=8): return [(r * cos(a), r * sin(a)) for a in np.linspace(0, 2 * pi, n + 1)[:-1]]


def bar(w=.12, d=.24): return [(-d / 2, -w * .16), (-d * .18, -w / 2), (d * .3, -w / 2), (d / 2, -w * .3), (d / 2, w * .3), (d * .3, w / 2), (-d * .18, w / 2), (-d / 2, w * .16)]


HOOD = [(-.13, .0), (-.15, .05), (-.1, .13), (.05, .17), (.05, -.02), (-.06, -.02)]


# -------------------------------------------------------------------- clustered piers
def cluster(core, shafts=(), tol=.004, sides=0, turn=0.):
    """The plan of a pier: a round (or `sides`-sided) core with shafts (angle in degrees, distance, radius) round it, as one closed outline."""
    t = np.linspace(0, 2 * pi, 1441)[:-1]; r = np.full(len(t), core, float)
    if sides: a = (t - radians(turn)) % (2 * pi / sides) - pi / sides; r = core / np.cos(a)
    for a, d, q in shafts: a = t - radians(a); g = q * q - (d * np.sin(a)) ** 2; k = (g > 0) & (np.cos(a) > 0); r[k] = np.maximum(r[k], d * np.cos(a[k]) + np.sqrt(g[k]))
    P = np.stack([r * np.cos(t), r * np.sin(t)], 1); keep = {0}; stack = [(0, 720), (720, 1440)]
    while stack:                                                         # leave out points that lie on a line between their neighbours
        a, b = stack.pop(); q = P[np.arange(a, b + 1) % 1440]; u = q[-1] - q[0]; l = np.linalg.norm(u); w = q - q[0]; e = np.abs(u[0] * w[:, 1] - u[1] * w[:, 0]) / l if l > 1e-9 else np.linalg.norm(w, axis=1); i = int(e.argmax())
        if e[i] > tol: stack += [(a, a + i), (a + i, b)]
        else: keep |= {a % 1440, b % 1440}
    return P[sorted(keep)]


def grown(Q, e):
    """The outline moved out by e, its sharp hollows filled a little."""
    d = np.roll(Q, -1, 0) - Q; n = np.stack([d[:, 1], -d[:, 0]], 1) / np.maximum(np.linalg.norm(d, axis=1), 1e-9)[:, None]; m = n + np.roll(n, 1, 0); m /= np.maximum((m * m).sum(1), .9)[:, None]; return Q + 2 * m * e


def pillar(s, x, y, Q, rings, look=DRESS, drum=0., hard=.55, top=False, bottom=False, tone=None):
    """A shaft with the plan Q: rings = [(height, how far the outline is moved out), ...]. drum: the height of its stones between two rings further apart than that."""
    rr = []; tones = []
    for (z0, e0), (z1, e1) in zip(rings, rings[1:]):
        m = max(1, round((z1 - z0) / drum)) if drum and z1 - z0 > drum * 1.4 else 1; t = s.rng.uniform(.4, .6, m)
        for i in range(m):
            a, b = z0 + (z1 - z0) * i / m, z0 + (z1 - z0) * (i + 1) / m; q = lambda z: e0 + (e1 - e0) * (z - z0) / max(z1 - z0, 1e-9)
            if m == 1: rr.append(((a, e0), (b, e1))); tones.append(t[i])
            else: g = .009; rr += [((a, q(a) - .006 * (i > 0)), (a + g, q(a + g))), ((a + g, q(a + g)), (b - g, q(b - g))), ((b - g, q(b - g)), (b, q(b) - .006 * (i < m - 1)))]; tones += [t[i]] * 3
    if tone is not None: tones = [tone] * len(rr)
    look = look[s.rng.integers(len(look))] if isinstance(look, (list, tuple)) else look; W, V, mat = outline_uv(look, Q, True); E = np.diff(W, axis=0); E = np.stack([E[:, 1], -E[:, 0]], 1) / np.maximum(np.linalg.norm(E, axis=1), 1e-9)[:, None]; A, C = _split(E, hard, True)
    G = np.vstack([A, A[:1]]); G[1:-1] = [(a + b) / max((a + b) @ (a + b), .9) * 2 for a, b in zip(C[:-1], A[1:])]; G[0] = G[-1] = (C[-1] + A[0]) / max((C[-1] + A[0]) @ (C[-1] + A[0]), .9) * 2; j = np.arange(len(E)); o = s.rng.uniform(0, 4); e = 4. if look in STRIP else TILE[look]; sl = []
    for (z0, e0), (z1, e1) in rr: v = np.array((z1 - z0, -(e1 - e0))); sl.append(v / max(np.linalg.norm(v), 1e-9))
    run = 0.
    for i, ((z0, e0), (z1, e1)) in enumerate(rr):
        a = sl[i] + (sl[i - 1] if i and sl[i] @ sl[i - 1] > .6 else 0); b = sl[i] + (sl[i + 1] if i + 1 < len(rr) and sl[i] @ sl[i + 1] > .6 else 0); a, b = unit(a), unit(b); l = hypot(z1 - z0, e1 - e0); lo, hi = W + G * e0, W + G * e1
        P = np.stack([np.c_[lo[j], np.full(len(j), z0)], np.c_[lo[j + 1], np.full(len(j), z0)], np.c_[hi[j + 1], np.full(len(j), z1)], np.c_[hi[j], np.full(len(j), z1)]], 1) + (x, y, 0); n = lambda X, q: np.c_[X * q[0], np.full(len(X), q[1])]
        quads(s, P, np.stack([n(A, a), n(C, a), n(C, b), n(A, b)], 1), np.stack([np.stack([np.full(len(j), (run + o) / e), V[j]], 1), np.stack([np.full(len(j), (run + o) / e), V[j + 1]], 1), np.stack([np.full(len(j), (run + l + o) / e), V[j + 1]], 1), np.stack([np.full(len(j), (run + l + o) / e), V[j]], 1)], 1), mat, tones[i]); run += l
    for flag, (z, q), g in ((bottom, rings[0], -1), (top, rings[-1], 1)):
        if flag:
            R = W[:-1] + G[:-1] * q; m, uv = s.mapping(np.c_[R, np.full(len(R), z)] + (x, y, 0), (0, 0, g), (1, 0, 0), look); c = R.mean(0)
            for a, b in zip(R, np.roll(R, -1, 0)): P = np.array([(*c, z), (*a, z), (*b, z)]) + (x, y, 0); s.face(P, (0, 0, g), uv(P), m, .5)


def foot(z, k=1.): return [(z, .17 * k), (z + .2 * k, .17 * k), (z + .23 * k, .135 * k), (z + .46 * k, .135 * k), (z + .5 * k, .1 * k), (z + .54 * k, .12 * k), (z + .6 * k, .115 * k), (z + .64 * k, .06 * k), (z + .69 * k, .05 * k), (z + .74 * k, .075 * k), (z + .79 * k, .06 * k), (z + .84 * k, 0.)]


def head(z, k=1.): return [(z - .86 * k, 0.), (z - .84 * k, .035 * k), (z - .79 * k, .035 * k), (z - .77 * k, .008 * k), (z - .5 * k, .03 * k), (z - .3 * k, .085 * k), (z - .2 * k, .14 * k), (z - .19 * k, .185 * k), (z - .13 * k, .2 * k), (z - .06 * k, .2 * k), (z - .05 * k, .165 * k), (z, .165 * k)]


def crocket(s, p, out, size=.2, up=(0, 0, 1), look='dress_a'):
    """A curled leaf on an edge or a capital."""
    o = unit(out); u = np.asarray(up, float); u = unit(u - o * (u @ o)); p = np.asarray(p, float); s.sweep([p - o * .12 * size, p + o * .34 * size + u * .08 * size, p + o * .74 * size + u * .4 * size, p + o * .88 * size + u * .8 * size, p + o * .6 * size + u * 1.0 * size], np.array((.32, .22, .19, .3, .15)) * size, look, 5, caps=(False, True), tone=float(s.rng.uniform(.45, .7)))


def leaves(s, x, y, Q, z, k=1., n=None, size=.2):
    """Two rows of curled leaves round the bell of a head()."""
    c = np.linalg.norm(np.roll(Q, -1, 0) - Q, axis=1); t = np.r_[0, np.cumsum(c)]; W = np.vstack([Q, Q[:1]]); n = n or max(6, round(t[-1] / (size * 1.25)))
    for row, (zz, e, q) in enumerate(((z - .6 * k, .02 * k, .85), (z - .4 * k, .06 * k, 1.))):
        for i in range(n):
            a = (i + .5 * row) / n * t[-1]; p = np.array([np.interp(a, t, W[:, j]) for j in (0, 1)]); g = np.array([np.interp((a + .03) % t[-1], t, W[:, j]) for j in (0, 1)]) - [np.interp((a - .03) % t[-1], t, W[:, j]) for j in (0, 1)]; o = unit((g[1], -g[0])); r = np.linalg.norm(p); o = unit(o + .8 * p / r); crocket(s, (x + p[0] + o[0] * e, y + p[1] + o[1] * e, zz), (*o, 0.), size * q)


def column(s, x, y, z0, z1, Q, k=1., look=DRESS, drum=.7, carved=True, hull=True, bases=True, size=None):
    """A pier with its plan Q: moulded foot, shaft in drums, leaf capital under the springing z1."""
    r = float(np.linalg.norm(Q, axis=1).max()); s.pillar(x, y, Q, (foot(z0, k) if bases else [(z0, 0.)]) + head(z1, k), look, drum)
    if bases: g = r + .24 * k; s.box(x - g, x + g, y - g, y + g, z0 - .12, z0 + .1 * k, 'plinth', b=.03)
    if carved: s.leaves(x, y, Q, z1, k, size=size or .2 * k)
    if hull: q = r * .93; s.hull([(x + q * cos(a) / cos(pi / 8), y + q * sin(a) / cos(pi / 8), z) for a in np.radians(np.arange(8) * 45 + 22.5) for z in (z0 - .1, z1)])


QUAD = [(a, .36, .15) for a in (0, 90, 180, 270)] + [(a, .36, .085) for a in (45, 135, 225, 315)]        # four strong shafts, four slim ones


# -------------------------------------------------------------------- vaults
def vault(s, x0, x1, y0, y1, zs, rise, ribs=(.26, .28, .07), edges='', edge=(.42, .34, .085), look='Vault', n=9, cell=.8, tone=.5, boss=.3, lift=0., wall_ribs=None):
    """One bay of a ribbed vault: two pointed tunnels that cross. edges: sides (S E N W) that get a heavy arch of their own; wall_ribs: slim ones there."""
    a, b, cx, cy = (x1 - x0) / 2, (y1 - y0) / 2, (x0 + x1) / 2, (y0 + y1) / 2; t = np.linspace(-1, 1, 2 * n + 1)
    for along, (p, q) in enumerate(((a, b), (b, a))):                    # p: half span of the tunnel, q: half its length
        X = t * p; H = zs + rise * f(t); ds = np.r_[0, np.cumsum(np.hypot(np.diff(X), np.diff(H)))] - 0.; G = -1.75 * rise * np.abs(t) ** .75 * np.sign(t) / p; m = max(1, math.ceil(q / cell))
        for g in (-1, 1):
            Y = lambda i, j: g * q * (np.abs(t[i]) + (1 - np.abs(t[i])) * j / m); i, j = (v.ravel() for v in np.meshgrid(np.arange(2 * n), np.arange(m), indexing='ij')); mk = lambda i, j: np.stack([X[i], Y(i, j), H[i] + lift], 1); nk = lambda i: np.stack([G[i], 0 * G[i], -np.ones(len(i))], 1) / np.sqrt(1 + G[i] ** 2)[:, None]
            P = np.stack([mk(i, j), mk(i + 1, j), mk(i + 1, j + 1), mk(i, j + 1)], 1); N = np.stack([nk(i), nk(i + 1), nk(i + 1), nk(i)], 1); UV = np.stack([np.stack([Y(k, l), ds[k]], 1) for k, l in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))], 1) / TILE[look]
            if along: P = np.stack([-P[..., 1], P[..., 0], P[..., 2]], -1); N = np.stack([-N[..., 1], N[..., 0], N[..., 2]], -1)
            row = s.rng.uniform(tone - .1, tone + .1, 2 * n)[i]; quads(s, P + (cx, cy, 0), N, UV, look, row)
    T = np.linspace(-1, 1, 25)
    if ribs:
        for g in (-1, 1): s.mold(np.stack([cx + a * T, cy + g * b * T, zs + rise * f(T)], 1), rib(*ribs), DRESS, side=unit((-g * b, a, 0)), out=Z, stones=max(6, round(hypot(a, b) * 2.6)))
        if boss: s.lathe([(-.1, 0), (-.08, boss * .5), (-.02, boss * .62), (.05, boss * .95), (.14, boss), (.2, boss * .8), (.3, boss * .7)], 'dress_a', 14, (cx, cy, zs + rise - ribs[1] - .02), sharp=.8); [crocket(s, (cx + boss * .75 * cos(v), cy + boss * .75 * sin(v), zs + rise - ribs[1] + .1), (cos(v), sin(v), 0), boss * .7, (0, 0, -1)) for v in np.arange(8) * pi / 4]
    for k, (e, o) in enumerate((('S', (cx, y0, 0)), ('E', (x1, cy, 90)), ('N', (cx, y1, 180)), ('W', (x0, cy, 270)))):
        q = edge if e in edges else wall_ribs if wall_ribs else None
        if not q: continue
        w = a if k % 2 == 0 else b
        with s.at(o[0], o[1], 0, o[2]): s.mold(np.stack([w * T, 0 * T, zs + rise * f(T)], 1), rib(*q), DRESS, stones=max(8, round(w * 4.4)), out=Z)


def arcade(s, c, w, z0, zs, r, t=.9, look=DRESS, stones=None, hood=True, soffit=True, both=True, d=.2):
    """The mouldings of an open arch in a wall t thick (the wall itself: wall() with the same opening): an order on each face, a soffit rib, hoods."""
    n = stones or max(9, round((w + r) * 2.4) | 1)
    for k in ((0, 1) if both else (0,)):
        with s.at(0, 0, 0, 180 * k):
            e = -1 if k else 1; p = on(arch(e * c, w, zs, r, 26), 0.)
            s.mold(p, [(-t / 2 - .02, .3), (-t / 2 - .02, .05), (-t / 2 + .03, -.01), (-t / 2 + .1, -.03), (-t / 2 + .15, .02), (-t / 2 + .2, -.03), (-t / 2 + .27, -.02), (-t / 2 + .27, .3)], look, stones=n)
            if hood: s.mold(on(arch(e * c, w, zs, r, 26, .3)), [(b - t / 2 - .03, q) for b, q in HOOD], look, stones=n, ends=True)
    if soffit: s.mold(on(arch(c, w, zs, r, 26)), rib(t - .56 if t > .8 else .3, d, min(.075, d * .4)), look, stones=n)


def opening(c, w, z0, zs, r, depth=.5, floor=False): return dict(x0=c - w, x1=c + w, z0=z0, z1=zs + r, rise=r, pointed=True, depth=depth, floor=floor)


# -------------------------------------------------------------------- windows
def foil(k, r, turn=0., d=.52, q=.47):
    """A closed outline of k round leaves in a circle of radius r."""
    return cluster(r * .2, [(turn + 360 * i / k, r * d, r * q) for i in range(k)], tol=r * .012)


def tracery(s, h, lights=2, y=0., w=.13, d=.24, sill=True, look='dress_b', foils=True, sub=True):
    """Stone bars in the pointed opening h, in the plane y: 1 to 4 lights with cusped heads, circles with leaves over them."""
    c, W, r = (h['x0'] + h['x1']) / 2, (h['x1'] - h['x0']) / 2, h['rise']; zs, z0 = h['z1'] - r, h['z0']; m = bar(w, d); thin = bar(w * .72, d * .72)
    if sub: s.mold(on(arch(c, W - w * .4, zs, r - w * .4, 26), y), m, look); [s.box(*sorted((c + g * W, c + g * (W - w * .9))), y - d * .5, y + d * .5, z0, zs, look, axis=(0, 0, 1), b=.02, skip='z- z+') for g in (-1, 1)]
    if lights == 1:
        if foils: _head(s, c, W - w * .5, zs, r - w * .5, y, thin, look)
        return
    if lights == 4:
        v = W / 2; q = r * .56; low = zs - r * .3
        for g in (-1, 1): e = dict(x0=c + g * v - v, x1=c + g * v + v, z0=z0, z1=low + q, rise=q); s.mold(on(arch(c + g * v, v - w * .2, low, q - w * .2, 22), y), m, look); tracery(s, e, 2, y, w * .8, d * .85, look=look, foils=foils, sub=False)
        s.pillar(c, y, np.array(m)[::-1, ::-1], [(z0, 0), (low, 0)], look); heads = [(c + g * v, v, low, q) for g in (-1, 1)]
    else:
        v = W / lights; q = min(r * .62, v * 1.7); low = zs - (.12 * r if lights == 2 else .2 * r); heads = []
        for i in range(lights):
            x = c - W + v * (2 * i + 1); up = .3 * r if lights == 3 and i == 1 else 0.; heads.append((x, v, low + up, q)); s.mold(on(arch(x, v - w * .1, low + up, q, 18), y), thin, look)
            if foils: _head(s, x, v - w * .5, low + up, q - w * .4, y, bar(w * .5, d * .5), look)
            if i: s.pillar(x - v, y, np.array(m)[::-1, ::-1], [(z0, 0), (low + (.3 * r if lights == 3 else 0.), 0)], look)
    A = arch(c, W - w, zs, r - w, 160); D = np.concatenate([arch(x, v + w * .2, l, q + w * .2, 90) for x, v, l, q in heads]); rows = [0.] if lights != 3 else [-.5 * W, .5 * W]
    for dx in rows:                                                      # the largest circle that fits between the heads and the arch
        best = max(((min(np.hypot(*(A - (c + dx, zz)).T).min(), np.hypot(*(D - (c + dx, zz)).T).min()), zz) for zz in np.linspace(zs - .2 * r, zs + r, 120) if abs(dx) < (W - w) * max(1e-6, 1 - (zz - zs) / (r - w)) ** (1 / 1.75) or zz < zs), default=(0, 0)); R, zz = best
        if R < .16: continue
        a = np.linspace(0, 2 * pi, 33)[:-1]; s.mold(np.stack([c + dx + (R + w * .1) * np.cos(a), 0 * a + y, zz + (R + w * .1) * np.sin(a)], 1), m if lights == 4 else thin, look, closed=True)
        if foils: k = 6 if lights == 4 else 4; Q = foil(k, R - w * .3, 90 if k == 6 else 45); s.mold(np.stack([c + dx + Q[:, 0], 0 * Q[:, 0] + y, zz + Q[:, 1]], 1), bar(w * .55, d * .55), look, closed=True)


def _head(s, c, w, zs, r, y, m, look):
    """The cusps in the head of a light: a trefoil arch inside the pointed one."""
    q = [(c + w * x, zs + r * z) for x, z in ((1, -.12), (.93, .12), (.72, .3), (.42, .34), (.5, .52), (.42, .72), (.2, .88), (0, .97), (-.2, .88), (-.42, .72), (-.5, .52), (-.42, .34), (-.72, .3), (-.93, .12), (-1, -.12))]; s.mold(on(q, y), m, look, hard=.4)


def great_window(s, c, w, z0, zs, r, lights=2, lit=0., depth=.62, frost=None, jambs=True, hood=True, out=.03, shafts=True, look='dress_b'):
    """Everything in and round a traceried window; returns the opening for wall(). The reveal is `depth` deep, the glass lies behind the bars."""
    h = opening(c, w, z0, zs, r, depth); y = depth - .2; s.glass(c - w, c + w, z0, zs + r, depth, lit, s.rng.uniform(.15, .5) if frost is None else frost); tracery(s, h, lights, y, min(.15, .05 + w * .055), .26, look=look)
    if jambs: s.ring(h, .34, -out, .1, max(11, round((w + r) * 2.6) | 1), key=1.06, block=.42, bond=(1.25, .8)); s.mold(on(arch(c, w, zs, r, 26), .16), [(-.1, .02), (-.1, -.03), (-.04, -.085), (.03, -.07), (.08, 0), (.08, .02)], DRESS, loop=True)
    if shafts:
        for g in (-1, 1): s.lathe([(z0, .12), (z0 + .16, .12), (z0 + .2, .085), (z0 + .26, .1), (z0 + .32, .062), (zs - .36, .062), (zs - .33, .085), (zs - .3, .062), (zs - .12, .1), (zs - .02, .13), (zs, .13)], DRESS, 10, (c + g * (w - .05), .16, 0), sharp=.8)
    if hood: s.mold(on(arch(c, w, zs, r, 26, .36)), [(b - out, q) for b, q in HOOD], DRESS, stones=max(9, round((w + r) * 1.8)), ends=True)
    s.bar([(depth * .9, z0 - .28), (-.13, z0 - .28), (-.17, z0 - .16), (depth * .9, z0 + .05)], c - w - .12, c + w + .12, 'sill', skip=(5,)); s.loaf(c - w, c + w, -.14, .24, z0 - .12, .1, .8); return h


def rose(s, c, z, R, y=0., n=12, w=.15, d=.28, look='dress_b'):
    """A wheel window: ring of stones, petals with round heads, a small wheel in the middle."""
    a = np.linspace(0, 2 * pi, 65)[:-1]; ring = lambda q: np.stack([c + q * np.cos(a), 0 * a + y, z + q * np.sin(a)], 1)
    s.mold(ring(R), [(-d * .5 - .05, .36), (-d * .5 - .09, .28), (-d * .5 - .02, .1), (-d * .4, .02), (-d * .2, -.05), (d * .2, -.05), (d * .4, .02), (d * .4, .36)], DRESS, closed=True, stones=28); s.mold(ring(R * .34), bar(w, d), look, closed=True); k = 2 * pi / n; g = R * sin(k / 2) * .84
    for i in range(n):
        t = i * k; o = np.array((cos(t), sin(t))); q = R * .84 - g * .2; line = lambda p: np.stack([c + p[:, 0], 0 * p[:, 0] + y, z + p[:, 1]], 1)
        u = np.linspace(-pi / 2, pi / 2, 11); v = t + k / 2; O = np.array((cos(v), sin(v))); E = np.array((-O[1], O[0])); s.sweep(line(np.stack([o * R * .34, o * q])), w * .42, look, 6, caps=(False, False))
        s.mold(line(O * (q * .985) + np.cos(u)[:, None] * O * (R - q) * .9 + np.sin(u)[:, None] * E * g * 1.12), bar(w * .7, d * .7), look); Q = foil(3, g * .46, degrees(v)); s.mold(line(Q + O * (q + (R - q) * .12)), bar(w * .42, d * .45), look, closed=True)
    Q = foil(6, R * .3); s.mold(np.stack([c + Q[:, 0], 0 * Q[:, 0] + y, z + Q[:, 1]], 1), bar(w * .6, d * .6), look, closed=True)


# -------------------------------------------------------------------- roofline
def edge_leaves(s, a, b, out, step=.55, size=.22, up=(0, 0, 1), first=.6):
    """Crockets along the edge a -> b."""
    a, b = np.asarray(a, float), np.asarray(b, float); L = np.linalg.norm(b - a); n = max(1, round((L - first) / step))
    for i in range(n): crocket(s, a + (b - a) * (first * .6 + i * step) / L, out, size * (1 - .35 * i / n), up)


def finial(s, x, y, z, k=1., snow=True):
    """A stone fleuron: a stem, two crowns of leaves, a bud."""
    s.lathe([(-.1 * k, .1 * k), (0, .085 * k), (.12 * k, .07 * k), (.16 * k, .12 * k), (.2 * k, .075 * k), (.5 * k, .055 * k), (.56 * k, .1 * k), (.62 * k, .06 * k), (.82 * k, .05 * k), (.9 * k, .085 * k), (1. * k, .07 * k), (1.12 * k, 0)], 'dress_a', 8, (x, y, z), sharp=.8)
    for zz, q, o in ((.2, .3, 0), (.58, .22, pi / 4)): [crocket(s, (x + .05 * k * cos(a + o), y + .05 * k * sin(a + o), z + zz * k), (cos(a + o), sin(a + o), 0), q * k) for a in np.arange(4) * pi / 2]


def pinnacle(s, x, y, z, w=.9, shaft=2.4, tip=3.4, yaw=0., leaf=.2, blind=True, hull=False):
    """A square pinnacle: panelled shaft, four gablets, a crocketed spirelet and its finial."""
    with s.at(x, y, 0, yaw):
        h = w / 2; n = max(1, round(shaft / .55))
        for j in range(n): e = .008 * (j % 2); s.box(-h - e, h + e, -h - e, h + e, z + shaft * j / n + .003, z + shaft * (j + 1) / n - .003, ASH, axis=(1, 0, 0), skip='z- z+' if 0 < j < n - 1 else 'z-', b=.03)
        top = z + shaft; g = w * .95
        for k in range(4):
            with s.at(0, 0, 0, 90 * k):
                if blind: a = h * .56; s.mold(np.vstack([[(a, -h, z + .25)], on(arch(0, a, top - a * 1.9, a * 1.5, 12), -h), [(-a, -h, z + .25)]]), [(-.05, -.02), (-.05, .05), (.03, .075), (.03, -.02)], 'dress_b')
                s.prism([(-h - .05, top - .02), (h + .05, top - .02), (0, top + g)], -h - .05, -h * .3, 'dress_a', skip='back', b=.02)
                for e in (-1, 1): s.beam((e * (h + .09), top - .03), (0, top + g + .1), .11, -h - .1, -h * .3, 'coping', skip='', b=.02)
                crocket(s, (0, -h - .02, top + g + .06), (0, -1, .4), leaf * 1.1)
        b = h * .9; s.box(-b, b, -b, b, top - .1, top + .25, 'dress_b', skip='z- z+'); m = 4; q = lambda i: (top + .25 + tip * i / m, b * (1 - .93 * i / m))
        for i in range(m):
            (za, ra), (zb, rb) = q(i), q(i + 1); s.solid([(-ra, -ra, za), (ra, -ra, za), (ra, ra, za), (-ra, ra, za), (-rb, -rb, zb), (rb, -rb, zb), (rb, rb, zb), (-rb, rb, zb)], [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], ASH, axis=(1, 0, 0), skip=(0, 1), b=.02)
        for sx, sy in ((1, 1), (1, -1), (-1, 1), (-1, -1)): s.edge_leaves((sx * b, sy * b, top + .3), (sx * b * .09, sy * b * .09, top + .25 + tip), (sx, sy, 0), max(.3, tip / 7), leaf, first=.5)
        s.finial(0, 0, top + .2 + tip, .75 * w / .9)
        if hull: s.hull_box(-h, h, -h, h, z, top)


def coped_gable(s, w, z0, rise, y0=-.1, y1=.35, look='dress_a', leaf=.3, step=.75, wide=.34, cross=1.3, kneeler=True, snow=.8):
    """The stone edge of a steep gable over a wall in y = 0: coping in stones, kneelers, crockets, a finial. w: half its width at z0."""
    L = hypot(w, rise); n = max(2, round(L / .9)); d = np.array((-w, rise)) / L
    for g in (-1, 1):
        for i in range(n): a = np.array((w, z0)) + d * L * i / n; b = a + d * L / n; s.beam((g * a[0], a[1]), (g * b[0], b[1]), wide, y0, y1, ('coping', 'dress_a'), skip='', b=.03)
        q = np.array((d[1], -d[0])) * wide / 2; e = [(g * (w + q[0] * 1.), y0 + .02, z0 + -q[1] * -1.), (g * (w + q[0]), y1 - .02, z0 + q[1]), (g * q[0] * .3, y1 - .02, z0 + rise + q[1]), (g * q[0] * .3, y0 + .02, z0 + rise + q[1])]
        if snow: s.snow(*(e if g > 0 else [e[1], e[0], e[3], e[2]]), .11, snow, .2)
        s.edge_leaves((g * (w + wide * .45), (y0 + y1) / 2, z0 + .2), (g * .1, (y0 + y1) / 2, z0 + rise + .1), (g * rise, 0, w), step, leaf, first=.7)
        if kneeler: s.box(*sorted((g * (w - .3), g * (w + .42))), y0 - .06, y1 + .04, z0 - .42, z0 + .12, 'cornice', b=.04)
    s.finial(0, (y0 + y1) / 2, z0 + rise + .1, cross)


def flyer(s, p, q, t=.7, bulge=.2, thick=.62, n=9, ring=.42, look=ASH, snow=.8, deep=.55, hull=False):
    """A flying buttress in the plane y = 0 from the pier p = (x, z) up to the wall q: a ring of voussoirs, masonry over it, a sloped coping."""
    p, q = np.asarray(p, float), np.asarray(q, float); c = q - p; L = np.linalg.norm(c); d = c / L; m = np.array((-d[1], d[0])) * (1 if d[0] > 0 else -1); u = np.linspace(0, 1, n + 1); low = p + c * u[:, None] + m * (4 * bulge * L * u * (1 - u))[:, None]
    top0 = p + m * (bulge * L + ring * .6 + thick); X = low[:, 0]; T = top0[1] + (X - top0[0]) * d[1] / d[0]; sg = 1 if d[0] > 0 else -1
    s.mold(on(low), [(-t / 2 - .03, 0), (-t / 2 - .03, ring), (t / 2 + .03, ring), (t / 2 + .03, 0), (t * .2, -.07), (-t * .2, -.07)], DRESS, out=(*(m * 1.)[:1], 0, m[1]), stones=n, hard=.9, ends=True)
    k = low + m * ring * .7
    for i in range(n): a = [(k[i][0], k[i][1]), (k[i + 1][0], k[i + 1][1]), (X[i + 1], T[i + 1]), (X[i], T[i])]; a = a if sg > 0 else a[::-1]; s.prism(a, -t / 2, t / 2, look, skip='', b=.02, axis=(d[0], 0, d[1]))
    a, b = np.array((X[0] - sg * .1, T[0])), np.array((X[-1] + sg * .1, T[-1])); r = max(2, round(L / .9)); v = [a + (b - a) * i / r for i in range(r + 1)]
    for i, j in zip(v, v[1:]): s.beam(i + (0, .07), j + (0, .07), .17, -t / 2 - .1, t / 2 + .1, 'coping', skip='', b=.03)
    if snow: g = t / 2 + .06; s.snow((a[0], -g * sg, a[1] + .19), (a[0], g * sg, a[1] + .19), (b[0], g * sg, b[1] + .19), (b[0], -g * sg, b[1] + .19), .13, snow, .22)
    if hull: s.hull([(x, y, z) for x, z in ((X[0], T[0]), (X[-1], T[-1]), tuple(low[-1]), tuple(low[0])) for y in (-t / 2, t / 2)])


def parapet(s, x0, x1, z, H=1.15, t=.3, bay=.95, kind='quatre', snow=.85, both=True, look='dress_b', hull=False):
    """A pierced stone parapet: rows of leaves in circles (quatre) or small pointed arches, between a plinth and a coping, its outer face near y = 0."""
    n = max(1, round((x1 - x0) / bay)); b = (x1 - x0) / n; y = t / 2; low, hi = z + .18, z + H - .16
    for i in range(n):
        a = x0 + i * b; c = a + b / 2
        if kind == 'quatre':
            R = min(b, hi - low) / 2 - .02; m = (low + hi) / 2; th = np.linspace(0, 2 * pi, 25)[:-1]; s.mold(np.stack([c + R * np.cos(th), 0 * th + y, m + R * np.sin(th)], 1), bar(.09, t * .8), look, closed=True); Q = foil(4, R - .04, 45); s.mold(np.stack([c + Q[:, 0], 0 * Q[:, 0] + y, m + Q[:, 1]], 1), bar(.05, t * .5), look, closed=True)
        else: r = b * .5 - .05; s.mold(np.vstack([[(c + r, y, low - .02)], on(arch(c, r, hi - r * 1.5, r * 1.4, 10), y), [(c - r, y, low - .02)]]), bar(.09, t * .8), look)
        s.box(a - .05, a + .05, y - t * .42, y + t * .42, low - .02, hi + .02, look, axis=(0, 0, 1), skip='z- z+', b=.015)
    s.box(x1 - .05, x1 + .05, y - t * .42, y + t * .42, low - .02, hi + .02, look, axis=(0, 0, 1), skip='z- z+', b=.015); m = max(1, round((x1 - x0) / 1.1))
    for i in range(m): a, c = x0 + (x1 - x0) * i / m, x0 + (x1 - x0) * (i + 1) / m; s.box(a + .003, c - .003, y - t * .62, y + t * .62, z, low, 'plinth', axis=(1, 0, 0), skip='z-'); s.box(a + .003, c - .003, y - t * .72, y + t * .72, hi, z + H, 'coping', axis=(1, 0, 0)); s.loaf(a, c, y - t * .6, y + t * .6, z + H + .002, .12, snow)
    if hull: s.hull_box(x0, x1, 0, t, z, z + H)


def roof(s, x0, x1, e, a, side=1, lift=.06, snow=.55, cell=.62, over=.25):
    """One slope of slate along x: e = (y, z) at the eave, a = (y, z) at the top."""
    A, B = (x0, e[0], e[1]), (x1, e[0], e[1]); C, D = (x1, a[0], a[1]), (x0, a[0], a[1]); q = (A, B, C, D) if side > 0 else (B, A, D, C); s.slope(*q, lift=lift, sag=.03, seg=cell)
    if snow: s.snow(*q, thick=.13, cover=snow, cell=.4, lip=.5, base=.03)


# -------------------------------------------------------------------- the great door
def great_door(s, w, z0, zs, r, y=0., planks=.27, straps=4, gap=.012):
    """Two closed oak leaves in a pointed opening (half width w): planks, a carved frame with small tracery, iron straps with curled ends, studs."""
    top = lambda x: zs + r * float(f(x / w)); A = arch(0, w, zs, r, 40)
    for g in (-1, 1):
        n = max(3, round((w - gap) / planks)); X = np.linspace(gap, w, n + 1)
        for a, b in zip(X, X[1:]):
            q = [(a, z0 + .02), (b - .004, z0 + .02), (b - .004, max(z0 + .1, top(min(b, w * .999)))), (a, top(a))]; q = q if g > 0 else [(-x, z) for x, z in q][::-1]; s.prism(q, y, y + .12, ('beam_a', 'beam_b'), axis=(0, 0, 1), skip='back', b=.014)      # one oak plank from sill to arch: the door strip of the trim sheet holds short boards side by side
        fr = 'frame'; s.box(*sorted((g * gap, g * .2)), y - .06, y + .02, z0 + .02, top(.1) - .06, fr, axis=(0, 0, 1), skip='y+'); s.box(*sorted((g * (w - .2), g * w)), y - .06, y + .02, z0 + .02, zs + .1, fr, axis=(0, 0, 1), skip='y+')
        for z in (z0 + .02, z0 + 1.2, z0 + (zs - z0) * .62): s.box(*sorted((g * .2, g * (w - .2))), y - .055, y + .02, z, z + .22, fr, axis=(1, 0, 0), skip='y+')
        c = g * (w + .0) / 2; v = (w - .4) / 2                          # blind tracery in the upper field
        for e in (-.5, .5): s.mold(np.vstack([[(c + (e + .5) * v, y - .01, z0 + (zs - z0) * .62 + .22)], on(arch(c + e * v, v * .5, zs - .35, v * .75, 12), y - .01), [(c + (e - .5) * v, y - .01, z0 + (zs - z0) * .62 + .22)]]), [(-.045, -.03), (-.045, .03), (.02, .045), (.02, -.045)], fr)
        for i in range(straps):
            z = z0 + .55 + (zs - z0 - .5) * i / max(1, straps - 1) if straps > 1 else z0 + 1.; L = w * .8; s.box(*sorted((g * (w - .02), g * (w - L))), y - .085, y - .045, z - .055, z + .055, 'strap', axis=(1, 0, 0), b=.008)
            for k in np.arange(.12, L - .1, .24): s.lathe([(0, .032), (.02, .026), (.034, 0)], 'iron', 6, (g * (w - k), y - .083, z), (0, -1, 0), caps=(False, False))
            for u in (-1, 1): t = np.linspace(0, 1.25 * pi, 9); q = .13; s.sweep([(g * (w - L + .02 - q * sin(a) * .9), y - .066, z + u * (q - q * cos(a)) * (1 - .25 * a / pi)) for a in t], np.linspace(.024, .011, 9), 'iron', 6)
            s.lathe([(-.09, .03), (.09, .03)], 'iron', 8, (g * (w - .02), y - .08, z))
    s.mold(on(A[2:-2], y - .02), [(-.05, -.16), (-.05, .02), (.05, .02), (.05, -.16)], 'frame'); s.box(-.05, .05, y - .1, y - .04, z0 + .02, zs + r - .15, 'frame', axis=(0, 0, 1), b=.02)


for _k in (quads, mold, pillar, crocket, leaves, column, vault, arcade, tracery, great_window, rose, edge_leaves, finial, pinnacle, coped_gable, flyer, parapet, roof, great_door):
    if not hasattr(Part, _k.__name__): setattr(Part, _k.__name__, _k)

# -------------------------------------------------------------------- walls with two faces, tunnels, flagstones
def twin(s, x0, x1, z0, z1, holes, t=.9, look='Rubble', back=None, cell=1.1, top=True, ends='WE', hull=True, reveal=None):
    """A wall t thick behind the plane y = 0 with the same openings on both sides."""
    s.wall(x0, x1, z0, z1, [dict(h, depth=t) for h in holes], look, cell, reveal=reveal)
    with s.at(0, t, 0, 180): s.wall(-x1, -x0, z0, z1, [dict(h, x0=-h['x1'], x1=-h['x0'], depth=0) for h in holes], back or look, cell)
    if top: s.floor(x0, x1, 0, t, z1, look)
    for e, x, a in (('W', x0, -90), ('E', x1, 90)):
        if e in ends:
            with s.at(x, t / 2, 0, a): s.wall(-t / 2, t / 2, z0, z1, [], look, cell)
    if hull: s.wall_hulls(x0, x1, z0, z1, holes, 0, t)


def wall_hulls(s, x0, x1, z0, z1, holes, y0, y1):
    """Collision of a wall with openings: the parts beside, under and over them."""
    H = sorted(holes, key=lambda h: h['x0']); a = x0
    for h in H:
        if h['x0'] - a > .02: s.hull_box(a, h['x0'], y0, y1, z0, z1)
        if h['z0'] - z0 > .05: s.hull_box(h['x0'], h['x1'], y0, y1, z0, h['z0'])
        r = h.get('rise', 0.); c = (h['x0'] + h['x1']) / 2; w = (h['x1'] - h['x0']) / 2; zs = h['z1'] - r
        if z1 - h['z1'] > .02: s.hull_box(h['x0'], h['x1'], y0, y1, h['z1'], z1)
        if r:
            for g in (-1, 1): s.hull([(c + g * w * u, y, zs + r * v) for u, v in ((1, 0), (1, 1), (.42, 1), (.62, .56)) for y in (y0, y1)])
        a = h['x1']
    if x1 - a > .02: s.hull_box(a, x1, y0, y1, z0, z1)


def tunnel(s, w, y0, y1, zs, r, z0=0., look='Rubble', vault_='Vault', ribs=(.3, .26, .075), every=1.6, cell=.9, floor=None, plinth=True, hull=.5):
    """The inside of a passage along y with a pointed vault, w half its width."""
    for g in (-1, 1):
        with s.at(g * w, (y0 + y1) / 2, 0, -90 * g): L = (y1 - y0) / 2; s.wall(-L, L, z0, zs, [], look, cell); s.belt(-L, L, zs - .13, .15, .09, 'cornice', .8, 0.)
        if plinth: s.box(*sorted((g * w, g * (w - .1))), y0, y1, z0, z0 + .42, 'plinth', axis=(0, 1, 0), skip='z-', b=.03)
        if hull: s.hull_box(*sorted((g * w, g * (w + hull))), y0, y1, z0 - .2, zs + r)
    A = arch(0, w, zs, r, 20); d = np.diff(A, axis=0); c = np.r_[0, np.cumsum(np.hypot(*d.T))]; m = max(1, round((y1 - y0) / cell)); Y = np.linspace(y0, y1, m + 1); n = np.stack([d[:, 1], -d[:, 0]], 1); n = -n / np.linalg.norm(n, axis=1)[:, None]
    P, N, U, T = [], [], [], []
    for i in range(20):
        t = s.rng.uniform(.42, .58)
        for a, b in zip(Y, Y[1:]): P.append([(A[i][0], a, A[i][1]), (A[i + 1][0], a, A[i + 1][1]), (A[i + 1][0], b, A[i + 1][1]), (A[i][0], b, A[i][1])]); N.append([(n[i][0], 0, n[i][1])] * 4); U.append([(a, c[i]), (a, c[i + 1]), (b, c[i + 1]), (b, c[i])]); T.append(t)
    quads(s, P, np.array(N) * np.sign(-np.array(N)[:, :1, 2:] - 1e-3 * np.abs(np.array(P)[:, :1, :1])), np.array(U) / TILE[vault_], vault_, np.array(T))
    if ribs:
        k = max(1, round((y1 - y0) / every))
        for i in range(k + 1): y = y0 + (y1 - y0) * i / k; y = min(max(y, y0 + ribs[0] / 2), y1 - ribs[0] / 2); s.mold(np.stack([A[:, 0], 0 * A[:, 0] + y, A[:, 1]], 1), rib(*ribs), DRESS, stones=max(9, round((w + r) * 2.6) | 1), out=Z); [s.box(*sorted((g * w, g * (w - ribs[1] * .8))), y - ribs[0] / 2, y + ribs[0] / 2, z0, zs, ('dress_a', 'dress_b'), axis=(0, 0, 1), skip='z- z+', b=.03) for g in (-1, 1)]
    if floor: s.floor(-w, w, y0, y1, z0, floor, cell=.9)


def _clip(P, Q):
    """The convex polygon P (n, 2) inside the convex polygon Q (counter-clockwise)."""
    P = [np.asarray(p, float) for p in P]
    for a, b in zip(Q, np.roll(Q, -1, 0)):
        d = np.asarray(b, float) - a; side = [d[0] * (p[1] - a[1]) - d[1] * (p[0] - a[0]) for p in P]; out = []
        for i in range(len(P)):
            p, q, u, v = P[i], P[(i + 1) % len(P)], side[i], side[(i + 1) % len(P)]
            if u >= 0: out.append(p)
            if (u > 0 > v) or (u < 0 < v): out.append(p + (q - p) * u / (u - v))
        P = out
        if len(P) < 3: return []
    return P


def flags(s, poly, z, size=(.6, 1.25), row=(.5, .85), turn=0., gap=.016, thick=.12, look=('tread', 'dress_a', 'dress_b'), tilt=.006, snow=.35, hull=True, bed='Rubble', keep=None, deep=.5, b=.018, sink=0.):
    """Flagstones: single worn slabs in rows inside the convex polygon poly (x, y; counter-clockwise), their tops at z. keep(x, y): False leaves a slab out.
    turn: direction of the rows (degrees). snow: how much lies on them. sink: how far single slabs have settled."""
    Q = np.asarray(poly, float); c, q = cos(radians(turn)), sin(radians(turn)); R = np.array([[c, q], [-q, c]]); L = Q @ R.T; r = s.rng; y = L[:, 1].min(); old = s.sf
    while y < L[:, 1].max():
        h = r.uniform(*row); x = L[:, 0].min() - r.uniform(0, size[0])
        while x < L[:, 0].max():
            w = r.uniform(*size); j = lambda: r.uniform(-.018, .018); g = gap / 2; P = _clip([(x + g + j(), y + g + j()), (x + w - g + j(), y + g + j()), (x + w - g + j(), y + h - g + j()), (x + g + j(), y + h - g + j())], L); x += w
            if len(P) < 3: continue
            P = np.array(P); k = np.linalg.norm(P - np.roll(P, -1, 0), axis=1) > .035; P = P[k]
            if len(P) < 3 or abs(np.sum(P[:, 0] * np.roll(P[:, 1], -1) - P[:, 1] * np.roll(P[:, 0], -1))) < .05: continue
            m = P.mean(0) @ R
            if keep and not keep(*m): continue
            e = r.normal(0, tilt, 2); t = z - r.uniform(0, .008) - (r.uniform(0, sink) if r.uniform() < .3 else 0); W = P @ R; n = len(W); top = t + (W - m) @ e; s.sf = float(np.clip(snow * r.uniform(.3, 1.7), 0, 1))
            s.solid([(*p, z - thick) for p in W] + [(*p, a) for p, a in zip(W, top)], [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)], look, b=b, axis=(c, q, 0), skip=(0,))
        y += h
    s.sf = old
    if bed: P = np.c_[Q, np.full(len(Q), z - .035)]; m, uv = s.mapping(P, (0, 0, 1), (1, 0, 0), bed); s.face(P, (0, 0, 1), uv(P), m, .3)
    if hull: s.hull([(*p, h) for p in Q for h in (z - deep, z)])


def drift(s, line, w=.7, tall=.22, cover=.95, side=1, cell=.2, z=0.):
    """Blown snow along the foot of a wall: line = points (x, y[, z]) in the plane of the wall's foot; side: 1 it lies to the right of the line. Its
    edge runs out under the floor, so the border is always a natural line."""
    k = s.rng.uniform(0, 99)
    for a, b in zip(line, line[1:]):
        a, b = (np.array((*p, z), float) if len(p) == 2 else np.asarray(p, float) for p in (a, b)); d = b - a; L = hypot(d[0], d[1]); d = d / L; n = np.array((d[1], -d[0], 0.)) * side; nu, nv = max(2, math.ceil(L / cell)), max(3, math.ceil(w / cell * 1.25)); G = np.zeros((nu + 1, nv + 1, 3))
        for i in range(nu + 1):
            q = a + d * L * i / nu; m = .62 + .8 * fbm(q[0] * .55 + k, q[1] * .55, 5); e = min(1., 4 * i / nu + .25, 4 * (nu - i) / nu + .25)
            for j in range(nv + 1): v = j / nv; r = q + n * w * (.75 + .5 * m) * v; h = tall * m * e * cover * (1 - v) ** 1.7 - .035 * v + .05 * (fbm(r[0] * 1.9 + k, r[1] * 1.9, 9) - .5) * v; G[i, j] = r + (0, 0, h)
        N = np.cross(np.gradient(G, axis=0), np.gradient(G, axis=1)); N /= np.maximum(np.linalg.norm(N, axis=2), 1e-9)[..., None]; N *= np.sign(N[..., 2:] + 1e-9)
        I, J = (v.ravel() for v in np.meshgrid(np.arange(nu), np.arange(nv), indexing='ij')); c = [(I, J), (I + 1, J), (I + 1, J + 1), (I, J + 1)]; Q = np.stack([G[v] for v in c], 1); quads(s, Q, np.stack([N[v] for v in c], 1), Q[..., :2] / TILE['Snow'], 'Snow', .5)


# -------------------------------------------------------------------- towers
def stone_spire(s, cx, cy, z, r, h, sides=8, turn=0., leaf=.3, step=1.2, bands=5, look='Rubble', cross=1.6, hips=.07, lucarnes=()):
    """A crocketed stone spire on a many-sided tower; r: from the middle to a side at its foot. lucarnes: (height, half width) of small gabled openings on every second side."""
    q = np.linspace(0, 1, bands + 1); R = lambda v: r * (1 - v) + .05 * v
    for a, b in zip(q, q[1:]):
        m = max(R((a + b) / 2), .12); W = s.girth(m, sides, 1.75 if m > 1 else .9); c, d = s.span(W, sides)
        with s.bent(cx, cy, W, [(z + h * a, R(a)), (z + h * b, R(b))], sides, turn): s.wall(c, d, z + h * a, z + h * b, [], look, max(1.1, W / sides))
        if a > 0:
            with s.bent(cx, cy, W, [(z + h * a - .3, R(a)), (z + h * a + .3, R(a))], sides, turn): s.belt(c, d, z + h * a - .07, .14, .06, 'dress_a', n=sides, snow=.5 if R(a) > .5 else 0)
    k = 1 / cos(pi / sides)
    for i in range(sides):
        t = radians(turn) + 2 * pi * (i + .5) / sides; o = np.array((sin(t), -cos(t), 0.)); a, b = np.array((cx, cy, z)) + o * r * k, np.array((cx, cy, z + h)) + o * .05; s.sweep([a, b], [hips, hips * .55], 'dress_a', 6, caps=(False, False)); s.edge_leaves(a, b, o, step, leaf, first=step * .8)
    s.finial(cx, cy, z + h - .1, cross)
    for zz, w in lucarnes:
        v = (zz - z) / h
        for i in range(0, sides, 2):
            with s.at(cx, cy, 0, turn + 360 * i / sides):
                y = -R(v) - .12; u = dict(x0=-w * .62, x1=w * .62, z0=zz, z1=zz + w * 2.6, rise=w * 1.1, pointed=True, depth=.25, floor=True)
                with s.at(0, y): s.wall(-w, w, zz - .1, zz + w * 2.6, [u], 'Rubble'); s.box(-w * .7, w * .7, .2, .3, zz, zz + w * 2.6, 'iron', b=0.); s.gable_wall(w, zz + w * 2.6, w * 2.2, 'Rubble'); s.coped_gable(w, zz + w * 2.6, w * 2.2, -.1, .3, leaf=.16, step=.5, wide=.16, cross=.5, kneeler=False)
                for g in (-1, 1):
                    with s.at(g * w, y, 0, 90 * g): s.wall(*((0, .1 + (zz + w * 2.6 - zz) * r / h + .5) if g > 0 else (-(.6 + w * 2.6 * r / h), 0)), zz - .1, zz + w * 2.6, [], 'Rubble')
                L = 1.1 + w * 5 * r / h; [s.solid([(g * (w + .05), y + .05, zz + w * 2.6), (g * (w + .05), y + L, zz + w * 2.6), (0, y + L, zz + w * 4.8), (0, y + .05, zz + w * 4.8), (g * (w + .05), y + .05, zz + w * 2.6 - .08), (g * (w + .05), y + L, zz + w * 2.6 - .08), (0, y + L, zz + w * 4.8 - .08), (0, y + .05, zz + w * 4.8 - .08)], s.CUBE, 'coping', b=.02) for g in (-1, 1)]


def turret(s, cx, cy, z0, z1, r, sides=8, turn=0., belts=(), lights=(), look='Rubble', cap=8., leaf=.24, shafts=True, step=.95, cell=1.1, parapet_=True, cross=1.3):
    """A slender stair turret with a stone spire. belts: heights of string courses; lights: (height, half width, tall, sides) of its slits."""
    W = s.girth(r, sides); a, b = s.span(W, sides); w = W / sides
    with s.bent(cx, cy, W, r, sides, turn):
        H = [dict(x0=k * w - q, x1=k * w + q, z0=z, z1=z + t_, rise=q * 1.7, pointed=True, depth=.3, floor=True) for z, q, t_, ks in lights for k in ks]; s.wall(a, b, z0, z1, H, look, cell)
        for h in H: s.box(h['x0'], h['x1'], .28, .34, h['z0'], h['z1'], 'iron', b=0.); s.ring(h, .17, -.04, .06, 7, block=.36)
        for z in belts: s.belt(a, b, z, .2, .1, 'cornice', n=sides, snow=.7)
        s.belt(a, b, z1 - .3, .3, .2, 'cornice', n=sides, snow=.8)
        if parapet_:
            for k in range(sides): c = k * w; q = w * .5; s.prism([(c - q * .86, z1 - .02), (c + q * .86, z1 - .02), (c, z1 + w * 1.05)], -.16, .12, 'dress_a', skip='', b=.02); [s.beam((c + g * q * .92, z1 - .02), (c, z1 + w * 1.05 + .06), .1, -.2, .12, 'coping', skip='', b=.015) for g in (-1, 1)]
    if shafts:
        k = 1 / cos(pi / sides)
        for i in range(sides): t = radians(turn) + 2 * pi * (i + .5) / sides; s.lathe([(z0, .1), (z1 - .3, .1)], DRESS, 8, (cx + r * k * sin(t), cy - r * k * cos(t), 0), caps=(False, False))
    if cap: s.stone_spire(cx, cy, z1 - .02, r * .93, cap, sides, turn, leaf, step, 4, look, cross, .05)


def flank_pier(s, x, w, z0, stages, tip=3.6, shaft=1.9, course=.5):
    """A buttress with a gabled head on every stage and a crocketed pinnacle, standing on the plane y = 0 (cathedral flank)."""
    for i, (z1, o) in enumerate(stages):
        n = max(1, round((z1 - z0) / course)); ww = w - .07 * i; nxt = stages[i + 1][1] if i + 1 < len(stages) else 0.
        for j in range(n):
            e = .012 * (j % 2); a, b = z0 + (z1 - z0) * j / n + .003, z0 + (z1 - z0) * (j + 1) / n - .003; c = s.rng.uniform(-.2, .2) * ww
            for p, q in (((-ww / 2 - e, ww / 2 + e),) if j % 2 else ((-ww / 2 - e, c - .003), (c + .003, ww / 2 + e))): s.box(x + p, x + q, -o, .05, a, b, ('ashlar', 'dress_a', 'dress_b'), axis=(1, 0, 0), skip='y+', b=.03)
        g = ww * .82; y1 = -nxt - .02 if nxt else -.02                    # the gablet over the set-off
        s.prism([(x - ww / 2 - .06, z1), (x + ww / 2 + .06, z1), (x, z1 + g)], -o - .06, y1, 'dress_a', skip='back', b=.025)
        for k in (-1, 1): s.beam((x + k * (ww / 2 + .1), z1 - .03), (x, z1 + g + .08), .12, -o - .12, y1, 'coping', skip='', b=.02); a = np.array((x + k * (ww / 2 + .13), z1 + .02)); s.snow(*[(p[0], y, p[1]) for p, y in (((a, -o - .1), (a, y1), ((x, z1 + g + .15), y1), ((x, z1 + g + .15), -o - .1)) if k > 0 else ((a, y1), (a, -o - .1), ((x, z1 + g + .15), -o - .1), ((x, z1 + g + .15), y1)))], .07, .55, .11)
        s.crocket((x, -o - .1, z1 + g + .1), (0, -1, .35), .2); s.hull_box(x - ww / 2, x + ww / 2, -o, .05, z0, z1); z0 = z1
    o = stages[-1][1]; s.pinnacle(x, -o / 2 - .02, z0 + .1, min(o * .98, w * .86), shaft, tip, leaf=.2)


for _k in (twin, wall_hulls, tunnel, flags, drift, stone_spire, turret, flank_pier): setattr(Part, _k.__name__, _k)
