"""The hub of the game: /Game/Maps/Hub_ThroneHall, the throne hall of the citadel (painting 21) as its own small map (Phase 4c,
Docs/Biomes/Biome1_HighlandCitadel/Specs/STEP4_ARCHITECTURE.md). It opens behind the great door at the end of the cloister of Biome 1.

  run.ps1 hub     builds the map from Architecture/hub_hall.json (written by hub_hall.py), walks it and takes view 21. HC_SKIP_CHECK=1 only builds it.
  run.ps1 check   walks and captures it too, after views 00b to 20 of the biome (check.py)

No World Partition, landscape or PCG: everything is there when the map has loaded. The hall stands at the origin, the great door in y = 0, the throne in the north.
Actors (Outliner folders HighCitadel/Step4 and HighCitadel/Rig):
  HC_Sun, HC_SkyLight, HC_SkyDome, HC_HeightFog   the overcast of the biome's rig (rig.py) seen from indoors: the sun stands low in the north behind clouds,
                  so its soft light falls in shafts through the tracery; the three soft portals of the plan bring the sky into the apse
  HC_Grade        bound post-process volume with the values of the biome's HC_Grade
  Start_Hub, HC_Door_ToCloister   where one arrives, and the door back to the cloister that players use (travel_doors.py)
  HC_FastTravel_Anchor            the stone rose in the floor: a target point with tags, for fast travel later"""
HUB_VIEW = ('21', 0., 1.75, 1.65, 0., 5., 81.)
HUB = dict(
    sun=(4., -24., 45., 9.),                   # intensity, pitch, Unreal yaw (90 comes straight from the north, 45 from the north-west), size of the soft source (degrees)
    sun_scatter=4., sky=2.2,
    clouds=dict(Turn=195., Zoom=2.5, Lift=.15, Contrast=7., Gain=1.1, Tint=(.70, .94, 1.18)),
    fog=dict(density=.05, falloff=.05, extinction=.9, scatter=.35, far=.12, albedo=(206, 226, 248)),      # the haze that shows the shafts; far: how much of it lies before the mountains
    peaks=((352.6, -654.5, -395., -47., 1.), (837.3, -173.1, -454., -97., 1.15), (-329.6, -829., -474., 3., 1.2)),      # SM_VX_EastPeaks turned about the hall, so that its saddle (47 degrees east of north in the biome) stands in the middle window; two more close the horizon behind it: x, y, z (m), yaw, scale
    snow=3.2)                                  # how much of them is white (material parameter Snow; 1.25 in the biome)
STATIONS = {'gunsmith': (-3.3, 9.5), 'forge': (-3.1, 13.25), 'anvil': (-2.3, 12.3), 'war table': (3.2, 9.4), 'alchemy': (3.1, 13.2), 'chests': (3.0, 6.7), 'arms': (-7.2, 6.4), 'books': (7.4, 5.7),
            'fast travel': (0., 4.3), 'fire': (0., 7.9), 'candles': (-2.2, 14.2), 'lectern': (-2.4, 15.95), 'altar': (0., 15.9), 'throne': (0., 18.4), 'door': (0., 1.2)}
RADIUS, TALL, STEP_UP, CELL = .42, 1.92, .35, .25                        # the player's capsule (m), the highest step the walk may need, the grid of the walk


SKY = """float3 d = -normalize(V); float a = atan2(d.x, -d.y) * Zoom + Turn * .0174533, e = max(d.z, 0.) * Zoom + Lift;      // 0: the north, in the middle of the windows
d = normalize(float3(sin(a), -cos(a), e));
float3 q = TextureCubeSample(Tex, TexSampler, d).rgb; float l = dot(q, float3(.3, .59, .11)), mean = lerp(.80, 1.12, saturate((d.z - .1) / .5));
return lerp(l.xxx, q, .8) / max(l, 1e-3) * mean * pow(max(l / mean, .05), Contrast) * Tint * Gain;"""


