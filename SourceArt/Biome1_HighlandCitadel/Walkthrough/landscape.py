"""Realism Step 2: the master landscape material (Docs/Biomes/Biome1_HighlandCitadel/Specs/STEP2_LANDSCAPE_MATERIAL.md).
run.ps1 landscape, with HC_LAND = the stages, comma separated:
  export    the final heights of the map -> Saved/HighCitadel/Ground/land.r16
            (then, outside Unreal: fetch_ground.py, ground_layers.py, pack_ground.py)
  textures  the packed layer textures, the macro noise and the ground masks
  weights   layer infos with their physical materials, and the weightmaps into the landscape
  material  MF_HC_LandscapeLayer, M_Landscape_Master, MI_HC_Landscape, M_HC_FarGround, the Runtime
            Virtual Textures and their volumes; assigns them (M_Fell leaves the landscape)
  grade     MPC_HC_Grade from grade.py (rock and ground brightness, tint, wetness)
  retire    deletes the M_Fell asset, if nothing refers to it any more
  patch     a local change of the finished ground: the window in Ground/patch (moor_banks.py) goes into the few landscape tiles it
            touches, and plants, stones and whatever else stands there move with it. Run it alone, with HC_SKIP_CHECK=1, then check
  verify    traces the landscape at points of every layer and checks the physical material (footsteps)
Shared assets: Content/Environment/Shared/Landscape. Biome 1: Content/Maps/Biome1_HighlandCitadel/Landscape."""
G = out / 'Ground'
G.mkdir(exist_ok=True)
STAGES = [s.strip() for s in os.environ.get('HC_LAND', 'textures,weights,material,verify').split(',') if s.strip()]
SHARED = '/Game/Environment/Shared/Landscape'
BIOME = folder + '/Landscape'
SETS = here.parent / 'Textures/PolyHavenGround'
# layer: Poly Haven set, physical material, near and far tile (m), target mean albedo (linear, from the
# colours ground.hlsl gave that surface), desaturation, roughness scale, normal strength, AO strength,
# two-plane projection on steep faces, random tiling
LAYERS = [
    ('Rock',    'rock_face_03',          'PM_Rock',   4.0, 20., (.066, .073, .085), .80, 1.0, 1.2, 1., 1, 1),
    ('Scree',   'gravel_stones',         'PM_Gravel', 2.5, 12., (.078, .084, .093), .75, 1.0, 1.0, .8, 0, 0),
    ('Turf',    'sparse_grass',          'PM_Grass',  3.0, 15., (.120, .080, .037), .45, .95, 1.2, 1., 0, 1),
    ('Forest',  'forest_ground_04',      'PM_Dirt',   3.0, 15., (.064, .058, .048), .50, 1.0, 1.0, 1., 0, 0),
    ('Mud',     'brown_mud_02',          'PM_Mud',    2.5, 12., (.050, .040, .032), .30, .95, 1.0, 1., 0, 0),
    ('Snow',    'snow_02',               'PM_Snow',   3.0, 15., (.470, .510, .560), .50, .90, 0.8, .3, 0, 0),
    ('Shingle', 'river_small_rocks',     'PM_Gravel', 2.0, 10., (.105, .110, .112), .75, .85, 1.0, .8, 0, 0),
    ('Cobble',  'cobblestone_floor_001', 'PM_Cobble', 2.4, 10., (.090, .094, .105), .60, .90, 1.0, 0., 0, 0),  # its AO map is black
]
LUM = (.3, .59, .11)


def ensure_dir(path):
    if not lib.does_directory_exist(path): lib.make_directory(path)


def tint_for(sid, target, desat):
    m = json.loads((G / 'tex/means.json').read_text())[sid]['albedo']
    l = sum(a * b for a, b in zip(m, LUM))
    return tuple(t / max(v + (l - v) * desat, 1e-3) for t, v in zip(target, m))


