"""Realism Step 4c: the way into the citadel (paintings 16, 17 and 18): the path to the bridge, the iron bridge, the gate with its stairs, the
vaulted porch, the ruined loggia, the terraces and the court.

  blender -b --factory-startup --python citadel_high.py -- [part/of | only CitadelBridge,CitadelGate | plan]

Replaces SM_VX_CitadelBridge, SM_VX_CitadelGate (citadel_meshes.py) and their lights. The walking route keeps its line, its widths and its heights:
check.py walks it. The cathedral is in cathedral.py, the overlook, the cloister and the hall behind its door in cloister.py."""
import sys; sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0])
from math import degrees
from zone import *
import highland_kit as K
import highland_props as Q
import gothic_kit as GK
from gothic_kit import cluster, QUAD, arch, on, rib, opening, f as bow
from chasm_pass import spans, posts_and_chains

DUMP = json.loads((ARCH / 'actors_dump.json').read_text())
Z = Zone('citadel', 'Citadel', ['CitadelBridge', 'CitadelGate'] + [a['label'][4:] for a in DUMP if a['label'].startswith('HCW_CitadelLight_')])
B = Place(173.24, 597.41, 336.0, -36.6); LB = 28.1                       # the bridge: y runs along it
G = Place(194.65, 626.27, 339.2, -36.6)                                  # the gate: y leads in, the portal lies in y = 0
P = Place(197.71, 635.15, 339.2, -12.)                                   # the porch, the terraces: y leads to the cathedral
STONE = ('ashlar', 'dress_a', 'dress_b'); DR = ('dress_a', 'dress_b'); UP = np.array([0, 0, 1.])
R_ = np.random.default_rng(16)


# ------------------------------------------------------------------ the path from the pass to the bridge (16)
PATH = [(171.5, 569.6), (170.9, 572.5), (169.5, 577.4), (169.45, 581.5), (169.8, 586.), (170.55, 590.), (171.6, 593.4), (173.0, 596.9)]
T0 = Place(170., 584., 337.)
@Z.mesh('CitadelPath', fallback=.05, seed=164, foot=T0.ground)
def path(s):
    """Painting 16: worn flagstones that wind to the bridge, a low rubble wall with an iron panel between stone piers, chain posts along the drop."""
    L = np.array(PATH); fine = np.array([L[0]] + [a + (b - a) * t for a, b in zip(L, L[1:]) for t in (.5, 1.)]); H = [ground(*p) for p in fine]; r = s.rng
    for (a, b, za, zb) in zip(fine, fine[1:], H, H[1:]):                 # slabs in rows across the way, each on the slope of the ground
        d = b - a; n = np.linalg.norm(d); d = d / n; q = np.array((d[1], -d[0])); k = max(1, round(n / .62))
        for i in range(k):
            x = -1.55 - r.uniform(-.25, .3)
            while x < 1.5:
                w = r.uniform(.5, 1.05); c = a + d * (i + .5) * n / k + q * (x + w / 2) + r.uniform(-.03, .03, 2); lx, ly, _ = T0.local(*c); edge = abs(x + w / 2) / 1.6
                if r.uniform() > .96 - .35 * max(0, edge - .55): x += w; continue
                z = ground(*c) - 337. + .045 - r.uniform(0, .03); s.sf = float(np.clip(.2 + .8 * edge ** 2 + r.uniform(-.15, .2), 0, 1)); s.stone((lx, ly, z - .05), (w - .03, n / k - .03, .13), degrees(math.atan2(q[1], q[0])), (r.normal(0, .7), r.normal(0, .7)), ('tread', 'dress_a', 'dress_b'), .02, .02); x += w
    s.sf = 1.
    for (a, b, za, zb) in zip(fine, fine[1:], H, H[1:]): d = (b - a) / np.linalg.norm(b - a); q = np.array((d[1], -d[0])); s.hull([(*T0.local(*(p + q * g * 1.6))[:2], z - 337. + e) for p, z in ((a, za), (b, zb)) for g in (-1, 1) for e in (-.5, .035)])
    g = lambda x, y: ground(x, y) - 337.
    # the west rim: rubble wall, pier, iron panel, pier, then posts and chains to the bridge
    rim = lambda x, y: T0.local(x, y)[:2]
    a, b = (163.9, 570.6), (163.6, 574.3); p, q = rim(*a), rim(*b); m = (np.array(p) + q) / 2; W = hypot(q[0] - p[0], q[1] - p[1]) / 2
    with s.at(m[0], m[1], g(163.7, 572.5), degrees(math.atan2(q[1] - p[1], q[0] - p[0]))): s.ruin(-W, W, -.5, lambda x: 1.02 - .1 * abs(x) + .05 * sin(x * 5), .62); s.hull_box(-W, W, -.31, .31, -.5, 1.05)
    for x, y, h in ((163.55, 574.75, 1.45), (163.5, 577.9, 1.62)): u = rim(x, y); s.pier(u[0], u[1], g(x, y), 4., .82, h, -.7, .2, .1)
    u, v = rim(163.55, 575.25), rim(163.5, 577.4); s.tracery_rail((*u, g(163.55, 575.2) + .1), (*v, g(163.5, 577.4) + .1), 1.05, .43, posts=2); s.hull([(x + e, y, z) for x, y in (u, v) for e in (-.06, .06) for z in (0.2, 1.8)])
    C = [(163.6, 578.6), (163.9, 581.), (164.5, 584.), (165.2, 587.), (166.3, 590.1), (167.6, 592.8), (168.9, 594.9)]; posts_and_chains(s, [(*rim(x, y), g(x, y)) for x, y in C], 2.6, 1.15)
    C = [(174.3, 574.0), (173.5, 577.4), (173.0, 581.), (173.0, 584.4), (173.3, 587.6)]; posts_and_chains(s, [(*rim(x, y), g(x, y)) for x, y in C], 3.2, 1.1)


