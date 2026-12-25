"""The throne hall of the citadel (painting 21), for its own map /Game/Maps/Hub_ThroneHall (Phase 4c, Specs/STEP4_ARCHITECTURE.md).

Frame of the hall: x to the right (east), y away from the great door (north), z up; the origin is the middle of the door sill. Five vaulted bays with
aisles, then an apse of three sides with tall windows. The stations: gunsmith and forge on the left, map table and alchemy on the right.
Run it like the zone scripts (zone.py). The plan goes to hub_hall.json, which Walkthrough/hub.py puts on the hub map."""
import sys; sys.dont_write_bytecode = True
from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent))
from zone import *
from highland_kit import unit
import gothic_kit as GK, highland_props as Q
from gothic_kit import f, arch, on, quads, rib, bar, cluster, opening
Z = Zone('hub', 'ThroneHall', [], 'Written by Architecture/hub_hall.py: the throne hall of Hub_ThroneHall. Walkthrough/hub.py places it.', plan_file='hub_hall.json')
XP, XN, XI, XA = 4.7, 4.25, 5.15, 8.9                                    # middle of the piers, nave face and aisle face of their wall, wall of the aisle
BAY, NB = 3.8, 5; YE = BAY * NB; S8 = 2 * XN / (1 + 2 ** .5); YN = YE + S8 / 2 ** .5; HX = S8 / 2      # the apse: three sides of an octagon, S8 wide each
ZA, RA = 4.2, 2.35                                                       # springing and rise of the arcade; the aisle vaults start there too
ZV, RV = 7.8, 5.4                                                        # the high vault
DAIS, YD, STEPS, RUN = .64, 14.9, 4, .37                                 # the dais: height, front, its steps
YT, TOP = 17.75, .94                                                     # the upper step with the throne
UP = np.array([0, 0, 1.]); DR = ('dress_a', 'dress_b'); STONE = ('ashlar', 'dress_a', 'dress_b')
PIER = cluster(.27, [(a, .30, .14) for a in range(0, 360, 90)] + [(a + 45, .31, .085) for a in range(0, 360, 90)])      # four strong shafts, four slim ones
SHAFT = cluster(.12, [(a, .16, .1) for a in (-70, 0, 70)] + [(a, .17, .055) for a in (-35, 35)]); WALL = cluster(.22, [(a, .24, .11) for a in (-60, 0, 60)] + [(a, .25, .06) for a in (-30, 30, -88, 88)])


def indoors(s):
    """No snow, no panes: the windows of the hall are open tracery."""
    s.sf = 0.; s.inside = lambda x, y, z: True
    for k in ('loaf', 'snow', 'glass', 'drift', 'icicles'): setattr(s, k, lambda *a, **q: None)
    return s


def back(s, x0, x1, z0, z1, t, holes=()):
    """The outer face of a wall t thick, for light and shadows: nobody sees it."""
    with s.at(0, t, 0, 180): s.wall(-x1, -x0, z0, z1, [dict(h, x0=-h['x1'], x1=-h['x0'], depth=0) for h in holes], 'Rubble', 3.)


def web(s, A, B, C, zs, rw, rc, inside, n=14, m=6):
    """The vault over one side of the apse: from the wall arch between the corners A and B (rise rw) to the ribs that climb to the key C (rise rc)."""
    A, B, C = (np.array(v, float) for v in (A, B, C)); M = (A + B) / 2; u = np.linspace(0, 1, n + 1) ** 1.25; v = np.linspace(0, 1, m + 1); look = 'Vault'
    for K in (A, B):
        W = np.c_[K + (M - K) * u[:, None], zs + rw * f(1 - u)]; R = np.c_[K + (C - K) * u[:, None], zs + rc * f(1 - u)]; G = W[:, None] + (R - W)[:, None] * v[None, :, None]
        N = np.cross(np.gradient(G, axis=0), np.gradient(G, axis=1)); N[0] = N[1]; N /= np.maximum(np.linalg.norm(N, axis=2), 1e-9)[..., None]; N *= np.sign(np.einsum('ijk,ijk->ij', N, np.array(inside) - G))[..., None]
        s_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff((W + R) / 2, axis=0), axis=1))]; c = np.linalg.norm(R - W, axis=1); i, j = (q.ravel() for q in np.meshgrid(np.arange(n), np.arange(m), indexing='ij')); at = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
        quads(s, np.stack([G[k] for k in at], 1), np.stack([N[k] for k in at], 1), np.stack([np.stack([c[a] * v[b], s_[a]], 1) for a, b in at], 1) / 1.5, look, s.rng.uniform(.42, .58, n)[i])


@Z.mesh('HallPier', fallback=.05, seed=31, foot=lambda x, y: 0.)
def pier(s):
    """A clustered pier; its carved capital is a prop (Tripo). On it, towards the nave (-y), the shafts that carry the high vault."""
    indoors(s); s.pillar(0, 0, PIER, GK.foot(0., 1.) + [(ZA - .3, 0.)], DR, .7); s.box(-.68, .68, -.68, .68, -.12, .1, 'plinth', b=.03); s.hull([(.45 * cos(a), .45 * sin(a), z) for a in np.arange(8) * pi / 4 + pi / 8 for z in (-.1, ZA)])
    with s.at(0, -(XP - XN) - .02, 0, -90): s.column(0, 0, ZA - .01, ZV, SHAFT, .62, hull=False, bases=False)


@Z.mesh('HallRespond', fallback=.05, seed=32, foot=lambda x, y: 0.)
def respond(s):
    """Half a pier on the wall of the aisle, seen from -y."""
    indoors(s)
    with s.at(0, 0, 0, -90): s.pillar(0, 0, WALL, GK.foot(0., .9) + [(ZA - .3, 0.)], DR, .7)
    s.hull_box(-.42, .42, -.42, .1, 0, ZA)