def import_texture(path, dest, name, srgb, compression, clamp=False):
    if dest.startswith(SHARED) and lib.does_asset_exist(dest + '/' + name) and not os.environ.get('HC_FORCE'): return u.load_asset(dest + '/' + name)
    task = u.AssetImportTask()
    task.filename = str(path); task.destination_path = dest; task.destination_name = name
    task.automated = True; task.save = False; task.replace_existing = True
    tools.import_asset_tasks([task])
    t = u.load_asset(dest + '/' + name); assert t, name
    prop(t, 'virtual_texture_streaming', False)
    prop(t, 'srgb', srgb); prop(t, 'compression_settings', compression)
    if clamp:
        prop(t, 'address_x', u.TextureAddress.TA_CLAMP); prop(t, 'address_y', u.TextureAddress.TA_CLAMP)
    lib.save_loaded_asset(t, False)
    log(('Texture', name, t.blueprint_get_size_x(), t.blueprint_get_size_y(), str(compression)))
    return t


def asset(path, cls, factory):
    if lib.does_asset_exist(path): return u.load_asset(path)
    home, name = path.rsplit('/', 1); ensure_dir(home)
    a = tools.create_asset(name, home, cls, factory); assert a, path
    return a


def clear(owner):
    """Empty a material or function graph. One delete-all call can leave nodes behind on a rebuild."""
    fn = isinstance(owner, u.MaterialFunction)
    count = M.get_num_material_expressions_in_function if fn else M.get_num_material_expressions
    for _ in range(20):
        if count(owner) == 0: return
        (M.delete_all_material_expressions_in_function if fn else M.delete_all_material_expressions)(owner)
    assert count(owner) == 0, (owner.get_name(), count(owner), 'expressions left')


class Graph:
    """Expression helpers for a material or a material function."""
    def __init__(self, owner): self.o = owner; self.fn = isinstance(owner, u.MaterialFunction)
    def node(self, cls, x=0, y=0, **props):
        n = (M.create_material_expression_in_function if self.fn else M.create_material_expression)(self.o, cls, x, y)
        for k, v in props.items(): prop(n, k, v)
        return n
    def link(self, src, pin, dst, name):
        assert M.connect_material_expressions(src, pin, dst, name), (src.get_name(), pin, dst.get_name(), name)
    def custom(self, code, kind, inputs, extra=(), x=0, y=0, desc=''):
        n = self.node(u.MaterialExpressionCustom, x, y, output_type=kind, code=code, description=desc)
        ins = []
        for key, src, pin in inputs:
            i = u.CustomInput(); prop(i, 'input_name', key); ins.append(i)
        prop(n, 'inputs', ins)
        outs = []
        for key, k in extra:
            o = u.CustomOutput(); prop(o, 'output_name', key); prop(o, 'output_type', k); outs.append(o)
        if outs: prop(n, 'additional_outputs', outs)
        for key, src, pin in inputs: self.link(src, pin, n, key)
        return n
    def scalar(self, name, value, group, x=0, y=0):
        return self.node(u.MaterialExpressionScalarParameter, x, y, parameter_name=name, default_value=float(value), group=group)
    def vector(self, name, value, group, x=0, y=0):
        c = u.LinearColor(*[float(v) for v in (tuple(value) + (0.,) * 4)[:4]])
        return self.node(u.MaterialExpressionVectorParameter, x, y, parameter_name=name, default_value=c, group=group)
    def grade(self, name, x=0, y=0):
        n = self.node(u.MaterialExpressionCollectionParameter, x, y, collection=u.load_asset(assets + '/Rig/MPC_HC_Grade'))
        prop(n, 'parameter_name', name); return n


F1, F2, F3, F4 = [getattr(u.CustomMaterialOutputType, 'CMOT_FLOAT%d' % i) for i in (1, 2, 3, 4)]
TC = u.TextureCompressionSettings
ST = u.MaterialSamplerType


