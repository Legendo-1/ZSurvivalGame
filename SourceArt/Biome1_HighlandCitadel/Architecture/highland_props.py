"""Street and shop props of the Highland villages, built with highland_kit.py (Specs/STEP4_ARCHITECTURE.md, slot list).

lamp, cart, brazier, crest and anvil are stand-ins: they hold the place, size and pivot of the five Tripo hero props and are
replaced one by one when prep_tripo_props.py has a cleaned model (arch.py takes that one first).
All stand on z = 0 with the pivot in the middle of the foot. smithy, column and winch are parts of buildings."""
from math import cos, sin, pi
import numpy as np
from highland_kit import bend
A = ('beam_a', 'beam_b')


def ringbar(s, c, r, t, h, n=16, look='iron', tilt=None, arc=(0, 2 * pi)):
    """A flat hoop: radius r, thickness t, height h."""
    for i in range(n):
        a, b = (arc[0] + (arc[1] - arc[0]) * j / n for j in (i, i + 1)); P = [(c[0] + q * cos(x), c[1] + q * sin(x), c[2] + z) for z in (0, h) for q, x in ((r, a), (r + t, a), (r + t, b), (r, b))]
        s.solid(P, [(0, 3, 2, 1), (4, 5, 6, 7), (1, 2, 6, 5), (3, 0, 4, 7)], look, b=0., axis=(-sin((a + b) / 2), cos((a + b) / 2), 0), tone=.5)


def lantern(s, x, y, z, k=1.):
    """A six-sided street lantern: glass panes between iron bars, a vented roof. z: underside of the glass cage."""
    r0, r1, h = .125 * k, .205 * k, .46 * k; T = [2 * pi * (i + .5) / 6 for i in range(7)]; p = lambda t, r, zz: np.array((x + r * cos(t), y + r * sin(t), z + zz))
    s.lathe([(-.09 * k, .03 * k), (-.05 * k, .07 * k), (-.02 * k, .1 * k), (0, r0 + .02 * k), (.025 * k, r0 + .02 * k)], 'iron', 12, (x, y, z)); s.lathe([(0, r1 + .02 * k), (.03 * k, r1 + .035 * k), (.05 * k, r1 + .02 * k)], 'iron', 6, (x, y, z + h))
    for a, b in zip(T, T[1:]):
        P = [p(a, r0, .02), p(b, r0, .02), p(b, r1, h), p(a, r1, h)]; m = (a + b) / 2; s.face(P, (cos(m), sin(m), -.15), [(0, 0), (1, 0), (1, 1), (0, 1)], 'Glow', .5, uv1=[(0, 0), (1, 0), (1, 1), (0, 1)], fixed=(1., s.rng.uniform(), 0., 1.))
        s.tube(p(a, r0, .0), p(a, r1, h + .01), .011 * k, .011 * k, 'iron', 5, (False, False))
        q0, q1 = p(a, r0 + (r1 - r0) * .62, h * .62), p(b, r0 + (r1 - r0) * .62, h * .62); s.tube(q0, q1, .007 * k, .007 * k, 'iron', 4, (False, False))
    s.lathe([(0, r1 + .05 * k), (.02 * k, r1 + .05 * k), (.15 * k, .085 * k), (.16 * k, .1 * k), (.2 * k, .1 * k), (.21 * k, .07 * k), (.26 * k, .05 * k), (.29 * k, .062 * k), (.32 * k, .02 * k), (.42 * k, 0)], 'iron', 12, (x, y, z + h + .05 * k), sharp=.75); s.lathe([(0, r1 + .02 * k), (.045 * k, r1 * .8), (.07 * k, .1 * k)], 'Snow', 12, (x, y, z + h + .075 * k), caps=(False, False), tone=.5)


def lamp(s):
    """Street lamp: fluted iron post on a stone block; the glass sits at 3.24 m, where the point lights are."""
    s.lathe([(-.45, .27), (.1, .27), (.13, .24)], 'dress_a', 8, sharp=.9); s.lathe([(.12, .19), (.2, .19), (.23, .15), (.42, .13), (.46, .16), (.5, .16), (.54, .115), (.95, .085), (1.0, .11), (1.05, .11), (1.09, .07), (2.45, .046), (2.5, .075), (2.56, .075), (2.6, .046), (2.98, .04), (3.02, .07)], 'iron', 12)
    for i in range(8): a = 2 * pi * i / 8; s.tube((.108 * cos(a), .108 * sin(a), .55), (.082 * cos(a), .082 * sin(a), .94), .017, .013, 'iron', 5, (False, False))
    s.tube((-.34, 0, 2.7), (.34, 0, 2.7), .016, .016, 'iron', 8)
    for g in (-1, 1):                                                    # ladder bar with ball ends, and a scroll under the lantern that grows out of the post
        s.lathe([(0, .0), (.012, .024), (.035, .03), (.058, .024), (.07, 0)], 'iron', 10, (g * .34 - .035, 0, 2.7), (1, 0, 0), sharp=.2)
        for q in (0, 90):
            with s.at(0, 0, 0, q): s.sweep(bend([(g * x, 0, z) for x, z in ((.04, 2.74), (.10, 2.745), (.165, 2.775), (.205, 2.835), (.205, 2.9), (.165, 2.945), (.115, 2.935), (.095, 2.895), (.12, 2.87))], 2), [.014, .014, .014, .013, .012, .011, .010, .009, .008], 'iron', 7)
    lantern(s, 0, 0, 3.1); s.hull_box(-.22, .22, -.22, .22, -.45, 1.2); s.hull_box(-.09, .09, -.09, .09, 1.2, 3.7)


