"""Realism Step 4c: the overlook (painting 19), the cloister with the great door (painting 20), the hall behind it seen from outside, the bell tower.

  blender -b --factory-startup --python cloister.py -- [part/of | only Overlook,Cloister | plan]

Replaces SM_TH_Overlook, SM_TH_Cloister, SM_TH_Iron and, since the throne hall has its own map (Hub_ThroneHall, hub_hall.py), SM_TH_Hall, SM_TH_Props,
SM_TH_Soft and every light that hung in them. The door stays shut: it is the way into that map. The route ends in front of it."""
import sys; sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0])
from math import degrees
from zone import *
import highland_kit as K
import highland_props as Q
import gothic_kit as GK
from gothic_kit import cluster, arch, on, rib, opening

DUMP = json.loads((ARCH / 'actors_dump.json').read_text())
OLD = ['TH_Overlook', 'TH_Cloister', 'TH_Iron', 'TH_Hall', 'TH_Props', 'TH_Soft', 'TH_Forest'] + [a['label'][4:] for a in DUMP if a['label'].startswith(('HCW_TH_', 'HCW_HallDaylight')) and 'Light' in a['cls']]
Z = Zone('cloister', 'Cloister', sorted(set(OLD)))
O = Place(238.25, 672., 341.)                                            # x east, y north; floors: overlook 0, walk 2.2, cloister 3.4
FL, FH = 2.2, 3.4; XW, XE = -4.25, 4.75; Y0, BAY, NB = 16.0, 5.4, 3; YD = Y0 + BAY * NB       # the cloister: its walls, its bays, the wall with the door
DR = ('dress_a', 'dress_b'); STONE = ('ashlar', 'dress_a', 'dress_b'); UP = np.array([0, 0, 1.])
def lamp(s, x, y, z, k=1., kind='arcade', reach=.46): Q.wall_lantern(s, x, y, z, reach, kind, k)


def stairs(s, x0, x1, y0, y1, z0, z1, n, look=('tread', 'dress_a')):
    """n risers from (y0, z0) to (y1, z1); the last tread is the floor above."""
    d = (y1 - y0) / n
    for i in range(n):
        z = z0 + (z1 - z0) * (i + 1) / n; a = y0 + i * d; b = a + d + .12 if i < n - 1 else y1 + .35; m = max(2, round((x1 - x0) / 1.7)); cut = np.r_[x0, np.sort(x0 + (x1 - x0) * (np.arange(1, m) + s.rng.uniform(-.25, .25, m - 1)) / m), x1]
        for p, q in zip(cut, cut[1:]): s.box(p + .004, q - .004, a, b, z - (z1 - z0) / n - .04, z + s.rng.uniform(-.004, .003), look, axis=(1, 0, 0), skip='z- y+', b=.03)
        s.hull_box(x0, x1, a, y1 + .35, z0 - .6, z)
        for g, e in ((x0, 1), (x1, -1)): s.loaf(*sorted((g + e * .02, g + e * s.rng.uniform(.5, 1.1))), a + .02, a + d, z + .002, .07, .8)


