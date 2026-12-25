"""Realism Step 4b: the upper village (paintings 11 and 12, and the roofs of 00b).

  blender -b --factory-startup --python upper_village.py -- [k/n | only TurnStairs,House_24 | plan]

Twenty plots uphill of y 104, the turning stairs, the three long flights and the lane along the cliff. Replaces SM_VX_TurnStairs
(LanternStairs), SM_VX_CliffLane (UpperStreet), SM_VX_Ironwork (CliffBalustrade) and the Plot kits, also those of the back rows, which
take the shared houses of the lower village. Every tread keeps its old place: check.py walks them."""
import sys; sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0])
from zone import *
import highland_kit as K
import highland_props as Q
import lower_village as LV
from chasm_pass import spear_fence, spans

TOWN = SITE['village']; LOTS = LV.LOTS; FLIGHTS = [tuple(f) for f in TOWN['flights']]; EXIT = np.array(TOWN['exitroad'], float)
DUMP = json.loads((ARCH / 'actors_dump.json').read_text()); KITS = {a['label'][4:]: a for a in DUMP if a['label'].endswith('_Kit')}
OLD_LIGHTS = ['StairLamp_%d_%d' % (k, e) for k in (4, 6) for e in (-1, 1)] + ['UpperLight_%02d' % i for i in range(9)] + ['UpperDoor_%02d' % i for i in range(9)]
Z = Zone('upper', 'UpperVillage', ['LanternStairs', 'UpperStreet', 'CliffBalustrade'] + OLD_LIGHTS + sorted(KITS))
STONES = ('ashlar', 'dress_a', 'dress_b'); UP = np.array([0., 0., 1.]); EAST_WEST = (1., 0.)


def road(y):
    """The middle of the street: x and height (m) at the walkthrough y, from the turning stairs to the end of the lane."""
    P = np.array([p for p in ROAD if 60 <= p[1] <= 278]); return float(np.interp(y, P[:, 1], P[:, 0])), float(np.interp(y, P[:, 1], P[:, 2]))


