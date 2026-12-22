"""Apply the saved heightfield and build the Nanite Landscape for this level."""
def mountain_renderer():
    terrain,=[a for a in actors.get_all_level_actors() if isinstance(a,u.Landscape)]
    tiles=[a for a in actors.get_all_level_actors() if isinstance(a,u.LandscapeStreamingProxy)]
    assert len(tiles)==256
    enabled=os.environ.get('HC_MOUNTAIN_RENDERER','nanite')=='nanite'
    u.SystemLibrary.execute_console_command(world,'landscape.Nanite.MaxSimultaneousMultithreadBuilds 5')
    u.SystemLibrary.execute_console_command(world,'Interchange.FeatureFlags.Import.FBX 0')
    if os.environ.get('HC_WALKTHROUGH_CLIFFS')=='1':
        result=u.HCCheckpointLib.apply_heights(str(out/'HighCitadel.r16'))
        log(result)
        assert result.startswith('OK')
        u.HCCheckpointLib.prepare_walk()
        import_asset('T_HighCitadel_Path')
        falls,=[a for a in actors.get_all_level_actors() if a.get_actor_label()=='HCW_SM_WeepingFalls']
        c=falls.static_mesh_component
        mat=c.get_material(0)
        obj=import_asset('SM_WeepingFalls')
        falls.modify()
        c.set_static_mesh(obj);c.set_material(0,mat)
    # Landscape saves generate the components synchronously from editor
    # heights. The heightfield remains the editable and collision source.
    for a in [terrain]+tiles:
        a.modify()
        if a.get_editor_property('enable_nanite')!=enabled:prop(a,'enable_nanite',enabled)
        if enabled:
            if not a.get_editor_property('nanite_skirt_enabled'):prop(a,'nanite_skirt_enabled',True)
            if abs(a.get_editor_property('nanite_skirt_depth')-.18)>.001:prop(a,'nanite_skirt_depth',.18)
    log(('Landscape tiles before save',sum(a.get_editor_property('enable_nanite') for a in tiles)))
    assert u.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
    u.HCCheckpointLib.finish_ground_rendering()
    count=sum(1 for a in tiles for c in a.get_components_by_class(u.StaticMeshComponent) if 'Nanite' in c.get_class().get_name())
    log(('Landscape Nanite components',count))
    if enabled:assert count>=len(tiles)
mountain_renderer()
