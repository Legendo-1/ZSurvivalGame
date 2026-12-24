"""Realism Step 1: the one lighting rig of HighCitadel_Biome1 (Docs/Biomes/Biome1_HighlandCitadel/Specs/STEP1_LIGHTING_RIG.md).
run.ps1 rig   builds the rig, turns the old global lights off (they stay in the map, hidden), saves and captures.
probe.py runs it unsaved with HC_PROBE_RIG=1. HC_RIG (json) overrides entries of RIG for tests.

Actors (Outliner folder HighCitadel/Rig):
  HC_Sun            the one sun (movable, soft overcast shadows)
  HC_SkyDome        20 km inverted sphere, M_HC_SkyDome (unlit, Is Sky): the graded panorama T_HC_Sky
  HC_SkyLight       captured scene of the dome and the far ranges, real-time capture off; recaptured here
  HC_SkyAtmosphere  aerial perspective and sun colour (the old HCW_Atmosphere, relabelled)
  HC_HeightFog      the old Mist values, volumetric fog on, cutoff inside the dome; its far colour comes
                    from T_HC_Sky too, so distant mountains fade into the overcast behind them
  HC_Grade          unbound post-process volume: auto exposure, bloom, vignette, grade
  HC_PPV_<name>     bound interior volumes with exposure compensation and a blend radius
Assets in /Walkthrough/Rig: T_HC_Sky (cube), M_HC_SkyDome, MPC_HC_Grade.
The panorama is graded offline, one source for the dome and the fog (Blender, from the Biome folder):
  blender -b --factory-startup --python Walkthrough/sky_grade.py -- Textures/PolyHaven/overcast_soil_puresky/
      overcast_soil_puresky_4k.hdr Textures/Sky/HC_Sky_Graded.hdr '<SKY_GRADE as json>'
then run.ps1 rig reimports it.
"""
# The grade baked into Textures/Sky/HC_Sky_Graded.hdr (sky_grade.py); kept here as the record.
SKY_GRADE = dict(exposure=1.15, saturation=.5, contrast=1.3, tint=(.88, .94, 1.05), top=.7,
                 haze=(.42, .48, .56), haze_height=.2, haze_amount=.85, ground=(.05, .055, .062))
RIG = dict(
    sun_intensity=3.4, sun_pitch=-34., sun_yaw=-135., sun_temperature=6800., sun_angle=3.,
    # Sky light 1.35, tinted cool: lifts the shaded gorge and gate walls (04-06) and keeps the shadows
    # cold against the warm lamps (07-11, 18) (tuning pass, 21 Dec 2026; was 1.0, untinted).
    sky_intensity=1.35, sky_tint=(.86, .93, 1.), lower_hemisphere=.02,
    dome_radius_m=20000., dome_rotation=0.,
    # Layered fog (tuning pass, 21 Dec 2026): falloff .1 halves the density every ~70 m (.003 was nearly
    # flat up to the 900 m peaks), so the valleys hold the mist and the ridges rise dark above it. Tested
    # in the game view: .03 and .06 still left 19 and 00b under a pale veil; with the fog off 19 showed its
    # dark ridges over the valley mist. Base 90 m, density .02, max opacity .8 (the far ranges keep a
    # fifth of their own colour). A thin second layer 300 m up veils the far ranges (it shares the
    # inscattering colour: UE has no colour per layer).
    fog_density=.02, fog_falloff=.1, fog_start_cm=3200., fog_z_m=90.,
    fog2_density=.0025, fog2_falloff=.001, fog2_offset_m=300.,
    fog_cutoff_cm=1800000., fog_max_opacity=.8, volumetric_fog=True,
    # Fog colour from the panorama: blurred (all directions) near the camera, the sky straight behind a
    # surface from fog_sky_far on; fog_tint scales it. Density .016 and the tint below, from the game
    # view (Lumen): with .027 and tint 1 the moor drowned in grey haze.
    # fog_tint cooler and darker in the tuning pass (was .68, .75, .86).
    fog_tint=(.60, .67, .79), fog_sky_near_cm=5000., fog_sky_far_cm=150000.,
    # Exposure, compensation +1 (the engine default; 0 made every view ~1.5 EV darker). Measured in the game
    # view with Lumen (the level viewport, 21 Dec 2026) on the views already free of emissive fill and camera
    # windows (01-06): floor 1.25 / ceiling 1.65 left them 0.8-1.2 EV over SecondPass, Lumen GI adding the bounce
    # the scene captures never had; floor 2.25 / ceiling 2.65 brings them within 0.2. A floor of EV100 -0.5 had
    # let the eye brighten the town and the throne room 1-2 EV past SecondPass, so the range stays narrow.
    ev_min=2.25, ev_max=2.65, ev_bias=1., bloom=.4, vignette=.3, saturation=.85,
    gain_shadows=(.90, .96, 1.12), gain_highlights=(1.04, 1.0, .95), film_grain=0.,
    # Local fog volumes (spheres: UE scales them by their largest axis), height fog only, so the mist
    # lies on the valley floor and thins upwards. pos in walkthrough metres (the floor), radius in
    # metres, extinction per metre at pos, falloff in UE units (x0.01 per sphere radius).
    fog_volumes={
        # East valley below the overlook (19): floor about 100 m, 0-2 km east along the valley axis.
        'HC_Fog_EastValley': dict(pos=(1239., 612., 100.), radius_m=1100., extinction=.0015, falloff=635., albedo=(.72, .8, .92)),
        # Weeping Chasm and the gorge between the village and the citadel (00b, 12-16): floor 110-160 m.
        'HC_Fog_Chasm': dict(pos=(70., 440., 120.), radius_m=400., extinction=.0025, falloff=500., albedo=(.72, .8, .92)),
    },
    interiors={},   # name: [x0,x1,y0,y1,z0,z1 (walkthrough metres), exposure compensation EV]
    old_off=['HCW_WinterSun', 'HCW_CloudLight', 'HCW_Overcast', 'HCW_Mist'],
)
RIG.update(json.loads(os.environ.get('HC_RIG', '{}')))
rig_assets = assets + '/Rig'
hdri = here.parent / 'Textures/Sky/HC_Sky_Graded.hdr'


