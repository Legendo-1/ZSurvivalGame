"""Realism Step 4a: the Lower Village (views 07 to 10) from the Highland kit (Specs/STEP4_ARCHITECTURE.md).

  blender -b --factory-startup --python lower_village.py -- [part/of]      e.g. 0/4 builds every fourth mesh, for four runs side by side
  blender -b --factory-startup --python lower_village.py -- only House_03,Gallery

Reads Saved/HighCitadel/site.json (plots) and HighCitadel.r16 (the ground each house stands on). Writes SM_HA_*.fbx and one
<mesh>.json with its facts to Saved/HighCitadel/Arch, and step4_village.json beside this script: the placements, and the list of
actors that Step 4 owns. village.py and town.py leave those alone (the rebuild guard)."""
import json, math, sys, time, zlib
from math import cos, sin, pi, radians
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import numpy as np
import highland_kit as K
import highland_props as Q
OUT = HERE.parents[2] / 'Saved/HighCitadel'; ARCH = OUT / 'Arch'; ARCH.mkdir(exist_ok=True)
SITE = json.loads((OUT / 'site.json').read_text()); TOWN = SITE['village']; LOTS = {int(k): v for k, v in TOWN['lots'].items()}; PROF = np.array(TOWN['profile'], float)
HF = np.fromfile(OUT / 'HighCitadel.r16', '<u2').reshape(2017, 2017)
A = ('beam_a', 'beam_b'); D = ('dress_a', 'dress_b')


def ground(x, y):
    """Landscape height (m); the same mapping as town_props.py."""
    c = np.clip((x + 1000) * 2016 / 2000, 0, 2015.999); r = np.clip((1000 - y) * 2016 / 2000, 0, 2015.999); i, j = int(r), int(c); a, b = r - i, c - j
    v = (HF[i, j] * (1 - b) + HF[i, j + 1] * b) * (1 - a) + (HF[i + 1, j] * (1 - b) + HF[i + 1, j + 1] * b) * a
    return float(v) * 1100 / 65536


def road(y): return float(np.interp(y, PROF[:, 1], PROF[:, 0]))
def level(y): return float(np.interp(y, PROF[:, 1], PROF[:, 2]))
def heading(y): return math.degrees(math.atan2(road(y + .5) - road(y - .5), 1.))      # clockwise from north


# ------------------------------------------------------------------ the plots
# Front houses, each its own mesh. Painting 07: 1, 2 (left), 33, 34 (right). 08: 3, 4 (left), 35, 68 (right). 09: 5, 70, 69.
FRONT = {
    1: dict(storeys=(), hg=2.75, ridge='x', pitch=42, awning=(-2.6, 3.2), chimneys=((-.25, .3),), lit=.6, snow=.62),
    2: dict(storeys=(2.6,), ridge='x', pitch=43, brace='rake', dormers=((0, -2.2), (0, 1.6)), chimneys=((.35, .25),), lit=.5, snow=.6),
    3: dict(storeys=(2.9,), hg=3.3, ridge='y', pitch=50, brace='cross', oriels=((1, -1.4, 1.3), (0, 0., 1.35)), bays=((3.6, 1.5),), chimneys=((-.55, .1),), lit=.45, snow=.42),
    4: dict(storeys=(2.6, 2.3), hg=3.2, ridge='y', pitch=50, brace='curve', door=-4.15, forge=-1.9, pipe=-3.0, oriels=((1, -4.4, 1.1),), bays=((2.5, 1.65),), chimneys=((.55, .25),), lit=.5, snow=.45),
    5: dict(sign=-5.25, storeys=(2.8,), hg=3.1, ridge='y', pitch=49, brace='cross', bays=((2.9, 1.6),), dormers=((1, -2.6),), awning=(-2.9, 3.4), chimneys=((-.2, -.3),), lit=.5),
    6: dict(storeys=(2.7,), ridge='x', pitch=44, brace='curve', dormers=((0, 1.4),), balcony=(1, 0., 4.6), chimneys=((-.3, .3),), lit=.45),
    7: dict(storeys=(2.9,), ridge='y', pitch=47, bays=((-2.8, 1.6),), chimneys=((.3, -.3),), lit=.45),
    33: dict(storeys=(2.9,), hg=2.9, ridge='y', pitch=50, brace='rake', balcony=(0, -.4, 4.2), chimneys=((-.35, .35),), lit=.6, snow=.6),
    34: dict(storeys=(2.8,), hg=3.0, ridge='y', pitch=48, brace='cross', bays=((2.6, 1.55),), dormers=((3, -2.8),), chimneys=((.4, .2),), lit=.5),
    35: dict(storeys=(2.7, 2.2), hg=3.2, ridge='y', pitch=50, brace='rake', oriels=((3, 2.4, 1.25),), chimneys=((-.5, -.2),), lit=.4, snow=.42),
    36: dict(storeys=(2.7,), ridge='x', pitch=44, brace='cross', dormers=((0, -1.5),), chimneys=((.3, .3),), lit=.45),
    37: dict(storeys=(2.8,), ridge='y', pitch=48, brace='curve', bays=((2.4, 1.5),), chimneys=((-.3, .3),), lit=.45),
    68: dict(storeys=(2.7, 2.2), hg=3.2, ridge='y', pitch=50, brace='curve', balcony=(3, -2.9, 3.8), bays=((3.2, 1.5),), chimneys=((.3, .2),), lit=.45, snow=.45),
    69: dict(storeys=(2.0,), hg=2.6, ridge='y', pitch=48, jetty=.3, brace='rake', chimneys=((-.35, .3),), lit=.4, snow=.6),
    70: dict(storeys=(), hg=3.0, masonry=2.7, ridge='y', pitch=49, dormers=((1, 2.8), (1, -2.4)), awning=(-2.6, 3.4), chimneys=((.3, .3),), lit=.6),
}
# Second rows: six shared houses on a 10.4 x 11.8 m plan, stretched to the exact plot (at most 9 %).
ROW = {'A': dict(storeys=(2.7,), ridge='y', pitch=47, bays=((-2.6, 1.6),), dormers=((1, 2.6),), chimneys=((.3, .3),)),
       'B': dict(storeys=(2.7,), ridge='x', pitch=42, brace='cross', dormers=((0, -1.6), (0, 2.)), chimneys=((-.3, .25),)),
       'C': dict(storeys=(2.7, 2.3), ridge='y', pitch=48, brace='curve', bays=((2.6, 1.6),), chimneys=((-.35, -.3),)),
       'D': dict(storeys=(2.7, 2.2), ridge='x', pitch=42, infill='Planks', dormers=((0, 0.),), chimneys=((.35, .3),)),
       'E': dict(storeys=(2.6,), ridge='y', pitch=50, infill='Planks', brace='cross', bays=((0., 1.8),), chimneys=((.45, .2), (-.45, -.2))),
       'F': dict(storeys=(2.6, 2.3), ridge='y', pitch=47, brace='rake', oriels=((0, 0., 1.3),), dormers=((1, 0.),), chimneys=((.1, -.35),))}
ROW_PLAN = (10.4, 11.8)
SECOND = [15, 16, 17, 18, 25, 26, *range(45, 52), *range(58, 65), *range(71, 80)]


def side_of(n): x, y, *_ = LOTS[n]; return 1 if x < road(y) else -1


