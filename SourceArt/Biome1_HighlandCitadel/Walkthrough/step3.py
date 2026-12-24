"""Realism Step 3: the organic palette (Docs/Biomes/Biome1_HighlandCitadel/Specs/STEP3_ORGANIC_PALETTE.md).
run.ps1 step3, with HC_STEP3 = the stages, comma separated:
  import     textures and meshes from SourceArt/Environment/Shared (after fetch_models.py and prepare_models.py)
  materials  M_HC_Rock, M_HC_Bark, M_HC_Foliage and one instance per asset; assigns them
  report     size, pivot, triangles, Nanite, hulls and material of every mesh -> Saved/HighCitadel/Step3_AssetTest/meshes.json
Later stages live in their own files: step3b_kit.py (the Fab part), step3_test.py (the test map), step3_pcg.py (graphs, tables, runtime grids),
step3c.py (heroes of 01 and 06, the cliff walk, HLOD).
Shared assets: Content/Environment/Shared/{Rocks,DeadWood,GroundCover,Materials} (CC0, in Git) and Content/Environment/Shared/Fab
(everything made from a Fab pack; Git ignores it, because the repository is public)."""
os.environ['HC_LAND'] = 'none'
exec(compile((here / 'landscape.py').read_text(encoding='utf-8-sig'), 'landscape.py', 'exec'), globals())   # its helpers: Graph, asset, clear ...
S3 = [s.strip() for s in os.environ.get('HC_STEP3', 'import,materials,report').split(',') if s.strip()]
SRC = here.parents[1] / 'Environment/Shared'
ENV = '/Game/Environment/Shared'
MATS = ENV + '/Materials'
FAB = ENV + '/Fab'                                                # made from Fab packs: never in Git
HLOD = folder + '/PCG/HLOD_HC_TreesCliffs'
test_out = out / 'Step3_AssetTest'; test_out.mkdir(exist_ok=True)
OWN = json.loads((SRC / 'Meshes/meshes.json').read_text())      # the Poly Haven scans of prepare_models.py
MESHES = dict(OWN)                                                # and, from step3b_kit.py, the Fab part of the palette
_kit = SRC / 'Meshes/kit_meshes.json'
if _kit.exists(): MESHES.update(json.loads(_kit.read_text()))
sme = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
FAMILY = {'R': 'Rocks', 'D': 'DeadWood', 'G': 'GroundCover', 'T': 'Trees'}
WRAP = u.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS
# source id: master, target mean albedo (linear), desaturation, roughness scale, moss, ground blend height (m), detail normal, snow
LOOK = {
    'rock_face_01':          ('Rock', (.066, .073, .085), .75, 1.0, .35, 1., .5, 1.),
    'mountainside':          ('Rock', (.064, .071, .083), .75, 1.0, .35, 1., .5, 1.),
    'boulder_01':            ('Rock', (.078, .084, .092), .72, 1.0, .8, .5, .35, 1.),
    'rock_moss_set_01':      ('Rock', (.074, .080, .078), .60, 1.0, 1.7, .6, .7, 1.),
    'rock_face_02':          ('Rock', (.080, .087, .098), .75, 1.0, .5, .8, .6, 1.),
    'dead_tree_trunk_02':    ('Bark', (.085, .072, .058), .55, 1.0, .6, .16, 0., 1.),
    'dead_tree_trunk':       ('Bark', (.080, .070, .058), .55, 1.0, .5, .10, 0., 1.),
    'tree_stump_01':         ('Bark', (.080, .070, .056), .55, 1.0, .9, .28, 0., 1.),
    'dry_branches_medium_01': ('Bark', (.090, .080, .068), .55, 1.0, .2, .08, 0., 1.),
    'fern_02':               ('Foliage', (.105, .062, .026), .55, 1.0, 0., 0., 0., 1.),
}


def family(slot): return FAMILY[slot[0]]


def mesh_path(name): return '%s/%s/%s' % (ENV if name in OWN else FAB, family(MESHES[name]['slot']), name)


