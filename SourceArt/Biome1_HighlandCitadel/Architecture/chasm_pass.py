"""Realism Step 4b: the Weeping Chasm (paintings 12 to 15), from the Highland kit: cliff walk, watchtower, iron bridge, its gate, the climb.

  blender -b --factory-startup --python chasm_pass.py -- [part/of | only WatchTower,WatchBridge | plan]

Replaces SM_VX_WatchHouse, SM_VX_EastGate, SM_VX_GorgeWalk, SM_VX_AscentWalk (pass_meshes.py, crossing_meshes.py) and the cube that was the
bridge deck. Every walkable surface keeps its old line, width and height: check.py walks them. The crags themselves are in rock_union.py."""
import sys; sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0])
from zone import *
import highland_kit as K
import highland_props as Q

BRIDGE_CUBE = [a['label'][4:] for a in json.loads((ARCH / 'actors_dump.json').read_text()) if a['label'].startswith('HCW_WatchBridge_')] if (ARCH / 'actors_dump.json').exists() else []
Z = Zone('chasm', 'WeepingChasm', ['Pass_WatchHouse', 'MountainGate', 'Pass_GorgeWalk', 'Pass_AscentWalk', 'WatchBridge_0691'] + BRIDGE_CUBE)
T = Place(57., 450., 274.); BR = Place(85.4, 450., 274.); EG = Place(105.4, 450., 274.)
R = np.random.default_rng(13)
WEST = np.array([p for p in ROAD if 277 <= p[1] <= 442.5 and p[0] <= 57.1] + [(57., 444.45, 274.)]); EAST = np.array([p for p in ROAD if 450 <= p[1] <= 575 and p[0] >= 107]); EAST[-1] = (173.7, 571.4, 337.7)      # the last kerb ends before the turn to the bridge, level with the ground: citadel_high.py goes on from there
WAY = 'Cobble'


def slope(line, i): a, b = line[i], line[i + 1]; return (b[2] - a[2]) / hypot(*(b - a)[:2])


def spans(pts, every):
    """Points along a polyline, about `every` metres apart, that also keep its corners."""
    P = np.asarray(pts, float); keep = [0]; run = 0.
    for i in range(1, len(P)): run += np.linalg.norm(P[i] - P[i - 1]); (keep.append(i), run := 0.) if run >= every * .82 or i == len(P) - 1 else None
    return P[keep]


# ------------------------------------------------------------------ the cliff walk to the tower (13, 14)
def west_half(i, t):
    y = WEST[i][1] + t * (WEST[i + 1][1] - WEST[i][1]); w = float(np.interp(y, [277, 302, 320, 353, 374, 391, 402, 415, 432, 442], [3., 2.08, 1.98, 1.91, 1.93, 2.21, 2.51, 2.18, 2.88, 2.8])); return w, w


def west_steps(i): a, b = WEST[i], WEST[i + 1]; return math.ceil((b[2] - a[2]) / .166) if slope(WEST, i) > .4 else 0


def spear_fence(s, pts, posts=3.3, base=.34, H=1.2, broken=.12):
    """A low rubble kerb with spears on it, between square stone posts (paintings 13 and 14). A few panels lean, a few bars are gone."""
    P = spans(pts, posts); r = s.rng
    for i, (p, q) in enumerate(zip(P, P[1:])):
        L = np.linalg.norm(q - p); d = (q - p) / L; n = K.unit(np.cross(d, (0, 0, 1.))); a, b = p + d * .2, q - d * .2
        s.course(a, b, .40, base + .3, ('ashlar', 'dress_a', 'dress_b'), .62, up=-.3, snow=.45, b=.03); low = r.uniform() < broken
        t = 0. if not low else r.uniform(.12, .26); m = max(3, round(L / .165)); up = np.array([0, 0, 1.]); lean = up + n * t * r.choice((-1, 1)) * .8; lean /= np.linalg.norm(lean); o = np.array([0, 0, base])
        for h in (.09, .66, .74): s.tube(a + o + lean * h, b + o + lean * h, .017, .017, 'iron', 6, (False, False)); s.solid([v + o + lean * z + n * g * .021 for z in (h - .012, h + .012) for v, g in ((a, 1), (b, 1), (b, -1), (a, -1))], s.CUBE, 'rust' if low else 'iron', axis=d, b=0.)
        for j in range(1, m):
            if r.uniform() < (.22 if low else .03): continue
            c = a + (b - a) * j / m + o; k = lean + (d * r.normal(0, .035) + n * r.normal(0, .03)) * (3. if low or r.uniform() < .07 else .4); k /= np.linalg.norm(k); h = H - base + .06 + r.uniform(-.02, .02) + (.07 if j % 4 == 0 else 0.)
            s.tube(c - k * .04, c + k * h, .0125, .0115, 'iron', 6, (False, False)); s.lathe([(0, .012), (.02, .026), (.045, .027), (.15, 0)], 'iron', 5, c + k * h, k, (False, False), sharp=.9)
        s.hull([v + n * g * .16 + (0, 0, z) for v in (p, q) for g in (-1, 1) for z in (-.3, H)])
    for i, p in enumerate(P): j = min(i, len(P) - 2); e = P[j + 1] - P[j]; s.pier(*p, math.degrees(math.atan2(e[1], e[0])) + r.uniform(-4, 4), .5 + r.uniform(-.02, .03), H + r.uniform(-.05, .09), -.7, lean=2.5)