def wall_lantern(s, x, y, z, reach=.42, kind='lantern', k=.82):
    """On a scrolled iron bracket standing out of the wall plane at y; the lantern hangs by its finial."""
    s.box(x - .045, x + .045, y - .025, y + .02, z - .34, z + .18, 'iron', axis=(0, 0, 1), b=.006)
    for h in (-.28, .12): s.lathe([(0, .016), (.008, .014), (.014, 0)], 'iron', 6, (x, y - .025, z + h), (0, -1, 0))
    s.tube((x, y, z + .08), (x, y - reach - .03, z + .08), .015, .015, 'iron', 8); r = reach / .42
    s.sweep(bend([(x, y - a * r, z + h) for a, h in ((.02, -.3), (.09, -.285), (.18, -.215), (.24, -.12), (.255, -.03), (.225, .035), (.17, .045), (.135, .01), (.15, -.03), (.185, -.025))], 2), [.013] * 6 + [.012, .011, .010, .008], 'iron', 7)
    s.sweep([(x, y - reach - .02, z + .08), (x, y - reach - .05, z + .085), (x, y - reach - .075, z + .11), (x, y - reach - .06, z + .135), (x, y - reach - .035, z + .125)], [.014, .013, .012, .010, .008], 'iron', 7)
    zl = z + .075 - .93 * k; lantern(s, x, y - reach + .02, zl, k); s.lights.append(dict(kind=kind, at=[float(v) for v in s.world((x, y - reach - .42, zl + .16 * k))]))      # the light stands clear of the wall: right at it, 1/d2 burns a white spot


def sign(s, x, z, reach=.98):
    """A shield on a scrolled iron arm (painting 08), square to the wall so it reads along the street."""
    s.box(x - .05, x + .05, -.03, .02, z - .42, z + .16, 'iron', axis=(0, 0, 1), b=.006); s.tube((x, 0, z + .06), (x, -reach, z + .06), .017, .015, 'iron', 8); s.lathe([(0, .015), (.02, .034), (.05, .034), (.07, .012), (.12, 0)], 'iron', 8, (x, -reach, z + .06), (0, -1, 0))
    s.sweep(bend([(x, -a, z + h) for a, h in ((.02, -.38), (.12, -.36), (.27, -.25), (.38, -.1), (.40, .0), (.34, .035), (.27, .0), (.29, -.05))], 2), [.014] * 5 + [.012, .010, .008], 'iron', 7); c = .62; w = .56
    q = [(-w / 2, 0), (-w / 2, -.34), (-.17, -.55), (0, -.68), (.17, -.55), (w / 2, -.34), (w / 2, 0)]; zt = z - .1
    for e in (-1, 1): s.chain((x, -c + e * .2, z + .05), (x, -c + e * .2, zt - .02), .055, .034, .006)
    with s.at(x, -c, zt, 90):
        s.prism(q, -.022, .022, 'door', axis=(0, 0, 1), b=.006, tone=.42)
        for y in (-.026, .026): s.sweep([(a * .95, y, b * .96 - .012) for a, b in q], .013, 'iron', 6, closed=True); s.lathe([(0, .10), (.012, .085), (.03, .03), (.034, 0)], 'iron', 12, (0, y * .85, -.27), (0, -1 if y < 0 else 1, 0))


def hand_lantern(s):
    """A carried lantern set down on a barrel."""
    lantern(s, 0, 0, .075, .62); s.sweep([(.135 * cos(t), 0, .30 + .27 * sin(t)) for t in np.linspace(.15, pi - .15, 11)], .006, 'iron', 6); s.lights.append(dict(kind='hand', at=[0., 0., .22])); s.hull_box(-.13, .13, -.13, .13, 0, .5)


def barrel(s, x=0, y=0, z=0, k=1., snow=True):
    P = [(0, .3), (.12, .345), (.3, .385), (.48, .395), (.66, .385), (.84, .345), (.96, .3)]
    s.lathe([(h * k, r * k) for h, r in P], 'siding', 18, (x, y, z), caps=(True, False), sharp=.2); s.lathe([(.9 * k, .285 * k), (.905 * k, 0)], 'end', 18, (x, y, z), caps=(False, False))
    for h in (.05, .24, .68, .86): r = float(np.interp(h, *zip(*P))) * k; r2 = float(np.interp(h + .05, *zip(*P))) * k; s.lathe([(0, r), (.0, r + .009), (.05 * k, r2 + .009), (.05 * k, r2)], 'rust', 18, (x, y, z + h * k), caps=(False, False))
    s.lathe([(0, .3 * k), (0, .27 * k)], 'frame', 18, (x, y, z + .96 * k), caps=(False, False))
    if snow: s.lathe([(0, .28 * k), (.03, .2 * k), (.045, .1 * k), (.05, 0)], 'Snow', 14, (x, y, z + .915 * k), caps=(False, False), tone=.5)


def crate(s, x=0, y=0, z=0, w=.8, yaw=0., snow=.7, h=None):
    h = h or w * .9; e = w / 2; t = .035
    with s.at(x, y, z, yaw):
        for k in range(4):
            with s.at(0, 0, 0, 90 * k):
                n = max(3, round(h / .16))
                for i in range(n): s.box(-e + .02, e - .02, -e + .012 + s.rng.uniform(0, .006), -e + .04, h * i / n + .003, h * (i + 1) / n - .003, A, axis=(1, 0, 0), skip='y+', b=.006)
                for g in (-1, 1): s.box(*sorted((g * e, g * (e - .085))), -e - .012, -e + .03, 0, h, 'frame', axis=(0, 0, 1), skip='y+', b=.008)
                s.beam((-e + .085, .09), (e - .085, h - .09), .075, -e - .006, -e + .02, 'frame', b=.007)
                for q in (0, h - .08): s.box(-e + .085, e - .085, -e - .008, -e + .02, q, q + .08, 'frame', skip='y+', b=.007)
        n = max(3, round(w / .19))
        for i in range(n): s.box(-e + w * i / n + .003, -e + w * (i + 1) / n - .003, -e, e, h - .005, h + t, A, axis=(0, 1, 0), skip='z-', b=.007)
        if snow: s.loaf(-e + .02, e - .02, -e + .02, e - .02, h + t + .002, .07, snow)