def limits(n):
    """How far a house may stand out over each side (south, east, north, west) before it comes within 16 cm of half its gap."""
    x, y, z, w, d = LOTS[n][:5]; r = [.95] * 4; near = set()
    for m, (a, b, _, e, f, *_r) in LOTS.items():
        if m == n: continue
        gx, gy = abs(a - x) - (w + e) / 2, abs(b - y) - (d + f) / 2
        if gx < .9 and gy < 2.6: k = 2 if b > y else 0; r[k] = min(r[k], (gy - .165) / 2); near.add(k)
        if gy < .9 and gx < 2.6: k = 1 if a > x else 3; r[k] = min(r[k], (gx - .165) / 2); near.add(k)
    return [max(.05, v) for v in r], near


def front(n):
    x, y, z, w, d = LOTS[n][:5]; lim, near = limits(n); o = dict(FRONT[n]); g = lambda a, b: ground(x + a, y + b) - z
    ora = o.get('oriels', ()); o['oriels'] = tuple(q for q in ora if q[0] not in near)
    s = K.house('SM_HA_House_%02d' % n, w, d, g, 100 + n, street=side_of(n), limits=lim, blind=tuple(near), **o); s.foot = g; return s


def row(k):
    g = lambda a, b: -.12; s = K.house('SM_HA_Row_' + k, *ROW_PLAN, g, 200 + ord(k), street=1, limits=(.8,) * 4, cheap=True, lantern=False, lit=.34, deep=5.4, **ROW[k]); s.foot = g; s.contact = False; return s      # one mesh on many plots: no ground of its own


# ------------------------------------------------------------------ the covered bridge
def gallery():
    """Two towers, a wide arch and an open timber gallery over the street at y 61 (paintings 08, 09 and 11)."""
    s = K.Part('SM_HA_Gallery', 61); g = lambda x, y: ground(x, y + 61) - 162; s.foot = g; H = 8.95; W = 3.2; Y = 4.3
    for sg in (-1, 1):                                                   # towers: x 3.2 to 10.2
        x0, x1 = sorted((sg * W, sg * 10.14)); low = min(g(x, y) for x in (sg * 3.4, sg * 7, sg * 10.) for y in (-4.4, 0, 4.4)) - .8; low = min(low, -.8)
        for k, (cx, L, dist) in enumerate((((x0 + x1) / 2, x1 - x0, Y), (0, 2 * Y, 0), (-(x0 + x1) / 2, x1 - x0, Y))):
            if k == 1: continue
            holes = [dict(x0=cx + a - .3, x1=cx + a + .3, z0=5.2, z1=6.75, rise=.3, depth=.3) for a in (0.,)]
            with s.at(0, 0, 0, 90 * k):
                with s.at(0, -dist):
                    s.wall(cx - L / 2, cx + L / 2, low, H, holes, 'Rubble'); [s.window(h, 1, .8 if k == 0 else .6, stone=True, transom=.5, lintel=False) for h in holes]; [s.ring(h, .2, -.04, .08, 7, jamb=False) for h in holes]; s.studs(cx - L / 2 + 1., cx + L / 2 - 1., .4, H - .8, holes, 16)
                    for a, b, z, t, lk in ((cx - L / 2, cx + L / 2, 3.15, .22, 'cornice'), (cx - L / 2, cx + L / 2, H - .5, .24, 'cornice')): s.box(a - .02, b + .02, -.12, .05, z, z + t, lk, axis=(1, 0, 0), skip='y+'); s.loaf(a, b, -.11, -.0, z + t + .002, .06, .7)
                    for e in (-1, 1):                                    # clasping buttresses with sloped set-offs
                        bx = cx + e * (L / 2 - .5); inner = (e > 0) == ((cx > 0) == (k != 0) if False else (cx < 0))
                        for z0, z1, o in ((low, 1.5, .62), (1.62, 3.1, .46), (3.4, H - .55, .3)):
                            n = max(1, round((z1 - z0) / .5))
                            for i in range(n): j = .02 * (i % 2); s.box(bx - .5 - j, bx + .5 + j - (0 if not inner else .0), -o, .05, z0 + (z1 - z0) * i / n + .004, z0 + (z1 - z0) * (i + 1) / n - .004, ('ashlar',) + D, axis=(1, 0, 0), skip='y+')
                            s.hull_box(bx - .5, bx + .5, -o, 0, z0, z1)
                        for z, o, q in ((1.5, .66, .46), (3.0, .5, .3)): s.solid([(bx + a * .54, y, zz) for a in (-1, 1) for y, zz in ((-o, z), (.02, z), (.02, z + .34), (-q, z + .3), (-o, z + .08))], [(4, 3, 2, 1, 0), (5, 6, 7, 8, 9), (0, 1, 6, 5), (1, 2, 7, 6), (2, 3, 8, 7), (3, 4, 9, 8), (4, 0, 5, 9)], 'coping', axis=(1, 0, 0)); s.snow((bx - .5, -o, z + .1), (bx + .5, -o, z + .1), (bx + .5, -q, z + .33), (bx - .5, -q, z + .33), .06, .8, .12)
        with s.at(sg * 10.14, 0, 0, 90 * sg): s.wall(-Y, Y, low, H, [], 'Rubble')
        with s.at(sg * W, 0, 0, -90 * sg): s.wall(-Y, Y, -.9, 4.25, [], 'Rubble')                                                          # inside the passage
        s.floor(x0, x1, -Y, Y, H, 'Planks'); s.hull_box(x0, x1, -Y, Y, low, H)
        # Timber room on top: 5.9 x 9.7 m, standing out over both fronts.
        with s.at(sg * 6.74, 0):
            a, b, z0, z1 = 2.95, 4.95, H + .12, H + 3.35; P = np.array([(-a, -b, z0), (-a, b, z0), (a, b, z0), (a, -b, z0)]); m, f = s.mapping(P, (0, 0, -1), (0, 1, 0), 'Planks'); s.face(P, (0, 0, -1), f(P), m, .3)
            for k in range(4):
                L, dist = (a, b) if k % 2 == 0 else (b, a); hs = [dict(x0=c - .5, x1=c + .5, z0=z0 + 1.0, z1=z0 + 2.4, depth=.13) for c in ((0.,) if k % 2 == 0 else (-2.4, 2.4) if (k == 1) == (sg > 0) else ())]
                with s.at(0, 0, 0, 90 * k):
                    with s.at(0, -dist):
                        s.wall(-L, L, z0, z1, hs, 'Plaster', tone=.44); s.framing(-L, L, z0, z1, hs, brace='curve' if k % 2 == 0 else 'rake', bay=1.3)
                        for h in hs: s.window(h, 2, .75 if k == 0 and sg > 0 else 0., arched=True, transom=0)
                        if k % 2 == 0:
                            for i in range(9): x = -L + .16 + (2 * L - .32) * i / 8; s.box(x - .08, x + .08, -.06, .75, z0 - .2, z0 - .004, A, axis=(0, 1, 0), skip='y+ z+')
                            for x in (-a + .3, 0, a - .3): s.bracket(x, .66, z0 - .2, .66, .95, .18)
                            h = dict(x0=-.42, x1=.42, z0=z1 + .75, z1=z1 + 1.75, depth=.13); s.gable_wall(a, z1, a * 1.28, 'Plaster', h, tone=.44); s.window(h, 2, 0., transom=.6); K._gable_frame(s, a, z1, a * 1.28, h)
            s.gable_roof(a, -b, b, z1, a * 1.28, .45, .5, .5, .55, sag=.04); s.hull_box(-a, a, -b, b, z0, z1); s.hull([(x, y, z) for x, z in ((-a - .4, z1), (a + .4, z1), (0, z1 + a * 1.28)) for y in (-b, b)])
    # The arch: both fronts, the barrel between them, double voussoirs.
    h = dict(x0=-W, x1=W, z0=-.6, z1=7.12, rise=2.9, depth=1.1, floor=False)
    for k in (0, 2):
        with s.at(0, 0, 0, 90 * k):
            with s.at(0, -Y):
                s.wall(-W, W, -.6, H, [h], 'Rubble', reveal='Vault'); s.ring(h, .52, -.16, .3, 23, block=.5); s.ring(dict(h, x0=-W - .52, x1=W + .52, z1=7.64, rise=3.42), .2, -.22, .05, 29, look=('dress_b',), key=1., jamb=False)
                for e in (-1, 1): s.box(*sorted((e * (W - .13), e * (W + .75))), -.3, .55, 4.0, 4.32, 'cornice', axis=(1, 0, 0))
                s.box(-W - .1, W + .1, -.16, .05, H - .5, H - .26, 'cornice', axis=(1, 0, 0), skip='y+')
    n = 20; t = [pi * i / n for i in range(n + 1)]
    for a, b in zip(t, t[1:]):
        for y0, y1 in ((-Y + 1.1, -1.05), (-1.05, 1.05), (1.05, Y - 1.1)):
            P = np.array([(W * cos(q), y, 4.22 + 2.9 * sin(q)) for q, y in ((a, y0), (a, y1), (b, y1), (b, y0))]); s.face(P, [(-cos(q), 0, -sin(q)) for q in (a, a, b, b)], [(y / 1.5, q * W / 1.5) for q, y in ((a, y0), (a, y1), (b, y1), (b, y0))], 'Vault', .45)
        c = [(r * cos(q), 4.22 + (r - .3) * sin(q)) for r, q in ((W, a), (W + .9, a), (W + .9, b), (W, b))]; s.hull([(x, y, z) for x, z in c for y in (-Y, Y)])
    s.box(-W, W, -Y, Y, 8.35, 8.8, 'dress_a', hull=True)
    # Painting 11: a timber frame inside the uphill mouth, on stone corbels.
    R, zs, up = 3.08, 3.25, 1.5; arc = [(R * cos(q), zs + up * sin(q)) for q in np.linspace(0, pi, 13)]
    for y in (3.05, 4.02): s.curve(arc, .3, y - .16, y + .16, skip=''); s.box(-R - .05, R + .05, y - .15, y + .15, zs + up + .12, zs + up + .42, 'beam_peg', axis=(1, 0, 0))
    for e in (-1, 1):
        s.block(*sorted((e * (W + .02), e * (W - .14))), 1.9, 4.28, -.6, 2.72, 'Rubble', hull=True); s.box(*sorted((e * (W + .05), e * (W - .32))), 2.7, 4.36, 2.72, 3.0, 'cornice', axis=(0, 1, 0))
        for y in (3.05, 4.02): s.box(*sorted((e * (R - .13), e * (W + .02))), y - .15, y + .15, 3.0, zs + 1.6, A, axis=(0, 0, 1))
    for i in range(17): x = -R + .1 + i * (2 * R - .2) / 16; s.box(x - .185, x + .185, 2.7, 4.3, zs + up + .42, zs + up + .5, A, axis=(0, 1, 0))
    for i in range(7): x = -2.7 + i * .9; s.box(x - .08, x + .08, 2.75, 4.25, zs + up + .5, zs + up + .68, A, axis=(0, 1, 0))
    # The gallery: rails and posts you can see through, a slate roof along the bridge.
    G, z0, z1 = 3.95, H, H + 2.75
    s.box(-G, G, -G - .1, G + .1, z0 - .16, z0 + .06, 'siding', axis=(1, 0, 0), hull=True)
    for sy in (-1, 1):
        y = sy * G
        for z, t, lk in ((z0 - .1, .3, 'barge'), (z0 + 1.02, .16, 'beam_peg'), (z1 - .22, .24, 'beam_peg')): s.box(-G, G, y - .13, y + .13, z, z + t, lk, axis=(1, 0, 0))
        for i in range(6):
            x = -G + .1 + (2 * G - .2) * i / 5; s.box(x - .11, x + .11, y - .11, y + .11, z0, z1, A, axis=(0, 0, 1))
            for e in (-1, 1):
                if abs(x + e * .55) < G: s.beam((x + e * .07, z1 - .85), (x + e * .62, z1 - .2), .12, y - .06, y + .06, skip='')
            if i < 5:
                w = (2 * G - .2) / 5
                for j in range(6): xx = x + .11 + (w - .22) * (j + .5) / 6; s.box(xx - (w - .22) / 12 + .006, xx + (w - .22) / 12 - .006, y - .035, y + .035, z0 + .18, z0 + 1.03, A, axis=(0, 0, 1))
                s.beam((x + .12, z0 + .24), (x + w - .12, z0 + .98), .1, y - .07 if sy < 0 else y + .035, y - .035 if sy < 0 else y + .07, 'frame', skip='')
        s.loaf(-G, G, y - .12, y + .12, z0 + 1.182, .06, .7); s.hull_box(-G, G, y - .1, y + .1, z0, z0 + 1.2)
    with s.at(0, 0, 0, 90): s.gable_roof(G + .05, -5.65, 5.65, z1, 2.9, .5, None, None, .6, sag=.06)      # its ends run on until they are under the roofs of the towers
    return s