# ------------------------------------------------------------------ the bridge (16, 17)
@Z.mesh('CitadelBridge', fallback=.04, resident=512, seed=36, foot=None)
def bridge(s):
    """Painting 17: flagstones between stone kerbs, ornate railings, two deep riveted lattice girders with raking struts, abutments of dark blocks."""
    s.contact = False; z = lambda y: .4 * y / LB; w = 2.44; H = 2.35
    s.way([(0, -1.3, -.03), (0, LB / 3, z(LB / 3)), (0, LB * 2 / 3, z(LB * 2 / 3)), (0, LB + .4, .4)], lambda i, t: (w, w), lambda i: 0, lift=.02, look='Flags', snow=(1., .22), deep=.5, cell=.5)
    for g in (-1, 1):
        for a, b in ((-1.3, LB / 2), (LB / 2, LB + .3)): s.course((g * 2.66, a, z(a)), (g * 2.66, b, z(b)), .5, .36, ('dress_a', 'dress_b', 'sill'), 1.05, up=-.2, snow=.75, b=.03); s.crest((g * 2.18, a, z(a)), (g * 2.18, b, z(b)), .62, .02, 0., .12, .8)
        s.box(*sorted((g * 2.4, g * 2.86)), -1.3, LB + .3, -.42, -.16, 'frame', axis=(0, 1, 0), skip='z+')
        s.tracery_rail((g * 2.66, .35, z(0) + .17), (g * 2.66, LB - .1, .57), 1.12, .46, posts=9); s.hull([(g * 2.66 + e, y, z(y) + h) for e in (-.07, .07) for y in (.2, LB) for h in (.1, 1.35)])
        s.girder((g * 2.5, -.3, -H - .42), (g * 2.5, LB + .1, -H - .02), H, .34, 1.9)
        for y in np.arange(.8, LB - .3, 1.9): s.box(*sorted((g * 2.66, g * 2.96)), y - .06, y + .06, z(y) - .4, z(y) - .24, 'iron', b=.01); s.bar([(y - .05, z(y) - .4), (y + .05, z(y) - .4), (y + .05, z(y) - .95), (y - .05, z(y) - .95)][::-1], *sorted((g * 2.66, g * 2.72)), 'iron', b=0.)
        for y0, y1, e in ((-.2, 7.6, 1), (LB + .1, LB - 7.4, -1)):         # struts from the abutments
            for k in (0, 1):
                a, b = np.array((g * (2.5 - .34 * k + .17), y0, -11.5 + .3 * (e < 0))), np.array((g * (2.5 - .34 * k + .17), y1, -H - .45 + z(y1))); s.tube(a, b, .13, .13, 'iron', 8)
            for t in np.linspace(.12, .88, 6): a, b = np.array((g * 2.67, y0, -11.5)), np.array((g * 2.67, y1, -H - .4)); c = a + (b - a) * t; s.box(*sorted((g * 2.3, g * 2.7)), c[1] - .05, c[1] + .05, c[2] - .05, c[2] + .05, 'iron', b=.01)
    for i, y in enumerate(np.arange(.65, LB, 1.9)):                      # cross beams, sway bracing, the planks of the deck
        s.box(-2.4, 2.4, y - .09, y + .09, z(y) - .74, z(y) - .24, 'iron', axis=(1, 0, 0), b=.012); s.box(-2.4, 2.4, y - .06, y + .06, z(y) - H - .4, z(y) - H - .26, 'iron', axis=(1, 0, 0), b=.01)
        if y + 1.9 < LB:
            for a, b in ((-2.35, 2.35), (2.35, -2.35)): s.tube((a, y, z(y) - H - .33), (b, y + 1.9, z(y) - H - .32), .035, .035, 'iron', 6, (False, False))
        if i % 2 == 0:
            for a, b in ((-2.35, 2.35), (2.35, -2.35)): s.tube((a, y, z(y) - H - .3), (b, y, z(y) - .7), .04, .04, 'iron', 6, (False, False))
    F = np.array([(-2.6, -1., -.25), (2.6, -1., -.25), (2.6, LB, .15), (-2.6, LB, .15)]); m, uv = s.mapping(F, (0, 0, -1), (0, 1, 0), 'Planks'); s.face(F, (0, 0, -1), uv(F), m, .3)
    for y0, y1, x, low, top, face in ((-4.6, .15, 3.7, -34., -.18, 1), (LB - .1, LB + 5.2, 4.75, -56., .28, 0)):   # the abutments: battered blocks, a string course, a relieving arch
        n = 4; zz = np.r_[np.linspace(low, -13., 3), -4.6, top]
        for i, (a, b) in enumerate(zip(zz, zz[1:])):
            e = .26 * (len(zz) - 2 - i); c = 2.6 if b < -12 else 1.1
            for sd in 'SENW':
                if sd == ('S' if face else 'N') and b > -30: continue
                s.block(-x - e, x + e, y0 - (0 if face else e), y1 + (e if face else 0), a, b, 'Rubble', sides=sd, top=False, hull=False, cell=c)
            if i: s.floor(-x - e - .26, x + e + .26, y0 - .26, y1 + .26, a, 'Rubble', cell=2.)
            for sx, sy in ((-1, 0), (1, 0), (-1, 1), (1, 1)):
                if a > -14: s.quoins(sx * (x + e), (y1 + (e if face else 0)) if sy else (y0 - (0 if face else e)), a, b, sx, 1 if sy else -1, H=.44, long=.85, short=.5)
        s.hull_box(-x, x, y0, y1, low, top)
        with s.at(0, y1 if face else y0, 0, 180 if face else 0):
            s.belt(-x - .05, x + .05, top - .34, .36, .16, 'coping', 1.1, .9); s.belt(-x - .3, x + .3, -4.7, .24, .14, 'cornice', 1., .7)
            h = dict(x0=-1.7, x1=1.7, z0=-9.5, z1=-5.4, rise=1.9, pointed=True)
            with s.at(0, -.05): s.ring(h, .4, -.05, .12, 13); s.studs(-x + .6, x - .6, -12., -5., [h], 26)
            for g in (-1, 1): s.buttress(g * (x - .75), 1.1, -13., [(-5.6, 1.15), (-2.2, .7)], course=.55)
    s.floor(-3.7, 3.7, -4.6, .15, -.18, 'Rubble'); s.floor(-4.75, 4.75, LB - .1, LB + 5.2, .28, 'Rubble')
    for g in (-1, 1): s.pier(g * 2.66, -.05, .05, 0., .56, 1.42, -.4)


# ------------------------------------------------------------------ the gate (16, 17)
def gate_lantern(s, x, y, z, k=1., kind='arcade'): Q.wall_lantern(s, x, y, z, .46, kind, k)