def bay(s, kind):
    """One bay between two rows of piers: arcade, triforium, clerestory, aisle vaults, aisle walls, the high vault. y runs from 0 to BAY."""
    indoors(s); hb = BAY / 2; w = 1.44; top = ZV + RV + .5; r = s.rng
    s.vault(-XN, XN, 0, BAY, ZV, RV, (.27, .3, .075), 'S', (.46, .4, .1), n=13, cell=.7, boss=.34, wall_ribs=None)
    for g in (-1, 1):
        s.vault(*sorted((g * XI, g * XA)), 0, BAY, ZA, 2.45, (.22, .25, .065), 'S', (.4, .34, .085), n=9, cell=.7, boss=.24)
        with s.at(g * XN, hb, 0, -90 * g):                               # the wall of the nave, .9 m thick
            t = XI - XN; h = opening(0., w, ZA - .02, ZA, RA); s.wall(-hb, hb, ZA - .02, 7., [dict(h, depth=t)], 'Rubble', .8)
            with s.at(0, t, 0, 180): s.wall(-hb, hb, ZA - .02, 7., [dict(h, depth=0)], 'Rubble', .8)
            with s.at(0, t / 2): s.arcade(0., w, 0, ZA, RA, t, d=.22, stones=13)
            s.wall_hulls(-hb, hb, ZA - .02, 7., [h], 0, t)
            # the triforium: four small arches on slim columns before a dark passage
            s.belt(-hb, hb, 6.94, .2, .13, 'cornice', .95, 0.); zt, zs, rt, wt, st = 7.32, 8.02, .5, .3, .76; H = [dict(opening((i - 1.5) * st, wt, zt, zs, rt, .55), floor=True) for i in range(4)]
            s.wall(-hb, hb, 6.98, 8.8, H, 'Rubble', .7);
            with s.at(0, .55): s.wall(-1.6, 1.6, 7.2, 8.7, [], 'Vault', .8, .2)
            for q in H: c = (q['x0'] + q['x1']) / 2; s.mold(on(arch(c, wt, zs, rt, 14, .03), -.02), [(-.05, -.01), (-.07, .04), (-.03, .075), (.05, .07), (.05, -.01)], DR, stones=7)
            for i in range(5): s.lathe([(zt - .03, .1), (zt + .05, .1), (zt + .08, .07), (zt + .13, .078), (zt + .17, .05), (zs - .2, .046), (zs - .18, .064), (zs - .16, .048), (zs - .05, .09), (zs - .03, .115), (zs + .03, .115)], DR, 9, ((i - 2) * st, -.05, 0), sharp=.8)
            s.box(-1.66, 1.66, -.14, .02, zt - .14, zt - .03, 'sill', axis=(1, 0, 0), skip='y+', b=.02); s.belt(-hb, hb, 8.72, .18, .11, 'cornice', .95, 0.)
            # the clerestory
            c = s.great_window(0., .84, 9.35, 10.85, 1.5, 2, depth=.5); s.wall(-hb, hb, 8.8, top, [c], 'Rubble', .9); back(s, -hb, hb, 6.9, top, t, [c])
            with s.at(0, .5): s.wall(-hb, hb, 9.2, 12.5, [dict(c, depth=t - .5)], 'Rubble', 3.)
            s.mold(np.stack([hb * np.linspace(-1, 1, 25), 0 * np.linspace(-1, 1, 25) - .02, ZV + RV * f(np.linspace(-1, 1, 25))], 1), rib(.16, .2, .05), DR, stones=11, out=UP)
        with s.at(g * XA, hb, 0, -90 * g):                               # the wall of the aisle: blind tracery over a stone bench
            s.wall(-hb, hb, 0, 7.2, [], 'Rubble', .9); back(s, -hb, hb, -.3, 7.2, .8); s.hull_box(-hb, hb, 0, .8, -.3, 7.2); o = opening(0., hb - .62, 2.5, 4.35, 1.95, 0); s.tracery(o, 2, -.05, .13, .2); s.mold(on(arch(0, hb - .62, 4.35, 1.95, 24, .1)), GK.HOOD, DR, stones=13, ends=True)
            s.box(-hb + .5, hb - .5, -.14, .05, 2.3, 2.5, 'cornice', axis=(1, 0, 0), skip='y+', b=.035); s.box(-hb, hb, -.12, .05, 0, .5, 'plinth', axis=(1, 0, 0), skip='y+', b=.04); s.mold(np.stack([hb * np.linspace(-1, 1, 25), 0 * np.linspace(-1, 1, 25) - .02, ZA + 2.45 * f(np.linspace(-1, 1, 25))], 1), rib(.15, .18, .05), DR, stones=11, out=UP)
            if kind == 'B': s.studs(-hb + .5, hb - .5, .6, 2.2, [], 9)
        x0, x1 = sorted((g * XI, g * (XA + .8))); s.floor(x0, x1, 0, BAY, 7.2, 'Rubble', cell=3.)
    s.floor(-XI, XI, 0, BAY, top, 'Rubble', cell=3.)


@Z.mesh('HallBayA', fallback=.045, seed=33, foot=lambda x, y: 0.)
def bay_a(s): bay(s, 'A')


@Z.mesh('HallBayB', fallback=.045, seed=34, foot=lambda x, y: 0.)
def bay_b(s): bay(s, 'B')


