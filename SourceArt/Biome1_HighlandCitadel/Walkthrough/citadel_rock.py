"""Rock that Step 4c adds to SM_VX_CitadelRock: the snowy shoulder under the cathedral (paintings 16 and 17), the crag under the lower terrace,
the ledges under the overlook and the cloister. crag_rock.py joins these closed bodies to the old blocks before it takes the union.
Each body is a stepped slope round a level top; blocks of rock lie half sunk in its steep parts, as in the older crags. Metres of the walkthrough."""
import numpy as np

# name, outline of the level top (counter-clockwise), its height, how far down the slope is at a distance from that outline, foot, size of the blocks
BODIES = [
    ('shoulder', [(196., 640.), (196., 746.), (181., 746.), (173., 733.), (167., 717.), (162., 701.), (159.5, 687.), (160., 675.), (165.5, 667.), (176., 661.), (179.6, 650.), (181.2, 640.)], 340.55,
     [(0, 0), (2.5, .6), (5, 5.), (12, 14.), (22, 30.), (34, 49.), (44, 74.), (53, 108.), (61, 150.), (68, 205.)], 135., (3.2, 8.5), 330),
    ('terrace', [(199., 611.5), (203.5, 611.), (208.6, 615.2), (214.8, 621.), (215.4, 638.), (204., 638.), (197., 619.)], 327.4, [(0, 0), (1.2, .5), (3., 6.), (7., 17.), (11.5, 38.), (17., 72.), (24., 120.), (30., 190.)], 140., (2.4, 6.), 150),
    ('overlook', [(223., 662.6), (245.6, 662.6), (246.2, 672.), (223., 672.)], 325.6, [(0, 0), (1.4, .8), (3.4, 8.), (7., 22.), (11.5, 45.), (17., 80.), (24., 110.)], 232., (2.4, 6.), 110),
    ('ledge', [(240., 671.), (245.2, 671.), (246.9, 675.), (247.2, 688.), (248.8, 693.), (249., 731.), (240., 731.)], 340.2, [(0, 0), (.8, .5), (2.2, 7.), (5., 20.), (9., 42.), (14., 78.), (20., 112.)], 228., (2.2, 5.5), 150)]


def distance(poly, x, y):
    """Distance to the outline, negative inside."""
    P = np.asarray(poly, float); best = np.full(x.shape, 1e9); inside = np.zeros(x.shape, bool)
    for a, b in zip(P, np.roll(P, -1, 0)):
        d = b - a; t = np.clip(((x - a[0]) * d[0] + (y - a[1]) * d[1]) / (d @ d), 0, 1); best = np.minimum(best, np.hypot(x - a[0] - t * d[0], y - a[1] - t * d[1]))
        with np.errstate(divide='ignore', invalid='ignore'): inside ^= ((a[1] > y) != (b[1] > y)) & (x < (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) + a[0])
    return np.where(inside, -best, best)