@Z.mesh('Overlook', fallback=.05, seed=19, foot=lambda x, y: 0. if y < 0 else FL)
def overlook(s):
    """Painting 19: a terrace over the valley, broad steps up to a tall arch of many shafts, a pier with a gabled niche, broken walls, an ornate railing."""
    r = s.rng; X0, X1, Yf = -12.75, 6.75, -10.1; zs, ri = FL + 5.0, 4.6
    # the terrace: wet slabs on a corbelled wall
    s.flags([(X0, Yf), (X1, Yf), (X1, .1), (X0, .1)], .012, (.8, 1.6), (.6, 1.05), snow=.3, deep=1.6); s.drift([(X0 + .3, Yf + .4), (X1 - .4, Yf + .4)], 1.2, .3, side=-1); s.drift([(X1 - .4, Yf + .3), (X1 - .4, -3.5)], 1.1, .35, side=-1); s.snow((X0 + .3, Yf + .5, .02), (X1 - .5, Yf + .5, .02), (X1 - .5, -.2, .02), (X0 + .3, -.2, .02), .07, .42, .28)
    with s.at(0, Yf):
        s.corbels(X0, X1, -2.1, .42, 1.15, .92, .3, 'Rubble', back=True); s.wall(X0, X1, -26., -2.1, [], 'Rubble', 1.6)
        with s.at(0, -.42): s.wall(X0 - .4, X1 + .4, -.95, -.02, [], 'Rubble', .8); s.belt(X0 - .4, X1 + .4, -.16, .2, .1, 'coping', 1.15, .85, inn=.5)
        for x in np.linspace(X0 + 1.2, X1 - .9, 5): s.buttress(x, 1.35, -26., [(-12., 2.2), (-6.4, 1.5), (-2.9, .7)], course=.6)
        s.studs(X0 + .5, X1 - .5, -9., -2.4, [], 40); s.belt(X0, X1, -7.4, .26, .14, 'cornice', 1., .7)
    for x, a, y0, y1 in ((X1, 90, Yf, .5), (X0, -90, Yf, 2.)):
        with s.at(x, 0, 0, a):
            u, v = (y0, y1) if a > 0 else (-y1, -y0); s.corbels(u, v, -2.1, .42, 1.15, .92, .3, 'Rubble', back=True); s.wall(u, v, -26., -2.1, [], 'Rubble', 1.6)
            with s.at(0, -.42): s.wall(u, v, -.95, -.02, [], 'Rubble', .8); s.belt(u - .4, v, -.16, .2, .1, 'coping', 1.15, .85, inn=.5)
    s.hull_box(X0 - .4, X1 + .4, Yf - .4, .5, -3., 0.)
    # railings and the posts at the corners
    e = .2; A, B, C_, D = (X0 + e, Yf + .05, 0.), (X1 - e, Yf + .05, 0.), (X1 - e, -3.2, 0.), (X0 + e, -7.3, 0.)
    for p, q, n in ((A, B, 8), (B, C_, 3), (D, A, 2)): s.tracery_rail(p, q, 1.14, .45, posts=n); s.hull([(v[0] + i, v[1] + i, z) for v in (p, q) for i in (-.06, .06) for z in (0., 1.4)])
    # the steps, their cheek walls
    stairs(s, -2.45, 2.45, -2.56, 0., 0., FL, 9)
    for g in (-1, 1):
        x = g * 2.72; a, b = np.array((x, -2.95, .42)), np.array((x, .1, FL + .5))
        for k in (-1, 1): p, q = a + (.22 * k, 0, 0), b + (.22 * k, 0, 0); s.panel(*((p, q) if k > 0 else (q, p)), -.1, 'Rubble', .7)
        with s.at(x, -2.95): s.wall(-.22, .22, -.1, .42, [], 'Rubble')
        s.course(a - (0, .08, 0), b, .6, .2, ('coping', 'dress_a'), .95, up=-.01, snow=.8, thick=.12, b=.035); s.hull([(x + i, *v) for i in (-.25, .25) for v in ((a[1], -.2), (a[1], .62), (b[1], -.2), (b[1], FL + .7))])
    s.panel((XW - .9, .1, FL), (-2.45, .1, FL), -.1, 'Rubble', .8) ; s.panel((2.45, .1, FL), (5.35, .1, FL), -.1, 'Rubble', .8); s.course((XW - .9, .1, FL), (-2.7, .1, FL), .34, .16, 'coping', .9, up=-.14, snow=.8); s.course((2.7, .1, FL), (5.35, .1, FL), .34, .16, 'coping', .9, up=-.14, snow=.8)
    # the walk behind: floor, vault of two bays, arches on three sides, a blind arcade on the west
    y0, y1 = .75, 15.3; x0, x1 = -4.95, 4.75; ym = (y0 + y1) / 2; T = 1.0; top = FL + 11.4
    s.flags([(-5.4, .1), (5.35, .1), (5.35, Y0 + .1), (-5.4, Y0 + .1)], FL + .012, (.8, 1.6), (.6, 1.05), snow=.14, deep=1.4)
    for a, b in ((y0, ym), (ym, y1)): s.vault(x0, x1, a, b, zs, 4.75, (.3, .32, .085), 'NESW', (.52, .42, .1), n=11)
    south = opening(0., 4.0, zs, zs, 4.45); south = dict(south, z0=FL - .1)
    with s.at(0, 0.2):                                                   # the great arch: five orders to the terrace
        hole, d = s.orders(3.75, FL, zs, 4.3, [(.34, .3), (.32, .3), (.3, .28)], 0., 23, roll=.09, base=.75); s.wall(-5.4, 5.5, FL - .1, top, [dict(hole, z0=FL - .1, depth=.02)], 'Rubble', 1.); s.mold(on(arch(0, 4.71, zs, 5.26, 30, .13)), [(-.2, .0), (-.26, .07), (-.17, .2), (.06, .26), (.06, -.02), (-.08, -.02)], DR, stones=25, ends=True)
        with s.at(0, d + .02, 0, 180): s.wall(-5.5, 5.4, FL - .1, top, [dict(x0=-3.75, x1=3.75, z0=FL - .1, z1=zs + 4.3, rise=4.3, pointed=True, depth=0)], 'Rubble', 1.)
        for g, a, b in ((-1, -5.4, -3.75), (1, 3.75, 5.5)): s.hull_box(a, b, 0., d, FL - .1, top); s.hull([(g * v, y, zs + h) for v, h in ((3.75, 0), (3.75, 4.2), (1.6, 4.2), (2.4, 2.6)) for y in (0, d)])
        s.hull_box(-5.4, 5.5, 0, d, zs + 4.3, top); s.floor(-5.4, 5.5, 0, d, top, 'Rubble'); s.ruin(-5.4, 5.4, top, lambda x: top + max(.1, 1.3 + .5 * sin(x * 1.1) + .35 * sin(x * 2.7) - .24 * max(0, x)), .8)
        for x, z, w_, h_ in ((-3.6, FL + 7.6, .5, .3), (4.4, FL + 6.2, .6, .34), (3.6, FL + 9.6, .5, .3)): s.box(x, x + w_, -.05, .1, z, z + h_, DR, b=.03, skip='y+')
    q = cluster(.36, [(a, .38, .155) for a in range(0, 360, 60)] + [(a, .39, .09) for a in range(30, 390, 60)]); hs = (y1 - y0) / 2
    for y in (y0, ym, y1): s.column(x1 + .1, y, FL, zs, q, 1.05); s.column(x0 - .1, y, FL, zs, cluster(.28, [(a, .3, .13) for a in (-60, 0, 60)]), 1., hull=False)
    with s.at(x1 + .6, ym, 0, 90):                                       # the east side: two open arches over the valley, a railing between the piers
        H = [opening(g * hs / 2, hs / 2 - .55, zs, zs, 3.7) for g in (-1, 1)]; s.twin(-hs - .7, hs + .5, zs - .02, top, H, .95, 'Rubble', cell=1., ends='WE')
        with s.at(0, .47): [s.arcade((h['x0'] + h['x1']) / 2, (h['x1'] - h['x0']) / 2, 0, zs, 3.7, .95, d=.22) for h in H]
        s.belt(-hs - .7, hs + .5, top - .34, .32, .18, 'cornice', 1., .8); s.ruin(-hs - .7, hs + .5, top, lambda x: top + max(.1, .8 + .5 * sin(x * .9 + 1) + .3 * sin(x * 2.2)), .6); s.wall(-hs - .75, hs + .8, -18., FL + .02, [], 'Rubble', 1.6); s.belt(-hs - .75, hs + .8, FL - .24, .26, .16, 'coping', 1.1, .8, inn=.4); [s.buttress(x, 1.2, -18., [(-4., 1.5), (1.2, .9)], course=.55) for x in (-hs, 0., hs)]
    for a, b in ((y0 + .5, ym - .5), (ym + .5, y1 - .5)): p, q_ = (x1 + .15, a, FL), (x1 + .15, b, FL); s.tracery_rail(p, q_, 1.14, .45, posts=3); s.hull_box(x1 + .08, x1 + .22, a, b, FL, FL + 1.4)
    with s.at(x0 - .42, ym, 0, 90):                                      # the west wall: tall blind arches, seen from the walk
        s.wall(-hs - 1., hs + .6, FL - .1, top, [], 'Rubble', .9)
        for g in (-1, 1): c = g * hs / 2; o = opening(c, 2.3, FL + 1.2, FL + 5.2, 3.0, 0); s.tracery(o, 2, -.06, .15, .2); s.mold(on(arch(c, 2.3, FL + 5.2, 3.0, 24, .1)), GK.HOOD, DR, stones=13, ends=True); s.box(c - 2.7, c + 2.7, -.42, .05, FL, FL + .52, 'plinth', axis=(1, 0, 0), b=.04, skip='y+'); s.hull_box(c - 2.7, c + 2.7, -.4, .1, FL, FL + .5)
        s.hull_box(-hs - 1., hs + .6, 0., .9, -.4, top)
    with s.at(x0 - 1.3, ym, 0, -90): s.wall(-hs - .6, hs + 1., -1., top, [], 'Rubble', 1.2); s.belt(-hs - .6, hs + 1., top - .34, .32, .18, 'cornice', 1., .8); [s.buttress(x, 1.2, -1., [(4.4, 1.3), (9., .8)], course=.55) for x in (-hs, 0., hs)]; s.ruin(-hs - .6, hs + 1., top, lambda x: top + max(.1, .7 + .5 * sin(x * 1.1)), .6)
    s.floor(x0 - 1.3, x1 + .6, .3, Y0 + .3, top, 'Rubble'); s.snow((x0 - 1.1, .5, top + .01), (x1 + .5, .5, top + .01), (x1 + .5, Y0, top + .01), (x0 - 1.1, Y0, top + .01), .3, .96, .5)
    with s.at(0, y1 + .4, 0, 0):                                         # the north arch towards the cloister
        H = [opening(-.1, 3.9, FL, zs, 4.4)]; s.twin(-5.4, 5.4, FL - .1, top, [dict(H[0], z0=FL - .1)], .9, 'Rubble', cell=1., ends=''); s.at(0, .45).__enter__(); s.arcade(-.1, 3.9, FL, zs, 4.4, .9, d=.24, both=False); s.M.pop()
    # the pier with the gabled niche, its crack, the broken wall that steps down to the terrace
    with s.at(5.6, -.12):
        w = 1.75; n = 17; H0 = FL + 6.6
        for j in range(n):
            a, b = -.1 + (H0 + .1) * j / n + .003, -.1 + (H0 + .1) * (j + 1) / n - .003; c = r.uniform(-.25, .25); g = .012 * (j % 2); inn = FL + 1.5 < (a + b) / 2 < FL + 4.7
            for p, q_ in ((-w / 2 - g, c - .004), (c + .004, w / 2 + g)):
                if inn: s.box(*((-w / 2 - g, -.42) if q_ < w / 2 else (.42, w / 2 + g)), -.55 - g, .6, a, b, STONE, axis=(1, 0, 0), skip='y+', b=.03)
                else: s.box(p, q_, -.55 - g, .6, a, b, STONE, axis=(1, 0, 0), skip='y+', b=.03)
        s.box(-.44, .44, .02, .5, FL + 1.4, FL + 4.8, 'dress_b', b=0.); o = opening(0, .42, FL + 1.45, FL + 3.6, .85, 0); s.ring(o, .16, -.66, -.4, 9, block=.36, bond=(1.1, .9)); s.box(-.62, .62, -.8, .1, FL + 1.12, FL + 1.45, 'cornice', axis=(1, 0, 0), b=.04)
        with s.at(0, -.6): s.gable_wall(.8, FL + 4.6, 1.75, 'dress_a'); s.coped_gable(.8, FL + 4.6, 1.75, -.14, .3, leaf=.2, step=.5, wide=.2, cross=.75)
        s.box(-w / 2 - .1, w / 2 + .1, -.68, .62, H0, H0 + .26, 'cornice', axis=(1, 0, 0), b=.04)
        with s.at(0, 0, H0 + .26): s.prism([(-w / 2, 0), (w / 2, 0), (.1, 1.5), (-.25, 1.3)], -.5, .5, STONE, skip='', b=.05)
        s.sweep([(.62 + .05 * sin(z * 5), -.563, FL + z) for z in np.linspace(.2, 5.6, 16)], .016, 'iron', 4, tone=.02); s.hull_box(-w / 2, w / 2, -.6, .6, -.1, H0)
    with s.at(6.35, -1.6, 0, 90): s.ruin(-1.6, 1.5, -.1, lambda x: .55 + 2.5 * max(0, (x + 1.6) / 3.1) ** 1.1 + .2 * sin(x * 6), .62); s.hull_box(-1.5, 1.4, -.3, .3, 0, 1.6)
    with s.at(-4.4, -2.2, 0, 60): s.ruin(-1.9, 1.7, -.1, lambda x: 1.5 - .5 * x + .2 * sin(x * 5), .7); s.hull_box(-1.8, 1.6, -.35, .35, 0, 1.6)
    with s.at(-9.4, -.4, 0, 4.): s.ruin(-3.1, 3.4, -.1, lambda x: 1.5 + .28 * x + .25 * sin(x * 2.3), .8); s.hull_box(-3., 3.3, -.4, .4, 0, 1.6)
    for g in (-1, 1): s.pier(g * 3.64, -2.66, 0., 0., 1.0, .72, -.2, .18, .1, .0)      # pedestals of two beasts at the foot of the steps
    for i in range(24):
        z = r.uniform(.2, .5); x, y = (r.uniform(4.2, 6.2), r.uniform(-3.4, -.9)) if i < 7 else (r.uniform(-6.4, -3.3), r.uniform(-3.6, -.6)) if i < 15 else (r.uniform(-12.2, -6.), r.uniform(-1.7, -.8))
        if abs(x) > 1.6: s.stone((x, y, z * .4), (r.uniform(.35, .85), r.uniform(.3, .6), z), r.uniform(0, 180), r.uniform(-15, 15, 2), hull=z > .32)
    s.drift([(-12.4, -.9), (-5.4, -.9)], 1.4, .45); s.drift([(3.1, .02), (4.7, .02)], .9, .4); s.drift([(-5., -.02), (-3.1, -.02)], .9, .4); s.drift([(4.6, y0), (4.6, y1)], 1.1, .22, side=-1, z=FL); s.drift([(-3.6, .5), (3.6, .5)], 1.0, .16, side=1, z=FL)
    s.inside = lambda x, y, z: x0 < x < x1 - .6 and 1.6 < y < 15.5 and z > FL + .3