# ------------------------------------------------------------------ the houses
B = 'Brick'
# Left of the stairs the street is in the east (a place along the front counts from south to north), right of them in the west (north to south).
FRONT = {
    8: dict(storeys=(2.8,), hg=3.1, ridge='x', pitch=50, brace='cross', oriels=((1, 1.9, 1.25),), chimneys=((-.35, .3, B, .9),), lit=.5, snow=.5),
    9: dict(storeys=(2.7,), hg=3.0, ridge='y', pitch=51, brace='curve', bays=((-2.3, 1.6),), dormers=((1, 2.7),), breast=(0, 2.3, 1.45, .9, 1.7), lit=.5, snow=.45),
    10: dict(storeys=(2.7, 2.2), hg=3.2, ridge='x', pitch=47, brace='rake', balcony=(1, -2.2, 3.4), chimneys=((.45, .25, B, .8),), lit=.45, snow=.5),
    11: dict(storeys=(2.6,), hg=2.9, ridge='y', pitch=50, brace='cross', bays=((.4, 1.75),), chimneys=((.55, -.1, B, .9), (-.6, .2)), lit=.5, snow=.5),
    12: dict(storeys=(2.8,), hg=3.2, ridge='x', pitch=50, infill='Plaster', brace='curve', oriels=((1, -1.7, 1.3),), awning=(2.6, 3.), chimneys=((-.3, -.3, B, 1.),), lit=.5, snow=.45),
    13: dict(storeys=(2.7,), hg=3.0, ridge='y', pitch=49, brace='rake', dormers=((1, -2.3), (1, 2.3)), breast=(0, 1.9, 1.4, .85, 1.5), lit=.45, snow=.55),
    14: dict(storeys=(2.4,), hg=2.9, ridge='y', pitch=50, brace='cross', dormers=((1, -1.2),), chimneys=((-.45, .15, B, 1.0),), lit=.45, snow=.5),
    24: dict(storeys=(2.9,), hg=3.3, ridge='y', pitch=53, brace='curve', oriels=(), bays=((.1, 1.85),), dormers=((1, 3.9),), breast=(0, 2.2, 1.7, .95, 2.3), chimneys=((.72, .05, B, 1.3),), lit=.4, snow=.45),
    32: dict(storeys=(2.4,), hg=2.8, ridge='y', pitch=54, brace='cross', oriels=((0, 1.2, 1.15),), dormers=((1, -1.4),), chimneys=((.5, -.2, B, .9),), lit=.5, snow=.5),
    38: dict(storeys=(2.7, 2.2), hg=3.1, ridge='y', pitch=49, brace='rake', bays=((2.5, 1.55),), chimneys=((.3, .25, B, .8),), lit=.45, snow=.5),
    39: dict(storeys=(2.7,), hg=3.0, ridge='x', pitch=50, brace='cross', oriels=((3, 1.6, 1.3),), breast=(0, -1.9, 1.45, .9, 1.6), lit=.5, snow=.45),
    40: dict(storeys=(), hg=3.1, masonry=2.7, ridge='y', pitch=48, balcony=(3, .2, 4.4), dormers=((3, 2.9), (3, -2.7)), chimneys=((-.45, .25, B, .9),), lit=.55, snow=.5),
    41: dict(storeys=(2.6,), hg=2.9, ridge='y', pitch=51, brace='curve', bays=((-2.3, 1.6),), dormers=((3, 2.4),), breast=(0, -2.2, 1.5, .9, 1.7), lit=.45, snow=.5),
    42: dict(storeys=(2.7, 2.2), hg=3.1, ridge='x', pitch=47, brace='cross', oriels=((3, -1.5, 1.25),), chimneys=((.35, .3, B, .8),), lit=.5, snow=.45),
    43: dict(storeys=(2.6,), hg=3.0, ridge='y', pitch=50, brace='rake', dormers=((3, .2),), bays=((3.4, 1.5),), chimneys=((.35, -.25, B, 1.),), lit=.4, snow=.55),
    44: dict(storeys=(2.6,), hg=2.9, ridge='x', pitch=50, brace='curve', dormers=((0, -1.9), (0, 1.7)), chimneys=((-.35, .25, B, 1.3), (.7, .05, B, .7)), lit=.4, snow=.3),
    57: dict(storeys=(2.6,), hg=2.9, ridge='y', pitch=52, brace='cross', dormers=((3, 1.2),), bays=((-2.4, 1.6),), chimneys=((-.55, .1, B, 1.5), (.5, -.2)), lit=.45, snow=.45),
}
for _n in FRONT:
    def _make(s, n=_n):
        x, y, z, w, d = LOTS[n][:5]; lim, near = LV.limits(n); o = dict(FRONT[n]); brink = -.45 if n in (44, 57) else -99.; g = lambda a, b: max(ground(x + a, y + b) - z, brink)      # 44 and 57 stand on a ledge over the drop
        o['oriels'] = tuple(q for q in o.get('oriels', ()) if q[0] not in near); h = K.house('SM_HA_House_%02d' % n, w, d, g, 100 + n, street=1 if x < road(y)[0] else -1, limits=lim, blind=tuple(near), **o); h.foot = g; return h
    Z.mesh('House_%02d' % _n, fallback=.07)(_make)


def door_y(n):
    """Where the door of a front house stands (walkthrough y), and the street side of its wall."""
    x, y, z, w, d = LOTS[n][:5]; e = 1 if x < road(y)[0] else -1; return y + e * K.door_at(d, lambda a: ground(x + e * (w / 2 + .6), y + e * a) - z), x + e * w / 2