def sack(s, x=0, y=0, z=0, k=1., yaw=0.):
    with s.at(x, y, z, yaw):
        from highland_kit import value_noise
        n = 24; dust = s.sf; s.sf = dust * .45; q = bend([(r, 0., h) for r, h in ((.25, 0), (.36, .03), (.385, .11), (.36, .24), (.285, .38), (.17, .485), (.085, .55), (.072, .575), (.098, .61), (.112, .645), (.085, .675), (.04, .668), (0., .655))], 2); W, H = q[:, 0], q[:, 2]; m = len(q) - 1; P = np.empty((n + 1, m + 1, 3)); sd = int(s.rng.integers(9999))
        for i in range(n + 1):
            for j in range(m + 1): a = 2 * pi * (i % n) / n; r = W[j] * (1 + .30 * (float(value_noise(cos(a) * 2 + 5, sin(a) * 2 + H[j] * 5, sd)) - .5) + .12 * (float(value_noise(cos(a) * 5 + 9, sin(a) * 5 + H[j] * 14, sd + 1)) - .5) * (H[j] < .56) + (.05 * sin(a * 8 + 1.3 * sin(a * 2)) * min(1., max(0., (H[j] - .4) / .12)) + (.13 * sin(a * 8 + 1.3 * sin(a * 2)) if H[j] > .59 else 0.))) * k; P[i, j] = (r * cos(a) * 1.12, r * sin(a) * .85, H[j] * k)
        G = np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1)); G[0] = G[n] = (G[0] + G[n]) / 2; G /= np.maximum(np.linalg.norm(G, axis=2), 1e-9)[..., None]
        for i in range(n):
            for j in range(m): t = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; s.face([P[q] for q in t], [G[q] for q in t], [(q[0] / n * 2, P[q][2]) for q in t], 'Canvas', .5)
        ringbar(s, (0, 0, .555 * k), .074 * k, .016, .03, 8, 'frame'); s.sf = dust


def logs(s, x=0, y=0, z=0, yaw=0., n=6, L=1.3):
    with s.at(x, y, z, yaw):
        for row in range(min(4, n)):
            m = n - row
            for i in range(m): r = .1 * s.rng.uniform(.85, 1.15); s.lathe([(0, r), (L * s.rng.uniform(.93, 1.05), r * .95)], A, 9, ((i - (m - 1) / 2) * .215, -L / 2 + s.rng.uniform(-.04, .04), .1 + row * .185), (0, 1, 0))
        for g in (-1, 1): s.box(g * n * .115 - .04 + g * .02, g * n * .115 + .04 + g * .02, -.04, .04, -.1, .85, 'frame', axis=(0, 0, 1))
        s.snow((-.33, -L / 2, .8), (.33, -L / 2, .8), (.33, L / 2, .8), (-.33, L / 2, .8), .09, .8, .12)


def bedroll(s, x=0, y=0, z=0, yaw=0., L=.8, r=.15):
    with s.at(x, y, z, yaw):
        n, turns, t = 26, 3.2, .034; A = np.linspace(0, 2 * pi * turns, int(n * turns) + 1); S = r - t * (A[-1] - A) / (2 * pi) * .98; S = np.maximum(S, .012); sag = lambda x: .010 * sin(x * 7.3 + 1.) + .006 * sin(x * 17.)
        ring = lambda i, x, d=0.: (x, (S[i] - d) * cos(A[i]) * 1.06, r + (S[i] - d) * sin(A[i]) * .97 + sag(x) * (1 if sin(A[i]) > 0 else .2)); X = np.linspace(-L / 2, L / 2, 13); last = len(A) - 1
        for i in range(last - n, last):                                  # the outer turn
            for x0, x1 in zip(X, X[1:]):
                pinch = lambda x: .018 * sum(np.exp(-((x - g * L) / .035) ** 2) for g in (-.27, .27)); q = [ring(i, x0, pinch(x0)), ring(i + 1, x0, pinch(x0)), ring(i + 1, x1, pinch(x1)), ring(i, x1, pinch(x1))]; N = [(0, cos(A[j]), sin(A[j])) for j in (i, i + 1, i + 1, i)]; s.face(q, N, [(A[j] * r, x + .5) for j, x in ((i, x0), (i + 1, x0), (i + 1, x1), (i, x1))], 'Wool', .52)
        for e in (-1, 1):                                                # both ends: each turn of the cloth is a small step
            for i in range(last):
                x = e * L / 2; d = .010 * ((i / n) % 1.); a0, a1 = ring(i, x - e * d), ring(i + 1, x - e * d); b0, b1 = ring(i, x - e * (d + .016), t * .72), ring(i + 1, x - e * (d + .016), t * .72)
                s.face([a0, a1, b1, b0], (e, 0, 0), [(p[1] * 1.5, p[2] * 1.5) for p in (a0, a1, b1, b0)], 'Wool', .60 - .25 * ((i / n) % 1.))
            s.face([(e * (L / 2 - .02), (r - .012) * cos(t0), r + (r - .012) * .95 * sin(t0)) for t0 in np.linspace(0, 2 * pi, 17)[:-1]], (e, 0, 0), [(cos(t0) * .2, sin(t0) * .2) for t0 in np.linspace(0, 2 * pi, 17)[:-1]], 'Wool', .12)
        for g in (-.27, .27):                                            # straps that follow the roll, each with a buckle
            x0, x1 = g * L - .019, g * L + .019; out = lambda i, x, d: ring(i, x, .018 - d)
            for i in range(last - n, last):
                N = [(0, cos(A[j]), sin(A[j])) for j in (i, i + 1, i + 1, i)]; s.face([out(i, x0, .007), out(i + 1, x0, .007), out(i + 1, x1, .007), out(i, x1, .007)], N, [(.05, A[i] * r), (.05, A[i + 1] * r), (.09, A[i + 1] * r), (.09, A[i] * r)], 'TrimTimber', .30)
                for x, e in ((x0, -1), (x1, 1)): s.face([out(i, x, -.004), out(i + 1, x, -.004), out(i + 1, x, .007), out(i, x, .007)], (e, 0, 0), [(.05, A[i] * r), (.05, A[i + 1] * r), (.06, A[i + 1] * r), (.06, A[i] * r)], 'TrimTimber', .30)
            c, et, er = np.array(out(last - n + 4, g * L, .006)), np.array((0, -sin(A[last - n + 4]), cos(A[last - n + 4]))), np.array((0, cos(A[last - n + 4]), sin(A[last - n + 4])))
            s.solid([tuple(c + (dx * .028, 0, 0) + et * dt * .024 + er * h) for h in (-.004, .010) for dx, dt in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], 'rust', axis=(1, 0, 0), b=.004)