def mi_path(name):
    """Instances of our CC0 textures live beside the masters, those of Fab textures in the ignored folder."""
    return (MATS + '/Instances/' if name[6:].replace('_back', '').replace('_snowy', '') in LOOK or name.startswith('MI_HC_Driftwood') else FAB + '/Materials/') + name


def tint(sid, target, desat):
    a = [m['albedo'] for m in MESHES.values() if m['source'] == sid]
    m = [sum(x[i] for x in a) / len(a) for i in range(3)]; l = sum(x * y for x, y in zip(m, LUM))
    return tuple(t / max(v + (l - v) * desat, 1e-3) for t, v in zip(target, m))


def sampler(g):
    def tex(name, t, st, y, uv=None, group='01 Asset'):
        n = g.node(u.MaterialExpressionTextureSampleParameter2D, -1500, y, parameter_name=name, texture=t, sampler_type=st, group=group, sampler_source=WRAP)
        if uv: g.link(uv, '', n, 'UVs')
        return n
    return tex


def grades(g, ins, pre, y):
    for k, (key, n) in enumerate((('GDesat', pre + 'Desat'), ('GBright', pre + 'Bright'), ('GTint', pre + 'Tint'), ('SnowLine', 'SnowLine'))):
        s = g.grade(n, -1300, y + k * 80)
        if key == 'GTint': s = g.custom('return V.rgb;', F3, [('V', s, '')], (), -1100, y + k * 80)
        ins.append((key, s, ''))


def ground_snow(g, wp, uv, tex, y):
    """How snowy the landscape is around here (its Snow layer, about 4 m per texel): trees and rocks on snowy ground carry snow too."""
    return tex('Ground snow', u.load_asset(BIOME + '/T_HC_GroundSnow'), ST.SAMPLERTYPE_MASKS, y, uv, '06 Biome')