# ------------------------------------------------------------------ walls
def parapet(s, p, q, H=.84, w=.42, low=2.4, snow=.95, sink=None):
    """A rubble parapet under a thick, snowy coping along p -> q: the line of the treads, which may climb."""
    p, q = np.asarray(p, float), np.asarray(q, float); d = q - p; L = hypot(d[0], d[1]); n = np.array([d[1], -d[0], 0.]) / L * w / 2; t = UP * H; low_q = low if sink is None else sink
    s.panel(p + n + t, q + n + t, (p[2] - low, q[2] - low_q), 'Rubble', .7); s.panel(q - n + t, p - n + t, (q[2] - low_q, p[2] - low), 'Rubble', .7)
    s.course(p, q, w + .17, .17, 'coping', .84, up=H - .01, snow=snow, thick=.13, b=.036); s.hull([v + g * n + UP * z for v, l in ((p, low), (q, low_q)) for g in (-1, 1) for z in (-l, H + .15)])
    for _ in range(int(L * 1.1)):                                        # a few stones of the face stand proud
        t_ = s.rng.uniform(.06, .94); g = s.rng.choice((-1, 1)); c = p + d * t_ + n * g * .96 + UP * s.rng.uniform(-.1, H - .22); s.stone(c, (s.rng.uniform(.26, .5), .1, s.rng.uniform(.15, .24)), math.degrees(math.atan2(d[1], d[0])), look=STONES, rough=.05, b=.024)


def bank(s, pts, top, t=.5, piers=3.1, iron=0., low=None, cap=1.28, depth=.6):
    """A retaining wall with a level top along points (x, y): rubble, coping and snow, stone piers, on request an iron railing."""
    for i, (p, q) in enumerate(zip(pts, pts[1:])):
        p, q = np.array(p, float), np.array(q, float); L = float(np.linalg.norm(q - p)); m = (p + q) / 2; n = np.array([q[1] - p[1], p[0] - q[0]]) / L; yaw = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
        lo = min(ground(*(p + (q - p) * k + n * o)) for k in np.linspace(0, 1, 7) for o in (-.7, 0, .7)) - depth if low is None else low
        with s.at(*m, 0, yaw):
            s.block(-L / 2, L / 2, -t / 2, t / 2, lo, top - .15, 'Rubble', top=False, cell=.9); k = max(1, round(L / .82))
            for j in range(k): s.box(-L / 2 + L * j / k + .004, -L / 2 + L * (j + 1) / k - .004, -t / 2 - .08, t / 2 + .08, top - .15, top + .02, 'coping', axis=(1, 0, 0), b=.034)
            s.loaf(-L / 2, L / 2, -t / 2 - .06, t / 2 + .06, top + .022, .12, .9); c = max(1, math.ceil(L / piers))
            for j in range(int(i > 0), c + 1): x = -L / 2 + L * j / c; s.pier(x, 0, top, s.rng.uniform(-2, 2), .6, (cap if j in (0, c) else .55) if iron else .3, lo - top, .2, .09)
            if iron:
                for j in range(c): s.fence((-L / 2 + L * j / c + .3, 0, top + .02), (-L / 2 + L * (j + 1) / c - .3, 0, top + .02), iron, .17, rails=(.12, iron - .2), posts=9.)
            for _ in range(int(L * (top - lo) * .16)): s.stone((s.rng.uniform(-L / 2 + .3, L / 2 - .3), -t / 2 * s.rng.choice((-1, 1)), s.rng.uniform(lo + .5, top - .35)), (s.rng.uniform(.34, .66), .13, s.rng.uniform(.18, .3)), look=STONES, rough=.05, b=.026)


def paved(x, y):
    """Height of what one walks on: the landscape, or the cobbles of the lane, the landings and the square where they lie over it."""
    c, z = road(y); g = ground(x, y); near = abs(x - c) < (2. if y > 205.6 else 4.2) and not any(a[1] < y < b[1] for a, b in RAMPS); return max(g, z + .05) if near and z - g < .6 else g


def edges(E, side, off=.2):
    """The outer edge of a way, moved outwards by `off` along x: one list of points for each segment."""
    g = -1 if side == 'L' else 1; return [[p + (g * off, 0, 0) for p in q] for q in E[side]]