@Z.mesh('HallApse', fallback=.05, seed=35, foot=lambda x, y: DAIS)
def apse(s):
    """Three sides of an octagon, each with a window of four lights, slim shafts in the corners, a vault that climbs to one key."""
    indoors(s); top = ZV + RV + .5; P = [(-XN, YE), (-HX, YN), (HX, YN), (XN, YE)]; key = (0., YE); rw = 3.75; T = np.linspace(-1, 1, 25)
    for i in range(3):
        A, B = np.array(P[i]), np.array(P[i + 1]); m = (A + B) / 2; a = [45, 0, -45][i]; W = S8 / 2
        with s.at(m[0], m[1], 0, a):
            h = s.great_window(0., 1.26, 3.1, 7.25, 2.85, 4, depth=.62); s.wall(-W, W, 0, top, [h], 'Rubble', .85); back(s, -W - .4, W + .4, -.3, top, .95, [h])
            with s.at(0, .62): s.wall(-W, W, 3., 10.4, [dict(h, depth=.33)], 'Rubble', 3.)
            s.wall_hulls(-W - .3, W + .3, 0, top, [h], 0, .95)
            s.box(-W, W, -.16, .05, DAIS - .1, DAIS + .42, 'plinth', axis=(1, 0, 0), skip='y+', b=.04)
            for k in range(4): c = (k - 1.5) * .72; o = opening(c, .29, DAIS + .5, DAIS + 1.35, .5, 0); s.mold(np.vstack([[(c + .29, -.02, DAIS + .42)], on(arch(c, .29, DAIS + 1.35, .5, 14), -.02), [(c - .29, -.02, DAIS + .42)]]), [(-.06, -.05), (-.06, .04), (.03, .065), (.03, -.05)], DR); s.box(c - .29, c + .29, -.012, .03, DAIS + .42, DAIS + 1.9, 'dress_b', axis=(0, 0, 1), skip='y+ z- z+', b=0., tone=.3)
            s.belt(-W, W, 2.72, .2, .14, 'cornice', .9, 0.); s.mold(np.stack([W * T, 0 * T - .02, ZV + rw * f(T)], 1), rib(.18, .22, .055), DR, stones=11, out=UP)
        web(s, A, B, key, ZV, rw, RV, (0., YE - .5, 6.)); M = np.array([*m, ZV + rw - .02]); C = np.array([*key, ZV + RV - .02]); s.mold(np.array([M + (C - M) * t for t in np.linspace(0, 1, 9)]), rib(.15, .17, .05), DR, side=unit(np.cross(C - M, UP)), out=UP, stones=5)
    for g in (-1, 1):                                                    # the shafts in the inner corners and their ribs
        K = np.array((g * HX, YN)); d = unit(np.array((*key, 0)) - (*K, 0)); a = math.degrees(math.atan2(d[1], d[0]))
        with s.at(K[0] + d[0] * .1, K[1] + d[1] * .1, 0, a): s.column(0, 0, DAIS, ZV, SHAFT, .75, hull=False)
        t = np.linspace(0, 1, 25); C = np.array(key); s.mold(np.c_[K + (C - K) * t[:, None], ZV + RV * f(1 - t)], rib(.25, .28, .07), DR, side=unit((-d[1], d[0], 0)), out=UP, stones=11)
    s.mold(np.stack([XN * T, 0 * T + YE, ZV + RV * f(T)], 1), rib(.46, .4, .1), DR, stones=23, out=UP); s.lathe([(-.16, 0), (-.13, .2), (-.05, .27), (.06, .4), (.2, .44), (.34, .3)], 'dress_a', 16, (0, YE, ZV + RV - .44), sharp=.8); [s.crocket((.32 * cos(v), YE + .32 * sin(v), ZV + RV - .3), (cos(v), sin(v), 0), .26, (0, 0, -1)) for v in np.arange(10) * pi / 5]
    s.floor(-XN - 1.2, XN + 1.2, YE - .1, YN + 1.2, top, 'Rubble', cell=3.)
    for g in (-1, 1):                                                    # the north ends of the aisles
        x0, x1 = sorted((g * XN, g * XA)); c = (x0 + x1) / 2 + g * .3
        with s.at(0, YE): s.wall(x0, x1, 0, 7.2, [], 'Rubble', .9); back(s, x0, x1, -.3, 7.2, .8); s.hull_box(x0 + (.0 if g < 0 else .3), x1 - (.3 if g < 0 else 0.), 0, .8, -.3, 7.2); o = opening(c, 1.3, 2.5, 4.35, 1.95, 0); s.tracery(o, 2, -.05, .13, .2); s.mold(on(arch(c, 1.3, 4.35, 1.95, 24, .1)), GK.HOOD, DR, stones=13, ends=True); s.box(c - 1.4, c + 1.4, -.14, .05, 2.3, 2.5, 'cornice', axis=(1, 0, 0), skip='y+', b=.035); s.box(x0, x1, -.12, .05, 0, .5, 'plinth', axis=(1, 0, 0), skip='y+', b=.04); w = (XA - XI) / 2; c = g * (XA + XI) / 2; s.mold(np.stack([c + w * T, 0 * T, ZA + 2.45 * f(T)], 1), rib(.4, .34, .085), DR, stones=11, out=UP)


