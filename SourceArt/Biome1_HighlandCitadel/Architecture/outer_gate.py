"""Realism Step 4b: the outer gate, the river viaduct and the road to them (paintings 04 to 07), from the Highland kit.

  blender -b --factory-startup --python outer_gate.py -- [part/of | only Gatehouse,Viaduct | plan]

Replaces SM_RG_Gate, SM_RG_Iron, SM_RG_Glow, SM_RG_Timber and their lamps (gate_meshes.py, rivergate.py). The way through the gate, the
passage and the deck of the viaduct keep their old places and widths: check.py walks them. The gate room of view 07 (SM_HA_Hoist, lower_village.py)
stands inside the passage."""
import sys; sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0])
from zone import *
import highland_kit as K
import highland_props as Q

LIGHTS = ['Lamp%d' % i for i in range(6)] + ['HutLantern']
Z = Zone('gate', 'OuterGate', ['RG_Gate', 'RG_Iron', 'RG_Glow', 'SM_ValleyTimber'] + LIGHTS)
G = Place(0., -46., 145., -11.)                                          # the gate: road at 145 m, x right, y up the road
F = -4.1                                                                 # its front plane
TX, TY = 7.35, -2.1                                                      # the two towers
BR = Place(-37., -31., 164.8, 12.)                                       # the viaduct: z = 0 is its deck; local x was x + 34, y was y + 32
R = np.random.default_rng(46)


# ------------------------------------------------------------------ the gatehouse
def gear(s, x, y, z, L=1.5, r=.46, wheel=.78, look='iron'):
    """A winding drum on two brackets in front of a wall (its axle along x), rope on it, spoked wheels at its ends."""
    for g in (-1, 1):
        a = x + g * (L / 2 + .16)
        s.beam_side = None
        for dz, w in ((-.55, .16), (.0, .2)): s.box(a - .07, a + .07, y - .12, y + 1.25, z + dz - w / 2, z + dz + w / 2, look, axis=(0, 1, 0), b=.008)
        s.bar([(y + 1.2, z - .62), (y - .02, z - .1), (y + .12, z + .02), (y + 1.2, z - .3)], a - .055, a + .055, look, b=.008)
        s.lathe([(0, .13), (.1, .13), (.12, .08), (.16, .07)], look, 14, (a - g * .08, y, z), (g, 0, 0))
        w = x + g * (L / 2 + .02); s.lathe([(-.025, wheel - .09), (-.025, wheel), (.025, wheel), (.025, wheel - .09), (-.025, wheel - .09)], look, 28, (w, y, z), (1, 0, 0), caps=(False, False), sharp=.95)
        for k in range(8): t = 2 * pi * k / 8; s.tube((w, y + .1 * cos(t), z + .1 * sin(t)), (w, y + (wheel - .05) * cos(t), z + (wheel - .05) * sin(t)), .026, .02, look, 6, (False, False))
        for k in range(24): t = 2 * pi * (k + .5) / 24; c = np.array((w, y + (wheel + .02) * cos(t), z + (wheel + .02) * sin(t))); e = np.array((0, cos(t), sin(t))); f = np.array((0, -sin(t), cos(t))); s.solid([c + (i, 0, 0) + e * a_ + f * b_ for i in (-.03, .03) for a_, b_ in ((-.04, -.045), (-.04, .045), (.05, .03), (.05, -.03))], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], look, b=.005, axis=f)
    s.tube((x - L / 2 - .3, y, z), (x + L / 2 + .3, y, z), .05, .05, look, 12); n = 15; p = (L - .1) / n
    s.lathe([(-L / 2 + .05 + p * (i + q), r + (.034 * sin(pi * q) if 0 < q < 1 else -.004)) for i in range(n) for q in (0., .25, .5, .75)] + [(L / 2 - .05, r)], 'Canvas', 24, (x, y, z), (1, 0, 0), sharp=.15)


def pulley(s, x, y, z, r=.4, wall=1.2):
    """A chain wheel on two iron arms that come out of the wall behind it."""
    s.lathe([(-.07, r - .05), (-.07, r + .03), (-.035, r - .03), (.035, r - .03), (.07, r + .03), (.07, r - .05), (-.07, r - .05)], 'iron', 24, (x, y, z), (1, 0, 0), caps=(False, False), sharp=.9)
    for k in range(6): t = 2 * pi * k / 6; s.tube((x, y, z), (x, y + (r - .04) * cos(t), z + (r - .04) * sin(t)), .03, .022, 'iron', 6, (False, False))
    for g in (-1, 1):
        s.bar([(y + wall, z + .16), (y - .1, z + .09), (y - .1, z - .09), (y + wall, z - .22)], x + g * .14 - .03, x + g * .14 + .03, 'iron', b=.006); s.bar([(y + wall, z - .95), (y + wall, z - 1.15), (y + .05, z - .09), (y + .2, z - .05)], x + g * .14 - .025, x + g * .14 + .025, 'iron', b=.005)
    s.tube((x - .2, y, z), (x + .2, y, z), .045, .045, 'iron', 10)


