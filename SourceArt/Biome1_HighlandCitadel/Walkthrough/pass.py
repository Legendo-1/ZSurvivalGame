"""Refresh the cliff road, lookout crossing and stair approach only."""
def apply_pass():
    group='Weeping Chasm'
    def replace(actor):
        label=actor.get_actor_label()
        if mode=='pass' and label in ['HCW_View_13','HCW_View_14','HCW_View_15']:return True
        if str(actor.get_folder_path())!='HighCitadel/'+group:return False
        return label.startswith(('HCW_Watchtower_', 'HCW_WatchEastPier','HCW_WatchLintel_',
                'HCW_Battlements_', 'HCW_Alpine_', 'HCW_Pass_', 'HCW_ChasmMist_')) and (
                mode=='pass' or not label.startswith('HCW_ChasmMist_'))
    old=[a for a in actors.get_all_level_actors() if replace(a)]
    if old:actors.destroy_actors(old)
    u.SystemLibrary.execute_console_command(world,'Interchange.FeatureFlags.Import.FBX 0')
    if mode=='pass':
        env=dict(globals())
        src=(here/'cameras.py').read_text(encoding='utf-8-sig')
        exec(compile(src[:src.index('spawn(u.PlayerStart')],'views.py','exec'),env)
        if os.environ.get('HC_WALKTHROUGH_CLIFFS')=='1' or os.environ.get('HC_WALKTHROUGH_BANK')=='1':
            u.SystemLibrary.execute_console_command(world,'landscape.Nanite.MaxSimultaneousMultithreadBuilds 5')
            result=u.HCCheckpointLib.apply_heights(str(out/'HighCitadel.r16'))
            log(result)
            assert result.startswith('OK')
            u.HCCheckpointLib.prepare_walk()
            import_asset('T_HighCitadel_Path')
            for name,label in [('SM_Basalt','SM_Basalt'),('SM_PineBelts','SM_PineBelts'),('SM_WeepingFalls','SM_WeepingFalls'),
                    ('SM_V_CragPines','WestRim'),('SM_V_ChasmWall','EasternWall'),('SM_V_EastGate','MountainGate'),
                    ('SM_V_CliffLane','UpperStreet'),('SM_V_Ironwork','CliffBalustrade')]:
                if os.environ.get('HC_WALKTHROUGH_BANK')=='1' and name!='SM_WeepingFalls':continue
                if step4_owns(label):continue   # built by arch.py (realism Step 4)
                actor,=[a for a in actors.get_all_level_actors() if a.get_actor_label()=='HCW_'+label]
                c=actor.static_mesh_component;prev=c.get_material(0)
                obj=import_asset(name)
                if label in ('UpperStreet','MountainGate'):
                    bs=obj.get_editor_property('body_setup')
                    bs.modify();prop(bs,'collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
                    obj.modify();lib.save_loaded_asset(obj,False)
                actor.modify();c.set_static_mesh(obj);c.set_material(0,prev)
        exec(compile((here/'chasm_mist.py').read_text(encoding='utf-8-sig'),'chasm_mist.py','exec'),env)
        code=(here/'ground.hlsl').read_text(encoding='utf-8-sig')
        common=code[:code.index('float2 st=')]
        material('Fell',code,u.load_asset(assets+'/T_HighCitadel_Path'))
        material('Spray',common+(here/'spray.hlsl').read_text(encoding='utf-8-sig'))
    if not step4_owns('WatchBridge'):   # arch.py builds the iron bridge (realism Step 4)
        deck,=[a for a in actors.get_all_level_actors() if a.get_actor_label().startswith('HCW_WatchBridge_')]
        deck.modify()
        p=deck.get_actor_location()
        deck.set_actor_location(u.Vector(8600,p.y,p.z),False,True)
        deck.set_actor_scale3d(u.Vector(48.08,6.,1.55))
    finish=u.load_asset(assets+'/M_Village')
    for piece in ['GorgeWalk','WatchHouse','AscentWalk','PassRock']:
        if step4_owns('Pass_'+piece):continue   # built by arch.py (realism Step 4)
        if os.environ.get('HC_WALKTHROUGH_BANK')=='1' and piece!='PassRock':
            m=u.load_asset(assets+'/SM_V_'+piece)
        else:m=import_asset('SM_V_'+piece)
        if piece!='PassRock':
            bs=m.get_editor_property('body_setup')
            bs.modify();prop(bs,'collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
            m.modify();lib.save_loaded_asset(m,False)
        a=spawn(u.StaticMeshActor,'Pass_'+piece,(57,450,274) if piece=='WatchHouse' else (0,0,0),group=group)
        c=a.static_mesh_component
        c.set_static_mesh(m);c.set_material(0,finish)
        c.set_collision_profile_name('NoCollision' if piece=='PassRock' else 'BlockAll')
    # The cloud card Pass_HighClouds is retired: the rig's sky dome is the one sky (realism Step 1).
    exec(compile((here/'passlight.py').read_text(encoding='utf-8-sig'),'passlight.py','exec'),dict(globals()))
    log(('Finished pass',len(old)))
apply_pass()