def layer_function():
    fn = asset(SHARED + '/MF_HC_LandscapeLayer', u.MaterialFunction, u.MaterialFunctionFactoryNew())
    clear(fn)
    prop(fn, 'description', 'One landscape layer: near and far tile, random tiling, two-plane projection on steep faces.')
    prop(fn, 'expose_to_library', True)
    g = Graph(fn); T = u.FunctionInputType
    kinds = [('D', T.FUNCTION_INPUT_TEXTURE2D), ('N', T.FUNCTION_INPUT_TEXTURE2D), ('M', T.FUNCTION_INPUT_TEXTURE2D),
             ('P', T.FUNCTION_INPUT_VECTOR3), ('Ng', T.FUNCTION_INPUT_VECTOR3), ('Tile', T.FUNCTION_INPUT_VECTOR2),
             ('NearAmt', T.FUNCTION_INPUT_SCALAR), ('Vary', T.FUNCTION_INPUT_SCALAR), ('Mode', T.FUNCTION_INPUT_VECTOR2),
             ('Active', T.FUNCTION_INPUT_SCALAR), ('Tint', T.FUNCTION_INPUT_VECTOR3), ('Adjust', T.FUNCTION_INPUT_VECTOR4)]
    ins = []
    for i, (name, kind) in enumerate(kinds):
        n = g.node(u.MaterialExpressionFunctionInput, -700, i * 90, input_name=name, input_type=kind, sort_priority=i)
        if name in 'DNM':   # the function's own preview needs a texture on each texture input
            st = {'D': ST.SAMPLERTYPE_COLOR, 'N': ST.SAMPLERTYPE_NORMAL, 'M': ST.SAMPLERTYPE_MASKS}[name]
            g.link(g.node(u.MaterialExpressionTextureObject, -950, i * 90, sampler_type=st, texture=u.load_asset('%s/Textures/T_PH_%s_%s' % (SHARED, LAYERS[0][1], name))), '', n, 'Preview')
        ins.append((name, n, ''))
    c = g.custom((here / 'ground_layer.hlsl').read_text(encoding='utf-8'), F4, ins, (('NR', F4), ('AO', F1)), -250, 300, 'Landscape layer')
    for i, (name, pin) in enumerate((('AlbedoHeight', ''), ('NormalRough', 'NR'), ('AO', 'AO'))):
        o = g.node(u.MaterialExpressionFunctionOutput, 150, 200 + i * 120, output_name=name, sort_priority=i)
        g.link(c, pin, o, '')
    M.update_material_function(fn, None)
    lib.save_loaded_asset(fn, False)
    return fn


