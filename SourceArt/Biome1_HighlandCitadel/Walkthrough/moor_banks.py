"""The moor path between views 01 and 02 (metres 50 to 215 of the route): natural banks in place of the sawn cut. The bake had cut the path
4 to 8 m deep into two hummocks with upright walls; across the 1 m grid of the landscape their edges turned into rows of teeth.
blender -b --factory-startup --python moor_banks.py -- <Saved/HighCitadel> [<folder with the weights before and after>]

Wears the ground back until nothing beside the path is steeper than a grown-over bank (30 to 36 degrees), as frost and rain would: the ground only
ever sinks, the path itself keeps its height to the millimetre, and 20 m away nothing changes. Reads Ground/land.r16 (the heights as they stand in
the map; the first run keeps a copy, Ground/patch/land_before.r16) and writes, for run.ps1 landscape with HC_LAND=patch:
  Ground/patch/heights.r16    the new heights of the window, uint16
  Ground/patch/<Layer>.raw    its layer weights, uint8 (only with the second folder: ground_layers.py run on the heights before and after)
  Ground/patch/patch.json     the window in vertices (x0, y0, x1, y1; y = Unreal's) and the landscape tiles it touches
Metres of the walkthrough (x east, y north)."""
import json, shutil, sys
from pathlib import Path
import numpy as np

args = sys.argv[sys.argv.index('--') + 1:]; root = Path(args[0]); G = root / 'Ground'; OUT = G / 'patch'; OUT.mkdir(exist_ok=True)
if not (OUT / 'land_before.r16').exists():                              # the ground and its layers before the change, so that this can run again after it
    shutil.copy(G / 'land.r16', OUT / 'land_before.r16'); shutil.copytree(G / 'weights', OUT / 'weights_before')
N, Q = 2017, 2000. / 2016.                                              # vertices per side, metres per quad
FROM, TO, REACH, BED = 46., 214., 21., 2.3                              # the stretch of the route (m), how far from the path anything may change, half the width of the path
BOX = (-296., -92., -874.2, -786.)                                      # x and y the window may cover: north of the tile border at y = -875, so that only three tiles change
LAYERS = ['Rock', 'Scree', 'Turf', 'Forest', 'Mud', 'Snow', 'Shingle', 'Cobble']
raw = np.fromfile(OUT / 'land_before.r16', '<u2').reshape(N, N); H = raw.astype(float) * 1100. / 65536
c0, c1 = int(np.ceil((BOX[0] + 1000) / Q)), int((BOX[1] + 1000) / Q); r0, r1 = int(np.ceil((1000 - BOX[3]) / Q)), int((1000 - BOX[2]) / Q)
X, Y = np.meshgrid(-1000 + np.arange(c0, c1 + 1) * Q, 1000 - np.arange(r0, r1 + 1) * Q); old = H[r0:r1 + 1, c0:c1 + 1]; ss = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))


def noise(s, seed):
    g = np.random.default_rng(seed).uniform(-1, 1, (128, 128)); u, v = (X + 1100) / s, (Y + 1100) / s; i, j = np.floor(u).astype(int), np.floor(v).astype(int); a, b = ss(0, 1, u - i), ss(0, 1, v - j)
    return (g[j & 127, i & 127] * (1 - a) + g[j & 127, i + 1 & 127] * a) * (1 - b) + (g[j + 1 & 127, i & 127] * (1 - a) + g[j + 1 & 127, i + 1 & 127] * a) * b


# distance from the path and metre along it
R = np.array([p[:3] for p in json.loads((root / 'site.json').read_text())['road']], float); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(R, axis=0), axis=1))])
dist, along, bed = np.full(X.shape, 1e9), np.zeros(X.shape), np.zeros(X.shape)
for a, b, m0, m1 in zip(R, R[1:], L, L[1:]):
    if m1 < FROM - 40 or m0 > TO + 40: continue
    d = (b - a)[:2]; t = np.clip(((X - a[0]) * d[0] + (Y - a[1]) * d[1]) / (d @ d), 0, 1); q = np.hypot(X - a[0] - t * d[0], Y - a[1] - t * d[1]); u = q < dist; dist = np.where(u, q, dist); along = np.where(u, m0 + t * (m1 - m0), along); bed = np.where(u, a[2] + t * (b[2] - a[2]), bed)
near = (1 - ss(REACH - 8, REACH, dist + 2.5 * noise(9., 5))) * ss(FROM, FROM + 10, along) * (1 - ss(TO - 12, TO, along))      # 1: may be worn back, 0: stays

# the steepest slope every point may have (rise over run); it grows without limit where nothing may change
steep = .63 + .09 * noise(13., 7) + .05 * noise(5., 8); limit = np.where(near > .001, steep / np.maximum(near, .001) ** 1.4, 1e6); path = (dist <= BED + .4) & (old - bed < .22); h = np.where((dist <= BED + .4) & ~path, bed + .2, old)      # feet of the old walls that stand on the path's edge go down to it
ring = [(a, b) for a in range(-2, 3) for b in range(-2, 3) if max(abs(a), abs(b)) in (1, 2) and np.gcd(a, b) == 1]
for _ in range(400):                                                    # lowest surface through the ground that is nowhere steeper than its limit
    P = np.pad(h, 2, mode='edge'); best = h
    for a, b in ring: best = np.minimum(best, P[2 + a:2 + a + h.shape[0], 2 + b:2 + b + h.shape[1]] + limit * Q * np.hypot(a, b))
    best = np.where(path, old, best); moved = np.abs(best - h).max(); h = best
    if moved < 1e-4: break


