import os,math,struct,json,traceback,random
from pathlib import Path
import unreal as u
here=Path(__file__).resolve().parent
out=here.parents[2]/'Saved/HighCitadel'
mode=os.environ['HC_WALKTHROUGH']
site=json.loads((out/'site.json').read_text())
folder='/Game/Maps/Biome1_HighlandCitadel'
level_of_biome,hub_map=folder+'/HighCitadel_Biome1','/Game/Maps/Hub_ThroneHall'
level={'Hub_ThroneHall':hub_map}.get(os.environ.get('HC_LEVEL'),folder+'/'+os.environ['HC_LEVEL']) if os.environ.get('HC_LEVEL') else hub_map if mode=='hub' else level_of_biome   # HC_LEVEL: the name of another map (Hub_ThroneHall, or L_HC_AssetTest in this folder)
assets=folder+'/Walkthrough'
# Script meshes that PCG replaced (realism Step 3, step3_pcg.py): the area modes no longer place them.
REPLACED=('SM_MR_Wood','SM_MR_Slabs','SM_LochStrata',                                                        # replaced and deleted in Step 3
          'SM_MR_Trees','SM_LochPines','SM_MR_Grass','SM_FellGrass','SM_Tussocks','SM_MR_Reeds',              # replaced in Step 3b, deleted in Step 3c
          'SM_RG_Firs','SM_GorgeFir','SM_RG_Plants','SM_RiverHeather','SM_RG_Stones','SM_GorgeStones','SM_TH_Firs')
levels=u.get_editor_subsystem(u.LevelEditorSubsystem)
actors=u.get_editor_subsystem(u.EditorActorSubsystem)
lib=u.EditorAssetLibrary
tools=u.AssetToolsHelpers.get_asset_tools()
M=u.MaterialEditingLibrary
def log(x):u.log('HCW '+str(x))
def vec(x,y,z):return u.Vector(x*100,-y*100,z*100)
def spawn(cls,name,pos,rot=None,group='Landscape'):
    a=actors.spawn_actor_from_class(cls,vec(*pos),rot or u.Rotator())
    a.set_actor_label('HCW_'+name)
    a.set_folder_path('HighCitadel/'+group)
    if isinstance(a,(u.StaticMeshActor,u.CameraActor)):a.set_editor_property('is_spatially_loaded',False)
    return a
def prop(a,k,v):a.set_editor_property(k,v)
# Rebuild guard (realism Step 4): the actors that arch.py owns, zone by zone. The area modes neither place nor replace them, and
# arch.py puts them back after every mode that rebuilds one of those areas.
STEP4_PLANS={f.stem[6:]:json.loads(f.read_text()) for f in sorted((here.parent/'Architecture').glob('step4_*.json'))}
STEP4={s for p in STEP4_PLANS.values() for s in p['owned']}
STEP4_ACTORS={k:q for p in STEP4_PLANS.values() for k,q in p['actors'].items()}
def placed(label):
    """The actor with this label, or None where a later step took it out or hid it (folder Replaced)."""
    return next((a for a in actors.get_all_level_actors() if a.get_actor_label()==label and str(a.get_folder_path())!='HighCitadel/Replaced'),None)
def step4_owns(label):return (label[4:] if label.startswith('HCW_') else label) in STEP4
def run_particles():
    """This editor activates Niagara systems but never ticks them, so every frame moves them on by hand (the game needs no such help)."""
    if 'particle_tick' in globals():return
    fx=[a.get_component_by_class(u.NiagaraComponent) for a in actors.get_all_level_actors() if isinstance(a,u.NiagaraActor) and not a.is_hidden_ed()]
    def tick(dt):
        for c in fx:
            if not c.is_active():c.activate(True)
            c.advance_simulation(1,min(dt,.05))
    for c in fx:c.activate(True);c.advance_simulation(240,.05)
    globals()['particle_tick']=u.register_slate_post_tick_callback(tick) if fx else None;log(('Particles',len(fx)))