def rig_log(x): log(('Rig',) + tuple(x) if isinstance(x, (list, tuple)) else ('Rig', x))


def setp(obj, names, value):
    """Set the first existing editor property of names (UE renames some across versions)."""
    for n in ([names] if isinstance(names, str) else names):
        try:
            obj.set_editor_property(n, value)
            return n
        except Exception:
            continue
    raise AttributeError('%s has none of %s' % (type(obj).__name__, names))


def rig_actor(cls, label, pos, rot=None):
    for a in actors.get_all_level_actors():
        if a.get_actor_label() == label:
            actors.destroy_actor(a)
    a = actors.spawn_actor_from_class(cls, vec(*pos), rot or u.Rotator())
    a.set_actor_label(label)
    a.set_folder_path('HighCitadel/Rig')
    return a


# What lights the map before the rig: logged so every run documents it.
for a in actors.get_all_level_actors():
    if isinstance(a, tuple(c for c in (u.Light, u.SkyLight, u.ExponentialHeightFog, u.SkyAtmosphere, u.PostProcessVolume,
                                       getattr(u, 'LocalFogVolume', None)) if c)) \
            and not isinstance(a, (u.PointLight, u.SpotLight, u.RectLight)):
        rig_log((a.get_actor_label(), type(a).__name__, str(a.get_folder_path())))

# Old global lights off (kept in the map until the clean-up at the end of Step 1).
for a in actors.get_all_level_actors():
    if a.get_actor_label() in RIG['old_off']:
        a.modify()
        for c in a.get_components_by_class(u.SceneComponent):
            if isinstance(c, (u.LightComponentBase, u.ExponentialHeightFogComponent)):
                c.modify()
                setp(c, 'visible', False)
        rig_log(('off', a.get_actor_label()))

# Sun.
sun = rig_actor(u.DirectionalLight, 'HC_Sun', (0, 0, 900), u.Rotator(pitch=RIG['sun_pitch'], yaw=RIG['sun_yaw']))
sc = sun.get_component_by_class(u.DirectionalLightComponent)
sc.set_mobility(u.ComponentMobility.MOVABLE)
setp(sc, 'intensity', RIG['sun_intensity'])
setp(sc, 'use_temperature', True)
setp(sc, 'temperature', RIG['sun_temperature'])
setp(sc, 'light_source_angle', RIG['sun_angle'])
setp(sc, 'atmosphere_sun_light', True)
setp(sc, 'volumetric_scattering_intensity', 1.)
setp(sc, 'forward_shading_priority', 1)

# Sky dome texture and material.
if not lib.does_directory_exist(rig_assets):
    lib.make_directory(rig_assets)
task = u.AssetImportTask()
task.filename = str(hdri)
task.destination_path = rig_assets
task.destination_name = 'T_HC_Sky'
task.automated = True; task.save = True; task.replace_existing = True
tools.import_asset_tasks([task])
cube = u.load_asset(rig_assets + '/T_HC_Sky')
assert cube, 'HDRI import failed'
rig_log(('sky texture', type(cube).__name__))