# ------------------------------------------------------------------ the refuge
def refuge():
    """The vaulted hearth (view 10) and its street front (view 09). Same frame, floor, steps and openings as the first version: check.py walks them."""
    s = K.Part('SM_HA_Refuge', 10); gx, gy, gz, az = TOWN['gate']; ca, sa = cos(radians(az)), sin(radians(az)); g = lambda x, y: ground(gx + ca * x + sa * y, gy - sa * x + ca * y) - gz; s.foot = g
    # Street front: rough blocks, a moulded pointed arch, buttress piers, sloped cheek walls.
    h = dict(x0=-1.83, x1=1.83, z0=-.02, z1=5.12, rise=1.7, depth=.85, pointed=True, floor=False); T = 5.95
    for k in (0, 2):
        a, b = (-3.28, 4.62) if k == 0 else (-4.62, 3.28)
        with s.at(0, 0, 0, 90 * k):
            with s.at(0, -.425):
                s.wall(a, b, -1.85, T, [h if k == 0 else dict(h, depth=.01)], 'Rubble', reveal='Rubble'); s.ring(h, .3, -.12, .1, 15, block=.45); s.ring(dict(h, x0=-2.13, x1=2.13, z1=5.42, rise=2.), .14, -.19, .04, 21, look=('dress_b',), key=1., jamb=False)
                if k == 0: s.studs(a + .3, b - .3, -.2, T - .4, [dict(h, x0=-2.9, x1=2.9)], 16)
    for e, (a, b) in ((-1, (-3.28, -1.83)), (1, (1.83, 4.62))): s.hull_box(a, b, -.425, .425, -1.85, T)
    s.hull_box(-3.28, 4.62, -.425, .425, 5.0, T); n = 9
    for i in range(n):                                                   # a stepped parapet of loose blocks, higher over the arch
        x0, x1 = -3.3 + i * 7.94 / n, -3.3 + (i + 1) * 7.94 / n; m = (x0 + x1) / 2; t = .22 + .55 * max(0., 1 - abs(m) / 2.6) + s.rng.uniform(-.04, .06); s.box(x0 + .004, x1 - .004, -.47, .47, T, T + t, D, axis=(1, 0, 0), b=.035); s.loaf(x0 + .02, x1 - .02, -.45, .45, T + t + .002, .1, .85)
    for e in (-1, 1):
        for i in range(12): j = .03 * (i % 2); s.box(e * 2.3 - .45 - j, e * 2.3 + .45 + j, -.86, -.4, -1.3 + i * .56 + .004, -1.3 + (i + 1) * .56 - .004, ('ashlar',) + D, axis=(1, 0, 0), skip='y+', b=.032)
        s.box(e * 2.3 - .56, e * 2.3 + .56, -.98, .5, 5.42, 5.68, 'cornice', axis=(1, 0, 0)); s.box(e * 2.3 - .48, e * 2.3 + .48, -.9, .44, 5.68, 6.2, D, axis=(1, 0, 0), b=.035); s.loaf(e * 2.3 - .46, e * 2.3 + .46, -.88, .42, 6.202, .13, .9, ); s.hull_box(e * 2.3 - .45, e * 2.3 + .45, -.86, .4, -1.4, 6.2)
        x0, x1 = e * 2.34 - .2, e * 2.34 + .2; pr = [(-2.35, -1.75), (-.86, -1.75), (-.86, .72), (-1.05, .72), (-2.35, -.16)]; m = len(pr); F = [tuple(range(m)), tuple(range(m, 2 * m))] + [(i, i + m, (i + 1) % m + m, (i + 1) % m) for i in range(m)]
        F[1] = tuple(reversed(F[1])); s.solid([(x, y, z) for x in (x0, x1) for y, z in pr], F, 'Rubble', b=.03, hull=True); c = [(-2.45, -.2), (-1.05, .72), (-1.05, .86), (-2.45, -.05)]; s.solid([(x, y, z) for x in (x0 - .07, x1 + .07) for y, z in c], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], 'coping', axis=(0, 1, 0)); s.snow((x0 - .05, -2.43, -.04), (x1 + .05, -2.43, -.04), (x1 + .05, -1.07, .855), (x0 - .05, -1.07, .855), .1, .85, .12); s.box(x0 - .12, x1 + .12, -2.75, -2.33, -1.75, .05, D, axis=(0, 0, 1), b=.035, hull=True); s.box(x0 - .17, x1 + .17, -2.8, -2.28, .05, .17, 'coping'); s.loaf(x0 - .14, x1 + .14, -2.78, -2.3, .172, .1, .9)
    for j in range(4):                                                   # four steps up from the street
        y1, y0, z = -.417 - j * .406, -.823 - j * .406, -j * .2025; s.box(-2.08, 2.08, y0 - .03, y1 + .02, z - .2, z, 'tread', axis=(1, 0, 0), skip='y+'); s.box(-2.05, 2.05, y0 + .01, y1 + .02, -1.75, z - .19, 'dress_a', axis=(1, 0, 0), skip='y+ z- z+', b=0.); s.hull_box(-2.08, 2.08, y0, -.4, -1.75, z)
        for e in (-1, 1): s.loaf(*sorted((e * 2.05, e * 1.55)), y0, y1, z + .001, .05, .75)
    for e, yaw in ((1, -44), (-1, 180 - 39 + 180)):                      # iron leaves, open inwards
        with s.at(1.78 * e, -.3, 0, yaw if e > 0 else -39): Q.gate(s, 1.66, 3.3, side=-e)
    # Floors.
    s.floor(-3.385, 4.625, -.42, 10.11, 0., 'Cobble', cell=.8); s.hull_box(-3.385, 4.625, -.47, 10.11, -1.29, 0.); s.block(-5.03, -3.07, 5.72, 8.78, -1., -.015, 'Cobble', cell=.8)
    # Uphill side: a wide arch on the west, a low wall under it, two iron leaves on the landing.
    h = dict(x0=-3.86, x1=3.86, z0=-.02, z1=4.35, rise=2.05, depth=.7, floor=False)
    for k, (yaw, x) in enumerate(((-90, -3.5), (90, -2.8))):
        with s.at(x, 5.73, 0, yaw):
            s.wall(-4.2, 4.35, -1.3, T, [h if k == 0 else dict(h, depth=.01)], 'Rubble', reveal='Vault'); s.ring(h, .3, -.09, .08, 25, block=.5)
    for y0, y1 in ((1.38, 1.87), (9.59, 10.08)): s.hull_box(-3.55, -2.75, y0, y1, -1.3, T)
    s.hull_box(-3.5, -2.8, 1.4, 10.1, 4.35, T)
    for y0, y1 in ((1.87, 5.86), (8.77, 9.6)): s.block(-3.42, -2.86, y0, y1, -1.3, 2.25, 'Rubble'); n = max(1, round((y1 - y0) / .62)); [(s.box(-3.5, -2.78, y0 + (y1 - y0) * i / n + .004, y0 + (y1 - y0) * (i + 1) / n - .004, 2.25, 2.25 + (t := s.rng.uniform(.13, .22)), D, axis=(0, 1, 0), b=.03), s.loaf(-3.48, -2.8, y0 + (y1 - y0) * i / n, y0 + (y1 - y0) * (i + 1) / n, 2.252 + t, .09, .8)) for i in range(n)]
    for y in (5.87, 8.76): s.block(-3.6, -2.7, y - .18, y + .18, -1.3, 2.75, 'Rubble', top=False); s.quoins(-2.7, y - .18, 0, 2.75, 1, -1, out=.015, long=.3, short=.2); s.box(-3.68, -2.62, y - .25, y + .25, 2.75, 2.92, 'coping'); s.loaf(-3.66, -2.64, y - .23, y + .23, 2.922, .1, .9)
    with s.at(-2.72, 6.06, 0, 7): Q.gate(s, .98, 2.5, side=1)
    with s.at(-3.2, 8.56, 0, 10): Q.gate(s, .98, 2.5, side=-1)
    # Outer walls.
    s.block(-3.55, -2.73, -.16, 1.62, -1.31, T); s.block(4.11, 4.65, -.08, 9.84, -1.3, T, sides='EW'); s.block(-3.08, 4.65, 9.545, 10.175, -1.4, T, sides='SN')
    s.block(-3.6, 4.7, -.4, 10.2, T, T + .3, 'Rubble', sides='ENW'); s.loaf(-3.5, 4.6, .5, 10.1, T + .302, .2, .97)
    with s.at(-1.18, 9.545):                                             # the store door in the back wall
        d = dict(x0=-.8, x1=.8, z0=.0, z1=2.6, rise=.8, depth=.02); s.ring(d, .24, -.1, .0, 11); s.door(dict(d, depth=-.02))
    with s.at(4.11, 3.15, 0, -90): Q.wall_lantern(s, 0, 0, 2.55, kind='gate')      # lights the room from the street side
    # Ribbed vault: two crossing barrels on corner columns, brick webs, ribs on the groins and round the walls.
    cx, cy, a, c, z0, H = .69, 5.73, 3.42, 3.85, 2.62, 2.75; f = lambda t: np.sqrt(np.clip(1 - np.abs(t) ** 2.15, 0, 1)); nx, ny = 26, 34; X = np.linspace(-1, 1, nx + 1); Y0 = (.42 - cy) / c; YY = np.concatenate([np.linspace(Y0, -1, 6)[:-1], np.linspace(-1, 1, ny + 1)])
    zc = lambda u, v: z0 + H * max(float(f(u)), float(f(v)) if abs(v) <= 1 else 0.); P = lambda u, v: np.array((cx + u * a, cy + v * c, zc(u, v)))
    for u0, u1 in zip(X, X[1:]):
        for v0, v1 in zip(YY, YY[1:]):
            um, vm = (u0 + u1) / 2, (v0 + v1) / 2; along = f(um) >= (f(vm) if abs(vm) <= 1 else 0.); q = np.array([P(u0, v0), P(u1, v0), P(u1, v1), P(u0, v1)]); n = np.cross(q[1] - q[0], q[2] - q[0]) + np.cross(q[2] - q[0], q[3] - q[0]); n = -n / np.linalg.norm(n); arc = lambda t, r: (r * math.asin(max(-1, min(1, t))))
            s.face(q, n, [((p[1], arc(t, a)) if along else (p[0], arc(w, c))) / np.float64(1.5) for p, t, w in zip(q, (u0, u1, u1, u0), (v0, v0, v1, v1))], 'Vault', .5)
    def rib(path, w=.26, t=.24, lk=D):
        p = np.array(path); d = np.gradient(p, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; side = np.cross(d, (0, 0, 1.)); flat = np.array([d[:, 0].sum(), d[:, 1].sum(), 0]); flat = p[-1] - p[0]; flat[2] = 0; flat /= np.linalg.norm(flat); side = np.tile(np.cross(flat, (0, 0, 1.)), (len(p), 1)); nn = np.cross(side, d); nn *= np.sign((nn[len(p) // 2]) @ np.array((0, 0, -1.)))
        for i in range(len(p) - 1):
            q = [];
            for j in (i, i + 1): q += [p[j] - side[j] * w / 2 - nn[j] * .06, p[j] + side[j] * w / 2 - nn[j] * .06, p[j] + side[j] * w / 2 + nn[j] * t * .45, p[j] + side[j] * w * .2 + nn[j] * t, p[j] - side[j] * w * .2 + nn[j] * t, p[j] - side[j] * w / 2 + nn[j] * t * .45]
            s.solid(q, [(5, 4, 3, 2, 1, 0), (6, 7, 8, 9, 10, 11)] + [(k, (k + 1) % 6, (k + 1) % 6 + 6, k + 6) for k in range(6)], lk, axis=d[i], skip=(0, 1), b=.012, tone=.5 + .06 * (i % 2))
    t = np.sin(np.linspace(-pi / 2, pi / 2, 21)); rib([P(k, k) for k in t]); rib([P(k, -k) for k in t])
    for v in (-.985, .96): rib([(cx + k * a, cy + v * c, z0 + H * float(f(k))) for k in t], .32, .26)
    rib([(cx + .985 * a, cy + k * c, z0 + H * float(f(k))) for k in t], .28, .22)
    s.lathe([(0, .0), (.04, .16), (.12, .24), (.3, .26)], 'dress_b', 14, (cx, cy, z0 + H - .3))
    for x, y in ((-2.52, 2.2), (3.9, 2.2), (-2.42, 9.25), (3.9, 9.25)):  # round columns with a carved bell capital
        Q.column(s, x, y)
    s.inside = lambda x, y, z: -2.8 < x < 4.2 and .4 < y < 9.6 and z < 5.5
    return s


# ------------------------------------------------------------------ the gate room of view 07
HOIST = (1.679, -37.362, 145., -11.)                                     # place and yaw of the old actor PassageHoist


def hoist():
    """The inner end of the outer gate: piers, a round arch, the raised portcullis, winches with chains, two lanterns. The gatehouse
    itself (SM_RG_Gate) leaves a passage 7.56 m wide and 9.32 m high here; the way through stays 6 m wide."""
    s = K.Part('SM_HA_Hoist', 7); s.foot = lambda x, y: 0.; X, W, Y0, Y1, zs, rise, top = 3.75, 3.0, -.98, .87, 4.76, 2.3, 9.3
    h = dict(x0=-W, x1=W, z0=zs - .1, z1=zs + rise, rise=rise, depth=Y1 - Y0, floor=False)
    for k, (dist, d) in enumerate(((-Y0, h), (Y1, dict(h, depth=.01)))):
        with s.at(0, 0, 0, 180 * k):
            with s.at(0, -dist): s.wall(-X, X, zs - .1, top, [d], 'Rubble', reveal='Vault'); s.ring(h, .5, -.11, .2, 21, jamb=False); s.ring(dict(h, x0=-W - .5, x1=W + .5, z1=h['z1'] + .5, rise=rise + .5), .17, -.17, .05, 27, look=('dress_b',), key=1., jamb=False)
    for g in (-1, 1):
        x0, x1 = sorted((g * W, g * X)); s.block(x0, x1, Y0, Y1, -.5, zs - .02, 'Rubble', sides='SNW' if g > 0 else 'SNE', top=False)
        for y, e in ((Y0, -1), (Y1, 1)): s.quoins(g * W, y, .62, zs - .28, -g, e, H=.42, long=.62, short=.38, out=.035)
        for z0, z1, o in ((-.5, .5, .1), (.5, .62, .06)): s.box(*sorted((g * (W - o), g * X)), Y0 - o, Y1 + o, z0, z1, 'plinth' if z1 < .55 else 'sill', axis=(0, 1, 0), skip='z-')
        s.loaf(*sorted((g * (W - .05), g * X)), Y0 - .055, Y0 + .02, .622, .04, .6)
        s.box(*sorted((g * (W - .14), g * X)), Y0 - .14, Y1 + .14, zs - .28, zs - .03, 'cornice', axis=(0, 1, 0)); s.box(*sorted((g * (W - .09), g * X)), Y0 - .09, Y1 + .09, zs - .03, zs + .03, 'dress_a', axis=(0, 1, 0))
        with s.at(g * X, 0, 0, -90 * g):                                 # the passage wall: local x runs along it, out is -y
            a, b = sorted((-g * -5.75, -g * Y0)); s.wall(a, b, -.4, top, [], 'Rubble'); s.studs(a + .4, b - .3, .4, 6., [], 9); n = 4
            for i in range(n): p, q = a + (b - a) * i / n, a + (b - a) * (i + 1) / n; s.box(p + .004, q - .004, -.11, .05, -.4, .46 + .03 * (i % 2), 'plinth', axis=(1, 0, 0), skip='y+ z-')
            s.hull_box(a, b, 0, .3, -.4, 6.); Q.winch(s, -g * -2.42, 5.45, g=-g)
        with s.at(g * (W + .16), Y0): Q.wall_lantern(s, 0., -.035, 3.98, reach=.5, kind='vault', k=.95)
    s.hull_box(-X, X, Y0, Y1, zs + rise, top)
    for i in range(-6, 7):                                               # the portcullis hangs in its slot, two thirds raised
        x = i * .47; s.box(x - .055, x + .055, -.05, .05, 6.0, 8.4, 'frame', axis=(0, 0, 1), skip='z+'); s.box(x - .066, x + .066, -.062, .062, 5.98, 6.12, 'iron', b=.006); s.lathe([(0, .082), (.05, .082), (.34, 0)], 'iron', 4, (x, 0, 6.0), (0, 0, -1), sharp=.98)
    for z in (6.22, 6.86, 7.5): s.box(-3.05, 3.05, -.125, -.045, z, z + .13, 'frame', axis=(1, 0, 0)); [s.lathe([(0, .026), (.008, .024), (.018, 0)], 'rust', 8, (i * .47, -.125, z + .065), (0, -1, 0)) for i in range(-6, 7)]
    return s


# ------------------------------------------------------------------ street masonry
def door_y(n):
    """Where the door of front house n stands (walkthrough y)."""
    x, y, z, w, d = LOTS[n][:5]; e = side_of(n); v = FRONT[n].get('door'); return y + e * (K.door_at(d, lambda a: ground(x + e * (w / 2 + .6), y + e * a) - z) if v is None else v)


def drift(s, x, y, yaw, L, W, H, floor=ground):
    """Wind-packed snow against a foot: local x along it, out is -y. It follows the ground and dives under it at its rim."""
    nu, nv = max(8, round(L / .13)), max(7, round(W / .085)); u, v = np.meshgrid(np.linspace(-.5, .5, nu + 1), np.linspace(0, 1, nv + 1), indexing='ij'); c, n = cos(radians(yaw)), sin(radians(yaw)); X, Y = x + c * u * L + n * v * W, y + n * u * L - c * v * W
    e = np.clip(1 - np.abs(2 * u) ** 2.2, 0, 1) ** 1.25; f = K.fbm(X / .8, Y / .8, 77); h = H * (.5 + .5 * np.cos(pi * v)) ** 1.15 * e * (.45 + 1.1 * f) + .06 * (f - .3) * e * (1 - v) - .10 * v ** 3 - .10 * (1 - e) ** 2 - .008; P = np.stack([X, Y, np.vectorize(floor)(X, Y) + h], 2); G = np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)); G /= np.linalg.norm(G, axis=2)[..., None]; G *= np.sign(G[..., 2:])
    for i in range(nu):
        for j in range(nv):
            k = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            if max(h[q] for q in k) > -.075: s.face([P[q] for q in k], [G[q] for q in k], [(P[q][0] / 3, P[q][1] / 3) for q in k], 'Drift', .5)      # the landscape's own snow, at its own coordinates


# (street stones, walls and drifts)
def street():
    """Kerbs, parapets, retaining walls, a canvas stall and the snow banked against the houses, in world metres."""
    s = K.Part('SM_HA_Street', 57); s.foot = ground; R = s.rng
    for sd in (-1, 1):
        y = -36.
        while y < 56.2:
            L = float(R.uniform(.62, 1.15)); m = y + L / 2; y += L
            if sd > 0 and (30 < m < 38 or 40.1 < m < 43.05) or -29 < m < -19 or sd < 0 and 19.2 < m < 21.7: continue
            x = road(m) + sd * (3.13 + .53 * math.exp(-((m - 20) / 8) ** 2) + .62 * math.exp(-((m + 13) / 11) ** 2)); dz = level(m + L / 2) - level(m - L / 2)
            s.sf = float(np.clip((K.fbm(np.array([m / 2.6]), np.array([sd * 7.]), 31 + sd)[0] - .40) * 3.2, .05, .9))      # snow lies along whole runs of kerb
            with s.at(x, m, level(m), 90 - heading(m)):
                a, b, w = -L / 2 + .006, L / 2 - .006, .15; o = R.uniform(-.012, .012); q = [(xx, yy, zz + dz * xx / L) for zz in (-.3, .115 + o) for xx, yy in ((a, -w), (b, -w), (b, w), (a, w))]; s.solid(q, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], D, axis=(1, 0, 0), b=.028, skip=(0,), hull=True)
    s.sf = 1.
    def wall(p, q, top, t=.5, piers=2.7, low=None):
        """A retaining wall from p to q with a level top, stone piers and coping."""
        p, q = np.array(p, float), np.array(q, float); L = float(np.linalg.norm(q - p)); m = (p + q) / 2; yaw = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])); zs = [ground(*(p + (q - p) * k)) for k in np.linspace(0, 1, 7)]; lo = min(min(zs) - .6, top - 1.) if low is None else low
        with s.at(*m, 0, yaw):
            s.block(-L / 2, L / 2, -t / 2, t / 2, lo, top - .14, 'Rubble', top=False); n = max(1, round(L / .8))
            for i in range(n): s.box(-L / 2 + L * i / n + .004, -L / 2 + L * (i + 1) / n - .004, -t / 2 - .07, t / 2 + .07, top - .14, top + .02, 'coping', axis=(1, 0, 0), b=.03)
            s.loaf(-L / 2, L / 2, -t / 2 - .05, t / 2 + .05, top + .022, .11, .82); n = max(1, math.ceil(L / piers))
            for i in range(n + 1): x = -L / 2 + L * i / n; s.block(x - .33, x + .33, -.4, .4, lo, top + .16, 'ashlar', top=False); s.box(x - .41, x + .41, -.48, .48, top + .16, top + .32, 'coping', b=.035); s.loaf(x - .38, x + .38, -.45, .45, top + .322, .13, .92)
    P = [(road(y) - 3.56, y) for y in np.arange(-19.8, 1.2, 2.1)]
    for a, b in zip(P, P[1:]):                                           # the low wall round the cottage yard steps up with the street
        m = (a[1] + b[1]) / 2; wall(a, b, level(m) + .95, .46, 9., level(min(a[1], b[1])) - .7)
    for a, b, h in [((-16, -12.4), (.6, -12.4), 148.75), ((-18, -24.7), (-10.4, -24.7), 146.21), ((10.45, -22.42), (10.45, -16), 146.52), ((-26, -12.51), (-16.2, -12.51), 152.88), ((11.18, 44.45), (16.61, 44.45), 161.99), ((16.61, 44.45), (16.61, 40.9), 162.37), ((-10.5, 56.94), (-23.77, 56.94), 166.77), ((10.5, 56.94), (25, 56.94), 166.1)]: wall(a, b, h)
    wall((8.3, 33.0), (6.2, 28.45), 160.6, .5, 2.6)                      # painting 09: the wall that leads to the refuge
    with s.at(13.83, 44.2, 158.8):                                       # coal store in the retaining wall
        d = dict(x0=-.8, x1=.8, z0=-.05, z1=2.45, rise=.5, depth=.02); s.ring(d, .24, -.1, .02, 11); s.door(dict(d, depth=-.02)); Q.wall_lantern(s, 1.35, -.02, 2.25)
    with s.at(5.6, 18.4, level(18.4), -90): K._awning(s, 0, 4.2, lambda u, o: level(18.4 - u) - level(18.4), 1.35)      # painting 08: canvas over the stall on the right
    for n in FRONT:                                                      # snow along the house fronts, clear of doors and the forge
        x, y, z, w, d = LOTS[n][:5]; e = side_of(n); no = [(door_y(n), 1.15)] + ([(y + e * FRONT[n]['forge'], 1.5)] if 'forge' in FRONT[n] else []); v = y - d / 2 + .3
        while v < y + d / 2 - 1.:
            L = float(R.uniform(1.3, 3.4)); m = v + L / 2
            if R.uniform() < .78 and not any(abs(m - c) < L / 2 + r for c, r in no): drift(s, x + e * (w / 2 + .05), m, 90 * e, L, float(R.uniform(.55, 1.05)), float(R.uniform(.10, .30)))
            v += L * float(R.uniform(.85, 1.25))
    for sd in (-1, 1):                                                   # and swept against the kerbs, on the street side
        y = -34.
        while y < 55.:
            L = float(R.uniform(.9, 2.8)); m = y + L / 2; y += L + float(R.uniform(.6, 4.5)); k = 3.13 + .53 * math.exp(-((m - 20) / 8) ** 2) + .62 * math.exp(-((m + 13) / 11) ** 2) - .13
            if -30 < m < -18 or sd > 0 and 29.5 < m < 43.5 or sd < 0 and 18.5 < m < 22.5: continue
            drift(s, road(m) + sd * k, m, 90 - heading(m) + (180 if sd < 0 else 0), L, float(R.uniform(.3, .6)), float(R.uniform(.05, .11)))
    for x, y, yaw, L, W, H in ((-6.6, 56.62, 0, 3.4, 1.1, .34), (6.7, 56.62, 0, 3.2, 1., .3), (-3.12, 60.5, 90, 4.2, .5, .1), (3.12, 62.2, -90, 3.4, .45, .1), (-6.4, 65.4, 180, 3.2, 1., .3), (4.2, 38.4, -90, 2.4, .9, .24), (5.6, 34.2, -19, 1.8, .7, .2)): drift(s, x, y, yaw, L, W, H)
    return s