def master_material(fn, rvt):
    mat = asset(SHARED + '/M_Landscape_Master', u.Material, u.MaterialFactoryNew())
    clear(mat)
    prop(mat, 'tangent_space_normal', False)
    g = Graph(mat)
    macro = u.load_asset(SHARED + '/T_HC_Macro')
    wp = g.node(u.MaterialExpressionWorldPosition, -2600, 0)
    ng = g.node(u.MaterialExpressionVertexNormalWS, -2600, 150)
    eye = g.node(u.MaterialExpressionCameraPositionWS, -2600, 300)
    def world_sample(name, tex, code, y, inputs):
        uv = g.custom(code, F2, inputs, (), -2300, y)
        s = g.node(u.MaterialExpressionTextureSampleParameter2D, -2000, y, parameter_name=name, texture=tex,
                   sampler_type=ST.SAMPLERTYPE_MASKS, group='Shared', sampler_source=u.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS)
        g.link(uv, '', s, 'UVs'); return s
    m40 = world_sample('Macro', macro, 'return P.xy*.01/Size;', -900, [('P', wp, ''), ('Size', g.scalar('Macro size small (m)', 40, 'Macro', -2600, -900), '')])
    m170 = world_sample('Macro', macro, 'return P.xy*.01/Size;', -600, [('P', wp, ''), ('Size', g.scalar('Macro size large (m)', 170, 'Macro', -2600, -600), '')])
    detail = world_sample('Macro', macro, 'return P.xy*.01/Size;', -1200, [('P', wp, ''), ('Size', g.scalar('Detail noise size (m)', 9, 'Macro', -2600, -1200), '')])
    # The mask covers the landscape from the corner Origin over Extent metres; the wrap never shows inside it.
    masks = world_sample('Ground masks', macro, 'return (P.xy*.01-Origin.xy)/Extent;', -300,
                         [('P', wp, ''), ('Origin', g.vector('Mask origin (m)', (-1000, -1000, 0), 'Shared', -2600, -300), ''),
                          ('Extent', g.scalar('Mask extent (m)', 2000, 'Shared', -2600, -200), '')])
    # Distance only, never a place: the camera decides detail, not looks (realism rule 1).
    near = g.custom('return 1.-smoothstep(A,B,length(P-Eye)*.01);', F1, [('P', wp, ''), ('Eye', eye, ''),
                    ('A', g.scalar('Near tile until (m)', 15, 'Distance', -2600, 420), ''), ('B', g.scalar('Far tile from (m)', 60, 'Distance', -2600, 500), '')], (), -2300, 420)
    far = g.custom('float d=length(P-Eye)*.01;return On*smoothstep(A,A*1.5,d)*smoothstep(.788,.848,normalize(Ng).z);', F1,
                   [('P', wp, ''), ('Eye', eye, ''), ('Ng', ng, ''), ('On', g.scalar('Read virtual texture', 1, 'Distance', -2600, 680), ''),
                    ('A', g.scalar('Virtual texture from (m)', 30, 'Distance', -2600, 600), '')], (), -2300, 600)
    def vt_replace(src, value, y):   # the value used while the landscape draws into the virtual texture
        n = g.node(u.MaterialExpressionRuntimeVirtualTextureReplace, -1950, y)
        k = g.node(u.MaterialExpressionConstant, -2100, y + 80, r=value)
        g.link(src, '', n, 'Default'); g.link(k, '', n, 'VirtualTextureOutput'); return n
    near = vt_replace(near, .35, 420); far = vt_replace(far, 0., 600)
    active = g.custom('return Far<.999?1.:0.;', F1, [('Far', far, '')], (), -1750, 600)
    blend = []
    for i, (name, sid, pm, tn, tf, target, desat, rough, bump, ao, planes, rand) in enumerate(LAYERS):
        y = i * 520 - 1500; grp = '%02d %s' % (i + 1, name)
        tex = [g.node(u.MaterialExpressionTextureObjectParameter, -1700, y + k * 60, parameter_name='%s %s' % (name, s), group=grp,
                      texture=u.load_asset('%s/Textures/T_PH_%s_%s' % (SHARED, sid, s)), sampler_type=st)
               for k, (s, st) in enumerate((('D', ST.SAMPLERTYPE_COLOR), ('N', ST.SAMPLERTYPE_NORMAL), ('M', ST.SAMPLERTYPE_MASKS)))]
        tile = g.custom('return V.xy;', F2, [('V', g.vector(name + ' tile near, far (m)', (tn, tf), grp, -1700, y + 200), '')], (), -1450, y + 200)
        mode = g.custom('return V.xy;', F2, [('V', g.vector(name + ' projection, random', (planes, rand), grp, -1700, y + 280), '')], (), -1450, y + 280)
        tint = g.vector(name + ' tint', tint_for(sid, target, desat), grp, -1700, y + 360)
        adj = g.custom('return float4(V.rgb,A);', F4, [('V', g.vector(name + ' desaturate, rough, bump', (desat, rough, bump), grp, -1700, y + 420), ''),
                       ('A', g.scalar(name + ' AO', ao, grp, -1700, y + 480), '')], (), -1450, y + 400)
        call = g.node(u.MaterialExpressionMaterialFunctionCall, -1100, y, material_function=fn)
        for pin, src, sp in (('D', tex[0], ''), ('N', tex[1], ''), ('M', tex[2], ''), ('P', wp, ''), ('Ng', ng, ''), ('Tile', tile, ''),
                             ('NearAmt', near, ''), ('Vary', m40, 'G'), ('Mode', mode, ''), ('Active', active, ''), ('Tint', tint, ''), ('Adjust', adj, '')):
            g.link(src, sp, call, pin)
        w = g.node(u.MaterialExpressionLandscapeLayerSample, -1100, y + 330, parameter_name=name)
        blend += [('W%d' % i, w, ''), ('A%d' % i, call, 'AlbedoHeight'), ('B%d' % i, call, 'NormalRough'), ('C%d' % i, call, 'AO')]
    s = g.node(u.MaterialExpressionRuntimeVirtualTextureSampleParameter, -1100, 2800, parameter_name='Ground RVT', group='Distance', virtual_texture=rvt,
               material_type=u.RuntimeVirtualTextureMaterialType.BASE_COLOR_NORMAL_ROUGHNESS)
    def rvt_pin(pin, y):
        n = g.node(u.MaterialExpressionRuntimeVirtualTextureReplace, -800, y)
        z = g.node(u.MaterialExpressionConstant3Vector, -950, y + 60, constant=u.LinearColor(0, 0, 1)) if pin != 'Roughness' else g.node(u.MaterialExpressionConstant, -950, y + 60, r=.8)
        g.link(s, pin, n, 'Default'); g.link(z, '', n, 'VirtualTextureOutput'); return n
    blend += [('RVTColor', rvt_pin('BaseColor', 2700), ''), ('RVTNormal', rvt_pin('Normal', 2850), ''), ('RVTRough', rvt_pin('Roughness', 3000), ''),
              ('FarMix', far, ''), ('Ng', ng, ''), ('Masks', masks, ''), ('MacroA', m40, 'R'), ('MacroB', m170, 'R'), ('DetailA', detail, 'A'), ('DetailB', detail, 'B'),
              ('TurfPatch', g.scalar('Turf patch contrast', .35, '03 Turf', -1100, 3080), ''),
              ('TrackWater', g.scalar('Track water level', .46, '05 Mud', -1100, 3000), ''),
              ('MacroAmt', g.scalar('Macro strength', .15, 'Macro', -1100, 3150), ''), ('HeightDepth', g.scalar('Height blend depth', .25, 'Shared', -1100, 3230), '')]
    ht = g.custom('return V.rgb;', F3, [('V', g.vector('Turf heather tint', (.85, .56, .80), '03 Turf', -1100, 3040), '')], (), -900, 3040)
    blend.append(('HeatherTint', ht, ''))
    for k, n in enumerate(('Wetness', 'GroundDesat', 'GroundBright', 'RockDesat', 'RockBright', 'GroundTint', 'RockTint')):
        src = g.grade(n, -1100, 3320 + k * 80)
        if n.endswith('Tint'): src = g.custom('return V.rgb;', F3, [('V', src, '')], (), -900, 3320 + k * 80)
        blend.append((n, src, ''))
    b = g.custom((here / 'ground_blend.hlsl').read_text(encoding='utf-8'), F3, blend, (('NormalOut', F3), ('RoughOut', F1), ('AOOut', F1)), -300, 400, 'Landscape blend')
    for pin, p in (('', u.MaterialProperty.MP_BASE_COLOR), ('NormalOut', u.MaterialProperty.MP_NORMAL), ('RoughOut', u.MaterialProperty.MP_ROUGHNESS),
                   ('AOOut', u.MaterialProperty.MP_AMBIENT_OCCLUSION)):
        assert M.connect_material_property(b, pin, p), pin
    o = g.node(u.MaterialExpressionRuntimeVirtualTextureOutput, 100, 900)
    z = g.custom('return P.z;', F1, [('P', wp, '')], (), -300, 1100)
    for pin, src, dst in (('', b, 'BaseColor'), ('NormalOut', b, 'Normal'), ('RoughOut', b, 'Roughness'), ('', z, 'WorldHeight')): g.link(src, pin, o, dst)
    M.recompile_material(mat); lib.save_loaded_asset(mat, False)
    return mat


