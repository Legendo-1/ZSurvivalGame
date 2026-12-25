"""Walkthrough 04 to 06: the highland road into the river valley, the gorge road and the
outer gate. Mode rivergate rebuilds the ground materials,
imports the SM_RG_* meshes of gate_meshes.py, builds their materials (the PolyHaven sets
throne.py imported, the needle texture of throne_meshes.py, the mist texture of
moor_meshes.py), replaces the old gate greyboxes in HighCitadel/River Gate and puts the new
cliffs, firs, stones and fence on the bake actors HCW_SM_RiverCliffs, HCW_SM_GorgeFir,
HCW_SM_GorgeStones and HCW_SM_ValleyTimber. layout.py runs it too, in place of gate.py, and
so do modes gate and valley. With HC_SKIP_CHECK set, mode rivergate renders the HC_PROBE
shots instead of running check.py."""
RG_PLACED=('SM_RG_Gate','SM_RG_Iron','SM_RG_Glow','SM_RG_Plants','SM_RG_Mist')
RG_SWAPS={'SM_RG_Cliffs':'SM_RiverCliffs','SM_RG_Firs':'SM_GorgeFir','SM_RG_Stones':'SM_GorgeStones','SM_RG_Timber':'SM_ValleyTimber'}
def apply_rivergate():
    group='River Gate'
    home=assets+'/RiverGate'
    if not lib.does_directory_exist(home):lib.make_directory(home)
    keep=('HCW_PassageLight-1','HCW_PassageLight1')
    old=[a for a in actors.get_all_level_actors()
         if str(a.get_folder_path())=='HighCitadel/'+group and a.get_actor_label() not in keep]
    log(('River gate replaces',len(old),sorted({a.get_actor_label().rsplit('_',1)[0] for a in old})))
    if old:actors.destroy_actors(old)
    u.SystemLibrary.execute_console_command(world,'Interchange.FeatureFlags.Import.FBX 0')
    if mode in ('rivergate','strip'):
        code=(here/'ground.hlsl').read_text(encoding='utf-8-sig')
        material('Fell',code,u.load_asset(assets+'/T_HighCitadel_Path'))
        material('Crags','float PathMask=0.;\n'+code)
        # ValleyCanopy (the valley sky dome) is retired: the rig's dome is the one sky.
    # ---------------------------------------------------------------- textures
    haven=here.parent/'Textures/PolyHaven'
    def texture(path,folder,name,kind):
        full=folder+'/'+name
        if not lib.does_asset_exist(full):
            task=u.AssetImportTask()
            task.filename=str(path);task.destination_path=folder;task.destination_name=name
            task.automated=True;task.save=True;task.replace_existing=True
            tools.import_asset_tasks([task])
            t=u.load_asset(full)
            assert t,name
            if kind=='normal':
                prop(t,'compression_settings',u.TextureCompressionSettings.TC_NORMALMAP);prop(t,'srgb',False)
            elif kind=='mask':
                prop(t,'compression_settings',u.TextureCompressionSettings.TC_MASKS);prop(t,'srgb',False)
            else:
                prop(t,'compression_settings',u.TextureCompressionSettings.TC_DEFAULT);prop(t,'srgb',True)
            lib.save_loaded_asset(t)
        t=u.load_asset(full)
        assert t,name
        return t
    T={}
    for folder in sorted(p for p in haven.iterdir() if p.is_dir()):
        for f in folder.glob('*.jpg'):
            kind='normal' if '_nor_' in f.stem else 'mask' if '_arm_' in f.stem else 'color'
            key=folder.name+'_'+('nor' if kind=='normal' else 'arm' if kind=='mask' else 'diff')
            T[key]=texture(f,assets+'/Throne','T_PH_'+key,kind)
    T['Needle']=texture(out/'T_TH_Needle.png',assets+'/Throne','T_TH_Needle','color')
    T['Mist']=texture(out/'T_MR_Mist.png',assets+'/Moor','T_MR_Mist','mask')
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
    def tiled(mat,x,y,div=None):
        tc=node(mat,u.MaterialExpressionTextureCoordinate,x-300,y)
        d=node(mat,u.MaterialExpressionDivide,x,y);link(tc,'',d,'A')
        link(div if div is not None else scalar(mat,'Tile',2.,x-300,y+120),'',d,'B')
        return d
    def tparam(mat,name,tex,stype,uvs,x,y):
        n=node(mat,u.MaterialExpressionTextureSampleParameter2D,x,y,parameter_name=name,texture=tex,sampler_type=stype)
        link(uvs,'',n,'UVs');return n
    def finish(mat):
        M.recompile_material(mat);lib.save_loaded_asset(mat,False)
        return mat
    # No emissive fill (realism Step 1): these materials used the map's emissive ambient
    # (editor.BOUNCE) times Amb (1.4 to 3.6 on faces the sun misses) plus a valley haze painted
    # from the review cameras. The sky light and Lumen GI light them now; the instances still
    # carry Amb and Haze, which no longer do anything.
    # Opaque surface: a PolyHaven set in metres, tint, vertex snow (R), wetness (G), moss (B).
    surf=new_material('M_RG_Surface')
    uv=tiled(surf,-1300,0)
    base=tparam(surf,'Base',T['stone_brick_wall_001_diff'],COLOR,uv,-1000,-500)
    nrm=tparam(surf,'Normal',T['stone_brick_wall_001_nor'],NORMAL,uv,-1000,-150)
    arm=tparam(surf,'ARM',T['stone_brick_wall_001_arm'],MASKS,uv,-1000,200)
    suv=tiled(surf,-1300,700,node(surf,u.MaterialExpressionConstant,-1600,820,r=1.8))
    sb=node(surf,u.MaterialExpressionTextureSample,-1000,600,texture=T['snow_02_diff'],sampler_type=COLOR);link(suv,'',sb,'UVs')
    sn=node(surf,u.MaterialExpressionTextureSample,-1000,900,texture=T['snow_02_nor'],sampler_type=NORMAL);link(suv,'',sn,'UVs')
    vc=node(surf,u.MaterialExpressionVertexColor,-1000,1200)
    tint=vector(surf,'Tint',(1,1,1),-700,-700);bright=scalar(surf,'Bright',1.,-700,-560)
    snow=scalar(surf,'Snow',1.,-700,1300);moss=scalar(surf,'Moss',1.,-700,1400);wet=scalar(surf,'Wet',1.,-700,1500)
    rough=scalar(surf,'Rough',1.,-700,300);metal=scalar(surf,'Metal',0.,-700,420);nk=scalar(surf,'NormalStrength',1.,-700,-60)
    desat=scalar(surf,'Desat',0.,-700,-940);mossc=vector(surf,'MossColor',(.07,.085,.035),-700,-1060)
    S='float s=saturate((VR*Sa-.12)*1.7);'
    col=custom(surf,S+'''float3 c=lerp(B,dot(B,float3(.3,.59,.11)),Ds)*T.rgb*Br;
float m=saturate((VB*Mo-.25)*1.8);
c=lerp(c,MC.rgb*(.6+1.2*saturate(dot(B,float3(.33,.33,.33))*2.)),m);
c*=lerp(1.,.62,saturate(VG*W));
return lerp(c,SB*float3(.9,.93,.98),s);''',
        [('B',base,'RGB'),('T',tint,''),('Br',bright,''),('VR',vc,'R'),('VG',vc,'G'),('VB',vc,'B'),('SB',sb,'RGB'),('Sa',snow,''),('Mo',moss,''),('W',wet,''),('Ds',desat,''),('MC',mossc,'')],F3,-350,-400)
    rg=custom(surf,S+'float r=saturate(A*R);r=lerp(r,.22,saturate(VG*W)*.8);return lerp(r,.62,s);',
        [('A',arm,'G'),('R',rough,''),('VR',vc,'R'),('VG',vc,'G'),('Sa',snow,''),('W',wet,'')],F1,-350,250)
    nn=custom(surf,S+'float3 n=float3(N.xy*K,N.z);return normalize(lerp(n,SN,s));',
        [('N',nrm,'RGB'),('SN',sn,'RGB'),('K',nk,''),('VR',vc,'R'),('Sa',snow,'')],F3,-350,0)
    mt=custom(surf,S+'return saturate(Mt*A*(1.-s));',[('A',arm,'B'),('Mt',metal,''),('VR',vc,'R'),('Sa',snow,'')],F1,-350,450)
    out_to(col,'',MP.MP_BASE_COLOR);out_to(rg,'',MP.MP_ROUGHNESS);out_to(nn,'',MP.MP_NORMAL)
    out_to(mt,'',MP.MP_METALLIC);out_to(arm,'R',MP.MP_AMBIENT_OCCLUSION)
    finish(surf)
    # Needle cards: masked and two-sided, snow on the upward sides of the outer branches.
    leaf=new_material('M_RG_Leaf')
    prop(leaf,'blend_mode',u.BlendMode.BLEND_MASKED);prop(leaf,'two_sided',True);prop(leaf,'opacity_mask_clip_value',.42)
    lb=tparam(leaf,'Base',T['Needle'],COLOR,tiled(leaf,-1300,0),-1000,-200)
    lvc=node(leaf,u.MaterialExpressionVertexColor,-1000,300)
    lnw=node(leaf,u.MaterialExpressionVertexNormalWS,-1000,500);lsg=node(leaf,u.MaterialExpressionTwoSidedSign,-1000,600)
    lt=vector(leaf,'Tint',(1,1,1),-700,-400);lbr=scalar(leaf,'Bright',1.,-700,-300);ls=scalar(leaf,'Snow',1.,-700,700)
    # Seen from below (most firs stand above the road) the snow still shows along the branches.
    lc=custom(leaf,'''float side=saturate(N.z*Sg*1.5+.5);
float s=saturate((VR*Sa-.2)*2.)*(.6+.4*side)*smoothstep(.1,.4,B.g*2.+.1);
return lerp(B*T.rgb*Br,lerp(float3(.4,.44,.5),float3(.72,.76,.82),side),s);''',
        [('B',lb,'RGB'),('T',lt,''),('Br',lbr,''),('VR',lvc,'R'),('Sa',ls,''),('N',lnw,''),('Sg',lsg,'')],F3,-350,0)
    out_to(lc,'',MP.MP_BASE_COLOR);out_to(lb,'A',MP.MP_OPACITY_MASK)
    out_to(scalar(leaf,'Rough',.8,-350,300),'',MP.MP_ROUGHNESS)
    finish(leaf)
    # Lit windows and lantern glass: warm, brighter low in each pane, a little flicker.
    glow=new_material('M_RG_Glow')
    gc=vector(glow,'Color',(1.,.55,.2),-700,-200);gi=scalar(glow,'Intensity',4.,-700,-100)
    gp=node(glow,u.MaterialExpressionWorldPosition,-700,100)
    ge=custom(glow,'''float n=.85+.15*sin(P.x*.031+P.y*.027)*sin(P.z*.019+P.x*.011);
return C.rgb*I*n;''',[('C',gc,''),('I',gi,''),('P',gp,'')],F3,-350,0)
    out_to(ge,'',MP.MP_EMISSIVE_COLOR)
    out_to(node(glow,u.MaterialExpressionConstant3Vector,-350,200,constant=u.LinearColor(.03,.02,.01,1)),'',MP.MP_BASE_COLOR)
    out_to(node(glow,u.MaterialExpressionConstant,-350,300,r=.3),'',MP.MP_ROUGHNESS)
    finish(glow)
    # Mist: translucent and unlit, faded edge-on, near the camera and where it meets the ground.
    # No camera window (realism Step 1): each card used to show only near the view it was set
    # for (vertex B: 04, 05, 06).
    mist=new_material('M_RG_Mist')
    prop(mist,'blend_mode',u.BlendMode.BLEND_TRANSLUCENT);prop(mist,'shading_model',u.MaterialShadingModel.MSM_UNLIT)
    prop(mist,'two_sided',True);prop(mist,'use_translucency_vertex_fog',False)
    muv=node(mist,u.MaterialExpressionTextureCoordinate,-1500,0)
    mpan=node(mist,u.MaterialExpressionPanner,-1250,0,speed_x=.003,speed_y=.0008);link(muv,'',mpan,'Coordinate')
    mt_=node(mist,u.MaterialExpressionTextureSampleParameter2D,-1000,0,parameter_name='Mist',texture=T['Mist'],sampler_type=MASKS)
    link(mpan,'',mt_,'UVs')
    mvc=node(mist,u.MaterialExpressionVertexColor,-1000,300);mpd=node(mist,u.MaterialExpressionPixelDepth,-1000,450)
    mview=node(mist,u.MaterialExpressionCameraVectorWS,-1000,600)
    mn=node(mist,u.MaterialExpressionVertexNormalWS,-1000,800)
    mcol=vector(mist,'Color',(.58,.61,.66),-700,-300);mbr=scalar(mist,'Bright',4.,-700,-200);mden=scalar(mist,'Density',1.,-700,-100)
    mop=custom(mist,'''float edge=saturate(abs(dot(normalize(V),normalize(N)))*2.6-.3);
return edge*T.r*VC.r*K*saturate((D-300.)/1200.);''',
        [('T',mt_,'RGB'),('VC',mvc,''),('K',mden,''),('D',mpd,''),('V',mview,''),('N',mn,'')],F1,-350,200)
    mfade=node(mist,u.MaterialExpressionDepthFade,-120,200,fade_distance_default=500.)
    link(mop,'',mfade,'Opacity')
    mem=custom(mist,'return C.rgb*B*VC.g*lerp(.9,1.06,T.r);',[('C',mcol,''),('B',mbr,''),('VC',mvc,''),('T',mt_,'RGB')],F3,-350,-200)
    out_to(mem,'',MP.MP_EMISSIVE_COLOR);out_to(mfade,'',MP.MP_OPACITY)
    finish(mist)
    def instance(name,parent,s={},v={},t={}):
        path=home+'/MI_RG_'+name
        mi=u.load_asset(path) if lib.does_asset_exist(path) else tools.create_asset('MI_RG_'+name,home,u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew())
        M.set_material_instance_parent(mi,parent)
        M.clear_all_material_instance_parameters(mi)
        for k,x in s.items():M.set_material_instance_scalar_parameter_value(mi,k,float(x))
        for k,x in v.items():M.set_material_instance_vector_parameter_value(mi,k,u.LinearColor(*x,1.))
        for k,x in t.items():M.set_material_instance_texture_parameter_value(mi,k,x)
        M.update_material_instance(mi)
        lib.save_loaded_asset(mi,False)
        return mi
    def pbr(name,tex,tile,tint=(1,1,1),bright=1.,rough=1.,metal=0.,snow=1.,moss=1.,wet=1.,normal=1.,desat=0.,amb=1.,haze=1.):
        return instance(name,surf,dict(Tile=tile,Bright=bright,Rough=rough,Metal=metal,Snow=snow,Moss=moss,Wet=wet,NormalStrength=normal,Desat=desat,Amb=amb,Haze=haze),
            dict(Tint=tint),dict(Base=T[tex+'_diff'],Normal=T[tex+'_nor'],ARM=T[tex+'_arm']))
    MI={
     'Wall':pbr('Wall','stone_brick_wall_001',2.6,(.5,.54,.6),desat=.85,normal=1.2,amb=1.4,haze=.5),
     'Ashlar':pbr('Ashlar','stone_brick_wall_001',1.8,(.56,.6,.66),desat=.85,amb=.9,haze=.5),
     'Dressed':pbr('Dressed','granite_tile',1.6,(.55,.58,.63),desat=.5,normal=.8,amb=1.4,haze=.5),
     'Slate':pbr('Slate','patterned_slate_tiles',1.4,(.24,.27,.32),rough=.9,amb=.9,haze=.5),
     'Shingle':pbr('Shingle','patterned_slate_tiles',.8,(.46,.36,.28),desat=.3,amb=.9,haze=.4),
     'Planks':pbr('Planks','old_planks_02',1.3,(.36,.31,.26),amb=.9,haze=.4),
     'Timber':pbr('Timber','medieval_wood',2.0,(.24,.2,.17),amb=.9,haze=.4),
     'Wood':pbr('Wood','wood_table_worn',1.1,(.78,.76,.72),desat=.8,amb=.95),
     'Iron':pbr('Iron','rusty_metal_02',1.,(.08,.075,.07),rough=.8,metal=.6,normal=.6,amb=.8,haze=.4),
     'Floor':pbr('Floor','rock_tile_floor',2.6,(.27,.28,.3),desat=.3,amb=.9,haze=.5),
     'Rock':pbr('Rock','dark_rock',7.,(.92,.98,1.08),desat=.6,normal=1.3,moss=.6,amb=1.8),
     'Boulder':instance('Boulder',surf,dict(Tile=1.8,Bright=1.,Rough=1.,Metal=0.,Snow=1.,Moss=.7,Wet=.5,NormalStrength=1.2,Desat=.75,Amb=3.6,Haze=1.),
         dict(Tint=(2.1,2.2,2.35),MossColor=(.19,.2,.12)),dict(Base=T['dark_rock_diff'],Normal=T['dark_rock_nor'],ARM=T['dark_rock_arm'])),
     'Needle':instance('Needle',leaf,dict(Tile=1.,Bright=1.5,Snow=1.),dict(Tint=(.5,.66,.56)),dict(Base=T['Needle'])),
     'Glow':instance('Glow',glow,dict(Intensity=4.),dict(Color=(1.,.55,.2))),
     'Mist':instance('Mist',mist,dict(Bright=4.,Density=1.),dict(Color=(.58,.61,.66)),dict(Mist=T['Mist'])),
     'Fir':material('RGFir','''float n=.5+.5*sin(P.x*.05+P.y*.043)*sin(P.y*.031-P.x*.027);
float tuft=.5+.5*sin(P.x*.83+P.z*1.31)*sin(P.y*1.07-P.z*.71);
float3 c=float3(.016,.027,.02)*(.6+.5*n+.45*tuft);
float s=saturate((VC.r-.14)*1.7)*smoothstep(.2,.6,tuft+.35);
return lerp(c,float3(.6,.64,.7)*(.88+.14*tuft),s);'''),
     'Bark':material('RGBark','''float n=.5+.5*sin(P.z*.9+sin(P.x*.3)*2.);
return float3(.055,.047,.042)*(.75+.5*n);'''),
     'Twig':material('RGTwig','''float n=.5+.5*sin(P.z*1.7+P.x*.9);
return lerp(float3(.05,.04,.035),float3(.12,.08,.06),n);'''),
     'Grass':u.load_asset(assets+'/M_MoorGrass'),
     'Heather':material('RGHeather','''float n=.5+.5*sin(P.x*.13+P.y*.11)*sin(P.y*.07-P.z*.05);
float3 bloom=lerp(float3(.12,.035,.04),float3(.21,.07,.07),n);
bloom=lerp(bloom,float3(.075,.055,.04),step(.7,VC.b)*.85);
return lerp(float3(.04,.03,.022),bloom,smoothstep(.1,.75,VC.r));'''),
    }
    assert all(MI.values()),[k for k,v in MI.items() if not v]
    log(('River gate materials',len(MI)))
    # ---------------------------------------------------------------- meshes
    sme=u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
    solid=('SM_RG_Gate',)
    def import_mesh(name):
        # Keeps the vertex colours (snow, wetness, moss, mist density). Start fresh so a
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
        return mesh
    def no_collision(c):
        c.set_collision_profile_name('NoCollision');c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    for name in RG_PLACED:
        if name in REPLACED or step4_owns(name[3:]):continue   # arch.py places the Step 4 gate
        mesh=import_mesh(name)
        a=spawn(u.StaticMeshActor,name[3:],(0,0,0),group=group)
        c=a.static_mesh_component
        c.set_static_mesh(mesh)
        if name in solid:c.set_collision_profile_name('BlockAll')
        else:no_collision(c)
        if name in ('SM_RG_Mist','SM_RG_Glow'):prop(c,'cast_shadow',False)
    level_actors=actors.get_all_level_actors()
    for name,stage in RG_SWAPS.items():
        if name in REPLACED or step4_owns(stage):continue
        ready=u.load_asset(assets+'/'+name) if lib.does_asset_exist(assets+'/'+name) else None
        merged=ready and lib.get_metadata_tag(ready,'HC_Source')      # one closed rock since Step 4b (arch_rock.py): leave it alone
        mesh=ready if merged else import_mesh(name)
        a,=[a for a in level_actors if a.get_actor_label()=='HCW_'+stage]
        a.modify()
        c=a.static_mesh_component
        c.set_static_mesh(mesh)
        # scenery() gave these actors an override material: use the mesh's own slots.
        slots=len(mesh.get_editor_property('static_materials'))
        for i in range(slots):c.set_material(i,mesh.get_material(i))
        log(('Swapped',stage,name,[str(c.get_material(i).get_name()) for i in range(slots)]))
        no_collision(c)
    # ---------------------------------------------------------------- lights
    for L in json.loads((out/'rivergate_lights.json').read_text()):
        if step4_owns(L['name']):continue
        light=spawn(u.PointLight,L['name'],L['pos'],group=group)
        lc=light.get_component_by_class(u.PointLightComponent)
        lc.set_mobility(u.ComponentMobility.MOVABLE)
        lc.set_cast_shadows(bool(L['shadows']))
        lc.set_intensity(L['intensity'])
        lc.set_attenuation_radius(L['radius']*100)
        lc.set_light_color(u.LinearColor(*L['color'],1))
    labels=[a.get_actor_label() for a in actors.get_all_level_actors()]
    for side in (-1,1):
        if 'HCW_PassageLight'+str(side) in labels or step4_owns('PassageLight'+str(side)):continue
        x=side*3.48
        light=spawn(u.PointLight,'PassageLight'+str(side),(1.55+x,-38.31-.19*x,149.13),group=group)
        lc=light.get_component_by_class(u.PointLightComponent)
        lc.set_mobility(u.ComponentMobility.MOVABLE)
        lc.set_cast_shadows(False)
        lc.set_intensity(18 if 'village' in site else 118)
        lc.set_attenuation_radius(520)
        lc.set_light_color(u.LinearColor(1,.53,.25,1))
    log(('River gate placed',RG_PLACED,list(RG_SWAPS)))
apply_rivergate()
if mode=='rivergate' and os.environ.get('HC_SKIP_CHECK'):
    exec(compile((here/'probe.py').read_text(encoding='utf-8-sig'),'probe.py','exec'),globals())
