"""Render the concept views in Blender and put each next to its painting.

blender -b --factory-startup --python preview.py -- [view ids...] [--res 688] [--n 1001]
Writes Saved/HighlandConcept/views/<id>.png and compare/<id>.png (painting left, render right).
"""
import math
import sys
import time
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import concept_world as W  # noqa: E402
import img  # noqa: E402

REPO = HERE.parents[2]
OUT = REPO / "Saved/HighlandConcept"
CONCEPT = REPO / "Docs/Biomes/Biome1_HighlandCitadel/ConceptArt/Walkthrough"
import glob as _glob
NAMES = {Path(f).name.split("_")[0]: Path(f).stem for f in _glob.glob(str(CONCEPT / "*.jpg"))}

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
RES = int(argv[argv.index("--res") + 1]) if "--res" in argv else 688
N = int(argv[argv.index("--n") + 1]) if "--n" in argv else 1001
HEIGHTS = argv[argv.index("--heights") + 1] if "--heights" in argv else None
EXTRA = {}
if "--extra" in argv:
    import json
    EXTRA = json.loads(Path(argv[argv.index("--extra") + 1]).read_text())
    W.VIEWS.update({k: dict(eye=tuple(v["eye"]), yaw=v["yaw"], pitch=v["pitch"], fov=v["fov"],
                            shift=v.get("shift", 0.0)) for k, v in EXTRA.items()})
views = [a for a in argv if a in W.VIEWS] or list(W.VIEWS)
NO_BOXES = "--no-boxes" in argv

t0 = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def grid_mesh(name, X, Y, Z, keep=None):
    """X, Y, Z: (ny, nx) arrays with rows running south -> north. keep: per-quad bool mask."""
    ny, nx = Z.shape
    verts = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1).astype(np.float32)
    idx = np.arange(nx * ny).reshape(ny, nx)
    q = np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4)
    if keep is not None:
        q = q[keep.ravel()]
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(verts))
    me.vertices.foreach_set("co", verts.ravel())
    me.loops.add(q.size)
    me.loops.foreach_set("vertex_index", q.ravel().astype(np.int32))
    me.polygons.add(len(q))
    me.polygons.foreach_set("loop_start", np.arange(0, q.size, 4, dtype=np.int32))
    me.polygons.foreach_set("loop_total", np.full(len(q), 4, np.int32))
    me.polygons.foreach_set("use_smooth", np.ones(len(q), bool))
    me.update()
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    return ob


# ---------------------------------------------------------------- terrain
if HEIGHTS:
    H = np.load(HEIGHTS)
    n = H.shape[0]
    xs = np.linspace(0, 2000, n)
    Hs = H[::-1]          # south -> north
else:
    n = N
    xs = np.linspace(0, 2000, n)
    Hs = W.playable(n)[::-1]
X, Y = np.meshgrid(xs, xs)
land = grid_mesh("Landscape", X, Y, Hs)
print(f"terrain {n}x{n} in {time.time() - t0:.0f}s")

S = 32.0
sx = np.arange(-3000, 5000 + S, S)
SX, SY = np.meshgrid(sx, sx)
SZ = W.height(SX, SY)
cxq = (SX[:-1, :-1] + S / 2)
cyq = (SY[:-1, :-1] + S / 2)
inner = (cxq > S) & (cxq < 2000 - S) & (cyq > S) & (cyq < 2000 - S)
skirt = grid_mesh("Skirt", SX, SY, SZ - 1.5 * ((SX > 0) & (SX < 2000) & (SY > 0) & (SY < 2000)), keep=~inner)
# far ranges, 4-24 km out (coarse)
F_ = 250.0
fx = np.arange(-23000, 25000 + F_, F_)
FX, FY = np.meshgrid(fx, fx)
FZ = W.height(FX, FY)
fcx, fcy = FX[:-1, :-1] + F_ / 2, FY[:-1, :-1] + F_ / 2
far = grid_mesh("FarRanges", FX, FY, FZ, keep=~((fcx > -3000 + F_) & (fcx < 5000 - F_) & (fcy > -3000 + F_) & (fcy < 5000 - F_)))
print(f"skirt in {time.time() - t0:.0f}s")


def ground(x, y):
    i = int(round(x / 2000 * (n - 1)))
    j = int(round(y / 2000 * (n - 1)))
    i, j = min(max(i, 0), n - 1), min(max(j, 0), n - 1)
    return float(Hs[j, i])