def far_material():
    mat = asset(BIOME + '/M_HC_FarGround', u.Material, u.MaterialFactoryNew())
    clear(mat)
    g = Graph(mat); row = {l[0]: l for l in LAYERS}
    ins = [('P', g.node(u.MaterialExpressionWorldPosition, -900, 0), ''), ('Ng', g.node(u.MaterialExpressionVertexNormalWS, -900, 120), ''),
           ('Macro', g.node(u.MaterialExpressionTextureObject, -900, 240, texture=u.load_asset(SHARED + '/T_HC_Macro'), sampler_type=ST.SAMPLERTYPE_MASKS), '')]
    for k, name in enumerate(('Rock', 'Turf', 'Snow')):
        ins.append((name, g.node(u.MaterialExpressionTextureObject, -900, 360 + k * 120, sampler_type=ST.SAMPLERTYPE_COLOR,
                                 texture=u.load_asset('%s/Textures/T_PH_%s_D' % (SHARED, row[name][1]))), ''))
        t = tint_for(row[name][1], row[name][5], .75 if name != 'Snow' else 0.)
        ins.append((name + 'Col', g.node(u.MaterialExpressionConstant3Vector, -900, 720 + k * 120, constant=u.LinearColor(*t)), ''))
    for k, n in enumerate(('RockDesat', 'RockBright', 'RockTint')):
        src = g.grade(n, -900, 1100 + k * 90)
        if n == 'RockTint': src = g.custom('return V.rgb;', F3, [('V', src, '')], (), -700, 1100 + k * 90)
        ins.append((n, src, ''))
    c = g.custom((here / 'ground_far.hlsl').read_text(encoding='utf-8'), F3, ins, (('RoughOut', F1),), -400, 200, 'Far ground')
    assert M.connect_material_property(c, '', u.MaterialProperty.MP_BASE_COLOR)
    assert M.connect_material_property(c, 'RoughOut', u.MaterialProperty.MP_ROUGHNESS)
    M.recompile_material(mat); lib.save_loaded_asset(mat, False)
    return mat