def tower(s, g):
    """One flank tower: a battered round shaft with string courses, a corbel table, an eight-sided lookout and a bell-cast slate roof."""
    r0, r1 = 3.35, 2.82; W = s.girth(r1); prof = [(-8., 3.8), (-.6, 3.5), (2.6, 3.02), (3.3, r1), (40., r1)]
    k = lambda deg: W * deg / 360.                                       # a direction as a place along the wall; 0 looks down the road
    def light(deg, z, w, h, rise, d=.45): return dict(x0=k(deg) - w / 2, x1=k(deg) + w / 2, z0=z, z1=z + h, rise=rise, pointed=True, depth=d)
    # Lit windows low and high, slits up the stair. They look down the road and into the gate.
    low, mid = light(-g * 14, 1.75, .62, 1.4, .45), light(g * 34, 12.6, .3, 1.5, .24); slits = [light(-g * 62, 9.6, .22, 1.35, .16), light(g * 12, 16.6, .24, 1.4, .17), light(g * 78, 6.2, .26, 1.4, .2), light(-g * 100, 13.4, .26, 1.4, .2), light(g * 150, 8.6, .5, 1.3, .4), light(180 - g * 8, 15.6, .5, 1.3, .4)]
    holes = [low, mid] + slits; holes = [h for h in holes if h['x1'] < W / 2 - .05]
    with s.bent(g * TX, TY, W, prof):
        a, b = s.span(W); s.wall(a, b, -8., 20.2, holes, 'Rubble', .55, reveal='ashlar')
        for h in holes: s.lancet(h, .9 if h is low else .7 if h in slits[4:] else .55 if h is mid else 0., t=.2 if h['x1'] - h['x0'] > .4 else .15, hood=h is low, sill=h is low, n=9)
        for z, t, o in ((3.3, .3, .16), (8.6, .26, .12), (14.6, .3, .16)): s.belt(a, b, z, t, o, piece=.62)
        for z0, z1, o in ((-8., -.3, .16),): s.belt(a, b, z1 - .3, .3, o, 'plinth', piece=.7, snow=.5)
        s.studs(a, b, 4., 19.6, holes, 26); top = s.corbels(a, b, 19.75, .52, 1.35, .98, .3, closed=True, cell=.45)
    # The lookout stands on the corbels.
    s.lathe([(0, 3.0), (0, 3.42), (.05, 3.5), (.2, 3.52), (.26, 3.45), (.3, 3.3), (.3, 0)], 'dress_a', 32, (g * TX, TY, top), caps=(False, False), sharp=.75)
    a8, n8 = 3.12, 8; W8 = s.girth(a8, n8); w8 = W8 / n8; z0, z1 = top + .28, top + 6.35
    win = lambda i, lit: dict(x0=i * w8 - .43, x1=i * w8 + .43, z0=z0 + 1.75, z1=z0 + 4.35, rise=.78, pointed=True, depth=.34, lit=lit)
    H = [win(0, .95), win((1 if g < 0 else 7), .6), win((7 if g < 0 else 1), 0.), win((2 if g > 0 else 6), .5), win(4, .7)]
    with s.bent(g * TX, TY, W8, a8, n8):
        for i in range(n8): s.wall((i - .5) * w8, (i + .5) * w8, z0, z1, [h for h in H if abs((h['x0'] + h['x1']) / 2 - i * w8) < .1], 'Rubble', .7, reveal='ashlar')
        for h in H: s.lancet(h, h['lit'], t=.2, n=11)
        x0, x1 = s.span(W8, n8); s.belt(x0, x1, z0, .3, .1, 'plinth', n=16, snow=.4); s.belt(x0, x1, z0 + 1.2, .2, .1, n=16); s.belt(x0, x1, z1 - .75, .16, .07, 'sill', n=16, snow=0); s.belt(x0, x1, z1 - .3, .34, .24, n=16, snow=0)
        for i in range(n8):                                              # blind panels on the sides without a window
            if not any(abs((h['x0'] + h['x1']) / 2 - i * w8) < .1 for h in H): s.ring(dict(x0=i * w8 - .5, x1=i * w8 + .5, z0=z0 + 1.6, z1=z0 + 4.5, rise=.8, pointed=True), .15, -.07, .02, 9, block=.4)
    for i in range(n8): t = radians(45 * (i + .5)); q = a8 / cos(pi / 8) - .03; s.lathe([(z0 + .3, .15), (z0 + .5, .12), (z1 - 1.05, .12), (z1 - .95, .17), (z1 - .75, .19)], 'dress_a', 8, (g * TX + sin(t) * q, TY - cos(t) * q, 0), caps=(False, False), sharp=.7)
    s.spire(g * TX, TY, [(z1, 3.86), (z1 + .75, 3.28), (z1 + 2.2, 2.62), (z1 + 10.2, .1)], 8, 0., snow=.42, wall=3.3, finial=2.1)
    s.hull([(g * TX + r * sin(t), TY - r * cos(t), z) for t in np.arange(8) * pi / 4 + pi / 8 for z, r in ((-8., 3.8), (2.6, 3.1), (z1, 3.4))])


