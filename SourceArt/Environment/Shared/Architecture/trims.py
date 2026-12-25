"""The two Highland trim sheets (realism rule 13, Specs/STEP4_ARCHITECTURE.md), composed from CC0 Poly Haven surfaces.

  blender -b --factory-startup --python trims.py

Writes T_HC_Trim_Stone_{D,N,M}.png and T_HC_Trim_TimberIron_{D,N,M}.png (2048 px = 4 m, 512 px per metre) and trims.json:
the strips, which highland_kit.py maps its faces to, the mean brightness of every texture arch.py needs, and the slate joints.
D colour (sRGB), N DirectX normal, M ambient occlusion / roughness / metal. Strips tile along U; V runs down the sheet.
Everything shaped here (joints, mouldings, pegs, studs, straps) goes into one height field per strip, and normal and occlusion
come from that field, so they always agree."""
import json
from pathlib import Path
import numpy as np
import OpenImageIO as oiio

HERE = Path(__file__).resolve().parent
HAVEN = HERE / 'PolyHaven'
BIOME = HERE.parents[2] / 'Biome1_HighlandCitadel/Textures/PolyHaven'
N, METRES = 2048, 4.0
PX = N / METRES                                   # pixels per metre
rng = np.random.default_rng(41)


def lin(c): return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
def srgb(c): return np.where(c <= .0031308, c * 12.92, 1.055 * np.clip(c, 0, None) ** (1 / 2.4) - .055)
def lum(c): return c @ np.array([.3, .59, .11])
def step(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def read(path, chans):
    b = oiio.ImageBuf(str(path)); a = b.get_pixels(oiio.FLOAT)
    assert a.size, path
    return a[:, :, :chans] if chans > 1 else a[:, :, 0]


class Source:
    """A tiling surface, resampled so that one repeat is `tile` metres on the sheet, optionally turned a quarter (wood grain along U)."""
    def __init__(s, root, name, tile, turn=False, amp=.01):
        d = root / name; px = max(16, int(round(tile * PX)))
        px = min((N // k for k in range(1, 33)), key=lambda v: abs(v - px))         # a whole number of repeats across the sheet
        def fit(a):
            b = oiio.ImageBuf(np.ascontiguousarray(a.astype('f') if a.ndim == 3 else a[:, :, None].astype('f')))
            r = oiio.ImageBufAlgo.resize(b, roi=oiio.ROI(0, px, 0, px)).get_pixels(oiio.FLOAT)
            r = r if a.ndim == 3 else r.reshape(px, px)
            return np.rot90(r).copy() if turn else r
        s.c = fit(lin(read(next(d.glob('*_diff_*.jpg')), 3)))
        arm = read(next(d.glob('*_arm_*.jpg')), 3); s.a, s.r, s.m = (fit(arm[:, :, i]) for i in range(3))
        disp = list(d.glob('*_disp_*.png'))
        h = fit(read(disp[0], 1)) if disp else np.clip(lum(s.c), 0, None) ** .5         # the resize filter can undershoot
        s.h = (h - np.median(h)) / max(np.percentile(h, 98) - np.percentile(h, 2), 1e-6) * amp
        s.px = px; s.mean = float(lum(s.c).mean())
        s.c = s.c / s.mean                                                         # brightness 1 on average; the instance sets the albedo

    def cut(s, rows, seed=0):
        """rows x N pixels, starting at a random place."""
        g = np.random.default_rng(seed); y0, x0 = g.integers(0, s.px, 2)
        i = (np.arange(rows) + y0) % s.px; j = (np.arange(N) + x0) % s.px
        k = np.ix_(i, j)
        return s.c[k].copy(), s.h[k].copy(), s.r[k].copy(), s.m[k].copy()


def noise(rows, cell, seed, cols=N):
    """Smooth noise that tiles along U, -1..1; cell in metres."""
    g = np.random.default_rng(seed); nx = max(2, int(round(cols / PX / cell))); ny = int(rows / PX / cell) + 3
    v = g.uniform(-1, 1, (ny, nx)); x = np.arange(cols) / cols * nx; y = np.arange(rows) / PX / cell
    i = x.astype(int); j = y.astype(int); fx = x - i; fy = (y - j)[:, None]
    fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy); a = i % nx; b = (i + 1) % nx
    return (v[j][:, a] * (1 - fx) + v[j][:, b] * fx) * (1 - fy) + (v[j + 1][:, a] * (1 - fx) + v[j + 1][:, b] * fx) * fy


class Sheet:
    def __init__(s, name):
        s.name = name; s.c = np.ones((N, N, 3)); s.h = np.zeros((N, N)); s.r = np.full((N, N), .8); s.m = np.zeros((N, N)); s.y = 0; s.strips = {}

    def strip(s, name, metres, parts, metal=False):
        rows = int(round(metres * PX)); c, h, r, m = parts(rows)
        k = slice(s.y, s.y + rows)
        s.c[k], s.h[k], s.r[k], s.m[k] = c, h, r, (m if metal else 0.)
        s.strips[name] = [s.y / N, (s.y + rows) / N, metres]; s.y += rows

    def save(s):
        assert s.y == N, (s.name, s.y, N)
        # Normals strip by strip, so that a strip never leans on its neighbour.
        assert np.isfinite(s.h).all() and np.isfinite(s.c).all(), s.name
        nx = np.zeros((N, N)); ny = np.zeros((N, N)); ao = np.ones((N, N))
        for v0, v1, _ in s.strips.values():
            k = slice(int(round(v0 * N)), int(round(v1 * N))); h = s.h[k]
            nx[k] = -(np.roll(h, -1, 1) - np.roll(h, 1, 1)) * .5 * PX
            p = np.pad(h, ((1, 1), (0, 0)), 'edge'); ny[k] = -(p[2:] - p[:-2]) * .5 * PX
            for rad, w in ((3, 26.), (9, 14.), (24, 7.)):                          # occlusion: how far the surface lies under its surroundings
                q = np.pad(h, ((rad, rad), (0, 0)), 'edge'); q = np.cumsum(np.vstack([np.zeros((1, N)), q]), 0)
                b = (q[2 * rad + 1:] - q[:-2 * rad - 1]) / (2 * rad + 1)
                b = np.hstack([b[:, -rad - 1:], b, b[:, :rad]]); b = np.cumsum(b, 1); b = (b[:, 2 * rad + 1:] - b[:, :-2 * rad - 1]) / (2 * rad + 1)
                ao[k] *= 1 - np.clip((b[:h.shape[0], :N] - h) * w, 0, .55)
        l = np.sqrt(nx * nx + ny * ny + 1); nrm = np.stack([nx / l, ny / l, 1 / l], 2) * .5 + .5
        mean = float(lum(s.c).mean()); col = srgb(np.clip(s.c / mean * .22, 0, 1))
        for tag, a in (('D', col), ('N', nrm), ('M', np.stack([ao, np.clip(s.r, .05, 1), s.m], 2))):
            o = np.ascontiguousarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)); f = HERE / ('%s_%s.png' % (s.name, tag))
            q = oiio.ImageOutput.create(str(f)); assert q.open(str(f), oiio.ImageSpec(N, N, 3, oiio.UINT8)); assert q.write_image(o); q.close()
        print('TRIM', s.name, {k: [round(x, 3) for x in v] for k, v in s.strips.items()}, 'mean', round(float(lum(lin(col)).mean()), 4))
        return dict(strips=s.strips, mean=float(lum(lin(col)).mean()))


