"""Realism Step 3, stage testmap: L_HC_AssetTest (Specs/STEP3_ORGANIC_PALETTE.md, Order of work 1). Run by step3.py.
A 375 m cut of the Biome 1 landscape (loch beach of view 01 to the moor of view 02), standing where it stands in
HighCitadel_Biome1, so the layers, the Runtime Virtual Textures, the ground masks and the elevations are the real ones;
the Step 1 rig; the loch; and one cluster of every imported rock, dead wood and fern. Rebuilt from scratch each time."""
TEST = folder + '/L_HC_AssetTest'
if lib.does_asset_exist(TEST):
    assert levels.load_level(TEST)
    wp = u.WorldPartitionBlueprintLibrary; wp.load_actors([d.guid for d in wp.get_actor_descs()])
    keep = (u.WorldSettings, u.Brush, u.LevelScriptActor, getattr(u, 'WorldDataLayers', u.WorldSettings), getattr(u, 'WorldPartitionMiniMap', u.WorldSettings))
    old = [a for a in actors.get_all_level_actors() if not isinstance(a, keep)]
    if old: actors.destroy_actors(old)
else: assert levels.new_level(TEST, True)
world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
assert world.get_path_name().startswith(TEST + '.'), world.get_path_name()

# ---- ground: components 5 to 7 east, 13 to 15 south = x -375..0, y (north) -1000..-625
r = u.HCStep3Lib.make_patch(str(G), [l[0] for l in LAYERS], BIOME, 5, 13, 3, u.load_asset(BIOME + '/MI_HC_Landscape'))
log(('Test patch', r)); assert r.startswith('OK'), r
rvts = [u.load_asset(BIOME + '/' + n) for n in ('RVT_HC_Ground', 'RVT_HC_Height')]
for a in actors.get_all_level_actors():
    if isinstance(a, (u.Landscape, u.LandscapeStreamingProxy)): prop(a, 'runtime_virtual_textures', rvts); prop(a, 'is_spatially_loaded', False)
for t in rvts:   # the same volume as in the biome map, so a texel covers the same ground
    v = actors.spawn_actor_from_class(u.RuntimeVirtualTextureVolume, u.Vector(-100000, -100000, 0), u.Rotator())
    v.set_actor_scale3d(u.Vector(200000, 200000, 95000)); v.set_actor_label(t.get_name()); v.set_folder_path('HighCitadel/Landscape'); prop(v, 'is_spatially_loaded', False)
    prop(v.get_component_by_class(u.RuntimeVirtualTextureComponent), 'virtual_texture', t)
import array as _array
_h = _array.array('H'); _h.frombytes((G / 'land.r16').read_bytes())


def ground(x, y):
    c = min(max((x + 1000) * 1.008, 0), 2015.99); r = min(max((1000 - y) * 1.008, 0), 2015.99); i, j = int(c), int(r); f, g = c - i, r - j
    q = lambda a, b: _h[b * 2017 + a] * 1100 / 65536
    return (q(i, j) * (1 - f) + q(i + 1, j) * f) * (1 - g) + (q(i, j + 1) * (1 - f) + q(i + 1, j + 1) * f) * g


water = spawn(u.StaticMeshActor, 'TestLoch', (-187.5, -812.5, 60.), group='Landscape')
c = water.static_mesh_component; c.set_static_mesh(u.load_asset('/Engine/BasicShapes/Plane')); water.set_actor_scale3d(u.Vector(375, 375, 1))
c.set_material(0, u.load_asset(assets + '/M_LochWater')); c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION); prop(c, 'cast_shadow', False)

# ---- light: the Step 1 rig, unchanged
exec(compile((here / 'rig.py').read_text(encoding='utf-8-sig'), 'rig.py', 'exec'), globals())
spawn(u.PlayerStart, 'Start', (-44, -690, ground(-44, -690) + 1.2), u.Rotator(yaw=-130), 'Start')

# ---- one cluster per asset
rnd = random.Random(31)


def put(name, x, y, scale=1., yaw=None, sink=None, material=None, tilt=(0, 0), group='Assets'):
    m = MESHES[name]; mesh = u.load_asset(mesh_path(name)); z = ground(x, y)
    # Lie on the slope: tilt to the ground under the footprint.
    e = .6; nx, ny = (ground(x - e, y) - ground(x + e, y)) / (2 * e), (ground(x, y - e) - ground(x, y + e)) / (2 * e)
    yaw = rnd.uniform(0, 360) if yaw is None else yaw
    rot = u.MathLibrary.make_rot_from_zx(u.Vector(nx, -ny, 1.), u.MathLibrary.get_forward_vector(u.Rotator(yaw=yaw)))
    rot = u.MathLibrary.compose_rotators(u.Rotator(pitch=tilt[0], roll=tilt[1]), rot)
    a = spawn(u.StaticMeshActor, name[6:] + '_%03d' % len(placed), (x, y, z - (m['sink'] if sink is None else sink) * scale), rot, group)
    a.set_actor_scale3d(u.Vector(scale, scale, scale)); a.set_mobility(u.ComponentMobility.STATIC) if hasattr(a, 'set_mobility') else None
    c = a.static_mesh_component; c.set_static_mesh(mesh)
    if material: c.set_material(0, material)
    plant = m['slot'][0] == 'G'
    prop(a, 'is_spatially_loaded', True)
    if m['hulls'] == 0: c.set_collision_profile_name('NoCollision')
    else: c.set_collision_profile_name('BlockAll')
    if plant:
        prop(c, 'world_position_offset_disable_distance', 7000); prop(c, 'ld_max_draw_distance', 10000.); prop(c, 'visible_in_ray_tracing', False)
    elif m['slot'][0] == 'D': prop(c, 'ld_max_draw_distance', 15000.)
    placed.append((name, round(x, 1), round(y, 1), scale)); return a


