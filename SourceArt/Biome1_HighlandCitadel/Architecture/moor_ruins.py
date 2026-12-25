"""Realism Step 4b: the three abbey ruins on the moor (paintings 02 and 03), built stone by stone, with crosses and graves.

  blender -b --factory-startup --python moor_ruins.py -- [part/of | only RuinArcade | plan]

Replaces SM_MR_Ruins (moor_meshes.py, moor.py). The wall stones lie in courses and are cut to the arches; the tops are broken on their joints.
Moss and lichen come from the material (slots MossStone and MossRubble): they grow where the baked vertex colour says the sky is open."""
import sys; sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0])
from zone import *
import highland_kit as K

Z = Zone('moor', 'MoorRuins', ['MR_Ruins']); MOSS = {'TrimStone': 'MossStone', 'Rubble': 'MossRubble'}
CREST = Place(-75., -638., ground(-75, -638), 25.)                       # painting 02: the double arch on the crest
NAVE = Place(-28., -625.2, ground(-28, -625.2), 90.)                     # painting 03, left: what is left of a nave arcade
PORCH = Place(-23., -601.7, ground(-23, -601.7), 90.)                    # painting 03, right: one tall arch with its wall


def broken(points, seed, rough=.3):
    """A ruined wall top through (x, height) points, with steps of a stone or two."""
    X, H = zip(*points); r = np.random.default_rng(seed); n = int((X[-1] - X[0]) / .42) + 2; J = r.uniform(-rough, rough * .8, n); return lambda x: float(np.interp(x, X, H)) + float(J[min(n - 1, max(0, int((x - X[0]) / .42)))])


def rubble(s, P, places, seed, big=1.):
    """Fallen stones, half sunk in the moor. places: (x, y, spread, how many) in the frame of the ruin."""
    r = np.random.default_rng(seed)
    for x, y, d, n in places:
        for _ in range(n):
            a, b = x + r.normal(0, d), y + r.normal(0, d * .8); u, v, _ = P.world(a, b)
            if road_dist(u, v) < 2.6: continue
            q = np.array([r.uniform(.34, .78), r.uniform(.28, .5), r.uniform(.2, .34)]) * big; h = P.ground(a, b); s.stone((a, b, h + q[2] * r.uniform(.02, .3)), q, r.uniform(0, 180), r.uniform(-16, 16, 2), ASH, .08, .032, tone=float(r.uniform(.35, .62)), hull=q[0] * q[2] > .17)


def drum(s, P, x, y, yaw, L=.7, r=.19):
    """A piece of a fallen shaft."""
    h = P.ground(x, y) + r * .55; c, d = cos(radians(yaw)), sin(radians(yaw)); s.lathe([(0, r * .96), (.02, r), (L - .02, r), (L, r * .95)], D, 14, (x - c * L / 2, y - d * L / 2, h), (c, d, .06), sharp=.9)


@Z.mesh('RuinCrest', fallback=.05, seed=101, foot=CREST.ground, slots=MOSS)
def crest(s):
    ops = [(-1.55, 1.08, 2.7, 1.75), (1.55, 1.08, 2.7, 1.75)]; g = lambda x: CREST.ground(x, 0.)
    top = broken([(-5.3, .5), (-4.2, 1.5), (-3.2, 3.3), (-2.7, 4.3), (-1.6, 4.7), (0., 4.35), (1.5, 4.95), (2.8, 4.4), (3.3, 2.9), (4.3, 1.6), (5.6, .6)], 11)
    s.coursed(-5.3, 5.6, -1.3, top, ops, .86, .33, ground=g); [s.gothic(o, -1.3, .86, .33) for o in ops]
    with s.at(-3.55, -.4, 0, -90): s.coursed(0., 1.15, -1.4, lambda x: 2.7 - 1.7 * x, (), .7, hull=.6)      # stump of a buttress
    rubble(s, CREST, [(-3.6, -1.6, .9, 7), (3.9, -1.3, .9, 7), (4.6, 1.2, .8, 4), (0., 1.5, 1.2, 4)], 12); drum(s, CREST, 2.6, -2.2, 24)