@Z.mesh('Cloister', fallback=.05, seed=20, foot=lambda x, y: FH)
def cloister(s):
    """Painting 20: three vaulted bays, blind tracery and lanterns on the left, open arches on the right, the closed door in its five orders at the end."""
    r = s.rng; zs, ri = FH + 4.3, 4.55; top = FH + 10.2; T = .95; hb = BAY / 2; xm = (XW + XE) / 2
    stairs(s, -4.2, 4.2, Y0 + .02, Y0 + 1.35, FL, FH, 5); ys = Y0 + 1.35
    s.flags([(XW - .3, ys), (XE + .5, ys), (XE + .5, YD + .5), (XW - .3, YD + .5)], FH + .012, (.7, 1.45), (.55, .95), snow=.16, deep=1.4); s.flags([(XE + .5, Y0 + .1), (8.0, Y0 + .1), (8.0, YD + .3), (XE + .5, YD + .3)], FH + .012, (.7, 1.45), (.55, .95), snow=.6, deep=1.4)
    for g in (-1, 1): a, b = np.array((g * 4.4, Y0 - .3, FL + .5)), np.array((g * 4.4, ys + .15, FH + .32)); [s.panel(*((p, q) if k > 0 else (q, p)), FL - .1, 'Rubble', .7) for k in (-1, 1) for p, q in [(a + (.2 * k, 0, 0), b + (.2 * k, 0, 0))]]; s.course(a - (0, .06, 0), b, .54, .19, ('coping', 'dress_a'), .9, up=-.01, snow=.9, thick=.12, b=.035); s.hull([(g * 4.4 + i, *v) for i in (-.22, .22) for v in ((a[1], FL), (a[1], FL + .7), (b[1], FL), (b[1], FH + .5))])
    s.panel((4.6, Y0 + .1, FH), (8.0, Y0 + .1, FH), -8., 'Rubble', 1.); s.course((4.6, Y0 + .16, FH), (8.0, Y0 + .16, FH), .36, .18, 'coping', .95, up=-.12, snow=.85)
    wall_, pier_ = cluster(.27, [(a, .29, .125) for a in (-60, 0, 60)] + [(a, .3, .07) for a in (-30, 30, -88, 88)]), cluster(.37, [(a, .39, .155) for a in range(0, 360, 45)] + [(a + 22.5, .4, .075) for a in range(0, 360, 45)])
    for i in range(NB):
        y0 = Y0 + BAY * i; y1 = y0 + BAY; c = y0 + hb; s.vault(XW, XE, y0 + (.0 if i else .1), y1, zs, ri, (.28, .31, .08), 'NESW' if i == 0 else 'NEW', (.5, .42, .1), n=10)
        with s.at(XW - .32, c, 0, 90):                                    # blind tracery over a stone bench
            s.wall(-hb, hb, FL - .2, top, [], 'Rubble', .9); o = opening(0., hb - .72, FH + 1.0, FH + 4.1, 2.3, 0); s.tracery(o, 2, -.05, .15, .22); s.mold(on(arch(0, hb - .72, FH + 4.1, 2.3, 24, .1)), GK.HOOD, DR, stones=13, ends=True)
            for g in (-1, 1): s.lathe([(FH + .95, .13), (FH + 1.1, .13), (FH + 1.16, .08), (FH + 3.8, .08), (FH + 3.84, .11), (FH + 3.88, .08), (FH + 4.02, .15), (FH + 4.1, .16)], DR, 10, (g * (hb - .72), -.05, 0), sharp=.8)
            s.box(-hb + .42, hb - .42, -.52, .05, FH, FH + .5, 'plinth', axis=(1, 0, 0), skip='y+', b=.05); s.box(-hb + .36, hb - .36, -.58, .05, FH + .5, FH + .62, 'sill', axis=(1, 0, 0), skip='y+', b=.03); s.box(-hb + .4, hb - .4, -.16, .05, FH + .8, FH + 1.0, 'cornice', axis=(1, 0, 0), skip='y+', b=.04); s.hull_box(-hb, hb, 0, .9, FL, top); s.hull_box(-hb + .4, hb - .4, -.55, .1, FH, FH + .6)
        with s.at(XE + .5, c, 0, 90):                                    # the open side
            h = opening(0., hb - .5, zs - .02, zs, 3.2); s.twin(-hb, hb, zs - .02, top, [h], T, 'Rubble', cell=.9, ends='')
            with s.at(0, T / 2): s.arcade(0., hb - .5, 0, zs, 3.2, T, d=.22)
            s.belt(-hb, hb, top - .36, .34, .18, 'cornice', 1.08, .85); s.parapet(-hb, hb, top, 1.05, .28, .9, 'quatre', snow=.95)
    for i in range(NB + 1):
        y = Y0 + BAY * i; s.column(XW - .08, y + (.12 if i == 0 else -.12 if i == NB else 0), FH if i else FL, zs, wall_, 1., hull=False); s.column(XE, y + (.12 if i == 0 else -.1 if i == NB else 0), FH if i else FL, zs, pier_, 1.05)
        with s.at(XE + .5 + .0, y, 0, 90): s.flank_pier(0, .95, zs - .4, [(top - 1.2, .5)], 2.2, 1.5) if i else None
    for y in (Y0 + .55, Y0 + BAY + .05, Y0 + BAY * 2 + .05):             # lanterns on the shafts of the left wall
        with s.at(XW + .34, y, 0, 90): s.box(-.13, .13, -.02, .12, FH + 2.3, FH + 3.1, 'dress_a', b=.02, skip='y+'); lamp(s, 0, -.02, FH + 2.82, 1.12)
    c = (xm, Y0 + BAY * 2.5); s.chain((*c, zs + ri - .5), (*c, FH + 5.35), .2, .115, .017); Q.lantern(s, *c, FH + 4.0, 1.45); s.lights.append(dict(kind='hall', at=[c[0], c[1], FH + 4.3]))      # a lantern on a chain before the great door
    # outside: the back of the left wall, the roof, the wall under the outer walk, its railing
    with s.at(XW - 1.25, (Y0 + YD) / 2, 0, -90): L = (YD - Y0) / 2; s.wall(-L - .4, L, -1., top, [], 'Rubble', 1.2); s.belt(-L, L, top - .36, .34, .18, 'cornice', 1., .85); [s.buttress(x, 1.1, -1., [(FH + 2.6, 1.2), (FH + 6.6, .7)], course=.5) for x in np.linspace(-L + .5, L - .5, 4)]; s.parapet(-L, L, top, 1.05, .28, .9, 'quatre', snow=.95)
    s.floor(XW - 1.25, XE + .5, Y0 - .1, YD + .4, top, 'Rubble'); s.snow((XW - .9, Y0, top + .01), (XE + .3, Y0, top + .01), (XE + .3, YD, top + .01), (XW - .9, YD, top + .01), .28, .97, .5)
    with s.at(8.0, (Y0 + YD) / 2, 0, 90): L = (YD - Y0) / 2; s.wall(-L, L + 1., -24., FH, [], 'Rubble', 1.6); s.belt(-L, L + 1., FH - .24, .26, .16, 'coping', 1.1, .9, inn=.4); [s.buttress(x, 1.2, -24., [(-6., 1.8), (-.4, 1.1), (2.4, .6)], course=.55) for x in np.linspace(-L + .6, L - .4, 5)]
    a, b = (7.82, Y0 + .3, FH), (7.82, YD + .1, FH); s.tracery_rail(a, b, 1.14, .45, posts=6); s.hull_box(7.74, 7.9, a[1], b[1], FH, FH + 1.4); p, q = (5.4, Y0 + .3, FH), (7.7, Y0 + .3, FH); s.tracery_rail(p, q, 1.14, .45, posts=1); s.hull_box(5.4, 7.8, Y0 + .24, Y0 + .36, FH, FH + 1.4)
    # the wall with the great door
    with s.at(0, YD):
        w, dz, dr = 2.02, FH + 4.1, 2.75; hole, d = s.orders(w, FH, dz, dr, [(.3, .3), (.28, .3), (.27, .3), (.26, .28), (.25, .26)], 0., 21, roll=.075, base=.7); W = w + 1.36; s.wall(XW - .4, XE + .6, FL, top, [dict(hole, z0=FL, depth=.02)], 'Rubble', .9); s.great_door(w + .02, FH, dz, dr, d + .1, straps=5); s.floor(-W, W, -.1, d + .4, FH + .004, 'Flags'); s.hull_box(-W, W, -.1, d + .4, FL, FH + .004)
        q = np.array([(-w - .2, d + .24, FH - .1), (w + .2, d + .24, FH - .1), (w + .2, d + .24, dz + dr + .2), (-w - .2, d + .24, dz + dr + .2)]); m, uv = s.mapping(q, (0, -1, 0), (1, 0, 0), 'Planks'); s.face(q, (0, -1, 0), uv(q), m, .1); s.hull_box(-W, W, d + .02, d + .5, FL, top); s.hull_box(XW - .4, -W + .1, 0, 1., FL, top); s.hull_box(W - .1, XE + .6, 0, 1., FL, top)
        s.mold(on(arch(0, W, dz, dr + 1.36, 30, .12)), [(-.18, .0), (-.24, .07), (-.16, .19), (.06, .24), (.06, -.02), (-.08, -.02)], DR, stones=23, ends=True); s.box(-W + .1, W - .1, -.35, .25, FH - .02, FH + .06, 'tread', axis=(1, 0, 0), b=.03)
        for g in (-1, 1):
            with s.at(g * (W + .42), -.02): lamp(s, 0, 0, FH + 3.0, 1.15)
    for ln, w_, t_, sd in (([(XW + .05, Y0 + 1.6), (XW + .05, YD - .2)], 1.0, .24, 1), ([(XE - .5, Y0 + 1.6), (XE - .5, YD - .3)], 1.5, .26, -1), ([(7.6, Y0 + .6), (7.6, YD)], 1.2, .4, -1)): s.drift(ln, w_, t_, side=sd, z=FH + .01)
    for x0, x1, c in ((-3.7, -1.7, .46), (-1.7, 1.9, .24), (1.9, 5.3, .5)): s.snow((x0, ys + .1, FH + .02), (x1, ys + .1, FH + .02), (x1, YD - (2.2 if c > .3 else 6.), FH + .02), (x0, YD - (2.2 if c > .3 else 6.), FH + .02), .07, c, .24)      # the way to the door is trodden bare
    s.inside = lambda x, y, z: XW < x < XE - 1.2 and Y0 + 2.6 < y and z > FH + .25


