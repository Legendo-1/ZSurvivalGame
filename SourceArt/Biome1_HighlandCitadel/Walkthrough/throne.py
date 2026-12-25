"""Walkthrough 19 to 21: the overlook balcony and loggia, the cloister and the throne hall.
Mode throne imports the SM_TH_* meshes of throne_meshes.py, builds their materials from
the CC0 textures in SourceArt/Biome1_HighlandCitadel/Textures/PolyHaven and the generated
T_TH_* textures, removes the old crown greyboxes, and places the meshes, lights and the
cameras of views 19 and 20. layout.py runs it too, after citadel.py. The hall itself left this
map in realism Step 4: view 21 is Hub_ThroneHall (hub.py)."""
def apply_throne():
    if mode=='throne' and not step4_owns('CathedralSpirework'):
        # The cathedral spirework's east turret now starts on the aisle roof (village_meshes.py).
        import_asset('SM_V_Spirework')
    group='Throne'
    home=assets+'/Throne'
    if not lib.does_directory_exist(home):lib.make_directory(home)
    retired={'CloisterSteps','Cloister','Vault','ThroneDoor','ThroneHall','ThroneWall','Pier','Lancet','Sill','Dais','Throne'}
    def stale(a):
        label=a.get_actor_label();folder=str(a.get_folder_path())
        if mode=='throne' and label in ('HCW_View_19','HCW_View_20'):return True
        if folder.startswith('HighCitadel/'+group):return True
        if folder=='HighCitadel/Light' and label in ('HCW_Fire_1','HCW_Fire_2','HCW_Fire_3','HCW_Fire_4'):return True
        return folder=='HighCitadel/Crown' and label.startswith('HCW_') and label[4:].rsplit('_',1)[0] in retired
    old=[a for a in actors.get_all_level_actors() if stale(a)]
    log(('Throne replaces',len(old),sorted({a.get_actor_label().rsplit('_',1)[0] for a in old})))
    if old:actors.destroy_actors(old)
    u.SystemLibrary.execute_console_command(world,'Interchange.FeatureFlags.Import.FBX 0')
    if mode=='throne':
        # ground.hlsl darkens the eastern valley seen from the overlook.
        code=(here/'ground.hlsl').read_text(encoding='utf-8-sig')
        material('Fell',code,u.load_asset(assets+'/T_HighCitadel_Path'))
        material('Crags','float PathMask=0.;\n'+code)
    # ---------------------------------------------------------------- textures
    haven=here.parent/'Textures/PolyHaven'
    def texture(path,name,kind,fresh=False):
        full=home+'/'+name
        if fresh or not lib.does_asset_exist(full):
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
            prop(t,'compression_settings',u.TextureCompressionSettings.TC_DEFAULT);prop(t,'srgb',True)
        lib.save_loaded_asset(t)
        return t
    T={}
    for folder in sorted(p for p in haven.iterdir() if p.is_dir()):
        for f in folder.glob('*.jpg'):
            stem=f.stem
            kind='normal' if '_nor_' in stem else 'mask' if '_arm_' in stem else 'color'
            key=folder.name+'_'+('nor' if kind=='normal' else 'arm' if kind=='mask' else 'diff')
            T[key]=texture(f,'T_PH_'+key,kind)
    for name in ('Needle','Flame','Pelt','Map','Banner','Blueprint','Cloud','Rug'):
        T[name]=texture(out/('T_TH_'+name+'.png'),'T_TH_'+name,'color',True)
    log(('Throne textures',len(T)))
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
    def finish(mat):
        M.recompile_material(mat);lib.save_loaded_asset(mat,False)
        return mat
    # Opaque PBR surface: texture set tiled in metres, tint, vertex snow (R), wetness (G), grime (B).
    surf=new_material('M_TH_Surface')
    uv=tiled(surf,-1300,0)
    def tparam(mat,name,tex,stype,uvs,x,y):
        n=node(mat,u.MaterialExpressionTextureSampleParameter2D,x,y,parameter_name=name,texture=tex,sampler_type=stype)
        link(uvs,'',n,'UVs');return n
    base=tparam(surf,'Base',T['stone_brick_wall_001_diff'],COLOR,uv,-1000,-500)
    nrm=tparam(surf,'Normal',T['stone_brick_wall_001_nor'],NORMAL,uv,-1000,-150)
    arm=tparam(surf,'ARM',T['stone_brick_wall_001_arm'],MASKS,uv,-1000,200)
    suv=tiled(surf,-1300,700,node(surf,u.MaterialExpressionConstant,-1600,820,r=1.8))
    sb=node(surf,u.MaterialExpressionTextureSample,-1000,600,texture=T['snow_02_diff'],sampler_type=COLOR);link(suv,'',sb,'UVs')
    sn=node(surf,u.MaterialExpressionTextureSample,-1000,900,texture=T['snow_02_nor'],sampler_type=NORMAL);link(suv,'',sn,'UVs')
    vc=node(surf,u.MaterialExpressionVertexColor,-1000,1200)
    tint=vector(surf,'Tint',(1,1,1),-700,-700);bright=scalar(surf,'Bright',1.,-700,-560)
    snow=scalar(surf,'Snow',1.,-700,1300);grime=scalar(surf,'Grime',1.,-700,1400);wet=scalar(surf,'Wet',1.,-700,1500)
    rough=scalar(surf,'Rough',1.,-700,300);metal=scalar(surf,'Metal',0.,-700,420);nk=scalar(surf,'NormalStrength',1.,-700,-60)
    emit=scalar(surf,'Emissive',0.,-700,-820);desat=scalar(surf,'Desat',0.,-700,-940)
    S='float s=saturate((VR*Sa-.12)*1.7);'
    col=custom(surf,S+'float3 c=lerp(B,dot(B,float3(.3,.59,.11)),Ds)*T.rgb*Br;c*=lerp(1.,.5,saturate(VB*G-.12));c*=lerp(1.,.6,saturate(VG*W));return lerp(c,SB*float3(.9,.93,.98),s);',
        [('B',base,'RGB'),('T',tint,''),('Br',bright,''),('VR',vc,'R'),('VG',vc,'G'),('VB',vc,'B'),('SB',sb,'RGB'),('Sa',snow,''),('G',grime,''),('W',wet,''),('Ds',desat,'')],F3,-350,-400)
    rg=custom(surf,S+'float r=saturate(A*R);r=lerp(r,.16,saturate(VG*W)*.85);return lerp(r,.62,s);',
        [('A',arm,'G'),('R',rough,''),('VR',vc,'R'),('VG',vc,'G'),('Sa',snow,''),('W',wet,'')],F1,-350,250)
    nn=custom(surf,S+'float3 n=float3(N.xy*K,N.z);return normalize(lerp(n,SN,s));',
        [('N',nrm,'RGB'),('SN',sn,'RGB'),('K',nk,''),('VR',vc,'R'),('Sa',snow,'')],F3,-350,0)
    mt=custom(surf,S+'return saturate(Mt*A*(1.-s));',[('A',arm,'B'),('Mt',metal,''),('VR',vc,'R'),('Sa',snow,'')],F1,-350,450)
    em=custom(surf,'return C*E;',[('C',col,''),('E',emit,'')],F3,-150,-600)
    out_to(col,'',MP.MP_BASE_COLOR);out_to(rg,'',MP.MP_ROUGHNESS);out_to(nn,'',MP.MP_NORMAL)
    out_to(mt,'',MP.MP_METALLIC);out_to(arm,'R',MP.MP_AMBIENT_OCCLUSION);out_to(em,'',MP.MP_EMISSIVE_COLOR)
    finish(surf)
    # Masked, two-sided cards: fir branches, pelts and banners.
    leaf=new_material('M_TH_Leaf')
    prop(leaf,'blend_mode',u.BlendMode.BLEND_MASKED);prop(leaf,'two_sided',True);prop(leaf,'opacity_mask_clip_value',.45)
    lb=tparam(leaf,'Base',T['Needle'],COLOR,tiled(leaf,-1300,0),-1000,-200)
    lvc=node(leaf,u.MaterialExpressionVertexColor,-1000,300)
    lnw=node(leaf,u.MaterialExpressionVertexNormalWS,-1000,500);lsg=node(leaf,u.MaterialExpressionTwoSidedSign,-1000,600)
    lt=vector(leaf,'Tint',(1,1,1),-700,-400);lbr=scalar(leaf,'Bright',1.,-700,-300);ls=scalar(leaf,'Snow',1.,-700,700)
    lc=custom(leaf,'float up=saturate(N.z*Sg*1.5+.1);float s=saturate((VR*Sa*up-.2)*1.9);return lerp(B*T.rgb*Br,float3(.8,.84,.9),s);',
        [('B',lb,'RGB'),('T',lt,''),('Br',lbr,''),('VR',lvc,'R'),('Sa',ls,''),('N',lnw,''),('Sg',lsg,'')],F3,-350,0)
    out_to(lc,'',MP.MP_BASE_COLOR);out_to(lb,'A',MP.MP_OPACITY_MASK)
    out_to(scalar(leaf,'Rough',.8,-350,300),'',MP.MP_ROUGHNESS)
    finish(leaf)
    # Glowing glass and embers.
    glow=new_material('M_TH_Glow')
    gb=tparam(glow,'Base',T['dark_rock_diff'],COLOR,tiled(glow,-1300,0),-1000,0)
    gc=vector(glow,'Color',(1,.6,.3),-700,-200);gi=scalar(glow,'Intensity',10.,-700,-100);gv=scalar(glow,'Variation',0.,-700,0)
    ge=custom(glow,'return C.rgb*I*lerp(1.,saturate(B.r*3.),V);',[('C',gc,''),('I',gi,''),('B',gb,'RGB'),('V',gv,'')],F3,-350,0)
    out_to(ge,'',MP.MP_EMISSIVE_COLOR)
    out_to(node(glow,u.MaterialExpressionConstant3Vector,-350,200,constant=u.LinearColor(.02,.015,.01,1)),'',MP.MP_BASE_COLOR)
    out_to(node(glow,u.MaterialExpressionConstant,-350,300,r=.35),'',MP.MP_ROUGHNESS)
    finish(glow)
    # Flames: additive, unlit, two-sided.
    fire=new_material('M_TH_Fire')
    prop(fire,'blend_mode',u.BlendMode.BLEND_ADDITIVE);prop(fire,'shading_model',u.MaterialShadingModel.MSM_UNLIT);prop(fire,'two_sided',True)
    ftc=node(fire,u.MaterialExpressionTextureCoordinate,-1300,0)
    ft=node(fire,u.MaterialExpressionTextureSampleParameter2D,-1000,0,parameter_name='Flame',texture=T['Flame'],sampler_type=COLOR)
    link(ftc,'',ft,'UVs')
    fc=vector(fire,'Color',(1,.62,.32),-700,-200);fi=scalar(fire,'Intensity',12.,-700,-100)
    fe=custom(fire,'return F.rgb*F.a*C.rgb*I;',[('F',ft,'RGBA'),('C',fc,''),('I',fi,'')],F3,-350,0)
    out_to(fe,'',MP.MP_EMISSIVE_COLOR)
    finish(fire)
    # Mist cards: translucent, unlit, soft where they meet the ground and near the camera.
    mist=new_material('M_TH_Mist')
    prop(mist,'blend_mode',u.BlendMode.BLEND_TRANSLUCENT);prop(mist,'shading_model',u.MaterialShadingModel.MSM_UNLIT)
    prop(mist,'two_sided',True);prop(mist,'use_translucency_vertex_fog',False)
    muv=node(mist,u.MaterialExpressionTextureCoordinate,-1500,0)
    mpan=node(mist,u.MaterialExpressionPanner,-1250,0,speed_x=.004,speed_y=.001);link(muv,'',mpan,'Coordinate')
    mt_=node(mist,u.MaterialExpressionTextureSampleParameter2D,-1000,0,parameter_name='Cloud',texture=T['Cloud'],sampler_type=COLOR)
    link(mpan,'',mt_,'UVs')
    mvc=node(mist,u.MaterialExpressionVertexColor,-1000,300);mpd=node(mist,u.MaterialExpressionPixelDepth,-1000,450)
    mcol=vector(mist,'Color',(.2,.23,.28),-700,-300);mbr=scalar(mist,'Bright',1.,-700,-200);mden=scalar(mist,'Density',1.,-700,-100)
    mnear=scalar(mist,'Near',6000.,-700,0);mfar=scalar(mist,'NearFade',30000.,-700,100)
    # No camera window (realism Step 1): the cards face the overlook and used to fade out 250 to
    # 600 m away from it. They fade edge-on instead, so they hold up from the other views.
    mview=node(mist,u.MaterialExpressionCameraVectorWS,-1000,600);mn=node(mist,u.MaterialExpressionVertexNormalWS,-1000,700)
    mop=custom(mist,'float edge=saturate(abs(dot(normalize(V),normalize(N)))*2.6-.3);'
        'float a=saturate((T.r-.18)/.42)*VR*K;return edge*a*saturate((D-Ne)/Nf);',
        [('T',mt_,'RGB'),('VR',mvc,'R'),('K',mden,''),('D',mpd,''),('Ne',mnear,''),('Nf',mfar,''),('V',mview,''),('N',mn,'')],F1,-350,200)
    mfade=node(mist,u.MaterialExpressionDepthFade,-120,200,fade_distance_default=4000.)
    link(mop,'',mfade,'Opacity')
    mem=custom(mist,'return C.rgb*B*VG*lerp(.8,1.1,T.r);',[('C',mcol,''),('B',mbr,''),('VG',mvc,'G'),('T',mt_,'RGB')],F3,-350,-200)
    out_to(mem,'',MP.MP_EMISSIVE_COLOR);out_to(mfade,'',MP.MP_OPACITY)
    finish(mist)
    # Overcast sky card: dark cloud masses over a paler band at the horizon. Retired with the
    # overlook backdrop and haze sheets (realism Step 1: one sky, the rig's dome); kept for the
    # instances, without its camera window.
    sky=new_material('M_TH_Sky')
    prop(sky,'blend_mode',u.BlendMode.BLEND_TRANSLUCENT);prop(sky,'shading_model',u.MaterialShadingModel.MSM_UNLIT)
    prop(sky,'two_sided',True);prop(sky,'use_translucency_vertex_fog',False)
    suv_=node(sky,u.MaterialExpressionTextureCoordinate,-1500,0)
    spn=node(sky,u.MaterialExpressionPanner,-1250,0,speed_x=.0015,speed_y=0.);link(suv_,'',spn,'Coordinate')
    st_=node(sky,u.MaterialExpressionTextureSampleParameter2D,-1000,0,parameter_name='Cloud',texture=T['Cloud'],sampler_type=COLOR)
    link(spn,'',st_,'UVs')
    svc=node(sky,u.MaterialExpressionVertexColor,-1000,300)
    sdk=vector(sky,'Dark',(.07,.08,.1),-700,-300);slt=vector(sky,'Light',(.3,.33,.38),-700,-200);sbr=scalar(sky,'Bright',1.,-700,-100)
    sem=custom(sky,'return lerp(Dk.rgb,Lt.rgb,smoothstep(.15,.85,T.r))*B*VG;',[('Dk',sdk,''),('Lt',slt,''),('T',st_,'RGB'),('B',sbr,''),('VG',svc,'G')],F3,-350,-200)
    sop=custom(sky,'return VR;',[('VR',svc,'R')],F1,-350,200)
    out_to(sem,'',MP.MP_EMISSIVE_COLOR);out_to(sop,'',MP.MP_OPACITY)
    finish(sky)
    def instance(name,parent,s={},v={},t={}):
        path=home+'/MI_TH_'+name
        mi=u.load_asset(path) if lib.does_asset_exist(path) else tools.create_asset('MI_TH_'+name,home,u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew())
        M.set_material_instance_parent(mi,parent)
        M.clear_all_material_instance_parameters(mi)
        for k,x in s.items():M.set_material_instance_scalar_parameter_value(mi,k,float(x))
        for k,x in v.items():M.set_material_instance_vector_parameter_value(mi,k,u.LinearColor(*x,1.))
        for k,x in t.items():M.set_material_instance_texture_parameter_value(mi,k,x)
        M.update_material_instance(mi)
        lib.save_loaded_asset(mi,False)
        return mi
    def pbr(name,tex,tile,tint=(1,1,1),bright=1.,rough=1.,metal=0.,snow=1.,grime=1.,wet=1.,normal=1.,emissive=0.,base=None,desat=0.):
        return instance(name,surf,dict(Tile=tile,Bright=bright,Rough=rough,Metal=metal,Snow=snow,Grime=grime,Wet=wet,NormalStrength=normal,Emissive=emissive,Desat=desat),
            dict(Tint=tint),dict(Base=base or T[tex+'_diff'],Normal=T[tex+'_nor'],ARM=T[tex+'_arm']))
    MI={
     'Wall':pbr('Wall','stone_brick_wall_001',2.4,(.9,.95,1.06),1.1,desat=.7),
     'Ashlar':pbr('Ashlar','granite_tile',1.7,(.86,.88,.94),1.,normal=.8,desat=.4),
     'Floor':pbr('Floor','rock_tile_floor',2.6,(.56,.58,.63),1.,desat=.3),
     'FloorIn':pbr('FloorIn','rock_tile_floor',2.8,(.42,.42,.45),1.,snow=0.,desat=.3),
     'Slate':pbr('Slate','patterned_slate_tiles',1.5,(.7,.74,.82)),
     'Door':pbr('Door','medieval_wood',2.0,(.78,.62,.5),1.,snow=0.),
     'Wood':pbr('Wood','wood_table_worn',1.1,(.62,.48,.38),1.,snow=0.),
     'Planks':pbr('Planks','old_planks_02',1.3,(.82,.72,.62),1.,snow=0.),
     'Bark':pbr('Bark','old_planks_02',.7,(.42,.32,.26),1.,snow=0.),
     'Rug':pbr('Rug','quatrefoil_jacquard_fabric',1.,(1.,1.,1.),1.,snow=0.,grime=.3,normal=.6,base=T['Rug']),
     'Leather':pbr('Leather','brown_leather',.8,(.8,.65,.55),1.,snow=0.),
     'Iron':pbr('Iron','rusty_metal_02',1.,(.075,.072,.07),1.,rough=.85,metal=.75,normal=.6),
     'Brass':pbr('Brass','rusty_metal_02',1.,(.72,.52,.24),1.,rough=.45,metal=1.,snow=0.,normal=.3),
     'Snow':pbr('Snow','snow_02',2.,(1,1,1)),
     'Candle':pbr('Candle','granite_tile',.4,(1.,.94,.8),1.15,rough=.6,snow=0.,normal=.1,emissive=.04),
     'Ash':pbr('Ash','dark_rock',1.,(.55,.52,.5),1.,snow=0.),
     'Parch':pbr('Parch','granite_tile',.5,(1.05,.92,.68),1.1,snow=0.,normal=.1),
     'Map':pbr('Map','granite_tile',1.,(1,1,1),1.,snow=0.,normal=.05,base=T['Map']),
     'Blueprint':pbr('Blueprint','granite_tile',1.,(1,1,1),1.,snow=0.,normal=.05,base=T['Blueprint']),
     'Bottle':pbr('Bottle','granite_tile',.3,(.1,.26,.14),1.,rough=.12,snow=0.,normal=.05),
     'Glass':pbr('Glass','granite_tile',.6,(.3,.36,.46),.45,rough=.12,snow=0.,normal=.15,emissive=1.6,desat=1.),
     'Plant':pbr('Plant','dark_rock',.4,(.25,.55,.2),1.6,snow=0.),
     'Soil':pbr('Soil','dark_rock',.8,(.5,.38,.3),1.,snow=1.),
     'Conifer':pbr('Conifer','dark_rock',3.,(.2,.34,.24),.8,rough=1.,normal=.5),
     'Needle':instance('Needle',leaf,dict(Tile=1.,Bright=1.,Snow=.24),dict(Tint=(.9,1.,.95)),dict(Base=T['Needle'])),
     'Fur':instance('Fur',leaf,dict(Tile=1.,Bright=1.,Snow=0.),dict(Tint=(1,1,1)),dict(Base=T['Pelt'])),
     'Banner':instance('Banner',leaf,dict(Tile=1.,Bright=1.,Snow=0.),dict(Tint=(1,1,1)),dict(Base=T['Banner'])),
     'Glow':instance('Glow',glow,dict(Tile=1.,Intensity=14.,Variation=0.),dict(Color=(1.,.62,.3))),
     'Ember':instance('Ember',glow,dict(Tile=.35,Intensity=9.,Variation=1.),dict(Color=(1.,.28,.05))),
     'Fire':instance('Fire',fire,dict(Intensity=10.),dict(Color=(1.,.6,.3))),
     'Mist':instance('Mist',mist,dict(Bright=1.,Density=1.),dict(Color=(.5,.54,.6)),dict(Cloud=T['Cloud'])),
     'Sky':instance('Sky',sky,dict(Bright=1.),dict(Dark=(.52,.56,.63),Light=(.84,.88,.94)),dict(Cloud=T['Cloud'])),
     'Haze':instance('Haze',sky,dict(Bright=1.),dict(Dark=(.34,.38,.45),Light=(.34,.38,.45)),dict(Cloud=T['Cloud'])),
    }
    log(('Throne materials',len(MI)))
    # ---------------------------------------------------------------- meshes
    sme=u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
    solid=('SM_TH_Overlook','SM_TH_Cloister','SM_TH_Hall','SM_TH_Iron','SM_TH_Props')
    INDOOR=('SM_TH_Cloister','SM_TH_Hall','SM_TH_Props','SM_TH_Soft')
    placed=[]
    def import_mesh(name):
        # Like editor.import_asset, but keeps the vertex colours (snow, wetness, grime, mist density).
        # A reimport over an existing mesh keeps that mesh's old import settings, so start fresh.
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
        mesh=u.load_asset(assets+'/'+name)
        assert mesh,name
        return mesh
    for name in ('SM_TH_Overlook','SM_TH_Cloister','SM_TH_Hall','SM_TH_Iron','SM_TH_Props','SM_TH_Soft','SM_TH_Firs','SM_TH_Forest','SM_TH_Mist'):
        if name in REPLACED or step4_owns(name[3:]):continue   # arch.py builds the overlook and the cloister, hub.py the hall (realism Step 4)
        mesh=import_mesh(name)
        bs=sme.get_lod_build_settings(mesh,0)
        for k,v in (('use_full_precision_u_vs',True),('recompute_normals',False),('compute_weighted_normals',False),
                    ('recompute_tangents',True),('use_mikk_t_space',True),('remove_degenerates',True),('generate_lightmap_u_vs',False)):
            prop(bs,k,v)
        sme.set_lod_build_settings(mesh,0,bs)
        ns=mesh.get_editor_property('nanite_settings')
        prop(ns,'enabled',name=='SM_TH_Forest')
        sme.set_nanite_settings(mesh,ns,apply_changes=True)
        slots=mesh.get_editor_property('static_materials')
        missing=[]
        for i,sm in enumerate(slots):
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
        if name=='SM_TH_Mist':prop(c,'cast_shadow',False)
        placed.append(name)
        assert sme.has_vertex_colors(mesh),name+' lost its vertex colours'
        log(('Throne mesh',name,len(slots),sme.has_vertex_colors(mesh)))
    # ---------------------------------------------------------------- lights
    both=u.LightingChannels();prop(both,'channel0',True);prop(both,'channel1',True)
    # One sun (realism Step 1): the rig's HC_Sun with Lumen lights the rooms too. The citadel's
    # own sun on lighting channel 1 (TH_IndoorSun) and the channel-1-only rooms are gone.
    for L in json.loads((out/'throne_lights.json').read_text()):
        if step4_owns('TH_'+L['name']):continue
        a=spawn(u.PointLight,'TH_'+L['name'],tuple(L['pos']),group=group+'/Light')
        lc=a.get_component_by_class(u.PointLightComponent)
        lc.set_mobility(u.ComponentMobility.MOVABLE)
        prop(lc,'intensity_units',u.LightUnits.CANDELAS)
        lc.set_intensity(L['intensity']);lc.set_attenuation_radius(L['radius']*100)
        lc.set_light_color(u.LinearColor(*L['color'],1))
        lc.set_cast_shadows(bool(L['shadows']))
        prop(lc,'source_radius',35. if 'Fire' in L['name'] else 6.)
        prop(lc,'lighting_channels',both)
    log(('Throne lights',len(json.loads((out/'throne_lights.json').read_text()))))
    if mode=='throne':
        env=dict(globals())
        src=(here/'cameras.py').read_text(encoding='utf-8-sig')
        exec(compile(src[:src.index('spawn(u.PlayerStart')],'views.py','exec'),env)
    log(('Finished throne',placed))
apply_throne()
