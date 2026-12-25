"""Realism Step 4c: the conifer woods of the eastern valley below the overlook (view 19) and of the bare hill behind the lower village (00b).
python -I valley_woods.py <Saved/HighCitadel>     writes valley_woods.json beside this file; arch.py, stage woods, plants it.
Real Step 3 trees on the sites the paper forest SM_TH_Forest had (same rules: the valley floor and the slopes up to 300 m, none in the lake or on the
faces), thinner with the distance: a tree covers less than a pixel in width past 1.5 km, so there one large tree stands for two."""
import json, math, sys
from pathlib import Path
import numpy as np
root = Path(sys.argv[1]).resolve(); here = Path(__file__).resolve().parent; r = np.random.default_rng(1919); E = {}; exec(compile((here / 'east_valley.py').read_text(encoding='utf-8'), 'east_valley.py', 'exec'), E)
L = np.fromfile(root / 'Ground/land.r16', np.uint16).reshape(2017, 2017) * 1100. / 65536; far = np.load(root / 'Arch/ranges.npz'); peaks = np.load(root / 'Arch/SM_VX_EastPeaks.npz'); road = np.array([p[:2] for p in json.loads((root / 'site.json').read_text())['road']])


def grid(H, x, y, x0, y0, d, up=1):
    """Heights between the points of a grid; up -1: its rows run to the south."""
    c, q = (x - x0) / d, (y - y0) / d * up; i, j = np.clip(c.astype(int), 0, H.shape[1] - 2), np.clip(q.astype(int), 0, H.shape[0] - 2); f, g = c - i, q - j; return (H[j, i] * (1 - f) + H[j, i + 1] * f) * (1 - g) + (H[j + 1, i] * (1 - f) + H[j + 1, i + 1] * f) * g


def ground(x, y):
    h = np.where((np.abs(x) < 996) & (np.abs(y) < 996), grid(L, x, y, -1000., 1000., 2000 / 2016, -1), grid(far['h'], x, y, far['x0'], far['y0'], far['d'])); X0, Y0, D, H = (peaks[k] for k in ('x0', 'y0', 'd', 'h'))
    k = (x > X0) & (y > Y0) & (x < X0 + D * (H.shape[1] - 1)) & (y < Y0 + D * (H.shape[0] - 1)); return np.where(k, np.maximum(h, grid(H, x, y, X0, Y0, D)), h)


def noise(x, y, s, seed): g = np.random.default_rng(seed).uniform(-1, 1, (256, 256)); u, v = x / s + 60, y / s + 60; i, j = np.floor(u).astype(int), np.floor(v).astype(int); a, b = u - i, v - j; a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b); return (g[j & 255, i & 255] * (1 - a) + g[j & 255, i + 1 & 255] * a) * (1 - b) + (g[j + 1 & 255, i & 255] * (1 - a) + g[j + 1 & 255, i + 1 & 255] * a) * b


