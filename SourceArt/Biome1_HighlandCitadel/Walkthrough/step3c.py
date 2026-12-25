"""Realism Step 3c. Run by step3.py. Stages:
  heroes     single pieces set by hand: the driftwood root of view 01, the snowy firs and boulders at the gate (06)
  survey     traces the route and the rock beside it -> Saved/HighCitadel/Probe/survey.json, for cliff_walk.py
  cliffwalk  the scanned blocks of cliff_walk.json on the wall beside the walk of views 12 to 15
  chasmfirs  the town, gorge and chasm rock without its paper firs, the far belts hidden, and real spruces and hemlocks on all those spots
             (cone_firs.py, cone_firs.json); run it after the areas are planted
  hlod       the HLOD layer and grid that keep trees and big rocks visible past 512 m; run.ps1 hlod builds the HLOD actors
  purge      deletes the hidden script meshes PCG replaced (actors in HighCitadel/Retired), only if they are the expected ones
  cleanup    in a new session: deletes their mesh assets, the summer alder and the old copies of the Fab assets outside Shared/Fab, if nothing uses them
heroes and cliffwalk make plain actors in Trees_Cliffs: move or turn them by hand."""
import array as _array
_h3 = _array.array('H'); _h3.frombytes((G / 'land.r16').read_bytes())
_v3 = {v[0]: v for v in json.loads((out / 'views.json').read_text())}
_road = [p[:2] for p in json.loads((out / 'site.json').read_text())['road']]


def ground_z(x, y):
    c = min(max((x + 1000) * 1.008, 0), 2015.9); r = min(max((1000 - y) * 1.008, 0), 2015.9); i, j = int(c), int(r); f, g = c - i, r - j; q = lambda a, b: _h3[b * 2017 + a] * 1100 / 65536
    return (q(i, j) * (1 - f) + q(i + 1, j) * f) * (1 - g) + (q(i, j + 1) * (1 - f) + q(i + 1, j + 1) * f) * g


def road_distance(x, y):
    best = 1e9
    for (ax, ay), (bx, by) in zip(_road, _road[1:]):
        dx, dy = bx - ax, by - ay; t = min(max(((x - ax) * dx + (y - ay) * dy) / max(dx * dx + dy * dy, 1e-9), 0), 1); best = min(best, math.hypot(x - ax - t * dx, y - ay - t * dy))
    return best


def stand(label, name, x, y, z, rot, scale, folder_path, snow=False):
    a = actors.spawn_actor_from_class(u.StaticMeshActor, vec(x, y, z), rot); a.set_actor_label(label); a.set_folder_path(folder_path); a.set_actor_scale3d(u.Vector(scale, scale, scale))
    c = a.static_mesh_component; mesh = u.load_asset(mesh_path(name)); assert mesh, name; c.set_static_mesh(mesh); c.set_collision_profile_name('BlockAll')
    for i in range(c.get_num_materials()) if snow else ():
        p = mi_path(c.get_material(i).get_name() + '_snowy')
        if lib.does_asset_exist(p): c.set_material(i, u.load_asset(p))
    prop(a, 'is_spatially_loaded', True); prop(a, 'runtime_grid', 'Trees_Cliffs')
    if lib.does_asset_exist(HLOD): prop(a, 'hlod_layer', u.load_asset(HLOD))
    return a


def clear(prefix):
    old = [a for a in actors.get_all_level_actors() if a.get_actor_label().startswith(prefix)]
    if old: actors.destroy_actors(old)


if set(S3) & {'heroes', 'survey', 'cliffwalk', 'chasmfirs', 'hlod'}: assert world.get_path_name().startswith(folder + '/HighCitadel_Biome1.'), 'these stages work in the biome map'

