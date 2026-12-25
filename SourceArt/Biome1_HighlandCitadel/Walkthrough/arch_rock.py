"""Stage rock of arch.py (run.ps1 arch, HC_ARCH=rock): the script crags as one closed rock each (crag_rock.py) with their own material.
M_HC_Crag (Shared/Shaders/crag.hlsl) becomes the parent of MI_VX_Crag, MI_VX_Cliff and MI_VX_CliffFar; town.py leaves those three alone from then on.
The meshes are imported in place, so their actors stay, and so are the cliff skins of town_props.py (SM_TP_Rock_*); the far mountains (FAR, far_peaks.py) get their asset and their actor here. HC_ROCK=material does only the material, HC_FORCE=1 imports every mesh again."""
CRAGS = {'SM_VX_PassRock': .03, 'SM_VX_ChasmWall': .16, 'SM_VX_CragPines': .07, 'SM_VX_CitadelRock': .08, 'SM_RG_Cliffs': .05, 'SM_VX_EastPeaks': .01, 'SM_VX_NorthPeaks': .01,
         **{'SM_TP_Rock_' + n: .12 for n in ('Exit', 'GorgeW', 'GorgeE', 'Ascent', 'Northwest', 'Spire')}}        # share of the triangles kept for collision and ray tracing
FAR = {'SM_VX_EastPeaks': 'HCW_EastPeaks', 'SM_VX_NorthPeaks': 'HCW_NorthPeaks'}
#            albedo             tile big   desat normal snow moss wet cavity
CRAG_LOOKS = {'Crag': ((.082, .090, .104), 3.2, 19., .82, 1.15, 1., .8, 1., 1.), 'Cliff': ((.082, .090, .104), 3.6, 22., .82, 1.1, 1., .6, .7, 0.), 'CliffFar': ((.080, .088, .102), 5.5, 30., .85, 1., 1., .4, .4, 0.),
              'Peaks': ((.078, .086, .100), 17., 90., .85, 1.2, 1.25, 0., .4, 0.)}