if 'export' in STAGES:
    r = u.HCGroundLib.export_heights(str(G / 'land.r16')); log(('Export heights', r)); assert r == 'OK', r

if 'textures' in STAGES:
    ensure_dir(SHARED + '/Textures'); ensure_dir(BIOME)
    for l in LAYERS:
        sid = l[1]
        import_texture(G / 'tex' / ('T_PH_%s_D.png' % sid), SHARED + '/Textures', 'T_PH_%s_D' % sid, True, TC.TC_BC7)
        import_texture(SETS / sid / (sid + '_nor_dx_2k.jpg'), SHARED + '/Textures', 'T_PH_%s_N' % sid, False, TC.TC_NORMALMAP)
        import_texture(SETS / sid / (sid + '_arm_2k.jpg'), SHARED + '/Textures', 'T_PH_%s_M' % sid, False, TC.TC_MASKS)
    import_texture(G / 'tex/T_HC_Macro.png', SHARED, 'T_HC_Macro', False, TC.TC_MASKS)
    import_texture(G / 'masks.png', BIOME, 'T_HC_GroundMasks', False, TC.TC_MASKS, clamp=True)

if 'weights' in STAGES:
    ensure_dir(BIOME)
    r = u.HCGroundLib.apply_weights(str(G / 'weights'), [l[0] for l in LAYERS], ['/Game/Physics/%s.%s' % (l[2], l[2]) for l in LAYERS], BIOME)
    log(('Weights', r)); assert r.startswith('OK'), r
    land, = [a for a in actors.get_all_level_actors() if isinstance(a, u.Landscape) and not isinstance(a, u.LandscapeStreamingProxy)]
    land.delete_unused_layers()   # the merge leaves empty channels in some components; each costs a permutation
    rep = [c.split(':')[1] for c in u.HCGroundLib.layer_report().strip(';').split(';')]
    hist = {}
    for c in rep: k = len([x for x in c.split('+') if x]); hist[k] = hist.get(k, 0) + 1
    log(('Layers per component', dict(sorted(hist.items())), 'components with 4 or fewer', sum(v for k, v in hist.items() if k <= 4), 'combinations', len(set(rep))))
    for l in LAYERS: lib.save_asset(BIOME + '/LI_HC_' + l[0], False)