if 'heroes' in S3:
    # view, degrees right of its axis, metres from the camera, mesh, size (trees: height in metres), yaw, tilt, sunk (metres at scale 1), snowy
    PIECES = {
        'HC_Hero_Driftwood': [('01', -30.5, 8.6, 'SM_HC_Stump_Gnarled', 1.9, 205, (4, -8), .02, False)],
        'HC_Hero_GateFir': [('06', -6.4, 68.6, 'SM_HC_Hemlock', 33., 40, (0, 0), .2, True), ('06', -2.6, 70., 'SM_HC_Hemlock', 29., 210, (0, 0), .2, True),
                            ('06', 24.5, 26., 'SM_HC_Spruce_Full', 11.5, 120, (0, 0), .2, True), ('06', 30., 18.5, 'SM_HC_Spruce_Full', 6.2, 300, (0, 0), .2, True)],
        'HC_Hero_GateBoulder': [('06', 25., 9.3, 'SM_HC_Boulder_Nordic', .95, 60, None, .24, True), ('06', 31., 15.5, 'SM_HC_Boulder_Large', .9, 200, None, .24, True), ('06', -25., 10.2, 'SM_HC_Boulder_Nordic', .55, 140, None, .24, True)],
    }
    for prefix, pieces in PIECES.items():
        clear(prefix)
        for k, (view, rel, dist, name, size, yaw, tilt, sink, snow) in enumerate(pieces):
            v = _v3[view]; az = math.radians(v[4] + rel); x, y = v[1] + dist * math.sin(az), v[2] + dist * math.cos(az); m = MESHES[name]; s = size / m['size'][2] if m['slot'][0] == 'T' else size
            reach = .4 * s if m['slot'][0] == 'T' else max(m['size'][:2]) * s / 2; room = road_distance(x, y) - reach; assert room > 1.7, (prefix, k, 'too near the route', room)
            rot = u.Rotator(yaw=yaw)
            if tilt is None: rot = u.MathLibrary.make_rot_from_zx(u.Vector((ground_z(x - .8, y) - ground_z(x + .8, y)) / 1.6, -(ground_z(x, y - .8) - ground_z(x, y + .8)) / 1.6, 1), u.MathLibrary.get_forward_vector(rot))
            else: rot = u.Rotator(pitch=tilt[0], roll=tilt[1], yaw=yaw)
            a = stand('%s_%d' % (prefix, k + 1), name, x, y, ground_z(x, y) - sink * s, rot, s, 'HighCitadel/PCG/' + ('Hero trees' if m['slot'][0] == 'T' else 'Hero rocks'), snow)
            log(('Hero', a.get_actor_label(), name, round(x, 1), round(y, 1), 'scale', round(s, 2), 'free beside the route (m)', round(room, 1), [a.static_mesh_component.get_material(i).get_name() for i in range(a.static_mesh_component.get_num_materials())]))
    # The script crags beside the stairs of 15 (vertex colours, no snow on them): snow on their flat tops, a third of it in the spray of the gorge.
    crag = u.load_asset(assets + '/Town/MI_VX_Crag'); M.set_material_instance_scalar_parameter_value(crag, 'NSnow', .62); M.update_material_instance(crag); lib.save_loaded_asset(crag, False)

if 'survey' in S3:
    def _ray(a, b):
        h = u.SystemLibrary.line_trace_single(world, vec(*a), vec(*b), u.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], u.DrawDebugTrace.NONE, True); t = h.to_tuple() if h else None
        return (t[9].get_actor_label() if t[9] else '?', round(t[4].x / 100, 2), round(-t[4].y / 100, 2), round(t[4].z / 100, 2)) if t and t[0] else None
    clear('HC_CliffWalk_'); rows = []; line = [p for p in json.loads((out / 'site.json').read_text())['road'] if 185 < p[1] < 560]
    for a, b in zip(line, line[1:]):
        d = math.hypot(b[0] - a[0], b[1] - a[1]); n = max(1, round(d / 2.5)); tx, ty = (b[0] - a[0]) / max(d, .01), (b[1] - a[1]) / max(d, .01)
        for k in range(n):
            x, y, z = (a[i] + (b[i] - a[i]) * k / n for i in range(3)); down = _ray((x, y, z + 3), (x, y, z - 4)); z = down[3] if down else z
            rows.append(dict(p=[round(x, 2), round(y, 2), round(z, 2)], t=[round(tx, 3), round(ty, 3)], L=[_ray((x, y, z + h), (x - ty * 16, y + tx * 16, z + h)) for h in (.6, 1.6, 3., 5., 8., 12.)]))
    (out / 'Probe/survey.json').write_text(json.dumps(dict(rows=rows))); log(('Survey', len(rows)))

