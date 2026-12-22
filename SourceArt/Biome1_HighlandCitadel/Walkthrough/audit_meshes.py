"""Read-only audit of the loaded map (probe.py, HC_PROBE_EXEC): every static mesh with its triangles, Nanite, shadow
and ray tracing flags -> Saved/HighCitadel/mesh_audit.json; the landscape's out-of-date counts; and a CSV profile
(Saved/Profiling/CSV) with RayTracingGeometry/TotalAlwaysResidentSizeMB, the number behind the editor's
"always resident memory" warning. That number counts the last LOD of every loaded mesh whose asset supports ray
tracing, whatever the component flags say."""
sme = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
rows = {}
for a in actors.get_all_level_actors():
    for c in a.get_components_by_class(u.StaticMeshComponent):
        m = c.static_mesh
        if not m: continue
        key = m.get_path_name().split('.')[0]
        n = c.get_instance_count() if isinstance(c, u.InstancedStaticMeshComponent) else 1
        r = rows.setdefault(key, dict(lods=m.get_num_lods(), tris=m.get_num_triangles(m.get_num_lods() - 1), tris0=m.get_num_triangles(0),
                                      nanite=bool(m.get_editor_property('nanite_settings').enabled), rt_asset=bool(m.get_editor_property('support_ray_tracing')),
                                      size=round(m.get_bounds().sphere_radius / 100), n=0, shadow=0, rt=0, labels=[]))
        r['n'] += n; r['shadow'] += bool(c.get_editor_property('cast_shadow')); r['rt'] += bool(c.get_editor_property('visible_in_ray_tracing'))
        if len(r['labels']) < 3: r['labels'].append(a.get_actor_label())
(out / 'mesh_audit.json').write_text(json.dumps(rows, indent=1))
log(('Mesh audit', len(rows), 'meshes', sum(r['tris'] for r in rows.values() if r['rt_asset']), 'triangles in last LODs with ray tracing'))
log(('Landscape outdated', u.HCGroundLib.landscape_outdated()))
u.SystemLibrary.execute_console_command(world, 'csvprofile frames=400')
