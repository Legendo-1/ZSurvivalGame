"""The woven and drawn things of the throne hall in one texture: T_HC_Hall_Cloth_{D,N,M}.png (2048), all our own work.

    blender -b --factory-startup --python hall_cloth.py -- <Saved/HighCitadel> <CitadelCrest .glb>

Also hall_cloth.json, its mean colour for arch.py. Fields (u0, u1, v0, v1; v up), as Architecture/hub_hall.py uses them: rug 0 .5 0 .75, map 0 .5 .75 1, banner .5 .75 0 .625, draft .5 .75 .625 1, runner
.75 1 0 1. Rug and runner are designed knot by knot on a grid (4 pixels a knot). The map is drawn from the real heights of Biome 1 (HighCitadel.r16) with
the walking route in red. The crest on the banner is the citadel's carved crest (Tripo CitadelCrest), rendered from the front and turned into gold thread."""
import json, math, sys
from pathlib import Path
import numpy as np, bpy
HERE = Path(__file__).resolve().parent; a = sys.argv[sys.argv.index('--') + 1:]; SAVED, CREST = Path(a[0]).resolve(), Path(a[1]).resolve(); N = 2048
C = {k: np.array(v) / 255. for k, v in dict(red=(118, 30, 26), dark=(80, 19, 19), navy=(26, 30, 50), gold=(172, 132, 72), cream=(190, 172, 138), brown=(48, 32, 25), blue=(54, 74, 100), green=(60, 68, 46)).items()}
rng = np.random.default_rng(21); D = np.zeros((N, N, 3)); H = np.zeros((N, N)); R = np.full((N, N), .92); M = np.zeros((N, N))


def noise(h, w, cell, seed):
    """Smooth value noise, 0..1, on an h x w field."""
    g = np.random.default_rng(seed).uniform(size=(int(h / cell) + 3, int(w / cell) + 3)); y, x = np.arange(h) / cell, np.arange(w) / cell; i, j = y.astype(int), x.astype(int); f, e = y - i, x - j; f, e = (f * f * (3 - 2 * f))[:, None], (e * e * (3 - 2 * e))[None]
    return (g[i][:, j] * (1 - e) + g[i][:, j + 1] * e) * (1 - f) + (g[i + 1][:, j] * (1 - e) + g[i + 1][:, j + 1] * e) * f


def fbm(h, w, cell, seed): return sum(noise(h, w, cell / 2 ** k, seed + k) * .5 ** k for k in range(4)) / 1.875


def mix(img, col, m): img += (np.asarray(col) - img) * np.clip(m, 0, 1)[..., None]


def stroke(mask, pts, w, closed=False):
    """A line w pixels wide through the points (x, y) into a 0..1 mask."""
    p = np.asarray(pts, float); p = np.vstack([p, p[:1]]) if closed else p; h_, w_ = mask.shape
    for a_, b in zip(p, p[1:]):
        x0, y0 = np.floor(np.minimum(a_, b) - w - 1).astype(int).clip(0); x1, y1 = np.ceil(np.maximum(a_, b) + w + 2).astype(int); x1, y1 = min(x1, w_), min(y1, h_)
        if x1 <= x0 or y1 <= y0: continue
        Y, X = np.mgrid[y0:y1, x0:x1]; d = b - a_; t = np.clip(((X - a_[0]) * d[0] + (Y - a_[1]) * d[1]) / max(d @ d, 1e-9), 0, 1); q = np.hypot(X - a_[0] - d[0] * t, Y - a_[1] - d[1] * t); s = mask[y0:y1, x0:x1]; np.maximum(s, np.clip(w / 2 - q + .5, 0, 1), out=s)
    return mask


def circle(c, r, n=40, a0=0., a1=2 * math.pi): t = np.linspace(a0, a1, n + 1); return np.c_[c[0] + r * np.cos(t), c[1] + r * np.sin(t)]


