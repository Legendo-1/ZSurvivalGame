"""Realism Step 4c: the cathedral of the citadel (paintings 16, 17 and 18, and the crown of 00b, 07 to 10 and 15).

  blender -b --factory-startup --python cathedral.py -- [part/of | only CathFront,CathBayA | plan]

It stands on the western rim of the plateau, its front to the bridge and its eastern flank along the court. Replaces the greyboxes of the crown
(HCW_Cathedral_*, Nave_*, Buttress_*, Spire_*, WestFront_*), SM_VX_CathedralFront, SM_VX_Spirework and SM_TP_Gothic. The flank is one bay in two versions,
placed eight times on each side."""
import sys; sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0])
from math import degrees
from zone import *
import highland_kit as K
import gothic_kit as GK
from gothic_kit import cluster, arch, on, rib, opening

DUMP = json.loads((ARCH / 'actors_dump.json').read_text())
OLD = [a['label'][4:] for a in DUMP if a['label'].startswith('HCW_') and a['label'][4:].startswith(('Cathedral', 'TP_Gothic')) or 'HighCitadel/Crown' in (a.get('folder') or '')]
Z = Zone('cathedral', 'Cathedral', sorted(set(o[4:] if o.startswith('HCW_') else o for o in OLD)))
C = Place(180.7, 667.5, 341., -12.)                                      # y runs along the nave, the front lies in y = 0
DR = ('dress_a', 'dress_b'); STONE = ('ashlar', 'dress_a', 'dress_b'); UP = np.array([0, 0, 1.])
NW, AW, BAY, Y0, N = 4.75, 9.5, 5.2, 1.2, 7                              # half widths of nave and aisles, the bays
AH, PH, CH = 11.2, 14.7, 25.6                                            # aisle parapet, top of its roof, clerestory parapet
YC = Y0 + N * BAY; YE = YC + 9.; RI = 11.8                               # crossing, end of the crossing, rise of the nave roof
PIER = [(4.9, 2.15), (9.4, 1.7), (12.9, 1.2)]


def bay(s, broken=False, lit=0.):
    """One bay of the flank: the plane y = 0 is the outer face of the aisle, the buttress stands on its left edge."""
    h = BAY / 2; w1 = s.great_window(0, 1.42, 3.1, 6.5, 2.55, 2, lit); s.wall(-h, h, -1.4, AH, [w1], 'Rubble', 1.0)
    for z, t, o, l in ((.0, .55, .22, 'plinth'), (.95, .2, .16, 'cornice'), (2.55, .2, .13, 'cornice'), (AH - .55, .3, .2, 'cornice'), (AH - .25, .26, .32, 'cornice')): s.belt(-h, h, z, t, o, l, 1.04, .75)
    s.studs(-h + .7, h - .7, 1.3, 10.4, [w1], 10); s.parapet(-h, h, AH, 1.15, .28, .87, 'quatre', snow=.9) if not broken else [s.parapet(-h, -.9, AH, 1.15, .28, .87, 'quatre', snow=.9), s.ruin(-.9, h, AH, lambda x: AH + max(.1, .55 - .3 * x + .2 * sin(x * 5)), .4)]
    s.roof(-h, h, (.35, AH + .1), (NW, PH), 1, snow=.62)
    with s.at(0, NW):
        w2 = s.great_window(0, 1.5, 16.4, 20.6, 2.7, 2, lit, depth=.55); s.wall(-h, h, PH - .5, CH, [w2], 'Rubble', 1.1)
        for z, t, o in ((PH + .1, .2, .14), (CH - .6, .32, .22), (CH - .28, .28, .36)): s.belt(-h, h, z, t, o, 'cornice', 1.04, .8)
        s.parapet(-h, h, CH, 1.05, .28, .87, 'arch', snow=.9); s.box(-h - .32, -h + .32, -.34, .06, PH - .3, CH - .6, STONE, axis=(0, 0, 1), skip='y+ z- z+', b=.04); s.pinnacle(-h, -.02, CH - .1, .6, 1.3, 2.3, leaf=.15)
    s.flank_pier(-h, 1.15, -1.4, PIER)
    with s.at(-h, 0, 0, 90): s.flyer((-.55, 11.6), (NW - .02, 17.6), .5, .2, .24, 9, .34); s.flyer((-.75, 14.6), (NW - .02, 23.2), .46, .19, .14, 9, .32) if not broken else None
    s.hull_box(-h, h, 0, 1., -1.4, AH + 1.1)


