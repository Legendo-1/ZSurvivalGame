"""Realism Step 4: modular architecture (Docs/Biomes/Biome1_HighlandCitadel/Specs/STEP4_ARCHITECTURE.md).
run.ps1 arch, with HC_ARCH = the stages, comma separated (default: all):
  textures   the two trim sheets and the CC0 surfaces (SourceArt/Environment/Shared/Architecture)
  materials  M_HC_Arch_Master, _Window, _Glow, _Ember, _Flame, _Decal and their instances
  meshes     SM_HA_*.fbx of the zone scripts (Architecture/lower_village.py and its neighbours) and of prep_tripo_props.py;
             HC_ARCH_ONLY=House_03,Lamp imports only those. nanite, rt, fallback and folder come from the .json beside each .fbx.
             Meshes that have not changed are skipped, and after HC_ARCH_SECONDS (330) it stops by itself and names the rest:
             run it again until it says 'left 0'. Never kill the editor instead: a killed one can keep its memory until a restart
  fog        (only when asked for) the local fog volumes: fog_volumes.json, fog_volumes.py
  rock       (only when asked for) the script crags as closed rock with their own material: arch_rock.py
  woods      (only when asked for) the conifers of valley_woods.json: woods.py
  water      (only when asked for) the Weeping Falls: arch_water.py
  doors      the door to the throne hall that players use, and where they come back: travel_doors.py
  place      puts them on the actors of all step4_*.json, with their lights and ground decals
editor.py runs the place stage again after every mode that rebuilds the village, so the old SM_VX_* boxes never come back.
Everything here is CC0 or our own: Content/Environment/Shared/Architecture is in Git."""
import hashlib, time
os.environ['HC_LAND'] = 'none'
exec(compile((here / 'landscape.py').read_text(encoding='utf-8-sig'), 'landscape.py', 'exec'), globals())   # its helpers: Graph, asset, clear, import_texture
STAGES = [s.strip() for s in os.environ.get('HC_ARCH', 'textures,materials,meshes,place').split(',') if s.strip()]
ASRC = here.parents[1] / 'Environment/Shared/Architecture'; SHADERS = here.parents[1] / 'Environment/Shared/Shaders'; AFBX = out / 'Arch'
AHOME = '/Game/Environment/Shared/Architecture'; ATEX, AMAT, AMESH = AHOME + '/Textures', AHOME + '/Materials', AHOME + '/Meshes'
ATRIPO = here.parent / 'Architecture/Tripo/Processed'                  # cleaned Tripo props win over the stand-ins (prep_tripo_props.py)
PLAN = dict(actors=STEP4_ACTORS, owned=sorted(STEP4), lights={k: v for p in STEP4_PLANS.values() for k, v in p['lights'].items()}, portals={k: v for p in STEP4_PLANS.values() for k, v in p.get('portals', {}).items()})
WORLD_WRAP = u.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS
_sme = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
# texture id -> folder under PolyHaven (ours or the biome's)
SURFACES = {'rustic_stone_wall': 1, 'medieval_blocks_03': 1, 'medieval_red_brick': 1, 'weathered_planks': 1, 'white_rough_plaster': 0, 'roof_slates_03': 0, 'rock_tile_floor': 0, 'quatrefoil_jacquard_fabric': 0, 'brown_leather': 0}
TRIMS = json.loads((ASRC / 'trims.json').read_text()); CLOTH = json.loads((ASRC / 'hall_cloth.json').read_text())['mean']
# slot: texture, target albedo (linear), desaturation, contrast, wet, snow, grime, foot, ground blend (m), roughness scale, normal, metal brightness, AO
LOOK4 = {
    'Rubble':     ('rustic_stone_wall',   (.138, .148, .163), .80, .95, .62, .8, .8, 1., .22, 1.0, 1.25, 1., 1.),
    'TrimStone':  ('T_HC_Trim_Stone',     (.158, .166, .178), .55, 1.1, .55, 1., .8, 1., .16, 1.0, 1.0, 1., 1.),
    'TrimTimber': ('T_HC_Trim_TimberIron', (.066, .061, .056), .45, 1.0, .30, .9, .5, 1., .08, .92, 1.0, 6., 1.),
    'Plaster':    ('white_rough_plaster', (.275, .285, .292), .60, .55, .22, .6, .55, 1., .10, 1.0, 1.0, 1., 1.),
    'Planks':     ('weathered_planks',    (.095, .082, .068), .50, 1.0, .25, .6, .7, 1., .06, .95, 1.0, 1., 1.),
    'Slate':      ('roof_slates_03',      (.092, .100, .113), .70, 1.0, .55, .85, .5, 0., 0., .90, 1.0, 1., 1.),
    'Vault':      ('medieval_blocks_03',  (.135, .132, .126), .65, 1.0, .25, 0., .9, 1., .0, 1.0, 1.1, 1., 1.),
    'Cobble':     ('cobblestone_floor_001', (.085, .088, .095), .60, 1.0, .85, .5, .6, .6, .0, .9, 1.0, 1., 0.),
    'Flags':      ('rock_tile_floor',     (.098, .101, .108), .65, 1.0, .90, .6, .6, .6, .0, .85, 1.0, 1., 1.),      # worn slabs indoors and under the kit's single stones
    'Cloth':      ('quatrefoil_jacquard_fabric', (.085, .014, .014), .10, 1.0, 0., 0., .5, 0., 0., 1.0, .9, 1., 1.),      # rugs and banners of the hall
    'HallCloth':  ('T_HC_Hall_Cloth',     CLOTH, .15, 1.0, 0., 0., .35, 0., 0., 1.0, 1.0, 1., 1.),                          # rug, runner, banner, map and draft, drawn by hall_cloth.py: its own colours
    'Hide':       ('brown_leather',       (.105, .078, .056), .35, 1.0, 0., 0., .5, 0., 0., 1.0, 1.0, 1., 1.),
    'Canvas':     ('white_rough_plaster', (.125, .108, .086), .60, .35, .20, .9, 1., 0., 0., 1.0, .7, 1., .5),
    'Wool':       ('white_rough_plaster', (.062, .070, .052), .30, .30, .15, .5, .5, 0., 0., 1.0, .45, 1., .5),
    'Brick':      ('medieval_red_brick',  (.092, .064, .054), .45, 1.0, .45, .7, .9, 0., .0, 1.0, 1.1, 1., 1.),      # the chimneys of painting 12
    'Snow':       ('snow_02',             (.45, .49, .54), .60, .12, 0., 0., .10, 0., .06, 1.0, .6, 1., 1.),
    'Drift':      ('snow_02',             (.47, .51, .56), .50, 1.0, 0., 0., 0., 0., .11, .90, .8, 1., .3),      # on the ground: thins out into it
    'Ice':        ('snow_02',             (.25, .30, .35), .60, .4, 0., 0., 0., 0., 0., .16, .5, 1., 1.),
    'MossRubble': ('rustic_stone_wall',   (.092, .097, .098), .75, 1.0, .80, 0., .9, .9, .20, 1.0, 1.25, 1., 1.),     # the abbey ruins on the moor
    'MossStone':  ('T_HC_Trim_Stone',     (.104, .109, .109), .55, 1.1, .75, 0., .9, .9, .20, 1.0, 1.1, 1., 1.),
}
MOSS = {'MossRubble': 1., 'MossStone': .95}                          # moss and lichen of a slot (0: none), and of the Tripo stones that stand on the moor
TRIPO_MOSS = {'SM_HA_CelticCross': .75, 'SM_HA_BrokenCross': .9, 'SM_HA_GravestoneA': .8, 'SM_HA_GravestoneB': .85, 'SM_HA_GravestoneC': .8, 'SM_HA_Tomb': .85, 'SM_HA_AbbeyRelief': .8, 'SM_HA_Shrine': .5}
BIG = ('SM_HA_House', 'SM_HA_Row', 'SM_HA_Gallery', 'SM_HA_Refuge', 'SM_HA_Street', 'SM_HA_Hoist')     # the first zone; later ones say it in their .json
FALLBACK = .07                                                     # share of the triangles that ray tracing keeps
STEP4_TAG = 'HC_Step4'
FIELD = .35                                                        # distance field resolution of the big meshes (hardware ray tracing does not read them; at 1 each took 5 s to build)
IMPORT_VERSION = 'v2'                                              # raise it when the import settings below change