@Z.mesh('GorgeWalk', fallback=.05, seed=277, foot=ground)
def gorge_walk(s):
    """Painting 13: a worn, wet stone path along the cliff, a spear fence on the side of the drop, rough blocks along the rock."""
    E = s.way(WEST, west_half, west_steps, first=(1., 0.), look=WAY, snow=(.55, .02), rough=.022, tread=('tread', 'dress_a', 'dress_b'), width=.95); r = s.rng
    out = [p for i, q in enumerate(E['R']) for p in q[: None if i == len(E['R']) - 1 else -1] if p[1] < 436.4]; s.sf = .8; spear_fence(s, [p + (0, 0, -.02) for p in out])
    for i, q in enumerate(E['R']):                                       # the masonry under the edge; at the lip of the falls the water runs under the slabs
        for a, b in zip(q, q[1:]):
            if a[1] > 436.4: continue
            wet = 399.4 < (a[1] + b[1]) / 2 < 409.; s.panel(a - (0, 0, .03), b - (0, 0, .03), min(a[2], b[2]) - (1.1 if wet else 7.2), 'Rubble', .9)
            if r.uniform() < .55 and not wet:
                m = (a + b) / 2; d = b - a; n = np.array([d[1], -d[0], 0]) / hypot(*d[:2]); s.stone(m + n * .02 - (0, 0, r.uniform(.5, 3.)), (r.uniform(.4, .75), .24, r.uniform(.22, .34)), math.degrees(math.atan2(d[1], d[0])), look=('ashlar', 'dress_a', 'dress_b'), rough=.05)
        if i and i % 2: s.course(q[0] - (0, 0, 1.6), q[-1] - (0, 0, 1.6), .5, .24, 'cornice', 1., snow=.5) if not 398 < q[0][1] < 410 and q[0][1] < 430 else None
    for i, q in enumerate(E['L']):                                       # the inner side: a broken row of blocks against the rock, some rolled onto the way
        L = sum(np.linalg.norm(b - a) for a, b in zip(q, q[1:])); a, b = q[0], q[-1]; d = K.unit(b - a); n = np.array([d[1], -d[0], 0.]); t = r.uniform(0, .5)
        s.panel(b - (0, 0, .05), a - (0, 0, .05), min(a[2], b[2]) - 1.2, 'Rubble', 1.2)
        while t < L - .3 and a[1] < 440:
            w = r.uniform(.28, .8); h = r.uniform(.14, .42); p = a + (b - a) * (t + w / 2) / L; s.stone(p - n * r.uniform(-.06, .2) + (0, 0, h * .32), (w, r.uniform(.26, .5), h), math.degrees(math.atan2(d[1], d[0])) + r.uniform(-14, 14), r.uniform(-7, 7, 2), ('ashlar', 'dress_a', 'dress_b'), .1, .045, tone=r.uniform(.3, .55)); t += w + r.choice((r.uniform(.02, .12), r.uniform(.5, 2.4)))
    for _ in range(46):                                                  # loose stones and snow in the corners
        i = r.integers(1, len(WEST) - 3); f = r.uniform(); c = WEST[i] + (WEST[i + 1] - WEST[i]) * f; l, w = west_half(i, f); d = K.unit(WEST[i + 1] - WEST[i]); n = np.array([d[1], -d[0], 0.]); g = r.choice((-1, 1), p=(.7, .3)); o = g * (w - r.uniform(.1, .42)); k = r.uniform(.07, .2); s.stone(c + n * o + (0, 0, k * .3 + .034), (k * 1.4, k, k * .8), r.uniform(0, 180), r.uniform(-14, 14, 2), ('dress_a', 'dress_b'), .16, .02)
    for q, g in ((E['L'], -1), (E['R'], 1)):
        for p in q:
            for a, b in zip(p, p[1:]):
                if r.uniform() < .42 and slope(np.array([a, b]), 0) < .39: d = b - a; n = np.array([d[1], -d[0], 0]) / hypot(*d[:2]); w = r.uniform(.35, .8); s.crest(a, b, w, .012, -g * (w / 2 + .06), r.uniform(.05, .11), .75)


