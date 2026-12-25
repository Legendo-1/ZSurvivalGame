"""Walkthrough 16 to 18: the chasm bridge, citadel gate, vaulted porch and terraces.
Mode citadel applies the citadel terrain, removes the old crown bridge greyboxes and
places SM_V_CitadelBridge, SM_V_CitadelGate and SM_V_CitadelRock with their lamps.
layout.py runs it too, after village.py, without touching the terrain."""
def apply_citadel():
    group='Citadel'
    retired=('HCW_CrownBridge','HCW_UnderArch_','HCW_Brace_','HCW_CrownFlight_','HCW_CrownGate_',
             'HCW_GateSpire_','HCW_Gallery_','HCW_Overlook')
    def stale(a):
        label=a.get_actor_label();folder=str(a.get_folder_path())
        if mode=='citadel' and label in ('HCW_View_16','HCW_View_17','HCW_View_18'):return True
        if folder.startswith('HighCitadel/'+group):return True
        return folder in ('HighCitadel/Crown','HighCitadel/Crown/Parapets') and label.startswith(retired)
    old=[a for a in actors.get_all_level_actors() if stale(a)]
    log(('Citadel replaces',len(old),sorted({a.get_actor_label().rsplit('_',1)[0] for a in old})))
    if old:actors.destroy_actors(old)
    assert 'HCW_EastBellKeep' not in [a.get_actor_label() for a in actors.get_all_level_actors()]
    u.SystemLibrary.execute_console_command(world,'Interchange.FeatureFlags.Import.FBX 0')
    if mode=='citadel':
        env=dict(globals())
        src=(here/'cameras.py').read_text(encoding='utf-8-sig')
        exec(compile(src[:src.index('spawn(u.PlayerStart')],'views.py','exec'),env)
        u.SystemLibrary.execute_console_command(world,'landscape.Nanite.MaxSimultaneousMultithreadBuilds 5')
        result=u.HCCheckpointLib.apply_heights(str(out/'HighCitadel.r16'))
        log(result)
        assert result.startswith('OK')
        u.HCCheckpointLib.prepare_walk()
        import_asset('T_HighCitadel_Path')
        # Meshes baked against the terrain next to the new route.
        for name in [n for n in os.environ.get('HC_CITADEL_REIMPORT','SM_V_AscentWalk,SM_V_PassRock,SM_Basalt').split(',') if n]:
            label={'SM_V_AscentWalk':'Pass_AscentWalk','SM_V_PassRock':'Pass_PassRock'}.get(name,name)
            actor=placed('HCW_'+label)
            if not actor or step4_owns(label):continue   # built by arch.py (realism Step 4), or gone
            c=actor.static_mesh_component;prev=c.get_material(0)
            obj=import_asset(name)
            if name=='SM_V_AscentWalk':
                bs=obj.get_editor_property('body_setup')
                bs.modify();prop(bs,'collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
                obj.modify();lib.save_loaded_asset(obj,False)
            actor.modify();c.set_static_mesh(obj);c.set_material(0,prev)
            log(('Reimported',name))
        code=(here/'ground.hlsl').read_text(encoding='utf-8-sig')
        material('Fell',code,u.load_asset(assets+'/T_HighCitadel_Path'))
        # The upper walk lighting now reaches past the bridge, so refresh every finish that uses it.
        material('Crags','float PathMask=0.;\n'+code)
        for name,v in [('Block',.27),('Roof',.112),('Edge',.19)]:
            material(name,'return float3(%f,%f,%f);'%(v*.94,v*.98,v))
        # Rebuild the masonry material so the bridge iron gets its own finish.
        exec(compile((here/'passlight.py').read_text(encoding='utf-8-sig'),'passlight.py','exec'),dict(globals()))
    finish=u.load_asset(assets+'/M_Village')
    for piece in ['CitadelBridge','CitadelGate','CitadelRock','CathedralFront']:
        if step4_owns(piece):continue   # built by arch.py (realism Step 4)
        m=import_asset('SM_V_'+piece)
        if piece!='CitadelRock':
            bs=m.get_editor_property('body_setup')
            bs.modify();prop(bs,'collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
            m.modify();lib.save_loaded_asset(m,False)
        a=spawn(u.StaticMeshActor,piece,(0,0,0),group=group)
        c=a.static_mesh_component
        c.set_static_mesh(m);c.set_material(0,finish)
        if piece=='CitadelRock':
            c.set_collision_profile_name('NoCollision')
            c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
        else:c.set_collision_profile_name('BlockAll')
    # The cathedral greybox takes the dark masonry finish of the citadel; its roofs stay as they are.
    plain=[u.load_asset(assets+'/M_'+k) for k in ('Block','Edge')]
    stone=0
    for a in actors.get_all_level_actors():
        if str(a.get_folder_path()) not in ('HighCitadel/Crown','HighCitadel/Crown/Parapets'):continue
        if not a.get_actor_label().startswith(('HCW_Cathedral_','HCW_Spire_','HCW_Buttress_','HCW_WestFront_')):continue
        c=a.static_mesh_component
        if c.get_material(0) in plain:
            a.modify();c.set_material(0,finish);stone+=1
    log(('Cathedral stone',stone))
    for label,x,y,z,intensity,radius in json.loads((out/'citadel_lights.json').read_text()):
        if step4_owns('CitadelLight_'+label):continue
        a=spawn(u.PointLight,'CitadelLight_'+label,(x,y,z),group=group+'/Light')
        lc=a.get_component_by_class(u.PointLightComponent)
        lc.set_mobility(u.ComponentMobility.MOVABLE)
        lc.set_cast_shadows(False)
        lc.set_intensity(intensity);lc.set_attenuation_radius(radius*100)
        lc.set_light_color(u.LinearColor(1,.455,.16,1))
    log(('Finished citadel',len(old)))
apply_citadel()