@Z.mesh('CitadelGate', fallback=.05, resident=512, seed=17, foot=G.ground)
def gate(s):
    """Painting 17: a steep crocketed gable over a deep pointed arch, pinnacled buttresses, two lanterns, broad steps between sloping cheek walls."""
    w, zs, r = 1.62, 3.05, 2.3; X = 4.0; ze, ri = 5.55, 5.7
    # the steps: eleven risers, a landing
    s.way([(0, -7.806, -2.8), (0, -3.0, 0), (0, 1.2, 0)], lambda i, t: (3.55 + .5 * t, 3.55 + .5 * t) if i == 0 else (4.05, 4.05), lambda i: 11 if i == 0 else 0, lift=.0, look='Flags', snow=(1., .3), width=1.5, deep=1.2)
    for g in (-1, 1):                                                    # cheek walls with a sloping coping, posts at both ends
        a, b = np.array((g * 3.9, -7.7, -2.8)), np.array((g * 4.36, -3.1, 0.)); u = [(p_ + (0, 0, .62)) for p_ in (a, b)]; o = np.array((g * .26, 0, 0))
        for k in (-1, 1): p_, q_ = (u[0] + o * k, u[1] + o * k); (p_, q_) = (p_, q_) if g * k > 0 else (q_, p_); s.panel(p_, q_, -4.6, 'Rubble', .8)
        s.course(u[0], u[1], .68, .2, ('coping', 'dress_a'), .95, up=-.02, snow=.9, thick=.13, b=.035); s.hull([(*(p_ + e)[:2], z_) for p_, t_ in zip((a, b), (.8, .8)) for e in (o, -o) for z_ in (p_[2] - 1.2, p_[2] + t_)])
        s.pier(g * 3.86, -7.95, -2.8, 0., .74, 1.35, -2.2, .2, .1); s.pier(g * 4.42, -2.72, 0., 0., .74, 1.3, -2.4, .2, .1)
        q = [(g * 4.42, -2.4, .62), (g * 4.42, .1, .62)]; s.course(*q, .5, .2, 'coping', .85, up=-.02, snow=.9, b=.035)
        for k in (-1, 1): p_, q_ = [np.array(v) + (g * .2 * k, 0, 0) for v in q]; (p_, q_) = (p_, q_) if g * k > 0 else (q_, p_); s.panel(p_, q_, -2.4, 'Rubble', .8)
        s.hull_box(*sorted((g * 4.2, g * 4.64)), -2.4, .1, -1., .8)
    # the front: five orders, the gable
    hole, d = s.orders(w, 0., zs, r, [(.36, .42), (.34, .4), (.32, .4), (.3, .36)], -.02, 17, roll=.07); W = w + 1.32; hole = dict(hole, z0=-.5); s.wall(-X, X, -.5, ze, [dict(hole, depth=.02)], 'Rubble', .8)
    s.gable_wall(X, ze, ri, 'Rubble'); s.coped_gable(X + .05, ze, ri, -.22, .5, leaf=.34, step=.72, wide=.36, cross=1.35)
    s.mold(on(arch(0, W, zs, r + 1.32, 28, .12)), [(-.2, .0), (-.24, .06), (-.16, .17), (.06, .22), (.06, -.02), (-.08, -.02)], DR, stones=19, ends=True)
    for g in (-1, 1): a = np.array((g * (W + .1), zs + .1)); s.box(*sorted((g * (W + .02), g * (W + .46))), -.3, .05, zs - .3, zs - .02, 'cornice', b=.03)
    q = GK.foil(3, .52, 90); s.mold(np.stack([q[:, 0], 0 * q[:, 0] - .05, 8.5 + q[:, 1]], 1), GK.bar(.12, .2), 'dress_b', closed=True); t = np.linspace(0, 2 * pi, 33)[:-1]; s.mold(np.stack([.66 * np.cos(t), 0 * t - .05, 8.5 + .66 * np.sin(t)], 1), GK.bar(.16, .26), DR, closed=True, stones=12)
    s.studs(-X + .8, X - .8, 5.9, 8.0, [dict(x0=-.9, x1=.9, z0=7.6, z1=9.4), dict(x0=-2.2, x1=2.2, z0=0, z1=6.9)], 9)
    for g in (-1, 1):                                                    # the pinnacled buttresses with the lanterns
        x = g * (X + .28); s.buttress(x, 1.05, -.6, [(2.3, .95), (4.7, .62)], course=.42); s.box(*sorted((x - .56, x + .56)), -.78, .5, 5.15, 5.5, 'cornice', axis=(1, 0, 0), b=.04); s.pinnacle(x, -.18, 5.5, .82, 1.7, 2.9, leaf=.2)
        with s.at(x, -1.0): gate_lantern(s, 0, 0, 2.62, 1.12, 'portal')
        with s.at(g * X, 0, 0, 90 * g): s.wall(-.05, 6.0, -.6, ze, [], 'Rubble', .9) if g > 0 else s.wall(-3.6, .05, -.6, ze, [], 'Rubble', .9); s.belt(*((0., 6.0) if g > 0 else (-3.6, 0.)), ze - .3, .3, .14, 'cornice', .9, .8)
        s.hull_box(*sorted((g * W, g * (X + .8))), -.9, 1.2, -1., ze); s.hull_box(*sorted((g * w, g * X)), .3, 4.2, -1., ze); s.hull([(g * W, y, zs) for y in (-.2, 1.6)] + [(g * v, y, zs + h) for v, h in ((W, r + 1.4), (.9, r + 1.4)) for y in (-.2, 1.6)])
    s.hull_box(-X, X, -.1, 4.2, zs + r, ze + .4)
    # the roof behind the gable, the passage
    s.gable_roof(X + .02, .35, 4.6, ze, ri - .35, eave=.3, front=None, back=.1, snow=.7, barge=False, rafters=False, ice=.6)
    s.floor(0., X, 4.4, 6.1, ze, 'Rubble'); s.snow((0., 4.5, ze + .01), (X, 4.5, ze + .01), (X, 6.1, ze + .01), (0., 6.1, ze + .01), .2, .95, .3)
    with s.at(0, 4.6, 0, 180): s.gable_wall(X, ze, ri, 'Rubble'); s.wall(-X, X, 4.0, ze, [], 'Rubble')
    s.tunnel(w, d - .1, 4.75, zs, r, 0., 'Rubble', every=1.55, floor=None); s.floor(-w, w, .9, 4.75, .0, 'Flags', cell=.7); s.hull_box(-w - .4, w + .4, .9, 4.9, -.6, 0.)
    with s.at(-w, 3.0, 0, 90): gate_lantern(s, 0, 0, 2.35, .9, 'gate')
    s.inside = lambda x, y, z: abs(x) < w + .02 and y > 1.9 and z < 5.6
    s.flags([(-1.9, -2.9), (1.9, -2.9), (1.9, -.1), (-1.9, -.1)], .045, snow=.35, hull=False, bed=None); s.drift([(-3.95, -.1), (-W, -.1)], .7, .25, side=1); s.drift([(W, -.1), (3.95, -.1)], .7, .25, side=1)