Z.mesh('CathBayA', fallback=.03, resident=128, seed=31, foot=lambda x, y: 0.)(lambda s: bay(s))
Z.mesh('CathBayB', fallback=.03, resident=128, seed=47, foot=lambda x, y: 0.)(lambda s: bay(s, True))


@Z.mesh('CathRoof', fallback=.05, resident=128, seed=33, foot=None)
def roofs(s):
    """The slate roofs of nave and choir with an iron crest on the ridge."""
    for y0, y1 in ((.45, YC + .3), (YE - .3, YE + BAY + .1)):
        m = round((y1 - y0) / 5.2)
        for i in range(m): s.gable_roof(NW + .1, y0 + (y1 - y0) * i / m, y0 + (y1 - y0) * (i + 1) / m, CH + .1, RI, eave=.1, front=None, back=None, snow=.42 + .12 * sin(i * 2.4), barge=False, rafters=False, ice=0., stone_ridge=True)      # in pieces: one sheet of snow over the whole length would be stretched
        n = round((y1 - y0) / .55)
        for i in range(n): y = y0 + (y1 - y0) * (i + .5) / n; z = CH + RI + .2; s.tube((0, y, z), (0, y, z + .62), .022, .014, 'iron', 5); s.sweep([(0, y - .2, z + .1), (0, y - .1, z + .38), (0, y, z + .46), (0, y + .1, z + .38), (0, y + .2, z + .1)], .016, 'iron', 5)
    for g in (-1, 1): s.box(*sorted((g * (NW - .1), g * (NW + .02))), .4, YE + BAY, CH - .4, CH + .3, 'dress_a', b=0.)