# ------------------------------------------------------------------ the watchtower
@Z.mesh('WatchTower', fallback=.03, resident=512, seed=57, foot=T.ground)
def watchtower(s):
    """Painting 14: a square tower on the bend of the road. The way comes in from the south and leaves to the east, over the bridge."""
    H, I, U = 5.45, 2.98, 4.95; door = 1.74; r = s.rng; s.inside = lambda x, y, z: abs(x) < I + .15 and abs(y) < I + .15 and z < 6.4
    s.floor(-6.5, 6.5, -6.5, 6.5, .032, WAY, cell=.9); s.hull_box(-6.56, 6.56, -6.56, 6.56, -1.6, .032)
    for k in range(4):
        with s.at(0, 0, 0, 90 * k):
            j = k % 2; e = H + (.3 if j == 0 else .04); open_ = k < 2
            s.course((-6.5, -6.5, -.3), (6.5, -6.5, -.3), .34, .325, ('dress_a', 'dress_b'), 1., side=.0) if not open_ else [s.course((a, -6.5, -.3), (b, -6.5, -.3), .34, .325, ('dress_a', 'dress_b'), 1.) for a, b in ((-6.5, -2.95), (2.95, 6.5))]
            with s.at(0, -H):
                holes = []
                if open_:
                    op, dp = s.orders(door, 0., 3., 2.4, [(.3, .32), (.28, .3)], n=13, roll=.06, base=.4); holes = [dict(op, depth=.02)]; s.ring(dict(op), .17, -.15, .06, 17, look=('dress_b',), key=1.3, jamb=False)
                    for g in (-1, 1): s.stone((g * (op['x1'] + .1), -.1, 2.9), (.3, .3, .34), look='dress_a', rough=.04)
                    with s.at(0, dp): s.wall(-2.45, 2.45, 0., 6.2, [dict(x0=-door, x1=door, z0=0., z1=5.4, rise=2.4, pointed=True, depth=H - I - dp, floor=False)], 'Rubble', .8, reveal='Vault')
                s.wall(-H, H, -2.6, 8.12, holes, 'Rubble', .85); s.studs(-H + .6, H - .6, 1.2, 7.7, [dict(x0=-3.1, x1=3.1, z0=0, z1=6.4)] if open_ else [], 12 if open_ else 22)
                for a, b in (((-e, -2.62), (2.62, e)) if open_ else ((-e, e),)):      # the battered foot
                    n = max(2, round((b - a) / .85))
                    for i in range(n): u, v = a + (b - a) * i / n, a + (b - a) * (i + 1) / n; s.bar([(.05, -.7), (-.3, -.7), (-.3, .62), (-.05, .98), (.05, .98)], u + .003, v - .003, 'plinth', b=.03); s.snow((u, -.3, .63), (v, -.3, .63), (v, -.05, .99), (u, -.05, .99), .07, .6, .12)
                s.belt(-H - (.17 if j == 0 else 0), H + (.17 if j == 0 else 0), 7.8, .32, .17, piece=1.)
                e2 = H + (.05 if j == 0 else -.4); c = H - U          # the wall steps back over the first storey
                s.bar([(c + .05, 8.12), (-.05, 8.12), (-.05, 8.2), (c + .02, 8.78), (c + .05, 8.78)], -e2, e2, 'coping'); s.snow((-e2, -.05, 8.205), (e2, -.05, 8.205), (e2, c, 8.785), (-e2, c, 8.785), .09, .8, .16)
                for g in (-1, 1): s.buttress(g * (H - .66), 1.2, -2.6, [(2.7, .92), (6.5, .5)])
                if not open_:                                             # painting 14 and 15: a blind arch, and a slit to the north
                    b = dict(x0=-1.5, x1=1.5, z0=.98, z1=6., rise=1.9, pointed=True, depth=.3); s.ring(b, .3, -.12, .05, 13, block=.44); s.ring(dict(b, x0=-1.2, x1=1.2, z1=5.7, rise=1.6), .14, -.05, .03, 11, look=('dress_b',), jamb=False)
            with s.at(0, -I, 0, 180): s.wall(-I, I, 0., 6.3, [dict(x0=-door, x1=door, z0=0., z1=5.4, rise=2.4, pointed=True, depth=.02, floor=False)] if open_ else [], 'Rubble', .8); s.studs(-I, I, .3, 5.6, [dict(x0=-door - .2, x1=door + .2, z0=0, z1=5.6)] if open_ else [], 7)
            with s.at(0, -U):
                o = [dict(x0=c - .31, x1=c + .31, z0=16.7, z1=19.25, rise=.5, pointed=True, depth=.5) for c in (-1.45, 1.45)] + [dict(x0=-.18, x1=.18, z0=11.2, z1=13.3, rise=.26, pointed=True, depth=.5)]
                s.wall(-U, U, 8.1, 22.36, o, 'Rubble', .85, reveal='ashlar'); lit = {0: (.0, .85, 0), 1: (.6, 0, 0), 2: (0, 0, .5), 3: (0, 0, 0)}[k]; [s.lancet(q, l, t=.2 if i < 2 else .15) for i, (q, l) in enumerate(zip(o, lit))]
                a = U + (.13 if j == 0 else 0); s.belt(-a, a, 14.7, .27, .13); s.belt(-a, a, 20.3, .24, .12); s.studs(-U + .7, U - .7, 9., 20.2, o, 30)
            s.quoins(H, -H, 1., 7.8, 1, -1, H=.42, long=.62, short=.36); s.quoins(U, -U, 8.8, 20.3, 1, -1, H=.42, long=.6, short=.34)
    for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)): s.hull_box(*sorted((a * door, a * H)), *sorted((b * door, b * H)), -2.6, 6.3) if False else None
    for x0, x1, y0, y1 in ((-H, -door, -H, -I), (door, H, -H, -I), (I, H, -H, -door), (I, H, door, H), (-H, H, I, H), (-H, -I, -H, H)): s.hull_box(x0, x1, y0, y1, -2.6, 6.3)
    s.hull_box(-H, H, -H, H, 6.3, 8.1); s.hull_box(-U, U, -U, U, 8.1, 22.); s.square_head(U, 20.85, .62, 1.5, .93, 1., 2.15, 1.45, 3.25, 1.3, .98, .55, gone=(3,))
    # The room: rough walls under oak beams, a lantern over the turn of the way.
    for y in (-2.1, -.7, .7, 2.1): s.box(-I - .05, I + .05, y - .17, y + .17, 5.86, 6.24, ('beam_a', 'beam_b'), axis=(1, 0, 0), skip='x- x+', b=.022)
    P = np.array([(-I, -I, 6.24), (I, -I, 6.24), (I, I, 6.24), (-I, I, 6.24)]); m, uv = s.mapping(P, (0, 0, -1), (0, 1, 0), 'Planks'); s.face(P, (0, 0, -1), uv(P), m, .35)
    Q.lantern(s, 0, 0, 3.7, 1.25); s.chain((0, 0, 4.42), (0, 0, 5.9), .12, .07, .009); s.lights.append(dict(kind='gate', at=[0., 0., 3.95]))
    for g in (-1, 1): Q.wall_lantern(s, g * 2.75, -H - .06, 2.7, .42, 'lantern', 1.05)      # painting 14 has none; two small lamps mark the door for the player