if 'material' in STAGES:
    T = u.RuntimeVirtualTextureMaterialType
    rvts = {}
    # 2^7 tiles of 256 texels over 2 km: 6.1 cm per texel; the height at 24 cm (the heightfield is 99 cm).
    for name, kind, tiles in (('RVT_HC_Ground', T.BASE_COLOR_NORMAL_ROUGHNESS, 7), ('RVT_HC_Height', T.WORLD_HEIGHT, 5)):
        t = asset(BIOME + '/' + name, u.RuntimeVirtualTexture, u.RuntimeVirtualTextureFactory())
        prop(t, 'material_type', kind); prop(t, 'tile_count', tiles); prop(t, 'tile_size', 2)
        lib.save_loaded_asset(t, False); rvts[name] = t
    fn = layer_function()
    mat = master_material(fn, rvts['RVT_HC_Ground'])
    mi = asset(BIOME + '/MI_HC_Landscape', u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew())
    M.set_material_instance_parent(mi, mat)
    M.clear_all_material_instance_parameters(mi)
    for name, sid, *_ in LAYERS:
        for s in 'DNM': M.set_material_instance_texture_parameter_value(mi, '%s %s' % (name, s), u.load_asset('%s/Textures/T_PH_%s_%s' % (SHARED, sid, s)))
    M.set_material_instance_texture_parameter_value(mi, 'Ground masks', u.load_asset(BIOME + '/T_HC_GroundMasks'))
    M.set_material_instance_runtime_virtual_texture_parameter_value(mi, 'Ground RVT', rvts['RVT_HC_Ground'])
    M.update_material_instance(mi); lib.save_loaded_asset(mi, False)
    for a in [a for a in actors.get_all_level_actors() if isinstance(a, u.RuntimeVirtualTextureVolume)]:
        if a.get_actor_label() in rvts: actors.destroy_actor(a)
    for name, t in rvts.items():
        # The volume is the unit box at its transform: the whole landscape, z 0 to 950 m.
        v = actors.spawn_actor_from_class(u.RuntimeVirtualTextureVolume, u.Vector(-100000, -100000, 0), u.Rotator())
        v.set_actor_scale3d(u.Vector(200000, 200000, 95000))
        v.set_actor_label(name); v.set_folder_path('HighCitadel/Landscape'); prop(v, 'is_spatially_loaded', False)
        c = v.get_component_by_class(u.RuntimeVirtualTextureComponent); prop(c, 'virtual_texture', t)
        log(('RVT volume', name, str(v.get_actor_bounds(False))))
    n = 0
    for a in actors.get_all_level_actors():
        if isinstance(a, (u.Landscape, u.LandscapeStreamingProxy)):
            a.modify(); prop(a, 'landscape_material', mi); prop(a, 'runtime_virtual_textures', list(rvts.values())); n += 1
    farm = far_material()
    for a in actors.get_all_level_actors():
        if a.get_actor_label() in ('HCW_SM_NorthernRanges', 'HCW_SM_WestHorns'):
            a.modify(); a.static_mesh_component.modify(); a.static_mesh_component.set_material(0, farm); log(('Far material', a.get_actor_label()))
    log(('Landscape material', mi.get_path_name(), 'landscape actors', n))

if 'grade' in STAGES:
    exec(compile((here / 'grade.py').read_text(encoding='utf-8'), 'grade.py', 'exec'), globals())

if 'retire' in STAGES:
    fell = assets + '/M_Fell'
    reg = u.AssetRegistryHelpers.get_asset_registry(); reg.wait_for_completion()
    refs = [str(r) for r in lib.find_package_referencers_for_asset(fell, True)]
    assert not refs, ('M_Fell is still used', refs[:5])
    if lib.does_asset_exist(fell): assert lib.delete_asset(fell), fell
    log(('Retired asset', fell, 'exists', lib.does_asset_exist(fell)))