FIR = '/Game/Environment/Shared/Fab/Trees/SM_HC_Spruce_Full'; HS = .72                                                                 # the hall uses the bays of the cathedral at this scale
@Z.mesh('HallFront', fallback=.05, resident=128, seed=22, foot=lambda x, y: 0.)
def hall(s):
    """The throne hall from outside: the gable over the cloister, the slate roof and the north end. Its flanks are the bays of the cathedral."""
    NW, AW, AH, PH, CH, RI, L = 4.75 * HS, 9.5 * HS, 11.2 * HS, 14.7 * HS, 25.6 * HS, 11.8 * HS, 5.2 * HS * 6
    for y, a in ((0., 0), (L, 180)):
        with s.at(0, y, 0, a):
            gw = s.great_window(0, 1.7, 11.4 if a == 0 else 5.2, 14.6 if a == 0 else 13.6, 2.9, 3, .55, depth=.5); s.wall(-NW, NW, -1.5, CH + 1.6, [gw], 'Rubble', 1.); k = 1 - 1.6 / RI; s.gable_wall(NW * k, CH + 1.6, RI - 1.4, 'Rubble'); s.coped_gable(NW * k + .3, CH + 1.2, RI - .9, -.16, .4, leaf=.28, step=.7, wide=.3, cross=1.3)
            q = GK.foil(4, .7, 45); s.mold(np.stack([q[:, 0], 0 * q[:, 0] - .04, CH + 3.6 + q[:, 1]], 1), GK.bar(.12, .22), 'dress_b', closed=True)
            for z, t, o in ((AH - .4, .28, .2), (CH - .1, .28, .2)): s.belt(-NW, NW, z, t, o, 'cornice', 1., .75)
            for g in (-1, 1):
                s.turret(g * (NW + .35), .1, -1.5, CH + 3.2, .8, 8, 22.5, belts=(3.5, 7.8, 12.), lights=((CH + .4, .17, 1.7, range(8)),), cap=6., leaf=.2); x0, x1 = sorted((g * NW, g * AW)); s.wall(x0, x1, -1.5, AH, [], 'Rubble', 1.); P = np.array([(g * NW, 0, AH), (g * AW, 0, AH), (g * NW, 0, PH + .8)]); m, uv = s.mapping(P, (0, -1, 0), (1, 0, 0), 'Rubble'); s.face(P, (0, -1, 0), uv(P), m, .5); s.beam((g * AW, AH + .02), (g * NW, PH + .8), .3, -.16, .4, 'coping', skip='', b=.03); s.flank_pier(g * (AW - .2), 1., -1.5, [(3.6, 1.5), (7., 1.2), (9.3, .85)], 2.6, 1.4)
    n = 4
    for i in range(n): s.gable_roof(NW + .1, .3 + (L - .6) * i / n, .3 + (L - .6) * (i + 1) / n, CH + .08, RI, eave=.1, front=None, back=None, snow=.45 + .1 * sin(i * 2.), barge=False, rafters=False, ice=0.)
    s.hull_box(-AW, AW, 0, L, -1.5, AH); s.hull_box(-NW, NW, 0, L, AH, CH)
    with s.at(AW + 1.8, L / 2, 0, 90): s.wall(-L / 2 - 1.6, L / 2 + 1.6, -20., -.5, [], 'Rubble', 1.8); s.belt(-L / 2 - 1.6, L / 2 + 1.6, -.74, .28, .18, 'coping', 1.2, .9, inn=.4); [s.buttress(x, 1.3, -20., [(-9., 1.8), (-3.4, 1.)], course=.6) for x in np.linspace(-L / 2, L / 2, 6)]      # its footing on the eastern cliff
    s.floor(AW - .2, AW + 1.8, -1.6, L + 1.6, -.5, 'Rubble'); s.snow((AW, -1.4, -.48), (AW + 1.7, -1.4, -.48), (AW + 1.7, L + 1.4, -.48), (AW, L + 1.4, -.48), .16, .9, .4)
    for y, a in ((-1.6, 0), (L + 1.6, 180)):
        with s.at(0, y, 0, a): s.wall(*sorted((AW + 1.8, AW - .4)) if a == 0 else sorted((-AW - 1.8, -AW + .4)), -20., -.5, [], 'Rubble', 1.6)