placed = []
BASE = (-30., -668.)     # the moor beside the track of view 02
AT = lambda e, n: (BASE[0] + e, BASE[1] + n)
CLUSTERS = {}


def cluster(key, centre, items):
    CLUSTERS[key] = centre
    for name, de, dn, s, *rest in items: put(name, centre[0] + de, centre[1] + dn, s, *(rest or ()))


cluster('R3 boulder', AT(-6, -6), [('SM_HC_Boulder_Large', 0, 0, 1.5), ('SM_HC_Boulder_Large', 2.6, .8, .8), ('SM_HC_Boulder_Large', -1.9, 1.7, .45), ('SM_HC_Boulder_Large', 1.2, -2., .3)])
cluster('R4 moss rocks', AT(5, -7), [('SM_HC_Rock_Moss_A', 0, 0, 1.), ('SM_HC_Rock_Moss_B', 3.4, 1.2, .9), ('SM_HC_Rock_Moss_C', -2.8, 1.4, .8), ('SM_HC_Rock_Moss_D', 1.4, 3.2, 1.),
                                     ('SM_HC_Rock_Moss_E', -1.2, -3., .7), ('SM_HC_Rock_Moss_F', 3.8, -2.6, .6)])
cluster('R5 slabs', AT(-7, 9), [('SM_HC_Slab', -2.6, 0, .75, 150), ('SM_HC_Slab', -.4, .6, 1.05, 156), ('SM_HC_Slab', 2.0, .2, .9, 146), ('SM_HC_Slab', 4., 1., .6, 160)])
cluster('R1 cliff tall', AT(12, 10), [('SM_HC_Cliff_Tall', 0, 0, 1., 10, .5)])
cluster('R2 cliff ledge', AT(24, 6), [('SM_HC_Cliff_Ledge', 0, 0, 1., 15, 1.)])
cluster('D1 log', AT(-15, -3), [('SM_HC_Log', 0, 0, 1.), ('SM_HC_Log', 1.2, 2.4, .8)])
cluster('D3 stump', AT(-14, 5), [('SM_HC_Stump', 0, 0, 1.), ('SM_HC_Stump', 2.6, 1., .75)])
cluster('D4 branches', AT(-1, -14), [('SM_HC_BranchPile', 0, 0, 1.), ('SM_HC_BranchPile', 2.2, .7, .8)])
cluster('G3 fern', AT(10, -14), [('SM_HC_Fern_' + 'ABCD'[k % 4], rnd.uniform(-2.2, 2.2), rnd.uniform(-1.8, 1.8), rnd.uniform(.9, 1.5)) for k in range(22)])
drift = [u.load_asset(MATS + '/Instances/' + n) for n in ('MI_HC_Driftwood', 'MI_HC_Driftwood_Log', 'MI_HC_Driftwood_Branches')]
beach = (-304., -877.); CLUSTERS['D2 driftwood'] = beach
for name, de, dn, s, yaw, mat in (('SM_HC_Driftwood', 0, 0, 1.4, 20, 0), ('SM_HC_Driftwood', -2.4, 2.6, 1.8, 42, 0), ('SM_HC_Log', 3.2, 2.2, 1.1, 10, 1), ('SM_HC_BranchPile', -1.2, -2.2, .9, 70, 2),
                                  ('SM_HC_Driftwood', -6.2, .8, 1.2, -15, 0)):
    put(name, beach[0] + de, beach[1] + dn, s, yaw, None, drift[mat])
for name, de, dn, s in (('SM_HC_Boulder_Large', -9., 3., .7), ('SM_HC_Rock_Moss_C', -10.5, 5.2, .5)): put(name, beach[0] + de, beach[1] + dn, s)
(test_out / 'clusters.json').write_text(json.dumps({'clusters': CLUSTERS, 'placed': placed, 'ground': {k: round(ground(*v), 2) for k, v in CLUSTERS.items()}}, indent=1))
log(('Test map', len(placed), 'assets in', len(CLUSTERS), 'clusters', {k: round(ground(*v), 1) for k, v in CLUSTERS.items()}))
log(('Runtime grids', u.HCStep3Lib.configure_grids(12800, 25600, 'Trees_Cliffs', 25600, 51200)))
