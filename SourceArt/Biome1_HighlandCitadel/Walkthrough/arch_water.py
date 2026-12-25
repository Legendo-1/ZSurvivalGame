"""The Weeping Falls of views 12 to 14, run by arch.py (HC_ARCH=water): their material, meshes and spray.
waterfall.py makes the meshes, the textures and Architecture/step4_water.json. No collision, no shadows, not in ray tracing."""
WATER = STEP4_PLANS.get('water', dict(actors={}, owned=[], lights={}, portals={}))
FX = AHOME + '/Effects'


def falls_material():
    """M_HC_Falls (falls.hlsl): foam and dark water that move with the fall, lit only by the light of the scene. See-through, so it fades softly into rock and pools."""
    for name, comp in (('T_HC_Falls', TC.TC_MASKS), ('T_HC_Falls_N', TC.TC_NORMALMAP)): import_texture(ASRC / (name + '.png'), ATEX, name, False, comp)
    mat, g = new_master('M_HC_Falls', tangent_space_normal=False, two_sided=True, blend_mode=u.BlendMode.BLEND_TRANSLUCENT, translucency_lighting_mode=u.TranslucencyLightingMode.TLM_SURFACE, has_pixel_animation=False, use_material_attributes=False)
    tex = lambda name, t, y: g.node(u.MaterialExpressionTextureObjectParameter, -1200, y, parameter_name=name, texture=u.load_asset(ATEX + '/' + t), group='01 Water', sampler_type=ST.SAMPLERTYPE_NORMAL if t.endswith('_N') else ST.SAMPLERTYPE_MASKS)
    vc = g.node(u.MaterialExpressionVertexColor, -1500, 300); node = lambda cls, y, **k: g.node(cls, -1200, y, **k)
    ins = [('UV0', node(u.MaterialExpressionTextureCoordinate, 0, coordinate_index=0), ''), ('Time', node(u.MaterialExpressionTime, 100), ''), ('Tex', tex('Patterns', 'T_HC_Falls', 200), ''), ('TexN', tex('Relief map', 'T_HC_Falls_N', 450), ''),
           ('VC', g.custom('return float4(C.rgb,A);', F4, [('C', vc, ''), ('A', vc, 'A')], (), -1200, 700), ''), ('N', node(u.MaterialExpressionVertexNormalWS, 800), ''), ('V', node(u.MaterialExpressionCameraVectorWS, 900), ''), ('GBright', g.grade('ArchBright', -1200, 1000), ''),
           ('SceneZ', node(u.MaterialExpressionSceneDepth, 1700), ''), ('Z', node(u.MaterialExpressionPixelDepth, 1800), ''), ('Height', g.custom('return P.z / 100.;', F1, [('P', node(u.MaterialExpressionWorldPosition, 1900), '')], (), -1000, 1900), '')]
    for k, (key, name, v) in enumerate((('Deep', 'Water colour', (.020, .034, .038)), ('Foam', 'Foam colour', (.64, .73, .81)))): ins.append((key, rgb(g, g.vector(name, v, '01 Water', -1400, 1100 + k * 100), -1200, 1100 + k * 100), ''))
    for k, (key, name, v) in enumerate((('Speed', 'Speed', 1.), ('Flow', 'Amount of water', 1.35), ('Relief', 'Relief', 1.1), ('Soften', 'Soft meeting with rock (cm)', 60.), ('Blur', 'Soft edges (mips)', 2.), ('MistTop', 'Lost in the mist below (m)', 205.), ('MistDeep', 'Hardly seen below (m)', 125.))): ins.append((key, g.scalar(name, v, '02 Edges' if k > 2 else '01 Water', -1200, 1300 + k * 60), ''))
    c = g.custom((SHADERS / 'falls.hlsl').read_text(encoding='utf-8'), F3, ins, (('NormalOut', F3), ('RoughOut', F1), ('AOOut', F1), ('OpacityOut', F1)), -500, 200, 'Falling water')
    return finish(mat, c, (('', 'BASE_COLOR'), ('NormalOut', 'NORMAL'), ('RoughOut', 'ROUGHNESS'), ('AOOut', 'AMBIENT_OCCLUSION'), ('OpacityOut', 'OPACITY')))