@Z.mesh('Belfry', fallback=.05, resident=128, seed=23, foot=lambda x, y: 0.)
def belfry(s):
    """The slender bell tower right of the great rock (paintings 00b, 16 and 17): long lancets, an open octagon, a stone spire."""
    t, H = 2.55, 56.
    for k in range(4):
        with s.at(0, 0, 0, 90 * k):
            with s.at(0, -t):
                o = [dict(x0=-.5, x1=.5, z0=z, z1=z + h, rise=.95, pointed=True, depth=.5, floor=True) for z, h in ((12., 4.), (24., 5.), (36., 5.))] + [dict(x0=x - .62, x1=x + .62, z0=45.5, z1=53.4, rise=1.25, pointed=True, depth=.7, floor=True) for x in (-.95, .95)]; s.wall(-t, t, -1.5, H, o, 'Rubble', 1.1)
                for h in o: s.ring(h, .22, -.05, .08, 9, block=.42); s.box(h['x0'] - .05, h['x1'] + .05, .48 if h['x1'] - h['x0'] < 1.1 else .66, .72, h['z0'], h['z1'], 'siding', axis=(0, 0, 1), b=0.)
                for z, tt, oo in ((-.02, .5, .2), (10.6, .26, .16), (22., .26, .16), (33.8, .26, .16), (43.6, .28, .2), (H - .4, .3, .25), (H - .1, .28, .42)): s.belt(-t, t, z, tt, oo, 'cornice', 1., .75)
                s.parapet(-t + .4, t - .4, H + .18, 1.05, .28, .86, 'arch', snow=.9)
            n = 44
            for j in range(n): a, b = -1.5 + (H + 1.5) * j / n, -1.5 + (H + 1.5) * (j + 1) / n; e = .52 - .004 * j + .012 * (j % 2); s.box(-t - e, -t + e, -t - e, -t + e, a + .003, b - .003, STONE, axis=(1, 0, 0) if j % 2 else (0, 1, 0), skip='z- z+' if j < n - 1 else 'z-', b=.035)
            s.pinnacle(-t, -t, H, .74, 2.0, 3.4, leaf=.2)
    s.floor(-t, t, -t, t, H + .1, 'Rubble'); s.turret(0, 0, H, H + 7.6, 1.75, 8, 22.5, belts=(H + 1.4,), lights=((H + 1.9, .4, 4.4, range(8)),), cap=11.5, leaf=.28, step=1.1, cross=1.9)
    with s.at(t, .6): s.flyer((6.2 - .0, 9.6), (-.05, 14.6), .7, .22, .5, 9, .4)
    s.hull_box(-t - .4, t + .4, -t - .4, t + .4, -1.5, H)