def hub_sky(path, cube):
    """The panorama of the biome for the windows of the hall: its clouds smaller (Zoom), with more contrast and darker."""
    mat = asset(path, u.Material, u.MaterialFactoryNew()); clear(mat); g = Graph(mat)
    for k, v in dict(shading_model=u.MaterialShadingModel.MSM_UNLIT, two_sided=True, is_sky=True).items(): prop(mat, k, v)
    n = g.custom(SKY, F3, [('V', g.node(u.MaterialExpressionCameraVectorWS, -700, 0), ''), ('Tex', g.node(u.MaterialExpressionTextureObject, -700, 150, texture=cube), '')] + [(k, g.scalar(k, HUB['clouds'][k], '01 Sky', -700, 300 + 80 * i), '') for i, k in enumerate(('Turn', 'Zoom', 'Lift', 'Contrast', 'Gain'))]
                 + [('Tint', rgb(g, g.vector('Tint', HUB['clouds']['Tint'], '01 Sky', -900, 700), -700, 700), '')], (), -300, 0, 'Sky')
    assert M.connect_material_property(n, '', u.MaterialProperty.MP_EMISSIVE_COLOR); M.recompile_material(mat); lib.save_loaded_asset(mat, False); return mat


def biome_rig():
    """The table RIG of rig.py, without running it: the hub keeps the same grade."""
    s = (here / 'rig.py').read_text(encoding='utf-8-sig'); g = {}; exec(s[s.index('RIG = dict('):s.index('RIG.update(')], g); return g['RIG']