# ---------------------------------------------------------------- materials
def terrain_material():
    m = bpy.data.materials.new("Terrain")
    m.use_nodes = True
    nt = m.node_tree
    N_ = nt.nodes
    L_ = nt.links
    bsdf = N_["Principled BSDF"]
    geo = N_.new("ShaderNodeNewGeometry")
    sepn = N_.new("ShaderNodeSeparateXYZ")
    L_.new(geo.outputs["Normal"], sepn.inputs[0])
    sepp = N_.new("ShaderNodeSeparateXYZ")
    L_.new(geo.outputs["Position"], sepp.inputs[0])
    noise = N_.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 0.012
    noise.inputs["Detail"].default_value = 6
    L_.new(geo.outputs["Position"], noise.inputs["Vector"])

    def mrange(src, a, b, smooth=True):
        r = N_.new("ShaderNodeMapRange")
        r.interpolation_type = "SMOOTHSTEP" if smooth else "LINEAR"
        r.inputs["From Min"].default_value = a
        r.inputs["From Max"].default_value = b
        L_.new(src, r.inputs["Value"])
        return r.outputs["Result"]

    def mix(fac, a, b):
        mx = N_.new("ShaderNodeMix")
        mx.data_type = "RGBA"
        L_.new(fac, mx.inputs[0])
        if isinstance(a, tuple):
            mx.inputs[6].default_value = a + (1,)
        else:
            L_.new(a, mx.inputs[6])
        if isinstance(b, tuple):
            mx.inputs[7].default_value = b + (1,)
        else:
            L_.new(b, mx.inputs[7])
        return mx.outputs[2]

    flat = mrange(sepn.outputs["Z"], 0.70, 0.86)
    low = mrange(sepp.outputs["Z"], 120, 320)
    snowline = mrange(sepp.outputs["Z"], 330, 620)
    patch = mrange(noise.outputs["Fac"], 0.42, 0.62)
    grass = mix(patch, (0.10, 0.075, 0.042), (0.13, 0.095, 0.05))       # moor/heather browns
    forest = mix(patch, (0.04, 0.052, 0.036), (0.06, 0.068, 0.046))    # dark conifer floor
    ground_c = mix(low, grass, forest)
    snowy = mix(patch, (0.32, 0.34, 0.37), (0.6, 0.62, 0.66))
    top = mix(snowline, ground_c, snowy)
    rock = mix(patch, (0.06, 0.062, 0.068), (0.095, 0.097, 0.105))
    col = mix(flat, rock, top)
    L_.new(col, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.9
    return m


def flat_material(name, rgb, rough=0.85):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = rgb + (1,)
    b.inputs["Roughness"].default_value = rough
    return m


FOG = dict(color=(0.40, 0.43, 0.48), k=0.0 if "--clear" in argv else 0.00016, base=200.0, scale=160.0)


def fogify(m):
    nt = m.node_tree
    N_, L_ = nt.nodes, nt.links
    out = N_["Material Output"]
    bsdf = N_["Principled BSDF"]
    cam_ = N_.new("ShaderNodeCameraData")
    geo = N_.new("ShaderNodeNewGeometry")
    sep = N_.new("ShaderNodeSeparateXYZ")
    L_.new(geo.outputs["Position"], sep.inputs[0])
    # density multiplier: 1 + 2.5 * exp(-(z - base) / scale) for valley mist
    sub = N_.new("ShaderNodeMath"); sub.operation = "SUBTRACT"
    L_.new(sep.outputs["Z"], sub.inputs[0]); sub.inputs[1].default_value = FOG["base"]
    div = N_.new("ShaderNodeMath"); div.operation = "DIVIDE"
    L_.new(sub.outputs[0], div.inputs[0]); div.inputs[1].default_value = -FOG["scale"]
    ex = N_.new("ShaderNodeMath"); ex.operation = "EXPONENT"
    L_.new(div.outputs[0], ex.inputs[0])
    mn = N_.new("ShaderNodeMath"); mn.operation = "MINIMUM"
    L_.new(ex.outputs[0], mn.inputs[0]); mn.inputs[1].default_value = 3.0
    dens = N_.new("ShaderNodeMath"); dens.operation = "MULTIPLY_ADD"
    L_.new(mn.outputs[0], dens.inputs[0]); dens.inputs[1].default_value = 2.5; dens.inputs[2].default_value = 1.0
    dist = N_.new("ShaderNodeMath"); dist.operation = "MULTIPLY"
    L_.new(cam_.outputs["View Distance"], dist.inputs[0]); L_.new(dens.outputs[0], dist.inputs[1])
    kd = N_.new("ShaderNodeMath"); kd.operation = "MULTIPLY"
    L_.new(dist.outputs[0], kd.inputs[0]); kd.inputs[1].default_value = -FOG["k"]
    tr = N_.new("ShaderNodeMath"); tr.operation = "EXPONENT"
    L_.new(kd.outputs[0], tr.inputs[0])
    fac = N_.new("ShaderNodeMath"); fac.operation = "SUBTRACT"
    fac.inputs[0].default_value = 1.0; L_.new(tr.outputs[0], fac.inputs[1])
    em = N_.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = FOG["color"] + (1,)
    mixs = N_.new("ShaderNodeMixShader")
    L_.new(fac.outputs[0], mixs.inputs[0])
    L_.new(bsdf.outputs[0], mixs.inputs[1])
    L_.new(em.outputs[0], mixs.inputs[2])
    L_.new(mixs.outputs[0], out.inputs["Surface"])


mt = terrain_material()
land.data.materials.append(mt)
skirt.data.materials.append(mt)
far.data.materials.append(mt)
stone = flat_material("Stone", (0.16, 0.16, 0.165))
roof = flat_material("Roof", (0.06, 0.064, 0.075))
water = flat_material("Water", (0.02, 0.03, 0.035), 0.05)
for m_ in (mt, stone, roof, water):
    fogify(m_)

# water planes: lake and tarn, simple river ribbon
# one sheet over the lake, its south bay and the fens (pools show wherever the peat dips below it)
bpy.ops.mesh.primitive_plane_add(size=1, location=(1250, 210, W.LAKE["z"]))
lk = bpy.context.object
lk.scale = (1500, 820, 1)
lk.data.materials.append(water)
LW = W.LONG_WATER
bpy.ops.mesh.primitive_plane_add(size=1, location=(LW["c"][0], LW["c"][1], LW["z"]))
lw = bpy.context.object
lw.scale = (LW["r"][0] * 2.4, LW["r"][1] * 2.6, 1)
lw.rotation_euler = (0, 0, math.atan2(LW["axis"][1], LW["axis"][0]))
lw.data.materials.append(water)
bpy.ops.mesh.primitive_plane_add(size=1, location=(W.TARN["c"][0], W.TARN["c"][1], W.TARN["z"] - 0.5))
tk = bpy.context.object
tk.scale = (W.TARN["r"][0] * 2.2, W.TARN["r"][1] * 2.2, 1)
tk.data.materials.append(water)
# river ribbon; steep reaches (falls, cascades) get white foam
foam = flat_material("Foam", (0.62, 0.65, 0.68), 0.6)
fogify(foam)
rv, rf, rm = [], [], []
for chan in (W.RIVER, W.TRIB):
    base = len(rv)
    for k, (x, y, z, w, _) in enumerate(chan):
        if k + 1 < len(chan):
            dx, dy = chan[k + 1][0] - x, chan[k + 1][1] - y
        nlen = math.hypot(dx, dy)
        nx, ny = -dy / nlen, dx / nlen
        rv += [(x + nx * w, y + ny * w, z + 0.8), (x - nx * w, y - ny * w, z + 0.8)]
        if k:
            a = base + 2 * (k - 1)
            rf.append((a, a + 1, a + 3, a + 2))
            p0 = chan[k - 1]
            rm.append(1 if abs(p0[2] - z) / max(math.hypot(x - p0[0], y - p0[1]), 1) > 0.35 else 0)
me = bpy.data.meshes.new("River")
me.from_pydata(rv, [], rf)
me.materials.append(water)
me.materials.append(foam)
me.polygons.foreach_set("material_index", rm)
ob = bpy.data.objects.new("River", me)
scene.collection.objects.link(ob)

# ---------------------------------------------------------------- greybox
if not NO_BOXES:
    import concept_layout as Lay
    bpy.ops.mesh.primitive_cube_add(size=1)
    cube = bpy.context.object
    cube_mesh = cube.data
    bpy.data.objects.remove(cube)
    count = 0
    for b in Lay.BOXES:
        ob = bpy.data.objects.new(b["name"], cube_mesh)
        if "zc" in b:
            L, Wd, T = b["size"]
            ob.scale = (L, Wd, T)
            ob.location = (b["c"][0], b["c"][1], b["zc"])
            ob.rotation_euler = (0, -math.radians(b["pitch"]), math.radians(b["yaw"]))
        else:
            x, y = b["c"]
            sx_, sy_ = b["size"]
            z0, z1 = b["z"]
            if z0 == "ground":
                yaw = math.radians(b["yaw"])
                pts = [(x + c * sx_ / 2 * math.cos(yaw) - s * sy_ / 2 * math.sin(yaw),
                        y + c * sx_ / 2 * math.sin(yaw) + s * sy_ / 2 * math.cos(yaw))
                       for c in (-1, 0, 1) for s in (-1, 0, 1)]
                z0 = min(ground(px, py) for px, py in pts) - 1
            if z1 is None:
                z1 = ground(x, y) + 0.4
            ob.scale = (sx_, sy_, z1 - z0)
            ob.location = (x, y, (z0 + z1) / 2)
            ob.rotation_euler = (0, 0, math.radians(b["yaw"]))
        ob.material_slots  # noqa
        scene.collection.objects.link(ob)
        ob.data = cube_mesh
        ob.active_material = roof if b["name"].endswith(("_Roof", "Spire", "Fleche", "_Cap")) else stone
        count += 1
    # per-object material without duplicating the mesh
    for ob in scene.objects:
        if ob.data == cube_mesh and len(ob.material_slots):
            ob.material_slots[0].link = "OBJECT"
    for b in Lay.BOXES:
        ob = scene.objects.get(b["name"])
        if ob is not None:
            ob.material_slots[0].material = roof if b["name"].endswith(("_Roof", "Spire", "Fleche", "_Cap")) else stone
    print(f"{count} boxes")

# ---------------------------------------------------------------- light, sky, fog
world = bpy.data.worlds.new("World")
scene.world = world
world.use_nodes = True
wn = world.node_tree.nodes
wl = world.node_tree.links
bg = wn["Background"]
bg.inputs["Color"].default_value = (0.36, 0.39, 0.44, 1)
bg.inputs["Strength"].default_value = 0.8
vol = wn.new("ShaderNodeVolumePrincipled")
vol.inputs["Density"].default_value = 0.0011
vol.inputs["Color"].default_value = (0.62, 0.66, 0.72, 1)
vol.inputs["Anisotropy"].default_value = 0.2
if "--volume" in argv:
    wl.new(vol.outputs[0], wn["World Output"].inputs["Volume"])
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
sun.data.energy = 4.0
sun.data.angle = math.radians(25)
sun.data.color = (0.85, 0.9, 1.0)
sun.rotation_euler = (math.radians(62), 0, math.radians(-115))
scene.collection.objects.link(sun)

scene.render.engine = "BLENDER_EEVEE"
ee = scene.eevee
for attr, val in (("volumetric_end", 7000.0), ("volumetric_start", 1.0), ("volumetric_tile_size", "4"),
                  ("volumetric_samples", 48), ("taa_render_samples", 16), ("use_shadows", True)):
    try:
        setattr(ee, attr, val)
    except Exception as e:  # attribute names move between versions
        print("eevee", attr, e)
scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "None"
scene.view_settings.exposure = 0.9
scene.render.resolution_x = RES
scene.render.resolution_y = round(RES * 768 / 1376)
scene.render.image_settings.file_format = "PNG"

cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
scene.collection.objects.link(cam)
scene.camera = cam
cam.data.clip_start = 0.5
cam.data.clip_end = 40000
cam.data.sensor_fit = "HORIZONTAL"


def load_rgb(path):
    im = bpy.data.images.load(str(path))
    w, h = im.size
    a = np.array(im.pixels[:], np.float32).reshape(h, w, 4)[::-1, :, :3]
    bpy.data.images.remove(im)
    return a


for v in views:
    V = W.VIEWS[v]
    ex, ey, ez = V["eye"]
    if ez is None:
        ez = ground(ex, ey) + 1.7
    cam.location = (ex, ey, ez)
    yaw, pitch, fov = math.radians(V["yaw"]), math.radians(V["pitch"]), V["fov"]
    cam.rotation_euler = (math.pi / 2 + pitch, 0, yaw - math.pi / 2)
    cam.data.angle = math.radians(fov)
    cam.data.shift_y = V.get("shift", 0.0)
    scene.render.filepath = str(OUT / "views" / f"{v}.png")
    t1 = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"view {v} {time.time() - t1:.0f}s eye=({ex:.0f},{ey:.0f},{ez:.0f})")
    r = load_rgb(OUT / "views" / f"{v}.png")
    key = v if v in NAMES else v[:2]
    if key in NAMES:
        c = load_rgb(CONCEPT / f"{NAMES[key]}.jpg")
        c = img.resize(c, r.shape[1], r.shape[0])
        img.write_png(OUT / "compare" / f"{v}.png", np.concatenate([c, r], 1))
print(f"done in {time.time() - t0:.0f}s")