def arch_textures():
    for s in ('Trim_Stone', 'Trim_TimberIron', 'Hall_Cloth'):
        for t, srgb, comp in (('D', True, TC.TC_DEFAULT), ('N', False, TC.TC_NORMALMAP), ('M', False, TC.TC_MASKS)): import_texture(ASRC / ('T_HC_%s_%s.png' % (s, t)), ATEX, 'T_HC_%s_%s' % (s, t), srgb, comp)
    for s, ours in SURFACES.items():
        d = (ASRC / 'PolyHaven' if ours else here.parent / 'Textures/PolyHaven') / s
        for t, pat, srgb, comp in (('D', '*_diff_*', True, TC.TC_DEFAULT), ('N', '*_nor_dx_*', False, TC.TC_NORMALMAP), ('M', '*_arm_*', False, TC.TC_MASKS)): import_texture(next(d.glob(pat)), ATEX, 'T_PH_%s_%s' % (s, t), srgb, comp)


def arch_json(name):
    f = ATRIPO / (name + '.json'); return f if f.exists() else AFBX / (name + '.json')


_info = {}
def traits(name):
    """What the .json of a mesh says about it, with the defaults of the first zone."""
    if name.startswith('/Game/'): return {}
    if name not in _info:
        i = json.loads(arch_json(name).read_text()); big = name.startswith(BIG); i.setdefault('nanite', big); i.setdefault('rt', big); i.setdefault('fallback', FALLBACK); i.setdefault('field', FIELD if big or i['nanite'] else 1.); i.setdefault('folder', 'LowerVillage' if big else 'Props'); _info[name] = i
    return _info[name]


def mesh_path(name): return name if name.startswith('/Game/') else '%s/%s/%s' % (AMESH, traits(name)['folder'], name)      # a zone may also place a mesh of the project, such as a fir


def tripo_material(info):
    name = info['texture'][len('T_HC_Tripo_'):]
    for t, srgb, comp in (('D', True, TC.TC_DEFAULT), ('N', False, TC.TC_NORMALMAP), ('M', False, TC.TC_MASKS)): import_texture(ATRIPO / ('%s_%s.png' % (info['texture'], t)), ATEX, '%s_%s' % (info['texture'], t), srgb, comp)
    return make_instance('MI_HC_Arch_Tripo_' + name, u.load_asset(AMAT + '/M_HC_Arch_Master'), [('Colour', tex_of(info['texture'], 'D')), ('Normal', tex_of(info['texture'], 'N')), ('AO Roughness Metal', tex_of(info['texture'], 'M'))],
        [('Desaturate', info.get('desat', .2)), ('Wet', info.get('wet', .3)), ('Snow', 0. if info['name'] in TRIPO_MOSS else info.get('snow', .8)), ('Moss', TRIPO_MOSS.get(info['name'], 0.)), ('Grime', .6 if info.get('snow', .8) else .3), ('Ground blend height (m)', info.get('blend', .05)), ('Metal', 1.), ('Metal brightness', info.get('bright', 6.) if info['metal'] else 1.)], [('Mean colour of the texture', (.22, .22, .22)), ('Albedo', info['albedo'])])


def tex_of(name, t):
    for p in ('%s/%s_%s' % (ATEX, name, t), '%s/T_PH_%s_%s' % (ATEX, name, t), '%s/Textures/T_PH_%s_%s' % (SHARED, name, t)):
        if lib.does_asset_exist(p): return u.load_asset(p)
    raise AssertionError((name, t))


def make_instance(name, parent, textures=(), scalars=(), vectors=(), switches=()):
    mi = asset(AMAT + '/' + name, u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew()); M.set_material_instance_parent(mi, parent); M.clear_all_material_instance_parameters(mi)
    for k, t in textures: M.set_material_instance_texture_parameter_value(mi, k, t); assert M.get_material_instance_texture_parameter_value(mi, k) == t, (name, k)
    for k, v in scalars: M.set_material_instance_scalar_parameter_value(mi, k, float(v)); assert abs(M.get_material_instance_scalar_parameter_value(mi, k) - v) < 1e-3, (name, k)
    for k, v in vectors: M.set_material_instance_vector_parameter_value(mi, k, u.LinearColor(*v, 1)); assert abs(M.get_material_instance_vector_parameter_value(mi, k).r - v[0]) < 1e-3, (name, k)
    for k, v in switches: M.set_material_instance_static_switch_parameter_value(mi, k, v)
    M.update_material_instance(mi); lib.save_loaded_asset(mi, False); return mi


def new_master(name, **props):
    mat = asset(AMAT + '/' + name, u.Material, u.MaterialFactoryNew()); clear(mat)
    for k, v in props.items(): prop(mat, k, v)
    return mat, Graph(mat)


def finish(mat, node, pins):
    MP = u.MaterialProperty
    for pin, mp in pins: assert M.connect_material_property(node, pin, getattr(MP, 'MP_' + mp)), (mat.get_name(), pin)
    M.recompile_material(mat); lib.save_loaded_asset(mat, False); log(('Master', mat.get_name())); return mat


def rgb(g, node, x, y, pin=''): return g.custom('return V.rgb;', F3, [('V', node, pin)], (), x, y)


def macro(g, wp, size, x, y, name='Macro', stretch=1., flat=False):
    # On the plane the surface faces most, so the pattern is never sheared; stretch < 1 draws it out downwards. flat: from above (ground patches).
    uv = g.custom('float3 p=P*.01/Size,a=abs(N);return a.z>.72?p.xy:float2(a.x>a.y?p.y:p.x,p.z*Stretch)+.37;', F2, [('P', wp, ''), ('N', g.node(u.MaterialExpressionConstant3Vector, x - 500, y - 60, constant=u.LinearColor(0, 0, 1)) if flat else g.node(u.MaterialExpressionVertexNormalWS, x - 500, y - 60), ''), ('Size', g.scalar(name + ' size (m)', size, '05 Noise', x - 500, y + 60), ''), ('Stretch', g.scalar(name + ' vertical', stretch, '05 Noise', x - 500, y + 120), '')], (), x - 250, y)
    n = g.node(u.MaterialExpressionTextureSampleParameter2D, x, y, parameter_name=name, texture=u.load_asset(SHARED + '/T_HC_Macro'), sampler_type=ST.SAMPLERTYPE_MASKS, group='05 Noise', sampler_source=WORLD_WRAP); g.link(uv, '', n, 'UVs'); return n