def hub_build():
    R = biome_rig(); rig = assets + '/Rig'; cube = u.load_asset(rig + '/T_HC_Sky'); hub_sky(rig + '/M_HC_SkyDome_Hub', cube)
    old = [a for a in actors.get_all_level_actors() if a.get_actor_label().startswith(('HC_', 'HCW_', 'Start_Hub'))]; actors.destroy_actors(old); LAMPS.clear()
    plan = json.loads((here.parent / 'Architecture/hub_hall.json').read_text()); put_plan(plan)

    def put(cls, label, pos, rot=None, folder='Rig'):
        a = actors.spawn_actor_from_class(cls, vec(*pos), rot or u.Rotator()); a.set_actor_label(label); a.set_folder_path('HighCitadel/' + folder); return a

    def scenery(label, mesh, pos, yaw=0., scale=1., mat=''):
        a = put(u.StaticMeshActor, label, pos, u.Rotator(yaw=yaw)); c = a.static_mesh_component; c.set_static_mesh(u.load_asset(mesh)); [c.set_material(i, u.load_asset(mat)) for i in range(c.get_num_materials())]; a.set_actor_scale3d(u.Vector(scale, scale, scale)); c.set_collision_profile_name('NoCollision'); c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
        for k in ('cast_shadow', 'affect_distance_field_lighting', 'visible_in_ray_tracing', 'affect_dynamic_indirect_lighting'): prop(c, k, False)
    scenery('HC_SkyDome', '/Engine/BasicShapes/Sphere', (0, 0, 0), scale=R['dome_radius_m'] / .5, mat=rig + '/M_HC_SkyDome_Hub')
    snowy = u.load_asset(rig + '/MI_HC_Peaks_Hub') or lib.duplicate_asset(assets + '/Town/MI_VX_Peaks', rig + '/MI_HC_Peaks_Hub'); M.set_material_instance_scalar_parameter_value(snowy, 'Snow', HUB['snow']); M.update_material_instance(snowy); lib.save_loaded_asset(snowy, False)
    for i, (x, y, z, yaw, k) in enumerate(HUB['peaks']): scenery('HC_Peaks_%d' % i, assets + '/Town/SM_VX_EastPeaks', (x, y, z), yaw, k, rig + '/MI_HC_Peaks_Hub')
    # The sun behind the clouds, the sky, the haze
    lux, pitch, yaw, soft = HUB['sun']; c = put(u.DirectionalLight, 'HC_Sun', (0, 0, 30), u.Rotator(pitch=pitch, yaw=yaw)).get_component_by_class(u.DirectionalLightComponent); c.set_mobility(u.ComponentMobility.MOVABLE)
    for k, v in dict(intensity=lux, use_temperature=True, temperature=R['sun_temperature'] + 700., light_source_angle=soft, volumetric_scattering_intensity=HUB['sun_scatter'], cast_volumetric_shadow=True, atmosphere_sun_light=False, forward_shading_priority=1).items(): prop(c, k, v)
    F = HUB['fog']; c = put(u.ExponentialHeightFog, 'HC_HeightFog', (0, 0, 0)).get_component_by_class(u.ExponentialHeightFogComponent)
    for k, v in dict(fog_density=F['density'], fog_height_falloff=F['falloff'], inscattering_color_cubemap=cube, inscattering_texture_tint=u.LinearColor(*[F['scatter'] * q for q in R['fog_tint']], 1), non_directional_inscattering_color_distance=5000., fully_directional_inscattering_color_distance=60000.,
                     start_distance=2600., fog_cutoff_distance=R['fog_cutoff_cm'], fog_max_opacity=F['far'], enable_volumetric_fog=True, volumetric_fog_extinction_scale=F['extinction'], volumetric_fog_albedo=u.Color(r=F['albedo'][0], g=F['albedo'][1], b=F['albedo'][2], a=255), volumetric_fog_distance=4500., volumetric_fog_scattering_distribution=.45).items(): prop(c, k, v)
    c = put(u.SkyLight, 'HC_SkyLight', (0, 10, 6)).get_component_by_class(u.SkyLightComponent); c.set_mobility(u.ComponentMobility.MOVABLE); low = R['lower_hemisphere']
    for k, v in dict(source_type=u.SkyLightSourceType.SLS_CAPTURED_SCENE, real_time_capture=False, lower_hemisphere_is_black=True, lower_hemisphere_color=u.LinearColor(low, low, low, 1), intensity=HUB['sky']).items(): prop(c, k, v)
    c.set_light_color(u.LinearColor(*R['sky_tint'], 1)); c.recapture_sky()
    # The grade: the hall and a few metres round it
    v = put(u.PostProcessVolume, 'HC_Grade', (0, 10.5, 7)); o, e = v.get_actor_bounds(False); v.set_actor_scale3d(u.Vector(1400 / e.x, 1700 / e.y, 1000 / e.z)); prop(v, 'unbound', False); prop(v, 'blend_radius', 100.); s = v.get_editor_property('settings')
    for k, q in dict(auto_exposure_method=u.AutoExposureMethod.AEM_HISTOGRAM, auto_exposure_min_brightness=R['ev_min'], auto_exposure_max_brightness=R['ev_max'], auto_exposure_bias=R['ev_bias'], bloom_intensity=R['bloom'], vignette_intensity=R['vignette'], film_grain_intensity=R['film_grain'],
                     color_saturation=u.Vector4(*[R['saturation']] * 3, 1.), color_gain_shadows=u.Vector4(*R['gain_shadows'], 1.), color_gain_highlights=u.Vector4(*R['gain_highlights'], 1.)).items(): prop(s, 'override_' + k, True); prop(s, k, q)
    prop(v, 'settings', s)
    # Where one arrives, travels and leaves
    place_travel('hub'); prop(put(u.TargetPoint, 'HC_FastTravel_Anchor', (0, 4.3, .02), u.Rotator(yaw=-90.), 'Travel'), 'tags', [u.Name('FastTravel'), u.Name('Hub')])
    k, x, y, z, az, pitch, fov = HUB_VIEW; c = put(u.CameraActor, 'HCW_View_' + k, (x, y, z), u.Rotator(yaw=az - 90, pitch=pitch), 'Walkthrough').camera_component; prop(c, 'field_of_view', fov); prop(c, 'aspect_ratio', 16 / 9)
    log(('Hub', len(plan['actors']), 'meshes', len(LAMPS), 'lights', len(plan['portals']), 'portals'))


