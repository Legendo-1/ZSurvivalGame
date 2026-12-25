"""Walkthrough 01 to 03: the loch shore, the shoreline ascent and the highland trail.
Mode moor rebuilds the sky and ground materials, imports the SM_MR_* meshes of
moor_meshes.py, builds their materials (the PolyHaven dark_rock set and the cloud texture
of throne_meshes.py), removes the old Abbey greyboxes and places the meshes in the folder
HighCitadel/Moor. layout.py runs it too, in place of the old arch greyboxes. With
HC_SKIP_CHECK set, mode moor renders the HC_PROBE shots instead of running check.py."""
MOOR_MESHES=('SM_MR_Ruins','SM_MR_Slabs','SM_MR_Wood','SM_MR_Reeds','SM_MR_Grass','SM_MR_Trees','SM_MR_Mist')
def apply_moor():
    group='Moor'
    home=assets+'/Moor'
    if not lib.does_directory_exist(home):lib.make_directory(home)
    old=[a for a in actors.get_all_level_actors()
         if str(a.get_folder_path()).startswith('HighCitadel/'+group) or a.get_actor_label().startswith('HCW_Abbey')]
    log(('Moor replaces',len(old),sorted({a.get_actor_label().rsplit('_',1)[0] for a in old})))
    if old:actors.destroy_actors(old)
    u.SystemLibrary.execute_console_command(world,'Interchange.FeatureFlags.Import.FBX 0')
    if mode in ('moor','strip'):
        # The moor sky card (CloudCanopy) is retired: the Step 1 sky dome is the one sky.
        code=(here/'ground.hlsl').read_text(encoding='utf-8-sig')
        material('Fell',code,u.load_asset(assets+'/T_HighCitadel_Path'))
        material('Crags','float PathMask=0.;\n'+code)
    # ---------------------------------------------------------------- textures
    def texture(path,name,kind):
        full=home+'/'+name
        task=u.AssetImportTask()
        task.filename=str(path);task.destination_path=home;task.destination_name=name
        task.automated=True;task.save=True;task.replace_existing=True
        tools.import_asset_tasks([task])
        t=u.load_asset(full)
        assert t,name
        if kind=='normal':
            prop(t,'compression_settings',u.TextureCompressionSettings.TC_NORMALMAP);prop(t,'srgb',False)
        elif kind=='mask':
            prop(t,'compression_settings',u.TextureCompressionSettings.TC_MASKS);prop(t,'srgb',False)
        else:
            prop(t,'compression_settings',u.TextureCompressionSettings.TC_DEFAULT);prop(t,'srgb',kind=='color')
        lib.save_loaded_asset(t)
        return t
    rock=here.parent/'Textures/PolyHaven/dark_rock'
    T={k:texture(rock/('dark_rock_%s_1k.jpg'%f),'T_MR_Rock_'+k,kind)
       for k,f,kind in (('diff','diff','color'),('nor','nor_dx','normal'),('arm','arm','mask'))}
    T['mist']=texture(out/'T_MR_Mist.png','T_MR_Mist','mask')
    # ---------------------------------------------------------------- materials
    COLOR=u.MaterialSamplerType.SAMPLERTYPE_COLOR;NORMAL=u.MaterialSamplerType.SAMPLERTYPE_NORMAL
    MASKS=u.MaterialSamplerType.SAMPLERTYPE_MASKS
    F1=u.CustomMaterialOutputType.CMOT_FLOAT1;F3=u.CustomMaterialOutputType.CMOT_FLOAT3
    MP=u.MaterialProperty
    def new_material(name):
        path=home+'/'+name
        mat=u.load_asset(path) if lib.does_asset_exist(path) else tools.create_asset(name,home,u.Material,u.MaterialFactoryNew())
        M.delete_all_material_expressions(mat)
        return mat
    def node(mat,cls,x,y,**kw):
        n=M.create_material_expression(mat,cls,x,y)
        for k,v in kw.items():prop(n,k,v)
        return n
    def link(a,ap,b,bp):assert M.connect_material_expressions(a,ap,b,bp),(ap,bp)
    def out_to(n,pin,p):assert M.connect_material_property(n,pin,p),(pin,p)
    def custom(mat,code,ins,kind,x,y):
        n=node(mat,u.MaterialExpressionCustom,x,y)
        prop(n,'output_type',kind);prop(n,'code',code)
        inputs=[]
        for key,_,_ in ins:
            i=u.CustomInput();prop(i,'input_name',key);inputs.append(i)
        prop(n,'inputs',inputs)
        for key,src,pin in ins:link(src,pin,n,key)
        return n
    def scalar(mat,name,v,x,y):return node(mat,u.MaterialExpressionScalarParameter,x,y,parameter_name=name,default_value=float(v))
    def vector(mat,name,v,x,y):return node(mat,u.MaterialExpressionVectorParameter,x,y,parameter_name=name,default_value=u.LinearColor(*v,1.))
    def finish(mat):
        M.recompile_material(mat);lib.save_loaded_asset(mat,False)
        return mat
    # Weathered stone: the rock texture in metres, moss (R), wet (G) and grime (B) from the
    # vertex colour, and the map's emissive ambient so it sits with the moor in the captures.
    stone=new_material('M_MR_Stone')
    tc=node(stone,u.MaterialExpressionTextureCoordinate,-1600,0)
    dv=node(stone,u.MaterialExpressionDivide,-1350,0);link(tc,'',dv,'A');link(scalar(stone,'Tile',2.,-1600,120),'',dv,'B')
    def tparam(name,tex,stype,y):
        n=node(stone,u.MaterialExpressionTextureSampleParameter2D,-1100,y,parameter_name=name,texture=tex,sampler_type=stype)
        link(dv,'',n,'UVs');return n
    base=tparam('Base',T['diff'],COLOR,-500);nrm=tparam('Normal',T['nor'],NORMAL,-150);arm=tparam('ARM',T['arm'],MASKS,200)
    vc=node(stone,u.MaterialExpressionVertexColor,-1100,600)
    tint=vector(stone,'Tint',(1,1,1),-800,-800);bright=scalar(stone,'Bright',1.,-800,-700);desat=scalar(stone,'Desat',0.,-800,-600)
    moss=scalar(stone,'Moss',1.,-800,-500);grime=scalar(stone,'Grime',1.,-800,-400);rough=scalar(stone,'Rough',1.,-800,300)
    nk=scalar(stone,'NormalStrength',1.,-800,0)
    alb=custom(stone,'''float3 c=lerp(B,dot(B,float3(.3,.59,.11)),Ds)*T.rgb*Br;
float m=saturate((VC.r*Mo-.3)*2.3);
float3 mc=lerp(float3(.052,.062,.024),float3(.13,.14,.05),saturate(B.g*Br*1.8+.2*VC.b));
c=lerp(c,mc,m);
c*=lerp(1.,.6,saturate(VC.b-.4)*G);
c*=lerp(1.,.78,saturate(VC.g-.45));
return c;''',[('B',base,'RGB'),('T',tint,''),('Br',bright,''),('Ds',desat,''),('VC',vc,''),('Mo',moss,''),('G',grime,'')],F3,-450,-450)
    rg=custom(stone,'float r=saturate(A*R);return lerp(r,.55,saturate((VC.r*Mo-.3)*2.3));',[('A',arm,'G'),('R',rough,''),('VC',vc,''),('Mo',moss,'')],F1,-450,250)
    nn=custom(stone,'return normalize(float3(N.xy*K,N.z));',[('N',nrm,'RGB'),('K',nk,'')],F3,-450,0)
    # No emissive fill (realism Step 1): sky light and Lumen GI light the stone.
    out_to(alb,'',MP.MP_BASE_COLOR);out_to(rg,'',MP.MP_ROUGHNESS);out_to(nn,'',MP.MP_NORMAL)
    out_to(arm,'R',MP.MP_AMBIENT_OCCLUSION)
    finish(stone)
    # Mist and low cloud: translucent and unlit, faded where a card turns edge-on, near the
    # camera and where it meets the ground. No camera window (realism Step 1): the cards were
    # set for 01 to 03 and used to fade out 90 to 220 m from their review camera.
    mist=new_material('M_MR_Mist')
    prop(mist,'blend_mode',u.BlendMode.BLEND_TRANSLUCENT);prop(mist,'shading_model',u.MaterialShadingModel.MSM_UNLIT)
    prop(mist,'two_sided',True);prop(mist,'use_translucency_vertex_fog',False)
    muv=node(mist,u.MaterialExpressionTextureCoordinate,-1500,0)
    mpan=node(mist,u.MaterialExpressionPanner,-1250,0,speed_x=.003,speed_y=.0008);link(muv,'',mpan,'Coordinate')
    mt=node(mist,u.MaterialExpressionTextureSampleParameter2D,-1000,0,parameter_name='Mist',texture=T['mist'],sampler_type=MASKS)
    link(mpan,'',mt,'UVs')
    mvc=node(mist,u.MaterialExpressionVertexColor,-1000,300);mpd=node(mist,u.MaterialExpressionPixelDepth,-1000,450)
    mview=node(mist,u.MaterialExpressionCameraVectorWS,-1000,600)
    mn=node(mist,u.MaterialExpressionVertexNormalWS,-1000,800)
    mcol=vector(mist,'Color',(.58,.61,.66),-700,-300);mbr=scalar(mist,'Bright',6.,-700,-200);mden=scalar(mist,'Density',1.,-700,-100)
    mop=custom(mist,'''float edge=saturate(abs(dot(normalize(V),normalize(N)))*2.6-.3);
float a=T.r*VC.r*K;
return edge*a*saturate((D-250.)/900.);''',
        [('T',mt,'RGB'),('VC',mvc,''),('K',mden,''),('D',mpd,''),('V',mview,''),('N',mn,'')],F1,-350,200)
    mfade=node(mist,u.MaterialExpressionDepthFade,-120,200,fade_distance_default=350.)
    link(mop,'',mfade,'Opacity')
    mem=custom(mist,'return C.rgb*B*VC.g*lerp(.9,1.06,T.r);',[('C',mcol,''),('B',mbr,''),('VC',mvc,''),('T',mt,'RGB')],F3,-350,-200)
    out_to(mem,'',MP.MP_EMISSIVE_COLOR);out_to(mfade,'',MP.MP_OPACITY)
    finish(mist)
    def instance(name,parent,s={},v={}):
        path=home+'/MI_MR_'+name
        mi=u.load_asset(path) if lib.does_asset_exist(path) else tools.create_asset('MI_MR_'+name,home,u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew())
        M.set_material_instance_parent(mi,parent)
        M.clear_all_material_instance_parameters(mi)
        for k,x in s.items():M.set_material_instance_scalar_parameter_value(mi,k,float(x))
        for k,x in v.items():M.set_material_instance_vector_parameter_value(mi,k,u.LinearColor(*x,1.))
        M.update_material_instance(mi)
        lib.save_loaded_asset(mi,False)
        return mi
    MI={
     'Ruin':instance('Ruin',stone,dict(Tile=1.7,Bright=10.,Desat=.8,Moss=.85,Grime=1.,Rough=1.,NormalStrength=1.2),dict(Tint=(1.,1.,1.03))),
     'Slab':instance('Slab',stone,dict(Tile=2.6,Bright=10.,Desat=.75,Moss=.38,Grime=.8,Rough=.95,NormalStrength=1.4),dict(Tint=(.95,.98,1.03))),
     'Mist':instance('Mist',mist,dict(Bright=4.8,Density=1.),dict(Color=(.58,.61,.66))),
     'Wood':material('MoorWood','''float3 p=P*.01;
float along=p.x*.83+p.y*.57;
float grain=.5+.32*sin(along*31.+sin(p.z*11.+along*2.)*2.4)+.18*sin(p.z*97.+along*53.);
float crack=smoothstep(.93,.995,sin(along*17.+p.z*43.+sin(p.x*5.+p.y*7.)*3.));
float3 c=lerp(float3(.1,.096,.088),float3(.215,.207,.192),grain);
c*=1.-.6*crack;
c*=1.-.45*saturate(1.-(p.z-60.)*1.6);
return c;'''),
     'Reed':material('MoorReed','''float head=step(.9,VC.r)*step(VC.g,.3);
float3 stalk=lerp(float3(.13,.115,.055),float3(.31,.255,.12),saturate(VC.g));
stalk*=lerp(.85,1.12,VC.r);
return lerp(stalk,float3(.085,.05,.028),head);'''),
     'Grass':material('MoorGrass','''float3 root=float3(.06,.05,.03);
float3 straw=lerp(float3(.3,.235,.11),float3(.41,.33,.16),VC.b);
float3 olive=float3(.17,.16,.07);
float3 tip=lerp(olive,straw,saturate(VC.g*1.4));
return lerp(root,tip,smoothstep(0.,.6,VC.r));'''),
     'Heather':material('MoorHeather','''float n=.5+.5*sin(P.x*.13+P.y*.11)*sin(P.y*.07-P.z*.05);
float3 bloom=lerp(float3(.17,.085,.12),float3(.27,.13,.185),n);
bloom=lerp(bloom,float3(.085,.062,.045),step(.74,VC.b)*.85);
return lerp(float3(.045,.032,.025),bloom,smoothstep(.1,.75,VC.r));'''),
     'Bark':material('MoorBark','''float n=.5+.5*sin(P.z*.9+sin(P.x*.3)*2.);
return lerp(float3(.09,.075,.065),float3(.29,.15,.08),smoothstep(8800.,9700.,P.z)*(.8+.3*n));'''),
     'Crown':material('MoorCrown','''float n=.5+.5*sin(P.x*.21+P.y*.17)*sin(P.z*.23);
return float3(.026,.044,.032)*(.75+.5*n)+.045*saturate(N.z)*float3(.5,.55,.55);'''),
     'Fir':material('MoorFir','''float n=.5+.5*sin(P.x*.05+P.y*.043)*sin(P.y*.031-P.x*.027);
float3 c=float3(.017,.021,.013)*(.7+.6*n);
return lerp(c,float3(.3,.33,.36),VC.r*saturate(N.z*1.6-.4)*.55);'''),
    }
    assert all(MI.values()),[k for k,v in MI.items() if not v]
    log(('Moor materials',len(MI)))
    # ---------------------------------------------------------------- meshes
    sme=u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
    solid=('SM_MR_Ruins','SM_MR_Slabs')
    def import_mesh(name):
        # Keeps the vertex colours (moss, wetness, grime, mist density). Start fresh so a
        # reimport does not inherit the previous import settings.
        path=assets+'/'+name
        if lib.does_asset_exist(path):
            u.SystemLibrary.collect_garbage()
            assert lib.delete_asset(path),'could not delete '+path
        task=u.AssetImportTask()
        task.filename=str(out/(name+'.fbx'));task.destination_path=assets
        task.automated=True;task.save=True;task.replace_existing=True
        opts=u.FbxImportUI()
        prop(opts,'automated_import_should_detect_type',False)
        opts.mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH
        opts.import_mesh=True;opts.import_materials=False;opts.import_textures=False
        data=opts.static_mesh_import_data
        prop(data,'convert_scene_unit',True);prop(data,'auto_generate_collision',False)
        prop(data,'generate_lightmap_u_vs',False)
        prop(data,'vertex_color_import_option',u.VertexColorImportOption.REPLACE)
        task.options=opts
        tools.import_asset_tasks([task])
        mesh=u.load_asset(path)
        assert mesh,name
        return mesh
    for name in MOOR_MESHES:
        if name in REPLACED or step4_owns(name[3:]):continue   # arch.py places the Step 4 ruins
        mesh=import_mesh(name)
        bs=sme.get_lod_build_settings(mesh,0)
        for k,v in (('use_full_precision_u_vs',True),('recompute_normals',False),('compute_weighted_normals',False),
                    ('recompute_tangents',True),('use_mikk_t_space',True),('remove_degenerates',True),('generate_lightmap_u_vs',False)):
            prop(bs,k,v)
        sme.set_lod_build_settings(mesh,0,bs)
        ns=mesh.get_editor_property('nanite_settings')
        prop(ns,'enabled',False)
        sme.set_nanite_settings(mesh,ns,apply_changes=True)
        missing=[]
        for i,sm in enumerate(mesh.get_editor_property('static_materials')):
            slot=str(sm.get_editor_property('material_slot_name')).split('.')[0]
            key=next((k for k in MI if slot==k or slot.startswith(k+'_')),None)
            if key is None:missing.append(slot);continue
            mesh.set_material(i,MI[key])
        assert not missing,(name,missing)
        b=mesh.get_editor_property('body_setup')
        if name in solid:
            b.modify();prop(b,'collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        mesh.modify();lib.save_loaded_asset(mesh,False)
        a=spawn(u.StaticMeshActor,name[3:],(0,0,0),group=group)
        c=a.static_mesh_component
        c.set_static_mesh(mesh)
        if name in solid:c.set_collision_profile_name('BlockAll')
        else:
            c.set_collision_profile_name('NoCollision');c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
        if name=='SM_MR_Mist':prop(c,'cast_shadow',False)
    log(('Moor placed',MOOR_MESHES))
apply_moor()
if mode=='moor' and os.environ.get('HC_SKIP_CHECK'):
    exec(compile((here/'probe.py').read_text(encoding='utf-8-sig'),'probe.py','exec'),globals())