def surface_master(kind):
    """M_HC_Rock and M_HC_Bark share surface.hlsl; rock reads the Rock* grade and a detail normal, bark the Foliage* grade."""
    rock = kind == 'Rock'
    mat = asset(MATS + '/M_HC_' + kind, u.Material, u.MaterialFactoryNew()); clear(mat)
    prop(mat, 'tangent_space_normal', False)
    prop(mat, 'used_with_nanite', True); prop(mat, 'used_with_instanced_static_meshes', True)
    prop(mat, 'phys_material', u.load_asset('/Game/Physics/PM_Rock' if rock else '/Game/Physics/PM_Wood'))
    g = Graph(mat); tex = sampler(g)
    sid = 'boulder_01' if rock else 'dead_tree_trunk_02'
    tdir = ENV + ('/Rocks' if rock else '/DeadWood') + '/Textures/T_PH_%s_%s'
    D = tex('Colour', u.load_asset(tdir % (sid, 'D')), ST.SAMPLERTYPE_COLOR, -900)
    N = tex('Normal', u.load_asset(tdir % (sid, 'N')), ST.SAMPLERTYPE_NORMAL, -650)
    A = tex('AO Roughness', u.load_asset(tdir % (sid, 'M')), ST.SAMPLERTYPE_MASKS, -400)
    wp = g.node(u.MaterialExpressionWorldPosition, -2100, 0); eye = g.node(u.MaterialExpressionCameraPositionWS, -2100, 150)
    # Height shifts the noise, so steep sides don't streak.
    muv = g.custom('return P.xy*.01/Size+P.z*.01/Size*float2(.63,.41);', F2,
                   [('P', wp, ''), ('Size', g.scalar('Noise size (m)', 7, '05 Noise', -2300, 260), '')], (), -1850, 250)
    mac = tex('Macro', u.load_asset(SHARED + '/T_HC_Macro'), ST.SAMPLERTYPE_MASKS, 250, muv, '05 Noise')
    kuv = g.custom('return (P.xy*.01-Origin.xy)/Extent;', F2,
                   [('P', wp, ''), ('Origin', g.vector('Mask origin (m)', (-1000, -1000, 0), '06 Biome', -2300, 460), ''),
                    ('Extent', g.scalar('Mask extent (m)', 2000, '06 Biome', -2300, 560), '')], (), -1850, 480)
    masks = tex('Ground masks', u.load_asset(BIOME + '/T_HC_GroundMasks'), ST.SAMPLERTYPE_MASKS, 480, kuv, '06 Biome')
    ins = [('DT', D, 'RGB'), ('NT', N, 'RGB'), ('MT', A, 'RGB'), ('Macro', mac, 'RGBA'), ('Masks', masks, 'RGB'), ('P', wp, ''), ('Eye', eye, ''),
           ('Local', g.node(u.MaterialExpressionLocalPosition, -2100, 720), '')]
    if rock:
        tc = g.node(u.MaterialExpressionTextureCoordinate, -2100, -200)
        duv = g.custom('return UV*Tiling;', F2, [('UV', tc, ''), ('Tiling', g.scalar('Detail tiling', 6, '02 Detail', -2300, -120), '')], (), -1850, -180)
        dn = tex('Detail normal', u.load_asset(SHARED + '/Textures/T_PH_rock_face_03_N'), ST.SAMPLERTYPE_NORMAL, -150, duv, '02 Detail')
    else: dn = g.node(u.MaterialExpressionConstant3Vector, -1500, -150, constant=u.LinearColor(0, 0, 1))
    # Only our own CC0 textures here: the masters are in the public repository.
    ins.append(('GroundSnow', ground_snow(g, wp, kuv, tex, 1400), 'R'))
    ins += [('DN', dn, 'RGB' if rock else ''), ('DetailAmt', g.scalar('Detail strength', .5 if rock else 0., '02 Detail', -1500, 50), '')]
    # Runtime Virtual Textures of the biome's landscape: colour, normal, roughness and height of the ground below.
    T = u.RuntimeVirtualTextureMaterialType
    r = g.node(u.MaterialExpressionRuntimeVirtualTextureSampleParameter, -1500, 750, parameter_name='Ground RVT', group='06 Biome',
               virtual_texture=u.load_asset(BIOME + '/RVT_HC_Ground'), material_type=T.BASE_COLOR_NORMAL_ROUGHNESS)
    z = g.node(u.MaterialExpressionRuntimeVirtualTextureSampleParameter, -1500, 1000, parameter_name='Height RVT', group='06 Biome',
               virtual_texture=u.load_asset(BIOME + '/RVT_HC_Height'), material_type=T.WORLD_HEIGHT)
    ins += [('RVTColor', r, 'BaseColor'), ('RVTNormal', r, 'Normal'), ('RVTRough', r, 'Roughness'), ('GroundZ', z, 'WorldHeight')]
    ins.append(('Tint', g.custom('return V.rgb;', F3, [('V', g.vector('Tint', (1, 1, 1), '01 Asset', -1300, 1200), '')], (), -1100, 1200), ''))
    for k, (key, name, v, grp) in enumerate((
            ('Desat', 'Desaturate', .7, '01 Asset'), ('RoughScale', 'Roughness scale', 1., '01 Asset'), ('AOAmt', 'AO strength', 1., '01 Asset'),
            ('Floor', 'Lowest albedo', .04 if rock else .02, '01 Asset'), ('MossAmt', 'Moss', .5, '03 Weather'), ('SnowAmt', 'Snow', 1., '03 Weather'), ('GroundSnowAmt', 'Snow from snowy ground', 1., '03 Weather'), ('SnowMin', 'Snow at least', 0., '03 Weather'),
            ('WaterLevel', 'Water level (m), 0 = none', 0., '03 Weather'), ('BandHeight', 'Wet band height (m)', .5, '03 Weather'),
            ('BlendHeight', 'Ground blend height (m)', .6 if rock else .15, '04 Ground blend'), ('MeshHeight', 'Mesh height (m)', 1., '04 Ground blend'),
            ('Buried', 'Buried share of the height', .1, '04 Ground blend'), ('MeanLum', 'Mean brightness of the colour texture', .1, '04 Ground blend'))):
        ins.append((key, g.scalar(name, v, grp, -1100, 1280 + k * 70), ''))
    grades(g, ins, 'Rock' if rock else 'Foliage', 2000)
    c = g.custom((SRC / 'Shaders/surface.hlsl').read_text(encoding='utf-8'), F3, ins, (('NormalOut', F3), ('RoughOut', F1), ('AOOut', F1)), -500, 200, kind)
    MP = u.MaterialProperty
    for pin, mp in (('', MP.MP_BASE_COLOR), ('NormalOut', MP.MP_NORMAL), ('RoughOut', MP.MP_ROUGHNESS), ('AOOut', MP.MP_AMBIENT_OCCLUSION)):
        assert M.connect_material_property(c, pin, mp), pin
    if not rock:
        # Trunks and branches bend with their leaves: the same function with the same numbers. Off for dead wood and dead trees (Nanite).
        w = g.custom((SRC / 'Shaders/wind.hlsl').read_text(encoding='utf-8'), F3,
                     [('P', wp, ''), ('Local', g.node(u.MaterialExpressionLocalPosition, -1300, 2500), ''), ('Time', g.node(u.MaterialExpressionTime, -1300, 2580), ''), ('Wind', g.grade('Wind', -1300, 2660), ''),
                      ('Strength', g.scalar('Wind bend', 0., '07 Tree wind', -1100, 2740), ''), ('Height', g.scalar('Plant height (m)', 10., '07 Tree wind', -1100, 2810), '')], (), -800, 2550, 'Wind')
        sw = g.node(u.MaterialExpressionStaticSwitchParameter, -500, 2550, parameter_name='Tree wind', default_value=False, group='07 Tree wind')
        g.link(w, '', sw, 'True'); g.link(g.node(u.MaterialExpressionConstant3Vector, -800, 2750), '', sw, 'False')
        assert M.connect_material_property(sw, '', MP.MP_WORLD_POSITION_OFFSET)
    M.recompile_material(mat); lib.save_loaded_asset(mat, False); log(('Master', mat.get_name()))
    return mat