# ------------------------------------------------------------------ stone
rock = Source(HAVEN, 'plastered_stone_wall', 2., amp=.016)
grit = Source(BIOME, 'granite_tile', 1.33, amp=.002)


def dressed(seed, bold=1.):
    """Tooled basalt: the rough surface, slightly dished, with chisel marks and pale chips."""
    def f(rows):
        c, h, r, m = rock.cut(rows, seed); h = h * bold
        x = np.arange(N) / PX; y = np.arange(rows)[:, None] / PX
        tool = np.sin((x * 1. + y * .55 + .02 * noise(rows, .3, seed + 5)) * 2 * np.pi * 26 * 1.) * .0007 * step(-.2, .5, noise(rows, .35, seed + 6))
        chip = step(.55, .8, noise(rows, .05, seed + 7) * .6 + noise(rows, .14, seed + 8) * .6)
        h = h + tool - chip * .004
        c = c * (1 + .16 * noise(rows, .5, seed + 9))[:, :, None]; c = c * (1 + .22 * chip)[:, :, None]
        return c, h, np.clip(r * .95 + .05 * chip, .3, 1), m
    return f


def coursed(lengths, seed, joint=.012, soft=.022):
    """A course of blocks with recessed joints and rounded arrises, tiling along U."""
    def f(rows):
        c, h, r, m = dressed(seed)(rows)
        g = np.random.default_rng(seed); cuts = [0.]
        while cuts[-1] < METRES - lengths[0]: cuts.append(cuts[-1] + g.uniform(*lengths))
        cuts = np.array(cuts) * METRES / cuts[-1]; x = np.arange(N) / PX; y = np.arange(rows) / PX
        i = np.clip(np.searchsorted(cuts, x, 'right') - 1, 0, len(cuts) - 2)
        dx = np.minimum(x - cuts[i], cuts[i + 1] - x); dy = np.minimum(y, rows / PX - y)
        wob = .006 * noise(rows, .12, seed + 3)
        d = np.minimum(dx[None, :], dy[:, None]) + wob
        edge = step(joint * .5, joint * .5 + soft, d)
        out = g.uniform(-.008, .008, len(cuts) - 1)[i]; tone = g.uniform(.72, 1.25, len(cuts) - 1)[i]
        h = h + edge * .024 + out[None, :] * edge
        c = c * (tone[None, :] * (.38 + .62 * edge))[:, :, None]
        return c, h, np.clip(r + .1 * (1 - edge), 0, 1), m
    return f