def bodies(fbm, ground):
    """[(vertices, faces)]: closed bodies. fbm(P, octaves, seed) is the noise of crag_rock.py, ground(x, y) the height of the landscape: on the plateau the rock stays under it."""
    out = []; rng = np.random.default_rng(419)
    for name, poly, top, slope, foot, size, count in BODIES:
        D, Z = np.array(slope, float).T; P = np.asarray(poly, float); far = D[-1] + 3; g = 1.6; X = np.arange(P[:, 0].min() - far, P[:, 0].max() + far + g, g); Y = np.arange(P[:, 1].min() - far, P[:, 1].max() + far + g, g); x, y = np.meshgrid(X, Y, indexing='ij')
        flat = lambda s, k, seed: fbm(np.stack([x.ravel() / s, y.ravel() / s, np.full(x.size, seed * 1.7)], 1), k, seed).reshape(x.shape)
        def height(x_, y_, n1, n2):
            d = distance(poly, x_, y_); d = np.where(d > 0, np.maximum(d * (1 + .42 * n1) + np.clip(d / 6, 0, 1) * 4.2 * n2, 0), d); h = top - np.interp(d, D, Z)
            step = 4.6 + 1.6 * n1; q = np.floor(h / step) * step; t = (h - q) / step; return np.where(h < top - 2, h * .35 + .65 * (q + step * np.clip((t - .55) / .45, 0, 1) ** 1.5), h + np.clip(d + 3, 0, 1) * .25 * n2), d      # broken into ledges, on which the snow lies
        n1, n2 = flat(19., 2, 3), flat(6.5, 3, 9); h, d = height(x, y, n1, n2); land = ground(x.ravel(), y.ravel()).reshape(x.shape)
        if name == 'shoulder': h = h - np.interp(y, [636, 650, 662, 670], [1.7, 1.2, .7, 0.]) * np.clip(1 - d / 6, 0, 1)      # the court lies lower towards the bridge
        h = np.where(land > top - 4, np.minimum(h, land - .5), h); h = np.maximum(h, foot + 1.); nx, ny = x.shape; i = np.arange(nx * ny).reshape(nx, ny)
        V = np.concatenate([np.stack([x.ravel(), y.ravel(), h.ravel()], 1), np.stack([x.ravel(), y.ravel(), np.full(x.size, foot)], 1)]); a, b, c, e = i[:-1, :-1].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(), i[:-1, 1:].ravel(); m = nx * ny
        F = [np.stack([a, b, c], 1), np.stack([a, c, e], 1), np.stack([a + m, c + m, b + m], 1), np.stack([a + m, e + m, c + m], 1)]
        for r in (i[:, 0], i[-1, :], i[::-1, -1], i[0, ::-1]): p, q = r[:-1], r[1:]; F += [np.stack([p, p + m, q + m], 1), np.stack([p, q + m, q], 1)]      # the four sides
        out.append((V, np.concatenate(F)))
        gx, gy = np.gradient(h, g); steep = np.hypot(gx, gy); w = np.clip(steep - .5, 0, 2.2) * (h > foot + 6) * np.interp(top - h, [0, 25, 70, 140], [1.6, 1.2, .7, .25]) * (land < h - 1.5); k = rng.choice(w.size, count, p=(w / w.sum()).ravel())
        for j in k:                                                      # blocks: seven-sided, upright, a flat ledge on top
            cx, cy, cz = x.ravel()[j], y.ravel()[j], h.ravel()[j]; deep = np.clip((top - cz) / 110., 0, 1); s = rng.uniform(*size) * (.8 + .9 * deep) * (.55 if top - cz < 5 else 1.); tall = s * rng.uniform(1.0, 2.1); n = 7; t = np.sort(rng.uniform(0, 2 * np.pi, n) * .35 + np.arange(n) * 2 * np.pi / n * .92); r0 = rng.uniform(.8, 1.12, n) * s / 2
            up = min(tall * .42, max(.35, top + .35 - cz) if d.ravel()[j] < 4 else tall * .42); tilt = rng.normal(0, .07, 2); rings = []
            for v, f in ((0., 1.12), (.45, 1.05), (.86, .95), (1., .78)): q = r0 * f * rng.uniform(.95, 1.05, n); rings.append(np.stack([cx + q * np.cos(t), cy + q * np.sin(t) * rng.uniform(.8, 1.), cz + up - tall * (1 - v) + tilt[0] * q * np.cos(t) + tilt[1] * q * np.sin(t)], 1))
            B = np.concatenate(rings + [rings[0].mean(0, keepdims=True), rings[-1].mean(0, keepdims=True)]); f = []
            for a_ in range(3):
                for q in range(n): u = (q + 1) % n; f += [(a_ * n + q, a_ * n + u, (a_ + 1) * n + u), (a_ * n + q, (a_ + 1) * n + u, (a_ + 1) * n + q)]
            for q in range(n): u = (q + 1) % n; f += [(4 * n, u, q), (4 * n + 1, 3 * n + q, 3 * n + u)]
            out.append((B, np.array(f)))
    return out