# ---------------------------------------------------------------- knotted pieces
def weave(K, x0, y0, seed, wear=.5):
    """The knots K (rows, columns, 3) into the sheet at (x0, y0), 4 pixels each: a little shading per knot, bands of slightly different dye, worn places."""
    h, w = K.shape[:2]; r = np.random.default_rng(seed); band = 1 + .11 * np.interp(np.arange(h), np.arange(h // 24 + 2) * 24, r.uniform(-1, 1, h // 24 + 2))[:, None]; tone = r.normal(1, .07, (h, w)); K = K * (band * tone)[..., None]
    I = np.repeat(np.repeat(K, 4, 0), 4, 1); y, x = np.mgrid[0:h * 4, 0:w * 4]; bump = np.sin((x % 4 + .5) / 4 * math.pi) * np.sin((y % 4 + .5) / 4 * math.pi) ** .7; I *= (.72 + .4 * bump)[..., None]
    f = fbm(h * 4, w * 4, 150, seed + 7); g = np.clip((f - .60) / .14, 0, 1) * wear; mix(I, C['cream'] * .55 + C['brown'] * .3, g * .55); I *= (.86 + .28 * fbm(h * 4, w * 4, 420, seed + 3))[..., None]
    D[y0:y0 + h * 4, x0:x0 + w * 4] = I; H[y0:y0 + h * 4, x0:x0 + w * 4] = bump * .8 * (1 - .6 * g) + 2.2 * fbm(h * 4, w * 4, 60, seed + 5)


def steps(v, k=3): return np.floor(v / k) * k


def border(K, b, t):
    """Guard stripes and the main border of octagons, from the distance b to the edge and the place t along it."""
    def put(m, c): K[m] = C[c]
    put(b < 3, 'brown'); put((b >= 3) & (b < 10), 'navy'); put((b >= 3) & (b < 10) & (np.abs(t % 10 - 5) * 1.35 < b - 3), 'cream'); put((b >= 10) & (b < 12), 'gold')
    put((b >= 12) & (b < 38), 'navy'); u, v = (t + 14) % 28 - 14, b - 25; o = np.maximum(np.maximum(np.abs(u), np.abs(v)), (np.abs(u) + np.abs(v)) * .72); m = (b >= 12) & (b < 38)
    for r_, c in ((10.5, 'gold'), (9, 'red'), (6, 'cream'), (4.6, 'navy'), (2.2, 'gold')): put(m & (o < r_), c)
    e = np.abs(t % 28 - 14); q = e + np.abs(v); put(m & (q < 5), 'blue'); put(m & (q < 2.5), 'cream'); put((b >= 38) & (b < 40), 'gold'); put((b >= 40) & (b < 46), 'dark'); put((b >= 40) & (b < 46) & (np.abs(t % 8 - 4) + np.abs(b - 43) < 2.6), 'gold'); put((b >= 46) & (b < 48), 'navy')


def rug():
    h, w = 384, 256; j, i = np.mgrid[0:h, 0:w]; X, Y = np.abs(i - 127.5), np.abs(j - 191.5); K = np.zeros((h, w, 3)) + C['red']; bx, by = 128 - X, 192 - Y; b = np.minimum(bx, by); t = np.where(bx < by, Y, X)
    dx, dy = (X + 11) % 22 - 11, (Y + 11) % 22 - 11; q = np.abs(dx) + np.abs(dy); K[q < 5] = C['dark']; K[(q < 4) & ((np.abs(dx) < 1) | (np.abs(dy) < 1))] = C['gold']; K[q < 1.6] = C['cream']
    for cy, k in ((104., .62), (0., 1.)):
        L = (steps(X) + steps(np.abs(Y - cy)) * .74) / k; hook = (np.abs((X - np.abs(Y - cy)) % 12 - 6) < 3)
        for r_, c in ((76, 'navy'), (72, 'gold'), (69, 'navy'), (52, 'cream'), (49, 'dark'), (30, 'gold'), (27, 'blue'), (16, 'cream'), (12, 'red'), (5, 'gold')): K[L < r_] = C[c]
        m = (L < 66) & (L >= 54); K[m & hook] = C['red']; m = (L < 46) & (L >= 33); K[m & (np.abs(X % 10 - 5) + np.abs(np.abs(Y - cy) % 10 - 5) < 3.2)] = C['gold']
    border(K, b, t); weave(K, 0, 0, 5, .7)


def runner():
    h, w = 512, 128; j, i = np.mgrid[0:h, 0:w]; X, Y = np.abs(i - 63.5), np.abs(j - 255.5); K = np.zeros((h, w, 3)) + C['red']; bx, by = 64 - X, 256 - Y; b = np.minimum(bx, by); t = np.where(bx < by, Y, X); y = (Y + 32) % 64 - 32
    L = steps(X, 2) + steps(np.abs(y), 2) * 1.25
    for r_, c in ((38, 'dark'), (35, 'red'), (22, 'gold'), (20, 'dark'), (11, 'gold'), (8, 'red'), (3, 'cream')): K[L < r_] = C[c]
    put = lambda m, c: K.__setitem__(m, C[c]); put(b < 2, 'brown'); put((b >= 2) & (b < 5), 'gold'); put((b >= 5) & (b < 17), 'navy'); q = np.abs((t + 7) % 14 - 7) + np.abs(b - 11); put((b >= 5) & (b < 17) & (q < 5.5), 'gold'); put((b >= 5) & (b < 17) & (q < 3.2), 'dark'); put((b >= 17) & (b < 19), 'gold'); put((b >= 19) & (b < 21), 'dark'); weave(K, 1536, 0, 11, .45)


# ---------------------------------------------------------------- the banner
def crest(size):
    """The carved crest from the front: shading and mask, size x size."""
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    bpy.ops.import_scene.gltf(filepath=str(CREST)); obs = [o for o in bpy.context.scene.objects if o.type == 'MESH']; P = np.vstack([[tuple(o.matrix_world @ v.co) for v in o.data.vertices] for o in obs]); lo, hi = P.min(0), P.max(0); c = (lo + hi) / 2
    sc = bpy.context.scene; sc.render.engine = 'BLENDER_WORKBENCH'; sc.render.film_transparent = True; sc.render.resolution_x = sc.render.resolution_y = size; sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'SINGLE'; sc.display.shading.single_color = (.8, .8, .8); sc.display.shading.show_cavity = True; sc.display.shading.cavity_type = 'BOTH'; sc.view_settings.view_transform = 'Raw'
    cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = 'ORTHO'; cam.data.ortho_scale = max(hi[1] - lo[1], hi[2] - lo[2]) * 1.04; cam.location = (hi[0] + 3, c[1], c[2]); cam.rotation_euler = (math.pi / 2, 0, math.pi / 2)      # Tripo fronts look along +x
    f = SAVED / 'Arch' / 'crest_front.png'; sc.render.filepath = str(f); bpy.ops.render.render(write_still=True); im = bpy.data.images.load(str(f)); im.colorspace_settings.name = 'Non-Color'; q = np.empty(size * size * 4, 'f'); im.pixels.foreach_get(q); q = q.reshape(size, size, 4); f.unlink(); return q[..., :3].mean(2), q[..., 3]


def banner():
    w, h, x0, y0 = 512, 1280, 1024, 0; y, x = np.mgrid[0:h, 0:w]; I = np.zeros((h, w, 3)) + C['dark'] * 1.45; u, v = (x + 24) % 48 - 24, (y + 32) % 64 - 32; q = np.abs(u) / 24 + np.abs(v) / 32; mix(I, C['red'], ((q > .30) & (q < .42) | (q < .12)) * .30); e = np.minimum(np.minimum(x, w - 1 - x), np.minimum(y * .8, (h - 1 - y)))
    gold = ((e > 16) & (e < 22) | (e > 40) & (e < 46)).astype(float); zig = np.abs((np.where(np.minimum(x, w - 1 - x) < np.minimum(y * .8, h - 1 - y), y * .8, x)) % 24 - 12); gold = np.maximum(gold, ((e >= 22) & (e <= 40) & (np.abs(zig - (e - 22) * .67) < 2.2)) * 1.)
    s, m = crest(380); cy = 720; cut = np.s_[cy - 190:cy + 190, 66:446]; relief = np.zeros((h, w)); relief[cut] = np.where(m > .5, .35 + .9 * s, 0); g = np.zeros((h, w)); g[cut] = m
    for k in (-1, 0, 1):                                                 # three small leaves under the crest
        c = np.array((256 + k * 92, 400 - 34 * (k == 0))); d = np.zeros((h, w)); [stroke(d, circle(c + np.array((math.cos(t), math.sin(t))) * 17, 9), 9, True) for t in (math.pi / 2, math.pi * 7 / 6, -math.pi / 6)]; stroke(d, [c, c - (0, 40)], 7); gold = np.maximum(gold, d)
    thread = .8 + .3 * np.sin((x + y) * 1.4) * .6; mix(I, C['gold'] * .95, gold); I = np.where((g > .5)[..., None], C['gold'] * relief[..., None] * 1.15, I); I *= (np.where(np.maximum(g, gold) > .4, thread, .9 + .16 * ((x + y) % 3 == 0)))[..., None]; I *= (.74 + .5 * fbm(h, w, 260, 31))[..., None]; mix(I, C['brown'], np.clip((fbm(h, w, 120, 37) - .62) * 4, 0, .5) + np.clip(1 - y / 130., 0, 1) * .35)
    D[y0:y0 + h, x0:x0 + w] = I; k = np.maximum(g, gold); H[y0:y0 + h, x0:x0 + w] = .35 * ((x + y) % 3) + k * (2.2 + 1.4 * relief) + fbm(h, w, 40, 33) * 1.5; R[y0:y0 + h, x0:x0 + w] = .93 - .33 * k; M[y0:y0 + h, x0:x0 + w] = .45 * (k > .5)


# ---------------------------------------------------------------- paper
def paper(h, w, base, seed, folds=(2, 4)):
    """Old paper: stains, darker rims, creases. Returns colour and relief."""
    y, x = np.mgrid[0:h, 0:w]; I = np.zeros((h, w, 3)) + np.asarray(base); f = fbm(h, w, 170, seed); I *= (.80 + .36 * f)[..., None]; e = np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y)) + 14 * (fbm(h, w, 34, seed + 5) - .5); mix(I, np.asarray(base) * (.42, .34, .26), np.clip(1 - e / 34., 0, 1) * .75); mix(I, np.asarray(base) * (.62, .50, .38), np.clip((fbm(h, w, 90, seed + 9) - .60) * 5, 0, .6)); z = fbm(h, w, 26, seed + 2) * 1.2
    for n, c, s_ in ((folds[1], x, w), (folds[0], y, h)):
        for i in range(1, n): d = np.abs(c - s_ * i / n); z -= 3. * np.exp(-(d / 1.6) ** 2); I *= (1 - .22 * np.exp(-(d / 1.8) ** 2) + .06 * np.exp(-((d - 5) / 3.) ** 2))[..., None]
    return I, z