def blur(a, k):
    w = np.exp(-.5 * (np.arange(-4, 5) / k) ** 2); w /= w.sum()
    for ax in (0, 1): a = sum(w[i] * np.take(np.pad(a, [(4, 4) if q == ax else (0, 0) for q in (0, 1)], mode='edge'), range(i, i + a.shape[ax]), ax) for i in range(9))
    return a


# rounded crests and feet, small bumps, no more: the old ground shows through where it was not steep
worn = ss(.05, .9, blur(old - h, 1.6)) * near; edge = ss(BED + .2, BED + 2.6, dist); soft = blur(h, 1.5); new = h + (soft - h) * worn * edge + (.22 * noise(4.6, 11) + .10 * noise(2.1, 12)) * worn * edge
new = np.where(path, old, np.minimum(new, old + .12 * near)); code = np.where(np.abs(new - old) < .004, raw[r0:r1 + 1, c0:c1 + 1], np.rint(new * 65536 / 1100.)).astype('<u2'); new = np.where(code == raw[r0:r1 + 1, c0:c1 + 1], old, code * 1100. / 65536)
touched = code != raw[r0:r1 + 1, c0:c1 + 1]; rr, cc = np.nonzero(touched); a0, a1, b0, b1 = cc.min(), cc.max(), rr.min(), rr.max()        # the smallest window that holds every change
tiles = sorted({(x // 126, y // 126) for x, y in zip(cc + c0, rr + r0)} | {((x - 1) // 126, y // 126) for x, y in zip(cc + c0, rr + r0)} | {(x // 126, (y - 1) // 126) for x, y in zip(cc + c0, rr + r0)} | {((x - 1) // 126, (y - 1) // 126) for x, y in zip(cc + c0, rr + r0)})
code[b0:b1 + 1, a0:a1 + 1].tofile(OUT / 'heights.r16'); info = dict(x0=int(a0 + c0), y0=int(b0 + r0), x1=int(a1 + c0), y1=int(b1 + r0), tiles=[[int(a), int(b)] for a, b in tiles], changed=int(touched.sum()))
slope = lambda z: np.degrees(np.arctan(np.hypot(*np.gradient(z, Q)))); part = near > .5
print('BANKS rounds', _ + 1, 'vertices changed', info['changed'], 'window', [info[k] for k in ('x0', 'y0', 'x1', 'y1')], 'tiles', tiles, 'lowered at most %.1f m, raised at most %.2f m' % ((old - new).max(), (new - old).max()))
print('BANKS slope beside the path (degrees), 50 / 95 / 100 %%: before %s, after %s; steeper than 45: before %d, after %d' % (np.percentile(slope(old)[part], (50, 95, 100)).round(), np.percentile(slope(new)[part], (50, 95, 100)).round(), (slope(old)[part] > 45).sum(), (slope(new)[part] > 45).sum()))
assert np.abs((new - old)[path]).max() == 0 and (old - bed)[(dist < 1.5) & (near > 0)].max() < .22, 'the path itself has moved'; assert len(tiles) <= 4, tiles
full = raw.copy(); full[r0:r1 + 1, c0:c1 + 1] = code; full.tofile(OUT / 'land_after.r16')

# the ground layers of the window: what ground_layers.py says for the new heights, wherever it differs from what it says for the old ones
if len(args) > 1:
    box = np.s_[b0 + r0:b1 + r0 + 1, a0 + c0:a1 + c0 + 1]; grown = blur((np.abs(old - new) > .03).astype(float), 2.)[b0:b1 + 1, a0:a1 + 1] > .04; W = []; changed = {}
    for name in LAYERS:
        now, before, after = (np.fromfile(p, np.uint8).reshape(N, N)[box].astype(int) for p in (OUT / 'weights_before' / (name + '.raw'), Path(args[1]) / 'before' / (name + '.raw'), Path(args[1]) / 'after' / (name + '.raw')))
        assert np.abs(now - before).max() <= 1, (name, 'ground_layers.py no longer gives the weights of the map', np.abs(now - before).max()); W.append(np.where(grown, after, now))
    W = np.stack(W); assert (W.sum(0) == 255).all()
    for name, w in zip(LAYERS, W): w.astype(np.uint8).tofile(OUT / (name + '.raw')); changed[name] = int((w != np.fromfile(OUT / 'weights_before' / (name + '.raw'), np.uint8).reshape(N, N)[box]).sum())
    info['layers'] = [n for n in LAYERS if changed[n]]; print('BANKS layer weights changed', changed)
(OUT / 'patch.json').write_text(json.dumps(info, indent=1))