@Z.mesh('CathFront', fallback=.03, resident=1024, seed=34, foot=lambda x, y: C.ground(x, y) if y < -.5 else 0.)
def front(s):
    """Painting 17: a deep portal under a crocketed gable, a row of niches, the great window, a steep gable between two slender turrets."""
    zs, r, w = 4.35, 3.1, 1.72; hole, d = s.orders(w, 0., zs, r, [(.44, .5), (.4, .46), (.38, .46), (.34, .4)], -.05, 21, roll=.085, base=.7); W = w + 1.56
    nich = [dict(x0=x - .5, x1=x + .5, z0=13.7, z1=17.0, rise=.95, pointed=True, depth=.75, floor=True) for x in (-3.0, -1.0, 1.0, 3.0)]
    gw = s.great_window(0, 2.85, 18.5, 23.4, 4.5, 4, .0, depth=.8); s.wall(-NW, NW, -1.4, 28.3, [dict(hole, z0=-1.4, depth=.02), *nich, gw], 'Rubble', 1.1)
    for n in nich:
        c = (n['x0'] + n['x1']) / 2; q = np.array([(n['x0'], .75, n['z0']), (n['x1'], .75, n['z0']), (n['x1'], .75, n['z1']), (n['x0'], .75, n['z1'])]); m, uv = s.mapping(q, (0, -1, 0), (1, 0, 0), 'Vault'); s.face(q, (0, -1, 0), uv(q), m, .3); s.ring(n, .2, -.06, .08, 9, block=.4, bond=(1.1, .9))
        s.mold(on(arch(c, .5, 16.05, .95, 16, .2)), [(b * .7, a * .7) for b, a in GK.HOOD], DR, stones=7, ends=True); s.box(c - .62, c + .62, -.26, .1, 13.36, 13.7, 'cornice', axis=(1, 0, 0), b=.04)
        with s.at(c, -.08): s.prism([(-.62, 17.02), (.62, 17.02), (0, 18.05)], -.02, .1, 'dress_a', skip='back', b=.02); [s.beam((g * .68, 17.0), (0, 18.12), .11, -.1, .1, 'coping', skip='', b=.02) for g in (-1, 1)]; s.finial(0, 0, 18.05, .42)
    # the door, its lintel, the gable over the portal
    y = d + .02; s.great_door(w + .02, 0., zs - .42, .02, y + .1); s.box(-w - .05, w + .05, y - .12, y + .4, zs - .42, zs - .02, 'cornice', axis=(1, 0, 0), b=.05); q = np.array([(-w - .1, y + .3, zs - .1), (w + .1, y + .3, zs - .1), (w + .1, y + .3, zs + r + .1), (-w - .1, y + .3, zs + r + .1)]); m, uv = s.mapping(q, (0, -1, 0), (1, 0, 0), 'Vault'); s.face(q, (0, -1, 0), uv(q), m, .25); s.hull_box(-w - 1.5, w + 1.5, d, d + .6, -.5, 9.)
    s.floor(-W, W, -.3, y + .3, .0, 'Flags'); s.hull_box(-W, W, .1, y + .3, -1.2, .0)      # one can step up to the closed door
    with s.at(0, -.32): s.coped_gable(W + .42, 6.2, 6.6, -.16, .36, leaf=.34, step=.78, wide=.32, cross=1.25)
    for g in (-1, 1): s.box(*sorted((g * (W + .1), g * (W + .95))), -.55, .1, 5.7, 6.2, 'cornice', b=.04); s.lathe([(0, .26), (.3, .26), (.36, .17), (5.3, .17), (5.4, .24), (5.7, .32)], DR, 12, (g * (W + .52), -.3, 0), sharp=.8)
    a = np.linspace(0, 2 * pi, 33)[:-1]; s.mold(np.stack([.62 * np.cos(a), 0 * a - .2, 10.15 + .62 * np.sin(a)], 1), GK.bar(.14, .3), DR, closed=True); q = GK.foil(3, .55, 90); s.mold(np.stack([q[:, 0], 0 * q[:, 0] - .16, 10.15 + q[:, 1]], 1), GK.bar(.09, .2), 'dress_b', closed=True)
    n = 4; z0 = -.75
    for i in range(n): z = -(i + 1) * .185 + .185 - .02 * 0; b = 3.9 + .42 * i; s.box(-b, b, -.35 - .44 * (i + 1), -.3 - .44 * i + (.0 if i else .3), z - .2, z, ('tread', 'dress_a'), axis=(1, 0, 0), skip='y+ z-', b=.03) if i else s.box(-b, b, -.8, -.2, -.2, 0., ('tread', 'dress_a'), axis=(1, 0, 0), skip='y+ z-', b=.03); s.hull_box(-b, b, -.35 - .44 * (i + 1), .2, -1.2, z)
    for g in (-1, 1): s.pier(g * 6.35, -2.35, -.75, 0., 1.02, 1.2, -1.2, .2, .1, 0.)      # pedestals of the two guards
    # string courses, the gable with its small rose
    for z, t, o, l in ((-.02, .55, .22, 'plinth'), (13.05, .3, .24, 'cornice'), (18.12, .26, .2, 'cornice')):
        for x0, x1 in (((-NW, -W - .9), (W + .9, NW)) if z < 1 else ((-NW, NW),)): s.belt(x0, x1, z, t, o, l, 1., .75)
    H = 28.3; k = (CH + .2 + RI - H) / (RI + .1); s.gable_wall(NW * k, H, CH + .2 + RI - H, 'Rubble'); s.coped_gable(NW * k + .06, H, CH + .25 + RI - H, -.2, .5, leaf=.42, step=.95, wide=.4, cross=2.0, kneeler=False); s.rose(0, 31.0, 1.3, -.02, 8, .11, .22)
    with s.at(0, .5, 0, 180): s.gable_wall(NW * k, H, CH + .2 + RI - H, 'Rubble'); s.wall(-NW, NW, 25., H, [], 'Rubble')
    for g in (-1, 1):
        s.turret(g * 5.45, .25, -1.4, 33.2, 1.22, 8, 22.5, belts=(4.9, 9.4, 13.2, 18.3, 23.6, 28.4), lights=((7., .13, 1.3, (0,)), (15.4, .13, 1.3, (0,)), (20.6, .13, 1.3, (0, 7)), (29.2, .3, 2.7, range(8))), cap=10.5, leaf=.3, cross=1.5); s.hull_box(g * 5.45 - 1.2, g * 5.45 + 1.2, -.95, 1.4, -1.4, 12.)
        # the end of the aisle: a window, its sloping parapet, the corner pier, two flyers in the plane of the front
        a0, a1 = sorted((g * 6.3, g * AW)); c = g * 7.95; aw = s.great_window(c, 1.0, 3.4, 6.7, 2.0, 2, 0.); s.wall(a0, a1, -1.4, AH, [aw], 'Rubble', 1.)
        q = np.array([(g * 6.3, 0, AH), (g * AW, 0, AH), (g * 6.3, 0, PH + 1.1)]); m, uv = s.mapping(q, (0, -1, 0), (1, 0, 0), 'Rubble'); s.face(q, (0, -1, 0), uv(q), m, .5)
        L = [np.array((g * (AW + .1) - g * 3.4 * t, .0, AH + .05 + (PH + 1.15 - AH) * t)) for t in np.linspace(0, 1, 6)]
        for u, v in zip(L, L[1:]): s.beam((u[0], u[2]), (v[0], v[2]), .34, -.18, .5, 'coping', skip='', b=.03)
        s.edge_leaves(L[0] + (0, -.02, .2), L[-1] + (0, -.02, .2), (g * .6, 0, .8), .8, .26)
        for z, t, o, l in ((-.02, .55, .22, 'plinth'), (2.8, .2, .14, 'cornice'), (AH - .5, .3, .22, 'cornice')): s.belt(a0, a1, z, t, o, l, .95, .75)
        s.flank_pier(g * (AW - .1), 1.25, -1.4, PIER, 4.2, 2.2)
        with s.at(g * AW, 0, 0, 90 * g): s.wall(*((-.1, Y0 + .1) if g > 0 else (-Y0 - .1, .1)), -1.4, AH + .6, [], 'Rubble'); s.flank_pier(g * .55, 1.2, -1.4, [(4.9, 2.3), (9.4, 1.9), (12.9, 1.35)], 4.4, 2.4)
        with s.at(0, .35): s.flyer((g * (AW + .75), 11.9), (g * 6.5, 17.2), .48, .2, .16, 9, .32); s.flyer((g * (AW + .95), 15.0), (g * 6.5, 23.6), .44, .17, .08, 9, .3)
        s.hull_box(a0, a1, 0, 1.2, -1.4, AH)