def place():
    for m in ('Overlook', 'Cloister'): Z.put(m, O.x, O.y, O.z)
    hy = O.y + YD + 1.75; Z.put('HallFront', O.x, hy, 344.4); Z.put('Belfry', 227.0, 717.5, 345.)
    for i in range(6):
        for g in (-1, 1): Z.put('CathBayA' if (i * 2 + g) % 5 else 'CathBayB', O.x + g * 9.5 * HS, hy + 5.2 * HS * (i + .5), 344.4, 90 * g, HS)
    at = lambda m, x, y, z, yaw=0., k=1., **q: Z.put(m, O.x + x, O.y + y, O.z + z, yaw, k, **q)
    # lamps (paintings 19 and 20), fires beside the great door, wolves' heads on its leaves
    at('StreetLamp', 5.5, -2.35, 0., 0, lamp='post'); at('StreetLamp', 6.95, 20.6, FH, 0, lamp='terrace')
    for g in (-1, 1): at('CloisterBrazier', g * 2.75, YD - 1.9, FH, 20 * g, 1., fire='brazier'); at('DoorKnocker', g * .98, YD + 1.42, FH + 1.42, 0, .8)
    # beasts at the steps, a queen in the gabled niche, wall tombs under the blind arches of the walk
    for g in (-1, 1): at('GargoyleB', g * 3.64, -2.66, .91, -12 * g, .8)
    at('StatueQueen', 5.6, -.42, FL + 1.47, 0, .72)
    for c, m, k in ((-3.64, 'AbbeyRelief', 1.), (3.64, 'StatueSaint', .95)): at(m, -5.24, 8.025 + c, FL + (1.95 if m == 'AbbeyRelief' else 1.5), 90, k); at('Tomb', -4.42, 8.025 + c, FL, 90, 1.); at('HallCandles', -3.6, 7.2 + c, FL, 40 * c, 1.2); at('Lantern', -3.55, 9.05 + c, FL, 20 * c, .9)
    at('Reliquary', 3.7, 1.95, FL, -20, .8); at('Urn', -3.5, 20.2, FH, 90, .7)
    # firs on the ledges outside the railings; of the northern ones only the tops look over
    for x, y, h, tall, a in ((249.0, 696.8, 339.7, 8.6, 20), (248.7, 703.2, 339.8, 6.8, 140), (248.6, 690.9, 339., 4.6, 260), (246.0, 673.6, 339.8, 8.2, 70), (246.0, 678.9, 339.8, 5.2, 110), (246.0, 684.6, 339.8, 6.4, 200)): Z.put(FIR.replace('Full', 'Tall'), x, y, h, a, tall=tall)
    # daylight through the open sides of the walk and the cloister
    Z.portal('WalkEast', O.x + 5.7, O.y + 8., O.z + FL + 3.6, 270., 11., 5.6, 96., 14.); Z.portal('WalkSouth', O.x, O.y - .2, O.z + FL + 3.8, 0., 6.4, 6.4, 63., 13.); Z.portal('CloisterEast', O.x + 5.9, O.y + 24.2, O.z + FH + 3.7, 270., 14., 5.6, 114., 13.)


place()
if __name__ == '__main__': Z.main()