def arch_master():
    mat, g = new_master('M_HC_Arch_Master', tangent_space_normal=False, used_with_nanite=True, used_with_instanced_static_meshes=True, phys_material=u.load_asset('/Game/Physics/PM_Rock'))
    def tex(name, t, st, y): return g.node(u.MaterialExpressionTextureSampleParameter2D, -1500, y, parameter_name=name, texture=t, sampler_type=st, group='01 Surface', sampler_source=WORLD_WRAP)
    D = tex('Colour', tex_of('T_HC_Trim_Stone', 'D'), ST.SAMPLERTYPE_COLOR, -900); N = tex('Normal', tex_of('T_HC_Trim_Stone', 'N'), ST.SAMPLERTYPE_NORMAL, -650); A = tex('AO Roughness Metal', tex_of('T_HC_Trim_Stone', 'M'), ST.SAMPLERTYPE_MASKS, -400)
    wp = g.node(u.MaterialExpressionWorldPosition, -2300, 0); vc = g.node(u.MaterialExpressionVertexColor, -1500, -100)
    mac = macro(g, wp, 5.5, -1500, 150); streak = macro(g, wp, 1.1, -1500, 400, 'Streaks', .12)
    T = u.RuntimeVirtualTextureMaterialType
    r = g.node(u.MaterialExpressionRuntimeVirtualTextureSampleParameter, -1700, 700, parameter_name='Ground RVT', group='04 Ground', virtual_texture=u.load_asset(BIOME + '/RVT_HC_Ground'), material_type=T.BASE_COLOR_NORMAL_ROUGHNESS)
    mode = u.RuntimeVirtualTextureMipValueMode; prop(r, 'mip_value_mode', next(getattr(mode, k) for k in dir(mode) if k.upper().endswith('MIP_BIAS')))
    bias = g.scalar('Ground blur (mips)', 3.5, '04 Ground', -1950, 760); assert any(M.connect_material_expressions(bias, '', r, k) for k in ('Mip Bias', 'MipBias', 'MipValue', 'Mip Value')), 'mip bias pin'
    z = g.node(u.MaterialExpressionRuntimeVirtualTextureSampleParameter, -1700, 950, parameter_name='Height RVT', group='04 Ground', virtual_texture=u.load_asset(BIOME + '/RVT_HC_Height'), material_type=T.WORLD_HEIGHT)
    def touch(node, pin, y, three):                                # off: no virtual texture is read (roofs, snow, icicles)
        s = g.node(u.MaterialExpressionStaticSwitchParameter, -1200, y, parameter_name='Touches the ground', default_value=True, group='04 Ground'); g.link(node, pin, s, 'True')
        g.link(g.node(u.MaterialExpressionConstant3Vector, -1400, y + 60, constant=u.LinearColor(0, 0, 1)) if three else g.node(u.MaterialExpressionConstant, -1400, y + 60, r=0.), '', s, 'False'); return s
    ins = [('DT', D, 'RGB'), ('NT', N, 'RGB'), ('MT', A, 'RGB'), ('P', wp, ''), ('UV1', g.node(u.MaterialExpressionTextureCoordinate, -1500, 60, coordinate_index=1), ''), ('Macro', mac, 'RGBA'), ('Streak', streak, 'G'),
           ('VC', g.custom('return float4(C.rgb,A);', F4, [('C', vc, ''), ('A', vc, 'A')], (), -1300, -100), ''),
           ('RVTColor', touch(r, 'BaseColor', 700, True), ''), ('RVTNormal', touch(r, 'Normal', 800, True), ''), ('RVTRough', touch(r, 'Roughness', 900, False), ''), ('GroundZ', touch(z, 'WorldHeight', 1000, False), '')]
    for k, (key, name, v) in enumerate((('MeanCol', 'Mean colour of the texture', (.2, .2, .2)), ('Target', 'Albedo', (.09, .09, .09)), ('SnowCol', 'Snow colour', (.47, .51, .57)))): ins.append((key, rgb(g, g.vector(name, v, '01 Surface', -1300, 1150 + k * 90), -1100, 1150 + k * 90), ''))
    for k, (key, name, v, grp) in enumerate((('Desat', 'Desaturate', .6, '01 Surface'), ('Contrast', 'Contrast', 1., '01 Surface'), ('RoughScale', 'Roughness scale', 1., '01 Surface'), ('NormalAmt', 'Normal strength', 1., '01 Surface'), ('AOAmt', 'AO strength', 1., '01 Surface'),
            ('MetalAmt', 'Metal', 1., '01 Surface'), ('MetalBright', 'Metal brightness', 1., '01 Surface'), ('WetAmt', 'Wet', .5, '03 Weather'), ('SnowAmt', 'Snow', 1., '03 Weather'), ('SnowDust', 'Snow dust', 0., '03 Weather'), ('GrimeAmt', 'Grime', .8, '03 Weather'), ('MossAmt', 'Moss', 0., '03 Weather'),
            ('FootAmt', 'Splash at the foot', 1., '04 Ground'), ('BlendHeight', 'Ground blend height (m)', .15, '04 Ground'), ('FlatBlend', 'Ground blend on flat parts', .3, '04 Ground'))): ins.append((key, g.scalar(name, v, grp, -1100, 1450 + k * 70), ''))
    for k, (key, n) in enumerate((('GDesat', 'ArchDesat'), ('GBright', 'ArchBright'), ('GWarm', 'ArchWarmth'), ('GWet', 'Wetness'))): ins.append((key, g.grade(n, -1300, 2400 + k * 80), ''))
    c = g.custom((SHADERS / 'arch.hlsl').read_text(encoding='utf-8'), F3, ins, (('NormalOut', F3), ('RoughOut', F1), ('AOOut', F1), ('MetalOut', F1)), -500, 200, 'Architecture')
    return finish(mat, c, (('', 'BASE_COLOR'), ('NormalOut', 'NORMAL'), ('RoughOut', 'ROUGHNESS'), ('AOOut', 'AMBIENT_OCCLUSION'), ('MetalOut', 'METALLIC')))