if 'cliffwalk' in S3:
    clear('HC_CliffWalk_'); blocks = json.loads((here / 'cliff_walk.json').read_text())
    for k, b in enumerate(blocks):
        stand('HC_CliffWalk_%02d' % (k + 1), b['mesh'], *b['p'], u.MathLibrary.make_rot_from_xz(u.Vector(*b['x']), u.Vector(*b['z'])), b['scale'], 'HighCitadel/PCG/Cliff walk')
    log(('Cliff walk', len(blocks), 'blocks'))

if 'chasmfirs' in S3:
    u.SystemLibrary.execute_console_command(world, 'Interchange.FeatureFlags.Import.FBX 0'); firs = json.loads((here / 'cone_firs.json').read_text()); expect = {'SM_VX_CragPines': 57972, 'SM_VX_ChasmWall': 78368, 'SM_VX_PassRock': 453135, 'SM_VX_CitadelRock': 49719}
    every = actors.get_all_level_actors(); slot_of = lambda m, i: str(m.get_editor_property('static_materials')[i].get_editor_property('material_slot_name')).split('.')[0]
    for name, faces in expect.items():
        # In place, so the actors keep their mesh. The Oak and Pine slots are gone afterwards, so materials go back by slot name.
        path = assets + '/Town/' + name; mesh = u.load_asset(path); users = [a.static_mesh_component for a in every if isinstance(a, u.StaticMeshActor) and a.static_mesh_component.static_mesh == mesh]; assert users, name
        if lib.get_metadata_tag(mesh, 'HC_Source'): log(('Rock of Step 4b (arch_rock.py), left alone', name)); continue
        if (mesh.get_num_nanite_triangles() or mesh.get_num_triangles(0)) != faces or os.environ.get('HC_FORCE'):
            own = {slot_of(mesh, i): mesh.get_material(i) for i in range(len(mesh.get_editor_property('static_materials')))}; worn = [{slot_of(mesh, i): c.get_material(i) for i in range(c.get_num_materials())} for c in users]
            ns = mesh.get_editor_property('nanite_settings').copy(); flag = mesh.get_editor_property('body_setup').get_editor_property('collision_trace_flag'); rt = mesh.get_editor_property('support_ray_tracing'); bs = sme.get_lod_build_settings(mesh, 0).copy(); before = (ns.enabled, mesh.get_num_triangles(0), str(flag))
            t = u.AssetImportTask(); t.filename = str(out / (name + '.fbx')); t.destination_path = assets + '/Town'; t.destination_name = name; t.automated = True; t.save = False; t.replace_existing = True
            o = u.FbxImportUI(); prop(o, 'automated_import_should_detect_type', False); o.mesh_type_to_import = u.FBXImportType.FBXIT_STATIC_MESH; o.import_mesh = True; o.import_materials = False; o.import_textures = False
            d = o.static_mesh_import_data
            for k, v in (('convert_scene_unit', True), ('auto_generate_collision', False), ('generate_lightmap_u_vs', False), ('combine_meshes', True), ('vertex_color_import_option', u.VertexColorImportOption.REPLACE), ('normal_import_method', u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)): prop(d, k, v)
            t.options = o; tools.import_asset_tasks([t]); mesh = u.load_asset(path); sme.set_lod_build_settings(mesh, 0, bs); sme.set_nanite_settings(mesh, ns, apply_changes=True)
            b = mesh.get_editor_property('body_setup'); prop(b, 'collision_trace_flag', flag); prop(mesh, 'support_ray_tracing', rt); names = [slot_of(mesh, i) for i in range(len(mesh.get_editor_property('static_materials')))]
            # An unused slot can survive the import: it draws nothing, but it must not keep the paper firs' material.
            for i, k in enumerate(names): mesh.set_material(i, own.get(k, own['Crag']))
            for c, w in zip(users, worn):
                c.modify(); c.set_editor_property('override_materials', []); c.set_static_mesh(mesh)
                for i, k in enumerate(names):
                    if w.get(k) and w[k] != mesh.get_material(i): c.set_material(i, w[k])
            lib.save_loaded_asset(mesh, False); log(('Rock without paper firs', name, 'before', before, 'now', (mesh.get_editor_property('nanite_settings').enabled, mesh.get_num_triangles(0), 'Nanite', mesh.get_num_nanite_triangles() if hasattr(mesh, 'get_num_nanite_triangles') else '?', 'expected', faces, str(mesh.get_editor_property('body_setup').get_editor_property('collision_trace_flag'))), names, [users[0].get_material(i).get_name() for i in range(len(names))], 'actors', len(users)))
    belts = [a for a in every if isinstance(a, u.StaticMeshActor) and a.static_mesh_component.static_mesh and a.static_mesh_component.static_mesh.get_name() == 'SM_PineBelts']
    for a in belts: a.modify(); a.static_mesh_component.modify(); prop(a.static_mesh_component, 'visible', False); a.set_actor_hidden_in_game(True); a.set_actor_enable_collision(False); a.set_folder_path('HighCitadel/Replaced')

    # The real trees: one actor per 256 m cell with an instanced component per mesh.
    clear('HC_Firs_'); _raw = (G / 'pcg_check.raw').read_bytes(); import random; dice = random.Random(2312); grid, why, picked = {}, {}, []
    def cell_of(x, y): return (min(max(int((1000 - y) * 1.024), 0), 2047) * 2048 + min(max(int((x + 1000) * 1.024), 0), 2047)) * 3
    def near(x, y, d): return any(math.hypot(x - a, y - b) < d for i in (-1, 0, 1) for j in (-1, 0, 1) for a, b in grid.get((int(x // 8) + i, int(y // 8) + j), ()))
    def note(x, y): grid.setdefault((int(x // 8), int(y // 8)), []).append((x, y))
    for a in every:
        for c in a.get_components_by_class(u.StaticMeshComponent):
            if not c.static_mesh or MESHES.get(c.static_mesh.get_name(), {}).get('slot', 'R')[0] != 'T': continue
            if isinstance(c, u.InstancedStaticMeshComponent):
                for i in range(c.get_instance_count()): t = c.get_instance_transform(i, True); t = (t[1] if isinstance(t, tuple) else t).translation; note(t.x / 100, -t.y / 100)
            else: t = c.get_world_location(); note(t.x / 100, -t.y / 100)
    real = sum(map(len, grid.values()))
    for f in firs:
        x, y, belt, kind = f['x'], f['y'], f['mesh'] == 'SM_PineBelts', f.get('kind'); q = cell_of(x, y); room = road_distance(x, y)
        reason = 'near the route' if room < 2.4 else 'against a wall or walk' if f['free'] < 1.3 else 'on a building or path' if belt and _raw[q + 1] > 90 else 'in water' if _raw[q] > 200 and _raw[q + 1] <= 127 and _raw[q + 2] < 100 else 'in front of a view' if belt and 12 < _raw[q + 2] < 19 else 'a real tree stands there' if near(x, y, 3.2 if belt else 1.5) else None
        z0, z, up = f['land'], f['top'], f['up']
        if reason: why[reason] = why.get(reason, 0) + 1; continue
        tall = f['h'] * (1.25 if belt else dice.uniform(1., 1.15)); draw = dice.random()
        name = {'lip': 'SM_HC_Pine_C', 'dead': 'SM_HC_DeadTree_Pruned'}.get(kind) or ('SM_HC_Spruce_Full' if f['mesh'] == 'SM_VX_CitadelRock' else 'SM_HC_Hemlock' if draw < .28 and tall > 7.5 or tall > 21 else 'SM_HC_Spruce_Tall' if draw < .58 or tall > 14 else 'SM_HC_Spruce_Full')
        s = tall / MESHES[name]['size'][2]; lean = 7. if kind == 'lip' else 0.; picked.append((name, x, y, z - (.15 + (.35 if up < .6 else 0.)) * max(s, .5), dice.uniform(0, 360) if kind != 'lip' else -60., s, lean, f['route'], z - z0)); note(x, y)
    sds = u.get_engine_subsystem(u.SubobjectDataSubsystem); SL = u.SubobjectDataBlueprintFunctionLibrary; cells = {}
    for t in picked: cells.setdefault((math.floor(t[1] / 256), math.floor(-t[2] / 256)), []).append(t)
    for (i, j), ts in sorted(cells.items()):
        a = actors.spawn_actor_from_class(u.Actor, u.Vector((i + .5) * 25600, (j + .5) * 25600, sum(t[3] for t in ts) / len(ts) * 100)); a.set_actor_label('HC_Firs_%+d_%+d' % (i, j)); a.set_folder_path('HighCitadel/PCG/Firs')
        for name in sorted({t[0] for t in ts}):
            h, fail = sds.add_new_subobject(u.AddNewSubobjectParams(parent_handle=sds.k2_gather_subobject_data_for_instance(a)[0], new_class=u.InstancedStaticMeshComponent)); c = SL.get_object(SL.get_data(h)); assert isinstance(c, u.InstancedStaticMeshComponent), (fail, c)
            prop(c, 'mobility', u.ComponentMobility.STATIC); c.set_static_mesh(u.load_asset(mesh_path(name))); prop(c, 'use_default_collision', True); prop(c, 'world_position_offset_disable_distance', 7000); prop(c, 'shadow_cache_invalidation_behavior', u.ShadowCacheInvalidationBehavior.STATIC)
            c.add_instances([u.Transform(vec(x, y, z), u.Rotator(pitch=lean, yaw=yaw), u.Vector(s, s, s)) for n_, x, y, z, yaw, s, lean, _, _ in ts if n_ == name], False, True)
        prop(a, 'is_spatially_loaded', True); prop(a, 'runtime_grid', 'Trees_Cliffs')
        if lib.does_asset_exist(HLOD): prop(a, 'hlod_layer', u.load_asset(HLOD))
    back = [a for a in actors.get_all_level_actors() if a.get_actor_label().startswith('HC_Firs_')]; got = {}
    for a in back:
        for c in a.get_components_by_class(u.InstancedStaticMeshComponent):
            got[c.static_mesh.get_name()] = got.get(c.static_mesh.get_name(), 0) + c.get_instance_count(); t = c.get_instance_transform(0, True); t = t[1] if isinstance(t, tuple) else t
            assert any(math.hypot(t.translation.x / 100 - p[1], -t.translation.y / 100 - p[2]) < .1 and abs(t.scale3d.x - p[5]) < .01 for p in picked), 'instance not where it belongs'
    assert sum(got.values()) == len(picked); lift = sorted(p[8] for p in picked)
    log(('Real firs', len(picked), 'of', len(firs), got, 'in actors', len(back), 'within 350 m of the route', sum(p[7] < 350 for p in picked), 'left out', why, 'belts hidden', len(belts), 'real trees before', real, 'lift m (min, median, max)', [round(lift[k], 1) for k in (0, len(lift) // 2, -1)]))

if 'hlod' in S3:
    # Instancing only: the HLOD actors list the same meshes again, so nothing is merged and no Fab geometry is written into the map's files.
    if not lib.does_asset_exist(HLOD): assert lib.duplicate_asset(folder + '/HighCitadel_Biome1_HLODLayer_Instanced', HLOD)
    layer = u.load_asset(HLOD); prop(layer, 'layer_type', u.HLODLayerType.INSTANCING); s = layer.get_editor_property('hlod_builder_settings'); log(('HLOD settings', s.get_class().get_name() if s else None))
    prop(s, 'instance_filtering_type', u.InstanceFilteringType.FILTER_MINIMUM_EXTENT); prop(s, 'minimum_extent', 150.); prop(s, 'disallow_nanite', False); layer.set_editor_property('parent_layer', None); lib.save_loaded_asset(layer, False)
    n = {}
    for a in actors.get_all_level_actors():
        if str(a.get_editor_property('runtime_grid')) == 'Trees_Cliffs' or isinstance(a, u.PCGVolume) and any(k in a.get_actor_label() for k in ('_Trees', '_Rocks')):
            # What PCG planted got its layer from its volume (step3_pcg.py, volume()); it must not be changed afterwards.
            if isinstance(a, (u.PCGVolume, u.PCGPartitionActor)): assert a.get_editor_property('hlod_layer') == layer, ('place this area again', a.get_name())
            elif a.get_editor_property('hlod_layer') != layer: a.modify(); prop(a, 'hlod_layer', layer)
            n[a.get_class().get_name()] = n.get(a.get_class().get_name(), 0) + 1
    log(('HLOD actors to cover', n)); log(('Runtime grids', u.HCStep3Lib.configure_hlod('Trees_Cliffs', layer, 51200, 250000)))
RETIRED = ('SM_MR_Trees', 'SM_LochPines', 'SM_MR_Grass', 'SM_FellGrass', 'SM_Tussocks', 'SM_MR_Reeds', 'SM_RG_Firs', 'SM_RG_Plants', 'SM_RiverHeather', 'SM_RG_Stones', 'SM_TH_Firs')
if 'purge' in S3:
    gone = [a for a in actors.get_all_level_actors() if str(a.get_folder_path()) == 'HighCitadel/Retired']; rows = sorted((a.get_actor_label(), a.static_mesh_component.static_mesh.get_name() if isinstance(a, u.StaticMeshActor) else a.get_class().get_name()) for a in gone)
    odd = [r for r in rows if r[1] not in RETIRED]; assert not odd, ('not on the list, nothing deleted', odd)
    (out / 'purged_step3c.json').write_text(json.dumps(rows, indent=1)); log(('Purged', len(rows), rows)); actors.destroy_actors(gone) if gone else None

if 'cleanup' in S3:
    reg = u.AssetRegistryHelpers.get_asset_registry(); reg.wait_for_completion(); opt = u.AssetRegistryDependencyOptions(include_soft_package_references=True, include_hard_package_references=True)
    old = [assets + '/' + n for n in RETIRED if lib.does_asset_exist(assets + '/' + n)]
    for path in (str(a.package_name) for a in reg.get_assets_by_path(ENV, True)):
        name = path.rsplit('/', 1)[1]
        if path.startswith(FAB + '/'): continue
        new = mesh_path(name) if name in MESHES and name not in OWN else mi_path(name) if name.startswith('MI_HC_') else path.replace(ENV, FAB, 1) if name.startswith('T_FAB_') else path
        if new != path:
            if name.startswith('T_FAB_') and not lib.does_asset_exist(new): log(('Old and without a new copy', path))
            else: assert lib.does_asset_exist(new), new
            old.append(path)
    # The summer alder of Step 3b: its mesh, materials and textures among our own Fab copies (the pack itself stays).
    old += [q for q in sorted(str(x.package_name) for x in reg.get_assets_by_path(FAB, True)) if q.rsplit('/', 1)[1] in ('SM_HC_Alder', 'MI_HC_alderbark', 'MI_HC_alderleaf') or q.rsplit('/', 1)[1].startswith(('T_FAB_alderbark_', 'T_FAB_alderleaf_'))]
    if lib.does_asset_exist(ENV + '/Trees/SM_HC_Alder'): old.append(ENV + '/Trees/SM_HC_Alder')      # the Step 3b copy from before Shared/Fab
    users = {p: [str(r) for r in reg.get_referencers(p, opt) or () if str(r) not in old] for p in old}; used = {p: r[:6] for p, r in users.items() if r}
    log(('To delete', len(old), 'still used', used)); (out / 'cleanup_step3c.json').write_text(json.dumps(dict(deleted=old, used=used), indent=1)); assert not used, 'nothing deleted'
    if os.environ.get('HC_CLEANUP') == 'yes':
        order = sorted(old, key=lambda p: (0 if '/SM_' in p else 1 if '/MI_' in p else 2)); failed = [p for p in order if not lib.delete_asset(p)]; log(('Deleted', len(order) - len(failed), 'failed', failed)); assert not failed

if set(S3) & {'heroes', 'cliffwalk', 'chasmfirs', 'hlod', 'purge'} and 'place' not in S3: assert u.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