def hub_check():
    """Walks the whole hall from the player start on a grid with the player's capsule: every station can be reached, no step is too high, nothing leads out."""
    acts = actors.get_all_level_actors(); labels = [a.get_actor_label() for a in acts]; plan = json.loads((here.parent / 'Architecture/hub_hall.json').read_text())
    assert all('HCW_' + k in labels for k in plan['actors']) and 'HCW_View_' + HUB_VIEW[0] in labels and 'HC_FastTravel_Anchor' in labels, 'the hub map does not match its plan: run.ps1 hub'; check_travel('hub')
    assert sum(isinstance(a, u.PlayerStart) for a in acts) == 1 and [k for a, k in zip(acts, labels) if isinstance(a, u.DirectionalLight)] == ['HC_Sun']
    volume, = [a for a in acts if isinstance(a, u.PostProcessVolume)]; assert volume.get_actor_label() == 'HC_Grade' and not volume.get_editor_property('unbound')
    view, = [a for a in acts if a.get_actor_label() == 'HCW_View_21']; assert view.get_actor_location().distance(vec(*HUB_VIEW[1:4])) < 1.
    q1, none = u.TraceTypeQuery.TRACE_TYPE_QUERY1, u.DrawDebugTrace.NONE; floor_at = {}

    def ground(i, j, z):
        """The floor under a cell, looked for from just over the step the player could take."""
        t = u.SystemLibrary.line_trace_single(world, vec(i * CELL, j * CELL, z + STEP_UP + .02), vec(i * CELL, j * CELL, z - 1.2), q1, True, [], none, True); t = t.to_tuple() if t else None
        return t[4].z / 100. if t and t[0] else None

    def free(x0, y0, z0, x1, y1, z1):
        h = (TALL - STEP_UP) / 2; up = STEP_UP + h; t = u.SystemLibrary.capsule_trace_single(world, vec(x0, y0, max(z0, z1) + up), vec(x1, y1, max(z0, z1) + up), RADIUS * 100, max(h, RADIUS) * 100, q1, True, [], none, True); t = t.to_tuple() if t else None
        return not (t and t[0])
    start = (0, round(1.5 / CELL)); floor_at[start] = ground(*start, .3); assert floor_at[start] is not None and abs(floor_at[start]) < .03, ('no floor at the player start', floor_at[start]); todo = [start]; highest = 0.
    while todo:
        i, j = todo.pop(); z = floor_at[i, j]
        for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            k = (i + a, j + b)
            if k in floor_at: continue
            g = ground(*k, z)
            if g is None or abs(g - z) > STEP_UP or not free(i * CELL, j * CELL, z, k[0] * CELL, k[1] * CELL, g): continue
            floor_at[k] = g; highest = max(highest, abs(g - z)); todo.append(k); assert len(floor_at) < 20000, 'the walk leaves the hall'
    P = [(i * CELL, j * CELL, z) for (i, j), z in floor_at.items()]; box = [round(f(p[k] for p in P), 2) for k in range(3) for f in (min, max)]; missed = [k for k, (x, y) in STATIONS.items() if min(math.hypot(x - p[0], y - p[1]) for p in P) > .5]
    report = dict(cells=len(P), square_metres=round(len(P) * CELL ** 2), highest_step_m=round(highest, 3), x0_x1_y0_y1_z0_z1=box, stations=len(STATIONS), missed=missed); log(('Hub walk', report)); (out / 'hub_checks.json').write_text(json.dumps(report, indent=1))
    assert not missed, ('stations out of reach', missed); assert box[0] > -8.9 and box[1] < 8.9 and box[2] > -.3 and box[3] < 21.5 and box[4] > -.1 and box[5] < 1.1, ('the walk leaves the hall', box)


def hub_capture():
    """Generator: view 21 through the viewport, like the views of the biome."""
    dest = out / 'Views'; dest.mkdir(exist_ok=True)
    for a in actors.get_all_level_actors():
        for c in a.get_components_by_class(u.SkyLightComponent): c.recapture_sky()
    for _ in range(4): yield
    yield from viewport_shot(*HUB_VIEW, dest, int(os.environ.get('HC_VIEWPORT_FRAMES', '96'))); log(('Rendered', HUB_VIEW[0], 'viewport')); viewport_done()