# ------------------------------------------------------------------ the turning stairs (11)
@Z.mesh('TurnStairs', fallback=.05, seed=11, foot=ground)
def turn_stairs(s):
    """Painting 11: a broad first flight between thick parapets, two flights that turn uphill, walls and railings round the yards."""
    P = [(-1.58, 67.7, 162.)] + [f[:3] for f in FLIGHTS]; W = [2.75] + [max(f[3], 2.16) for f in FLIGHTS]; n = [0] + [b[4] for b in FLIGHTS[1:]]
    E = s.way(P, lambda i, t: (W[i] + (W[i + 1] - W[i]) * t,) * 2, lambda i: n[i], look='Cobble', snow=(.95, .10), across=EAST_WEST, width=1.15, rough=.012, tread=('tread', 'dress_a', 'dress_b')); s.sf = 1.
    for key, g in (('L', -1), ('R', 1)):
        Q_ = edges(E, key)
        for i in range(1, len(P) - 1):
            k = i - 1; a, b = Q_[i][0], Q_[i][-1]
            if not n[i] and g == (-1 if k in (1, 5) else 1): continue
            parapet(s, a, b, .86 if n[i] else .8)
        for i in range(1, len(P)):
            v = Q_[min(i, len(P) - 2)][0 if i < len(P) - 1 else -1]; first = i == 1; s.pier(*(v if not first else v + (g * .06, 0, 0)), s.rng.uniform(-2, 2), .74 if first else .62, 1.42 if first else 1.24, -2.2, .22, .11, .95)
    # Left: two tiers under the terrace of house 7, then the wall that keeps its bank off the stairs.
    bank(s, [(-5.95, 78.5), (-3.05, 78.5)], 165.75); bank(s, [(-6.9, 81.35), (-2.62, 81.35)], 168.05, iron=.95); bank(s, [(-2.62, 81.35), (-2.2, 84.9)], 168.05, iron=.95); bank(s, [(-2.2, 84.9), (-2.2, 88.3)], 169.35); bank(s, [(-2.25, 88.3), (-3.75, 92.5)], 169.75)
    # Right: the high wall over the lower yard with a store door at its foot, and the bank beside the upper flight.
    bank(s, [(3.25, 80.55), (5.6, 80.55)], 167.4, iron=1., low=160.6); bank(s, [(2.95, 90.7), (2.05, 94.3), (1.82, 97.7)], 172.3); bank(s, [(1.82, 97.7), (2.75, 99.2), (3.1, 103.2)], 172.75)
    with s.at(4.45, 80.3, 161.05):
        d = dict(x0=-.52, x1=.52, z0=.0, z1=2.05, rise=.4, depth=.02); s.ring(d, .24, -.1, .02, 9); s.door(dict(d, depth=-.02)); Q.wall_lantern(s, -.86, -.02, 1.85)
    bank(s, [(-5.7, 98.1), (-4.05, 98.1), (-3.35, 101.7), (-3.4, 104.2)], 173.45); bank(s, [(7.0, 100.5), (5.15, 100.5), (5.15, 105.2)], 174.25, iron=.95)
    for x, y, yaw, L, w, H in ((-4.6, 78.15, 0, 2.2, .8, .3), (-4.4, 81.0, 0, 3.4, 1.1, .35), (3.9, 80.2, 0, 1.3, .8, .25), (-5.9, 75.4, 90, 4.6, .9, .3), (3.35, 76.4, 90, 5.4, 1.0, .4), (-4.3, 88.6, 90, 6., 1., .3), (5.4, 88.6, -90, 7., 1.1, .3), (-5.3, 104., 90, 6., .9, .28)): LV.drift(s, x, y, yaw, L, w, H)


# ------------------------------------------------------------------ the three long flights
RAMPS = [((0., 104., 172.), (0., 126., 182.)), ((0., 136., 182.), (0., 158., 192.)), ((0., 169., 192.), (0., 190., 202.))]
HALF = 2.85