out = []; O, D, N = np.array(E['O']), np.array(E['D']), np.array(E['NRM']); ls, lt, la, lb, lz = E['LAKE']; eye = np.array((229., 654., 346.))
# the eastern valley
x, y = (v.ravel() for v in np.meshgrid(np.arange(262., 2500., 4.2), np.arange(330., 1600., 4.2))); x = x + r.uniform(-1.9, 1.9, len(x)); y = y + r.uniform(-1.9, 1.9, len(y)); s, t = (x - O[0]) * D[0] + (y - O[1]) * D[1], (x - O[0]) * N[0] + (y - O[1]) * N[1]; z = ground(x, y)
slope = np.hypot(ground(x + 3, y) - ground(x - 3, y), ground(x, y + 3) - ground(x, y - 3)) / 6; dist = np.hypot(x - eye[0], y - eye[1]); want = np.interp(dist, (60, 500, 900, 1500, 2400), (4.3, 5., 6.4, 9.5, 14.)); keep = r.uniform(size=len(x)) < (4.2 / want) ** 2
keep &= (s > 25) & (np.hypot((s - ls) / (la + 25), (t - lt) / (lb + 25)) > 1) & (z > lz + 1.5) & (z < 330) & (slope < 1.05) & (r.uniform(size=len(x)) > (z - 210) / 130) & (noise(x, y, 85., 5) + .35 * noise(x, y, 24., 6) > -.72)
a, p = math.radians(55), math.radians(-6); f = np.array((math.sin(a) * math.cos(p), math.cos(a) * math.cos(p), math.sin(p))); q = np.stack([x, y, z + 8], 1) - eye; q /= np.linalg.norm(q, axis=1)[:, None]; seen = q @ f > math.cos(math.radians(62))        # nothing behind the camera: the citadel's own slopes have the trees of Step 3
for i in np.nonzero(keep & seen)[0]: tall = r.uniform(13., 24.) * (1 - .25 * max(0., (z[i] - 180) / 150)) * (1 + .12 * (want[i] > 9)); out.append(['East', str(r.choice(('SM_HC_Spruce_Tall', 'SM_HC_Hemlock', 'SM_HC_Spruce_Full'), p=(.5, .32, .18))), x[i], y[i], z[i] - .25, r.uniform(0, 360), tall])
# the hill behind the houses on the right of the lower village: a wood that opens towards the top, clear of the houses and the route
x, y = (v.ravel() for v in np.meshgrid(np.arange(30., 92., 3.3), np.arange(148., 262., 3.3))); x = x + r.uniform(-1.4, 1.4, len(x)); y = y + r.uniform(-1.4, 1.4, len(y)); z = ground(x, y); slope = np.hypot(ground(x + 1, y) - ground(x - 1, y), ground(x, y + 1) - ground(x, y - 1)) / 2
c, d = road[:-1], road[1:] - road[:-1]; w = np.clip(((np.stack([x, y], 1)[:, None] - c) * d).sum(-1) / np.maximum((d * d).sum(-1), 1e-9), 0, 1); room = np.hypot(*np.moveaxis(c + w[..., None] * d - np.stack([x, y], 1)[:, None], -1, 0)).min(1)
stand = [q for f in (here.parent / 'Architecture').glob('step4_*.json') for q in json.loads(f.read_text(encoding='utf-8'))['actors'].values()]; free = np.ones(len(x), bool)
for q in stand: big = 'plan' in q; free &= np.hypot(x - q['at'][0], y - q['at'][1]) > (10.5 if big else 3.5)
keep = (z > 186) & (slope < 1.1) & (room > 13) & free & (noise(x, y, 17., 7) > -.25)
tall = r.uniform(5., 13., len(x))
for _, X_, Y_, Z_, *_ in json.loads((root / 'views.json').read_text())[7:13]:        # the citadel stays in sight from the street (07 to 11): no tree top above its crossing
    e, d = np.degrees(np.arctan2(x - X_, y - Y_)), np.hypot(x - X_, y - Y_); lo, hi = (math.degrees(math.atan2(v - X_, 690 - Y_)) for v in (165., 245.)); tall = np.where((e > lo - 2) & (e < hi + 2), np.minimum(tall, Z_ + d * (392. - Z_) / math.hypot(200 - X_, 670 - Y_) - z), tall)
for i in np.nonzero(keep & (tall > 2.6))[0]: out.append(['Hill', str(r.choice(('SM_HC_Spruce_Tall', 'SM_HC_Hemlock', 'SM_HC_Spruce_Full'), p=(.4, .25, .35))), x[i], y[i], z[i] - .2, r.uniform(0, 360), tall[i]])
# snowy boulders on its bare top
k = np.nonzero((z > 200) & (slope < .75) & (room > 13) & free & (x > 40) & (x < 68) & (y > 160) & (y < 250))[0]; k = r.permutation(k)
for i in k[:26]: out.append(['Hill', 'SM_HC_Boulder_Nordic', x[i], y[i], z[i] - .35, r.uniform(0, 360), r.uniform(.8, 2.6) ** 1.3])
(here / 'valley_woods.json').write_text('[\n' + ',\n'.join(json.dumps([v if isinstance(v, str) else round(float(v), 2) for v in q]) for q in out) + '\n]\n', encoding='utf-8'); print('WOODS', {k: sum(q[0] == k for q in out) for k in ('East', 'Hill')})
