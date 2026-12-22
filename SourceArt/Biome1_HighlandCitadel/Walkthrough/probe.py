"""Read-only test captures for planning views 19 to 21. Nothing is saved.
Writes Saved/HighCitadel/Probe/<name>.png for each entry of HC_PROBE (json list of
[name,x,y,z,az,pitch,fov,lumen,hidden labels]) or the defaults below."""
probe_out=out/'Probe';probe_out.mkdir(exist_ok=True)
shots=json.loads(os.environ.get('HC_PROBE','[]')) or [
    ['19_new',233.95,662.44,343.4,63,-5,88,1],
    ['19_new_nolumen',233.95,662.44,343.4,63,-5,88,0],
    ['19_wide',233.95,662.44,343.4,75,-6,100,1],
    ['19_old',256,674,343.5,92,-11,88,1],
    ['18_lumen',197.,633.,341.,12,4.7,94,1],
    ['18_nolumen',197.,633.,341.,12,4.7,94,0],
    ['top_east',240,690,700,90,-50,90,0]]
# HC_PROBE_LAND=novt: the landscape without its virtual texture read. In memory only. HC_PROBE_CMDS: console commands, ';' between them. HC_PROBE_PROFILE=n: n GPU
# profiles after each viewport shot, in the log (compare runs with each other, not with PIE).
land_mode=os.environ.get('HC_PROBE_LAND')
if land_mode=='novt':
    mi=u.load_asset(folder+'/Landscape/MI_HC_Landscape')
    M.set_material_instance_scalar_parameter_value(mi,'Read virtual texture',0.);M.update_material_instance(mi)
    log(('Read virtual texture',M.get_material_instance_scalar_parameter_value(mi,'Read virtual texture')))
# HC_PROBE_EXEC: a Python file run here first, in this script's globals (read-only audits: nothing is saved).
if os.environ.get('HC_PROBE_EXEC'):
    f=Path(os.environ['HC_PROBE_EXEC']);exec(compile(f.read_text(encoding='utf-8'),str(f),'exec'),globals())
for cmd in filter(None,os.environ.get('HC_PROBE_CMDS','').split(';')):u.SystemLibrary.execute_console_command(world,cmd.strip())
# HC_PROBE_TRACE: json list of [x,y] metres; logs what a vertical trace hits there and its material.
for x,y in json.loads(os.environ.get('HC_PROBE_TRACE','[]')):
    hit=u.SystemLibrary.line_trace_single(world,vec(x,y,3000),vec(x,y,-200),u.TraceTypeQuery.TRACE_TYPE_QUERY1,True,[],u.DrawDebugTrace.NONE,True)
    t=hit.to_tuple() if hit else None
    if t and t[0]:
        actor,comp=t[9],t[10]
        mat=comp.get_material(0) if comp else None
        log(('Trace',x,y,round(t[4].z/100,1),actor.get_actor_label() if actor else None,type(comp).__name__,mat.get_path_name() if mat else None))
    else:log(('Trace',x,y,'nothing'))
for a in actors.get_all_level_actors():
    if isinstance(a,u.Landscape):log(('Landscape',a.get_actor_label(),a.get_editor_property('landscape_material').get_path_name()))
mats={}
for a in actors.get_all_level_actors():
    if isinstance(a,u.LandscapeStreamingProxy):
        m=a.get_editor_property('landscape_material');k=m.get_path_name() if m else None;mats[k]=mats.get(k,0)+1
log(('Proxy materials',mats))
def probe_rays():
  for x,y,z,dx,dy,dz in json.loads(os.environ.get('HC_PROBE_RAYS','[]')):
    hit=u.SystemLibrary.line_trace_single(world,vec(x,y,z),vec(x+dx*80,y+dy*80,z+dz*80),u.TraceTypeQuery.TRACE_TYPE_QUERY1,True,[],u.DrawDebugTrace.NONE,True)
    t=hit.to_tuple() if hit else None
    if t and t[0]:
        c=t[10];ch=c.get_editor_property('lighting_channels') if c else None
        log(('Ray',x,y,z,dx,dy,dz,t[9].get_actor_label() if t[9] else None,sorted({c.get_material(i).get_name() for i in range(c.get_num_materials()) if c.get_material(i)}) if c else None,round(t[4].x/100,2),round(-t[4].y/100,2),round(t[4].z/100,2),
             [round(t[6].x,2),round(-t[6].y,2),round(t[6].z,2)],(ch.channel0,ch.channel1) if ch else None))
    else:log(('Ray',x,y,z,'nothing'))
for a in actors.get_all_level_actors():
    if a.get_actor_label().startswith('HCW_TH_') and isinstance(a,u.StaticMeshActor):a.static_mesh_component.static_mesh.get_editor_property('body_setup')