@Z.mesh('Gatehouse', fallback=.012, resident=1024, seed=46, foot=G.ground)
def gatehouse(s):
    """Painting 06: a deep pointed gate between two towers, a lit gallery over it, winding gear, two wings against the cliffs."""
    for g in (-1, 1): tower(s, g)
    X, B, top = 9.7, 4.4, 21.9                                            # the block behind: half width, back, wall walk
    # The gate: three stepped orders, then a wall with the round mouth of the passage behind the raised portcullis.
    h, back = s.orders(3.3, -1.7, 7.6, 5.9, [(.44, .52), (.42, .5), (.4, .5)], F, n=17, roll=.085)
    with s.at(0, F): s.wall(-5.2, 5.2, -4., 16.3, [dict(h, z0=-4., depth=.02)], 'Rubble', .8, reveal='ashlar'); s.ring(dict(h, x0=h['x0'] - .02, x1=h['x1'] + .02), .3, -.12, .1, 21, look=('dress_b',), key=1.25, jamb=False); s.studs(-4.6, 4.6, 9., 15.8, [dict(h, x0=-4.9, x1=4.9)], 6)
    for g in (-1, 1):                                                    # head stops of the hood, and the jambs behind the orders
        s.stone((g * 4.72, F - .14, 7.42), (.36, .34, .42), look='dress_a', rough=.03); s.block(*sorted((g * 3.3, g * 5.2)), back - .04, B, -4., 10., 'Rubble', sides='WE' if g > 0 else 'EW', top=False, cell=.8); s.hull_box(*sorted((g * 3.35, g * 9.7)), F, B, -4., 7.7)
    # Head of the arch behind the orders, the slot of the portcullis, the inner wall.
    inner = dict(x0=-3.3, x1=3.3, z0=-4., z1=13.5, rise=5.9, pointed=True, depth=.62, floor=False)
    with s.at(0, back + .02): s.wall(-3.75, 3.75, -4., 16., [inner], 'ashlar', .8, reveal='ashlar')
    mouth = dict(x0=-3.3, x1=3.3, z0=-4., z1=8.6, rise=3.3, depth=.8, floor=False)
    with s.at(0, back + 1.25): s.wall(-3.8, 3.8, -4., 16., [mouth], 'Rubble', .8, reveal='Vault'); s.ring(mouth, .5, -.08, .1, 21, block=.48)
    s.block(-3.8, 3.8, back + .5, back + 1.3, 13.6, 13.9, 'Rubble', sides='', top=False); P = np.array([(-3.8, back, 15.9), (3.8, back, 15.9), (3.8, back + 1.3, 15.9), (-3.8, back + 1.3, 15.9)]); m, uv = s.mapping(P, (0, 0, -1), (1, 0, 0), 'Rubble'); s.face(P, (0, 0, -1), uv(P), m, .3)
    y = back + .92                                                       # the portcullis: oak laced with iron, its spikes at two thirds of the height
    for i in range(-7, 8): x = i * .44; s.box(x - .06, x + .06, y - .055, y + .055, 7.7, 13.6, 'frame', axis=(0, 0, 1), skip='z+'); s.box(x - .07, x + .07, y - .066, y + .066, 7.62, 7.8, 'iron', b=.006); s.lathe([(0, .09), (.06, .09), (.42, 0)], 'iron', 4, (x, y, 7.66), (0, 0, -1), sharp=.98)
    for z in np.arange(8.05, 13.4, .62): s.box(-3.3, 3.3, y - .13, y - .05, z, z + .13, 'frame', axis=(1, 0, 0)); [s.lathe([(0, .028), (.009, .025), (.02, 0)], 'rust', 8, (i * .44, y - .13, z + .065), (0, -1, 0)) for i in range(-7, 8)]
    # The passage: rough walls and a round vault up to the gate room of view 07, then its north porch.
    V, zs, rise = 3.78, 5.2, 4.1; n = 18; t = [pi * i / n for i in range(n + 1)]; ys = [back + 2.0, 1.6, 4.4, 7.0, 9.69]; N = ys[-1]
    for g in (-1, 1):
        with s.at(g * V, 0, 0, -90 * g): a, b = sorted((-g * ys[0], -g * ys[-1])); s.wall(a, b, -1., zs, [], 'Rubble', .9); s.studs(a, b, .5, zs - .4, [], 12); s.box(a, b, -.12, .05, zs - .2, zs + .02, 'cornice', axis=(1, 0, 0), skip='y+')
        s.hull_box(*sorted((g * V, g * 4.9)), ys[0], ys[-1], -1., 11.4)
    for a, b in zip(t, t[1:]):
        for y0, y1 in zip(ys, ys[1:]): P = np.array([(V * cos(q), yy, zs + rise * sin(q)) for q, yy in ((a, y0), (a, y1), (b, y1), (b, y0))]); s.face(P, [(-cos(q), 0, -sin(q)) for q in (a, a, b, b)], [(yy / 1.5, q * V / 1.5) for q, yy in ((a, y0), (a, y1), (b, y1), (b, y0))], 'Vault', .5)
    for yy in (ys[0] + .25, 1.9, 4.7): s.curve([(3.72 * cos(q), zs + (rise - .06) * sin(q)) for q in np.linspace(0, pi, 17)], .34, yy - .22, yy + .22, D, skip='')
    s.hull_box(-V, V, ys[0], ys[-1], 9.35, 11.5)
    with s.at(0, N, 0, 180):                                             # north front of the porch, towards the village: the gate room's arch closes it
        s.wall(-5.1, 5.1, -1., 11.6, [dict(x0=-3.745, x1=3.745, z0=-1., z1=9.29, depth=.05, floor=False)], 'Rubble', .8); s.belt(-5.1, 5.1, 9.45, .22, .1, snow=.5); s.belt(-5.1, 5.1, 11.3, .3, .14); s.battlement(-5.1, 5.1, 11.6, .45, .55, 1.4)
        for g in (-1, 1): s.quoins(g * 5.1, 0, -1., 11.3, g, -1)
    for g in (-1, 1):
        with s.at(g * 5.1, 0, 0, 90 * g): a, b = sorted((g * B, g * N)); s.wall(a, b, -1., 11.6, [], 'Rubble', .9); s.belt(a, b, 11.3, .3, .14); s.battlement(a, b, 11.6, .45, .55, 1.4)
    s.floor(-5.1, 5.1, B, N, 11.6, 'Cobble'); s.loaf(-4.6, 4.6, B + .1, N - .5, 11.61, .16, .8)
    # Back and flanks of the block, its wall walk with battlements.
    with s.at(0, B, 0, 180):
        o = [dict(x0=c - .45, x1=c + .45, z0=z, z1=z + 2., rise=.6, pointed=True, depth=.35) for c, z in ((-7.4, 6.2), (7.4, 6.2), (-7.4, 14.4), (7.4, 14.4), (-2.2, 15.2), (2.2, 15.2))]
        for a, b, z in ((-X, -5.1, -2.), (-5.1, 5.1, 11.6), (5.1, X, -2.)): s.wall(a, b, z, top, [q for q in o if a < q['x0'] < b], 'Rubble', 1.)
        [s.lancet(q, .6 if i % 2 == 0 else 0., hood=False) for i, q in enumerate(o)]; s.corbels(-X, X, top - 1.1, .4, 1.1, 1.05, .28); s.studs(-X, X, 1., 20., o + [dict(x0=-5.3, x1=5.3, z0=-2., z1=12.4)], 24)
        for e in (-1, 1): s.quoins(e * X, 0, -2., top - 1.1, e, -1)
        with s.at(0, -.4): s.battlement(-X, X, top, .5)
    for g in (-1, 1):
        with s.at(g * X, 0, 0, 90 * g): a, b = sorted((g * -2.2, g * B)); s.wall(a, b, -3., top, [], 'Rubble', 1.); s.battlement(a, b, top, .5)
    s.floor(-X, X, -1.5, B + .4, top, 'Cobble'); s.loaf(-X + .6, X - .6, 1.4, B - .2, top + .01, .2, .9); s.hull_box(-X, X, -1.5, B, 11.6, top)
    # The gallery between the towers: three lit lancets, a cornice, and a slate roof that leans on the wall walk.
    ops = [dict(x0=c - .52, x1=c + .52, z0=17.35, z1=20.2, rise=.95, pointed=True, depth=.42) for c in (-2.5, 0., 2.5)]
    with s.at(0, F + .15):
        s.wall(-5.2, 5.2, 16.3, 21.9, ops, 'Rubble', .7, reveal='ashlar'); [s.lancet(q, .85, t=.22, n=11) for q in ops]; s.belt(-5.2, 5.2, 16.2, .34, .34, snow=.85); s.belt(-5.2, 5.2, 21.5, .4, .3, snow=0); s.belt(-5.2, 5.2, 17., .16, .08, 'sill', snow=0)
        for c in (-3.75, -1.25, 1.25, 3.75): s.box(c - .2, c + .2, -.2, .05, 17.2, 21.5, ('ashlar', 'dress_a'), axis=(0, 0, 1), skip='y+')
    P = (-5.2, F - .3, 21.9), (5.2, F - .3, 21.9), (5.2, .4, 26.4), (-5.2, .4, 26.4); s.slope(*P); s.snow(*P, thick=.13, cover=.5, lip=.6, base=.025); s.icicles((-5.1, F - .31, 21.86), (5.1, F - .31, 21.86), 46, .55); s.box(-5.2, 5.2, F - .34, F - .26, 21.8, 21.98, 'frame', axis=(1, 0, 0))
    with s.at(0, .4, 0, 180): s.wall(-5.2, 5.2, top - .1, 26.4, [], 'Rubble', 1.); s.belt(-5.2, 5.2, 26.3, .26, .12, 'coping')
    # Winding gear on both tower fronts, chains over wheels to the portcullis, and the iron girder across the gate.
    for g in (-1, 1):
        x = g * 6.55; yf = TY - 2.82 - .92; gear(s, x, yf + .02, 6.35 if g > 0 else 6.1, 1.5, .4, .72); pulley(s, x - g * .28, yf + .1, 18.6, .52, 1.); pulley(s, x + g * .5, yf + .25, 11.6, .34, .9)
        s.chain((x - g * .28, yf - .4, 18.6), (x - g * .28, yf - .38, 6.3), .26, .15, .022); s.chain((x - g * .28, yf + .6, 18.7), (g * 3.55, F - .45, 15.6), .26, .15, .022); s.chain((x + g * .5, yf - .06, 11.6), (x + g * .5, yf - .38, 6.3), .22, .13, .019); s.chain((x + g * .5, yf + .57, 11.6), (x + g * .5, yf + .5, 9.3), .22, .13, .019)
        s.lathe([(0, .0), (.02, .2), (.62, .24), (.66, .1), (.8, .05)], 'iron', 14, (x + g * .5, yf + .5, 8.5)); pulley(s, g * 3.55, F - .55, 15.9, .4, .6); s.chain((g * 3.5, F - .15, 15.8), (g * 3.1, back + .9, 13.2), .26, .15, .022)
        s.bar([(F - .75, 14.0), (F - 1.02, 15.05), (F - .72, 15.05), (F - .05, 13.2), (F + .05, 13.0)], g * 4.35 - .12, g * 4.35 + .12, A[0])
    s.girder((-5.0, F - .82, 15.05), (5.0, F - .82, 15.05), .95, .3, 1.05); s.box(-5., 5., F - .7, F + .1, 15.02, 15.12, A[1], axis=(1, 0, 0)); s.box(-5., 5., F - 1.05, F - .6, 16.02, 16.12, A[0], axis=(1, 0, 0)); s.loaf(-4.9, 4.9, F - 1.03, F - .5, 16.125, .09, .85)
    # West wing: blind arches below, a boarded gallery on corbels above, up to the end of the viaduct.
    west(s); east(s)