@Z.mesh('CathCrossing', fallback=.03, resident=512, seed=35, foot=lambda x, y: 0.)
def crossing(s):
    """The transept with a wheel window in each gable, the square tower with its bell openings, the crocketed stone spire."""
    yc = (YC + YE) / 2; h = (YE - YC) / 2; X = 11.6; ze = CH - .4; ri = 11.4
    for g in (-1, 1):
        with s.at(g * X, yc, 0, 90 * g):
            ws = [s.great_window(x, .95, 5.2, 10.2, 1.9, 2, 0.) for x in (-2.3, 0., 2.3)]; s.wall(-h, h, -1.4, ze, ws, 'Rubble', 1.1); s.gable_wall(h, ze, ri, 'Rubble'); s.coped_gable(h + .05, ze, ri, -.2, .5, leaf=.4, step=.95, wide=.38, cross=1.7)
            s.rose(0, 18.6, 3.0, .0, 12); q = np.array([(3. * cos(a), .06, 18.6 + 3. * sin(a)) for a in np.linspace(0, 2 * pi, 33)[:-1]]); s.glass(-2.4, 2.4, 16.2, 21., .1, 0., .3)
            for z, t, o, l in ((-.02, .55, .22, 'plinth'), (4.4, .22, .16, 'cornice'), (13.6, .3, .22, 'cornice'), (ze - .3, .3, .25, 'cornice')): s.belt(-h, h, z, t, o, l, 1., .75)
            for k in (-1, 1): s.turret(k * (h + .1), .15, -1.4, 28.4, .95, 8, 22.5, belts=(4.5, 9.4, 13.7, 20.), lights=((24.6, .22, 2., range(8)),), cap=7.2, leaf=.24)
        for k in (-1, 1):                                                # the side walls of the arm
            with s.at(0, yc + k * h, 0, 90 + 90 * k): x0, x1 = sorted((-k * g * NW, -k * g * X)); w2 = s.great_window((x0 + x1) / 2, 1.3, 15.8, 20.2, 2.4, 2, 0., depth=.55); s.wall(x0, x1, -1.4, ze, [w2], 'Rubble', 1.2); s.belt(x0, x1, ze - .3, .3, .25, 'cornice', 1., .8); s.parapet(x0, x1, ze, 1.05, .28, .87, 'arch', snow=.9)
    with s.at(0, yc, 0, 90): s.gable_roof(h + .05, -X + .4, X - .4, ze + .1, ri, eave=.1, front=None, back=None, snow=.5, barge=False, rafters=False, ice=0.)
    # the tower
    t, z0, z1 = 4.35, 27., 53.
    with s.at(0, yc):
        for k in range(4):
            with s.at(0, 0, 0, 90 * k):
                with s.at(0, -t):
                    H = [dict(x0=x - .95, x1=x + .95, z0=38.6, z1=49.6, rise=1.9, pointed=True, depth=.8, floor=True) for x in (-1.75, 1.75)]; s.wall(-t, t, z0, z1, H, 'Rubble', 1.2)
                    for o in H:
                        c = (o['x0'] + o['x1']) / 2; s.ring(o, .3, -.05, .1, 11, block=.45); s.tracery(o, 2, .45, .12, .22); s.mold(on(arch(c, .95, 47.7, 1.9, 20, .32)), GK.HOOD, DR, stones=9, ends=True)
                        for i in range(26): zz = 38.8 + i * .4; s.bar([(.62, zz), (.92, zz + .22), (.92, zz + .27), (.62, zz + .05)][::-1], c - .95, c + .95, 'siding', b=0.)
                    q = np.array([(-t + .4, 1.0, 38.4), (t - .4, 1.0, 38.4), (t - .4, 1.0, 50.), (-t + .4, 1.0, 50.)]); m, uv = s.mapping(q, (0, -1, 0), (1, 0, 0), 'Rubble'); s.face(q, (0, -1, 0), uv(q), m, .1)
                    for x in np.linspace(-3.2, 3.2, 5): a = dict(x0=x - .55, x1=x + .55, z0=32.6, z1=36.4, rise=1.0, pointed=True); s.mold(np.vstack([[(x + .5, -.02, 32.6)], on(arch(x, .5, 35.3, 1.0, 12), -.02), [(x - .5, -.02, 32.6)]]), [(-.07, -.03), (-.07, .06), (.03, .09), (.03, -.03)], DR)
                    for z, tt, o in ((31.9, .3, .22), (37.4, .3, .24), (50.6, .3, .22), (z1 - .45, .3, .28), (z1 - .15, .3, .45)): s.belt(-t, t, z, tt, o, 'cornice', 1.05, .8)
                    s.parapet(-t + .5, t - .5, z1 + .15, 1.35, .32, 1.0, 'quatre', snow=.9)
                for x, y in ((-t, -t),):
                    n = 40
                    for j in range(n): a, b = z0 + (z1 - z0) * j / n, z0 + (z1 - z0) * (j + 1) / n; e = .78 - .012 * j * .6 + .015 * (j % 2); s.box(x - e, x + e, y - e, y + e, a + .003, b - .003, STONE, axis=(1, 0, 0) if j % 2 else (0, 1, 0), skip='z- z+' if j < n - 1 else 'z-', b=.04)
                    s.pinnacle(x, y, z1, 1.15, 3.0, 5.0, leaf=.3)
        s.floor(-t, t, -t, t, z1 + .1, 'Rubble'); s.stone_spire(0, 0, z1 + .1, 3.7, 38.5, 8, 22.5, .42, 1.9, 7, 'Rubble', 2.6, .11, lucarnes=((z1 + 3.2, .75), (z1 + 13.5, .5)))
        for k in range(4):                                               # little flyers from the corner pinnacles to the spire
            with s.at(0, 0, 0, 45 + 90 * k): s.flyer((-t * 1.41 + .5, z1 + 1.6), (-3.2, z1 + 5.6), .3, .2, .16, 6, .22, snow=.6)
    s.hull_box(-X, X, YC, YE, -1.4, ze)