probe_trace('rays') if 'probe_trace' in globals() else None
for a in actors.get_all_level_actors():
    if a.get_actor_label().startswith('HCW_TH_') and isinstance(a,u.StaticMeshActor):
        c=a.static_mesh_component;m=c.static_mesh;bs=m.get_editor_property('body_setup') if m else None
        log(('Collision',a.get_actor_label(),str(c.get_collision_enabled()),str(c.get_collision_profile_name()),
             str(bs.get_editor_property('collision_trace_flag')) if bs else None,m.get_path_name() if m else None))
        if m:
            sme_=u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
            n=sme_.get_number_materials(m) if hasattr(sme_,'get_number_materials') else -1
            secs=[sme_.is_section_collision_enabled(m,0,i) for i in range(m.get_num_sections(0))] if hasattr(sme_,'is_section_collision_enabled') else '?'
            log(('Sections',a.get_actor_label(),m.get_num_sections(0),secs,m.get_editor_property('nanite_settings').enabled))
def probe_trace(tag):
    for x,y in ((238.25,705.),(238.25,690.),(236.,668.)):
        hit=u.SystemLibrary.line_trace_single(world,vec(x,y,3000),vec(x,y,-200),u.TraceTypeQuery.TRACE_TYPE_QUERY1,True,[],u.DrawDebugTrace.NONE,True)
        if not hit:continue                      # the test map has no citadel to hit
        t=hit.to_tuple()
        log(('Retrace',tag,x,y,t[9].get_actor_label() if t[0] and t[9] else None,round(t[4].z/100,2) if t[0] else None))
if os.environ.get('HC_PROBE_REPHYS'):
    probe_trace('before')
    for a in actors.get_all_level_actors():
        if a.get_actor_label() in ('HCW_TH_Hall','HCW_TH_Cloister','HCW_TH_Overlook'):
            c=a.static_mesh_component;c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION);c.set_collision_enabled(u.CollisionEnabled.QUERY_AND_PHYSICS)
    probe_trace('toggled')
    for a in actors.get_all_level_actors():
        if a.get_actor_label() in ('HCW_TH_Hall','HCW_TH_Cloister','HCW_TH_Overlook'):
            c=a.static_mesh_component;m=c.static_mesh;c.set_static_mesh(None);c.set_static_mesh(m)
    probe_trace('reset mesh')
probe_trace('cook')
probe_rays()
box=json.loads(os.environ.get('HC_PROBE_BOX','null'))
if box:
    x0,x1,y0,y1,z0,z1=box
    for a in actors.get_all_level_actors():
        if not isinstance(a,u.StaticMeshActor):continue
        o,e=a.get_actor_bounds(False)
        ax0,ax1=(o.x-e.x)/100,(o.x+e.x)/100;ay0,ay1=-(o.y+e.y)/100,-(o.y-e.y)/100;az0,az1=(o.z-e.z)/100,(o.z+e.z)/100
        if ax1<x0 or ax0>x1 or ay1<y0 or ay0>y1 or az1<z0 or az0>z1:continue
        c=a.static_mesh_component;m=c.get_material(0)
        log(('Overlap',a.get_actor_label(),str(a.get_folder_path()),m.get_name() if m else None,a.is_hidden_ed(),round(ax0),round(ax1),round(ay0),round(ay1),round(az0),round(az1)))
# HC_PROBE_MIRROR=1: a perfect mirror (metallic 1, roughness 0) on the loch, to test reflections in captures.
if os.environ.get('HC_PROBE_MIRROR')=='1':
    mp=assets+'/Probe/M_ProbeMirror'
    mm=u.load_asset(mp) if lib.does_asset_exist(mp) else tools.create_asset('M_ProbeMirror',assets+'/Probe',u.Material,u.MaterialFactoryNew())
    M.delete_all_material_expressions(mm)
    for v,pin in ((1.,u.MaterialProperty.MP_BASE_COLOR),(1.,u.MaterialProperty.MP_METALLIC),(0.,u.MaterialProperty.MP_ROUGHNESS)):
        e=M.create_material_expression(mm,u.MaterialExpressionConstant,-300,0);e.set_editor_property('r',v)
        M.connect_material_property(e,'',pin)
    M.recompile_material(mm)
    for a in actors.get_all_level_actors():
        if a.get_actor_label()=='HCW_SM_LochAndRiver':a.static_mesh_component.set_material(0,mm);log(('Mirror on',a.get_actor_label()))
# HC_PROBE_INSPECT: json list of labels; logs the visibility state of their primitive components.
for a in actors.get_all_level_actors():
    if a.get_actor_label() in json.loads(os.environ.get('HC_PROBE_INSPECT','[]')):
        for c in a.get_components_by_class(u.PrimitiveComponent):
            log(('Inspect',a.get_actor_label(),c.get_name(),c.is_visible(),c.get_editor_property('visible'),
                 c.get_editor_property('hidden_in_game'),a.is_hidden_ed(),a.get_editor_property('hidden')))