def chart():
    """Biome 1 from above, north to the right: x -400..600 m up the short side, y -1000..1000 m along the long one."""
    w, h, x0, y0 = 1024, 512, 0, 1536; r16 = np.fromfile(SAVED / 'HighCitadel.r16', '<u2').reshape(2017, 2017) * 1100. / 65536; X = np.linspace(-1000, 1000, w); Y = np.linspace(600, -400, h)      # px x -> north, px y (up) -> west, so that the map reads with north at the right
    c = (Y + 1000) * 2016 / 2000; r = (1000 - X) * 2016 / 2000; Z = r16[np.clip(r.round().astype(int), 0, 2016)][:, np.clip(c.round().astype(int), 0, 2016)].T
    for _ in range(3): Z = (Z + np.roll(Z, 1, 0) + np.roll(Z, -1, 0) + np.roll(Z, 1, 1) + np.roll(Z, -1, 1)) / 5
    I, z = paper(h, w, (.735, .640, .470), 51); ink = np.array((.19, .115, .065)); gy, gx = np.gradient(Z); s = np.hypot(gx, gy); shade = np.clip((gx * .6 - gy * .6) * .12, -.35, .35); I *= (1 - .55 * np.clip(shade, 0, 1) + .16 * np.clip(-shade, 0, 1))[..., None]; water = Z < 63.2
    for step, wd, al in ((20., .8, .42), (100., 1.7, .75)): d = np.abs(Z - np.round(Z / step) * step) / np.maximum(s, .05); mix(I, ink, np.clip(wd / 2 - d + .5, 0, 1) * al * ~water)
    mix(I, (.36, .42, .42), water * .55); yy, xx = np.mgrid[0:h, 0:w]; mix(I, ink, water * (np.abs(yy % 7 - 3) < .8) * .35); edge = water & ~(np.roll(water, 1, 0) & np.roll(water, -1, 0) & np.roll(water, 1, 1) & np.roll(water, -1, 1)); mix(I, ink, edge * .9)
    road = np.array(json.loads((SAVED / 'site.json').read_text())['road'], float)[:, :2]; P = np.c_[(road[:, 1] + 1000) / 2000 * w, (600 - road[:, 0]) / 1000 * h]; L = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; m = np.zeros((h, w))
    for a_ in np.arange(0, L[-1], 13.): stroke(m, [[np.interp(q, L, P[:, k]) for k in (0, 1)] for q in np.linspace(a_, min(a_ + 7.5, L[-1]), 4)], 2.6)
    mix(I, (.48, .06, .04), m * .95); m = np.zeros((h, w)); at = lambda x, y: np.array(((y + 1000) / 2000 * w, (600 - x) / 1000 * h))
    for (x, y), k in (((180, 690), 1.5), ((0, 40), .8), ((0, -80), .8), ((8, 400), .7)): c_ = at(x, y) + (0, 14); [stroke(m, c_ + np.array(q) * k, 1.8) for q in ([(-14, -8), (-14, 8), (14, 8), (14, -8), (-14, -8)], [(-14, 8), (-9, 17), (-4, 8)], [(4, 8), (9, 17), (14, 8)], [(-3, 8), (0, 26), (3, 8)], [(-3, -8), (-3, 0), (3, 0), (3, -8)])]
    c_ = np.array((900., 92.)); [stroke(m, circle(c_, r_), 1.4) for r_ in (44, 40, 15)]
    for k in range(16): t = math.pi / 8 * k; l = 58 if k % 4 == 0 else 40 if k % 2 == 0 else 26; o = np.array((math.cos(t), math.sin(t))); p = np.array((-o[1], o[0])); stroke(m, [c_ + p * 7, c_ + o * l, c_ - p * 7], 1.3)
    for g, wd in ((16, 2.4), (22, 1.)): stroke(m, [(g, g), (w - g, g), (w - g, h - g), (g, h - g)], wd, True)
    mix(I, ink, m * .85); D[y0:, x0:x0 + w] = I; H[y0:, x0:x0 + w] = z; R[y0:, x0:x0 + w] = .84