def small_masters():
    WARM = (1., .41, .085)
    def uv(g, i, y): return g.node(u.MaterialExpressionTextureCoordinate, -1200, y, coordinate_index=i)
    # Leaded windows.
    mat, g = new_master('M_HC_Arch_Window', tangent_space_normal=False, used_with_nanite=True, phys_material=u.load_asset('/Game/Physics/PM_Rock'))
    wp = g.node(u.MaterialExpressionWorldPosition, -1200, 0); vc = g.node(u.MaterialExpressionVertexColor, -1200, 500)
    c = g.custom((SHADERS / 'arch_window.hlsl').read_text(encoding='utf-8'), F3, [('UV0', uv(g, 0, 200), ''), ('UV1', uv(g, 1, 300), ''), ('P', wp, ''), ('Eye', g.node(u.MaterialExpressionCameraPositionWS, -1200, 100), ''), ('VC', vc, ''), ('Noise', macro(g, wp, .9, -1200, 700), 'RGBA'),
        ('Warm', rgb(g, g.vector('Warm light', WARM, '01 Glass', -1200, 900), -1000, 900), ''), ('Glow', g.scalar('Lit brightness (nits)', 2.6, '01 Glass', -1200, 1000), ''), ('FrostAmt', g.scalar('Frost', 1., '01 Glass', -1200, 1080), ''),
        ('LeadCell', g.custom('return V.rg;', F2, [('V', g.vector('Quarrel size (m)', (.15, .22, 0), '01 Glass', -1200, 1160), '')], (), -1000, 1160), '')], (('EmissiveOut', F3), ('NormalOut', F3), ('RoughOut', F1), ('MetalOut', F1)), -500, 200, 'Leaded glass')
    finish(mat, c, (('', 'BASE_COLOR'), ('EmissiveOut', 'EMISSIVE_COLOR'), ('NormalOut', 'NORMAL'), ('RoughOut', 'ROUGHNESS'), ('MetalOut', 'METALLIC')))
    time = lambda g: g.node(u.MaterialExpressionTime, -1200, 0)
    mat, g = new_master('M_HC_Arch_Glow', used_with_nanite=True, shading_model=u.MaterialShadingModel.MSM_UNLIT)
    c = g.custom((SHADERS / 'arch_glow.hlsl').read_text(encoding='utf-8'), F3, [('UV1', uv(g, 1, 200), ''), ('VC', g.node(u.MaterialExpressionVertexColor, -1200, 300), ''), ('Time', time(g), ''), ('Warm', rgb(g, g.vector('Warm light', (1., .36, .06), '01 Glass', -1200, 500), -1000, 500), ''), ('Glow', g.scalar('Brightness (nits)', 4.2, '01 Glass', -1200, 600), '')], (), -500, 200, 'Lantern glass')
    finish(mat, c, (('', 'EMISSIVE_COLOR'),))
    mat, g = new_master('M_HC_Arch_Ember', used_with_nanite=True); wp = g.node(u.MaterialExpressionWorldPosition, -1400, 100)
    c = g.custom((SHADERS / 'arch_ember.hlsl').read_text(encoding='utf-8'), F3, [('Noise', macro(g, wp, .35, -1200, 300), 'RGBA'), ('N', g.node(u.MaterialExpressionVertexNormalWS, -1200, 500), ''), ('Time', time(g), ''), ('Glow', g.scalar('Brightness (nits)', 9., '01 Coals', -1200, 600), '')], (('Emissive', F3),), -500, 200, 'Embers')
    finish(mat, c, (('', 'BASE_COLOR'), ('Emissive', 'EMISSIVE_COLOR')))
    mat, g = new_master('M_HC_Arch_Flame', two_sided=True, blend_mode=u.BlendMode.BLEND_ADDITIVE, shading_model=u.MaterialShadingModel.MSM_UNLIT)
    c = g.custom((SHADERS / 'arch_flame.hlsl').read_text(encoding='utf-8'), F3, [('UV1', uv(g, 1, 200), ''), ('VC', g.node(u.MaterialExpressionVertexColor, -1200, 300), ''), ('Time', time(g), ''), ('Glow', g.scalar('Brightness (nits)', 3.0, '01 Fire', -1200, 500), '')], (), -500, 200, 'Flame')
    finish(mat, c, (('', 'EMISSIVE_COLOR'),))
    # Mud, trodden snow and pools on the street: the landscape's own layers, at its own coordinates (landscape.py, LAYERS).
    mat, g = new_master('M_HC_Arch_Decal', blend_mode=u.BlendMode.BLEND_TRANSLUCENT, material_domain=u.MaterialDomain.MD_DEFERRED_DECAL, tangent_space_normal=False); wp = g.node(u.MaterialExpressionWorldPosition, -1800, 100); D = '01 Decal'
    blur = g.node(u.MaterialExpressionRuntimeVirtualTextureSampleParameter, -1200, 1100, parameter_name='Street RVT', group=D, virtual_texture=u.load_asset(BIOME + '/RVT_HC_Ground'), material_type=u.RuntimeVirtualTextureMaterialType.BASE_COLOR_NORMAL_ROUGHNESS); mode = u.RuntimeVirtualTextureMipValueMode
    prop(blur, 'mip_value_mode', next(getattr(mode, k) for k in dir(mode) if k.upper().endswith('MIP_BIAS'))); bias = g.scalar('Street RVT blur (mips)', 4., D, -1450, 1160); assert any(M.connect_material_expressions(bias, '', blur, k) for k in ('Mip Bias', 'MipBias', 'MipValue', 'Mip Value')), 'mip bias pin'
    def laid(name, t, st, tile, y):                                    # a texture lying on the ground from above, tile in metres
        n = g.node(u.MaterialExpressionTextureSampleParameter2D, -1200, y, parameter_name=name, texture=t, sampler_type=st, group=D, sampler_source=WORLD_WRAP); g.link(g.custom('return P.xy*.01/Tile;', F2, [('P', wp, ''), ('Tile', tile, '')], (), -1500, y), '', n, 'UVs'); return n
    tile = g.scalar('Fill tile (m)', 3., D, -1800, 700); stones = laid('Setts (height in A)', tex_of('cobblestone_floor_001', 'D'), ST.SAMPLERTYPE_COLOR, g.scalar('Setts tile (m)', 2.4, D, -1800, 500), 500); fill = laid('Fill colour', tex_of('snow_02', 'D'), ST.SAMPLERTYPE_COLOR, tile, 700); filln = laid('Fill normal', tex_of('snow_02', 'N'), ST.SAMPLERTYPE_NORMAL, tile, 900)
    ins = [('UV0', uv(g, 0, 200), ''), ('Noise', macro(g, wp, 2.6, -1200, 300, flat=True), 'RGBA'), ('Stones', stones, 'A'), ('Fill', fill, 'RGB'), ('FillN', filln, 'RGB'), ('StreetBlur', blur, 'BaseColor'), ('StreetN', blur, 'Normal'), ('Tint', rgb(g, g.vector('Tint', (1., 1., 1.), D, -1200, 1300), -1000, 1300), '')]
    for k, (key, name, v) in enumerate((('Amount', 'Amount', .7), ('Break', 'Broken up', 1.), ('Ragged', 'Ragged', .45), ('Most', 'Densest', .62), ('Stand', 'Stones stand out', 1.), ('Band', 'Edge softness', .26), ('Opacity', 'Opacity', 1.), ('Desat', 'Desaturate', .5), ('Relief', 'Relief', .8), ('Slush', 'Slush at the edge', 0.), ('Level', 'Level surface', 0.), ('Graded', 'Takes the ground grade', 1.), ('OffSnow', 'Not on snow', 0.))): ins.append((key, g.scalar(name, v, D, -1450, 1400 + k * 70), ''))
    for k, (key, n) in enumerate((('GDesat', 'GroundDesat'), ('GBright', 'GroundBright'))): ins.append((key, g.grade(n, -1450, 2400 + k * 80), ''))
    ins.append(('GTint', rgb(g, g.grade('GroundTint', -1450, 2600), -1200, 2600), ''))
    c = g.custom((SHADERS / 'arch_decal.hlsl').read_text(encoding='utf-8'), F1, ins, (('ColourOut', F3), ('NormalOut', F3)), -500, 200, 'Patch')
    assert M.connect_material_property(g.scalar('Roughness', .8, D, -500, 500), '', u.MaterialProperty.MP_ROUGHNESS); finish(mat, c, (('ColourOut', 'BASE_COLOR'), ('NormalOut', 'NORMAL'), ('', 'OPACITY')))
    for name, sid, tile, target, desat, more in (
            ('Mud', 'brown_mud_02', 2.5, (.046, .040, .034), .5, (('Amount', .95), ('Densest', .55), ('Ragged', .6), ('Macro size (m)', 3.1), ('Edge softness', .35), ('Opacity', .85), ('Roughness', .5), ('Not on snow', 1.))),
            ('Snow', 'snow_02', 3., (.470, .510, .560), .5, (('Slush at the edge', .28), ('Takes the ground grade', 0.))),
            ('Wet', 'cobblestone_floor_001', 2.4, (.045, .047, .053), .6, (('Amount', 1.1), ('Densest', .58), ('Ragged', .2), ('Macro size (m)', 4.3), ('Broken up', .95), ('Stones stand out', 1.35), ('Edge softness', .22), ('Opacity', .92), ('Roughness', .06), ('Relief', 0.), ('Level surface', 1.), ('Not on snow', 1.)))):
        make_instance('MI_HC_Arch_Decal' + name, mat, [('Fill colour', tex_of(sid, 'D')), ('Fill normal', tex_of(sid, 'N'))], (('Fill tile (m)', tile), ('Desaturate', desat)) + more, (('Tint', tint_for(sid, target, desat)),))