DOME_CODE = '''float3 d=-normalize(V);
float a=%g*0.0174533; float s=sin(a), c=cos(a);
return TextureCubeSample(Tex,TexSampler,float3(c*d.x-s*d.y, s*d.x+c*d.y, d.z)).rgb;''' % RIG['dome_rotation']
path = rig_assets + '/M_HC_SkyDome'
dome_mat = u.load_asset(path) if lib.does_asset_exist(path) else tools.create_asset('M_HC_SkyDome', rig_assets, u.Material, u.MaterialFactoryNew())
M.delete_all_material_expressions(dome_mat)
setp(dome_mat, 'shading_model', u.MaterialShadingModel.MSM_UNLIT)
setp(dome_mat, 'two_sided', True)
setp(dome_mat, 'is_sky', True)
cv = M.create_material_expression(dome_mat, u.MaterialExpressionCameraVectorWS, -700, 0)
to = M.create_material_expression(dome_mat, u.MaterialExpressionTextureObject, -700, 200)
setp(to, 'texture', cube)
cn = M.create_material_expression(dome_mat, u.MaterialExpressionCustom, -350, 0)
setp(cn, 'output_type', u.CustomMaterialOutputType.CMOT_FLOAT3)
setp(cn, 'code', DOME_CODE)
ins = []
for key in ('V', 'Tex'):
    i = u.CustomInput(); setp(i, 'input_name', key); ins.append(i)
setp(cn, 'inputs', ins)
assert M.connect_material_expressions(cv, '', cn, 'V')
assert M.connect_material_expressions(to, '', cn, 'Tex')
assert M.connect_material_property(cn, '', u.MaterialProperty.MP_EMISSIVE_COLOR)
M.recompile_material(dome_mat)
lib.save_loaded_asset(dome_mat, False)

dome = rig_actor(u.StaticMeshActor, 'HC_SkyDome', (0, 0, 0))
dc = dome.static_mesh_component
dc.set_static_mesh(u.load_asset('/Engine/BasicShapes/Sphere'))
dc.set_material(0, dome_mat)
dc.set_collision_profile_name('NoCollision')
dc.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
for k, v in (('cast_shadow', False), ('affect_distance_field_lighting', False), ('visible_in_ray_tracing', False),
             ('affect_dynamic_indirect_lighting', False)):
    try: setp(dc, k, v)
    except AttributeError: rig_log(('dome property missing', k))
dome.set_actor_scale3d(u.Vector(1, 1, 1) * (RIG['dome_radius_m'] / .5))
setp(dome, 'is_spatially_loaded', False)

# Atmosphere: keep the existing one for aerial perspective and the sun colour.
atm = [a for a in actors.get_all_level_actors() if isinstance(a, u.SkyAtmosphere)]
if not atm:
    atm = [rig_actor(u.SkyAtmosphere, 'HC_SkyAtmosphere', (0, 0, 0))]
for a in atm[1:]:
    actors.destroy_actor(a)
atm[0].modify(); atm[0].set_actor_label('HC_SkyAtmosphere'); atm[0].set_folder_path('HighCitadel/Rig')

# Height fog.
fog = rig_actor(u.ExponentialHeightFog, 'HC_HeightFog', (0, 0, RIG['fog_z_m']))
fc = fog.get_component_by_class(u.ExponentialHeightFogComponent)
setp(fc, 'fog_density', RIG['fog_density'])
setp(fc, 'fog_height_falloff', RIG['fog_falloff'])
setp(fc, 'inscattering_color_cubemap', cube)
setp(fc, 'inscattering_color_cubemap_angle', RIG['dome_rotation'])
setp(fc, 'inscattering_texture_tint', u.LinearColor(*RIG['fog_tint'], 1))
setp(fc, 'non_directional_inscattering_color_distance', RIG['fog_sky_near_cm'])
setp(fc, 'fully_directional_inscattering_color_distance', RIG['fog_sky_far_cm'])
setp(fc, 'start_distance', RIG['fog_start_cm'])
setp(fc, 'fog_cutoff_distance', RIG['fog_cutoff_cm'])
setp(fc, 'fog_max_opacity', RIG['fog_max_opacity'])
setp(fc, ['enable_volumetric_fog', 'volumetric_fog'], bool(RIG['volumetric_fog']))
second = u.ExponentialHeightFogData()
setp(second, 'fog_density', RIG['fog2_density'])
setp(second, 'fog_height_falloff', RIG['fog2_falloff'])
setp(second, 'fog_height_offset', RIG['fog2_offset_m'] * 100.)
setp(fc, 'second_fog_data', second)

# Local fog volumes in the valleys.
for label, F in RIG['fog_volumes'].items():
    v = rig_actor(u.LocalFogVolume, label, F['pos'])
    v.set_actor_scale3d(u.Vector(1, 1, 1) * (F['radius_m'] * 100. / 500.))
    vc = v.get_component_by_class(u.LocalFogVolumeComponent)
    setp(vc, 'radial_fog_extinction', 0.)
    setp(vc, 'height_fog_extinction', F['extinction'])
    setp(vc, 'height_fog_falloff', F['falloff'])
    setp(vc, 'height_fog_offset', 0.)
    setp(vc, 'fog_albedo', u.LinearColor(*F['albedo'], 1))
    rig_log(('fog volume', label, F))