def west(s):
    x0, x1, y0, y1, zt = -17.2, -9.4, -1.7, 5.0, 14.8; arc = [dict(x0=c - 1.05, x1=c + 1.05, z0=-.4, z1=7.2, rise=1.5, pointed=True, depth=.45) for c in (-15.3, -12.1)]; top = 19.4
    with s.at(0, y0):
        lit = [dict(x0=c - .36, x1=c + .36, z0=10.4, z1=12.2, rise=.5, pointed=True, depth=.35) for c in (-15.3, -12.1)]
        s.wall(x0, x1, -8.5, zt, arc + lit, 'Rubble', .9); [s.lancet(q, .75) for q in lit]; [s.ring(q, .3, -.12, .06, 13, block=.45) for q in arc]; s.belt(x0, x1, 8.6, .28, .15); s.studs(x0, x1, .4, zt - 1.4, arc + lit, 14)
        for q in arc: s.wall(q['x0'], q['x1'], q['z0'], q['z1'], [], 'ashlar') if False else None
        for x in (x0 + .55, (x0 + x1) / 2, x1 - .35): s.buttress(x, 1.0, -8.5, [(1.2, 1.05), (7.9, .62)])
        z = s.corbels(x0, x1, zt - 1.0, .5, 1.0, .98, .26, arch=False)
    for q in arc:                                                        # the back of the blind arches
        with s.at(0, y0 + .45): s.wall(q['x0'], q['x1'], q['z0'], q['z1'], [], 'ashlar', .8)
    with s.at(0, y0 - .5):                                               # the gallery: oak frame and boards, small leaded windows
        hs = [dict(x0=c - .42, x1=c + .42, z0=zt + 1.35, z1=zt + 2.75, depth=.12) for c in (-16.1, -14.3, -12.4, -10.5)]
        s.box(x0, x1, -.05, .6, zt - .04, zt + .16, 'beam_peg', axis=(1, 0, 0)); s.wall(x0, x1, zt + .1, top - .5, hs, 'Planks', .9); s.framing(x0, x1, zt + .1, top - .5, hs, bay=1.9, brace='cross'); [s.window(q, 2, .8 if i in (1, 3) else .15, transom=.5) for i, q in enumerate(hs)]
    P = (x0 - .2, y0 - 1.05, top - .75), (x1 + .1, y0 - 1.05, top - .75), (x1 + .1, 1.6, top + 1.55), (x0 - .2, 1.6, top + 1.55); s.slope(*P); s.snow(*P, thick=.13, cover=.7, lip=.6, base=.025); s.icicles((x0, y0 - 1.06, top - .78), (x1, y0 - 1.06, top - .78), 40, .5); s.box(x0 - .2, x1 + .1, y0 - 1.09, y0 - 1.0, top - .86, top - .66, 'frame', axis=(1, 0, 0))
    Pn = np.array([(x0 - .2, y0 - 1.05, top - .8), (x1, y0 - 1.05, top - .8), (x1, y0 - .45, top - .3), (x0 - .2, y0 - .45, top - .3)]); m, uv = s.mapping(Pn, (0, .6, -1), (1, 0, 0), 'Planks'); s.face(Pn, (0, .6, -1), uv(Pn), m, .3)
    # Behind the roof the wall walk runs level with the deck of the viaduct.
    with s.at(0, 1.6, 0, 180): s.wall(-x1, -x0, 19.8, top + 1.6, [], 'Rubble', 1.)
    s.floor(x0, x1, 1.6, y1, 19.8, 'Cobble'); s.loaf(x0 + .3, x1, 3.2, y1 - .5, 19.81, .15, .8)
    with s.at(0, y1, 0, 180): s.wall(-x1, -x0, -3., 19.8, [], 'Rubble', 1.1); s.battlement(-x1, -x0, 19.8, .5)
    with s.at(x0, 0, 0, -90): s.wall(-y1, -y0, -9., 19.8, [], 'Rubble', 1.); s.belt(-y1, -y0, 8.6, .28, .15); [s.quoins(-y0, 0, -9., 13.6, 1, -1)]; s.wall(-1.6, -y0 + .55, 14.7, top + .3, [], 'Planks', .8)
    s.hull_box(x0, x1, y0 - .5, y1, -9., 19.8)


