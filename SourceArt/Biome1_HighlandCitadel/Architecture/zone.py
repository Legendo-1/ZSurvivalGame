"""What the zone scripts of realism Step 4b and 4c share: the landscape heights, the plan of actors, building and exporting.

A zone script (outer_gate.py, moor_ruins.py, ...) makes a Zone, registers its meshes with @zone.mesh(...), fills zone.put(...) and ends with
zone.main(). Then, in Blender:
  <zone>.py -- [part/of]        every mesh, or every n-th one for several runs side by side
  <zone>.py -- only A,B         just these
  <zone>.py -- plan             writes step4_<zone>.json: the placements, and the old actors that Step 4 owns (the rebuild guard).
                                Every step4_*.json belongs to HighCitadel_Biome1; the hall of the hub map has its own file name (plan_file)
Meshes go to Saved/HighCitadel/Arch as SM_HA_<name>.fbx with a .json of facts, which arch.py reads."""
import json, math, sys, time, zlib
from math import cos, sin, pi, radians, hypot
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import numpy as np
OUT = HERE.parents[2] / 'Saved/HighCitadel'; ARCH = OUT / 'Arch'; ARCH.mkdir(exist_ok=True)
SITE = json.loads((OUT / 'site.json').read_text())
HF = np.fromfile(OUT / 'HighCitadel.r16', '<u2').reshape(2017, 2017)
A = ('beam_a', 'beam_b'); D = ('dress_a', 'dress_b'); ASH = ('ashlar', 'dress_a', 'dress_b')


def ground(x, y):
    """Landscape height (m) at walkthrough coordinates."""
    c = np.clip((x + 1000) * 2016 / 2000, 0, 2015.999); r = np.clip((1000 - y) * 2016 / 2000, 0, 2015.999); i, j = int(r), int(c); a, b = r - i, c - j
    v = (HF[i, j] * (1 - b) + HF[i, j + 1] * b) * (1 - a) + (HF[i + 1, j] * (1 - b) + HF[i + 1, j + 1] * b) * a
    return float(v) * 1100 / 65536


ROAD = np.array(SITE['road'], float)
def road_dist(x, y):
    """Distance (m) to the walking route."""
    p = np.array((x, y), float); a, b = ROAD[:-1, :2], ROAD[1:, :2]; d = b - a; q = np.clip(((p - a) * d).sum(1) / np.maximum((d * d).sum(1), 1e-9), 0, 1)[:, None]; return float(np.linalg.norm(a + d * q - p, axis=1).min())


class Place:
    """A mesh frame in the world: origin and yaw (degrees, counter-clockwise from above)."""
    def __init__(p, x, y, z, yaw=0.): p.x, p.y, p.z, p.yaw = x, y, z, yaw; p.c, p.s = cos(radians(yaw)), sin(radians(yaw))
    def world(p, x, y, z=0.): return p.x + x * p.c - y * p.s, p.y + x * p.s + y * p.c, p.z + z
    def local(p, x, y, z=0.): u, v = x - p.x, y - p.y; return u * p.c + v * p.s, -u * p.s + v * p.c, z - p.z
    def ground(p, x, y): a, b, _ = p.world(x, y); return ground(a, b) - p.z