def arch_materials():
    exec(compile((here / 'grade.py').read_text(encoding='utf-8-sig'), 'grade.py', 'exec'), globals())
    only = [s for s in os.environ.get('HC_ARCH_ONLY', '').split(',') if s in LOOK4]      # HC_ARCH_ONLY=Hide,HallCloth: just these instances, the masters stay as they are
    if only: m = u.load_asset(AMAT + '/M_HC_Arch_Master')
    else: m = arch_master(); small_masters()
    for slot, (t, target, desat, contrast, wet, snow, grime, foot, blend, rs, nrm, mb, aoa) in LOOK4.items():
        if only and slot not in only: continue
        mean = {'T_HC_Trim_Stone': [TRIMS['stone']['mean']] * 3, 'T_HC_Trim_TimberIron': [TRIMS['timber']['mean']] * 3, 'T_HC_Hall_Cloth': CLOTH}.get(t) or TRIMS['means'].get(t) or {'cobblestone_floor_001': (.17, .16, .14), 'snow_02': (.375, .374, .383)}[t]
        make_instance('MI_HC_Arch_' + slot, m, [('Colour', tex_of(t, 'D')), ('Normal', tex_of(t, 'N')), ('AO Roughness Metal', tex_of(t, 'M'))],
                      [('Desaturate', desat), ('Contrast', contrast), ('Wet', wet), ('Snow', snow), ('Grime', grime), ('Moss', MOSS.get(slot, 0.)), ('Splash at the foot', foot), ('Ground blend height (m)', max(blend, .001)), ('Ground blend on flat parts', 1. if slot == 'Drift' else .3), ('Ground blur (mips)', 1.5 if slot == 'Drift' else 3.5), ('Roughness scale', rs), ('Normal strength', nrm), ('Metal brightness', mb), ('AO strength', aoa), ('Metal', 1. if slot == 'TrimTimber' else 0.)],
                      [('Mean colour of the texture', mean), ('Albedo', target)], [('Touches the ground', blend > 0 or foot > 0)])
    log(('Arch materials', only or len(LOOK4)))


def slot_material(slot): return u.load_asset(assets + '/Town/MI_VX_Crag' if slot == 'Crag' else AMAT + '/' + {'Glass': 'M_HC_Arch_Window', 'Glow': 'M_HC_Arch_Glow', 'Ember': 'M_HC_Arch_Ember', 'Flame': 'M_HC_Arch_Flame', 'Falls': 'M_HC_Falls'}.get(slot.rstrip('0123'), 'MI_HC_Arch_' + slot))