@Z.mesh('CathApse', fallback=.04, seed=37, foot=lambda x, y: 0.)
def apse(s):
    """The five-sided end of the choir with tall windows between pinnacled buttresses."""
    r, sides = NW - .02, 8; W = 2 * sides * r * math.tan(pi / sides); w = W / sides; y0 = YE + BAY
    with s.bent(0, y0, W, r, sides, 180.):
        ws = [s.great_window(k * w, 1.05, 5.0, 19.6, 2.1, 2, 0., depth=.5) for k in (-2, -1, 0, 1, 2)]; s.wall(-2.5 * w, 2.5 * w, -1.4, CH, ws, 'Rubble', 1.1)
        for z, t, o, l in ((-.02, .55, .22, 'plinth'), (4.3, .22, .16, 'cornice'), (12.4, .2, .12, 'cornice'), (CH - .3, .3, .3, 'cornice')): s.belt(-2.5 * w, 2.5 * w, z, t, o, l, n=10, snow=.75)
        for k in range(-2, 3): s.parapet((k - .47) * w, (k + .47) * w, CH, 1.05, .28, .87, 'arch', snow=.9)
    for i in range(6):
        t = 2 * pi * (i - 2.5) / sides; k = r / cos(pi / sides)
        with s.at(k * -sin(t) * -1, y0 + k * cos(t), 0, 180 - degrees(t)): s.flank_pier(0, 1.1, -1.4, [(6.5, 1.9), (13.5, 1.5), (19.5, 1.0)], 3.6, 2.)
    s.spire(0, y0, [(CH + .3, r - .1), (CH + RI - .3, .12)], 8, 180., .55, wall=r - .3, finial=1.4, ice=0., look='Slate')
    for g in (-1, 1): 
        with s.at(g * NW, y0, 0, 90 * g): s.wall(-.3, .3, -1.4, CH, [], 'Rubble')
        with s.at(g * (AW + NW) / 2, y0 + .02, 0, 180): s.wall(-(AW - NW) / 2 - .02, (AW - NW) / 2 + .02, -1.4, PH, [], 'Rubble'); s.belt(-2.4, 2.4, AH - .3, .3, .25, 'cornice', 1., .8)
    s.hull_box(-NW, NW, YE + BAY, YE + BAY + 4., -1.4, CH)