def east(s):
    x0, x1, y0, y1 = 9.4, 17.6, -1.4, 5.0; top = 18.6; blind = dict(x0=11.6, x1=14.2, z0=-.6, z1=6.6, rise=1.8, pointed=True, depth=.5); lit = [dict(x0=c - .42, x1=c + .42, z0=12.9, z1=14.7, rise=.5, depth=.32, pointed=True) for c in (11.6, 14.4)] + [dict(x0=12.55, x1=13.25, z0=8.6, z1=10.2, rise=.45, depth=.32, pointed=True)]
    with s.at(0, y0): s.wall(x0, x1, -5., 15.8, [blind] + lit, 'Rubble', .9); s.ring(blind, .32, -.12, .06, 13, block=.45); [s.lancet(q, .9) for q in lit]; s.belt(x0, x1, 11.6, .28, .15); s.studs(x0, x1, .6, 15., [blind] + lit, 14); s.buttress(10.3, 1., -5., [(1.5, 1.05), (10.8, .6)]); s.buttress(16.3, 1.1, -5., [(3., 1.05), (10.8, .6)]); s.corbels(x0, x1, 15., .42, .9, .95, .26)
    with s.at(0, y0 + .5): s.wall(blind['x0'], blind['x1'], blind['z0'], blind['z1'], [], 'ashlar', .8)
    with s.at(0, y0 - .42): s.battlement(x0, x1, 15.9, .5, .7, 1.55)
    s.floor(x0, x1, y0 - .42, y1, 15.9, 'Cobble'); s.block(x0, x1, .5, y1, 15.9, top, 'Rubble', sides='SEN', top=False, cell=1.); P = (x0, -.1, top - .1), (x1 + .3, -.1, top - .1), (x1 + .3, 2.8, top + 2.2), (x0, 2.8, top + 2.2); s.slope(*P); s.snow(*P, thick=.13, cover=.7, lip=.6, base=.025); s.icicles((x0, -.12, top - .13), (x1, -.12, top - .13), 34, .5)
    Pn = np.array([(x0, -.1, top - .14), (x1 + .3, -.1, top - .14), (x1 + .3, .5, top + .3), (x0, .5, top + .3)]); m, uv = s.mapping(Pn, (0, .6, -1), (1, 0, 0), 'Planks'); s.face(Pn, (0, .6, -1), uv(Pn), m, .3)
    with s.at(0, 0, 0, 180): P = (-x1 - .3, -y1 - .4, top - .1), (-x0, -y1 - .4, top - .1), (-x0, -2.8, top + 2.2), (-x1 - .3, -2.8, top + 2.2); s.slope(*P); s.snow(*P, thick=.13, cover=.7, lip=.5, base=.025)
    P = np.array([(x1, .5, top - .2), (x1, y1, top - .2), (x1, 2.8, top + 2.1)]); m, uv = s.mapping(P, (1, 0, 0), (0, 1, 0), 'Rubble'); s.face(P, (1, 0, 0), uv(P), m, .5)
    with s.at(0, y1, 0, 180): s.wall(-x1, -x0, -1., 15.9, [], 'Rubble', 1.1); s.quoins(-x1, 0, -1., 15.6, -1, -1)
    with s.at(x1, 0, 0, 90): s.wall(y0, y1, -3., 15.9, [], 'Rubble', 1.1)
    s.hull_box(x0, x1, y0, y1, -5., 15.9)