def mist_material():
    """M_HC_Mist (mist.hlsl): see-through spray, lit by the light volume around it."""
    mat, g = new_master('M_HC_Mist', blend_mode=u.BlendMode.BLEND_TRANSLUCENT, translucency_lighting_mode=u.TranslucencyLightingMode.TLM_VOLUMETRIC_NON_DIRECTIONAL, used_with_niagara_sprites=True); pc = g.node(u.MaterialExpressionParticleColor, -1500, 300)
    ins = [('UV0', g.node(u.MaterialExpressionTextureCoordinate, -1200, 0, coordinate_index=0), ''), ('Time', g.node(u.MaterialExpressionTime, -1200, 100), ''), ('Tex', g.node(u.MaterialExpressionTextureObjectParameter, -1200, 200, parameter_name='Patterns', texture=u.load_asset(ATEX + '/T_HC_Falls'), group='01 Mist', sampler_type=ST.SAMPLERTYPE_MASKS), ''),
           ('PC', g.custom('return float4(C.rgb,A);', F4, [('C', pc, ''), ('A', pc, 'A')], (), -1200, 400), ''), ('Rnd', g.node(u.MaterialExpressionParticleRandom, -1200, 500), ''), ('SceneZ', g.node(u.MaterialExpressionSceneDepth, -1200, 600), ''), ('Z', g.node(u.MaterialExpressionPixelDepth, -1200, 700), ''),
           ('Tint', rgb(g, g.vector('Colour', (.62, .70, .77), '01 Mist', -1400, 800), -1200, 800), ''), ('GBright', g.grade('ArchBright', -1200, 900), '')]
    for k, (key, name, v) in enumerate((('Break', 'Broken up', .85), ('Meet', 'Soft meeting (cm)', 220.), ('Near', 'Fades near the eye (cm)', 260.))): ins.append((key, g.scalar(name, v, '01 Mist', -1200, 1000 + k * 80), ''))
    c = g.custom((SHADERS / 'mist.hlsl').read_text(encoding='utf-8'), F3, ins, (('OpacityOut', F1),), -500, 200, 'Mist')
    finish(mat, c, (('', 'BASE_COLOR'), ('OpacityOut', 'OPACITY')))
    make_instance('MI_HC_Mist_Drops', mat, scalars=(('Broken up', 0.), ('Soft meeting (cm)', 6.), ('Fades near the eye (cm)', 60.)), vectors=(('Colour', (.80, .86, .92)),))


# Lightweight Niagara emitters have no Python interface; HCPolish sets their properties as text. A value: a number or a tuple, a pair [from, to], or curves.
def _row(v): return ','.join('%.6f' % x for x in (v if isinstance(v, tuple) else (v,)))
def spread(v):
    if isinstance(v, list): return '(Mode=%s,ChannelConstantsAndRanges=(%s,%s))' % ('NonUniformRange' if isinstance(v[0], tuple) else 'UniformRange', _row(v[0]), _row(v[1]))
    return '(Mode=%s,ChannelConstantsAndRanges=(%s))' % ('NonUniformConstant' if isinstance(v, tuple) else 'UniformConstant', _row(v))
def curves(*channels): return '(Mode=NonUniformCurve,ChannelCurves=(%s),MaxLutSampleCount=64)' % ','.join('(Keys=(%s))' % ','.join('(InterpMode=RCIM_Linear,Time=%f,Value=%f)' % k for k in c) for c in channels)


def emitter(e, rate, life, box, size, velocity, colour, drag=.4, gravity=0., curl=0., spin=8., grow=1.7, bounds=(1500, 1500, 1500), material='M_HC_Mist', streak=False, fade=((0., 0.), (.18, 1.), (.55, .7), (1., 0.))):
    """One emitter: puffs (or, with streak, drops drawn along their flight) born in a box in front of the falls; x runs across the fall, y away from the rock. Centimetres."""
    L = u.HCPolishLib
    def put(o, k, v): r = L.set_text(o, k, v); assert r == 'OK', (o.get_name() if o else None, k, r)
    def module(name): m = u.find_object(e, 'NiagaraStatelessModule_%s_0' % name); assert m, name; put(m, 'bModuleEnabled', 'True'); return m
    put(e, 'FixedBounds', '(Min=(X=-%d,Y=-%d,Z=-%d),Max=(X=%d,Y=%d,Z=%d),IsValid=True)' % (bounds * 2)); put(e, 'SpawnInfos', '((Type=Rate,Rate=(Min=%f,Max=%f,Mode=UniformConstant,ChannelConstantsAndRanges=(%f))))' % (rate, rate, rate))
    m = module('InitializeParticle'); put(m, 'LifetimeDistribution', spread(list(life))); put(m, 'SpriteSizeDistribution', spread(size)); put(m, 'SpriteRotationDistribution', spread(0. if streak else [0., 360.])); put(m, 'ColorDistribution', spread(colour))
    m = module('ShapeLocation'); put(m, 'ShapePrimitive', 'Box'); put(m, 'BoxSize', spread(tuple(float(x) for x in box)))
    m = module('AddVelocity'); put(m, 'VelocityType', 'Linear'); put(m, 'LinearVelocityDistribution', spread(velocity)); put(module('Drag'), 'DragDistribution', spread(drag)); put(module('GravityForce'), 'GravityDistribution', spread((0., 0., gravity)))
    m = module('CurlNoiseForce'); put(m, 'NoiseStrength', '%f' % curl); put(m, 'NoiseFrequency', '%f' % 260.); put(module('ScaleColor'), 'ScaleDistribution', curves(((0., 1.), (1., 1.)), ((0., 1.), (1., 1.)), ((0., 1.), (1., 1.)), fade))
    put(module('ScaleSpriteSize'), 'ScaleDistribution', curves(((0., .7), (1., grow)), ((0., .7), (1., grow))))
    r = u.find_object(e, 'Renderer'); assert r, 'renderer'; put(r, 'Material', "/Script/Engine.%s'%s/%s.%s'" % ('MaterialInstanceConstant' if material.startswith('MI_') else 'Material', AMAT, material, material)); put(r, 'bCastShadows', 'False'); put(r, 'Alignment', 'VelocityAligned' if streak else 'Unaligned'); put(r, 'SortMode', 'None' if streak else 'ViewDistance')