# ------------------------------------------------------------------ the iron bridge
@Z.mesh('WatchBridge', fallback=.04, resident=512, seed=85, foot=None)
def watchbridge(s):
    """Painting 14: a riveted arch between two stone abutments, upright struts and ties in its spandrels, a thin deck, an ornate railing."""
    ax, az, zs = 19.04, 16.78, -20.6; X = lambda t: -ax * cos(t); arc = lambda t, o=0.: (-(ax + o) * cos(t), zs + (az + o) * sin(t)); I = 'iron'
    s.contact = False; x0, x1 = -21.9, 21.6
    s.floor(x0, x1 + .9, -2.6, 2.6, .05, WAY, cell=.9); s.hull_box(-23., 24.6, -3., 3., -1.2, .05)
    for g in (-1, 1): s.course((x0, g * 2.74, -.2), (18.8, g * 2.74, -.2), .32, .42, ('dress_a', 'dress_b', 'sill'), 1.15, snow=.6); s.crest((x0, g * 2.2, 0), (x1, g * 2.2, 0), .75, .055, 0., .09, .75)
    P = np.array([(x0, -2.8, -.2), (x1, -2.8, -.2), (x1, 2.8, -.2), (x0, 2.8, -.2)]); m, uv = s.mapping(P, (0, 0, -1), (0, 1, 0), 'Planks'); s.face(P, (0, 0, -1), uv(P), m, .3)
    n = 34; T_ = np.linspace(.14, pi - .14, n + 1); V = np.arange(-16.2, 16.3, 1.8)
    for g in (-1, 1):
        s.girder((-19.5, g * 2.78, -1.2), (18.6, g * 2.78, -1.2), 1.0, .3, 1.27)
        s.tracery_rail((x0 + .3, g * 2.74, .22), (18.5, g * 2.74, .22), 1.06, .46, posts=8)
        for x in (x0 + .1, 18.75): s.pier(x, g * 2.74, .0, 0, .52, 1.3, -.4)
    for y in (-2.62, 0., 2.62):
        for o in (0., .86): s.curve([arc(t, o) for t in T_], .1, y - .2, y + .2, I, skip=''); s.curve([arc(t, o + (.09 if o == 0 else -.09)) for t in T_], .1, y - .035, y + .035, I, skip='')
        for i in range(n):                                               # the web of the rib: a zigzag of flat ties
            a, b = (arc(T_[i], .06), arc(T_[i + 1], .8)) if i % 2 else (arc(T_[i], .8), arc(T_[i + 1], .06)); s.beam(a, b, .085, y - .045, y - .015, I, skip='', b=.004); s.beam(arc(T_[i], .03), arc(T_[i], .83), .07, y + .012, y + .045, I, skip='', b=.004)
            if y < 0: [s.lathe([(0, .022), (.012, .018), (.018, 0)], 'rust', 6, (q[0], y - .2, q[1]), (0, -1, 0), caps=(False, False)) for q in (arc((T_[i] + T_[i + 1]) / 2, .0), arc((T_[i] + T_[i + 1]) / 2, .86))]
        top = lambda x: zs + (az + .86) * math.sqrt(max(0., 1 - (x / (ax + .86)) ** 2))
        for i, x in enumerate(V):
            z = top(x)
            if -1.25 - z > .3: s.box(x - .1, x + .1, y - .1, y + .1, z - .05, -1.15, I, axis=(0, 0, 1), b=.012); s.box(x - .17, x + .17, y - .15, y + .15, -1.32, -1.16, I, b=.01); s.box(x - .16, x + .16, y - .14, y + .14, z - .02, z + .12, I, b=.01)
            if i + 1 < len(V):                                           # ties lean towards the crown
                w = V[i + 1]; a, b = ((x, -1.3), (w, top(w) + .1)) if x + w < 0 else ((x, top(x) + .1), (w, -1.3))
                if -1.3 - max(a[1], b[1]) > -5 and abs(a[1] - b[1]) > .7: s.beam(a, b, .09, y - .055, y - .025, I, skip='', b=.004)
        if y == 0: s.box(-19.5, 19.5, -.14, .14, -1.18, -.62, I, axis=(1, 0, 0), b=.01)
    for i, x in enumerate(V):                                            # cross bearers under the deck, wind bracing between the ribs
        s.box(x - .1, x + .1, -2.8, 2.8, -.62, -.2, I, axis=(0, 1, 0), b=.01); z = top(x)
        if i % 2 == 0:
            for zz in ([z - .5] if -1.2 - z < 3 else [z - .5, (z - 1.2) / 2]): s.tube((x, -2.6, zz), (x, 2.6, zz), .06, .06, I, 8, (False, False))
            if -1.2 - z > 2.2: [s.tube((x, -2.6 * g, z), (x, 2.6 * g, -1.3), .028, .028, I, 6, (False, False)) for g in (-1, 1)]
    for g in (-1, 1):                                                    # the abutments, stepped and battered down the cliff
        c = g * 19.95
        for z0, z1, hx, hy in ((-72., -23., 3.15, 5.0), (-23., -11., 2.9, 4.7), (-11., -1.3, 2.65, 4.35)):
            s.block(c - hx, c + hx, -hy, hy, z0, z1, 'Rubble', top=True, cell=1.5 if z0 < -30 else 1.); lo = max(z0, -44.)
            for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)): s.quoins(c + a * hx, b * hy, lo, z1 - .32, a, b, H=.5, long=.8, short=.45)
            for k in range(4):
                w, d = (hx, hy) if k % 2 == 0 else (hy, hx)
                with s.at(c, 0, 0, 90 * k):
                    with s.at(0, -d): s.belt(-w - (.18 if k % 2 == 0 else 0), w + (.18 if k % 2 == 0 else 0), z1 - .34, .34, .18, piece=1.1, snow=.8); s.studs(-w + .8, w - .8, max(z0, -30.), z1 - .6, [], 12)
        for f in (0, 180):                                               # a pointed recess in each front
            with s.at(c, 0, 0, f):
                with s.at(0, -4.35): q = dict(x0=-1.1, x1=1.1, z0=-9.6, z1=-3.4, rise=1.4, pointed=True); s.ring(q, .3, -.12, .05, 13, block=.45)
        s.box(c - 2.9, c + 2.9, -4.5, 4.5, -1.3, -.85, 'coping', axis=(0, 1, 0)); [s.block(c - 2.55, c + 2.55, *sorted((e * 3., e * 4.3)), -.9, .55, 'Rubble', top=False) or s.course((c - 2.6, e * 3.65, .5), (c + 2.6, e * 3.65, .5), 1.4, .2, 'coping', .9, snow=.5) or s.crest((c - 2.35, e * 3.65, .69), (c + 2.35, e * 3.65, .69), 1.15, 0., 0., .2, .9) for e in (-1, 1)]