# ------------------------------------------------------------------ props and where they stand
DRY = dict(CrateIn=lambda s: Q.crate(s, snow=0.), BarrelIn=lambda s: Q.barrel(s, snow=False), SackIn=Q.sack, BedrollIn=Q.bedroll)      # for rooms: no snow on them
PROPS = dict(Flame=Q.flame, NoticeBoard=Q.notice_board, Lamp=Q.lamp, Cart=Q.cart, Brazier=Q.brazier, Crest=Q.crest, Anvil=Q.anvil, Barrel=Q.barrel, Crate=Q.crate, Sack=Q.sack, Logs=Q.logs, Bench=Q.bench, Bedroll=Q.bedroll, Lantern=Q.hand_lantern, **DRY)


def prop(name):
    s = K.Part('SM_HA_' + name, zlib.crc32(name.encode()) % 9999); PROPS[name](s); s.foot = None; s.contact = name not in ('Crest', 'Flame')
    if name in DRY: s.inside = lambda x, y, z: True
    if name == 'Flame': return s
    if not s.hulls: P = np.vstack([f[0] for f in s.faces]); lo, hi = P.min(0), P.max(0); s.hull_box(lo[0], hi[0], lo[1], hi[1], lo[2], hi[2])
    return s


def placements():
    """Every actor of Step 4a: label -> mesh, place (walkthrough metres), yaw (degrees, counter-clockwise), scale."""
    R = np.random.default_rng(4); a = {}
    def put(label, mesh, x, y, z, yaw=0., scale=(1, 1, 1), group='Houses'): a[label] = dict(mesh='SM_HA_' + mesh, at=[round(float(v), 4) for v in (x, y, z)], yaw=round(float(yaw), 2), scale=[round(float(v), 5) for v in (np.broadcast_to(scale, 3))], group=group)
    for n in FRONT: x, y, z, w, d = LOTS[n][:5]; put('House_%02d_Shell' % n, 'House_%02d' % n, x, y, z); a['House_%02d_Shell' % n]['plan'] = [w, d]
    for i, n in enumerate(SECOND):
        x, y, z, w, d, h = LOTS[n][:6]; k = ('CDF' if h > 7.3 else 'ABE')[i % 3]; put('House_%02d_Shell' % n, 'Row_' + k, x, y, z, 0 if side_of(n) > 0 else 180, (w / ROW_PLAN[0], d / ROW_PLAN[1], 1)); a['House_%02d_Shell' % n]['plan'] = list(ROW_PLAN)
    put('CoveredLane', 'Gallery', 0, 61, 162, group='Street'); gx, gy, gz, az = TOWN['gate']; put('Outpost', 'Refuge', gx, gy, gz, -az, group='Street'); put('VillageCurbs', 'Street', 0, 0, 0, group='Street'); put('PassageHoist', 'Hoist', *HOIST, group='Street')
    put('BridgeCrest', 'Crest', 0, 61 - 4.3 - .02, 162 + 8.02, 0, 1.0, 'Street')
    for e in (-1, 1): put('BridgeGargoyle_%d' % (e > 0), 'GargoyleA', e * 3.72, 61 - 4.3 - .3, 162 + 7.72, 0, (e, 1, 1), 'Street')      # spouts on the corner buttresses, under the timber rooms
    lamps = [(1.36, -21.32), (8.55, -20.4), (3.34, -9.85), (9.35, -10.75), (-1.82, 2.9), (5.85, 2.9), (-3.48, 27.9), (3.21, 27.9), (-3.56, 43.9), (3.58, 43.9), (-3.74, 66), (3.74, 66), (-3.3, 36.1)]
    for i, (x, y) in enumerate(lamps):
        if i in (10, 11): continue                                       # right outside the uphill mouth of the bridge: hidden from view 11, they turned its cool walls amber
        put('VillageLamp_%02d' % i, 'Lamp', x, y, max(level(y) + .08, ground(x, y) - .05), 90 - heading(y) + 90, group='Street')
    put('UpperLamp_00', 'Lamp', -4.66, 72.33, 163.42, 90, group='Street'); put('UpperLamp_01', 'Lamp', 4.14, 73.66, 161.21, 90, group='Street')      # beyond the bridge, clear of the balcony of house 6
    n = [0]
    def set_(mesh, x, y, yaw=0., s=1., z=None, dz=0.): n[0] += 1; put('Prop_%03d_%s' % (n[0], mesh), mesh, x, y, (max(ground(x, y), -1e9) if z is None else z) + dz, yaw, s, 'Props')
    r = lambda y, o: road(y) + o                                         # o metres east of the street's middle
    set_('Cart', -3.3, -27.0, 196.); set_('Cart', -.35, -25.0, 76., .96)     # painting 07: one in the yard, one by the street
    c, q = cos(radians(HOIST[3])), sin(radians(HOIST[3]))
    for mesh, x, y, yaw, s in (('Barrel', -3.3, 1.75, 30, 1.), ('Crate', 3.35, 1.6, 6, .95), ('Barrel', 3.5, 2.6, 80, .96)): set_(mesh, HOIST[0] + c * x - q * y, HOIST[1] + q * x + c * y, yaw + HOIST[3], s)
    for y, o, s in ((-27.9, 4.6, 1.), (19.0, -4.2, .97), (22.0, -4.0, 1.), (20.75, 4.75, 1.), (22.4, 4.85, .94), (29.1, -4.7, 1.), (36., -4.7, 1.), (45.2, 4.6, 1.), (45.9, -4.7, .95), (-21.41, 4.6, 1.)): set_('Barrel', r(y, o), y, R.uniform(0, 360), s)
    for y, o, s in ((-29.8, 5.0, 1.), (-31., 5.3, .85), (-24.6, -4.4, .95), (13.8, 4.65, .9), (14.7, 4.8, .8), (9.3, -4.55, 1.), (10.25, -4.7, .85), (15.95, -4.3, 1.), (16.78, -4.45, .92), (16.35, 4.85, .9), (27.3, 5.0, 1.), (28.2, 5.1, .85), (38.7, 4.75, 1.), (-16.2, -5.4, .95), (-17.1, -5.6, .85), (33.8, -4.75, .9)): set_('Crate', r(y, o), y, R.uniform(-14, 14) + 90 - heading(y), s)
    set_('Crate', r(9.35, -4.5), 9.4, 12, .8, dz=.76); set_('Crate', r(16.0, -4.35), 16.05, 80, .8, dz=.76); set_('Crate', r(27.3, 5.), 27.35, 20, .72, dz=.76)
    for y, o in ((-26.6, 4.4), (-26.15, 4.85), (-23.6, -4.6), (24.6, 4.9), (25.2, 5.1), (24.2, -4.45), (19.75, 5.2)): set_('Sack', r(y, o), y, R.uniform(0, 360), R.uniform(.9, 1.1))
    set_('Logs', r(-33., 4.9), -33., 90); set_('Logs', r(26.8, -4.75), 26.9, 88); set_('Logs', r(48.5, -4.7), 48.5, 90)
    set_('Cresset', r(21.5, 3.95), 21.5, 30, 1., z=max(level(21.5), ground(r(21.5, 3.95), 21.5)) + .02); a[list(a)[-1]]['fire'] = 'street fire'
    set_('Anvil', r(22.9, -3.5), 22.9, 62)
    # Set dressing made with Tripo (prep_tripo_props.py): signs over the two trades, a covered supply wagon in the yard, wares under
    # the awning of painting 08, weapons beside the forge, a notice board, a well by the way to the refuge.
    put('Sign_Tavern', 'TavernSign', 5.10, 16.95, 158.8, -90, 1., 'Props'); put('Sign_Smithy', 'SmithySign', -4.46, 21.95, 159.3, 90, 1., 'Props')
    set_('Wagon', -6.7, -30.3, 18.); set_('Crate', -3.95, -30.9, 24, .85); set_('Lantern', -3.95, -30.9, 10, 1., dz=.70); set_('Sack', -4.55, -31.6, 70, .95); set_('MarketGoods', 4.98, 18.3, -90, 1., z=max(level(18.3), ground(4.98, 18.3)) - .02); set_('WeaponRack', -4.42, 25.75, 90, 1.)
    set_('NoticeBoard', -4.75, 31.6, 90); set_('Fountain', 6.15, 43.35, -90)
    ca, sa = cos(radians(az)), sin(radians(az))
    def room(mesh, x, y, yaw=0., s=1., z=0.): set_(mesh + 'In' * (mesh + 'In' in DRY), gx + ca * x + sa * y, gy - sa * x + ca * y, yaw - az, s, z=gz + z)
    room('Brazier', -1.71, 3.67, 20, .92); a[list(a)[-1]]['shadows'] = True; room('Bench', -1.98, 5.0, 90, .92)
    room('Crate', .97, 1.98, 9, .92); room('Bedroll', .97, 1.98, 84, .95, .705)                                                                               # painting 10: a crate and bedroll in the left foreground
    room('Crate', -1.80, 1.45, -7, 1.1); room('Bedroll', -1.90, 1.34, 74, .95, .845); room('Lantern', -1.52, 1.66, 40, 1., .845); room('Crate', -2.72, 1.02, 8, .9)      # the stack by the column, with a second lantern
    room('Crate', 1.3, 6.1, -10, .95); room('Sack', 1.28, 6.12, 40, .85, .73); room('Barrel', 1.72, 5.35, 0, .95)                                              # and in the right one
    room('Barrel', -1.95, 8.35, 40, .95); room('Lantern', -1.95, 8.35, 15, 1., .875); room('Barrel', 1.25, 9.0, 0, 1.); room('Sack', 2.1, 8.95, 60, 1.); room('Crate', 2.75, 6.95, 12, .85); room('Crate', 2.55, .98, -8, .9); room('Barrel', 3.55, .95)
    return a