@Z.mesh('HallSouth', fallback=.05, seed=36, foot=lambda x, y: 0.)
def south(s):
    """The inside of the great door, a window of three lights over it, the south ends of the aisles."""
    indoors(s); top = ZV + RV + .5; T = np.linspace(-1, 1, 25)
    with s.at(0, 0, 0, 180):
        w, dz, dr = 1.72, 2.9, 2.2; hole, d = s.orders(w, 0, dz, dr, [(.27, .24), (.25, .22), (.23, .2)], 0., 17, roll=.07, base=.6); W = w + .75; win = s.great_window(0., 1.35, 7.35, 10.1, 2.2, 3, depth=.55); s.wall(-XN, XN, 0, top, [dict(hole, z0=0, depth=.02), win], 'Rubble', .85); back(s, -XN - .5, XN + .5, -.3, top, 1.25, [win])
        with s.at(0, .55): s.wall(-XN, XN, 7.2, 12.5, [dict(win, depth=.7)], 'Rubble', 3.)
        s.great_door(w + .02, 0, dz, dr, d + .06, straps=4); q = np.array([(-w - .2, d + .2, -.1), (w + .2, d + .2, -.1), (w + .2, d + .2, dz + dr + .2), (-w - .2, d + .2, dz + dr + .2)]); m, uv = s.mapping(q, (0, -1, 0), (1, 0, 0), 'Planks'); s.face(q, (0, -1, 0), uv(q), m, .1)
        s.mold(on(arch(0, W, dz, dr + .75, 30, .12)), [(-.16, .0), (-.22, .07), (-.14, .18), (.06, .22), (.06, -.02), (-.08, -.02)], DR, stones=21, ends=True); s.hull_box(-W, W, d + .02, d + .5, 0, top); s.hull_box(-XN, -W + .1, 0, 1., 0, top); s.hull_box(W - .1, XN, 0, 1., 0, top)
        s.belt(-XN, XN, 6.94, .2, .13, 'cornice', .95, 0.); s.floor(-W, W, -.1, d + .3, .004, 'Flags'); s.hull_box(-W, W, -.1, d + .3, -.5, .004)      # one stands in the doorway to open it
        for g in (-1, 1):
            x0, x1 = sorted((g * XN, g * XA)); c = (x0 + x1) / 2 + g * .3; s.wall(x0, x1, 0, 7.2, [], 'Rubble', .9); back(s, x0, x1, -.3, 7.2, .8); s.hull_box(x0, x1, 0, .8, -.3, 7.2); o = opening(c, 1.3, 2.5, 4.35, 1.95, 0); s.tracery(o, 2, -.05, .13, .2); s.mold(on(arch(c, 1.3, 4.35, 1.95, 24, .1)), GK.HOOD, DR, stones=13, ends=True); s.box(c - 1.4, c + 1.4, -.14, .05, 2.3, 2.5, 'cornice', axis=(1, 0, 0), skip='y+', b=.035); s.box(x0, x1, -.12, .05, 0, .5, 'plinth', axis=(1, 0, 0), skip='y+', b=.04)


@Z.mesh('HallFloor', fallback=.08, seed=37, foot=lambda x, y: 0.)
def floor(s):
    """Worn slabs, the stone rose that marks the travel point, the dais with its steps, pierced screens beside it."""
    indoors(s); r = s.rng; C, R = np.array((0., 4.3)), 1.25; yf = YD + RUN * STEPS
    s.flags([(-XA, -.02), (XA, -.02), (XA, YE + .02), (-XA, YE + .02)], 0., (.7, 1.5), (.55, .95), snow=0., deep=.6, keep=lambda x, y: hypot(x - C[0], y - C[1]) > R + .12 and not (abs(x) < XN - .3 and y > YD + .5))
    with s.at(C[0], C[1]):                                               # a compass of eight rays in a ring of cut stone
        n = 20; k = 2 * pi / n; pol = lambda q, a: (q * cos(a), q * sin(a))
        for i in range(n): a0, a1 = k * i + .004, k * (i + 1) - .004; p = [pol(R - .3, a0), pol(R + .16, a0), pol(R + .16, a1), pol(R - .3, a1)]; s.solid([(*v, z) for z in (-.12, .006) for v in p], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], DR, b=.014, axis=(cos(a0 + k / 2), sin(a0 + k / 2), 0), skip=(0,))
        a = np.linspace(0, 2 * pi, 49)[:-1]; P = np.array([(*pol(R - .28, v), -.004) for v in a]); m, uv = s.mapping(P, (0, 0, 1), (1, 0, 0), 'Flags'); c = np.array((0, 0, -.004)); [s.face([c, P[i], P[(i + 1) % 48]], (0, 0, 1), uv(np.array([c, P[i], P[(i + 1) % 48]])), m, .22) for i in range(48)]
        for i in range(8):
            v = pi / 4 * i + pi / 2; L = (R - .32) * (1. if i % 2 == 0 else .68); b = .15 if i % 2 == 0 else .11; tip = np.array(pol(L, v)); e = np.array(pol(b, v + pi / 4)); g = np.array(pol(b, v - pi / 4)); z = .012 if i % 2 == 0 else .008
            for q, t in ((e, .75), (g, .25)): s.solid([(0, 0, -.02), (*q, -.02), (*tip, -.02), (0, 0, z + .012), (*q, z), (*tip, z)], [(2, 1, 0), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)], 'iron' if t < .5 else 'dress_a', b=0., skip=(0,), tone=t)
        for q in (R - .31, R - .06): s.lathe([(-.02, q + .014), (.012, q + .012), (.012, q - .012), (-.02, q - .014)], 'iron', 48, caps=(False, False))
    # the dais: steps between the piers, slabs, the upper step under the throne
    X = XN - .06
    for i in range(STEPS):
        z = DAIS * (i + 1) / STEPS; a = YD + i * RUN; m = 6; cut = np.r_[-X, np.sort(-X + 2 * X * (np.arange(1, m) + r.uniform(-.25, .25, m - 1)) / m), X]
        if i < STEPS - 1: [s.box(p + .003, q - .003, a, a + RUN + .12, z - .2, z + r.uniform(-.003, .003), ('tread', 'dress_a'), axis=(1, 0, 0), skip='z- y+', b=.028) for p, q in zip(cut, cut[1:])]
        else: [s.box(p + .003, q - .003, a, a + .46, z - .2, z, ('tread', 'dress_a'), axis=(1, 0, 0), skip='z- y+', b=.028) for p, q in zip(cut, cut[1:])]
        s.hull_box(-X, X, a, YE, -.3, z)
    s.flags([(-X, yf - RUN + .44), (X, yf - RUN + .44), (X, YE), (HX + .1, YN + .1), (-HX - .1, YN + .1), (-X, YE)], DAIS, (.7, 1.4), (.55, .9), snow=0., hull=False); s.hull([(x, y, z) for x, y in ((-X - .2, YE - .1), (X + .2, YE - .1), (HX + .2, YN + .1), (-HX - .2, YN + .1)) for z in (-.3, DAIS)])
    for i, (b, z0, z1) in enumerate(((1.75, DAIS, (DAIS + TOP) / 2), (1.42, (DAIS + TOP) / 2, TOP))): y0 = YT + .34 * i; s.block(-b, b, y0, YN - .12 - .3 * i, z0 - .05, z1 - .001, 'dress_b', sides='SEW', top=True, hull=True, cell=.8); [s.box(p + .003, q - .003, y0 - .04, y0 + .34, z1 - .15, z1, 'tread', axis=(1, 0, 0), skip='z- y+', b=.022) for p, q in zip(np.linspace(-b - .03, b + .03, 4), np.linspace(-b - .03, b + .03, 4)[1:])]
    for g in (-1, 1):                                                    # the screens between the last piers
        with s.at(g * XP, (YD + YE) / 2 + .1, 0, -90 * g): L = (YE - YD) / 2 - .62; s.wall(-L - .3, L + .3, -.1, DAIS + .02, [], 'dress_a', .8); s.parapet(-L, L, DAIS, 1.1, .2, .47, 'arch', hull=False); s.hull_box(-L - .2, L + .2, 0, .2, -.1, DAIS + 1.15)
        with s.at(g * (XP - .2), (YD + YE) / 2 + .1, 0, 90 * g): L = (YE - YD) / 2 - .32; s.wall(-L, L, -.1, DAIS + .02, [], 'dress_a', .8)