def wheel(s, c, r, y0, w=.075):
    with s.at(*c):
        n = 14
        for i in range(n):
            a, b = 2 * pi * i / n + .008, 2 * pi * (i + 1) / n - .008; s.prism([(q * cos(t), q * sin(t)) for q, t in ((r - .085, a), (r, a), (r, b), (r - .085, b))], y0, y0 + w, 'frame', axis=(-sin((a + b) / 2), 0, cos((a + b) / 2)), b=.008)
            s.prism([(q * cos(t), q * sin(t)) for q, t in ((r, a - .008), (r + .013, a - .008), (r + .013, b + .008), (r, b + .008))], y0 + .008, y0 + w - .008, 'rust', axis=(-sin((a + b) / 2), 0, cos((a + b) / 2)), b=0.)
        for i in range(10): t = 2 * pi * i / 10; s.beam((.08 * cos(t), .08 * sin(t)), ((r - .08) * cos(t), (r - .08) * sin(t)), .05, y0 + .015, y0 + w - .015, 'frame', skip='', b=.01)
        s.lathe([(0, .055), (.02, .085), (.06, .095), (w + .06, .095), (w + .1, .085), (w + .13, .05)], 'frame', 12, (0, y0 - .06, 0), (0, 1, 0)); s.lathe([(0, .1), (.025, .1)], 'rust', 12, (0, y0 - .025, 0), (0, 1, 0))


def cart(s, load=True):
    """Two-wheeled handcart, shafts to -x resting on the ground: 2.6 m with shafts, 1.35 m wide."""
    for g in (-1, 1):
        s.beam((-1.75, .3), (1.0, .72), .085, g * .42 - .04, g * .42 + .04, A, skip=''); wheel(s, (.12, 0, .5), .5, g * .62 - (.075 if g < 0 else 0))
        for i, x in enumerate((-.62, .15, .92)): z = .3 + (x + 1.75) * .1527; s.box(x - .035, x + .035, g * .53 - .03, g * .53 + .03, z, z + .52, 'frame', axis=(0, 0, 1))
        for i in range(3): s.beam((-.66, .3 + 1.09 * .1527 + .12 + i * .145), (.97, .3 + 2.72 * .1527 + .12 + i * .145), .13, g * .5 - .018, g * .5 + .018, A, skip='', b=.007)
    for i in range(9): x = -.64 + i * .195; z = .3 + (x + 1.75) * .1527 + .05; s.box(x - .092, x + .092, -.55, .55, z, z + .035, A, axis=(0, 1, 0), b=.007)
    s.box(.92, .96, -.5, .5, .76, 1.2, 'siding', axis=(0, 1, 0)); s.lathe([(0, .045), (1.4, .045)], 'iron', 10, (.12, -.7, .5), (0, 1, 0)); s.box(.05, .19, -.6, .6, .52, .64, A, axis=(0, 1, 0)); s.box(-1.72, -1.64, -.46, .46, .28, .35, 'frame', axis=(0, 1, 0))
    if load:
        for x, y, k, a in ((-.32, -.2, .92, 20), (.2, .18, 1., 70), (.66, -.15, .85, 140)): sack(s, x, y, .3 + (x + 1.75) * .1527 + .08, k, a)
        crate(s, -.3, .25, .56, .44, 8, .5); s.snow((-.6, -.5, .62), (.9, -.5, .82), (.9, .5, .82), (-.6, .5, .62), .07, .5, .14)
    s.hull([(x, y, z) for x, z in ((-.7, .25), (1.05, .25), (-.7, 1.0), (1.05, 1.25)) for y in (-.7, .7)]); s.hull([(x, y, z) for x, z in ((-1.75, .2), (-.7, .4), (-1.75, .4), (-.7, .6)) for y in (-.46, .46)])