def owned(a):
    """Labels that belong to Step 4: the actors above, and the old ones they replace."""
    return sorted(a) + ['TP_Props', 'TP_Drifts', 'Brazier_0', 'Brazier_1'] + LIGHTS


# The point lights of the first version: arch.py puts one at every flame and lantern of its own meshes instead.
LIGHTS = ['VillageLamp_10', 'VillageLamp_11', 'Amber_10', 'Amber_11', 'Hearth', 'HearthThreshold', 'Embers', 'Smithy', 'Brazier', 'AlleyLantern', 'PortLeft', 'PortRight', 'PassageLight-1', 'PassageLight1',
          'UpperLight_00', 'UpperLight_01', 'UpperDoor_00', 'UpperDoor_01', 'UpperDoor_02']      # these shone right on the new fronts of houses 6, 36 and 37


JOBS = [('House_%02d' % n, lambda n=n: front(n)) for n in FRONT] + [('Row_' + k, lambda k=k: row(k)) for k in ROW] + [('Gallery', gallery), ('Refuge', refuge), ('Street', street), ('Hoist', hoist)] + [(k, lambda k=k: prop(k)) for k in PROPS]


# Soft daylight at the mouth of a passage (arch.py): place, compass direction, size of the opening, candela, reach.
PORTALS = dict(CoveredLane=dict(at=[0, 57.4, 165.2], az=0, pitch=4, size=[5.6, 4.2], cd=26, reach=11),
               CoveredLaneInside=dict(at=[0, 60, 165.4], az=0, pitch=2, size=[2.6, 2.4], cd=32, reach=13))     # for 11; more light at the mouth makes the vault glow in 08 and 09