def crag_material():
    mat, g = new_master('M_HC_Crag', tangent_space_normal=False, used_with_nanite=True, phys_material=u.load_asset('/Game/Physics/PM_Rock')); rocks = '/Game/Environment/Shared/Rocks/Textures/T_PH_mountainside_'
    def tex(name, t, st, y): return g.node(u.MaterialExpressionTextureObjectParameter, -1500, y, parameter_name=name, texture=t, sampler_type=st, group='01 Rock')
    ins = [(k, tex(n, t, st, y), '') for k, n, t, st, y in (('NearD', 'Colour', tex_of('rock_face_03', 'D'), ST.SAMPLERTYPE_COLOR, -900), ('NearN', 'Normal', tex_of('rock_face_03', 'N'), ST.SAMPLERTYPE_NORMAL, -750), ('NearM', 'AO Roughness', tex_of('rock_face_03', 'M'), ST.SAMPLERTYPE_MASKS, -600),
        ('BigD', 'Large colour', u.load_asset(rocks + 'D'), ST.SAMPLERTYPE_COLOR, -450), ('BigN', 'Large normal', u.load_asset(rocks + 'N'), ST.SAMPLERTYPE_NORMAL, -300), ('Macro', 'Macro', u.load_asset(SHARED + '/T_HC_Macro'), ST.SAMPLERTYPE_MASKS, -150))]
    vc = g.node(u.MaterialExpressionVertexColor, -1500, 100); mean = json.loads((G / 'tex/means.json').read_text())['rock_face_03']['albedo']
    ins += [('P', g.node(u.MaterialExpressionWorldPosition, -1500, 0), ''), ('N', g.node(u.MaterialExpressionVertexNormalWS, -1500, 50), ''), ('Eye', g.node(u.MaterialExpressionCameraPositionWS, -1500, 200), ''), ('VC', g.custom('return float4(C.rgb,A);', F4, [('C', vc, ''), ('A', vc, 'A')], (), -1300, 100), '')]
    for k, (key, name, v) in enumerate((('MeanCol', 'Mean colour of the texture', mean), ('Target', 'Albedo', (.08, .09, .1)))): ins.append((key, rgb(g, g.vector(name, v, '01 Rock', -1300, 300 + k * 90), -1100, 300 + k * 90), ''))
    for k, (key, name, v) in enumerate((('Tile', 'Tile (m)', 3.), ('BigTile', 'Large tile (m)', 18.), ('Desat', 'Desaturate', .8), ('NormalAmt', 'Normal strength', 1.1), ('SnowAmt', 'Snow', 1.), ('MossAmt', 'Moss', .7), ('WetAmt', 'Wet', 1.), ('CavityAmt', 'Dark cracks', 1.))): ins.append((key, g.scalar(name, v, '02 Look', -1100, 500 + k * 70), ''))
    for k, (key, n) in enumerate((('GDesat', 'RockDesat'), ('GBright', 'RockBright'), ('GWet', 'Wetness'))): ins.append((key, g.grade(n, -1300, 1200 + k * 80), ''))
    ins.append(('GTint', rgb(g, g.grade('RockTint', -1300, 1450), -1100, 1450), ''))
    c = g.custom((SHADERS / 'crag.hlsl').read_text(encoding='utf-8'), F3, ins, (('NormalOut', F3), ('RoughOut', F1), ('AOOut', F1)), -500, 200, 'Crag'); finish(mat, c, (('', 'BASE_COLOR'), ('NormalOut', 'NORMAL'), ('RoughOut', 'ROUGHNESS'), ('AOOut', 'AMBIENT_OCCLUSION')))
    for name, (target, tile, big, desat, nrm, snow, moss, wet, cav) in CRAG_LOOKS.items():
        mi = u.load_asset(assets + '/Town/MI_VX_' + name) or lib.duplicate_asset(assets + '/Town/MI_VX_CliffFar', assets + '/Town/MI_VX_' + name); assert mi, name; M.set_material_instance_parent(mi, mat); M.clear_all_material_instance_parameters(mi); M.set_material_instance_vector_parameter_value(mi, 'Albedo', u.LinearColor(*target, 1))
        for k, v in (('Tile (m)', tile), ('Large tile (m)', big), ('Desaturate', desat), ('Normal strength', nrm), ('Snow', snow), ('Moss', moss), ('Wet', wet), ('Dark cracks', cav)): M.set_material_instance_scalar_parameter_value(mi, k, float(v)); assert abs(M.get_material_instance_scalar_parameter_value(mi, k) - v) < 1e-3, (name, k)
        M.update_material_instance(mi); lib.save_loaded_asset(mi, False)
    log(('Crag material', list(CRAG_LOOKS)))