def viewport_shot(name,x,y,z,az,pitch,fov,dest,frames,commands=()):
    """Generator: one screenshot through the editor's level viewport, the game renderer with Lumen
    GI and reflections, the map's post-process and eye adaptation (realism rule 5). Scene captures
    run without Lumen here: Lumen GI and reflections on or off gave identical captures, and a
    perfect mirror on the loch showed only the sky light (21 Dec 2026)."""
    les=u.get_editor_subsystem(u.LevelEditorSubsystem);run_particles()
    cam=globals().get('_viewport_cam')
    if cam is None:
        cam=actors.spawn_actor_from_class(u.CameraActor,u.Vector(0,0,150000),u.Rotator(),transient=True)
        prop(cam.get_component_by_class(u.CameraComponent),'constrain_aspect_ratio',False)
        globals()['_viewport_cam']=cam
        les.editor_set_game_view(True)
    prop(cam.get_component_by_class(u.CameraComponent),'field_of_view',float(fov))
    cam.set_actor_location_and_rotation(vec(x,y,z),u.Rotator(pitch=pitch,yaw=az-90),False,True)
    les.pilot_level_actor(cam)
    for cmd in commands:u.SystemLibrary.execute_console_command(world,cmd)
    for _ in range(frames):yield
    u.HCCheckpointLib.finish_ground_rendering()
    yield
    path=(Path(dest)/(name+'.png')).as_posix()
    if os.path.exists(path):os.remove(path)
    u.SystemLibrary.execute_console_command(world,'HighResShot %s filename="%s"'%(os.environ.get('HC_SHOT_SIZE','1152x648'),path))   # HC_SHOT_SIZE=1920x1080 for README pictures
    for _ in range(600):
        yield
        if os.path.exists(path):break
    assert os.path.exists(path),'viewport screenshot missing: '+path
def viewport_done():
    tick=globals().pop('particle_tick',None)
    if tick:u.unregister_slate_post_tick_callback(tick)
    cam=globals().pop('_viewport_cam',None)
    if cam:
        u.get_editor_subsystem(u.LevelEditorSubsystem).eject_pilot_level_actor()
        actors.destroy_actor(cam)
def run_capture(sequence):
    """Runs a generator of captures frame by frame after this script; the mode counts as done when it has ended."""
    global capture_sequence,capture_handle
    def tick(dt):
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
    capture_sequence=sequence
    capture_handle=u.register_slate_post_tick_callback(tick)
    u.EditorPythonScripting.set_keep_python_script_alive(True)
def hub_script():
    """The functions of hub.py, and of arch.py that it builds with; neither does anything by itself."""
    os.environ['HC_ARCH']=''
    for f in ('arch.py','hub.py'):exec(compile((here/f).read_text(encoding='utf-8'),f,'exec'),globals())
def scenery(name,mat):
    mesh=u.load_asset(assets+'/'+name)
    assert mesh,name
    a=spawn(u.StaticMeshActor,name,(0,0,0))
    c=a.static_mesh_component
    c.set_static_mesh(mesh);c.set_material(0,mat)
    c.set_collision_profile_name('NoCollision')
    c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
def import_asset(name):
    task=u.AssetImportTask()
    fbx=name.startswith('SM_')
    task.filename=str(out/(name+('.fbx' if fbx else '.png')))
    task.destination_path=assets
    task.automated=True; task.save=True;task.replace_existing=True
    if fbx:
        opts=u.FbxImportUI()
        prop(opts,'automated_import_should_detect_type',False)
        opts.mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH
        opts.import_mesh=True;opts.import_materials=False;opts.import_textures=False
        data=opts.static_mesh_import_data
        prop(data,'convert_scene_unit',True);prop(data,'auto_generate_collision',False)
        prop(data,'generate_lightmap_u_vs',False)
        task.options=opts
    tools.import_asset_tasks([task])
    obj=u.load_asset(assets+'/'+name)
    assert obj,name
    if not fbx:
        prop(obj,'srgb',False)
        compression=u.TextureCompressionSettings.TC_MASKS
        if name=='T_LochRelief':
            enum=u.TextureCompressionSettings
            compression=next(getattr(enum,k) for k in ('TC_VECTOR_DISPLACEMENTMAP','TC_VECTOR_DISPLACEMENT_MAP','TC_VECTORDISPLACEMENTMAP','TC_EDITOR_ICON') if hasattr(enum,k))
            prop(obj,'never_stream',True)
        prop(obj,'compression_settings',compression)
        lib.save_loaded_asset(obj)
    else:log([name,str(obj.get_bounding_box())])
    return obj