def write_plan():
    """step4_village.json: placements, owned labels, and the lights inside each mesh (from the last build's .json files)."""
    a = placements(); lights = {f.stem: json.loads(f.read_text())['lights'] for f in sorted(ARCH.glob('SM_HA_*.json'))}
    (HERE / 'step4_village.json').write_text(json.dumps(dict(about='Written by lower_village.py. actors: what arch.py places; owned: labels village.py and town.py must leave alone; lights: places of the lanterns and forge fires inside a mesh, metres.', actors=a, owned=owned(a), portals=PORTALS, lights={k: v for k, v in lights.items() if v}), indent=1)); print('PLACED', len(a), 'lights in', sum(map(bool, lights.values())), 'meshes')


def main(args):
    if args and args[0] == 'plan': return write_plan()
    if args and args[0] == 'only': pick = args[1].split(','); jobs = [j for j in JOBS if j[0] in pick]
    else:
        i, n = map(int, (args[0] if args else '0/1').split('/')); jobs = JOBS[i::n]
        if i == 0:
            write_plan()
    for name, make in jobs:
        t = time.time(); s = make(); s.bake(s.foot, inside=getattr(s, 'inside', None)); bad, total, where = s.leaks() if name.startswith(('House', 'Row', 'Gallery')) else (0, 0, []); f = s.export(ARCH); f.update(leaks=bad, leak_rays=total, meta=getattr(s, 'meta', {}), seconds=round(time.time() - t, 1)); (ARCH / (s.name + '.json')).write_text(json.dumps(f)); print('BUILT', name, f['triangles'], 'tris', f['hulls'], 'hulls leaks %d/%d' % (bad, total), where[:2], f['size'], f['seconds'], 's', flush=True)


if __name__ == '__main__': main(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