@Z.mesh('UpperStairs', fallback=.05, seed=12, foot=ground)
def upper_stairs(s):
    """Three flights of 56 steps between parapets, two cobbled landings, the square at the top and the six steps to the lane (12)."""
    line = [(0, 101.55, 172.)] + [p for r in RAMPS for p in r] + [(0, 191.2, 202.)]; n = lambda i: 56 if i % 2 else 0
    def half(i, t):
        if i % 2: return HALF, HALF
        if i == 0: v = 2.53 + (HALF - 2.53) * t
        elif i == 6: v = HALF
        else: v = HALF + 1.55 * min(1., 4.5 * t, 4.5 * (1 - t))          # the landings widen between the houses
        return v, v
    E = s.way(line, half, n, lift=.045, look='Cobble', snow=(.95, .12), across=EAST_WEST, width=1.2, rough=.012, tread=('tread', 'dress_a', 'dress_b'), cell=.7); s.sf = 1.
    for key, g in (('L', -1), ('R', 1)):
        Q_ = edges(E, key); gaps = [door_y(m)[0] for m in ((8, 9, 10, 11, 12, 13) if g < 0 else (38, 39, 40, 41, 42, 43))]
        for i in (1, 3, 5):
            a, b = Q_[i][0], Q_[i][-1]; at = lambda y: a + (b - a) * (y - a[1]) / (b[1] - a[1]); cut = [a[1]]; rows = []
            for y in sorted(gaps):                                       # the parapet opens in front of the doors
                if a[1] + 1.6 < y < b[1] - 1.6: rows.append((cut[-1], y - .85)); cut.append(y + .85)
            rows.append((cut[-1], b[1]))
            for y0, y1 in rows:
                m = max(1, round((y1 - y0) / 5.4))
                for j in range(m): parapet(s, at(y0 + (y1 - y0) * j / m), at(y0 + (y1 - y0) * (j + 1) / m))
                for j in range(m + 1): v = at(y0 + (y1 - y0) * j / m); s.pier(*v, s.rng.uniform(-2, 2), .64, 1.24, -2., .2, .1, .95)
    # Forecourts: the higher house of every flight stands on a terrace of its own.
    for m in (9, 11, 13, 39, 41, 43):
        x, y, z, w, d = LOTS[m][:5]; e = 1 if x < 0 else -1; xf, xw, y0 = x + e * w / 2, -e * 4.35, y - d / 2 - .45; a, b = next(r for r in RAMPS if r[0][1] < y < r[1][1] + 6); y1 = min(a[1] + (z - .15 - a[2]) * (b[1] - a[1]) / (b[2] - a[2]), door_y(m)[0] - 1.1)
        bank(s, [(xf - e * .7, y0), (xw, y0), (xw, max(y1, y0 + 2.2))], z + .22, iron=.95)
    # The square: cobbles from the last tread to the six steps, between the approach walls.
    sq = [(1.6, 190., 202.), (2.1, 194., 202.), (4.2, 197.5, 202.), (3.68, 203.3, 202.)]; wide = [(4.4, 4.3), (4.7, 5.0), (3.4, 3.6), (2.45, 2.45)]
    s.way(sq, lambda i, t: tuple(p + (q - p) * t for p, q in zip(wide[i], wide[i + 1])), lambda i: 0, lift=.04, look='Cobble', snow=(.95, .08), across=EAST_WEST, rough=.014, cell=.7)
    F = s.way([(3.68, 203.3, 202.), (2.92, 205.6, 203.06)], lambda i, t: (2.45, 2.45), lambda i: 6, lift=.045, snow=(.95, .15), across=EAST_WEST, width=1.2, tread=('tread', 'dress_a', 'dress_b')); s.sf = 1.
    for key, g in (('L', -1), ('R', 1)):
        a, b = edges(F, key)[0][0], edges(F, key)[0][-1]; parapet(s, a, b, .9, .46, 1.6); s.pier(*(a - UP * .045), 0, .72, 1.42, -1.6, .24, .12, .98); s.pier(*(b - UP * .045), 0, .72, 1.42, -2.2, .24, .12, .98)
        c = np.array((5.46 + (2.45 if g > 0 else -2.66), 197.5, 202.)); foot = a - UP * .045; parapet(s, foot + (c - foot) * .5, foot, .88, .46, 1.2 if g < 0 else 3.4); parapet(s, c, foot + (c - foot) * .5, .84, .46, 1.2 if g < 0 else 3.); s.pier(*c, 0, .66, 1.3, -1.6 if g < 0 else -3., .22, .11, .98)
    for p, q in (((7.91, 197.5, 202.), (7.0, 193.6, 202.)), ((7.0, 193.6, 202.), (6.15, 190.7, 202.))): parapet(s, q, p, .84, .46, 2.8); s.pier(*q, 0, .64, 1.28, -2.8, .2, .1, .95)
    for m in FRONT:                                                      # snow along the house fronts, clear of the doors
        if m in (44, 57, 32): continue
        x, y, z, w, d = LOTS[m][:5]; e = 1 if x < road(y)[0] else -1; c = door_y(m)[0]; v = y - d / 2 + .4
        while v < y + d / 2 - 1.2:
            L = float(s.rng.uniform(1.4, 3.4)); q = v + L / 2; v += L * float(s.rng.uniform(.9, 1.3))
            if s.rng.uniform() < .75 and abs(q - c) > L / 2 + 1.1: LV.drift(s, x + e * (w / 2 + .05), q, 90 * e, L, float(s.rng.uniform(.6, 1.1)), float(s.rng.uniform(.14, .34)))
    for x, y, yaw, L, w, H in ((-2.9, 196.6, 90, 3.6, 1.2, .3), (.6, 200.6, 73, 4.4, 1.3, .34), (-3.0, 129.5, 90, 3., .7, .16), (3.9, 131.2, -90, 3.2, .7, .18), (-3.9, 164.8, 90, 3.4, .7, .16), (3.9, 161.2, -90, 2.8, .7, .16)): LV.drift(s, x, y, yaw, L, w, H, paved)