def arch_rock():
    if not os.environ.get('HC_ROCK') or 'material' in os.environ['HC_ROCK']: crag_material()
    if os.environ.get('HC_ROCK') == 'material': return
    u.SystemLibrary.execute_console_command(world, 'Interchange.FeatureFlags.Import.FBX 0'); every = actors.get_all_level_actors(); slot_of = lambda m, i: str(m.get_editor_property('static_materials')[i].get_editor_property('material_slot_name')).split('.')[0]
    for name, share in CRAGS.items():
        if os.environ.get('HC_ROCK') and name not in os.environ['HC_ROCK'].split(','): continue
        home = assets + ('' if name.startswith('SM_RG_') else '/Town'); path = home + '/' + name; far = name in FAR
        if far and not lib.does_asset_exist(path):                       # only seen from far away: no collision, no shadow, not in ray tracing
            assert lib.duplicate_asset(assets + '/Town/SM_VX_CragPines', path); mesh = u.load_asset(path); prop(mesh, 'support_ray_tracing', False); lib.remove_metadata_tag(mesh, 'HC_Source'); a = actors.spawn_actor_from_object(mesh, u.Vector()); a.set_actor_label(FAR[name]); a.set_folder_path('HighCitadel/Landscape'); prop(a, 'is_spatially_loaded', False)
            c = a.static_mesh_component; c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION); c.set_cast_shadow(False); prop(c, 'visible_in_ray_tracing', False); every = actors.get_all_level_actors()
        mesh = u.load_asset(path); fbx = out / (name + '.fbx'); stamp = hashlib.sha1(fbx.read_bytes() + repr(share).encode()).hexdigest(); users = [a.static_mesh_component for a in every if isinstance(a, u.StaticMeshActor) and a.static_mesh_component.static_mesh == mesh]; assert users, name
        if lib.get_metadata_tag(mesh, 'HC_Source') == stamp and not os.environ.get('HC_FORCE'): log(('Rock unchanged', name)); continue
        t0 = time.time(); own = {slot_of(mesh, i): mesh.get_material(i) for i in range(len(mesh.get_editor_property('static_materials')))}; own.setdefault('Crag', u.load_asset(assets + '/Town/MI_VX_Crag')); own['Rock'] = own['Crag'] = u.load_asset(assets + '/Town/MI_VX_Peaks') if far else own['Crag']; ns = mesh.get_editor_property('nanite_settings').copy(); b = mesh.get_editor_property('body_setup'); flag = b.get_editor_property('collision_trace_flag'); rt = mesh.get_editor_property('support_ray_tracing')
        before = (mesh.get_num_triangles(0), mesh.get_num_nanite_triangles(), str(flag), str(ns.get_editor_property('fallback_target')), round(ns.get_editor_property('fallback_percent_triangles'), 4), round(ns.get_editor_property('fallback_relative_error'), 3))
        t = u.AssetImportTask(); t.filename = str(fbx); t.destination_path = home; t.destination_name = name; t.automated = True; t.save = False; t.replace_existing = True
        o = u.FbxImportUI(); prop(o, 'automated_import_should_detect_type', False); o.mesh_type_to_import = u.FBXImportType.FBXIT_STATIC_MESH; o.import_mesh = True; o.import_materials = False; o.import_textures = False; d = o.static_mesh_import_data; aid = mesh.get_editor_property('asset_import_data')
        for q in (d, aid):
            for k, v in (('convert_scene_unit', True), ('auto_generate_collision', False), ('generate_lightmap_u_vs', False), ('combine_meshes', True), ('vertex_color_import_option', u.VertexColorImportOption.REPLACE), ('normal_import_method', u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS), ('compute_weighted_normals', False), ('build_nanite', True), ('distance_field_resolution_scale', .35)):
                try: prop(q, k, v)
                except Exception as e: log(('import option', k, str(e)[:80]))
        t.options = o; tools.import_asset_tasks([t]); mesh = u.load_asset(path)
        prop(ns, 'enabled', True); prop(ns, 'fallback_target', u.NaniteFallbackTarget.PERCENT_TRIANGLES); prop(ns, 'fallback_percent_triangles', share); _sme.set_nanite_settings(mesh, ns, apply_changes=False)
        bs = _sme.get_lod_build_settings(mesh, 0); [prop(bs, k, v) for k, v in dict(recompute_normals=False, recompute_tangents=True, remove_degenerates=True, generate_lightmap_u_vs=False, distance_field_resolution_scale=.35).items()]
        slots = list(mesh.get_editor_property('static_materials')); [prop(s, 'material_interface', own.get(slot_of(mesh, i), own['Crag'])) for i, s in enumerate(slots)]; prop(mesh, 'static_materials', slots); _sme.set_lod_build_settings(mesh, 0, bs)
        b = mesh.get_editor_property('body_setup'); prop(b, 'collision_trace_flag', flag); prop(mesh, 'support_ray_tracing', rt)
        for c in users: c.modify(); c.set_editor_property('override_materials', []); c.set_static_mesh(mesh)
        lib.set_metadata_tag(mesh, 'HC_Source', stamp); mesh.modify(); lib.save_loaded_asset(mesh, False); u.SystemLibrary.collect_garbage()
        log(('Rock', name, 'before', before, 'now fallback', mesh.get_num_triangles(0), 'Nanite', mesh.get_num_nanite_triangles(), 'slots', [(slot_of(mesh, i), mesh.get_material(i).get_name()) for i in range(len(slots))], 'actors', len(users), '%.0f s' % (time.time() - t0)))