# Soft blue ambient light for recessed cliffs. Emissive, from the albedo: it predates the
# Step 1 rig (sky light and Lumen) and goes area by area (Specs/STEP1_LIGHTING_RIG.md).
# The camera windows are gone: south (fog, cloud banks, veil and low mist painted on every
# surface seen from 01 to 03) and valleyLight (the valley mist and backdrop seen from 04 to
# 06); the height fog, its sky colour and the mist cards do that now. What is left is a flat
# emissive fill from the albedo. moor.py and rivergate.py reuse it.
# No emissive fill (realism Step 1): the sky light, Lumen GI and the height fog light the
# surfaces. BOUNCE used to add Albedo*(.41,.47,.53) as emission on every material, plus haze,
# cold air and light switched by where the camera stood (south, valleyLight, townLight,
# upperLight, lowerStreet, defile, nwFace, highWalk, lowView, ascent). In the game view it
# stacked on Lumen GI and was bounced again by it (1 to 2.4 EV over SecondPass). A material
# whose bounce_for() code is plain BOUNCE gets no emissive at all.
BOUNCE="return 0;"
SKIES=('CloudCanopy','ValleySky','VillageSky','HighClouds','CitadelSky')
def bounce_for(name):
    """The emissive of material(name): none, except the waterfall spray, which glows where it
    breaks and thins into the air by distance alone."""
    if name=='Spray':
        return '''float f=.48+.086*sin(P.y*.037+P.z*.002)+.048*sin(P.x*.068+P.z*.0007);
float m=smoothstep(65.,206.,length(P-Eye)*.01);
float impact=1.-smoothstep(131.,216.,P.z*.01+5.*f);
return Albedo*(.74+f*.93)+m*float3(.33,.37,.42)+impact*float3(.35,.48,.53);'''
    return BOUNCE