def moulding(profile, seed):
    """A run-moulded band: profile = [(height share 0..1 from the top, depth in m)]."""
    def f(rows):
        c, h, r, m = dressed(seed, .45)(rows); y = np.linspace(0, 1, rows); p = np.array(profile)
        k = np.interp(y, p[:, 0], p[:, 1]); k = np.convolve(np.pad(k, 3, 'edge'), np.ones(7) / 7, 'valid')
        x = np.arange(N) / PX; joint = np.minimum(x % 1., 1. - x % 1.); g = step(.003, .012, joint)
        return c * (.5 + .5 * g)[None, :, None], h + k[:, None] - .012 * (1 - g)[None, :], r, m
    return f


def treads(seed):
    """Step noses: worn hollow in the middle of each 1.33 m stone."""
    def f(rows):
        c, h, r, m = coursed((1.2, 1.5), seed)(rows); x = (np.arange(N) / PX) % 1.33
        wear = np.exp(-((x - .67) / .32) ** 2)[None, :] * step(0, .15, np.arange(rows) / PX)[:, None]
        return c * (1 + .12 * wear)[:, :, None], h * (1 - .35 * wear) - .006 * wear, np.clip(r - .18 * wear, .2, 1), m
    return f


def quatrefoils(seed):
    """A Gothic band: pierced quatrefoils in square panels between two fillets."""
    def f(rows):
        c, h, r, m = dressed(seed, .4)(rows); H = rows / PX; y = np.arange(rows)[:, None] / PX; b = .055
        n = max(1, round(METRES / H)); w = METRES / n; x = (np.arange(N)[None, :] / PX) % w - w / 2; yy = y - H / 2; s = (H - 2 * b) / 2
        d = np.minimum.reduce([np.hypot(x - s * .44 * a, yy - s * .44 * e) for a, e in ((1, 0), (-1, 0), (0, 1), (0, -1))]) - s * .40
        ring = np.exp(-(d / .012) ** 2); hole = step(.004, -.012, d)
        frame = step(b, b - .01, np.minimum(y, H - y)) + step(w / 2 - .024, w / 2 - .014, np.abs(x))
        h = h + .022 * np.clip(frame, 0, 1) + .016 * ring - .034 * hole
        return c * (1 - .62 * hole)[:, :, None], h, r, m
    return f


stone = Sheet('T_HC_Trim_Stone')
stone.strip('ashlar', .5, coursed((.55, .95), 11))
stone.strip('dress_a', .5, dressed(21))
stone.strip('dress_b', .5, dressed(33, 1.25))
stone.strip('cornice', .25, moulding([(0, .03), (.12, .03), (.16, .022), (.34, .03), (.5, .016), (.62, .004), (.7, .004), (.74, .012), (.86, .012), (.9, 0), (1, 0)], 45))
stone.strip('sill', .25, moulding([(0, .0), (.1, .014), (.55, .014), (.62, .002), (.72, .002), (.78, .01), (1, .01)], 52))
stone.strip('tread', .4, treads(61))
stone.strip('plinth', .6, coursed((.7, 1.2), 72, .016, .034))
stone.strip('coping', .4, coursed((.8, 1.1), 83, .01, .03))
stone.strip('gothic', .6, quatrefoils(95))

# ------------------------------------------------------------------ timber and iron
oak = Source(HAVEN, 'rough_wood', 1.33, turn=True, amp=.011)
planks = Source(HAVEN, 'weathered_planks', 2., turn=False, amp=.004)
rust = Source(BIOME, 'rusty_metal_02', 1., amp=.0022)