def brazier(s, k=1.):
    """Fire basket of flat iron bars on curled legs; coals fill it to 0.8 m, the flame cards are arch.py's."""
    n = 14; prof = [(.36, .23), (.5, .33), (.72, .385), (1.0, .43)]
    for i in range(n):
        a = 2 * pi * i / n; e = np.array((cos(a), sin(a))); p = [(e[0] * r * k, e[1] * r * k, h * k) for h, r in prof] + [(e[0] * .47 * k, e[1] * .47 * k, 1.07 * k)]
        for u, v in zip(p, p[1:]): s.tube(u, v, .013 * k, .013 * k, 'iron', 5, (False, True))
    for h, r in ((.5, .335), (.74, .39), (.97, .427)): ringbar(s, (0, 0, h * k), r * k, .014 * k, .04 * k, 24, 'rust')
    s.lathe([(.34 * k, .0), (.34 * k, .24 * k), (.37 * k, .25 * k), (.39 * k, .22 * k)], 'iron', 16, caps=(False, False))
    for i in range(4):                                                   # legs with a scroll foot
        a = 2 * pi * i / 4 + pi / 4; e = np.array((cos(a), sin(a))); q = [(.16, .36), (.3, .3), (.36, .2), (.34, .08), (.4, .02), (.47, .03), (.49, .08), (.45, .11)]; p = [(e[0] * r * k, e[1] * r * k, h * k) for r, h in q]
        for u, v in zip(p, p[1:]): s.tube(u, v, .02 * k, .02 * k, 'iron', 6, (True, True))
    ringbar(s, (0, 0, .19 * k), .33 * k, .014 * k, .03 * k, 20, 'iron')
    for i in range(46):                                                  # coals
        r = .34 * np.sqrt(s.rng.uniform()) * k; a = s.rng.uniform(0, 2 * pi); h = (.64 + .16 * (1 - r / (.34 * k)) + s.rng.uniform(-.05, .03)) * k; q = s.rng.uniform(.04, .075) * k
        with s.at(r * cos(a), r * sin(a), h, s.rng.uniform(0, 90)): s.box(-q, q, -q * .8, q * .8, -q * .7, q * .7, 'Ember', b=q * .35)
    s.lathe([(.5 * k, .3 * k), (.66 * k, .35 * k), (.72 * k, .2 * k), (.76 * k, 0)], 'Ember', 14, caps=(True, False)); s.hull([(r * k * cos(t), r * k * sin(t), z * k) for t in np.arange(8) * pi / 4 for r, z in ((.4, 0), (.46, 1.05))])


def anvil(s, x=0, y=0, z=0, yaw=0.):
    with s.at(x, y, z, yaw):
        s.lathe([(0, .27), (.03, .28), (.5, .25), (.52, .24)], 'beam_a', 12, sharp=.8); s.lathe([(0, .285), (.05, .283)], 'rust', 12, (0, 0, .1)); s.lathe([(0, .268), (.05, .265)], 'rust', 12, (0, 0, .4))
        s.box(-.17, .17, -.11, .11, .52, .58, 'iron', b=.012); s.box(-.09, .09, -.06, .06, .58, .7, 'iron', b=.01, skip='z- z+'); s.box(-.24, .2, -.075, .075, .7, .82, 'iron', b=.012); s.lathe([(0, .055), (.12, .045), (.28, .006)], 'iron', 10, (.19, 0, .775), (1, 0, .12)); s.tube((-.05, -.02, .845), (.28, .13, .845), .013, .013, 'frame', 6); s.box(-.12, -.02, -.07, .03, .82, .875, 'iron', b=.008)


def coals(s, x, y, z, a, b, n, big=(.035, .07)):
    """A heap of lumps, a x b half size, highest in its middle."""
    for i in range(n):
        u, v = s.rng.uniform(-1, 1, 2); q = s.rng.uniform(*big); h = z + (1 - max(abs(u), abs(v)) ** 2) * .11 + s.rng.uniform(-.02, .02)
        with s.at(x + u * a, y + v * b, h, s.rng.uniform(0, 90)): s.box(-q, q, -q * s.rng.uniform(.6, 1.), q * .8, -q * .75, q * .7, 'Ember', b=q * .4)


def smithy(s, x, gz, top):
    """The smith's hearth of painting 08 against a house front (wall plane y = 0, street towards -y): rubble base with a slab, an arched
    fire mouth full of coals, a sloping hood, and the chimney breast up to `top`."""
    D = ('dress_a', 'dress_b'); R = s.rng
    with s.at(x, 0, 0):
        w, d, zb = .96, 1.12, gz + .52; s.block(-w, w, -d, .04, gz - .9, zb, 'Rubble', sides='SEW', top=False)
        for g in (-1, 1): s.quoins(g * w, -d, gz - .4, zb, g, -1, H=.3, long=.44, short=.26)
        for i in range(4): a = -w - .07 + (2 * w + .14) * i / 4; s.box(a + .004, a + (2 * w + .14) / 4 - .004, -d - .07 - R.uniform(0, .02), .02, zb, zb + .12, 'coping', axis=(0, 1, 0), b=.03, skip='y+')
        z0 = zb + .12; b, f, z1 = .76, -.94, z0 + .98; h = dict(x0=-.4, x1=.4, z0=z0 + .01, z1=z0 + .68, rise=.32, depth=.64)
        s.block(-b, b, f, .04, z0, z1, 'Rubble', sides='EW', top=False)
        with s.at(0, f):
            s.wall(-b, b, z0, z1, [h], 'Rubble', reveal='Vault'); s.ring(h, .18, -.05, .1, 9, block=.33); P = np.array([(-.44, .63, z0), (.44, .63, z0), (.44, .63, z0 + .72), (-.44, .63, z0 + .72)]); m, uv = s.mapping(P, (0, -1, 0), (1, 0, 0), 'Vault'); s.face(P, (0, -1, 0), uv(P), m, .12)
            coals(s, 0, .30, z0 + .03, .34, .27, 74); s.lathe([(0, .34), (.07, .3), (.1, 0)], 'Ember', 12, (0, .3, z0), caps=(False, False))
        for g in (-1, 1): s.quoins(g * b, f, z0, z1, g, -1, H=.26, long=.34, short=.2, out=.02)
        s.box(-b - .1, b + .1, f - .12, .02, z1, z1 + .14, 'cornice', axis=(1, 0, 0), skip='y+'); z2 = z1 + .14; z3 = z2 + 1.15; u, v = .54, -.78
        P = [(-b - .03, f - .05, z2), (b + .03, f - .05, z2), (b + .03, .02, z2), (-b - .03, .02, z2), (-u, v, z3), (u, v, z3), (u, .02, z3), (-u, .02, z3)]; s.solid(P, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], 'Rubble', b=.035, skip=(0, 1, 4), tone=.45, hull=True)
        s.box(-u - .06, u + .06, v - .06, .02, z3 - .02, z3 + .11, 'sill', axis=(1, 0, 0), skip='y+'); s.block(-u, u, v, .1, z3, top, 'Rubble', sides='SENW', top=False)
        for g in (-1, 1): s.quoins(g * u, v, z3 + .11, top - .12, g, -1, H=.33, long=.4, short=.22, out=.025)
        s.box(-u - .08, u + .08, v - .08, .18, top - .5, top - .37, 'cornice', axis=(1, 0, 0)); s.box(-u - .07, u + .07, v - .07, .17, top, top + .13, 'cornice', axis=(1, 0, 0)); s.box(-u - .13, u + .13, v - .13, .23, top + .13, top + .25, 'dress_b', axis=(1, 0, 0), b=.03); s.loaf(-u - .1, u + .1, v - .1, .2, top + .252, .09, .8)
        for g in (-1, 1): s.lathe([(0, .16), (.08, .16), (.1, .125), (.5, .105), (.53, .14), (.6, .14)], 'rust', 14, (g * .26, v / 2 + .05, top + .25), tone=.35)
        s.hull_box(-w, w, -d, 0, gz - .9, z0); s.lights += [dict(kind=q, at=[float(c) for c in s.world(p)]) for q, p in (('forge', (0, f - .42, z0 + .45)), ('coals', (0, f + .3, z0 + .42)), ('flame', (0, f + .3, z0 + .07)))]