def material(name,code,tex=None,rough=.84):
    if name=='Fell':
        # Retired (realism Step 2): the landscape uses MI_HC_Landscape (landscape.py). The area modes
        # still ask for M_Fell; ground.hlsl now only serves M_Crags, the script rocks (until Step 3).
        log('M_Fell is retired, not built');return None
    path=assets+'/M_'+name
    mat=u.load_asset(path) if lib.does_asset_exist(path) else tools.create_asset('M_'+name,assets,u.Material,u.MaterialFactoryNew())
    M.delete_all_material_expressions(mat)
    prop(mat,'two_sided',True)
    def node(cls,x,y):return M.create_material_expression(mat,cls,x,y)
    def custom(code,args,kind,x):
        n=node(u.MaterialExpressionCustom,x,0)
        prop(n,'output_type',kind);prop(n,'code',code)
        inputs=[]
        for key,src,pin in args:
            i=u.CustomInput();prop(i,'input_name',key);inputs.append(i)
        prop(n,'inputs',inputs)
        for key,src,pin in args:assert M.connect_material_expressions(src,pin,n,key)
        return n
    wp=node(u.MaterialExpressionWorldPosition,-1260,0)
    inputs=[('P',wp,''),('N',node(u.MaterialExpressionVertexNormalWS,-780,300),'')]
    eye=node(u.MaterialExpressionCameraPositionWS,-1120,500)
    inputs.append(('Eye',eye,''))
    if name=='Village':
        inputs.append(('MapUV',node(u.MaterialExpressionTextureCoordinate,-750,950),''))
    if name.startswith(('Moor','RG')):
        inputs.append(('VC',node(u.MaterialExpressionVertexColor,-750,950),''))
    if tex:
        uv=custom('return (P.xy*.01008+1008.5)/2017.;',[inputs[0]],u.CustomMaterialOutputType.CMOT_FLOAT2,-980)
        s=node(u.MaterialExpressionTextureSample,-690,-320)
        prop(s,'texture',tex);prop(s,'sampler_type',u.MaterialSamplerType.SAMPLERTYPE_MASKS)
        prop(s,'sampler_source',u.SamplerSourceMode.SSM_CLAMP_WORLD_GROUP_SETTINGS)
        assert M.connect_material_expressions(uv,'',s,'')
        inputs.append(('PathMask',s,'R'))
    if name in SKIES:
        inputs.append(('Sight',node(u.MaterialExpressionCameraVectorWS,-960,800),''))
    if name=='Loch':
        relief=node(u.MaterialExpressionTextureObject,-690,-320)
        prop(relief,'texture',u.load_asset(assets+'/T_LochRelief'))
        prop(relief,'sampler_type',u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
        inputs.append(('Relief',relief,''))
    base=custom(code,inputs,u.CustomMaterialOutputType.CMOT_FLOAT3,-380)
    if name in SKIES:
        # The per-area sky domes are retired (realism Step 1: one sky, the rig's dome). Built
        # without their camera masks if an old mode still asks for one.
        prop(mat,'blend_mode',u.BlendMode.BLEND_OPAQUE)
        prop(mat,'shading_model',u.MaterialShadingModel.MSM_UNLIT)
        assert M.connect_material_property(base,'',u.MaterialProperty.MP_EMISSIVE_COLOR)
        M.recompile_material(mat);lib.save_loaded_asset(mat,False)
        return mat
    assert M.connect_material_property(base,'',u.MaterialProperty.MP_BASE_COLOR)
    bounce_code=bounce_for(name)
    if bounce_code!=BOUNCE:
        bounce=custom(bounce_code,[('Albedo',base,''),inputs[1],inputs[0],inputs[2]],u.CustomMaterialOutputType.CMOT_FLOAT3,-160)
        assert M.connect_material_property(bounce,'',u.MaterialProperty.MP_EMISSIVE_COLOR)
    if name=='Village':
        r=custom('''float2 q=P.xy*.01;
float f=.47+.24*sin(q.x*4.38+q.y*7.9)+.23*cos(q.x*13.65+q.y*15.63);
float basin=1.-smoothstep(4.8,7.31,length(q-float2(11.,-37.)));
return lerp(.69,.194+.22*f,basin*smoothstep(.91,.99,N.z));''',[inputs[0],inputs[1]],u.CustomMaterialOutputType.CMOT_FLOAT1,-260)
    else:
        r=node(u.MaterialExpressionConstant,-200,250);prop(r,'r',rough)
    M.connect_material_property(r,'',u.MaterialProperty.MP_ROUGHNESS)
    M.recompile_material(mat);lib.save_loaded_asset(mat,False)
    return mat
def terrain():
    if not lib.does_directory_exist(assets):lib.make_directory(assets)
    u.SystemLibrary.execute_console_command(world,'Interchange.FeatureFlags.Import.FBX 0')
    if not any(isinstance(a,u.Landscape) for a in actors.get_all_level_actors()):
        r=u.HCCheckpointLib.make_terrain(str(out/'HighCitadel.png'));log(r);assert r=='OK'
    elif mode in ('refresh','lake','valley'):
        r=u.HCCheckpointLib.apply_heights(str(out/'HighCitadel.r16'));log(r);assert r.startswith('OK')
    # Keep distant silhouettes visible from the shore.
    u.HCCheckpointLib.prepare_walk()
    tex=u.load_asset(assets+'/T_HighCitadel_Path') if mode=='detail' else import_asset('T_HighCitadel_Path')
    code=(here/'ground.hlsl').read_text(encoding='utf-8-sig')
    ground=u.load_asset(folder+'/Landscape/MI_HC_Landscape')   # built by landscape.py (realism Step 2)
    assert ground,'run.ps1 landscape builds the landscape material first'
    for a in ([] if mode=='detail' else actors.get_all_level_actors()):
        if isinstance(a,(u.Landscape,u.LandscapeStreamingProxy)):
            prop(a,'landscape_material',ground)
            if isinstance(a,u.LandscapeStreamingProxy):prop(a,'is_spatially_loaded',False)
            for c in a.get_components_by_class(u.LandscapeComponent):
                center=u.SystemLibrary.get_component_bounds(c)[0]
                if (-41000<center.x<12000 and 48500<center.y<105000) or (-19000<center.x<15000 and 0<center.y<45000):
                    c.modify()
                    if hasattr(c,'set_forced_lod'):c.set_forced_lod(0)
                    else:prop(c,'forced_lod',0)
    log('Landscape ready')
    assert levels.save_current_level()
    mats=surface_materials(code)
    for a in actors.get_all_level_actors():
        if a.get_actor_label() in ('HCW_CloudCanopy','HCW_ValleyCanopy'):actors.destroy_actor(a)
    # The moor and valley sky cards (CloudCanopy, ValleyCanopy) are retired: the Step 1 sky
    # dome (rig.py) is the one sky.
    for name,mat in zip(site['meshes'],mats):
        if name in REPLACED or step4_owns(name):continue
        if mode=='valley' and name in site['meshes'][:12] and name not in ('SM_LochAndRiver','SM_Basalt','SM_PineBelts'):continue
        if mode in ('lake','detail') and name in site['meshes'][12:]:continue
        if mode=='detail' and name in site['meshes'][:5]:continue
        old=[a for a in actors.get_all_level_actors() if a.get_actor_label()=='HCW_'+name]
        if old and not placed('HCW_'+name):continue   # hidden by a later step
        if old:actors.destroy_actors(old)
        reuse=mode=='lake' and name in ('SM_NorthernRanges','SM_LochAndRiver','SM_WeepingFalls','SM_Basalt','SM_PineBelts','SM_WestHorns')
        if not reuse or not lib.does_asset_exist(assets+'/'+name):import_asset(name)
        scenery(name,mat)
    if mode in ('refresh','lake'):
        old=[a for a in actors.get_all_level_actors() if a.get_actor_label().startswith('HCW_') and str(a.get_folder_path()) in ('HighCitadel/Light','HighCitadel/Start','HighCitadel/Walkthrough')]
        old += [a for a in actors.get_all_level_actors() if a.get_actor_label().startswith('HCW_Abbey')]
        if old:actors.destroy_actors(old)
        source=(here/'layout.py').read_text(encoding='utf-8-sig')
        exec(compile(source[source.index('cube=u.load_asset'):source.index("group='River Gate'")],'moor.py','exec'),globals())
        exec(compile((here/'cameras.py').read_text(encoding='utf-8-sig'),'cameras.py','exec'),globals())
def water_material():
    """The loch and the moor river (SM_LochAndRiver): lean water for the RTX 2070 (decided
    21 Dec 2026). Opaque, dark and smooth, with procedural ripple normals; the reflection of
    the dome and the ranges comes from Lumen (screen traces first). No translucency, no
    refraction, no Single Layer Water, no emissive. The camera only enters as a distance."""
    path=assets+'/M_LochWater'
    mat=u.load_asset(path) if lib.does_asset_exist(path) else tools.create_asset('M_LochWater',assets,u.Material,u.MaterialFactoryNew())
    M.delete_all_material_expressions(mat)
    prop(mat,'two_sided',False)
    prop(mat,'tangent_space_normal',False)
    def node(cls,x,y):return M.create_material_expression(mat,cls,x,y)
    def custom(code,args,kind,x,y):
        n=node(u.MaterialExpressionCustom,x,y)
        prop(n,'output_type',kind);prop(n,'code',code)
        ins=[]
        for key,src in args:
            i=u.CustomInput();prop(i,'input_name',key);ins.append(i)
        prop(n,'inputs',ins)
        for key,src in args:assert M.connect_material_expressions(src,'',n,key)
        return n
    wp=node(u.MaterialExpressionWorldPosition,-900,0)
    eye=node(u.MaterialExpressionCameraPositionWS,-900,150)
    tm=node(u.MaterialExpressionTime,-900,300)
    F3,F1=u.CustomMaterialOutputType.CMOT_FLOAT3,u.CustomMaterialOutputType.CMOT_FLOAT1
    # p.y < 435 (walkthrough y > -435) is the moving river below the moor: teal, rougher.
    base=custom('''float3 p=P*.01;
float river=1.-smoothstep(425.,445.,p.y);
float3 still=float3(.011,.015,.018);
float3 flow=float3(.02,.045,.052)*(1.+.12*sin(P.y*.1+sin(P.x*.04)));
return lerp(still,flow,river);''',[('P',wp)],F3,-450,-200)
    rough=custom('''float3 p=P*.01;
float river=1.-smoothstep(425.,445.,p.y);
float d=length(P-Eye)*.01;
return lerp(lerp(.03,.05,smoothstep(40.,400.,d)),.2,river);''',[('P',wp),('Eye',eye)],F1,-450,50)
    normal=custom('''float3 p=P*.01;
float river=1.-smoothstep(425.,445.,p.y);
float d=length(P-Eye)*.01;
float t=Time;
// Three light wind ripples (metres, rad/m, slope a*k), drifting with deep-water speed. Painting 01 is a
// near mirror, so the slopes stay small and fade out by distance before they alias. Halved in the
// tuning pass (21 Dec 2026) so the Lumen reflection of the stack and the peaks reads crisp.
float2 g=float2(0.,0.);
float2 d1=float2(.80,.60);float k1=1.7; g+=d1*.0045*cos(dot(d1,p.xy)*k1+t*sqrt(9.8*k1)*.5);
float2 d2=float2(-.50,.87);float k2=3.1; g+=d2*.004*cos(dot(d2,p.xy)*k2+t*sqrt(9.8*k2)*.5);
float2 d3=float2(.96,-.28);float k3=5.3; g+=d3*.003*cos(dot(d3,p.xy)*k3+t*sqrt(9.8*k3)*.5);
float s=lerp(1.,.08,smoothstep(10.,140.,d))*(1.+8.*river);   // the river keeps its old chop
return normalize(float3(-g*s,1.));''',[('P',wp),('Eye',eye),('Time',tm)],F3,-450,300)
    spec=node(u.MaterialExpressionConstant,-200,150);prop(spec,'r',.35)
    assert M.connect_material_property(base,'',u.MaterialProperty.MP_BASE_COLOR)
    assert M.connect_material_property(rough,'',u.MaterialProperty.MP_ROUGHNESS)
    assert M.connect_material_property(spec,'',u.MaterialProperty.MP_SPECULAR)
    assert M.connect_material_property(normal,'',u.MaterialProperty.MP_NORMAL)
    M.recompile_material(mat);lib.save_loaded_asset(mat,False)
    return mat
def surface_materials(code):
    """The materials of the bake meshes (site['meshes'] order), from ground.hlsl (code)."""
    rock=material('Crags','float PathMask=0.;\n'+code)
    # The far ranges use the cheap far version of the landscape material (landscape.py).
    far=u.load_asset(folder+'/Landscape/M_HC_FarGround') or rock
    water=water_material()
    falls=material('Spray',code[:code.index('float2 st=')]+(here/'spray.hlsl').read_text(encoding='utf-8-sig'))
    trees=material('Fir','''float3 pine=float3(.017,.039,.033);
float needle=.5+.24*sin(P.x*.47+P.y*.18)+.26*sin(P.z*.53+sin(P.y*.08));
float rim=.24+.76*abs(N.z);
float frost=pow(saturate(N.z*1.43),2.)*smoothstep(.48,.87,needle);
// Rime on the moor firs (south of y -416), by place rather than by camera.
pine+=smoothstep(41600.,50000.,P.y)*(float3(.108,.123,.128)*(.59+rim*needle)+.139*frost);
return lerp(pine,float3(.26,.32,.34),smoothstep(17500,34500,P.z)*saturate(N.z));''')
    stack=material('Dolomite','''float bed=P.z*.069+P.x*.036+sin(P.y*.016)*.62;
float vein=smoothstep(.966,.998,sin(bed*.34+.08*sin(P.y*.24)));
return float3(.091,.097,.103)*(.81+.57*abs(N.z)+.31*N.x+.11*sin(bed)+.10*sin(P.y*.38+bed*9.)+.53*vein);''')
    shingle=material('Shingle','''float3 n=normalize(N);
float patchy=.5+.22*sin(P.y*.41+sin(P.x*.23)*3.)+.18*cos(P.x*.73-P.y*.38+P.z*.61);
float fleck=frac(sin(dot(floor(P*.79),float3(12.51,7.13,21.62)))*812.31);
float3 rock=lerp(float3(.052,.061,.073),float3(.177,.177,.166),saturate(patchy*.78+fleck*.24));
return rock*(.24+.37*abs(n.z)+.82*pow(saturate(dot(n,float3(-.46,-.53,.71))),3.));''',rough=.52)
    timber=material('WeatheredTimber','''float snag=smoothstep(95.,102.,-P.x*.01)*smoothstep(679.,685.,P.y*.01)*(1.-smoothstep(710.,743.,P.y*.01));
float3 wood=lerp(float3(.15,.141,.128),float3(.465,.472,.487),snag);
float grain=.84+.43*abs(N.z)+.11*sin(P.x*.26+sin(P.y*.41)+P.z*.055);
return wood*grain;''')
    sedge=material('Sedge','''float heather=.5+.25*sin(P.x*.051+P.y*.048)+.25*sin(P.x*.007+sin(P.y*.036)*1.54);
float3 grass=lerp(float3(.105,.076,.055),float3(.284,.223,.136),heather);
float3 peat=lerp(float3(.062,.053,.039),float3(.203,.161,.084),heather);
grass=lerp(peat,grass,smoothstep(.22,.69,1.-abs(N.z)));
return grass*(.84+.40*abs(N.z));''')
    mats=[far,water,falls,rock,trees,stack,shingle,timber,trees,sedge,sedge,far]
    noise=code[:code.index('float2 st=')]
    river=material('GorgeWater',noise+(here/'gorge_river.hlsl').read_text(),rough=.34)
    stones=material('GorgeGravel',noise+'''float2 uv=p.xy+p.z*float2(.82,.35);
float f=.48+.32*field.sampleAt(uv*3.4)+.16*field.sampleAt(uv*13.)+.19*field.sampleAt(uv*.94);
float cover=smoothstep(.65,.97,N.z+.52*(f-.53))*smoothstep(98.,152.,P.z*.01+12.*f);
return lerp(float3(.074,.082,.092)*(.42+f+.22*abs(N.x)),float3(.58,.66,.71),cover);''')
    fir=material('SnowFir',noise+'''float2 uv=p.xy+p.z*float2(.28,.68);
float f=.46+.32*field.sampleAt(uv*2.56)+.24*field.sampleAt(uv*9.8)+.23*field.sampleAt(uv*.87);
float cap=smoothstep(.33,.83,N.z+.72*(f-.5))*(1.-.8*smoothstep(150.,330.,p.y));
return lerp(float3(.032,.053,.044)*(.31+f+.33*abs(N.x)),float3(.42,.49,.54)*(.51+.73*f),cap);''')
    mats.extend([river,rock,stones,fir,sedge,timber])
    assert len(mats)==len(site['meshes'])
    return mats
def rebuild_gate():
    for name,v in [('Block',.27),('Roof',.112),('Edge',.19)]:
        material(name,'return float3(%f,%f,%f);'%(v*.94,v*.98,v))
    if mode=='gate':
        if os.environ.get('HC_WALKTHROUGH_CLIFFS')=='1':
            u.SystemLibrary.execute_console_command(world,'Interchange.FeatureFlags.Import.FBX 0')
            mesh=import_asset('SM_RiverCliffs')
            cliffs,=[a for a in actors.get_all_level_actors() if a.get_actor_label()=='HCW_SM_RiverCliffs']
            cliffs.static_mesh_component.set_static_mesh(mesh)
            cliffs.static_mesh_component.set_material(0,u.load_asset(assets+'/M_Crags'))
    old=[a for a in actors.get_all_level_actors() if a.get_actor_label() in ('HCW_View_04','HCW_View_05','HCW_View_06','HCW_View_07')
        or (a.get_actor_label().startswith('HCW_') and str(a.get_folder_path())=='HighCitadel/River Gate')]
    if old:actors.destroy_actors(old)
    src=(here/'layout.py').read_text(encoding='utf-8-sig')
    exec(compile(src[src.index('cube=u.load_asset'):src.index("group='Moor'")],'helpers.py','exec'),globals())
    exec(compile((here/'rivergate.py').read_text(encoding='utf-8-sig'),'rivergate.py','exec'),globals())
    src=(here/'cameras.py').read_text(encoding='utf-8-sig')
    exec(compile(src[:src.index('spawn(u.PlayerStart')],'views.py','exec'),globals())
try:
    if not lib.does_asset_exist(level):
        assert mode in ('terrain','hub')
        assert levels.new_level(level,mode=='terrain')      # the hub is small: no World Partition
    else:
        assert levels.load_level(level)
        wp=u.WorldPartitionBlueprintLibrary
        if level!=hub_map:wp.load_actors([d.guid for d in wp.get_actor_descs()])
    world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    assert world.get_path_name().startswith(level+'.')
    if mode in ('terrain','refresh','lake','detail','valley'):terrain()
    elif mode=='gate':pass
    elif mode=='hub':
        hub_script();hub_build()
    else:
        f=here/(mode+'.py')
        exec(compile(f.read_text(encoding='utf-8-sig'),str(f),'exec'),globals())
        # These modes respawn or refit the SM_V_* actors of 07 to 18: town.py puts the
        # textured meshes, the dressing and the overcast back.
        if mode in ('layout','village','pass','passlight','outcrops','citadel','throne'):
            exec(compile((here/'town.py').read_text(encoding='utf-8-sig'),'town.py','exec'),globals())
        if STEP4 and mode in ('layout','village','pass','passlight','outcrops','citadel','throne','town'):
            os.environ['HC_ARCH']='place'
            exec(compile((here/'arch.py').read_text(encoding='utf-8'),'arch.py','exec'),globals())
    if mode in ('gate','valley'):rebuild_gate()
    if STEP4 and mode in ('gate','valley','moor','rivergate'):      # the same guard for the river gate and the moor
        os.environ['HC_ARCH']='place'
        exec(compile((here/'arch.py').read_text(encoding='utf-8'),'arch.py','exec'),globals())
    if mode not in ('check','shadows','probe'):
        if mode not in ('renderflags','hub'):exec(compile((here/'renderflags.py').read_text(encoding='utf-8'),'renderflags.py','exec'),globals())
        files,only=u.EditorLoadingAndSavingUtils,globals().get('SAVE_ONLY')
        if only is None:assert files.save_dirty_packages(True,True)
        else:      # a mode that changes a few actors names their packages: Unreal marks all 256 landscape tiles as changed at the smallest edit
            dirty=list(files.get_dirty_map_packages())+list(files.get_dirty_content_packages());keep=[p for p in dirty if p.get_name() in only]
            log(('Saving',len(keep),'of',len(dirty),'packages marked as changed',sorted(p.get_name()[-26:] for p in keep)))
            assert len(keep)==len(only) and files.save_packages(keep,True),'not all of the changed packages could be saved'
    if mode in ('refresh','lake','detail','valley','gate','village','pass','passlight','outcrops','chasmfog','citadel','throne','moor','rivergate','town','rig','strip','landscape','renderflags','arch') and not os.environ.get('HC_SKIP_CHECK'):
        exec(compile((here/'check.py').read_text(encoding='utf-8-sig'),'check.py','exec'),globals())
    if mode=='hub' and not os.environ.get('HC_SKIP_CHECK'):hub_check();run_capture(hub_capture())
    if 'capture_sequence' not in globals():
        (out/(mode+'.ok')).write_text(os.environ['HC_RUN_ID'])
        log('Done '+mode)
except Exception:
    log(traceback.format_exc())
    raise