# ------------------------------------------------------------------ the porch (18)
@Z.mesh('CitadelPorch', fallback=.05, seed=18, foot=lambda x, y: 0. if y < 5.3 else P.ground(x, y))
def porch(s):
    """Painting 18: two vaulted bays; the left arch opens to the court, broad steps climb through the right one to the upper terrace."""
    zs, r = 3.6, 4.4; W0, W1, E1 = -5.95, .95, 7.25; S0, N0 = -4.3, 4.3; T = 1.05; top = 9.25; hw = opening(-2.5, 2.45, 0., 3.6, 3.3); he = opening(4.1, 2.15, 0., 3.6, 3.3)
    ho = opening(.7, 2.2, 0., 1.8, 1.25); door = opening(1.85, 1.1, 0., 2.0, 1.1)
    with s.at(0, N0): s.twin(-7.4, 8.4, -.6, top, [dict(hw, z0=-.6), dict(he, z0=-.6)], T, 'Rubble', cell=.9, ends='WE')
    with s.at(0, S0, 0, 180): s.twin(-8.4, 7.4, -.6, top, [dict(ho, x0=-2.9, x1=1.5, z0=-.6)], 1.55, 'Rubble', cell=.9, ends='WE')      # seen from inside; the passage of the gate ends in its opening
    with s.at(-6.3, 0, 0, 90): s.twin(-4.3, 4.3, -.6, top, [], 1.1, 'Rubble', cell=.9, ends='')
    with s.at(7.6, 0, 0, -90): s.twin(-4.3, 4.3, -.6, top, [dict(door, z0=-.6)], .8, 'Rubble', cell=.9, ends=''); s.arcade(1.85, 1.1, 0, 2.0, 1.1, .5, d=.14, both=False, soffit=False)
    s.floor(-7.4, 8.4, S0 - 1.55, N0 + T, top, 'Rubble')
    for x0, x1, e in ((W0, W1, 'NESW'), (W1, E1, 'NESW')): s.vault(x0, x1, S0, N0, zs, r, (.27, .3, .075), e, (.5, .4, .1), n=10)
    A = cluster(.40, [(a, .42, .16) for a in (-150, -90, -30, 30, 90, 150)] + [(a, .43, .1) for a in (-120, -60, 0, 60, 120, 180)]); Cn = cluster(.30, [(a, .34, .14) for a in (0, 60, 120, 180, 240, 300)])
    for x, y, q, k in ((W1, N0, A, 1.05), (W0, N0, Cn, .95), (W0, S0, Cn, .95), (E1, N0, Cn, .95), (E1, S0, Cn, .95)): s.column(x, y, 0., zs, q, k)
    s.pillar(W1, S0, A, GK.head(zs, 1.), DR, .7); s.lathe([(2.72, .0), (2.78, .1), (2.9, .16), (3.02, .3), (3.1, .4)], DR, 14, (W1, S0, 0), sharp=.6)      # over the way in from the gate the ribs rest on a corbel
    big = cluster(.62, [(a, .60, .17) for a in (-160, -125, -90, -55, -20)] + [(a, .62, .1) for a in (-142, -107, -72, -38)]); s.pillar(W1, N0 + .1, big, GK.foot(0., 1.1) + GK.head(zs, 1.05), DR, .7); s.leaves(W1, N0 + .1, big, zs, 1.05, size=.22)
    with s.at(0, N0 + T / 2):                                             # the mouldings of the two great arches, their jambs with shafts
        for h, n in ((hw, 21), (he, 19)):
            c, w = (h['x0'] + h['x1']) / 2, (h['x1'] - h['x0']) / 2; s.arcade(c, w, 0., 3.6, 3.3, T, stones=n, d=.24)
            for g in (-1, 1):
                for y in (-T / 2 + .02, T / 2 - .02): s.lathe([(0, .19), (.18, .19), (.24, .15), (.34, .17), (.42, .115), (3.1, .115), (3.14, .15), (3.18, .115), (3.42, .17), (3.44, .2), (3.58, .21), (3.6, .17)], DR, 12, (c + g * (w - .06), y, 0), sharp=.8)
                s.box(*sorted((c + g * (w - .16), c + g * (w + .02))), -T / 2 + .14, T / 2 - .14, 0, 3.6, DR, axis=(0, 0, 1), skip='z- z+', b=.03)
    for x, g in ((-4.95, 1), (-.05, -1), (1.95, 1), (6.25, -1)): s.hull_box(*sorted((x, x + g * -.12)), N0, N0 + T, 0, 3.6)
    s.hull_box(.2, 1.7, 3.6, 5.3, 0., 5.)
    # the steps through the right arch: seven risers, cheek walls
    n = 7; y0, y1 = 1.15, 6.33; run = (y1 - y0) / n
    for i in range(n):
        z = 1.8 * (i + 1) / n; a = y0 + i * run; cut = np.r_[2.0, np.sort(s.rng.uniform(2.7, 5.5, 2)), 6.2]
        for p, q in zip(cut, cut[1:]): s.box(p + .004, q - .004, a, a + run + .1, z - .2, z + s.rng.uniform(-.004, .003), ('tread', 'dress_a'), axis=(1, 0, 0), skip='z-', b=.03)
        s.box(2.0, 6.2, a + .05, a + .1, z - .3, z - .19, 'dress_b', skip='y+ z+ z-', b=0.); s.hull_box(2.0, 6.2, a, y1 + .3, -.4, z)
        s.loaf(2.02, 2.75, a + .02, a + run, z + .002, .07, .75); s.loaf(5.4, 6.18, a + .02, a + run, z + .002, .08, .85)
    for x in (1.76, 6.4):                                                # cheek walls: rubble under a sloping coping
        a, b = np.array((x, y0 - .35, .55)), np.array((x, y1 - .1, 2.36))
        for k in (-1, 1): p, q = (a + (.2 * k, 0, 0), b + (.2 * k, 0, 0)); s.panel(*((p, q) if k > 0 else (q, p)), -.3, 'Rubble', .7)
        with s.at(x, y0 - .35): s.wall(-.2, .2, -.3, .55, [], 'Rubble')
        with s.at(x, y1 - .1, 0, 180): s.wall(-.2, .2, .3, 2.36, [], 'Rubble')
        s.course(a - (0, .06, 0), b, .54, .19, ('coping', 'dress_a'), 1., up=-.01, snow=.85, thick=.11, b=.035); s.hull([(x + e, *v) for e in (-.22, .22) for v in ((a[1], -.3), (a[1], .74), (b[1], -.3), (b[1], 2.5))])
    # the floor: slabs, snow blown in through the arches
    s.sf = 1.; s.flags([(-6.3, -4.3), (7.6, -4.3), (7.6, 1.15), (1.55, 1.15), (1.55, 4.3), (-6.3, 4.3)][:4] + [(-6.3, 1.15)], .012, (.7, 1.5), (.55, .95), snow=.12, hull=False, bed=None); s.flags([(-6.3, 1.15), (1.55, 1.15), (1.55, 5.35), (-6.3, 5.35)], .012, (.7, 1.5), (.55, .95), snow=.3, hull=False, bed=None); s.floor(-6.3, 7.6, -5.9, 5.35, -.03, 'Rubble'); s.hull_box(-6.3, 7.6, -6., 5.4, -.6, .0)
    s.drift([(-4.95, 5.2), (-4.95, 3.2)], .9, .3, side=1); s.drift([(1.5, 1.2), (1.5, 5.2)], .7, .28, side=-1); s.drift([(-6.2, 3.7), (-5.9, 3.7), (-4.9, 3.7)], .8, .2, side=1); s.drift([(6.65, 1.0), (7.5, 1.0)], 1.2, .3); s.snow((-4.6, 3.4, .015), (.2, 3.4, .015), (.2, 5.3, .015), (-4.6, 5.3, .015), .06, .5, .2)
    for x, y in ((-4.2, 1.9), (-.3, 2.5)): t = np.linspace(0, 2 * pi, 17)[:-1]; s.sweep([(x + .24 * cos(a), y + .24 * sin(a), .05) for a in t], .032, 'iron', 7, closed=True); s.box(x - .1, x + .1, y + .2, y + .34, 0, .09, 'iron', b=.02)
    with s.at(-5.64, 3.99, 0, 45): gate_lantern(s, 0, 0, 2.55, 1.05)      # on the pier, pointing into the bay
    with s.at(W1, N0 - .72): gate_lantern(s, 0, 0, 2.45, 1.0)
    # outside: string courses, buttresses, a broken parapet
    for a, L, x, y in ((0, 0, 0, 0),): pass
    with s.at(0, N0 + T, 0, 180):
        s.belt(-8.4, 7.4, top - .36, .34, .16, 'cornice', 1., .8); s.buttress(6.9, .95, -.6, [(3.2, .8), (6.4, .5)], course=.45)
        s.ruin(-8.4, 7.4, top, lambda x: top + max(.12, .95 + .5 * sin(x * .9 + 1.) - .3 * (abs(x) > 6.5)), .55)
    with s.at(-7.4, 0, 0, -90): s.belt(-5.3, 5.8, top - .36, .34, .16, 'cornice', 1., .8); [s.buttress(x, 1., -4.5, [(3.0, .9), (6.2, .55)], course=.5) for x in (-4.6, 0., 4.9)]; s.ruin(-5.3, 5.8, top, lambda x: top + max(.1, .7 + .5 * sin(x * 1.3)), .5)
    with s.at(8.4, 0, 0, 90): s.belt(-5.8, 5.3, top - .36, .34, .16, 'cornice', 1., .8); s.ruin(-5.8, 5.3, top, lambda x: top + max(.1, .8 + .5 * sin(x * 1.1 + 2)), .5); s.buttress(-4.9, 1., -.6, [(3.0, .9), (6.2, .55)], course=.5)
    with s.at(0, S0 - 1.55): s.belt(-7.4, 8.4, top - .36, .34, .16, 'cornice', 1., .8)
    s.snow((-7.2, S0 - 1.4, top + .02), (8.2, S0 - 1.4, top + .02), (8.2, N0 + .6, top + .02), (-7.2, N0 + .6, top + .02), .25, .95, .5)
    s.inside = lambda x, y, z: -6.3 < x < 7.6 and -5.8 < y < 3.4 and .25 < z < 8.2 and not (x > 1.5 and y > .8 and z < 2.6)