def arch_meshes(only=None):
    u.SystemLibrary.execute_console_command(world, 'Interchange.FeatureFlags.Import.FBX 0'); only = only or [s for s in os.environ.get('HC_ARCH_ONLY', '').split(',') if s]; done = []; left = []; same = 0; t0 = time.time(); budget = float(os.environ.get('HC_ARCH_SECONDS', '330'))
    for name in sorted({f.stem for d in (AFBX, ATRIPO) for f in d.glob('SM_HA_*.json')}):
        if only and name[6:] not in only: continue
        f = arch_json(name); info = traits(name); nanite, rt, fallback, field = info['nanite'], info['rt'], info['fallback'], info['field']; path = mesh_path(name); ensure_dir(path.rsplit('/', 1)[0])
        stamp = hashlib.sha1(f.with_suffix('.fbx').read_bytes() + (IMPORT_VERSION + str(fallback)).encode() + (b'' if name.startswith(BIG) or not nanite else repr((rt, field)).encode())).hexdigest()
        if info.get('resident'): stamp = hashlib.sha1((stamp + 'resident %d' % info['resident']).encode()).hexdigest()
        if info.get('source') == 'Tripo': stamp = hashlib.sha1((stamp + repr([info.get(k) for k in ('albedo', 'metal', 'desat', 'snow', 'wet', 'blend') + (('bright',) if info.get('bright', 6.) != 6. else ())] + ([TRIPO_MOSS[name]] if name in TRIPO_MOSS else []))).encode() + b''.join((ATRIPO / ('%s_%s.png' % (info['texture'], t))).read_bytes() for t in 'DNM')).hexdigest()
        had = {str(s.get_editor_property('material_slot_name')).split('.')[0] for s in u.load_asset(path).get_editor_property('static_materials')} if lib.does_asset_exist(path) else set()
        if had and (any(s.startswith('Tripo') for s in had) != (info.get('source') == 'Tripo') or info.get('source') != 'Tripo' and had - set(info['slots'])):
            u.SystemLibrary.collect_garbage(); assert lib.delete_asset(path), path      # a re-import keeps the old material slots, and one see-through slot is enough to switch Nanite off: such a mesh starts fresh
        if lib.does_asset_exist(path) and lib.get_metadata_tag(u.load_asset(path), 'HC_Source') == stamp: same += 1; continue
        if time.time() - t0 > budget: left.append(name[6:]); continue
        if lib.does_asset_exist(path):                                   # importing over a mesh takes the options stored in it, and keeps this build setting
            m = u.load_asset(path); aid = m.get_editor_property('asset_import_data'); bs = _sme.get_lod_build_settings(m, 0)
            for k, v in (('compute_weighted_normals', False), ('build_nanite', nanite), ('distance_field_resolution_scale', field)): prop(aid, k, v)
            if nanite and _sme.get_lod_count(m) > 1: _sme.remove_lods(m)
            if abs(bs.get_editor_property('distance_field_resolution_scale') - field) > 1e-3: prop(bs, 'distance_field_resolution_scale', field); _sme.set_lod_build_settings(m, 0, bs)
        task = u.AssetImportTask(); task.filename = str(f.with_suffix('.fbx')); task.destination_path = path.rsplit('/', 1)[0]; task.automated = True; task.save = False; task.replace_existing = True
        o = u.FbxImportUI(); prop(o, 'automated_import_should_detect_type', False); o.mesh_type_to_import = u.FBXImportType.FBXIT_STATIC_MESH; o.import_mesh = True; o.import_materials = False; o.import_textures = False; o.import_as_skeletal = False
        d = o.static_mesh_import_data
        for k, v in (('convert_scene_unit', True), ('auto_generate_collision', False), ('one_convex_hull_per_ucx', True), ('combine_meshes', False), ('generate_lightmap_u_vs', False), ('vertex_color_import_option', u.VertexColorImportOption.REPLACE), ('normal_import_method', u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS), ('compute_weighted_normals', False), ('build_nanite', nanite), ('distance_field_resolution_scale', field)): prop(d, k, v)
        task.options = o; tools.import_asset_tasks([task]); m = u.load_asset(path); assert m, name
        # Every changed setting rebuilds the mesh and its distance field (9 seconds for a house), so set only what differs: a mesh
        # that was imported before keeps its settings and costs one build. Nanite first, without a build of its own; all slots at once.
        ns = m.get_editor_property('nanite_settings'); want = {'enabled': nanite}
        # resident: how many KB of a landmark always stay loaded. Nanite's own minimum (32 KB) shows a gatehouse without spires and windows until its pages arrive.
        if nanite: want.update(fallback_target=u.NaniteFallbackTarget.PERCENT_TRIANGLES, fallback_percent_triangles=fallback, target_minimum_residency_in_kb=int(info.get('resident', 0)))
        diff = {k: v for k, v in want.items() if (abs(ns.get_editor_property(k) - v) > 1e-4 if isinstance(v, float) else ns.get_editor_property(k) != v)}
        for k, v in diff.items(): prop(ns, k, v)
        if diff: _sme.set_nanite_settings(m, ns, apply_changes=False)
        slots = list(m.get_editor_property('static_materials')); mats = []
        for sm in slots:
            slot = str(sm.get_editor_property('material_slot_name')).split('.')[0]; mi = tripo_material(info) if slot == 'Tripo' else slot_material(slot); assert mi, (name, slot); mats.append(mi)
        if [sm.get_editor_property('material_interface') for sm in slots] != mats:
            for sm, mi in zip(slots, mats): prop(sm, 'material_interface', mi)
            prop(m, 'static_materials', slots)
        bs = _sme.get_lod_build_settings(m, 0); want = dict(use_full_precision_u_vs=True, recompute_normals=False, compute_weighted_normals=False, recompute_tangents=True, use_mikk_t_space=True, remove_degenerates=True, generate_lightmap_u_vs=False, distance_field_resolution_scale=field)
        odd = [k for k, v in want.items() if (abs(bs.get_editor_property(k) - v) > 1e-3 if isinstance(v, float) else bs.get_editor_property(k) != v)]; log(('Settings', name[6:], 'nanite', diff, 'materials set', [sm.get_editor_property('material_interface') for sm in slots] == mats, 'build', odd))
        if diff or odd:
            for k, v in want.items(): prop(bs, k, v)
            _sme.set_lod_build_settings(m, 0, bs)
        if not nanite and info['triangles'] > 700:
            op = u.StaticMeshReductionOptions(); prop(op, 'auto_compute_lod_screen_size', False); prop(op, 'reduction_settings', [u.StaticMeshReductionSettings(1., 1.), u.StaticMeshReductionSettings(.45, .16), u.StaticMeshReductionSettings(.15, .06)]); _sme.set_lods(m, op)
        # Street clutter stays out of ray tracing; houses, the bridge and the refuge keep a light stand-in.
        if m.get_editor_property('support_ray_tracing') != rt: prop(m, 'support_ray_tracing', rt)
        b = m.get_editor_property('body_setup')
        if info['hulls']: n = _sme.get_convex_collision_count(m) + _sme.get_simple_collision_count(m); assert n >= info['hulls'], (name, 'hulls', n, info['hulls'])
        if b: b.modify(); prop(b, 'collision_trace_flag', u.CollisionTraceFlag.CTF_USE_SIMPLE_AS_COMPLEX)
        got = m.get_editor_property('nanite_settings'); assert got.get_editor_property('enabled') == nanite and [sm.get_editor_property('material_interface') for sm in m.get_editor_property('static_materials')] == mats and _sme.get_lod_build_settings(m, 0).get_editor_property('use_full_precision_u_vs'), (name, 'settings did not stick')
        lib.set_metadata_tag(m, 'HC_Source', stamp); m.modify(); lib.save_loaded_asset(m, False); done.append((name[6:], _sme.get_number_verts(m, 0), info['hulls']))
    log(('Arch meshes', len(done), done, 'unchanged', same, 'left', len(left), left))
    if left and 'place' in STAGES: raise RuntimeError('meshes left to import, run the meshes stage again before place: %s' % left)


AMBER, FIRE = (1., .37, .085), (1., .31, .055)
# Every flame and lantern: candela, reach (m), colour, size of the source (cm). They are the only warm light there. The reach is short
# (a sixth less than in the first version), so the upper storeys and the middle of the street stay in the blue light of the sky.
FLAMES = {'lantern': (7., 3.5, AMBER, 6.), 'gate': (12., 5.4, AMBER, 8.), 'hand': (5., 4.0, AMBER, 5.), 'street': (24., 6.6, AMBER, 9.), 'forge': (12., 4.3, FIRE, 18.), 'coals': (1.6, 1.4, FIRE, 12.), 'fire': (30., 8., FIRE, 13.), 'street fire': (22., 5.6, FIRE, 13.),
          'hall': (22., 9., AMBER, 9.), 'candles': (9., 5., AMBER, 14.), 'brazier': (22., 7., FIRE, 13.),
          'hearth': (44., 14., (1., .40, .11), 30.), 'pier': (12., 5.8, (1., .42, .12), 7.), 'aisle': (24., 8., (1., .42, .12), 7.), 'smithy': (34., 6., (1., .33, .07), 20.),      # the throne hall (hub.py)
          'stair': (14., 5.5, AMBER, 9.), 'vault': (8., 6.2, (1., .50, .21), 8.), 'pillar': (26., 7.5, AMBER, 9.), 'room': (9., 5., AMBER, 7.), 'terrace': (11., 4.8, AMBER, 9.),
          'portal': (60., 10.5, AMBER, 9.), 'arcade': (27., 7.2, AMBER, 8.), 'post': (60., 10., AMBER, 9.)}      # the citadel (16 to 20): the front of its gate, the lanterns under its vaults, its lamp posts
HOODED = ('lantern', 'gate', 'street', 'stair', 'arcade')                     # their iron crown keeps the light off everything above it: the light profile IES_HC_Lantern
SHADOWED = ('hearth',)