# ------------------------------------------------------------------ the gate at its far end
@Z.mesh('BridgeGate', fallback=.04, resident=256, seed=105, foot=EG.ground)
def bridgegate(s):
    """Paintings 13 and 14: a small broken gate on the far bank. Painting 15: the corner of its turret, with a corbel table and merlons."""
    t = 1.1; a, b = -4.7, 3.2; r = s.rng
    for f in (-90, 90):                                                  # its two faces: x runs to the south on the west face, to the north on the east face
        with s.at(0, 0, 0, f):
            u, v = (a, b) if f < 0 else (-b, -a)
            with s.at(0, -t):
                op, dp = s.orders(2.3, 0., 3.7, 2.5, [(.26, .26)], n=13, roll=.05, base=.4); s.wall(u, v, -3., 6.7, [dict(op, depth=.02)], 'Rubble', .8); s.belt(u, v, 6.5, .2, .1, piece=.8, snow=0)
                with s.at(0, dp): s.wall(-2.6, 2.6, 0., 6.4, [dict(x0=-2.3, x1=2.3, z0=0., z1=6.2, rise=2.5, pointed=True, depth=t - dp, floor=False)], 'ashlar', .8, reveal='Vault')
                s.studs(u + .3, v - .3, .5, 6.2, [dict(op, x0=op['x0'] - .2, x1=op['x1'] + .2)], 10)
    for y, e in ((-b, -1), (-a, 1)):                                     # its ends
        with s.at(0, y, 0, 0 if e < 0 else 180): s.wall(-t, t, -3., 6.7, [], 'Rubble', .8)
        for x in (-1, 1): s.quoins(x * t, y, -2., 6.4, x, e, H=.4)
    with s.at(0, 0, 0, -90):                                             # broken masonry on top and to the south
        s.ruin(a, b, 6.7, lambda x: 7.75 + .75 * sin(x * 1.3 + 1.2) - max(0., x) * .42, 2 * t - .1, hull=False); s.ruin(b, 6.1, -3., lambda x: 5.4 - 1.65 * (x - b) + .3 * sin(4 * x), 1.7); s.crest((-4.3, .0, 7.4), (1.2, .0, 7.5), 1., .25, 0., .16, .8)
    for y0, y1 in ((2.3, 4.7), (-3.2, -2.3)): s.hull_box(-t, t, y0, y1, -3., 6.7)
    s.block(-.55, .55, 4.7, 7.0, -13., 3.9, 'Rubble', sides='EW', top=False)      # a short wall to the turret
    for f in (-1, 1):
        with s.at(f * .55, 0, 0, 90 * f): c, d = sorted((f * 4.7, f * 7.)); s.belt(c, d, 3.7, .2, .1, snow=0)
    s.course((0, 4.7, 3.9), (0, 7., 3.9), 1.3, .18, 'coping', .8, snow=.9)
    # The turret: its south-east corner stands beside the way.
    h = 2.05
    with s.at(.2, 9.0):
        s.block(-h, h, -h, h, -22., 6.86, 'Rubble', top=False, cell=.8)
        for k in range(4):
            with s.at(0, 0, 0, 90 * k):
                j = k % 2 == 0
                with s.at(0, -h):
                    o = [dict(x0=-.17, x1=.17, z0=3.95, z1=5.35, rise=.24, pointed=True, depth=.4)]; e = h + (.13 if j else 0); s.belt(-e, e, 3.35, .24, .13, piece=.8); s.belt(-e - .06, e + .06, .55, .3, .2, 'plinth', piece=.8)
                    for q in o: s.glass(q['x0'], q['x1'], q['z0'], q['z1'], -.004, 0., .3); s.ring(q, .19, -.07, .03, 9, block=.34)
                    s.studs(-h + .5, h - .5, .9, 5.4, o, 9)
                    if k < 2: s.buttress(h - .55 if k == 0 else -h + .55, .95, -4., [(2.15, .72)])
                s.quoins(h, -h, .9, 5.6, 1, -1, H=.38)
        s.square_head(h, 5.7, .42, 1.15, .72, .85, 1.85, .95, 2.5, .9, .75, .42, cell=.5, w=.26, gone=(2,)); s.hull_box(-h, h, -h, h, -22., 6.8)