def draft():
    """A gunsmith's drawing in white lines on faded blue."""
    w, h, x0, y0 = 512, 768, 1024, 1280; I, z = paper(h, w, (.070, .300, .610), 71, (4, 2)); m = np.zeros((h, w)); f = np.zeros((h, w)); [stroke(f, [(x, 20), (x, h - 20)], 1.) for x in range(32, w, 32)]; [stroke(f, [(20, y), (w - 20, y)], 1.) for y in range(32, h, 32)]
    [stroke(m, [(g, g), (w - g, g), (w - g, h - g), (g, h - g)], wd, True) for g, wd in ((18, 2.), (25, 1.))]; y = 610
    stroke(m, [(485, y + 7), (200, y + 9), (196, y + 14), (170, y + 14), (120, y + 2), (62, y - 14), (40, y - 18), (36, y - 62), (52, y - 66), (112, y - 38), (150, y - 24), (184, y - 18), (300, y - 14), (420, y - 8), (424, y + 7)], 2.4); stroke(m, [(485, y + 7), (485, y - 1), (424, y - 1)], 2.2); stroke(m, circle((186, y - 26), 17, 20, math.pi, 2 * math.pi), 2.); stroke(m, [(186, y - 18), (181, y - 34)], 2.)
    stroke(m, [(196, y + 14), (188, y + 34), (176, y + 38), (172, y + 28), (180, y + 14)], 2.); stroke(m, [(212, y + 10), (222, y + 30), (228, y + 10)], 2.); [stroke(m, [(x, y + 60), (x, y + 74)], 1.3) for x in (36, 200, 485)]; stroke(m, [(36, y + 67), (485, y + 67)], 1.2)
    for c, r_, n in (((160, 330), 88, 18), ((340, 260), 52, 12)):        # wheels of the lock
        t = np.linspace(0, 2 * math.pi, n * 4 + 1); rr = r_ + np.tile((0, 9, 9, 0), n + 1)[:len(t)]; stroke(m, np.c_[c[0] + rr * np.cos(t), c[1] + rr * np.sin(t)], 2.); [stroke(m, circle(c, q), 1.6) for q in (r_ * .72, r_ * .24, r_ * .12)]; [stroke(m, [np.array(c) + r_ * .24 * np.array((math.cos(v), math.sin(v))), np.array(c) + r_ * .72 * np.array((math.cos(v), math.sin(v)))], 1.6) for v in np.arange(6) * math.pi / 3]; stroke(m, [(c[0] - r_ - 22, c[1]), (c[0] + r_ + 22, c[1])], 1.); stroke(m, [(c[0], c[1] - r_ - 22), (c[0], c[1] + r_ + 22)], 1.)
    [stroke(m, [(300, 120 - 14 * k), (300 + q, 120 - 14 * k)], 2.) for k, q in enumerate((160, 130, 150, 90))]; stroke(m, [(60, 60), (250, 60), (250, 150), (60, 150)], 1.8, True); [stroke(m, [(60 + 24 * k, 60), (60 + 24 * k + 12, 150)], 1.1) for k in range(1, 8)]
    fade = .55 + .6 * fbm(h, w, 60, 73); mix(I, (.62, .70, .76), f * .13); mix(I, (.74, .80, .84), m * fade * .8); D[y0:, x0:x0 + w] = I; H[y0:, x0:x0 + w] = z; R[y0:, x0:x0 + w] = .86


def save(name, rgb):
    im = bpy.data.images.new(name, N, N, alpha=False); im.colorspace_settings.name = 'Non-Color'; im.pixels.foreach_set(np.dstack([np.clip(rgb, 0, 1), np.ones((N, N))]).astype('f').ravel()); im.filepath_raw = str(HERE / (name + '.png')); im.file_format = 'PNG'; im.save()


rug(); runner(); banner(); chart(); draft()
gy, gx = np.gradient(H); n = np.dstack([-gx * .55, gy * .55, np.ones((N, N))]); n /= np.linalg.norm(n, axis=2)[..., None]                # DirectX green, like the other sheets
save('T_HC_Hall_Cloth_D', D); save('T_HC_Hall_Cloth_N', n * .5 + .5); save('T_HC_Hall_Cloth_M', np.dstack([np.ones((N, N)), R, M]))
lin = np.where(D <= .04045, D / 12.92, ((np.clip(D, 0, 1) + .055) / 1.055) ** 2.4); mean = [round(float(v), 4) for v in lin.reshape(-1, 3).mean(0)]; (HERE / 'hall_cloth.json').write_text(json.dumps(dict(mean=mean))); print('CLOTH mean', mean)