# ------------------------------------------------------------------ the viaduct
@Z.mesh('Viaduct', fallback=.02, resident=512, seed=31, foot=BR.ground)
def viaduct(s):
    """Painting 05: round arches on tall piers with cutwaters, pilasters up to a cornice, a stone parapet with an iron railing. The deck is z = 0."""
    piers = [-27, -9, 9, 24]; Y = 2.9; zs, low = -10.75, -55.; x0, x1 = -34.5, 26.5; soff = -1.75; ops = []
    for a, b in zip(piers, piers[1:]): p, q = a + 1.8, b - 1.8; r = (q - p) / 2; ops.append(dict(x0=p, x1=q, z0=low, z1=min(zs + r, soff - .55), rise=min(r, soff - .55 - zs), depth=Y, floor=False))
    for k in (0, 1):
        with s.at(0, 0, 0, 180 * k):
            hs = ops if k == 0 else [dict(h, x0=-h['x1'], x1=-h['x0']) for h in ops]; a, b = (x0, x1) if k == 0 else (-x1, -x0)
            with s.at(0, -Y):
                s.wall(a, b, low, soff, hs, 'Rubble', 1.3, reveal='Vault'); s.studs(a, b, -34., soff - .5, hs, 60)
                for h in hs: n = int((h['x1'] - h['x0']) * 1.75) | 1; s.ring(h, .72, -.16, .08, n, key=1.16, jamb=False); s.ring(dict(h, x0=h['x0'] - .72, x1=h['x1'] + .72, z1=h['z1'] + .72, rise=h['rise'] + .72), .2, -.24, .05, n + 6, look=('dress_b',), key=1., jamb=False)
                for P_ in piers:
                    c = P_ if k == 0 else -P_
                    for z, o in ((-32., .5), (-17.4, .34), (zs - .4, .3)): s.belt(c - 1.95, c + 1.95, z, .42, o, 'cornice', piece=1.3)
                    n = 17; [s.box(c - .85 - .03 * (i % 2), c + .85 + .03 * (i % 2), -.3, .05, zs + .05 + (soff - .1 - zs) * i / n + .003, zs + .05 + (soff - .1 - zs) * (i + 1) / n - .003, ASH, axis=(1, 0, 0), skip='y+') for i in range(n)]      # pilaster over the pier
                    if P_ in (-9, 9):                                     # cutwaters with sloped hoods
                        for e in (-1, 1):
                            u = np.array([(c + e * 1.8, 0.), (c, -1.95)]); L = hypot(1.8, 1.95); yaw = math.degrees(math.atan2(-1.95 * -1, -1.8 * e)); mid = u.mean(0); ang = math.degrees(math.atan2(1.95, 1.8)) * e
                            with s.at(mid[0], mid[1], 0, ang): s.wall(-L / 2, L / 2, low, -17.4, [], 'Rubble', 1.3); s.belt(-L / 2, L / 2, -17.7, .3, .1, 'coping', piece=1.4, snow=0)
                            tip = np.array([(c, -1.95, -17.4), (c + e * 1.8, 0., -17.4), (c, 0., -13.6)]); m, uv = s.mapping(tip, (e * .6, -.6, .5), (1, 0, 0), 'ashlar'); s.face(tip, (e * .6, -.6, .5), [((p[0] + p[1]) / 4, .5 + (p[2] + 17.4) * .02) for p in tip], 'Rubble', .5)
                        s.quoins(c, -1.95, -48., -17.8, 0, -1, long=.3, short=.3, H=.5)
                s.belt(a, b, soff - .02, .42, .42, 'cornice', piece=1.1, snow=0); s.corbels(a, b, soff - .95, .36, .95, .88, .24, arch=False)
                with s.at(0, -.32): s.wall(a, b, soff + .38, .92, [], 'Rubble', 1.2); s.belt(a, b, .92, .2, .09, 'coping', inn=.68, piece=1.2, snow=.85, skip=''); s.hull_box(a, b, 0., .6, soff, 1.1)
            with s.at(0, -Y + .28, 0, 180): s.wall(-b, -a, 0., .92, [], 'Rubble', 1.2)
            with s.at(0, -Y + .0): s.tracery_rail((a + .2, -.02, 1.12), (b - .2, -.02, 1.12), .92, .5, posts=30)
    s.floor(x0, x1, -Y + .28, Y - .28, 0., 'Cobble', cell=1.); s.hull_box(x0, x1, -Y, Y, soff, 0.); [s.loaf(x0, x1, *sorted((g * 2.6, g * 1.2)), .004, .12, .8) for g in (-1, 1)]
    for a, b in ((x0, piers[0] + 1.8), (piers[1] - 1.8, piers[1] + 1.8), (piers[2] - 1.8, piers[2] + 1.8), (piers[3] - 1.8, x1)): s.hull_box(a, b, -Y, Y, low, soff)
    for x, e in ((x0, -90), (x1, 90)):
        with s.at(x, 0, 0, e): s.wall(-Y, Y, -30., 0., [], 'Rubble', 1.3)
    # The ramp from its east end to the wall walk of the west wing, in the frame of the old link deck.
    a, b = np.array(BR.local(*G.world(-13.6, 4.6))[:2]), np.array((x1 - 2.4, 0.)); d = b - a; L = hypot(*d); zz = 145. + 19.8 - BR.z
    with s.at(*((a + b) / 2), 0, math.degrees(math.atan2(d[1], d[0]))):
        for g in (-1, 1):
            with s.at(0, 0, 0, 0 if g < 0 else 180):
                o = dict(x0=-2.7, x1=2.7, z0=-22., z1=-8.6, rise=2.7, depth=2.4, floor=False)
                with s.at(0, -2.4): s.wall(-L / 2, L / 2, -22., .9, [o], 'Rubble', 1.2, reveal='Vault'); s.ring(o, .6, -.14, .08, 17, block=.5); s.belt(-L / 2, L / 2, -6.4, .28, .14, piece=1.1, snow=.6); s.studs(-L / 2, L / 2, -18., -2., [o], 12); [s.hull_box(*sorted((e * 2.75, e * L / 2)), 0, 2.4, -22., -2.) for e in (-1, 1)]; s.hull_box(-2.75, 2.75, 0, 2.4, -8.5, -2.); s.belt(-L / 2, L / 2, .9, .2, .09, 'coping', inn=.5, snow=.85, skip=''); s.belt(-L / 2, L / 2, -1.6, .3, .2, snow=.6); s.hull_box(-L / 2, L / 2, 0, .42, -2., 1.1)
                with s.at(0, -1.98, 0, 180): s.wall(-L / 2, L / 2, -.1, .9, [], 'Rubble', 1.2)
        s.floor(-L / 2, L / 2, -2., 2., zz * .5, 'Cobble', cell=1.); s.hull_box(-L / 2, L / 2, -2.4, 2.4, -2., zz * .5); s.loaf(-L / 2, L / 2, -1.9, -.7, .01 + zz * .5, .12, .8)


# ------------------------------------------------------------------ the guard hut
HUT = Place(-11.45, -94.2, 135.23, 65.)


@Z.mesh('GuardHut', fallback=.05, resident=128, seed=93, foot=HUT.ground)
def hut(s):
    """Painting 06, left: a plank hut under a snowy shingle roof on a rubble base, lit window to the south, open door to the road."""
    w, d, H = 3.7, 3.4, 2.75; s.block(-2.4, 2.4, -2.14, 2.14, -12.2, -.12, 'Rubble', top=False, cell=1.2); [s.quoins(a * 2.4, b * 2.14, -6., -.2, a, b) for a in (-1, 1) for b in (-1, 1)]
    for i in range(14): x = -2.5 + i * 5. / 14; s.box(x + .004, x + 5. / 14 - .004, -2.3, 2.3, -.13, 0., A + ('frame',), axis=(0, 1, 0)); s.box(x + .1, x + .26, -2.34, -2.1, -.3, -.13, A, axis=(0, 1, 0)) if i % 3 == 0 else None
    s.hull_box(-2.5, 2.5, -2.3, 2.3, -.3, 0.); door = dict(x0=.42, x1=1.42, z0=.02, z1=2.12, depth=.16); front = [dict(x0=-1.3, x1=-.4, z0=.98, z1=1.95, depth=.1), door]
    for k in range(4):
        L = (w if k % 2 == 0 else d) / 2; D_ = (d if k % 2 == 0 else w) / 2; hs = front if k == 0 else [dict(x0=-.4, x1=.45, z0=1.05, z1=1.95, depth=.1)] if k == 1 else []
        with s.at(0, 0, 0, 90 * k):
            with s.at(0, -D_):
                s.wall(-L, L, 0., H, hs, 'Planks', .8); s.framing(-L, L, 0., H, hs, bay=1.6, brace='cross' if k else 'rake'); [s.window(q, 2, 1. - .25 * k, transom=.55) for q in hs if q is not door]
                if k == 0:                                               # the door stands open on a warm room
                    Q.wall_lantern(s, .04, -.06, 2.3, .36, 'lantern', .8); s.box(.34, .42, -.05, .16, 0., 2.2, 'frame', axis=(0, 0, 1)); s.box(1.42, 1.5, -.05, .16, 0., 2.2, 'frame', axis=(0, 0, 1)); s.box(.34, 1.5, -.05, .16, 2.12, 2.24, 'frame', axis=(1, 0, 0))
                    with s.at(1.43, -.06, 0., -72): s.box(.01, 1.0, -.03, .025, .04, 2.09, 'door', axis=(0, 0, 1), b=.008); [s.box(.0, .8, -.042, -.028, z, z + .06, 'strap', axis=(1, 0, 0), b=.004) for z in (.35, 1.65)]
            with s.at(0, .16 - D_, 0, 180): s.wall(.16 - L, L - .16, .02, H, [dict(q, x0=-q['x1'], x1=-q['x0'], depth=.02, floor=False) for q in hs if q is door], 'Planks', .8)
            with s.at(0, -D_):
                if k % 2 == 0: s.gable_wall(L, H, 1.55, 'Planks')
                n = 9
                for i in range(n): x = -L + .2 + (2 * L - .4) * i / (n - 1); any(q['x0'] - .12 < x < q['x1'] + .12 for q in hs) or s.box(x - .035, x + .035, -.03, .02, .2, H - .2, 'frame', axis=(0, 0, 1), skip='y+')      # cover strips on the joints
    s.floor(-1.7, 1.7, -1.55, 1.55, .02, 'Planks', cell=.8); P = np.array([(-1.7, -1.55, H), (1.7, -1.55, H), (1.7, 1.55, H), (-1.7, 1.55, H)]); m, uv = s.mapping(P, (0, 0, -1), (1, 0, 0), 'Planks'); s.face(P, (0, 0, -1), uv(P), m, .4)
    Q.lantern(s, .35, .25, 1.92, .8); s.tube((.35, .25, 2.4), (.35, .25, H), .008, .008, 'iron', 5); s.lights.append(dict(kind='room', at=[.35, .1, 1.8])); Q.barrel(s, -1.15, 1.05, .02, .8, False); Q.crate(s, .2, 1.1, .02, .75, 8, 0.); Q.bench(s, 1.3, .3, .02, 90, 1.3)
    s.gable_roof(w / 2, -d / 2, d / 2, H, 1.55, .5, .55, .45, .8, sag=.05); s.block(-1.25, -.75, .5, 1., H + .3, H + 2.1, 'Rubble', cell=.5); s.box(-1.31, -.69, .44, 1.06, H + 2.1, H + 2.2, 'coping'); s.lathe([(0, .12), (.4, .11)], 'iron', 10, (-1., .75, H + 2.2)); s.hull_box(-w / 2, w / 2, -d / 2, d / 2, 0, H + .9)