# ------------------------------------------------------------------ the lane along the cliff (12)
RIM = np.array([(5.32, 205.64), (4.44, 210.), (4.31, 214.), (4.3, 217.), (3.2, 220.), (3.89, 225.), (5.5, 232.), (9.5, 239.), (10.1, 245.), (6.85, 252.), (4.48, 259.), (5.37, 267.), (9.0, 277.)])      # its outer edge over the drop


@Z.mesh('CliffLane', fallback=.05, seed=205, foot=ground)
def cliff_lane(s):
    """The way out along the cliff: wet cobbles, an iron fence between stone piers over a buttressed wall, a kerb on the side of the houses."""
    L = [p for p in EXIT if p[1] > 205]; r = s.rng; left = lambda y: float(np.interp(y, [205.6, 208, 218, 222, 226, 234, 240, 250, 277], [2.45, 3.15, 2.75, 2.2, 2.1, 1.95, 2.05, 2.15, 2.9]))
    def half(i, t): p = L[i] + (L[i + 1] - L[i]) * t; return left(p[1]), float(np.interp(p[1], RIM[:, 1], RIM[:, 0])) - p[0] - .16
    E = s.way(L, half, lambda i: 0, lift=.045, look='Cobble', snow=(.8, .06), across=EAST_WEST, rough=.018, cell=.7); out = [p for i, q in enumerate(E['R']) for p in (q if i == len(E['R']) - 1 else q[:-1])]; s.sf = 1.
    spear_fence(s, [p + (.12, 0, -.02) for p in out[1:]], 3.4, .42, 1.3, .05); D = spans(out, 3.4)
    for a, b in zip(out, out[1:]):                                       # masonry under the edge
        s.panel(a - UP * .03 + (.3, 0, 0), b - UP * .03 + (.3, 0, 0), min(a[2], b[2]) - 8., 'Rubble', .9)
        if r.uniform() < .7:
            d = b - a; n = np.array([d[1], -d[0], 0]) / hypot(*d[:2]); s.stone((a + b) / 2 + (.3, 0, 0) + n * .02 - UP * r.uniform(.6, 3.6), (r.uniform(.4, .8), .24, r.uniform(.22, .36)), math.degrees(math.atan2(d[1], d[0])), look=STONES, rough=.05)
    for i, (p, q) in enumerate(zip(D, D[1:])):
        s.course(p - UP * 1.05 + (.3, 0, 0), q - UP * 1.05 + (.3, 0, 0), .5, .24, 'cornice', 1., snow=.7)
        if i % 2 == 0:
            d = q - p; n = np.array([d[1], -d[0], 0]) / hypot(*d[:2]); s.pier(*(p + (.3, 0, 0) + n * .32), math.degrees(math.atan2(d[1], d[0])), 1.05, -1.15, -7.6, .26, .07, .95, hull=False)
    for i, q in enumerate(E['L']):                                       # the inner side: a kerb wall where the houses stand lower, rough blocks against the rock
        for a, b in zip(q, q[1:]):
            g0, g1 = ground(a[0] - .5, a[1]), ground(b[0] - .5, b[1]); d = b - a; n = np.array([d[1], -d[0], 0]) / hypot(*d[:2])
            if 224.5 < a[1] < 235.5: parapet(s, a - n * .2, b - n * .2, .52, .4, 2.6, .9)
            elif a[1] > 206.4: s.panel(b, a, min(g0, g1, a[2], b[2]) - .7, 'Rubble', .9); s.course(a, b, .3, .3, STONES, .7, up=-.16, side=-.1, snow=.7, b=.03)
            if a[1] > 236. and g0 > a[2] + .3:
                for _ in range(3): h = r.uniform(.25, .7); s.stone(a + d * r.uniform(0, 1) - n * r.uniform(.25, .8) + UP * h * .3, (r.uniform(.5, 1.05), r.uniform(.4, .7), h), r.uniform(0, 180), r.uniform(-9, 9, 2), STONES, .1, .045)
    for x, y, yaw, l, w, h in ((-2.9, 209.6, 90, 3.2, .8, .2), (-2.6, 216.6, 88, 4., .9, .24), (4.75, 239.6, 72, 4., .9, .26), (5.15, 244.6, 98, 4.6, .9, .26), (1.75, 252.6, 116, 5., .9, .26), (-.45, 260.4, 88, 5., .9, .26), (1.45, 270.4, 68, 5., .9, .26)): LV.drift(s, x, y, yaw, l, w, h, paved)