class Zone:
    def __init__(z, name, folder, owned, about='', plan_file=None):
        z.name, z.folder, z.owned, z.about = name, folder, list(owned), about; z.plan_file = plan_file or 'step4_%s.json' % name; z.jobs = {}; z.actors = {}; z.portals = {}; z.n = {}

    def mesh(z, name, nanite=True, rt=True, fallback=.03, field=.35, folder=None, seed=None, foot=None, leak=True, slots=None, resident=0):
        """Registers a builder: def f(s): ... on a Part called SM_HA_<name>. foot(x, y): the ground under it in its own frame (None: it stands on nothing).
        slots: other materials for the stone, such as {'Rubble': 'MossRubble'}. resident: KB of Nanite data that always stay loaded, for landmarks seen from afar."""
        def deco(f):
            z.jobs[name] = (f, dict(nanite=nanite, rt=rt, fallback=fallback, field=field, folder=folder or z.folder, **({'resident': resident} if resident else {})), seed if seed is not None else zlib.crc32(name.encode()) % 9999, foot, leak, slots); return f
        return deco

    def put(z, mesh, x, y, h=None, yaw=0., scale=1., label=None, group=None, sink=.03, lay=None, **more):
        """Places a mesh. h: height (m); None: on the ground, `sink` below its lowest point under the foot. label: keep one for actors other scripts look up.
        lay: (length, width) of a thing that lies on sloping ground and tilts with it."""
        if lay:
            p = Place(x, y, 0., yaw); a, b = lay[0] / 2, lay[1] / 2; e, w, n, s_ = (ground(*p.world(*q)[:2]) for q in ((a, 0), (-a, 0), (0, b), (0, -b)))
            more.update(pitch=round(math.degrees(math.atan2(e - w, 2 * a)), 2), roll=round(math.degrees(math.atan2(n - s_, 2 * b)), 2)); h = (e + w) / 2 - sink if h is None else h
        if h is None: h = ground(x, y) - sink
        if label is None: i = z.n[mesh] = z.n.get(mesh, -1) + 1; label = '%s_%s_%02d' % (z.name.title(), mesh.rsplit('/', 1)[-1], i)
        assert label not in z.actors, label
        s = [scale] * 3 if np.ndim(scale) == 0 else list(scale); z.actors[label] = dict(mesh=mesh if mesh.startswith('/Game/') else 'SM_HA_' + mesh, at=[round(float(v), 3) for v in (x, y, h)], yaw=round(float(yaw), 2), scale=[round(float(v), 4) for v in s], group=group or z.folder, **more); return z.actors[label]

    def portal(z, label, x, y, h, az, w, tall, cd, reach, pitch=0., **more):
        """Daylight at the mouth of a vault: a soft light the size of the opening (w x tall m), shining towards the compass direction az. more: colour, bounce, shadows."""
        z.portals[label] = dict(at=[round(float(v), 3) for v in (x, y, h)], az=az, pitch=pitch, size=[w, tall], cd=cd, reach=reach, **more)

    def build(z, name):
        import highland_kit as K
        f, flags, seed, foot, leak, slots = z.jobs[name]; t = time.time(); s = K.Part('SM_HA_' + name, seed); s.foot = foot; s.contact = foot is not None; q = f(s); s = q if isinstance(q, K.Part) else s      # a builder may hand over a Part of its own, such as K.house()
        if slots: s.faces = [(*q[:5], slots.get(q[5], q[5]), *q[6:]) for q in s.faces]
        s.bake(getattr(s, 'foot', None), inside=getattr(s, 'inside', None))
        s.hulls = list({tuple(np.round(np.r_[np.min(h, 0), np.max(h, 0)], 2)): h for h in s.hulls}.values())      # Unreal drops a hull that is there twice
        bad, total, where = s.leaks(rays=3000) if leak else (0, 0, []); facts = s.export(ARCH); facts.update(flags); facts.update(leaks=bad, meta=getattr(s, 'meta', {})); (ARCH / ('SM_HA_%s.json' % name)).write_text(json.dumps(facts))
        print('BUILT', name, facts['triangles'], 'tris', facts['hulls'], 'hulls', 'leaks %d/%d' % (bad, total), where[:4], facts['size'], '%.1f s' % (time.time() - t), flush=True); return s

    def plan(z):
        lights = {}
        for q in z.actors.values():
            f = ARCH / (q['mesh'] + '.json')
            if f.exists() and (l := json.loads(f.read_text()).get('lights')): lights[q['mesh']] = l
        owned = sorted(set(z.owned) | set(z.actors)); (HERE / z.plan_file).write_text(json.dumps(dict(about=z.about or 'Written by Architecture/%s.py' % z.name, actors=z.actors, owned=owned, lights=lights, portals=z.portals), indent=0)); print('PLACED', len(z.actors), 'owned', len(owned), 'lights in', len(lights), 'meshes', flush=True)

    def main(z):
        a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []; names = list(z.jobs)
        if a and a[0] == 'plan': z.plan(); return
        if a and a[0] == 'only': names = a[1].split(',')
        elif a and '/' in a[0]: k, n = map(int, a[0].split('/')); names = names[k::n]
        for n in names: z.build(n)
        if not a: z.plan()
