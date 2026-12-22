"""Offscreen diagnostic only. This process closes without saving actor or map changes."""
src=(here/'check.py').read_text(encoding='utf-8-sig')
exec(compile(src[src.index('cam=actors.spawn_actor_from_class'):src.index("assert len(proxies)==",src.index('cam=actors.spawn_actor_from_class'))],'capture_setup','exec'),globals())
views=json.loads((out/'views.json').read_text())
sets={'scenery':[],'village':[],'other':[],'terrain':[]}
for actor in actors.get_all_level_actors():
    if isinstance(actor,u.StaticMeshActor):
        label=actor.get_actor_label()
        c=actor.static_mesh_component
        if not c.get_editor_property('cast_shadow'):continue
        if label.removeprefix('HCW_') in site['meshes']:tag='scenery'
        elif str(actor.get_folder_path()).startswith('HighCitadel/Village'):tag='village'
        else:tag='other'
        sets[tag].append(c)
    elif isinstance(actor,(u.Landscape,u.LandscapeStreamingProxy)):
        for c in actor.get_components_by_class(u.LandscapeComponent):
            if c.get_editor_property('cast_shadow'):sets['terrain'].append(c)
log({tag:len(cs) for tag,cs in sets.items()})
for enable in ['scenery village other','terrain scenery village other']:
    log(('Test shadows',enable))
    for tag,cs in sets.items():
        for c in cs:
            c.set_cast_shadow(tag in enable)
    u.HCCheckpointLib.finish_ground_rendering()
    for k,x,y,z,az,pitch,fov in views*3:
        prop(comp,'fov_angle',float(fov))
        cam.set_actor_location_and_rotation(vec(x,y,z),u.Rotator(pitch=pitch,yaw=az-90),False,True)
        comp.capture_scene()
        u.HCCheckpointLib.finish_ground_rendering()
        comp.capture_scene()
        u.HCCheckpointLib.finish_ground_rendering()
    log(('End shadows',enable))
actors.destroy_actor(cam)
log('All original shadow flags restored.')