@Z.mesh('HallLampLow', nanite=False, rt=False, seed=50, foot=None, leak=False)
def hall_lamp_low(s):
    """The same lantern for the walls of the aisles and beside the door: its light also reaches the vault."""
    indoors(s); Q.wall_lantern(s, 0, -.02, 0., .3, 'aisle', .62)


@Z.mesh('HallLantern', nanite=False, rt=False, seed=38, foot=None, leak=False)
def hall_lantern(s):
    """A lantern on its bracket, for the piers: the plate stands in y = 0."""
    indoors(s); Q.wall_lantern(s, 0, -.02, 0., .3, 'pier', .62)


def cloth(s, line, w, u0, u1, v0, v1, lift=.012, n=8, wave=.006, slot='HallCloth', seed=0):
    """A cloth w wide along the line of points (y, z) in the plane x = 0; u0..u1, v0..v1: its part of the texture T_HC_Hall_Cloth. It lies on what the line follows."""
    p = np.asarray(line, float); c = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; m = max(2, round(c[-1] / .11)); t = np.unique(np.r_[np.linspace(0, c[-1], m + 1), c]); Y, H = np.interp(t, c, p[:, 0]), np.interp(t, c, p[:, 1]); X = np.linspace(-w / 2, w / 2, n + 1); g = np.random.default_rng(seed); a = g.uniform(0, 6, 4)
    G = np.zeros((len(t), n + 1, 3))
    for i in range(len(t)):
        for j in range(n + 1): e = min(1., 6 * j / n, 6 * (n - j) / n, t[i] / .15, (t[-1] - t[i]) / .15); q = wave * (sin(t[i] * 5.1 + a[0] + X[j] * 2) + sin(X[j] * 6.3 + a[1] + t[i] * 1.7)); G[i, j] = (X[j] + .012 * sin(t[i] * 2.3 + a[2]), Y[i], H[i] + lift * (.35 + .65 * max(e, 0.)) + max(q, -lift * .3) * max(e, 0.))
    return G, t / t[-1], np.linspace(0, 1, n + 1)


def sheet(s, G, tv, tu, uv, mat='HallCloth', edge=.012, two=False):
    """The grid G (rows, columns, 3) as cloth: upper side (and lower side), with a thin edge. uv: (u0, u1, v0, v1)."""
    u0, u1, v0, v1 = uv; N = np.cross(np.gradient(G, axis=1), np.gradient(G, axis=0)); N /= np.maximum(np.linalg.norm(N, axis=2), 1e-9)[..., None]; r, c = G.shape[:2]; i, j = (q.ravel() for q in np.meshgrid(np.arange(r - 1), np.arange(c - 1), indexing='ij')); at = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]; UV = np.stack([np.stack([u0 + (u1 - u0) * tu[b], v0 + (v1 - v0) * tv[a]], 1) for a, b in at], 1)
    quads(s, np.stack([G[k] for k in at], 1), np.stack([N[k] for k in at], 1), UV, mat, .5)
    if two: B = G - N * edge; quads(s, np.stack([B[k] for k in at], 1), np.stack([-N[k] for k in at], 1), UV, mat, .5)
    ring = [(0, k) for k in range(c)] + [(k, c - 1) for k in range(1, r)] + [(r - 1, k) for k in range(c - 2, -1, -1)] + [(k, 0) for k in range(r - 2, 0, -1)]; m = G.reshape(-1, 3).mean(0)
    for a, b in zip(ring, ring[1:] + ring[:1]):
        p, q = G[a], G[b]; d = q - p; o = unit(np.cross(d, N[a])); o = o if o @ (p - m) > 0 else -o; w = lambda k: (u0 + (u1 - u0) * tu[k[1]], v0 + (v1 - v0) * tv[k[0]]); s.face([p, q, q - N[b] * edge, p - N[a] * edge], o, [w(a), w(b), w(b), w(a)], mat, .5)


def wedge(s, a, half, r0, r1, z0, z1, b, rough, tone):
    """A stone of a ring: its sides run to the middle, its outer face follows the circle."""
    p = [(r0, a - half), (r1, a - half), (r1 * 1.01, a), (r1, a + half), (r0, a + half)]; P = np.array([(q * cos(v), q * sin(v), z) for z in (z0, z1) for q, v in p]) + s.rng.uniform(-rough, rough, (10, 3))
    s.solid(P, [(4, 3, 2, 1, 0), (5, 6, 7, 8, 9)] + [(k, (k + 1) % 5, (k + 1) % 5 + 5, k + 5) for k in range(5)], DR, b=b, axis=(-sin(a), cos(a), 0), skip=(0,), tone=tone)