# ------------------------------------------------------------------ along the road
@Z.mesh('LampPillar', rt=False, fallback=.2, foot=lambda x, y: 0.)
def pillar(s, lamp=True):
    """A stone post with an iron lantern (painting 06): battered block, moulded cap, four-sided glass under a crown."""
    s.box(-.52, .52, -.52, .52, -.9, .34, 'plinth', b=.035); s.bar([(-.52, .34), (.52, .34), (.4, .46), (-.4, .46)], -.44, .44, 'sill')
    for i in range(4): r = .39 - .008 * i; z = .46 + .27 * i; s.box(-r, r, -r, r, z + .003, z + .267, ASH, axis=np.eye(3)[i % 2], b=.03)
    s.box(-.47, .47, -.47, .47, 1.54, 1.68, 'cornice', b=.03); s.box(-.41, .41, -.41, .41, 1.68, 1.76, 'dress_b', b=.02); s.loaf(-.4, .4, -.4, .4, 1.762, .09, .85); s.hull_box(-.45, .45, -.45, .45, -.9, 1.76)
    if lamp: s.lathe([(1.74, .17), (1.8, .19), (1.86, .1), (1.96, .06)], 'iron', 10, caps=(False, False)); Q.lantern(s, 0, 0, 2.02, 1.35); s.lights.append(dict(kind='pillar', at=[0., 0., 2.36]))


@Z.mesh('Milestone', rt=False, fallback=.3, foot=lambda x, y: 0.)
def milestone(s): s.stone((0, 0, .22), (.58, .5, 1.5), look='ashlar', rough=.045, b=.05, hull=True); s.stone((.02, 0, 1.02), (.5, .44, .16), look='coping', rough=.05, b=.05); s.loaf(-.2, .22, -.18, .18, 1.1, .08, .8)


@Z.mesh('Cheval', rt=False, fallback=.2, foot=lambda x, y: 0.)
def cheval(s):
    """A cheval-de-frise, 3.4 m: a squared log on crossed, sharpened stakes (painting 06)."""
    s.beam((-1.7, .74), (1.7, .70), .19, -.095, .095, A, skip='', b=.02); r = s.rng
    for i in range(8):
        x = -1.5 + i * 3. / 7
        for g in (-1, 1):
            a = g * radians(35 + r.uniform(-4, 4)); L = 1.95 + r.uniform(-.12, .16); o = np.array([r.uniform(-.05, .05), sin(a), cos(a)]); o /= np.linalg.norm(o); c = np.array([x + g * .075, 0, .74]); lo, hi = c - o * (.86 + r.uniform(0, .05)), c + o * (L - .86); w = .05
            e = np.array([1., 0, 0]); f = np.cross(o, e); q = [p + e * a_ * w + f * b_ * w for p in (lo, hi) for a_, b_ in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; s.solid(q, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], A, b=.012, axis=o, skip=(1,), tone=r.uniform(.36, .6))
            for (a0, b0), (a1, b1) in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))): P = np.array([hi + e * a0 * w + f * b0 * w, hi + e * a1 * w + f * b1 * w, hi + o * .34]); nn = K.unit(np.cross(P[1] - P[0], P[2] - P[0])); m, uv = s.mapping(P, nn, o, A[0]); s.face(P, nn, uv(P), m, fixed=(.0, .15, .1, .74))
        s.sweep([(x + .13 * cos(t) * 0 + .0, .115 * cos(t), .74 + .115 * sin(t)) for t in np.linspace(0, 2 * pi, 9)[:-1]], .018, 'Canvas', 5, closed=True)
    s.loaf(-1.65, 1.65, -.08, .08, .82, .07, .8); s.hull([(x, y, z) for x in (-1.65, 1.65) for y, z in ((-.6, 0), (.6, 0), (-.6, 1.6), (.6, 1.6))])


@Z.mesh('Signpost', nanite=False, rt=False, foot=lambda x, y: 0.)
def signpost(s):
    s.box(-.075, .075, -.075, .075, -.5, 2.35, A, axis=(0, 0, 1), b=.02); s.lathe([(2.35, .1), (2.45, 0)], 'end', 4, sharp=.95)
    for z, yaw, L in ((1.86, 12, 1.25), (1.42, 187, 1.15)):
        with s.at(0, 0, z, yaw): s.prism([(-.28, -.14), (L - .22, -.13), (L, .01), (L - .22, .14), (-.28, .13)], -.115, -.07, 'door', b=.008, tone=.42); [s.lathe([(0, .02), (.01, .017)], 'iron', 6, (x, -.115, z_), (0, -1, 0)) for x, z_ in ((-.04, .07), (.05, -.06))]; s.loaf(-.24, L - .26, -.115, -.072, .135, .03, .7)
    s.hull_box(-.1, .1, -.1, .1, -.5, 2.4)