def leaf(s, c, a, r, z, h, w, out):
    """A curled leaf on a bell capital, as a relief whose rims sink into the bell. a: direction, r: radius at its foot."""
    T, U = np.linspace(0, 1, 10), np.linspace(-1, 1, 9); P = np.empty((10, 9, 3))
    for i, t in enumerate(T):
        rb = r + out * t ** 2.2; wd = w * np.sin(pi * min(t * .86 + .14, 1.)) ** .55
        for j, u in enumerate(U): q = rb - .014 + (1 - u * u) * (.05 * np.sin(pi * t) ** .5 + .095 * t ** 3) + .009 * np.cos(u * 3 * pi) * (1 - t * .5); e = a + u * wd / rb; P[i, j] = (c[0] + q * cos(e), c[1] + q * sin(e), z + h * t - .07 * max(0., t - .78) / .22 * (1 - u * u))
    G = np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)); G /= np.maximum(np.linalg.norm(G, axis=2), 1e-9)[..., None]; e = np.array((cos(a), sin(a), 0)); m, f = s.mapping(P.reshape(-1, 3), e, (0, 0, 1), 'dress_b')
    for i in range(9):
        for j in range(8): k = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]; q = np.array([P[n] for n in k]); s.face(q, np.array([G[n] for n in k]), f(q), m, .56)


def column(s, x, y, H=2.72, r=.3):
    """A round pier: octagonal plinth, moulded base, three drums, and a bell capital with two rows of leaves under a square abacus."""
    c = (x, y); b0 = .34; b1 = H - .80; s.lathe([(0, r * 1.62), (.1, r * 1.62), (.12, r * 1.54)], 'dress_a', 8, (x, y, 0), sharp=.9); s.lathe([(.11, r * 1.38), (.15, r * 1.47), (.2, r * 1.38), (.215, r * 1.2), (.25, r * 1.15), (.285, r * 1.22), (.32, r * 1.14), (b0, r)], 'dress_b', 24, (x, y, 0), caps=(False, False), sharp=.3)
    for i in range(3): p, q = (b0 + (b1 - b0) * k / 3 for k in (i, i + 1)); s.lathe([(p, r - .013), (p + .013, r), (q - .013, r), (q, r - .013)], ('dress_a', 'dress_b'), 24, (x, y, 0), caps=(False, False), sharp=.95, tone=s.rng.uniform(.4, .6))
    s.lathe([(b1 - .004, r - .01), (b1 + .01, r + .035), (b1 + .035, r + .048), (b1 + .06, r + .035), (b1 + .075, r + .002)], 'dress_b', 24, (x, y, 0), caps=(False, False), sharp=.2); zb = b1 + .07; hb = H - .17 - zb; s.lathe([(zb + hb * t, r + .165 * t ** 2.2) for t in np.linspace(0, 1, 8)], 'dress_a', 24, (x, y, 0), caps=(False, False), sharp=.2)
    for i in range(8): leaf(s, c, pi * i / 4 + pi / 8, r + .004, zb + .005, hb * .58, .135, .035)
    for i in range(8): leaf(s, c, pi * i / 4, r + .012, zb + hb * .16, hb * .80, .125, .135)
    A = r + .185; s.box(x - A, x + A, y - A, y + A, H - .175, H - .09, 'dress_b', b=.02); s.box(x - A - .045, x + A + .045, y - A - .045, y + A + .045, H - .09, H, 'dress_a', b=.024); s.hull_box(x - r - .04, x + r + .04, y - r - .04, y + r + .04, 0, H)