# ------------------------------------------------------------------ the lower terrace with the loggia (16, 17)
def seg(s, p, q, low, look='Rubble', cell=1.6, course=True):
    """A retaining wall under the edge p -> q (seen from the right of that way), with quoins, a coping course and a string course."""
    s.panel(p, q, low, look, cell); L = np.linalg.norm(np.asarray(q, float) - p)
    if course: s.course(p, q, .5, .24, ('coping', 'dress_a'), 1.1, up=-.2, side=-.12, snow=.8, b=.035); s.course(np.asarray(p, float) - (0, 0, 2.6), np.asarray(q, float) - (0, 0, 2.6), .3, .22, 'cornice', 1., side=0., snow=.6)


@Z.mesh('CitadelLoggia', fallback=.05, resident=256, seed=171, foot=lambda x, y: max(0. if y > -.3 else -99., G.ground(x, y)))
def loggia(s):
    """Painting 17: beside the gate a ruined vaulted walk with a broken top, a terrace with a railing on a wall with blind arches over the abyss."""
    E = [G.local(*p)[:2] for p in ((207.75, 616.05), (213.7, 621.6), (214.2, 636.9))]; r = s.rng; X1 = E[0][0]; A, C, D = np.array((*E[0], 0.)), np.array((*E[1], 0.)), np.array((*E[2], 0.)); O = np.array((4.3, -.5, 0.)); A[1] = -.5
    corner = [G.local(*P.world(x, y)[:2])[:2] for x, y in ((8.4, 5.4), (8.4, -5.8))]
    # floor: slabs near the loggia, worn paving behind it
    front = [(4.3, -.45), (X1 - .1, -.45), (X1 + 1.2, 5.4), (4.3, 5.4)]; s.flags(front, .03, (.6, 1.3), (.5, .85), snow=.45, bed='Rubble', deep=1.2)
    rest = np.array([(4.3, 5.4), (X1 + 1.2, 5.4), tuple(C[:2]), tuple(D[:2]), corner[0], corner[1]]); c = rest.mean(0)
    for a, b in zip(rest, np.roll(rest, -1, 0)): T_ = np.array([(*c, .0), (*a, .0), (*b, .0)]); m, uv = s.mapping(T_, (0, 0, 1), (1, 0, 0), 'Flags'); s.face(T_, (0, 0, 1), uv(T_), m, .5); s.hull([(*v, z) for v in (c, a, b) for z in (-1.2, 0.)])
    # the walls under it
    for p, q, low in ((O, A, -19.), (A, C, -24.), (C, D, -15.)): seg(s, p, q, low)
    for (x, y), (a, b) in ((A[:2], (1, -1)), (C[:2], (1, 1))): s.quoins(x, y, -16., -.25, a, b, H=.42, long=.8, short=.48)
    s.hull([(*v, z) for v in (O[:2], A[:2], C[:2], (C[0] - 3, C[1] + 2), (4.3, 3.)) for z in (-20., -.3)])
    with s.at(0, -.5):                                                   # two blind arches and buttresses in the face of painting 17
        for c_, w_ in ((8.4, 1.5), (13.2, 2.0)):
            h = dict(x0=c_ - w_, x1=c_ + w_, z0=-9.5, z1=-3.2, rise=w_ * 1.35, pointed=True); s.ring(h, .42, -.12, .1, 13); s.mold(on(arch(c_, w_, h['z1'] - h['rise'], h['rise'], 22), -.02), GK.HOOD, DR, stones=11); s.box(c_ - w_ - .3, c_ + w_ + .3, -.2, .05, -9.9, -9.5, 'sill', axis=(1, 0, 0), b=.04)
            q = np.array([(c_ - w_, -.03, -9.5), (c_ + w_, -.03, -9.5), (c_ + w_, -.03, h['z1'] - h['rise']), (c_ - w_, -.03, h['z1'] - h['rise'])]); m, uv = s.mapping(q, (0, -1, 0), (1, 0, 0), 'Rubble'); s.face(q, (0, -1, 0), uv(q), m, .22)
        for x in (5.6, 10.7, X1 - .7): s.buttress(x, 1.1, -19., [(-9., 1.7), (-4.2, 1.1), (-1., .6)], course=.6)
    # railing, posts
    for p, q, n in ((O + (.75, .22, 0), A + (-.25, .22, 0), 5), (A + (-.22, .25, 0), C + (-.22, -.1, 0), 3), (C + (-.25, .1, 0), D + (-.3, -.2, 0), 6)): s.tracery_rail(p, q, 1.1, .45, posts=n); s.hull([(*(v[:2] + e), z) for v in (p, q) for e in ((-.06, -.06), (.06, .06)) for z in (0., 1.35)])
    for v in (A, C): s.pier(v[0] - .25, v[1] + .2, 0., 0., .62, 1.38, -.3)
    # the walk: two arches in front, two behind, one at the end; its top has fallen
    w, zs, rr = 1.72, 2.95, 2.55; c0, c1 = 7.05, 11.25; F, H = .75, 5.0
    tf = lambda x: 7.6 - .28 * max(0, x - 8.6) + .55 * sin(x * 2.1) + .35 * sin(x * 4.7 + 1) - 1.7 * max(0, x - 12.4); tb = lambda x: 6.9 - .2 * max(0, x - 7) + .6 * sin(x * 1.7 + 2)
    for y, top in ((F, tf), (H, tb)):
        with s.at(0, y): s.coursed(4.75, 13.55, 0., top, [(c0, w, zs, rr), (c1, w, zs, rr)], .85, .34, gone=.3); [s.gothic((c, w, zs, rr), 0., .85, .34) for c in (c0, c1)]; [s.hull_box(a, b, -.42, .42, 0, 6.4) for a, b in ((4.75, c0 - w), (c0 + w, c1 - w), (c1 + w, 13.5))]; s.hull_box(4.75, 13.3, -.42, .42, zs + rr, 6.9)
    with s.at(13.12, (F + H) / 2, 0, 90): s.coursed(-1.72, 1.72, 0., lambda x: 6.2 - .5 * x + .4 * sin(x * 3), [(0, 1.3, zs, 2.0)], .8, .3, gone=.4); s.gothic((0, 1.3, zs, 2.0), 0., .8, .3)
    s.vault(4.85, 9.2, F + .3, H - .3, zs, 2.75, (.24, .27, .065), 'EW', (.42, .34, .085), cell=.7); s.snow((4.8, F - .4, 5.95), (9.3, F - .4, 5.95), (9.3, H + .4, 5.95), (4.8, H + .4, 5.95), .3, .97, .3); s.floor(4.8, 9.3, F - .4, H + .4, 5.9, 'Rubble')
    for t in (np.linspace(-1, -.42, 9), np.linspace(.55, 1, 7)): s.mold(np.stack([11.25 + 2.05 * t, (F + H) / 2 + 1.8 * t, zs + 2.75 * bow(t)], 1), rib(.24, .27, .065), DR, side=K.unit((-1.8, 2.05, 0)), out=UP, stones=max(3, len(t) // 2), ends=True)      # two stumps of the ribs of the fallen bay
    for x, y in ((9.15, F + .55), (9.15, H - .55), (13.0, F + .5)): s.column(x, y, 0., zs, cluster(.2, [(a, .22, .09) for a in range(0, 360, 90)]), .7)
    for i in range(16): z = r.uniform(.22, .5); s.stone((r.uniform(9.8, 14.6), r.uniform(1.2, 5.6), z * .4), (r.uniform(.35, .75), r.uniform(.3, .55), z), r.uniform(0, 180), r.uniform(-14, 14, 2), hull=z > .3)
    s.drift([(5.4, F + .45), (13.4, F + .45)], 1.1, .3, side=-1); s.drift([(4.9, F - .45), (5.3, F - .45)], .5, .3); s.drift([(13.6, 4.6), (13.6, 1.2)], .9, .35, side=-1); s.drift([(4.6, H + .5), (13.3, H + .5)], 1.2, .4, side=-1)


# ------------------------------------------------------------------ the upper terrace with the pavilion (18)
UT = 1.8; FIR = '/Game/Environment/Shared/Fab/Trees/SM_HC_Spruce_Full'
@Z.mesh('CitadelTerrace', fallback=.05, seed=181, foot=lambda x, y: UT if 5.3 < y < 34 and x > .3 else P.ground(x, y))
def terrace(s):
    """Painting 18, right: a vaulted pavilion on clustered piers at the head of the steps, wet flagstones, a railing over the valley, a ruined arch."""
    r = s.rng; X = 14.5; W = [(3.9, 11.6), (1.3, 30.75)]; N1 = 33.55; zs, ri = 5.05, 2.95; y0, y1 = 5.75, 11.0; xs = (.95, 9.15, 14.0)
    s.flags([(.4, 5.4), (X, 5.4), (X, 11.6), (.4, 11.6)], UT + .012, (.7, 1.5), (.6, 1.), snow=.12, deep=1.4); s.flags([W[0], (X, 11.6), (X, 18.5), (W[0][0] - .94, 18.5)], UT + .012, (.7, 1.5), (.6, 1.), snow=.4, deep=1.4); s.flags([(W[0][0] - .94, 18.5), (X, 18.5), (X, N1), W[1]], UT + .012, (.7, 1.5), (.6, 1.), snow=.62, deep=1.4, keep=lambda x, y: r.uniform() < 1.1 - .025 * (y - 18))
    # the walls round it
    a, b, c, d = (np.array((*v, UT + .1)) for v in ((.4, 11.6), (3.9, 11.6), W[1], (X, N1)))
    seg(s, (8.45, 5.35, UT + .1), (X, 5.35, UT + .1), -.4, cell=1.); seg(s, (X, 5.35, UT + .1), (X, N1, UT + .1), -22.); s.quoins(X, 5.35, -16., UT - .15, 1, -1, H=.42, long=.8, short=.48); seg(s, (.4, 11.6, UT + .1), (.4, 6.3, UT + .1), -.6, cell=1.); seg(s, (3.9, 11.6, UT + .1), (.4, 11.6, UT + .1), -.6, cell=1.); seg(s, c, b, -.8, cell=1.)
    s.hull_box(8.4, X, 5.35, 11.6, -3., UT - .5); s.hull([(*v, z) for v in ((X - 2, 5.4), (X, 5.4), (X, N1), (X - 2, N1)) for z in (-16., 1.)])
    # the pavilion
    q = cluster(.33, [(a, .35, .145) for a in range(0, 360, 60)] + [(a, .36, .08) for a in range(30, 390, 60)])
    for x in xs:
        for y in (y0, y1): s.column(x, y, UT, zs, q, .95)
    for x0, x1, e in ((xs[0], xs[1], 'NEW'), (xs[1], xs[2], 'NESW')): s.vault(x0, x1, y0, y1, zs, ri, (.27, .3, .075), e, (.5, .4, .1), n=10)
    tp = lambda k: (lambda x: 8.35 + .55 * sin(x * 1.3 + k) + .25 * sin(x * 3.1 + k))
    for (mx, my, yaw, L, holes, k) in ((7.475, y1 + .45, 180, 7.0, ((-(xs[0] + xs[1]) / 2 + 7.475, 3.6), (-(xs[1] + xs[2]) / 2 + 7.475, 1.98)), 1), (14.45, 8.375, 90, 3.1, ((0, 2.15),), 2), (.5, 8.375, -90, 3.1, ((0, 2.15),), 3), (11.6, 5.3, 0, 2.9, ((-.02, 1.98),), 4)):       # spandrels over the open sides
        with s.at(mx, my, 0, yaw):
            H = [opening(c_, w_, zs, zs + .02, ri + .0) for c_, w_ in holes]; s.twin(-L, L, zs - .02, 8.2, [dict(h, z0=zs - .02) for h in H], .9, 'Rubble', cell=.8, ends='WE'); s.belt(-L, L, 8.1, .28, .16, 'cornice', .95, .8)
            for h in H:
                with s.at(0, .45): s.arcade((h['x0'] + h['x1']) / 2, (h['x1'] - h['x0']) / 2, 0, zs, ri, .9, d=.2)
            with s.at(0, .45): s.ruin(-L, L, 8.38, lambda x: 8.38 + max(.1, .55 + .5 * sin(x * 1.7 + k)), .5)
    s.floor(.6, 14.4, 5.4, 11.4, 8.36, 'Rubble'); s.snow((.7, 5.5, 8.37), (14.3, 5.5, 8.37), (14.3, 11.3, 8.37), (.7, 11.3, 8.37), .26, .96, .45)
    # railings, the lamp's foot, the ruined arch at the far end, a broken parapet to the court
    for p_, q_, n in (((X - .28, 11.9, UT), (X - .28, 23.4, UT), 5), ((X - .28, 24.6, UT), (X - .28, N1 - .1, UT), 4), ((9.7, 5.55, UT), (13.4, 5.55, UT), 2), ((X - .28, 6.4, UT), (X - .28, 10.4, UT), 2)): s.tracery_rail(p_, q_, 1.1, .45, posts=n); s.hull([(v[0] + e, v[1] + e, z) for v in (p_, q_) for e in (-.06, .06) for z in (UT, UT + 1.35)])
    with s.at(0, 24., UT):
        o = (12.0, 1.4, 2.7, 2.35); top = lambda x: 6.9 - 1.15 * max(0, 11.2 - x) ** 1.25 - .55 * max(0, x - 13.2) + .3 * sin(x * 5); s.coursed(9.75, X - .1, -.1, top, [o], .85, .34, gone=.35); s.gothic(o, 0., .85, .34, cusps=False); s.hull_box(9.75, 10.6, -.42, .42, 0, 2.4); s.hull_box(13.4, X - .1, -.42, .42, 0, 5.)
        for i in range(12): z = r.uniform(.2, .46); s.stone((r.uniform(9.4, 13.8), r.uniform(-1.6, 1.8), z * .4), (r.uniform(.35, .75), r.uniform(.3, .55), z), r.uniform(0, 180), r.uniform(-14, 14, 2), hull=z > .32)
    e = K.unit(c - b); L = np.linalg.norm(c - b)
    for t0, t1, h in ((.0, .3, .95), (.36, .62, .7), (.7, .98, .9)):
        m = b + e * L * (t0 + t1) / 2; hw = L * (t1 - t0) / 2
        with s.at(m[0] + .3, m[1], UT, degrees(math.atan2(e[1], e[0]))): s.ruin(-hw, hw, -.1, lambda x: h - .35 * (abs(x) / hw) ** 4 + .1 * sin(x * 3), .5); s.hull_box(-hw, hw, -.25, .25, 0, h)
    s.drift([(X - .4, 12.), (X - .4, 23.)], 1.1, .35, side=-1, z=UT); s.drift([(1.1, 5.7), (1.1, 11.3)], .8, .3, side=1, z=UT); s.drift([(1.4, 10.9), (8.7, 11.9)], .7, .2, side=1, z=UT); s.snow((4.2, 12., UT + .02), (X - .5, 12., UT + .02), (X - .6, 33., UT + .02), (2.4, 30.4, UT + .02), .12, .55, .3); s.inside = lambda x, y, z: 1.2 < x < 13.8 and 6.2 < y < 10.6 and UT + .3 < z < 8.1


# ------------------------------------------------------------------ the court (18)
C0 = Place(194., 655., 339.2)
@Z.mesh('CitadelCourt', fallback=.05, seed=182, foot=C0.ground)
def court(s):
    """Worn slabs from the porch to the cathedral door, stone posts with chains, a broken rim wall, a ruined wall with a small door, two tall arches of a fallen
    transept (painting 16, between the cathedral and the gate)."""
    r = s.rng; g = lambda x, y: ground(x, y) - C0.z; loc = lambda x, y: np.array(C0.local(x, y)[:2]); line = np.array([(196.5, 641.3), (194.8, 646.), (191.2, 652.5), (186.6, 659.), (183.0, 663.3)])
    for a, b in zip(line, line[1:]):
        d = b - a; n = np.linalg.norm(d); d = d / n; q = np.array((d[1], -d[0])); k = max(1, round(n / .72))
        for i in range(k):
            x = -2.7 - r.uniform(-.4, .5)
            while x < 2.6:
                w = r.uniform(.6, 1.25); c = a + d * (i + .5) * n / k + q * (x + w / 2) + r.uniform(-.04, .04, 2); e = abs(x + w / 2) / 2.7; x += w
                if r.uniform() > .97 - .6 * max(0, e - .45): continue
                s.sf = float(np.clip(.25 + .75 * e ** 2 + r.uniform(-.15, .2), 0, 1)); s.stone((*loc(*c), g(*c) - .01 - r.uniform(0, .02)), (w - .035, n / k - .035, .13), degrees(math.atan2(q[1], q[0])), r.normal(0, .6, 2), ('tread', 'dress_a', 'dress_b'), .02, .02)
    s.sf = 1.; ends = []
    def post(x, y, h=.95, k=1.):                                         # a worn stone post
        u = loc(x, y); z = g(x, y); s.lathe([(-.4, .27 * k), (.12, .27 * k), (.16, .22 * k), (h * .78, .19 * k), (h * .82, .23 * k), (h * .9, .23 * k), (h, .13 * k), (h + .03, 0)], DR, 8, (*u, z), sharp=.9); s.loaf(u[0] - .16, u[0] + .16, u[1] - .16, u[1] + .16, z + h - .03, .1, .9); s.hull_box(u[0] - .2, u[0] + .2, u[1] - .2, u[1] + .2, z - .3, z + h); return (*u, z + h * .68)
    for pts in (((192.0, 641.6), (190.6, 645.8), (188.6, 650.4), (185.9, 655.), (183.4, 659.2)), ((199.6, 645.4), (198.2, 650.2), (195.4, 655.4), (191.8, 660.))):
        q = [post(*p) for p in pts]; [s.festoon(a, b, .42, .17, .1, .015) for i, (a, b) in enumerate(zip(q, q[1:])) if r.uniform() < .75]
    # the rim over the western gorge
    rim = [(186.4, 623.4), (183.2, 625.2), (181.9, 631.5), (181.6, 640.), (181.4, 649.), (180.2, 657.), (178.4, 662.)]
    for i, (a, b) in enumerate(zip(rim, rim[1:])):
        a_, b_ = loc(*a), loc(*b); m = (a_ + b_) / 2; hw = np.linalg.norm(b_ - a_) / 2; z0, z1 = g(*a), g(*b); zz = min(z0, z1); h = (1.05, 1.1, .9, 1.15, .8, 1.05)[i]
        with s.at(m[0], m[1], zz, degrees(math.atan2(b_[1] - a_[1], b_[0] - a_[0]))): s.ruin(-hw, hw, -.7, lambda x, h=h, k=i: h + (z1 - z0) * (x / hw + 1) / 2 + .18 * sin(x * 1.7 + k) - .5 * max(0, sin(x * .8 + k * 2) - .8) * 4, .62); s.hull_box(-hw, hw, -.31, .31, -.7, h)
    for p in rim[1:]: s.pier(*loc(*p), g(*p), r.uniform(-8, 8), .8, 1.5, -.8, .2, .1)
    # the ruined wall with a small door
    with s.at(*loc(202.4, 671.2), 341. - C0.z, -4.):
        o = (.1, .72, 1.75, 1.15); top = lambda x: 5.6 - .95 * max(0, x + .4) - .35 * max(0, -x - 2.) + .4 * sin(x * 3.2) + .2 * sin(x * 7); s.coursed(-3.9, 4.3, -.5, top, [o], .85, .32, gone=.35); s.gothic(o, 0., .85, .32); s.hull_box(-3.9, -.62, -.4, .4, -.5, 5.); s.hull_box(.82, 4., -.4, .4, -.5, 3.)
        for i in range(14): z = r.uniform(.2, .5); s.stone((r.uniform(-3, 5.), r.choice((-1, 1)) * r.uniform(.7, 1.7), z * .35), (r.uniform(.35, .8), r.uniform(.3, .6), z), r.uniform(0, 180), r.uniform(-15, 15, 2), hull=z > .35)
        s.drift([(-3.9, -.45), (-.8, -.45)], 1., .5); s.drift([(1., -.45), (4.4, -.45)], 1.2, .55)
    s.drift([tuple(loc(181.9, 632)), tuple(loc(181.75, 640)), tuple(loc(181.55, 649))], 1.3, .45, z=-.2)


@Z.mesh('GreatArches', fallback=.05, resident=128, seed=161, foot=lambda x, y: 0.)
def great_arches(s):
    """Painting 16: two tall arches of a fallen transept against the sky, between the cathedral and the gate."""
    r = s.rng; w, zs, ri = 3.05, 16.2, 6.0; top = lambda x: 25.4 - .5 * abs(x + 1.5) - .16 * max(0, x - 1) ** 1.6 + 1. * sin(x * .9 + 2) + .5 * sin(x * 2.3); ops = [(-4.05, w, zs, ri), (4.05, w, zs, ri)]
    s.coursed(-8.6, 8.6, -.6, top, ops, 1.35, .5, course=(.32, .48), length=(.55, 1.15), gone=.35, b=.035, hull=1.6)
    for o in ops: s.gothic(o, 0., 1.35, .5, inner=.24, n=17)
    q = cluster(.34, [(a, .36, .15) for a in range(0, 360, 45)])
    for x in (-7.35, 0., 7.35):
        s.hull_box(x - .9, x + .9, -.7, .7, 0, 17.)
        for g_ in (-1, 1): s.column(x, g_ * .72, 0., zs, q, 1.1, drum=.8, hull=False)
    for x in (-8.3, 8.3): s.buttress(x, 1.35, -.5, [(5.5, 2.0), (11., 1.4), (16., .8)], course=.55)
    with s.at(0, 0, 0, 180): [s.buttress(x, 1.35, -.5, [(5.5, 2.0), (11., 1.4), (15.6, .8)], course=.55) for x in (-8.3, 0., 8.3)]
    for i in range(26): z = r.uniform(.3, .75); s.stone((r.uniform(-8.5, 8.5), r.choice((-1, 1)) * r.uniform(1.4, 3.4), z * .3), (r.uniform(.5, 1.2), r.uniform(.4, .8), z), r.uniform(0, 180), r.uniform(-18, 18, 2), hull=True)
    for x in (-8.6, -1., 5.4): s.drift([(x, -.7), (x + 2.4, -.7)], 1.8, .7)


def place():
    Z.put('CitadelPath', T0.x, T0.y, T0.z)
    Z.put('CitadelBridge', B.x, B.y, B.z, B.yaw); Z.put('CitadelGate', G.x, G.y, G.z, G.yaw, label='CitadelGate'); Z.put('CitadelPorch', P.x, P.y, P.z, P.yaw); Z.put('CitadelLoggia', G.x, G.y, G.z, G.yaw); Z.put('CitadelTerrace', P.x, P.y, P.z, P.yaw); Z.put('CitadelCourt', C0.x, C0.y, C0.z); Z.put('GreatArches', 211.4, 686.4, 341.)
    # the lamps of paintings 16 and 17: before the bridge, on its left side, at the loggia, on the upper terrace
    for x, y, h, a in ((170.9, 596.2, None, 20), (*B.world(-2.16, 8.4)[:2], 336. + .4 * 8.4 / LB, -36.6), (*B.world(-2.16, 19.8)[:2], 336. + .4 * 19.8 / LB, -36.6), (*G.world(15.7, .55)[:2], 339.2, -36.6), (*P.world(13.6, 14.4)[:2], 339.2 + UT, -12)): Z.put('StreetLamp', x, y, h, a, lamp='post')
    # young firs with snow, as in painting 17
    for x, y, h, tall, a in ((*G.world(5.05, .35)[:2], 339.2, 3.4, 40), (*G.world(9.1, .1)[:2], 339.2, 2.6, 160), (*G.world(16.0, 4.4)[:2], 339.2, 5.6, 250), (186.9, 624.9, 338.7, 4.2, 10), (*P.world(12.9, 20.9)[:2], 339.2 + UT, 4.8, 80), (*P.world(5.2, 28.2)[:2], 339.2 + UT, 6.2, 300), (201.4, 658.6, 339.9, 5.4, 130)): Z.put(FIR, x, y, h, a, tall=tall)
    # sculpture: a tomb and a small stone chapel in the court, urns at the head of the steps, a relief in the porch, beasts on its corners
    x, y, _ = P.world(1.76, 6.55); Z.put('Urn', *P.world(.62, 6.95)[:2], 339.2 + UT, 168, .62); Z.put('Urn', *P.world(7.5, 6.95)[:2], 339.2 + UT, 168, .62); Z.put('Reliquary', 199.9, 664.4, None, -150); Z.put('Tomb', 187.2, 641.6, None, 68); Z.put('CloisterBrazier', *P.world(-5.2, -3.3)[:2], 339.2, 30, fire='brazier')
    Z.put('AbbeyRelief', *P.world(-6.28, -.4)[:2], 339.2 + 1.55, P.yaw + 90, .9)
    # daylight at the mouths of the porch and of the gate
    Z.portal('PorchCourt', *P.world(-2.5, 4.7)[:2], 342.4, 192., 5., 5., 80., 14.); Z.portal('PorchSteps', *P.world(4.1, 4.4)[:2], 344.0, 192., 4.6, 4.2, 60., 13.); Z.portal('StepsFront', *P.world(4.1, .3)[:2], 343.7, 348., 3.6, 3., 27., 9., pitch=-14.); Z.portal('GateMouth', *G.world(0, 3.4)[:2], 342.2, 36.6, 3., 4.4, 20., 14.)      # behind the orders of the arch: in front of them it lit them blue-white (16, 17)
    Z.portal('PavilionEast', *P.world(14.9, 8.4)[:2], 344.2, 282., 4.4, 5., 63., 15.); Z.portal('PavilionNorth', *P.world(5.05, 11.9)[:2], 344.2, 192., 8., 5., 60., 11.)


place()
if __name__ == '__main__': Z.main()