@Z.mesh('RuinNave', fallback=.05, seed=203, foot=NAVE.ground, slots=MOSS)
def nave(s):
    ops = [(-1.38, .97, 2.45, 1.62), (1.38, .97, 2.45, 1.62)]; g = lambda x: NAVE.ground(x, 0.)
    top = broken([(-6.4, .4), (-5.2, .95), (-4.2, 1.5), (-3.3, 2.5), (-2.75, 3.5), (-1.4, 4.45), (0., 3.75), (1.4, 4.6), (2.6, 3.9), (3.1, 2.9), (3.9, 1.7), (4.9, .8), (5.7, .3)], 21)
    s.coursed(-6.4, 5.7, -1.6, top, ops, .8, .32, ground=g); [s.gothic(o, -1.6, .8, .32) for o in ops]
    with s.at(-5.95, .4, 0, 100): s.coursed(0., 6.6, -3.2, broken([(0., 1.0), (1.8, 1.25), (3.6, .55), (5.2, -.35), (6.6, -1.2)], 22, .2), (), .72, ground=lambda x: NAVE.ground(-5.95 - .174 * x, .4 + .985 * x))      # the return wall, down the slope
    rubble(s, NAVE, [(4.4, -1.1, .8, 9), (3.4, 1.2, .9, 6), (-4.6, -1.2, 1., 7), (0., -1.7, 1.1, 4)], 23); drum(s, NAVE, 3.3, -1.7, 62); drum(s, NAVE, 4.3, -2.1, 128, .55)


@Z.mesh('RuinPorch', fallback=.05, seed=305, foot=PORCH.ground, slots=MOSS)
def porch(s):
    ops = [(0., .95, 2.72, 1.75)]; g = lambda x: PORCH.ground(x, 0.)
    top = broken([(-4.9, .35), (-3.9, .8), (-2.9, 1.35), (-2.1, 2.1), (-1.6, 3.4), (-1.2, 4.3), (0., 5.0), (1.1, 5.1), (2.2, 5.0), (3.2, 4.55), (4.2, 3.3), (5.2, 2.1), (7., 1.2), (9.2, .5)], 31, .24)
    s.coursed(-4.9, 9.2, -1.3, top, ops, .95, .38, ground=g); s.gothic(ops[0], -1.3, .95, .38, .17, True, n=13)
    with s.at(2.75, -.45, 0, -90): s.coursed(0., 1.05, -1.4, lambda x: 3.5 - 1.5 * x, (), .78, hull=.55)
    with s.at(6.4, .45, 0, 90): s.coursed(0., 3.4, -1.5, broken([(0., 1.6), (1.4, 1.1), (3.4, .4)], 32, .2), (), .75, ground=lambda x: PORCH.ground(6.4, .45 + x))
    rubble(s, PORCH, [(-3.2, -1.2, .8, 9), (-1.6, -1.9, .7, 4), (2.2, -2.2, .9, 6), (5.4, -1.4, 1.1, 7), (0., 1.6, 1., 4)], 33); drum(s, PORCH, -2.2, -2.1, 40, .8, .2); drum(s, PORCH, 1.7, -1.9, 100, .5, .2)


def place():
    for n, p in (('RuinCrest', CREST), ('RuinNave', NAVE), ('RuinPorch', PORCH)): Z.put(n, p.x, p.y, p.z, p.yaw, label='MR_' + n)
    stand = lambda m, x, y, yaw, k=1., pitch=0., roll=0., sink=.06, tag='': Z.put(m, x, y, min(ground(x + a, y + b) for a in (-.3, 0, .3) for b in (-.3, 0, .3)) - sink, yaw, k, 'MR_%s%s' % (m, tag), pitch=pitch, roll=roll)
    stand('CelticCross', -79.4, -632.4, 38, 1.08, 1.5, -2.5)                 # at the trail on the crest, against the sky in 02
    for m, x, y, yaw, k, p, r in (('GravestoneA', -25.0, -629.4, 82, 1., 3, -6), ('GravestoneC', -24.4, -627.1, 96, 1., -4, 3), ('GravestoneB', -25.6, -622.6, 88, 1.05, 5, -9), ('Tomb', -31.3, -626.2, 4, .95, 1, 2)): stand(m, x, y, yaw, k, p, r)
    x, y, _ = NAVE.world(-4.3, -2.2); stand('BrokenCross', x, y, 70, 1., 3, -4); x, y, _ = PORCH.world(4.2, -.92); stand('AbbeyRelief', x, y, 90, .9, 0, -11, .12)
    x, y, _ = PORCH.world(-3.2, -2.6); stand('GravestoneA', x, y, 74, .95, -5, -8, .1, '_2'); x, y, _ = CREST.world(4.4, -2.8); stand('GravestoneB', x, y, 12, 1., 6, 5, .1, '_2')


place()
if __name__ == '__main__': Z.main()