def winch(s, x, top, g=1, R=.36):
    """A gate winch on a wall (plane y = 0, out towards -y), its axle square to the wall: oak trestle, rope drum, toothed wheel and pawl,
    crank, and two chains from a roller at `top`. g: +1 or -1, the side the chains lead off to."""
    z = 2.12; dp = 1.06; I = 'iron'
    for y in (-.12, -dp):                                                # two trestles with a bearing beam
        for e in (-1, 1): s.box(x + e * .56 - .1, x + e * .56 + .1, y - .1, y + .1, -.3, z + (.62 if y > -.5 else .42), A, axis=(0, 0, 1)); s.box(x + e * .56 - .13, x + e * .56 + .13, y - .13, y + .13, -.3, .16, 'dress_a', hull=y < -.5)
        s.box(x - .66, x + .66, y - .075, y + .075, z - .1, z + .1, 'beam_peg', axis=(1, 0, 0)); s.box(x - .6, x + .6, y - .06, y + .06, .74, .88, A, axis=(1, 0, 0))
        for e in (-1, 1): s.beam((x + e * .46, .88), (x + e * .1, z - .1), .1, y - .045, y + .045, A, skip='')
        s.lathe([(0, .095), (.03, .095)], I, 14, (x, y - .09, z), (0, -1, 0)); s.box(x - .08, x + .08, y - .085, y + .085, z + .1, z + .15, I, b=.008)
    for e in (-1, 1): s.box(x + e * .56 - .06, x + e * .56 + .06, -dp, -.12, z - .42, z - .3, A, axis=(0, 1, 0)); s.box(x + e * .56 - .06, x + e * .56 + .06, -dp, -.12, .74, .87, A, axis=(0, 1, 0))
    s.lathe([(0, .042), (dp + .34, .042)], I, 12, (x, .0, z), (0, -1, 0)); a0, a1 = .24, dp - .26; n = 11; p = (a1 - a0) / n
    s.lathe([(a0 + p * (i + q), R + (.026 * np.sin(pi * q) if 0 < q < 1 else -.004)) for i in range(n) for q in (0., .2, .5, .8)] + [(a1, R)], 'Canvas', 22, (x, 0, z), (0, -1, 0), sharp=.15)
    for y in (a0 - .05, a1): s.lathe([(0, R + .1), (.05, R + .1)], 'beam_b', 22, (x, -y, z), (0, -1, 0)); s.lathe([(0, R + .1), (0, R + .108), (.05, R + .108), (.05, R + .1)], 'rust', 22, (x, -y, z), (0, -1, 0), caps=(False, False))
    y = -a1 - .075; s.lathe([(0, .47), (.045, .47)], I, 32, (x, y, z), (0, -1, 0)); s.lathe([(0, .13), (.07, .12)], I, 14, (x, y - .045, z), (0, -1, 0))
    for i in range(26): t = 2 * pi * i / 26; e, f = np.array((cos(t), 0, sin(t))), np.array((-sin(t), 0, cos(t))); q = [np.array((x, y - d, z)) + e * r + f * w for d in (0., .045) for r, w in ((.462, -.034), (.462, .034), (.53, .02), (.53, -.02))]; s.solid(q, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], I, b=.005, axis=f, tone=.5)
    for i in range(6): t = 2 * pi * i / 6 + .2; s.lathe([(0, .055), (.006, .05)], 'rust', 12, (x + .29 * cos(t), y - .045, z + .29 * sin(t)), (0, -1, 0), tone=.3)
    s.sweep([(x - .42, -dp + .1, z + .5), (x - .5, -dp + .06, z + .42), (x - .52, y - .02, z + .22), (x - .515, y - .02, z + .08)], [.02, .022, .02, .014], I, 8)              # pawl
    e = -dp - .3; s.sweep([(x, e, z), (x + .25, e, z - .26), (x + .29, e, z - .3)], [.03, .024, .024], I, 8); s.lathe([(0, .02), (.02, .03), (.2, .034), (.24, .02)], 'beam_a', 10, (x + .29, e + .02, z - .3), (0, -1, 0))
    for y in (-.42, -.68):                                               # roller, its hangers, and the chains
        s.lathe([(0, .15), (.02, .17), (.035, .13), (.085, .13), (.1, .17), (.12, .15)], I, 18, (x + g * .2, y + .06, top), (0, -1, 0)); s.chain((x + g * .2 - g * .15, y, top - .02), (x - g * .0 - g * (R + .03), y, z + .06), .19, .11, .0165); s.chain((x + g * .2 + g * .1, y, top + .11), (x + g * 1.72, y, top + .8), .19, .11, .0165)
    s.tube((x + g * .2, .03, top), (x + g * .2, -.86, top), .035, .035, I, 10)
    for y in (-.28, -.82): s.box(x + g * .2 - .07, x + g * .2 + .07, y - .05, y + .05, top - .2, top + .5, A, axis=(0, 0, 1))
    s.box(x + g * .2 - .11, x + g * .2 + .11, -.95, .05, top + .34, top + .58, 'beam_peg', axis=(0, 1, 0)); s.beam_out(x + g * .2, top + .34, .82, .7); s.hull_box(x - .66, x + .66, -dp - .12, 0, -.3, 2.6)