def beam(seed, pegs=0, bold=1.):
    """Adzed oak, grain along U: shallow scallops, splits along the grain, and pegs where braces meet."""
    def f(rows):
        c, h, r, m = oak.cut(rows, seed); h = h * bold; x = np.arange(N)[None, :] / PX; y = np.arange(rows)[:, None] / PX
        adze = (np.abs(np.sin((x + .05 * noise(rows, .16, seed + 1)) * 2 * np.pi * 3.25)) - .6) * .0035 * step(-.3, .4, noise(rows, .5, seed + 2))
        fibre = noise(rows, .012, seed + 3, N) * .0
        g = np.random.default_rng(seed); split = np.zeros((rows, N))
        for _ in range(7):
            x0, y0, L = g.uniform(0, METRES), g.uniform(.12, .88) * rows / PX, g.uniform(.4, 1.3)
            dx = (x - x0 + METRES / 2) % METRES - METRES / 2; w = .0065 * np.clip(1 - (dx / L * 2) ** 2, 0, 1)
            split = np.maximum(split, step(w + .004, w * .2, np.abs(y - y0 - .012 * np.sin(dx * 5))) * (w > 0))
        h = h + adze + fibre - .005 * split; c = c * (1 - .55 * split)[:, :, None] * (1 + .2 * noise(rows, .7, seed + 4))[:, :, None]
        for k in range(pegs):
            px, py = (k + .5) * METRES / pegs, rows / PX * (.32 if k % 2 else .68); d = np.hypot((x - px), y - py)
            top = step(.017, .013, d); h = h + .007 * top - .004 * step(.024, .018, d) * (1 - top); c = c * (1 + .25 * top)[:, :, None]
        return c, h, np.clip(r * .95, .45, 1), m
    return f


def boards(width, seed, nails=(), src=None):
    """Upright planks: the grain runs along V, a gap between boards."""
    def f(rows):
        c, h, r, m = beam_v(rows, seed); x = np.arange(N) / PX; n = round(METRES / width); w = METRES / n; i = (x / w).astype(int) % n
        g = np.random.default_rng(seed); d = np.minimum(x % w, w - x % w); e = step(.003, .012, d)
        tone = g.uniform(.68, 1.22, n)[i]; out = g.uniform(-.004, .004, n)[i]
        h = h + .013 * e[None, :] + out[None, :]; c = c * (tone * (.22 + .78 * e))[None, :, None]
        y = np.arange(rows)[:, None] / PX
        for ny in nails:
            q = np.hypot(np.minimum(np.abs(x % w - w * .5), 9)[None, :], y - ny); t = step(.013, .009, q)
            h = h + .006 * t; c = c * (1 - .6 * t)[:, :, None]
        return c, h, r, m
    return f


def beam_v(rows, seed):
    g = np.random.default_rng(seed); y0, x0 = g.integers(0, oak.px, 2); i = (np.arange(rows) + y0) % oak.px; j = (np.arange(N) + x0) % oak.px
    pick = lambda a: np.rot90(a, -1)[np.ix_(i, j)].copy()
    return pick(oak.c), pick(oak.h) * .7, pick(oak.r), pick(oak.m)


def siding(width, seed):
    """Level boards that lap over each other: each is proud at its lower edge."""
    def f(rows):
        c, h, r, m = beam(seed)(rows); y = np.arange(rows) / PX; n = max(1, round(rows / PX / width)); w = rows / PX / n
        t = (y % w) / w; i = np.minimum((y / w).astype(int), n - 1); tone = np.random.default_rng(seed).uniform(.75, 1.2, n)[i]
        shade = step(.0, .1, t)
        return c * (tone * (.35 + .65 * shade))[:, None, None], h * .6 + (.018 * t)[:, None], r, m
    return f


def bargeboard(seed):
    """Carved verge: a running wave with a roll at both edges."""
    def f(rows):
        c, h, r, m = beam(seed, 0, .5)(rows); H = rows / PX; x = np.arange(N)[None, :] / PX; y = np.arange(rows)[:, None] / PX
        p = .5; a = y - H * .5 - H * .2 * np.sin(x / p * 2 * np.pi)
        leaf = np.hypot(((x + p * .25) % (p / 2)) - p * .25, y - H * .5 + H * .16 * np.sign(np.sin(x / p * 2 * np.pi))) - H * .12
        cut = step(.012, .002, np.abs(a) - .010) + step(.0, -.012, leaf); roll = step(.03, .02, np.minimum(y, H - y))
        h = h - .012 * np.clip(cut, 0, 1) + .009 * roll
        return c * (1 - .45 * np.clip(cut, 0, 1))[:, :, None], h, r, m
    return f