# ------------------------------------------------------------------ the climb to the citadel (15)
def east_steps(i): return max(1, math.ceil((EAST[i + 1][2] - EAST[i][2]) / .166)) if slope(EAST, i) > .146 else 0


def posts_and_chains(s, pts, every=2.9, H=1.12):
    """Iron posts with a sagging chain between them (painting 15)."""
    P = spans(pts, every); up = []
    for p in P: q = p + (s.rng.normal(0, .02), s.rng.normal(0, .02), 0); l = K.unit((s.rng.normal(0, .025), s.rng.normal(0, .025), 1.)); s.lathe([(-.35, .05), (0, .05), (.015, .085), (.05, .085), (.07, .046), (H - .16, .037), (H - .15, .055), (H - .1, .06), (H - .06, .05), (H - .05, .028), (H + .04, 0)], 'iron', 8, q, l, (False, False), sharp=.8); s.box(q[0] - .17, q[0] + .17, q[1] - .17, q[1] + .17, q[2] - .4, q[2] + .035, 'dress_a', b=.02); s.hull_box(q[0] - .06, q[0] + .06, q[1] - .06, q[1] + .06, q[2] - .3, q[2] + H); up.append(q + l * (H - .13))
    for p, q in zip(up, up[1:]): L = np.linalg.norm(q - p); s.festoon(p, q, .1 * L * s.rng.uniform(.8, 1.2))