def light_profile():
    path = ATEX + '/IES_HC_Lantern'
    if not lib.does_asset_exist(path):
        t = u.AssetImportTask(); t.filename = str(ASRC / 'IES_HC_Lantern.ies'); t.destination_path = ATEX; t.destination_name = 'IES_HC_Lantern'; t.automated = True; t.save = False; t.replace_existing = True; tools.import_asset_tasks([t]); lib.save_loaded_asset(u.load_asset(path), False)
    a = u.load_asset(path); assert isinstance(a, u.TextureLightProfile), a; return a


# extinction per metre. A local fog volume needs a radial and a height density: the engine multiplies the two, with one of them at 0 it draws nothing.
MIST = dict(pos=(0., 84., 166.), radius_m=26., extinction=.03, height=20., falloff=1., albedo=(.70, .80, .94))


LAMPS = []                                                         # labels of the lights placed by light()
def tag(a): prop(a, 'tags', list(a.tags) + [u.Name(STEP4_TAG)]); return a


def tune(c, kind, shadows=False):
    cd, reach, col, size = FLAMES[kind]; c.set_mobility(u.ComponentMobility.MOVABLE); c.set_cast_shadows(shadows or kind in SHADOWED); c.set_intensity(cd); c.set_attenuation_radius(reach * 100); c.set_light_color(u.LinearColor(*col, 1)); prop(c, 'source_radius', size)
    if kind in HOODED: c.set_ies_texture(light_profile()); prop(c, 'use_ies_brightness', False); c.set_world_rotation(u.Rotator(pitch=-90), False, True)      # 0 degrees of a profile is the light's own forward: turn it down


def light(label, x, y, z, kind, shadows=False):
    LAMPS.append(label); tune(tag(spawn(u.PointLight, label, (x, y, z), group='Step4/Light')).get_component_by_class(u.PointLightComponent), kind, shadows)


def flame(label, x, y, z, s):
    f = tag(spawn(u.StaticMeshActor, label, (x, y, z), u.Rotator(yaw=20), 'Step4/Light')); f.set_actor_scale3d(u.Vector(s, s, s)); k = f.static_mesh_component; k.set_static_mesh(u.load_asset(AMESH + '/Props/SM_HA_Flame')); k.set_collision_profile_name('NoCollision'); k.set_collision_enabled(u.CollisionEnabled.NO_COLLISION); k.set_cast_shadow(False)


def put_plan(plan):
    """The meshes of a plan (the .json of a zone script) with their flames, lamps and daylight. The hub map uses it too."""
    cache = {}
    for label, q in plan['actors'].items():
        name = q['mesh']
        if name not in cache: cache[name] = u.load_asset(mesh_path(name)); assert cache[name], name
        a = tag(spawn(u.StaticMeshActor, label, q['at'], u.Rotator(yaw=-q['yaw'], pitch=q.get('pitch', 0.), roll=q.get('roll', 0.)), 'Step4/' + q['group'])); a.set_actor_scale3d(u.Vector(*q['scale'])); c = a.static_mesh_component; c.set_static_mesh(cache[name]); c.set_collision_profile_name('BlockAll')
        if q.get('tall'): b = cache[name].get_bounding_box(); a.set_actor_scale3d(u.Vector(1, 1, 1) * (q['tall'] * 100. / (b.max.z - b.min.z)))      # a tree: its height in metres
        prop(c, 'receives_decals', False)                                # the ground patches would run down walls, kerbs and drifts as streaks
        if traits(name).get('water'):                                    # falling water: nothing stands on it, no shadow, no bounce
            c.set_collision_profile_name('NoCollision'); c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION); c.set_cast_shadow(False)
            for k, v in (('visible_in_ray_tracing', False), ('affect_dynamic_indirect_lighting', False), ('affect_distance_field_lighting', False), ('translucency_sort_priority', -1)): prop(c, k, v)      # drawn before its own spray
        t = math.radians(q['yaw']); sx, sy, sz = q['scale']; x0, y0, z0 = q['at']
        for i, l in enumerate([] if name.startswith('SM_HA_Row') else plan['lights'].get(name, [])):
            lx, ly, lz = l['at'][0] * sx, l['at'][1] * sy, l['at'][2] * sz; x, y, z = x0 + math.cos(t) * lx - math.sin(t) * ly, y0 + math.sin(t) * lx + math.cos(t) * ly, z0 + lz
            if l['kind'] == 'flame': flame('%s_Flame' % label, x, y, z, .46)
            else: light('Light_%s_%s_%d' % (label, l['kind'], i), x, y, z, l['kind'])
        i = traits(name)
        if q.get('lamp'): light('Light_' + label, x0, y0, z0 + sum(i.get('glow_z', (2.733, 3.231))) / 2 * q['scale'][2], q['lamp'])      # a lamp on a post
        if name == 'SM_HA_Brazier' or i.get('ember_z'):                  # a fire basket: flames on its coals, the light just above its rim
            s = q['scale'][2]; top = i['ember_z'][1] if i.get('ember_z') else .78; flame(label + '_Flame', x0, y0, z0 + (top - .06) * s, s * i.get('flame', 1.)); light('Light_%s_fire' % label, x0, y0, z0 + i.get('light_z', max(top, i['size'][2]) + .18) * s, q.get('fire') or i.get('fire', 'fire'), bool(q.get('shadows')))
    # Daylight at the mouths of vaults and passages: a soft light the size of the opening, in the colour of the sky. Lumen alone leaves deep stone rooms black.
    for label, q in plan.get('portals', {}).items():
        c = tag(spawn(u.RectLight, 'Daylight_' + label, q['at'], u.Rotator(pitch=q.get('pitch', 0.), yaw=q['az'] - 90.), 'Step4/Light')).get_component_by_class(u.RectLightComponent); c.set_mobility(u.ComponentMobility.MOVABLE); w, h = q['size']
        for k, v in dict(intensity_units=u.LightUnits.CANDELAS, intensity=q['cd'], source_width=w * 100., source_height=h * 100., barn_door_angle=88., barn_door_length=5., attenuation_radius=q['reach'] * 100., cast_shadows=bool(q.get('shadows')), light_color=u.Color(**dict(zip('rgba', (*q.get('colour', (226, 233, 246)), 255)))), specular_scale=.25, indirect_lighting_intensity=q.get('bounce', 0.)).items(): prop(c, k, v)