@Z.mesh('CathTurret', fallback=.05, resident=64, seed=38, foot=None)
def outpost(s):
    """Painting 17, far left: a small tower with a spire on the shoulder of the rock, tied to the flank by a flying arch."""
    s.turret(0, 0, -34., 12.6, 1.75, 8, 22.5, belts=(-9., .2, 5.4, 9.4), lights=((1.6, .16, 1.6, (0, 6)), (6.4, .3, 2.2, range(8))), cap=10.2, leaf=.3, cross=1.5)
    with s.at(0, 0, 0, 45): [s.buttress(0, 1.3, -30., [(-4., 3.1), (3.2, 2.7)], course=.6)]
    s.flyer((1.2, 6.6), (6.0, 11.0), .7, .22, .6, 9, .42)


def place():
    for i in range(N + 1):
        y = Y0 + BAY * (i + .5) if i < N else YE + BAY / 2
        for g in (-1, 1): x, yy, _ = C.world(g * AW, y); Z.put('CathBayB' if (i, g) in ((4, 1), (2, -1), (6, -1)) else 'CathBayA', x, yy, 341., C.yaw + 90 * g)
    for m in ('CathRoof', 'CathFront', 'CathCrossing', 'CathApse'): Z.put(m, C.x, C.y, C.z, C.yaw)
    Z.put('CathTurret', *C.world(-17.0, Y0 + BAY)[:2], 341., C.yaw); at = lambda m, x, y, z, yaw=0., k=1., **q: Z.put(m, *C.world(x, y)[:2], C.z + z, C.yaw + yaw, k, **q)
    # the figures of the front: four in the niches, the carved field over the door, beasts at the foot of its gable, two guards beside the steps
    for m, x, k in (('StatueQueen', -3., .86), ('StatueKnight', -1., .92), ('StatueSaint', 1., .84), ('StatueWarden', 3., .74)): at(m, x, .2, 13.7, 0, k)
    at('Tympanum', 0., 1.72, 4.33, 0, 1.0); at('GargoyleB', -3.95, -.62, 6.2, -14, .62); at('GargoyleB', 3.95, -.62, 6.2, 14, .62); at('StatueWarden', -6.35, -2.35, .66, 8, .95); at('StatueKnight', 6.35, -2.35, .66, -8, .95)
    for x, a in ((-.86, 0), (.86, 0)): at('DoorKnocker', x, 1.84, 1.35, a, .62)
    for g in (-1, 1): at('GargoyleA', g * (AW + .55), -.2, 9.2, 45 * g, .8)


place()
if __name__ == '__main__': Z.main()