def climb(name, lo, hi, seed):
    @Z.mesh(name, fallback=.05, seed=seed, foot=ground)
    def f(s):
        line = EAST[lo:hi + 1]; half = lambda i, t: (2.21, 2.21); r = s.rng
        def normal(k):                                                   # the mitre at a place where two parts of the climb meet
            if not 0 < k < len(EAST) - 1: return None
            a, b = (np.array([d[1], -d[0]]) / hypot(*d[:2]) for d in (EAST[k] - EAST[k - 1], EAST[k + 1] - EAST[k])); return (a + b) / (1 + a @ b)
        E = s.way(line, half, lambda i: east_steps(i + lo), first=normal(lo), last=normal(hi), look=WAY, snow=(1., .42), rough=.02, tread=('tread', 'dress_a', 'dress_b'), width=1.1); s.sf = 1.
        for g, key in ((-1, 'L'), (1, 'R')):
            for i, q in enumerate(E[key]):
                k = i + lo; pts = [p for p in q]
                for a, b in zip(q, q[1:]):                               # masonry under the outer edge, a kerb with snow on it
                    A_, B_ = (b, a) if g < 0 else (a, b); s.panel(A_ - (0, 0, .03), B_ - (0, 0, .03), min(a[2], b[2]) - (8. if g < 0 else 2.6), 'Rubble', 1.1)
                L = np.linalg.norm(q[-1] - q[0]); kerb = k >= 2 or g < 0
                if kerb: s.course(q[0], q[-1], .3, .36, ('dress_a', 'dress_b', 'ashlar'), .78, up=-.24, side=-g * .16, snow=.95, thick=.12, b=.03)
                if g < 0 and k % 3 == 1: s.course(q[0] - (0, 0, 1.3), q[-1] - (0, 0, 1.3), .44, .22, 'cornice', 1., side=.0, snow=.9)
                if k == 0 or (g > 0 and k < 6) or (g < 0 and k == 1): continue
                m = max(1, round(L / 2.9)); posts_and_chains(s, [q[0] + (q[-1] - q[0]) * j / m - np.array([*(np.array([(q[-1] - q[0])[1], -(q[-1] - q[0])[0]]) / hypot(*(q[-1] - q[0])[:2]) * g * .16), -.1]) for j in range(m + 1)])
                if r.uniform() < .8: w = r.uniform(.5, 1.1); s.crest(q[0], q[-1], w, .05 if not east_steps(k) else .16, -g * (w / 2 + .3), r.uniform(.12, .2), .72)
        if lo: return
        # The landing at the end of the bridge, its railing to the west and the low parapet to the south-east (painting 15).
        C = [np.array(p) for p in ((107.26, 455.23, 274.084), (109.72, 452.29, 274.023), (111.86, 456.71, 274.028), (110.46, 457.53, 274.138))]; m, uv = s.mapping(np.array(C), (0, 0, 1), (1, 0, 0), WAY); s.face(np.array(C) + (0, 0, .034), (0, 0, 1), uv(np.array(C)), m, .5); s.hull([c + (0, 0, z) for c in C for z in (.034, -2.7)])
        a, b = C[0], C[3]; d = K.unit(b - a); s.panel(b, a, 270.6, 'Rubble', .9); s.course(a, b, .34, .3, ('dress_a', 'dress_b'), .9, up=-.12, snow=.6); s.tracery_rail(a + d * .3 + (0, 0, .18), b - d * .3 + (0, 0, .18), 1.05, .42, posts=3)
        for p in (a, b): s.pier(*p, math.degrees(math.atan2(d[1], d[0])), .56, 1.42, -1.2)
        s.crest(a + d * .3, b - d * .3, .7, .05, .55, .12, .75)
        for i in (0, 1):
            q = E['R'][i]; s.course(q[0], q[-1], .5, .74, ('ashlar', 'dress_a', 'dress_b'), .74, up=-.3, side=-.02, snow=.95, thick=.13, b=.035); d = q[-1] - q[0]; n = np.array([d[1], -d[0], 0]) / hypot(*d[:2]) * .25; s.hull([v + n * g + (0, 0, z) for v in (q[0], q[-1]) for g in (-1, 1) for z in (-.3, .44)])
    return f