if 'patch' in STAGES:
    import array
    P = G / 'patch'; W = json.loads((P / 'patch.json').read_text()); x0, y0, x1, y1 = (W[k] for k in ('x0', 'y0', 'x1', 'y1')); wide, high = x1 - x0 + 1, y1 - y0 + 1; size = 2017
    whole = array.array('H', (G / 'land.r16').read_bytes()); new = array.array('H', (P / 'heights.r16').read_bytes()); assert len(whole) == size * size and len(new) == wide * high
    sunk = [(whole[(y0 + j) * size + x0 + i] - new[j * wide + i]) * 1100. / 65536 for j in range(high) for i in range(wide)]

    def drop(p):
        """How far the ground sinks below this point (cm)."""
        c, r = (p.x + 100000) * .01008 - x0, (p.y + 100000) * .01008 - y0; i, j = math.floor(c), math.floor(r); a, b = c - i, r - j
        if not (0 <= i < wide - 1 and 0 <= j < high - 1): return 0.
        k = j * wide + i; return 100 * ((sunk[k] * (1 - a) + sunk[k + 1] * a) * (1 - b) + (sunk[k + wide] * (1 - a) + sunk[k + wide + 1] * a) * b)
    near = lambda o, e: o.x + e.x > x0 * 99.206 - 100000 and o.x - e.x < x1 * 99.206 - 100000 and o.y + e.y > y0 * 99.206 - 100000 and o.y - e.y < y1 * 99.206 - 100000
    r = u.HCPolishLib.patch_landscape(str(P), x0, y0, x1, y1, W['layers'], BIOME); log(('Patch', r)); assert r.startswith('OK'), r
    tiles = r.split('changed:')[1].split(); assert len(tiles) == len(W['tiles']), ('other landscape tiles would be saved too', tiles, W['tiles'])
    moved = {}; alone = []; SAVE_ONLY = {a.get_package().get_name() for a in actors.get_all_level_actors() if isinstance(a, u.LandscapeStreamingProxy) and {a.get_name(), a.get_actor_label()} & set(tiles)}     # for editor.py
    assert len(SAVE_ONLY) == len(tiles), (tiles, SAVE_ONLY)
    for a in actors.get_all_level_actors():
        if isinstance(a, (u.LandscapeProxy, u.Volume, u.PCGVolume, u.CameraActor)): continue
        if isinstance(a, u.PCGPartitionActor):
            for c in a.get_components_by_class(u.InstancedStaticMeshComponent):
                if not c.static_mesh or not c.get_instance_count() or not near(*u.SystemLibrary.get_component_bounds(c)[:2]): continue
                todo = []
                for i in range(c.get_instance_count()):
                    t = c.get_instance_transform(i, True); t = t[1] if isinstance(t, tuple) else t; d = drop(t.translation)
                    if abs(d) > 1.: t.translation.z -= d; todo.append((i, t, d))
                if todo: a.modify(); c.modify(); SAVE_ONLY.add(a.get_package().get_name())
                for k, (i, t, d) in enumerate(todo): assert c.update_instance_transform(i, t, True, k == len(todo) - 1, True)
                if todo: n = c.static_mesh.get_name(); q = moved.setdefault(n, [0, 0.]); q[0] += len(todo); q[1] = max(q[1], round(max(d for i, t, d in todo) / 100, 1))
        else:
            d = drop(a.get_actor_location())
            if abs(d) > 1. and a.get_components_by_class(u.PrimitiveComponent): a.modify(); a.set_actor_location(a.get_actor_location() - u.Vector(0, 0, d), False, True); SAVE_ONLY.add(a.get_package().get_name()); alone.append((a.get_actor_label(), round(d / 100, 2)))
    log(('Moved with the ground: instances and the deepest (m)', moved, 'single actors', alone))
    for l in LAYERS:                                                     # the files say again what stands in the map
        f = G / 'weights' / (l[0] + '.raw'); b = bytearray(f.read_bytes()); w = (P / (l[0] + '.raw')).read_bytes()
        for j in range(high): b[(y0 + j) * size + x0:(y0 + j) * size + x1 + 1] = w[j * wide:(j + 1) * wide]
        f.write_bytes(bytes(b))
    r = u.HCGroundLib.export_heights(str(G / 'land.r16')); assert r == 'OK', r; now = array.array('H', (G / 'land.r16').read_bytes()); want = array.array('H', (P / 'land_after.r16').read_bytes())
    log(('Heights in the map against the plan, most steps of 1.7 cm apart', max(abs(a - b) for a, b in zip(now, want))))

if 'verify' in STAGES:
    # The physical material in the cooked collision (what the game's footstep trace returns) at vertices
    # where one layer holds over 200 of 255. The landscape has no separate simple shape: this one serves both
    # simple and complex traces. Editor traces hit an editor-only shape without materials.
    (G / 'layers_engine.txt').write_text(u.HCGroundLib.layer_report())
    size = 2017; bad = []
    for l in LAYERS:
        w = (G / 'weights' / (l[0] + '.raw')).read_bytes()
        spots = [i for i in range(0, size * size, 97) if w[i] > 200]
        random.Random(3).shuffle(spots); spots = spots[:200]
        pts = [u.Vector(-100000 + (i % size) * 200000 / 2016 + 9, -100000 + (i // size) * 200000 / 2016 + 9, 0) for i in spots]
        got = {}
        for name in u.HCGroundLib.surface_at(pts, False): got[name] = got.get(name, 0) + 1
        right = got.get(l[2], 0)
        log(('Footsteps', l[0], 'expected', l[2], 'right', right, 'of', len(pts), got))
        if right < .9 * len(pts): bad.append(l[0])
    log(('Footstep check', 'FAILED ' + str(bad) if bad else 'all layers right'))
