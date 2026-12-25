"""Stage woods of arch.py (run.ps1 arch, HC_ARCH=woods): the conifers of valley_woods.json, as instances of the Step 3 trees and boulders.
East, the valley below the overlook (19), is always loaded: nobody can walk there, it is only a view, and instances of trees the map already uses cost
next to nothing in memory. Hill, behind the lower village (00b), streams with the other trees (grid Trees_Cliffs, HLOD_HC_TreesCliffs)."""
FAB_ = '/Game/Environment/Shared/Fab/'


def woods():
    rows = json.loads((here / 'valley_woods.json').read_text(encoding='utf-8')); old = [a for a in actors.get_all_level_actors() if a.get_actor_label().startswith('HC_Woods_')]
    if old: actors.destroy_actors(old)
    sds = u.get_engine_subsystem(u.SubobjectDataSubsystem); SL = u.SubobjectDataBlueprintFunctionLibrary; cells, tall, n = {}, {}, {}; layer = u.load_asset('/Game/Maps/Biome1_HighlandCitadel/PCG/HLOD_HC_TreesCliffs') or next((a.get_editor_property('hlod_layer') for a in actors.get_all_level_actors() if a.get_actor_label().startswith('HC_Firs_')), None)
    for q in rows: size = 512 if q[0] == 'East' else 256; cells.setdefault((q[0], math.floor(q[2] / size), math.floor(q[3] / size)), []).append(q)
    for (zone, i, j), ts in sorted(cells.items()):
        c0 = [sum(q[k] for q in ts) / len(ts) for k in (2, 3, 4)]; a = actors.spawn_actor_from_class(u.Actor, vec(*c0)); a.set_actor_label('HC_Woods_%s_%d_%d' % (zone, i, j)); a.set_folder_path('HighCitadel/PCG/Firs')
        for name in sorted({q[1] for q in ts}):
            mesh = u.load_asset(FAB_ + ('Rocks/' if 'Boulder' in name else 'Trees/') + name); assert mesh, name
            if name not in tall: tall[name] = mesh.get_bounds().box_extent.z * .02
            h, fail = sds.add_new_subobject(u.AddNewSubobjectParams(parent_handle=sds.k2_gather_subobject_data_for_instance(a)[0], new_class=u.InstancedStaticMeshComponent)); c = SL.get_object(SL.get_data(h)); assert isinstance(c, u.InstancedStaticMeshComponent), (fail, c)
            prop(c, 'mobility', u.ComponentMobility.STATIC); c.set_static_mesh(mesh); prop(c, 'world_position_offset_disable_distance', 7000); prop(c, 'shadow_cache_invalidation_behavior', u.ShadowCacheInvalidationBehavior.STATIC)
            if zone == 'East': c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION); prop(c, 'visible_in_ray_tracing', False); prop(c, 'affect_distance_field_lighting', False)
            else: prop(c, 'use_default_collision', True)
            c.add_instances([u.Transform(vec(*q[2:5]), u.Rotator(yaw=q[5]), u.Vector(1, 1, 1) * (q[6] / tall[name])) for q in ts if q[1] == name], False, True); n[zone] = n.get(zone, 0) + c.get_instance_count()
        prop(a, 'is_spatially_loaded', zone != 'East')
        if zone != 'East': prop(a, 'runtime_grid', 'Trees_Cliffs'); prop(a, 'hlod_layer', layer)
    assert sum(n.values()) == len(rows), (n, len(rows)); log(('Woods', n, 'actors', len(cells), 'heights of the trees', {k: round(v, 1) for k, v in tall.items()}, 'replaced', len(old), 'hlod', layer.get_name() if layer else None))