climb('AscentWalk_A', 0, 8, 451); climb('AscentWalk_B', 8, 17, 452); climb('AscentWalk_C', 17, len(EAST) - 1, 453)


def place():
    Z.put('WatchTower', T.x, T.y, T.z, label='Pass_WatchHouse'); Z.put('WatchBridge', BR.x, BR.y, BR.z, label='WatchBridge'); Z.put('BridgeGate', EG.x, EG.y, EG.z, label='MountainGate'); Z.put('GorgeWalk', 0, 0, 0, label='Pass_GorgeWalk')
    for k in 'ABC': Z.put('AscentWalk_' + k, 0, 0, 0, label='Pass_AscentWalk_' + k)
    low = lambda x, y, r=.4: min(ground(x + a, y + b) for a in (-r, r) for b in (-r, r))
    for k in range(4): x, y, z = T.world((4.95 + .1) * (1 if k in (0, 1) else -1), (4.95 + .1) * (1 if k in (1, 2) else -1), 20.0); Z.put('GargoyleA', x, y, z, 45 + 90 * k, .95, 'Pass_TowerGargoyle_%d' % k)
    x, y, z = T.world(0, -5.45 - .10, 6.42); Z.put('Crest', x, y, z, 0, .98, 'Pass_TowerCrest'); x, y, z = T.world(.55, 2.98 - .5, .03); Z.put('SpearRack', x, y, z, 0, .95, 'Pass_SpearRack'); x, y, z = T.world(-2.4, 1.2, .03); Z.put('WarChest', x, y, z, 90, .95, 'Pass_Chest')
    x, y, z = T.world(-2.35, -.6, .03); Z.put('BarrelIn', x, y, z, 30, 1., 'Pass_Barrel_0'); x, y, z = T.world(-2.3, -1.45, .03); Z.put('BarrelIn', x, y, z, 80, .92, 'Pass_Barrel_1')
    Z.put('Cresset', 54.9, 442.95, 274.04, 15, 1., 'Pass_Cresset_0', fire='street fire'); Z.put('WatchBell', 109.6, 445.4, low(109.6, 445.4, .6) - .02, 210, 1., 'Pass_WatchBell')     # beside the tower's door; past the far gate, on the right
    x, y, z = T.world(-2.2, 2.25, .03); Z.put('Cresset', x, y, z, 40, .95, 'Pass_Cresset_1', fire='street fire')


place()
if __name__ == '__main__': Z.main()