PUFF = dict(colour=(1., 1., 1., .75)); DROP = dict(material='MI_HC_Mist_Drops', streak=True, drag=.15, gravity=-980., grow=1., size=[(2.2, 9.), (4.6, 26.)], colour=(1., 1., 1., .9), fade=((0., .0), (.08, 1.), (.7, .8), (1., 0.)))
# system: its emitters. Where the systems stand: SPRAY (metres, compass-free yaw of the fall's own x axis).
MISTS = {
    'NS_HC_Falls_Pool': [dict(PUFF, rate=7., life=(3., 5.2), box=(1900, 160, 40), size=[(300., 300.), (560., 560.)], velocity=[(-40., 40., 50.), (40., 150., 170.)], curl=30.),
                         dict(DROP, rate=220., life=(.5, 1.05), box=(1750, 70, 20), velocity=[(-130., -60., 220.), (130., 270., 520.)])],
    'NS_HC_Falls_Ledge': [dict(PUFF, rate=2.6, life=(3., 5.), box=(900, 200, 900), size=[(380., 380.), (680., 680.)], velocity=[(-60., 60., -260.), (60., 200., -60.)], curl=30., colour=(1., 1., 1., .5))],
    'NS_HC_Falls_Chasm': [dict(PUFF, rate=2., life=(8., 12.), box=(1700, 1500, 500), size=[(1500., 1500.), (2600., 2600.)], velocity=[(-80., 30., 130.), (80., 170., 320.)], drag=.12, curl=60., colour=(1., 1., 1., .8), spin=4., bounds=(5000, 5000, 5000))]}
SPRAY = {'Spray_Rise': ('NS_HC_Falls_Chasm', (30., 392., 182.), 30.4), 'Spray_Pool': ('NS_HC_Falls_Pool', (16.6, 413.7, 266.15), 0.), 'Spray_Lip': ('NS_HC_Falls_Ledge', (28.6, 394.6, 246.), 30.4), 'Spray_Chasm': ('NS_HC_Falls_Chasm', (32., 389., 126.), 30.4)}


def falls_spray():
    """The mist and drops at the foot of the falls: three lightweight Niagara systems, made from the engine's template."""
    ensure_dir(FX); L = u.HCPolishLib
    for name, parts in MISTS.items():
        path = FX + '/' + name
        s = u.load_asset(path) if lib.does_asset_exist(path) else None
        if s and len(L.lightweight_emitters(s)) != len(parts): s = None; assert lib.delete_asset(path), path
        if not s:
            s = lib.duplicate_asset('/Niagara/DefaultAssets/Templates/Systems/FountainLightweight', path); assert s, name
            for k in range(1, len(parts)): assert L.copy_emitter(s, 0, 'Part%d' % k)
        es = list(L.lightweight_emitters(s)); assert len(es) == len(parts), (name, len(es))
        for e, q in zip(es, parts): emitter(e, **q)
        prop(s, 'warmup_time', 6.) if hasattr(s, 'warmup_time') else None; ok = L.build_system(s); lib.save_loaded_asset(s, False); log(('Spray', name, len(es), 'ready', ok)); assert ok, name


def place_spray():
    for label, (name, at, yaw) in SPRAY.items():
        s = u.load_asset(FX + '/' + name); assert s, name; a = tag(spawn(u.NiagaraActor, label, at, u.Rotator(yaw=-yaw), 'Step4/WeepingChasm')); c = a.get_component_by_class(u.NiagaraComponent); c.set_asset(s); prop(c, 'cast_shadow', False)


def dump_template(name):
    s = u.load_asset('/Niagara/DefaultAssets/Templates/Systems/' + name); L = u.HCPolishLib
    for e in L.lightweight_emitters(s):
        log(('EMITTER', name, e.get_name()))
        for line in L.get_text(e): log(('  ', line[:1500]))
        for m in ('InitializeParticle', 'ShapeLocation', 'AddVelocity', 'ScaleColor', 'ScaleSpriteSize', 'SpriteRotationRate', 'CurlNoiseForce', 'Drag', 'GravityForce'):
            o = u.find_object(e, 'NiagaraStatelessModule_%s_0' % m); log(('MODULE', m, [t[:300] for t in L.get_text(o)] if o else None))


def arch_water():
    falls_material(); mist_material(); falls_spray(); arch_meshes([k[6:] for k in {q['mesh'] for q in WATER['actors'].values()}]); own = {'HCW_' + s for s in [*WATER['owned'], *SPRAY]}
    old = [a for a in actors.get_all_level_actors() if a.get_actor_label() in own]; log(('Water replaces', [a.get_actor_label() for a in old])); actors.destroy_actors(old) if old else None; put_plan(WATER); place_spray()
    for name in filter(None, os.environ.get('HC_DUMP', '').split(',')): dump_template(name)