# Sky light: captured scene, not real time; recapture after the dome and fog exist.
sl = rig_actor(u.SkyLight, 'HC_SkyLight', (0, 0, 600))
slc = sl.get_component_by_class(u.SkyLightComponent)
slc.set_mobility(u.ComponentMobility.MOVABLE)
setp(slc, 'source_type', u.SkyLightSourceType.SLS_CAPTURED_SCENE)
setp(slc, ['real_time_capture', 'b_real_time_capture'], False)
setp(slc, 'lower_hemisphere_is_black', True)
setp(slc, 'lower_hemisphere_color', u.LinearColor(RIG['lower_hemisphere'], RIG['lower_hemisphere'], RIG['lower_hemisphere'], 1))
setp(slc, 'intensity', RIG['sky_intensity'])
slc.set_light_color(u.LinearColor(*RIG['sky_tint'], 1))

# Post-process grade.
def pp_set(s, name, value):
    setp(s, 'override_' + name, True)
    setp(s, name, value)


def v4(t): return u.Vector4(t[0], t[1], t[2], 1.)


grade = rig_actor(u.PostProcessVolume, 'HC_Grade', (0, 0, 200))
setp(grade, 'unbound', True)
s = grade.get_editor_property('settings')
pp_set(s, 'auto_exposure_method', u.AutoExposureMethod.AEM_HISTOGRAM)
pp_set(s, 'auto_exposure_min_brightness', RIG['ev_min'])
pp_set(s, 'auto_exposure_max_brightness', RIG['ev_max'])
pp_set(s, 'auto_exposure_bias', RIG['ev_bias'])
pp_set(s, 'bloom_intensity', RIG['bloom'])
pp_set(s, 'vignette_intensity', RIG['vignette'])
pp_set(s, 'color_saturation', u.Vector4(RIG['saturation'], RIG['saturation'], RIG['saturation'], 1.))
pp_set(s, 'color_gain_shadows', v4(RIG['gain_shadows']))
pp_set(s, 'color_gain_highlights', v4(RIG['gain_highlights']))
pp_set(s, 'film_grain_intensity', RIG['film_grain'])
setp(grade, 'settings', s)

# Interior volumes: exposure compensation in place of the old per-view capture biases.
for a in actors.get_all_level_actors():
    if a.get_actor_label().startswith('HC_PPV_'):
        actors.destroy_actor(a)
for name, (x0, x1, y0, y1, z0, z1, ev) in RIG['interiors'].items():
    v = rig_actor(u.PostProcessVolume, 'HC_PPV_' + name, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    o, e = v.get_actor_bounds(False)
    sx, sy, sz = max(e.x, 1.), max(e.y, 1.), max(e.z, 1.)
    v.set_actor_scale3d(u.Vector((x1 - x0) * 50 / sx, (y1 - y0) * 50 / sy, (z1 - z0) * 50 / sz))
    setp(v, 'unbound', False)
    setp(v, 'blend_radius', 400.)
    setp(v, 'priority', 1.)
    s = v.get_editor_property('settings')
    pp_set(s, 'auto_exposure_bias', RIG['ev_bias'] + ev)
    setp(v, 'settings', s)
    o, e = v.get_actor_bounds(False)
    rig_log(('interior', name, round(e.x / 50), round(e.y / 50), round(e.z / 50), ev))

# Grade collection for the Step 2 and 3 master materials.
exec(compile((here / 'grade.py').read_text(encoding='utf-8'), 'grade.py', 'exec'), globals())

slc.recapture_sky()
rig_log(('built', {k: v for k, v in RIG.items() if k != 'interiors'}, sorted(RIG['interiors'])))

# Inventory of the old sky, cloud and mist meshes (the Step 1 strip list); probe.py hides them with '@old'.
OLD_SKY_LABELS = []
for a in actors.get_all_level_actors():
    if not isinstance(a, u.StaticMeshActor) or a.get_actor_label().startswith('HC_'):
        continue
    c = a.static_mesh_component
    names = sorted({c.get_material(i).get_name() for i in range(c.get_num_materials()) if c.get_material(i)})
    if any(k in (a.get_actor_label() + ' '.join(names)) for k in ('Sky', 'Cloud', 'Mist', 'Haze', 'Canopy', 'Veil', 'Fog')):
        OLD_SKY_LABELS.append(a.get_actor_label())
        o, e = a.get_actor_bounds(False)
        rig_log(('sky/mist mesh', a.get_actor_label(), str(a.get_folder_path()), names,
                 [round(o.x / 100), round(-o.y / 100), round(o.z / 100)], [round(e.x / 100), round(e.y / 100), round(e.z / 100)]))