def foliage_master():
    mat = asset(MATS + '/M_HC_Foliage', u.Material, u.MaterialFactoryNew()); clear(mat)
    prop(mat, 'blend_mode', u.BlendMode.BLEND_MASKED); prop(mat, 'shading_model', u.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
    prop(mat, 'two_sided', True); prop(mat, 'opacity_mask_clip_value', .33); prop(mat, 'dithered_lod_transition', True)
    prop(mat, 'used_with_instanced_static_meshes', True); prop(mat, 'used_with_nanite', True)
    prop(mat, 'phys_material', u.load_asset('/Game/Physics/PM_Leaves'))
    g = Graph(mat); tex = sampler(g); tdir = ENV + '/GroundCover/Textures/T_PH_fern_02_%s'
    D = tex('Colour', u.load_asset(tdir % 'D'), ST.SAMPLERTYPE_COLOR, -900)
    N = tex('Normal', u.load_asset(tdir % 'N'), ST.SAMPLERTYPE_NORMAL, -650)
    A = tex('AO Roughness', u.load_asset(tdir % 'M'), ST.SAMPLERTYPE_MASKS, -400)
    wp = g.node(u.MaterialExpressionWorldPosition, -2100, 0); nw = g.node(u.MaterialExpressionVertexNormalWS, -2100, 120)
    lp = g.node(u.MaterialExpressionLocalPosition, -2100, 240); rnd = g.node(u.MaterialExpressionPerInstanceRandom, -2100, 360)
    tm = g.node(u.MaterialExpressionTime, -2100, 480)
    muv = g.custom('return P.xy*.01/9.;', F2, [('P', wp, '')], (), -1850, 250)
    mac = tex('Macro', u.load_asset(SHARED + '/T_HC_Macro'), ST.SAMPLERTYPE_MASKS, 250, muv, '05 Noise')
    kuv = g.custom('return (P.xy*.01-Origin.xy)/Extent;', F2, [('P', wp, ''), ('Origin', g.vector('Mask origin (m)', (-1000, -1000, 0), '06 Biome', -2300, 460), ''), ('Extent', g.scalar('Mask extent (m)', 2000, '06 Biome', -2300, 560), '')], (), -1850, 480)
    ins = [('DT', D, 'RGB'), ('MT', A, 'RGB'), ('Macro', mac, 'RGBA'), ('GroundSnow', ground_snow(g, wp, kuv, tex, 480), 'R'), ('P', wp, ''), ('Nw', nw, ''), ('Local', lp, ''), ('Rand', rnd, '')]
    for k, (key, name, v) in enumerate((('Tint', 'Tint', (1, 1, 1)), ('DryTint', 'Dry colour', (1.5, .9, .42)))):
        ins.append((key, g.custom('return V.rgb;', F3, [('V', g.vector(name, v, '01 Asset', -1300, 600 + k * 90), '')], (), -1100, 600 + k * 90), ''))
    for k, (key, name, v, grp) in enumerate((
            ('Desat', 'Desaturate', .3, '01 Asset'), ('DryAmt', 'Dry amount', 0., '01 Asset'), ('Vary', 'Plant variation', .15, '01 Asset'),
            ('RoughScale', 'Roughness scale', 1., '01 Asset'), ('Through', 'Light through leaves', .45, '01 Asset'), ('SnowAmt', 'Snow', 1., '03 Weather'), ('GroundSnowAmt', 'Snow from snowy ground', .3, '03 Weather'), ('SnowMin', 'Snow at least', 0., '03 Weather'),
            ('FootDark', 'Root darkness', .55, '01 Asset'), ('FootHeight', 'Root height (m)', .12, '01 Asset'), ('Height', 'Plant height (m)', .4, '04 Wind'), ('CrownR', 'Crown radius (m)', .5, '03 Weather'), ('Bright', 'Leaf brightness', .1, '01 Asset'))):
        ins.append((key, g.scalar(name, v, grp, -1100, 800 + k * 70), ''))
    grades(g, ins, 'Foliage', 1400)
    c = g.custom((SRC / 'Shaders/foliage.hlsl').read_text(encoding='utf-8'), F3, ins, (('RoughOut', F1), ('SubOut', F3)), -500, 200, 'Foliage')
    w = g.custom((SRC / 'Shaders/wind.hlsl').read_text(encoding='utf-8'), F3,
                 [('P', wp, ''), ('Local', lp, ''), ('Time', tm, ''), ('Wind', g.grade('Wind', -1300, 1800), ''),
                  ('Strength', g.scalar('Wind bend', .1, '04 Wind', -1100, 1880), ''), ('Height', g.scalar('Plant height (m)', .4, '04 Wind', -1100, 1950), '')], (), -500, 900, 'Wind')
    # Far away the smaller mips blur the thin needles below the clip value and crowns turn into bare trunks; up close the same help would make solid paper leaves.
    cut = g.custom('return A * lerp(1., Far, saturate((distance(P, Cam) * .01 - 15.) / 60.));', F1, [('A', D, 'A'), ('P', wp, ''), ('Cam', g.node(u.MaterialExpressionCameraPositionWS, -2100, 600), ''), ('Far', g.scalar('Leaf fill far away', 1., '01 Asset', -1100, 1740), '')], (), -500, 600)
    MP = u.MaterialProperty
    for src, pin, mp in ((c, '', MP.MP_BASE_COLOR), (c, 'RoughOut', MP.MP_ROUGHNESS), (c, 'SubOut', MP.MP_SUBSURFACE_COLOR), (N, 'RGB', MP.MP_NORMAL),
                         (cut, '', MP.MP_OPACITY_MASK), (A, 'R', MP.MP_AMBIENT_OCCLUSION), (w, '', MP.MP_WORLD_POSITION_OFFSET)):
        assert M.connect_material_property(src, pin, mp), (pin, mp)
    M.recompile_material(mat); lib.save_loaded_asset(mat, False); log(('Master', mat.get_name()))
    return mat


def snowy(name, amount=.95):
    """A child of an instance that carries snow wherever it stands, for hero trees and rocks."""
    base = u.load_asset(mi_path(name)); mi = asset(mi_path(name + '_snowy'), u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew()); M.set_material_instance_parent(mi, base); M.clear_all_material_instance_parameters(mi)
    M.set_material_instance_scalar_parameter_value(mi, 'Snow at least', amount); M.update_material_instance(mi); lib.save_loaded_asset(mi, False); return mi


def instance(name, parent, textures=None, scalars=(), vectors=()):
    ensure_dir(mi_path(name).rsplit('/', 1)[0]); mi = asset(mi_path(name), u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew())
    M.set_material_instance_parent(mi, parent); M.clear_all_material_instance_parameters(mi)
    # The setters return False in some engine versions even when they work, so read the values back.
    for k, t in (textures or {}).items():
        M.set_material_instance_texture_parameter_value(mi, k, t); assert M.get_material_instance_texture_parameter_value(mi, k) == t, (name, k)
    for k, v in scalars:
        M.set_material_instance_scalar_parameter_value(mi, k, float(v)); assert abs(M.get_material_instance_scalar_parameter_value(mi, k) - v) < 1e-3, (name, k)
    for k, v in vectors:
        M.set_material_instance_vector_parameter_value(mi, k, u.LinearColor(*v, 1)); assert abs(M.get_material_instance_vector_parameter_value(mi, k).r - v[0]) < 1e-3, (name, k)
    M.update_material_instance(mi); lib.save_loaded_asset(mi, False)
    return mi


if 'import' in S3:
    u.SystemLibrary.execute_console_command(world, 'Interchange.FeatureFlags.Import.FBX 0')
    for sid in LOOK:
        slot = next(m['slot'] for m in OWN.values() if m['source'] == sid)
        dest = '%s/%s/Textures' % (ENV, family(slot)); ensure_dir(dest); f = SRC / 'PolyHaven' / sid
        import_texture(SRC / 'Meshes/T_HC_fern_02_D.png' if sid == 'fern_02' else f / (sid + '_diff.jpg'), dest, 'T_PH_%s_D' % sid, True, TC.TC_BC7)
        import_texture(f / (sid + '_nor_dx.jpg'), dest, 'T_PH_%s_N' % sid, False, TC.TC_NORMALMAP)
        import_texture(f / (sid + '_arm.jpg'), dest, 'T_PH_%s_M' % sid, False, TC.TC_MASKS)
    for name, m in OWN.items():
        path = mesh_path(name); dest = path.rsplit('/', 1)[0]; ensure_dir(dest)
        if lib.does_asset_exist(path) and not os.environ.get('HC_FORCE') and name not in os.environ.get('HC_REIMPORT', '').split(','): continue
        task = u.AssetImportTask(); task.filename = str(SRC / 'Meshes' / (name + '.fbx')); task.destination_path = dest; task.destination_name = name
        task.automated = True; task.save = False; task.replace_existing = True
        o = u.FbxImportUI(); prop(o, 'automated_import_should_detect_type', False); o.mesh_type_to_import = u.FBXImportType.FBXIT_STATIC_MESH
        o.import_mesh = True; o.import_materials = False; o.import_textures = False
        d = o.static_mesh_import_data
        for k, v in (('convert_scene_unit', True), ('auto_generate_collision', False), ('generate_lightmap_u_vs', False), ('one_convex_hull_per_ucx', True),
                     ('combine_meshes', True), ('normal_import_method', u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)): prop(d, k, v)
        task.options = o; tools.import_asset_tasks([task])
        mesh = u.load_asset(path); assert mesh, name
        plant = m['slot'][0] == 'G'
        bs = sme.get_lod_build_settings(mesh, 0)
        for k, v in (('recompute_normals', False), ('recompute_tangents', True), ('use_mikk_t_space', True), ('remove_degenerates', True), ('generate_lightmap_u_vs', False)): prop(bs, k, v)
        sme.set_lod_build_settings(mesh, 0, bs)
        ns = mesh.get_editor_property('nanite_settings'); prop(ns, 'enabled', not plant)
        if plant: prop(mesh, 'support_ray_tracing', False)       # small plants stay out of ray tracing (renderflags.py)
        else:
            # The fallback serves ray tracing, Lumen and complex traces: about 4,000 triangles is plenty.
            prop(ns, 'fallback_target', u.NaniteFallbackTarget.PERCENT_TRIANGLES)
            prop(ns, 'fallback_percent_triangles', min(1., max(.02, 4000. / m['triangles'])))
        sme.set_nanite_settings(mesh, ns, apply_changes=True)
        lib.save_loaded_asset(mesh, False); log(('Imported', name))

if 'materials' in S3:
    ensure_dir(MATS); ensure_dir(MATS + '/Instances')
    import_texture(G / 'ground_snow.png', BIOME, 'T_HC_GroundSnow', False, TC.TC_MASKS, clamp=True)       # ground_layers.py
    masters = {'Rock': surface_master('Rock'), 'Bark': surface_master('Bark'), 'Foliage': foliage_master()}
    for sid, (kind, target, desat, rough, moss, blend, detail, snow) in LOOK.items():
        slot = next(m['slot'] for m in OWN.values() if m['source'] == sid); tdir = '%s/%s/Textures/T_PH_%s_' % (ENV, family(slot), sid)
        tx = {'Colour': u.load_asset(tdir + 'D'), 'Normal': u.load_asset(tdir + 'N'), 'AO Roughness': u.load_asset(tdir + 'M')}
        sca = [('Desaturate', desat), ('Roughness scale', rough), ('Snow', snow)]
        if kind != 'Foliage':
            own = [m for m in OWN.values() if m['source'] == sid]; high = sum(m['size'][2] for m in own) / len(own)
            sca += [('Moss', moss), ('Ground blend height (m)', blend), ('Mesh height (m)', high), ('Buried share of the height', own[0]['sink'] / high),
                    ('Mean brightness of the colour texture', sum(sum(a * b for a, b in zip(m['albedo'], LUM)) for m in own) / len(own)),
                    ('AO strength', {'rock_moss_set_01': 0., 'rock_face_01': .6, 'mountainside': .6, 'rock_face_02': .6}.get(sid, 1.))]     # that scan's AO map is black under the rocks
        else: sca += [('Dry amount', .35), ('Plant height (m)', .4)]
        if kind == 'Rock':
            per = [m['metres_per_uv'] for m in OWN.values() if m['source'] == sid]
            sca += [('Detail strength', detail), ('Detail tiling', sum(per) / len(per) / .9)]     # the detail repeats every 0.9 m
        mi = instance('MI_HC_' + sid, masters[kind], tx, sca, [('Tint', tint(sid, target, desat))])
        for name, m in OWN.items():
            if m['source'] == sid:
                mesh = u.load_asset(mesh_path(name)); slots = [str(x.get_editor_property('material_slot_name')) for x in mesh.get_editor_property('static_materials')]
                for i, slot_name in enumerate(slots):
                    if slot_name.startswith('back'):       # the slab's added back: the landscape's tiling cliff rock, 3 m per repeat
                        t = SHARED + '/Textures/T_PH_rock_face_03_'; mean = json.loads((G / 'tex/means.json').read_text())['rock_face_03']['albedo']; l = sum(a * b for a, b in zip(mean, LUM))
                        own = {k: v for k, v in sca}; own.update({'Detail tiling': 3. / .9, 'AO strength': .6, 'Mean brightness of the colour texture': l})
                        mesh.set_material(i, instance('MI_HC_%s_back' % sid, masters[kind], {'Colour': u.load_asset(t + 'D'), 'Normal': u.load_asset(t + 'N'), 'AO Roughness': u.load_asset(t + 'M')},
                                                      list(own.items()), [('Tint', tuple(a / max(v + (l - v) * desat, 1e-3) for a, v in zip(target, mean)))]))
                    else: mesh.set_material(i, mi)
                lib.save_loaded_asset(mesh, False)
    # Bleached driftwood for the loch shore: paler and drier, no moss, dark up to the water line.
    tdir = ENV + '/DeadWood/Textures/T_PH_'; loch = float(os.environ.get('HC_LOCH_LEVEL', '0'))
    for name, s in (('MI_HC_Driftwood', 'dead_tree_trunk'), ('MI_HC_Driftwood_Log', 'dead_tree_trunk_02'), ('MI_HC_Driftwood_Branches', 'dry_branches_medium_01')):
        instance(name, masters['Bark'], {'Colour': u.load_asset(tdir + s + '_D'), 'Normal': u.load_asset(tdir + s + '_N'), 'AO Roughness': u.load_asset(tdir + s + '_M')},
                 [('Desaturate', .82), ('Roughness scale', 1.), ('Moss', 0.), ('Ground blend height (m)', .08), ('Water level (m), 0 = none', loch), ('Wet band height (m)', .35),
                  ('Mesh height (m)', next(m['size'][2] for m in OWN.values() if m['source'] == s)), ('Buried share of the height', .12),
                  ('Mean brightness of the colour texture', next(sum(a * b for a, b in zip(m['albedo'], LUM)) for m in OWN.values() if m['source'] == s))],
                 [('Tint', tint(s, (.215, .200, .178), .82))])
    snowy('MI_HC_boulder_01')
    log(('Instances', len(LOOK) + 3))

if 'report' in S3:
    rows = {}
    for name, m in OWN.items():
        mesh = u.load_asset(mesh_path(name)); b = mesh.get_bounding_box(); ns = mesh.get_editor_property('nanite_settings')
        size = [round((b.max.x - b.min.x) / 100, 3), round((b.max.y - b.min.y) / 100, 3), round((b.max.z - b.min.z) / 100, 3)]
        hulls = sme.get_convex_collision_count(mesh)
        rows[name] = dict(slot=m['slot'], source=m['source'], triangles=m['triangles'], fallback=mesh.get_num_triangles(0), nanite=bool(ns.enabled), size=size,
                          size_ok=all(abs(a - w) < .02 + .01 * w for a, w in zip(size, m['size'])),
                          pivot_ok=max(abs(b.min.x + b.max.x), abs(b.min.y + b.max.y)) / 200 < .02 and abs(b.min.z) < 2,
                          hulls=hulls, hulls_ok=hulls == m['hulls'], under_300k=m['triangles'] <= 300000,
                          material=mesh.get_material(0).get_path_name().split('.')[0].rsplit('/', 1)[1], ray_tracing=bool(mesh.get_editor_property('support_ray_tracing')))
        log(('Mesh', name, rows[name]))
    (test_out / 'meshes.json').write_text(json.dumps(rows, indent=1))
    bad = [n for n, r in rows.items() if not (r['size_ok'] and r['pivot_ok'] and r['hulls_ok'] and r['under_300k'])]
    log(('Mesh check', 'FAILED ' + str(bad) if bad else 'all %d right' % len(rows)))

for f, stages in (('step3b_export.py', ('fabexport',)), ('step3b_kit.py', ('kit', 'kitmats', 'kitlods', 'kitcheck', 'testmap', 'tables', 'place', 'pcgtest', 'dress')), ('step3_test.py', ('testmap',)), ('step3_pcg.py', ('tables', 'graphs', 'grids', 'beach', 'unplant', 'place', 'pcgtest')), ('step3c.py', ('heroes', 'cliffwalk', 'chasmfirs', 'hlod', 'survey', 'purge', 'cleanup'))):
    if any(s in S3 for s in stages): exec(compile((here / f).read_text(encoding='utf-8'), f, 'exec'), globals())