def crest(s, w=.95):
    """Heraldic relief for the keystone of the bridge: a stag's skull over crossed keys on a shield, 0.16 m deep, back on y = 0."""
    q = [(-.42, .5), (-.42, -.02), (-.3, -.32), (0, -.56), (.3, -.32), (.42, -.02), (.42, .5)]; D = 'dress_b'; s.prism([(a * w * 1.12, b * w * 1.1) for a, b in q], -.07, .02, D, skip='back', b=.03); s.prism([(a * w * .94, b * w * .93) for a, b in q], -.1, -.05, 'dress_a', skip='back', b=.02)
    for g in (-1, 1):
        s.beam((g * -.24 * w, -.3 * w), (g * .22 * w, .02 * w), .045, -.135, -.09, D, b=.012); s.lathe([(0, .055), (.05, .05)], D, 10, (g * .24 * w, -.09, .04 * w), (0, -1, 0)); p = [(g * .06, .2), (g * .17, .27), (g * .22, .38), (g * .2, .5), (g * .27, .58)]
        for a, b in zip(p, p[1:]): s.tube((a[0] * w, -.115, a[1] * w), (b[0] * w, -.13, b[1] * w), .026, .02, D, 7)
        for a, b in (((.2, .34), (.31, .42)), ((.21, .46), (.13, .55))): s.tube((g * a[0] * w, -.12, a[1] * w), (g * b[0] * w, -.14, b[1] * w), .02, .006, D, 6)
    s.prism([(a * w, b * w) for a, b in ((-.09, .22), (-.07, .06), (-.035, -.1), (.035, -.1), (.07, .06), (.09, .22), (0, .27))], -.17, -.09, D, skip='back', b=.022)


def bench(s, x=0, y=0, z=0, yaw=0., L=1.5):
    with s.at(x, y, z, yaw):
        s.box(-L / 2, L / 2, -.2, .2, .42, .49, 'beam_b', axis=(1, 0, 0)); s.box(-L / 2 + .1, L / 2 - .1, -.03, .03, .2, .29, 'frame', axis=(1, 0, 0))
        for g in (-1, 1): s.prism([(g * (L / 2 - .2) - .04, 0), (g * (L / 2 - .2) + .04, 0), (g * (L / 2 - .2) + .04, .42), (g * (L / 2 - .2) - .04, .42)], -.18, .18, 'beam_a', axis=(0, 0, 1))


def gate(s, w, h, side=1, spikes=True):
    """One leaf of an iron gate, hinge at x = 0, hanging towards side * x."""
    n = max(4, round(w / .155)); X = lambda a, b: sorted((side * a, side * b))
    for i in range(n + 1): x = side * w * i / n; t = h + (.1 * sin(pi / 2 * i / n)); s.box(x - .013, x + .013, -.013, .013, .06, t, 'iron', axis=(0, 0, 1), b=.003, skip='z-'); spikes and s.lathe([(0, .013), (.03, .03), (.06, .022), (.17, 0)], 'iron', 6, (x, 0, t))
    for z, k in ((.1, .05), (.55, .04), (h * .55, .05), (h - .12, .05)): s.box(*X(-.02, w + .02), -.022, .022, z, z + k, 'iron', axis=(1, 0, 0), b=.005)
    s.lathe([(0, .035), (h + .1, .035), (h + .14, .02)], 'iron', 8)
    for z in (.25, h - .35): s.box(*X(-.09, .3), -.03, .03, z, z + .07, 'rust', b=.005)
    s.hull_box(*X(0, w), -.03, .03, .05, h + .1)


def notice_board(s):
    """Two oak posts, a board of planks with nailed papers under a small slate roof. Its front looks along -y."""
    R = s.rng
    for x in (-.66, .66):
        s.box(x - .075, x + .075, -.075, .075, -.4, 2.02, A, axis=(0, 0, 1), skip='z-'); s.box(x - .15, x + .15, -.14, .14, -.4, .16, ('dress_a', 'dress_b'), axis=(1, 0, 0), b=.03, skip='z-'); s.beam((x, 1.62), (x - .32 * np.sign(x), 1.98), .09, -.04, .04, 'frame', skip='')
    for i in range(4): z = .88 + i * .25; s.box(-.6, .6, -.03 - .004 * (i % 2), .02, z + .004, z + .246, 'siding' if i % 2 else 'frame', axis=(1, 0, 0), skip='')
    s.box(-.72, .72, -.095, .06, .8, .885, 'beam_b', axis=(1, 0, 0), skip=''); s.box(-.78, .78, -.06, .06, 1.98, 2.1, 'beam_peg', axis=(1, 0, 0), skip=''); s.loaf(-.7, .7, -.09, -.035, .887, .025, .8)
    with s.at(0, 0, 0, 90): s.gable_roof(.3, -.86, .86, 2.08, .27, eave=.13, front=.07, back=.07, snow=.75, barge=True, sag=0., ice=0., rafters=False, thick=.05)
    for x, z, w, h, a in ((-.36, 1.52, .27, .37, .05), (-.02, 1.60, .22, .29, -.07), (.33, 1.50, .30, .40, .03), (-.17, 1.12, .24, .30, -.04), (.17, 1.07, .20, .27, .10), (.45, 1.08, .17, .22, -.12)):
        c, n = cos(a), sin(a); y = -.043 - .003 * float(R.uniform()); q = np.array([(x + c * u * w - n * v * h, y - .012 * (v < 0) * (u > 0), z + n * u * w + c * v * h) for u, v in ((-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5))]); m, f = s.mapping(q, (0, -1, 0), (1, 0, 0), 'Plaster'); s.face(q, (0, -1, 0), f(q), m, float(R.uniform(.35, .75)))
        s.lathe([(0, .011), (.006, .010), (.012, 0)], 'iron', 6, (x - n * .42 * h, y - .002, z + c * .42 * h), (0, -1, 0))
    s.hull_box(-.75, .75, -.12, .12, -.4, 2.4)


def flame(s, w=.62, h=.95):
    """Three crossed cards for a fire basket; the shape is drawn by M_HC_Arch_Flame. Stands on the coals."""
    for k in range(3):
        a = pi * k / 3 + .2; e = np.array((cos(a), sin(a), 0)) * w / 2; u = np.array((0, 0, h)); s.face([-e, e, e + u, u - e], (-sin(a), cos(a), 0), [(0, 0), (1, 0), (1, 1), (0, 1)], 'Flame', .5, uv1=[(0, 0), (1, 0), (1, 1), (0, 1)], fixed=(1., k / 3, 0., 1.))