@Z.mesh('HallPit', fallback=.35, seed=47, foot=lambda x, y: 0.)
def pit(s):
    """The fire of the hall: a low ring of rough blocks, two courses under a rim of slabs, dark mortar between them, a few crumbs on the floor."""
    indoors(s); r = s.rng; s.lathe([(-.05, 1.06), (.47, 1.05), (.47, .82), (.2, .82)], 'Rubble', 40, caps=(False, False), tone=.12)
    for n, z0, z1, r0, r1, turn, gap, b in ((13, -.03, .225, .84, 1.12, 0., .011, .03), (13, .236, .455, .83, 1.1, .5, .011, .03), (14, .466, .60, .76, 1.17, .2, .008, .024)):
        cut = 2 * pi * (np.arange(n) + turn + r.uniform(-.13, .13, n)) / n; cut = np.r_[cut, cut[0] + 2 * pi]
        for a0, a1 in zip(cut, cut[1:]): o = r.uniform(-.014, .014); h = r.uniform(-.012, .006); wedge(s, (a0 + a1) / 2, (a1 - a0) / 2 - gap, r0, r1 + o, z0, z1 + h, b * r.uniform(.8, 1.3), .007, r.uniform(.25, .7))
    for i in range(16): v, q, k = r.uniform(0, 2 * pi), r.uniform(1.2, 1.5), r.uniform(.03, .085); s.stone((q * cos(v), q * sin(v), k * .3), (k * 1.4, k, k * .8), r.uniform(0, 360), (0., 0.), DR, .12, k * .16, r.uniform(.3, .7))
    s.hull([(1.14 * cos(v), 1.14 * sin(v), z) for v in np.arange(14) * pi / 7 for z in (-.1, .6)])


@Z.mesh('HallFire', nanite=False, rt=False, seed=51, foot=None, leak=False)
def fire(s):
    """What burns in the pit: ash, embers, logs, flames, and the light of the hall."""
    indoors(s); r = s.rng; s.lathe([(.27, .82), (.31, .55), (.35, .25), (.36, 0)], 'Canvas', 28, caps=(False, False), tone=.2); Q.coals(s, 0, 0, .31, .5, .5, 90, (.03, .06))
    for i in range(8):
        v = 2 * pi * i / 8 + r.uniform(-.25, .25); k = r.uniform(.045, .07); p = np.array((.52 * cos(v), .52 * sin(v), .37)); q = np.array((.1 * cos(v + .9), .1 * sin(v + .9), r.uniform(.66, .84))); L = float(np.linalg.norm(q - p)); s.lathe([(0, k), (L * .5, k * 1.05), (L * r.uniform(.95, 1.15), k * .8)], ('beam_a', 'beam_b'), 9, p, tuple((q - p) / L), tone=.12)
    for x, y, w, h in ((0, 0, 1.0, 1.2), (.26, .1, .6, .72), (-.24, .16, .58, .66), (.05, -.27, .62, .7)):
        with s.at(x, y, .4, r.uniform(0, 60)): Q.flame(s, w, h)
    s.lights.append(dict(kind='hearth', at=[0., 0., 1.6]))


RUG, RUNNER, BANNER, MAP, PLAN = (0., .5, 0., .75), (.75, 1., 0., 1.), (.5, .75, 0., .625), (0., .5, .75, 1.), (.5, .75, .625, 1.)      # the fields of T_HC_Hall_Cloth (hall_cloth.py): u0, u1, v0, v1 (v up)


@Z.mesh('HallRug', nanite=False, rt=False, seed=39, foot=None, leak=False)
def rug(s): indoors(s); G, a, b = cloth(s, [(-1.45, 0), (1.45, 0)], 1.93, *RUG, n=14, seed=1); sheet(s, G, a, b, RUG)


@Z.mesh('HallCarpet', nanite=False, rt=False, seed=40, foot=None, leak=False)
def carpet(s):
    """The red carpet from the fire over the steps of the dais to the throne."""
    indoors(s); L = [(11.75, 0.)] + [q for i in range(STEPS) for q in ((YD + i * RUN - .03, DAIS * i / STEPS), (YD + i * RUN - .022, DAIS * (i + 1) / STEPS + .004))]; L += [(16.35, DAIS + .002)]; G, a, b = cloth(s, L, 1.75, *RUNNER, n=12, wave=.004, seed=2); sheet(s, G, a, b, RUNNER)


@Z.mesh('HallBanner', nanite=False, rt=False, seed=41, foot=None, leak=False)
def banner(s):
    """A long banner with two tails, on an iron rod that stands out from the wall (y = 0) and is seen from -x and +x."""
    indoors(s); w, L, tail, x0 = .48, 1.95, .24, .12; n, m = 10, 26; G = np.zeros((m + 1, n + 1, 3)); u = np.linspace(0, 1, n + 1); v = np.linspace(0, 1, m + 1)
    for i in range(m + 1):
        for j in range(n + 1): drop = L - tail * (1 - abs(2 * u[j] - 1)); z = -drop * v[i]; G[i, j] = (.035 * v[i] * sin(u[j] * 9. + 1.) + .05 * v[i] * sin(v[i] * 3.), -(x0 + w * u[j]) - .015 * sin(v[i] * 7), z)
    tv = 1 - v; sheet(s, G, tv, u, BANNER, edge=.01, two=True); s.tube((0, .02, .02), (0, -x0 - w - .12, .02), .018, .016, 'iron', 8); s.lathe([(0, .02), (.02, .045), (.05, .05), (.08, .03), (.16, 0)], 'iron', 10, (0, -x0 - w - .11, .02), (0, -1, 0)); s.box(-.05, .05, -.03, .02, -.18, .2, 'iron', b=.006)
    s.sweep([(0, -.02, -.16), (0, -.2, -.14), (0, -.32, -.02), (0, -.33, .01)], .011, 'iron', 6); [s.lathe([(-.02, .032), (.02, .032)], 'iron', 10, (0, -x0 - w * k, .02), (0, 1, 0)) for k in (.04, .27, .5, .73, .96)]