_ap = next(n for n in __import__('ast').parse((HERE.parent / 'Walkthrough/valley.py').read_text(encoding='utf-8-sig')).body if getattr(getattr(n, 'targets', [None])[0], 'id', '') == 'approach'); AP = np.array(__import__('ast').literal_eval(_ap.value), float)
road_x = lambda y: float(np.interp(y, AP[:, 1], AP[:, 0]))


@Z.mesh('RailFence', rt=False, fallback=.2, seed=41, foot=lambda x, y: ground(x, y - 320) - 100)
def railfence(s):
    """The split-rail fence of view 04, east of the valley road. Its frame stands at (0, -320, 100)."""
    r = s.rng; prev = None; k = 0
    for y in np.arange(-356.5, -284., 2.55):
        x = road_x(y) + 3.62 + .36 * sin(y * .4) + 1.38 * max(0., min(1., (-y - 337) / 14.)); g = ground(x, y) - 100; h = r.uniform(1.18, 1.42); lean = np.array([r.uniform(-.07, .07), r.uniform(-.05, .05), 0.]); b = np.array([x, y + 320, g]); tp = b + (0, 0, h) + lean * h
        s.stone((b + tp) / 2 - (0, 0, .15), (.15, .13, h + .35), r.uniform(-20, 20), (-math.degrees(lean[1]), math.degrees(lean[0])), A, .07, .018)
        if prev is not None and r.uniform() > .05:
            for zz in (.42, .9):
                if r.uniform() < .08: continue
                p = prev[0] + (0, 0, zz) + prev[1] * zz + (0, 0, r.uniform(-.05, .05)); q = b + (0, 0, zz) + lean * zz + (0, 0, r.uniform(-.05, .05)); d = K.unit(q - p); p, q = p - d * .16, q + d * .16; e = np.cross(d, (0, 0, 1.)); f = np.cross(e, d); w, t = r.uniform(.04, .055), r.uniform(.055, .075); m = (p + q) / 2 - (0, 0, r.uniform(.01, .05))
                for a, c in ((p, m), (m, q)): s.solid([v + e * i * w + f * j * t for v in (a, c) for i, j in ((-1, -.9), (1, -1), (.8, 1), (-.9, .8))], [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], A, b=.012, axis=d, tone=.5, skip=(1,) if c is m else (0,))
        prev = (b, lean); k += 1


def place():
    Z.put('Gatehouse', G.x, G.y, G.z, G.yaw, label='RG_Gate'); Z.put('Viaduct', BR.x, BR.y, BR.z, BR.yaw, label='RG_Viaduct'); Z.put('GuardHut', HUT.x, HUT.y, HUT.z, HUT.yaw, label='RG_GuardHut'); Z.put('RailFence', 0, -320, 100, label='SM_ValleyFence')
    low = lambda x, y, r=.45: min(ground(x + a, y + b) for a in (-r, r) for b in (-r, r))
    for i, (x, y) in enumerate([(-8.55, -85), (-1.93, -85), (-7.54, -75), (-6.31, -62.7), (-5.18, -55), (2.04, -55)]): Z.put('LampPillar', x, y, low(x, y) + .05, float(R.uniform(-8, 8)), label='RG_LampPillar_%d' % i)
    for i, (x, y) in enumerate([(-8.2, -80.4), (-7.64, -70), (-6.92, -61)]): Z.put('Milestone', x, y, low(x, y, .25) + .02, float(R.uniform(-20, 20)), label='RG_Milestone_%d' % i)
    for i, (x, y, yaw) in enumerate(((-9.3, -88.45, 18), (-.6, -88.3, -48), (.9, -93.4, -55), (-8.95, -95.25, 24), (1.1, -79.6, -38))): Z.put('Cheval', x, y, None, yaw, label='RG_Cheval_%d' % i, lay=(3., 1.))      # as in painting 06
    for i, y in enumerate((-139, -331)): x = road_x(y) - (4.9 if y == -139 else 4.2); Z.put('Signpost', x, y, ground(x, y) - .02, -6 if i else 8, label='RG_Signpost_%d' % i)
    # Tripo set dressing: two basalt guardians before the towers, the relief over the arch, garrison arms by the hut, a bell for the watch.
    for g in (-1, 1): x, y, z = G.world(g * 5.05, F - 2.3); Z.put('Guardian', x, y, low(x, y, .5) - .03, G.yaw - g * 14, 1., 'RG_Guardian_%d' % (g > 0))
    x, y, z = G.world(0., F - .30, 13.72); Z.put('Crest', x, y, z, G.yaw, 1.12, 'RG_Keystone'); x, y, z = G.world(0., 9.69, 9.78); Z.put('GateRelief', x, y, z, G.yaw + 180, 1., 'RG_GateRelief')
    x, y, _ = HUT.world(2.28, .1); Z.put('SpearRack', x, y, HUT.z, HUT.yaw + 90, .9, 'RG_SpearRack'); x, y, _ = HUT.world(-1.25, -1.98); Z.put('WarChest', x, y, HUT.z, HUT.yaw + 4, .85, 'RG_Chest')
    for m, x, y, yaw, k in (('WatchBell', 2.5, -71.4, 24, .92), ('Ballista', 2.7, -65.6, 205, 1.)): Z.put(m, x, y, low(x, y, .5) - .02, yaw, k, 'RG_' + m)
    for i, (m, x, y, yaw, k) in enumerate((('Barrel', -9.95, -98.4, 20, 1.), ('Barrel', -10.65, -98.75, 70, .95), ('Crate', -9.75, -99.6, 12, .9), ('Logs', -9.4, -90.4, 78, 1.), ('Crate', 2.7, -73.9, 30, .95), ('Barrel', 1.95, -74.5, 0, 1.), ('Sack', 3.2, -73.1, 40, 1.))): Z.put(m, x, y, low(x, y, .3) - .02, yaw, k, 'RG_Prop_%02d_%s' % (i, m))
    Z.put('Cresset', 3.3, -58.2, low(3.3, -58.2, .3) + .0, 10, 1., 'RG_Cresset', fire='street fire')


place()
if __name__ == '__main__': Z.main()