cam=actors.spawn_actor_from_class(u.SceneCapture2D,u.Vector(0,0,150000),transient=True)
comp=cam.get_component_by_class(u.SceneCaptureComponent2D)
prop(comp,'capture_every_frame',False)
prop(comp,'capture_on_movement',False)
prop(comp,'capture_source',u.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
# HC_PROBE_GAME=1: capture as the player sees it (the map's post-process, auto exposure,
# bloom and Lumen, no overrides), like check.py. Otherwise the old fixed review exposure.
GAME_VIEW=os.environ.get('HC_PROBE_GAME')=='1'
if not GAME_VIEW:
    pp=comp.get_editor_property('post_process_settings')
    for name,val in [('auto_exposure_min_brightness',1.),('auto_exposure_max_brightness',1.)]:
        prop(pp,'override_'+name,True);prop(pp,name,val)
    prop(comp,'post_process_settings',pp)
    flags=[]
    for name in ('Bloom','EyeAdaptation','MotionBlur'):
        f=u.EngineShowFlagsSetting();prop(f,'show_flag_name',name);prop(f,'enabled',False)
        flags.append(f)
    prop(comp,'show_flag_settings',flags)
# HC_PROBE_SERIES: json list of frame counts at which every shot is also exported (name_fNN).
SERIES=json.loads(os.environ.get('HC_PROBE_SERIES','[]'))
# HC_PROBE_RIG=1: build the Step 1 lighting rig in this session first (rig.py, not saved).
if os.environ.get('HC_PROBE_RIG')=='1':
    exec(compile((here/'rig.py').read_text(encoding='utf-8-sig'),'rig.py','exec'),globals())
u.HCCheckpointLib.finish_ground_rendering()
target=u.RenderingLibrary.create_render_target2d(world,1152,648,u.TextureRenderTargetFormat.RTF_RGBA8)
prop(comp,'texture_target',target)
# HC_PROBE_MAINRENDER=1: render the capture inside the main renderer (shares its Lumen state).
if os.environ.get('HC_PROBE_MAINRENDER')=='1':prop(comp,'render_in_main_renderer',True);log(('Main renderer',comp.get_editor_property('render_in_main_renderer')))
def probe_views():
    for name,x,y,z,az,pitch,fov,lumen,*hide in shots:
        if 'probe_before' in globals():probe_before(name)   # defined by HC_PROBE_EXEC
        off=hide[1] if len(hide)>1 else []
        for cmd in (hide[2] if len(hide)>2 else []):u.SystemLibrary.execute_console_command(world,cmd)
        n_off=[]
        # Only shots that name lights to turn off touch light visibility: the Step 1 rig keeps the
        # old lights hidden in the map, and switching every light on would bring them back.
        for a in (actors.get_all_level_actors() if off else []):
            lab=a.get_actor_label()
            for lc in a.get_components_by_class(u.LightComponentBase):
                dark=lab in off or ('*' in off and lab.startswith('HCW_') and not lab.startswith('HCW_TH_'))
                lc.set_visibility(not dark);lc.set_editor_property('visible',not dark)
                if dark:n_off.append(lab)
        if off:log(('LightsOff',name,n_off))
        flags=[]
        for f,v in (hide[3] if len(hide)>3 else []):
            e=u.EngineShowFlagsSetting();e.set_editor_property('show_flag_name',f);e.set_editor_property('enabled',bool(v));flags.append(e)
        if flags or not GAME_VIEW:comp.set_editor_property('show_flag_settings',flags)
        # hide[4]: post-process overrides on HC_Grade for this shot (name: value), reset per shot.
        grades=[a for a in actors.get_all_level_actors() if a.get_actor_label()=='HC_Grade']
        if grades and any(len(sh)>12 for sh in shots):
            g=grades[0]
            if not hasattr(probe_views,'base'):probe_views.base=g.get_editor_property('settings')
            g.set_editor_property('settings',probe_views.base)
            s=g.get_editor_property('settings')
            for k,v in (hide[4] if len(hide)>4 else {}).items():
                s.set_editor_property('override_'+k,True)
                # 'enum:ReflectionMethod.SCREEN_SPACE' names an enum value of unreal.
                if isinstance(v,str) and v.startswith('enum:'):v=eval('u.'+v[5:])
                s.set_editor_property(k,u.Vector4(v,v,v,1.) if k.startswith('color_') else v)
            g.set_editor_property('settings',s)
            if len(hide)>4:log(('Grade',name,hide[4]))
        # hide[6]: {label: {property: value}} on the components of that actor that have the property
        # (lights, fog ...), reset per shot. A list value of 3 or 4 numbers becomes a LinearColor.
        if not hasattr(probe_views,'lights'):probe_views.lights={}
        def comps(lab):
            return [c for a in actors.get_all_level_actors() if a.get_actor_label()==lab
                    for c in a.get_components_by_class(u.SceneComponent)]
        for (lab,cn,k),v in probe_views.lights.items():
            for c in comps(lab):
                if c.get_name()==cn:c.set_editor_property(k,v)
        for lab,kv in (hide[5+1] if len(hide)>6 else {}).items():
            for c in comps(lab):
                for k,v in kv.items():
                    try:old=c.get_editor_property(k)
                    except Exception:continue
                    probe_views.lights.setdefault((lab,c.get_name(),k),old)
                    if isinstance(v,list):
                        v=(u.Color(r=int(round(v[0]*255)),g=int(round(v[1]*255)),b=int(round(v[2]*255)),a=255)
                           if isinstance(old,u.Color) else u.LinearColor(*(list(v)+[1.])[:4]))
                    c.set_editor_property(k,v)
                if isinstance(c,u.SkyLightComponent):c.recapture_sky()
            log(('Set',name,lab,kv))
        # hide[5]: recapture every sky light before this shot.
        if len(hide)>5 and hide[5]:
            for a in actors.get_all_level_actors():
                for c in a.get_components_by_class(u.SkyLightComponent):
                    c.recapture_sky();log(('Recapture',name,a.get_actor_label()))
        comp.clear_hidden_components()
        for a in actors.get_all_level_actors():
            if hide and (a.get_actor_label() in hide[0] or ('@old' in hide[0] and a.get_actor_label() in globals().get('OLD_SKY_LABELS',[]))):
                comp.hide_actor_components(a)
        prop(comp,'always_persist_rendering_state',bool(lumen) or GAME_VIEW)
        prop(comp,'fov_angle',float(fov))
        cam.set_actor_location_and_rotation(vec(x,y,z),u.Rotator(pitch=pitch,yaw=az-90),False,True)
        if os.environ.get('HC_PROBE_VIEWPORT')=='1':
            # The game renderer (Lumen) through the level viewport; show flags and hidden actors do not apply.
            yield from viewport_shot(name,x,y,z,az,pitch,fov,probe_out,int(os.environ.get('HC_VIEWPORT_FRAMES','96')))
            for k in range(int(os.environ.get('HC_PROBE_PROFILE','0'))):
                log(('Profile',land_mode or 'new',name,k));les=u.get_editor_subsystem(u.LevelEditorSubsystem)
                for _ in range(6):les.editor_invalidate_viewports();yield
                u.SystemLibrary.execute_console_command(world,'ProfileGPU')
                for _ in range(6):les.editor_invalidate_viewports();yield
            # HC_PROBE_LIVE=n: after the shot, n realtime frames into a CSV profile of its own (Saved/Profiling/CSV).
            live=int(os.environ.get('HC_PROBE_LIVE','0'))
            if live:
                les=u.get_editor_subsystem(u.LevelEditorSubsystem);les.editor_set_viewport_realtime(True)
                for _ in range(60):les.editor_invalidate_viewports();yield
                u.SystemLibrary.execute_console_command(world,'csvprofile frames=%d'%live)
                for _ in range(live+260):les.editor_invalidate_viewports();yield     # the file is written after the last frame
                files=sorted((here.parents[2]/'Saved/Profiling/CSV').glob('*.csv'),key=lambda f:f.stat().st_mtime);log(('Live profile',name,files[-1].name if files else None))
            log(('Probe',name,'viewport'))
            log(('Warnings',name,list(u.HCGroundLib.screen_warnings())))   # what the editor draws over the viewport
            continue
        frames=max(SERIES) if SERIES else 64 if GAME_VIEW else 40 if lumen else 8
        for i in range(frames):
            comp.capture_scene()
            yield
            if i+1 in SERIES:
                u.RenderingLibrary.export_render_target(world,target,str(probe_out),'%s_f%03d.png'%(name,i+1))
        u.HCCheckpointLib.finish_ground_rendering()
        comp.capture_scene()
        yield
        u.RenderingLibrary.export_render_target(world,target,str(probe_out),name+'.png')
        log(('Probe',name))
def probe_tick(dt):
    if capture_sequence.gi_running:return
    try:
        next(capture_sequence)
        return
    except StopIteration:
        (out/(mode+'.ok')).write_text(os.environ['HC_RUN_ID'])
        log('Done '+mode)
    except Exception:
        log(traceback.format_exc())
    u.unregister_slate_post_tick_callback(capture_handle)
    u.EditorPythonScripting.set_keep_python_script_alive(False)
    actors.destroy_actor(cam)
capture_sequence=probe_views()
capture_handle=u.register_slate_post_tick_callback(probe_tick)
u.EditorPythonScripting.set_keep_python_script_alive(True)