# ------------------------------------------------------------------ what stands where
def place():
    for m in FRONT: x, y, z, w, d = LOTS[m][:5]; Z.put('House_%02d' % m, x, y, z, label='House_%02d_Shell' % m, group='UpperVillage/Houses', plan=[w, d])
    row = lambda i, tall: ('CDF' if tall else 'ABE')[i % 3]
    for i, m in enumerate((52, 53, 54)): x, y, z, w, d = LOTS[m][:5]; Z.put('Row_' + 'BEA'[i], x, y, z, 180, (w / LV.ROW_PLAN[0], d / LV.ROW_PLAN[1], 1), label='House_%02d_Shell' % m, group='UpperVillage/Houses', plan=list(LV.ROW_PLAN))
    for i, (label, a) in enumerate(sorted(KITS.items())):               # the back rows: the shared houses on their old plinths, which stand 1 m higher than the old kits
        (x, y, z), (sx, sy, _) = a['at'], a['scale']; Z.put('Row_' + row(i, a['scale'][2] > 1.45), x, y, z + 1., 0 if x < 0 else 180, (sx * 9 / LV.ROW_PLAN[0], sy * 11 / LV.ROW_PLAN[1], 1), label=label, group='UpperVillage/Houses')
    Z.put('TurnStairs', 0, 0, 0, label='LanternStairs'); Z.put('UpperStairs', 0, 0, 0, label='UpperStreet'); Z.put('CliffLane', 0, 0, 0, label='CliffLane')
    lamp = lambda i, x, y, z, yaw: Z.put('Lamp', x, y, z, yaw, label='UpperLamp_%02d' % i, group='UpperVillage/Lamps')
    for i, x, y, z, yaw in ((2, -4.1, 96.6, None, 90), (3, -3.75, 127.1, 182.04, 90), (4, 3.75, 158.9, 192.04, -90), (5, -.25, 206.9, 203.16, 60), (6, -1.95, 222.7, None, 90), (7, 3.9, 134.7, 182.04, -90), (8, -3.75, 168.0, 192.04, 90), (9, 5.2, 191.2, 202.04, 200)): lamp(i, x, y, z, yaw)
    P = lambda mesh, x, y, yaw=0., s=1., h=None, **k: Z.put(mesh, x, y, h, yaw, s, group='UpperVillage/Props', **k); r = np.random.default_rng(12)
    # The yards at the turning stairs (11): barrels and crates by the walls, a bench, wood for the winter.
    for x, y, s_ in ((4.05, 79.5, 1.), (4.85, 79.3, .95), (4.4, 78.55, .97), (-5.35, 77.9, 1.), (-4.9, 67.2, 1.), (4.75, 69.2, 1.)): P('Barrel', x, y, r.uniform(0, 360), s_)
    P('Crate', 4.55, 70.3, 8, 1.); P('Crate', 4.7, 71.25, -10, .85); P('Logs', -5.6, 73.2, 90); P('Bench', 4.85, 74.6, -90)
    # First landing: a wayside shrine across from an apothecary. Second: a well, wares under the awning of house 12. The square: a cart and a fire basket.
    P('Shrine', 4.55, 129.2, -90, 1., 182.0); P('ApothecarySign', -4.98 + .0, 133.1, 90, 1., 185.0); P('Bench', -4.35, 135.9, 90, 1., 182.03); P('Barrel', -4.5, 130.6, 0, 1., 182.0); P('Crate', 5.4, 132.6, 80, .95); P('Sack', 5.35, 133.5, 20, 1.); P('Barrel', 5.6, 141.2, 0, 1.)
    P('Fountain', 4.6, 162.2, -90, 1., 192.0); P('MarketGoods', -3.95, 163.4, 90, 1., 192.02); P('Crate', -4.1, 161.3, 14, .9, 192.0); P('Logs', 5.3, 167.2, 90, 1., 192.0); P('WeaponRack', 5.3, 171.9, -90, 1.)
    P('Cart', -2.1, 193.6, 205, 1., 202.02); P('Cresset', -2.35, 197.5, 30, 1., 202.02, fire='street fire'); P('Crate', -2.7, 199.5, 5, 1., 202.05); P('Barrel', -2.75, 200.6, 0, 1., 202.05); P('Sack', -2.6, 199.4, 40, .9, 202.8)
    P('Barrel', -2.85, 208.0, 0, 1.); P('Logs', -2.8, 213.2, 90, 1.); P('Crate', -2.75, 218.4, -8, 1.); P('Crate', -2.7, 219.4, 12, .85); P('Barrel', -1.75, 226.9, 60, 1.); P('Cauldron', -2.0, 236.6, 30, .8, sink=.1)
    P('Reliquary', 1.35, 246.2, 100, 1., sink=.2)
    # The strip of sky over the turning stairs (11) and the three long flights: between the tall fronts Lumen alone leaves the steps almost black.
    Z.portal('StairFoot', -.4, 63.5, 171.5, 0., 6., 4., 190., 22., -38.); Z.portal('StairTop', -.4, 78., 180., 0., 6., 6., 190., 26., -50.)
    for k, (y, z) in zip('ABC', ((104., 185.5), (136., 195.5), (169., 205.5))): Z.portal('Street' + k, 0., y, z, 0., 5., 6., 150., 26., -50.)


place()
if __name__ == '__main__': Z.main()