@Z.mesh('HallMap', nanite=False, rt=False, seed=42, foot=None, leak=False)
def map_(s): indoors(s); G, a, b = cloth(s, [(-.42, 0), (.42, 0)], 1.68, *MAP, lift=.008, n=16, wave=.009, seed=5); sheet(s, G, a, b, MAP, edge=.002)


@Z.mesh('HallDraft', nanite=False, rt=False, seed=43, foot=None, leak=False)
def draft(s): indoors(s); G, a, b = cloth(s, [(-.36, 0), (.36, 0)], .48, *PLAN, lift=.006, n=8, wave=.007, seed=6); sheet(s, G, a, b, PLAN, edge=.002)


@Z.mesh('HallPlans', nanite=False, rt=False, seed=48, foot=None, leak=False)
def plans(s):
    """Two of the gunsmith's drawings, pinned up: they hang in y = 0, seen from -y, and curl away from their nails."""
    indoors(s); n, m = 6, 10; u, v = np.linspace(0, 1, n + 1), np.linspace(0, 1, m + 1)
    for x, z, a, w, h in ((-.03, 1.96, 2., .46, .62), (.06, 1.27, -3., .43, .56)):
        with s.at(x, 0, z):
            c, d = cos(math.radians(a)), sin(math.radians(a)); G = np.array([[((p - .5) * w * c + h * q * d, -.012 - .05 * q ** 3 - .02 * q * abs(2 * p - 1) ** 2, (p - .5) * w * d - h * q * c) for p in u] for q in v]); sheet(s, G, 1 - v, u, PLAN, edge=.002, two=True)
            for g in (-1, 1): k = g * w * .44; s.lathe([(0, .009), (.006, .008), (.01, 0)], 'iron', 6, (k * c, -.012, k * d - .02), (0, -1, 0))


@Z.mesh('HallBarrel', nanite=False, rt=False, seed=44, foot=None, leak=False)
def hbarrel(s): indoors(s); Q.barrel(s, snow=False); s.hull_box(-.36, .36, -.36, .36, 0, .96)


@Z.mesh('HallCrate', nanite=False, rt=False, seed=45, foot=None, leak=False)
def hcrate(s): indoors(s); Q.crate(s, w=.78, snow=0); s.hull_box(-.4, .4, -.4, .4, 0, .74)


@Z.mesh('HallCandles', nanite=False, rt=False, seed=46, foot=None, leak=False)
def candles(s):
    """Three thick candles on an iron plate, for tables and the altar."""
    indoors(s); s.lathe([(0, .13), (.012, .15), (.025, .15), (.02, .11)], 'iron', 14); r = s.rng
    for x, y, h, k in ((-.055, .02, .2, .032), (.05, .045, .13, .03), (.012, -.06, .08, .034)):
        s.lathe([(.015, k * 1.15), (.03, k), (h, k * .96), (h + .004, k * .7), (h - .006, .004)], 'Canvas', 12, (x, y, 0), sharp=.6, tone=.95); s.tube((x, y, h - .01), (x, y, h + .018), .002, .002, 'iron', 4); a = r.uniform(0, 3)
        for q in (0, pi / 2): e = np.array((cos(a + q), sin(a + q), 0)) * .021; b = np.array((x, y, h + .004)); u = np.array((0, 0, .075)); s.face([b - e, b + e, b + e + u, b - e + u], (-sin(a + q), cos(a + q), 0), [(0, 0), (1, 0), (1, 1), (0, 1)], 'Flame', .5, uv1=[(0, 0), (1, 0), (1, 1), (0, 1)], fixed=(1., q / 3, 0., 1.))
    s.lights.append(dict(kind='candles', at=[0., 0., .32]))


@Z.mesh('HallTapers', nanite=False, rt=False, seed=49, foot=None, leak=False)
def tapers(s):
    """The flames of the standing candelabra (Tripo), one on every candle, and their light."""
    indoors(s)
    for x, y, z in ((0., 0., 2.245), (-.216, -.322, 1.9), (.378, .009, 1.898), (.158, .322, 1.897), (.185, -.327, 1.889), (-.376, .009, 1.885)):
        with s.at(x, y, z, s.rng.uniform(0, 90)): Q.flame(s, .085, .18)
    s.lights.append(dict(kind='candles', at=[0., 0., 2.5]))