def arch_place():
    """Put Step 4 on the map. Safe to run again: it first removes what it placed before and the old actors it owns."""
    own = {'HCW_' + s for s in PLAN['owned']}; acts = actors.get_all_level_actors()
    old = [a for a in acts if a.get_actor_label() in own or u.Name(STEP4_TAG) in a.tags]; log(('Step 4 replaces', len(old)))
    if old: actors.destroy_actors(old)
    hide_retired(); LAMPS.clear(); put_plan(PLAN); place_spray(); place_travel('biome')
    # The street lamps keep their old lights (HCW_Amber_nn), at the new glass.
    glass = sum(traits('SM_HA_Lamp').get('glow_z', (3.27, 3.39))) / 2 if arch_json('SM_HA_Lamp').exists() else 3.33
    for a in actors.get_all_level_actors():
        lab = a.get_actor_label()
        if lab.startswith('HCW_Amber_') and 'VillageLamp_' + lab[-2:] in PLAN['actors']: x, y, z = PLAN['actors']['VillageLamp_' + lab[-2:]]['at']; a.set_actor_location(vec(x, y, z + glass), False, True); tune(a.get_component_by_class(u.PointLightComponent), 'street')
    for label, q in PLAN['actors'].items():
        if label.startswith('UpperLamp_'): x, y, z = q['at']; light('Light_' + label, x, y, z + glass, 'stair')
    # Thin mist in the street beyond the bridge (paintings 08, 09 and 11). It takes its light from the sky and the lamps.
    x, y, z = MIST['pos']; v = tag(spawn(u.LocalFogVolume, 'StreetMist', (x, y, z), group='Step4/Light')); v.set_actor_scale3d(u.Vector(1, 1, 1) * (MIST['radius_m'] * .2)); k = v.get_component_by_class(u.LocalFogVolumeComponent)
    for n, q in (('radial_fog_extinction', MIST['extinction']), ('height_fog_extinction', MIST['height']), ('height_fog_falloff', MIST['falloff']), ('fog_albedo', u.LinearColor(*MIST['albedo'], 1))): prop(k, n, q)
    n = arch_decals(); arch_cameras(); log(('Step 4 placed', len(PLAN['actors']), 'lights', len(LAMPS), 'decals', n))


def arch_cameras():
    """The camera actors and views.json follow the table in cameras.py, as in town.py."""
    src = (here / 'cameras.py').read_text(encoding='utf-8-sig'); table = eval(src[src.index('views=') + 6:src.index('for k,x,y,z,az')]); have = {a.get_actor_label(): a for a in actors.get_all_level_actors() if isinstance(a, u.CameraActor)}; moved = []
    gone = [k for k in have if k.startswith('HCW_View_') and k[9:] not in [v[0] for v in table]]; [actors.destroy_actor(have[k]) for k in gone]      # view 21 has its own map (hub.py)
    for k, x, y, z, az, pitch, fov in table:
        a = have['HCW_View_' + k]; r = u.Rotator(yaw=az - 90, pitch=pitch)
        if a.get_actor_location().distance(vec(x, y, z)) > .5 or abs(a.camera_component.get_editor_property('field_of_view') - fov) > .01 or a.get_actor_forward_vector().dot(r.get_forward_vector()) < .999999: a.modify(); a.set_actor_location_and_rotation(vec(x, y, z), r, False, True); a.camera_component.modify(); prop(a.camera_component, 'field_of_view', float(fov)); moved.append(k)
    (out / 'views.json').write_text(json.dumps(table)); log(('Cameras', len(table), 'moved', moved, 'gone', gone))


def arch_decals():
    """Mud, trodden snow and wet patches: along the feet of the street fronts, the bridge and the refuge, and down the street itself."""
    rng = __import__('random').Random(44); mats = [u.load_asset(AMAT + '/MI_HC_Arch_Decal' + k) for k in ('Mud', 'Snow', 'Wet')]; prof = site['village']['profile']; count = 0
    up = [p[:3] for p in site['road'] if 101 < p[1] < 279]; flights = ((69.5, 72.4), (77.1, 85.1), (87.6, 95.4), (97.6, 101.6), (104, 126), (136, 158), (169, 190), (203.2, 205.7))
    def road_at(y):
        for a, b in zip(prof + up, (prof + up)[1:]):
            if a[1] <= y <= b[1] and b[1] > a[1]: t = (y - a[1]) / max(b[1] - a[1], 1e-6); return a[0] + (b[0] - a[0]) * t, a[2] + (b[2] - a[2]) * t
    def patch(x, y, z, yaw, l, w, k):
        nonlocal count
        a = tag(spawn(u.DecalActor, 'GroundPatch_%03d' % count, (x, y, z), u.Rotator(pitch=-90, yaw=-yaw), 'Step4/Decals')); a.decal.set_editor_property('decal_size', u.Vector(70, l * 50, w * 50)); a.set_decal_material(mats[k]); prop(a.decal, 'fade_screen_size', .012); prop(a, 'is_spatially_loaded', False); count += 1
    for label, q in PLAN['actors'].items():
        if label.startswith('House_') and 'SM_HA_House' in q['mesh']:
            w, d = q['plan']; x, y, z = q['at']; r = road_at(y)
            if not r: continue
            if q['group'].startswith('UpperVillage') and any(a < y < b for a, b in flights) or label[6:8] in ('44', '57'): continue      # its front stands beside a flight, or below the lane
            s = 1 if x < r[0] else -1; v = y - d / 2 + .8
            while v < y + d / 2 - .4:
                h = road_at(v); h and patch(x + s * (w / 2 + rng.uniform(.35, .8)), v, h[1] + .1, 90 + rng.uniform(-8, 8), rng.uniform(2.6, 4.2), rng.uniform(1.6, 2.6), int(rng.random() < .6)); v += rng.uniform(1.8, 3.)
    for x, y in ((-3.4, 56.2), (3.5, 56.1), (-6.8, 56.0), (6.9, 56.), (-2.9, 59.), (2.9, 62.), (5.4, 33.6), (6.2, 38.6), (4.7, 35.), (-3.2, 20.6), (4.6, 22.)):
        h = road_at(y); patch(x, y, h[1] + .1, rng.uniform(0, 180), rng.uniform(2.6, 3.8), rng.uniform(1.7, 2.6), int(rng.random() < .5))
    y = -33.
    while y < 55.:                                                       # the street: wet in the middle, snow towards the kerbs
        h = road_at(y); o = rng.uniform(-2.9, 2.9); k = rng.choices((0, 1, 2), (.16, .62, .22) if abs(o) > 1.5 else (.14, .34, .52))[0]
        patch(h[0] + o, y, h[1] + .1, 90 + rng.uniform(-50, 50), rng.uniform(2.2, 4.8), rng.uniform(1.4, 2.8), k); y += rng.uniform(.9, 2.0)
    y = 72.8
    while y < 276.:                                                      # the landings, the square and the lane of the upper village
        h = road_at(y); near = next((b for a, b in flights if a - .5 < y < b + .2), None)
        if near: y = near + .6; continue
        w = 2.4 if y < 205 else 1.9; o = rng.uniform(-w, w); k = rng.choices((0, 1, 2), (.12, .66, .22) if abs(o) > w * .55 else (.12, .34, .54))[0]; patch(h[0] + o, y, h[1] + .1, 90 + rng.uniform(-50, 50), rng.uniform(2., 4.2), rng.uniform(1.3, 2.5), k); y += rng.uniform(1.1, 2.3)
    return count


for _f in ('arch_rock.py', 'fog_volumes.py', 'woods.py', 'arch_water.py', 'travel_doors.py'): exec(compile((here / _f).read_text(encoding='utf-8'), _f, 'exec'), globals())
for _s in STAGES: log(('Stage', _s)); {'textures': arch_textures, 'materials': arch_materials, 'meshes': arch_meshes, 'rock': arch_rock, 'fog': fog_volumes, 'woods': woods, 'water': arch_water, 'doors': lambda: place_travel('biome'), 'place': arch_place}[_s]()