def iron(seed, studs=0., strap=False, rusty=0.):
    """Wrought iron: near black, hammered; rust in the hollows. Studs along the middle for door straps."""
    def f(rows):
        c, h, r, m = rust.cut(rows, seed); x = np.arange(N)[None, :] / PX; y = np.arange(rows)[:, None] / PX; H = rows / PX
        ham = noise(rows, .03, seed + 1) * .0016 + noise(rows, .011, seed + 2) * .0006
        rough = step(.45 - rusty, 1.1 - rusty, noise(rows, .16, seed + 3) * .5 + noise(rows, .04, seed + 4) * .4 + noise(rows, .013, seed + 5) * .4 + noise(rows, .006, seed + 6) * .2)
        base = np.array([.34, .345, .36]); col = base[None, None, :] * (1 - rough)[:, :, None] + c * np.array([.95, .62, .42]) * .75 * rough[:, :, None]
        h = h * .5 + ham; met = 1 - .85 * rough; ro = .42 + .4 * rough
        if strap: h = h + .006 * step(0, .012, np.minimum(y, H - y))
        if studs:
            d = np.hypot((x % studs) - studs / 2, y - H / 2); dome = np.clip(1 - (d / .024) ** 2, 0, 1) ** .5; h = h + .014 * dome
        return col, h, ro, met
    return f


def endgrain(seed):
    """Sawn beam ends: rings and drying cracks, one per .4 m."""
    def f(rows):
        c, h, r, m = beam(seed, 0, .3)(rows); H = rows / PX; n = round(METRES / H); w = METRES / n
        x = (np.arange(N)[None, :] / PX) % w - w / 2; y = np.arange(rows)[:, None] / PX - H / 2; d = np.hypot(x - .04, y + .03); a = np.arctan2(y + .03, x - .04)
        ring = np.sin((d + .006 * noise(rows, .07, seed + 1)) * 2 * np.pi * 60); crack = step(.10, .02, np.abs(((a / (2 * np.pi) * 7 + .13) % 1) - .5)) * step(.02, .08, d)
        return c * (.75 + .05 * ring - .3 * crack)[:, :, None], h * .4 + .0003 * ring - .004 * crack, np.clip(r + .05, 0, 1), m
    return f


timber = Sheet('T_HC_Trim_TimberIron')
timber.strip('beam_a', .35, beam(101))
timber.strip('beam_b', .35, beam(113, bold=1.3))
timber.strip('beam_peg', .35, beam(127, pegs=8))
timber.strip('door', .8, boards(.2, 131))
timber.strip('barge', .3, bargeboard(139))
timber.strip('frame', .2, beam(149, bold=.6))
timber.strip('siding', .6, siding(.2, 151))
timber.strip('strap', .15, iron(163, studs=.2, strap=True), metal=True)
timber.strip('iron', .3, iron(173), metal=True)
timber.strip('rust', .2, iron(181, rusty=.55), metal=True)
timber.strip('end', .4, endgrain(191))


def slate_joints(rows=27, top=.0665, row=.03459, most=.035):
    """The upright joints of roof_slates_03, row by row (0..1 along U): dark lines in its occlusion map. The kit cuts its slates there,
    so every slate of the picture becomes a slate with its own edge, lift and tone."""
    ao = read(next((BIOME / 'roof_slates_03').glob('*_arm_*.jpg')), 3)[:, :, 0]; H, W = ao.shape; out = []
    for r in range(rows):
        a = ao[int((top + (r + .3) * row) * H):int((top + (r + .82) * row) * H)].mean(0); wide = np.convolve(np.pad(a, 60, 'wrap'), np.ones(121) / 121, 'valid'); d = wide - np.convolve(np.pad(a, 1, 'wrap'), np.ones(3) / 3, 'valid'); d /= d.std(); pick = []
        for i in np.argsort(-d):
            if d[i] < 1.: break
            if all(min(abs(i - j), W - abs(i - j)) > most * W for j in pick): pick.append(int(i))
        out.append([round(i / W, 5) for i in sorted(pick)])
    return out


info = dict(pixels=N, metres=METRES, stone=stone.save(), timber=timber.save(), means={}, slates=slate_joints())
for root in (HAVEN, BIOME):
    for d in sorted(p for p in root.iterdir() if p.is_dir()):
        f = list(d.glob('*_diff_*.jpg'))
        if f: c = lin(read(f[0], 3)); info['means'][d.name] = [round(float(c[:, :, i].mean()), 4) for i in range(3)]
(HERE / 'trims.json').write_text(json.dumps(info, indent=1).replace('\n   ', ' '))
print('TRIMS OK', len(info['means']), 'slates per row', [len(r) for r in info['slates']])