def place():
    for i in range(NB): Z.put('HallBayB' if i % 2 else 'HallBayA', 0, BAY * i, 0, 0)
    for m in ('HallApse', 'HallSouth', 'HallFloor'): Z.put(m, 0, 0, 0)
    for i in range(NB + 1):
        for g in (-1, 1): Z.put('HallPier', g * XP, BAY * i + (.12 if i == 0 else 0), 0, -90 * g); Z.put('HallRespond', g * XA, BAY * i + (.1 if i == 0 else -.1 if i == NB else 0), 0, -90 * g); Z.put('Capital', g * XP, BAY * i + (.12 if i == 0 else 0), ZA - .95, 45 * (i * 3 + g), (1.25, 1.25, 1.)); Z.put('Capital', g * XA, BAY * i, ZA - .84, 45 * (i * 5 - g), (.94, .94, .88))
    # gunsmith and forge, in the arches on the left
    Z.put('GunBench', -4.3, 9.5, 0, 90, .97); Z.put('HallCandles', -4.12, 8.68, .717, 130, 1.1); Z.put('MasterForge', -5.0, 13.3, 0, 65, .92, fire='smithy'); Z.put('Anvil', -3.15, 12.3, 0, 65); Z.put('Grindstone', -7.0, 11.9, 0, 120); Z.put('WeaponRack', -8.3, 9.5, 0, 90); Z.put('SpearRack', -8.35, 5.7, 0, 90); Z.put('ArmourStand', -8.35, 7.6, 0, 80); Z.put('ArmourStand', -8.35, 13.6, 0, 100)
    Z.put('HallBarrel', -3.45, 11.35, 0, 20, .86); Z.put('ScrollBarrel', -3.65, 7.0, 0, 40, .8); Z.put('MusketStand', -6.9, 7.7, 0, 60); Z.put('HallDraft', -3.0, 7.55, .002, 25); Z.put('HallDraft', -2.72, 7.95, .006, -14); Z.put('HallPlans', -4.36, 7.25, 0, 45)
    # maps, books, alchemy, in the arches on the right
    Z.put('WarTable', 4.25, 9.3, 0, -90, (.92, .92, .75)); Z.put('HallCandles', 4.72, 8.62, .917, 20, 1.1); Z.put('HallCandles', 4.68, 10.12, .917, 80); Z.put('MapCabinet', 6.1, 9.4, 0, -90); Z.put('Books', 3.45, 11.35, 0, 30); Z.put('Bookshelf', 8.5, 5.0, 0, -90); Z.put('Bookshelf', 8.5, 6.42, 0, -90); Z.put('Bookshelf', 6.35, 13.3, 0, -90); Z.put('Alchemy', 4.6, 13.35, 0, -90, .92); Z.put('HallCandles', 4.32, 14.0, .82, 0, .95); Z.put('HerbCrate', 3.4, 12.3, 0, -70); Z.put('HerbCrate', 3.3, 14.35, 0, -100, .85); Z.put('Cauldron', 7.6, 15.9, 0, -40)
    Z.put('HallMap', 2.85, 7.75, .002, 68); Z.put('HallCrate', 3.05, 5.75, 0, -14, .72); Z.put('HallCrate', 7.9, 11.4, 0, 12); Z.put('HallCrate', 7.7, 12.3, 0, -8, .8)
    for x, y, z, a in ((4.05, 6.75, 0, -66), (4.1, 6.72, .53, -76), (4.3, 5.75, 0, -96)): Z.put('WarChest', x, y, z, a, .66)
    # the fire, rugs, furs, seats
    Z.put('HallPit', 0, 9.6, 0); Z.put('HallFire', 0, 9.6, 0); Z.put('HallRug', -2.3, 10.9, .002, 8, .85); Z.put('HallRug', 2.05, 9.0, .003, -7, .8); Z.put('HallCarpet', 0, 0, 0); Z.put('DeerHide', -1.8, 6.95, -.01, 14); Z.put('PeltBear', .62, 6.7, -.015, 80)
    Z.put('Armchair', -2.45, 11.3, 0, 38); Z.put('Armchair', 2.5, 11.35, 0, -36); Z.put('Backpack', -1.55, 8.75, 0, 35); Z.put('Books', 1.4, 8.75, 0, 10, .8); Z.put('Books', 1.62, 9.95, 0, 75, .65)
    # the dais
    for g in (-1, 1): Z.put('Candelabra', g * 3.05, 14.25, 0, 0, 1.05); Z.put('HallTapers', g * 3.05, 14.25, 0, 0, 1.05); Z.put('StatueKnight' if g < 0 else 'StatueWarden', g * 3.0, 19.55, DAIS, 32 * -g, .84); Z.put('Urn', g * 3.75, 17.0, DAIS, 0, .5); Z.put('HallCandles', g * .82, 16.75, DAIS + 1.005, 40 * g, 1.25)
    Z.put('AltarTable', 0, 16.75, DAIS); Z.put('Throne', 0, 19.45, TOP, 0, 1.); Z.put('Lectern', -2.55, 16.6, DAIS, 25)
    # the quiet north ends of the aisles: a knight's tomb and a reliquary
    Z.put('Tomb', -7.1, 17.8, 0); Z.put('Reliquary', 7.0, 18.1, 0); Z.put('HallCandles', -5.7, 17.1, .004, 0, 1.3); Z.put('HallCandles', 5.85, 17.5, .004, 50, 1.3); [Z.put('HallLampLow', g * 5.36, YE - .02, 2.7, 0) for g in (-1, 1)]
    # banners on the shafts, lanterns on the piers, reliefs and arms on the walls
    for i in range(1, NB):
        for g in (-1, 1): Z.put('HallBanner', g * (XN - .32), BAY * i, 7.1, -90 * g); Z.put('HallLantern', g * (XP - .43), BAY * i, 2.75, -90 * g)
    Z.put('CitadelCrest', 0, .02, 5.75, 180, .7)
    for g in (-1, 1): Z.put('AbbeyRelief', g * 6.95, .0, 2.62, 180, .9)
    for g in (-1, 1):
        Z.put('HallLampLow', g * 2.95, .03, 2.75, 180)
        for y in (1.5, 2.5, 3.5): Z.put('HallLampLow', g * (XA - .02), BAY * y - 1.2, 2.45, -90 * g)
    # daylight: at the windows of the apse and of the clerestory
    for i, (x, y, az) in enumerate(((-3.0, 20.25, 135.), (0., 21.3, 180.), (3.0, 20.25, 225.))): Z.portal('Apse%d' % i, x, y, 6.4, az, 1.6, 4., 215., 24., 6., colour=(180, 220, 255), shadows=1, bounce=1.)
    for g in (-1, 1): Z.portal('Clerestory' + 'WE'[g > 0], g * (XN - .1), BAY * 2.5, 10.7, -90 * g, 5., 1.6, 150., 15., -30., colour=(180, 220, 255), shadows=1, bounce=1.)


place()
if __name__ == '__main__': Z.main()
