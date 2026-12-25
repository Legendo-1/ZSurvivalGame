"""Walkthrough 07 to 18: textured masonry, timber, slate, plaster, iron and rock for the village,
the pass and the citadel. Mode town imports the SM_VX_* meshes of town_meshes.py (the SM_V_*
meshes with a material slot per surface and vertex snow, wetness and grime), builds
M_VX_Surface (PolyHaven sets projected in world space, so the scaled house plots keep square
stones), M_VX_Glow and the MI_VX_* instances in /Walkthrough/Town, and puts the new meshes on
every actor that shows an SM_V_* mesh. The cathedral greyboxes and the stair blocks take the
matching instances. editor.py runs it after the layout, village, pass, passlight, outcrops,
citadel and throne modes, so a rebuild keeps the finish (after a change to the SM_V_* meshes,
run town_meshes.py and town_props.py in Blender first). With HC_SKIP_CHECK set, mode town renders the HC_PROBE
shots instead of running check.py. Meshes whose saved asset is newer than their FBX are kept
(HC_TOWN_FORCE reimports them all)."""
TOWN=['Plot0','Plot1','Plot2','Plot3','Plot4','Plot5','Gallery','Portcullis','Refuge','Lamp','WatchHouse',
      'Spirework','Belfry','TurnStairs','Street','CliffLane','Ironwork','CragPines','ChasmWall','EastGate',
      'GorgeWalk','AscentWalk','PassRock','CitadelBridge','CitadelGate','CitadelRock','CathedralFront']
def vale_mist_material():
    """Painting 00b: translucent cloud cards (town_props.vale_mist), soft where they meet the
    rock, shown only while the camera is within about 60 m of camera 00b."""
    path=assets+'/Town/M_TP_ValeMist'
    mat=u.load_asset(path) if lib.does_asset_exist(path) else tools.create_asset('M_TP_ValeMist',assets+'/Town',u.Material,u.MaterialFactoryNew())
    M.delete_all_material_expressions(mat)
    prop(mat,'blend_mode',u.BlendMode.BLEND_TRANSLUCENT);prop(mat,'shading_model',u.MaterialShadingModel.MSM_UNLIT)
    prop(mat,'two_sided',True);prop(mat,'use_translucency_vertex_fog',False)
    def node(cls,x,y,**kw):
        n=M.create_material_expression(mat,cls,x,y)
        for k,v in kw.items():prop(n,k,v)
        return n
    def custom(code,ins,kind,x,y):
        n=node(u.MaterialExpressionCustom,x,y);prop(n,'output_type',kind);prop(n,'code',code)
        inputs=[]
        for key,_,_ in ins:
            i=u.CustomInput();prop(i,'input_name',key);inputs.append(i)
        prop(n,'inputs',inputs)
        for key,src,pin in ins:assert M.connect_material_expressions(src,pin,n,key)
        return n
    tc=node(u.MaterialExpressionTextureCoordinate,-1500,0)
    pan=node(u.MaterialExpressionPanner,-1250,0,speed_x=.003,speed_y=.001);assert M.connect_material_expressions(tc,'',pan,'Coordinate')
    tex=node(u.MaterialExpressionTextureSample,-1000,0,texture=u.load_asset(assets+'/Throne/T_TH_Cloud'))
    assert M.connect_material_expressions(pan,'',tex,'UVs')
    vc=node(u.MaterialExpressionVertexColor,-1000,300)
    # No camera window (realism Step 1): the cards used to show only within 40-90 m of the 00b camera.
    op=custom('return saturate((T.r-.16)/.44)*VR;',[('T',tex,'RGB'),('VR',vc,'R')],
              u.CustomMaterialOutputType.CMOT_FLOAT1,-400,200)
    fade=node(u.MaterialExpressionDepthFade,-120,200,fade_distance_default=1800.)
    assert M.connect_material_expressions(op,'',fade,'Opacity')
    em=custom('return float3(.62,.66,.72)*1.15*VG*lerp(.8,1.1,T.r);',[('T',tex,'RGB'),('VG',vc,'G')],u.CustomMaterialOutputType.CMOT_FLOAT3,-400,-200)
    assert M.connect_material_property(em,'',u.MaterialProperty.MP_EMISSIVE_COLOR)
    assert M.connect_material_property(fade,'',u.MaterialProperty.MP_OPACITY)
    M.recompile_material(mat);lib.save_loaded_asset(mat,False)
    return mat
def apply_town():
    home=assets+'/Town'
    if not lib.does_directory_exist(home):lib.make_directory(home)
    u.SystemLibrary.execute_console_command(world,'Interchange.FeatureFlags.Import.FBX 0')
    # ---------------------------------------------------------------- textures
    haven=here.parent/'Textures/PolyHaven'
    def texture(path,name,kind):
        full=assets+'/Throne/'+name
        if not lib.does_asset_exist(full):
            task=u.AssetImportTask()
            task.filename=str(path);task.destination_path=assets+'/Throne';task.destination_name=name
            task.automated=True;task.save=True;task.replace_existing=True
            tools.import_asset_tasks([task])
            t=u.load_asset(full);assert t,name
            if kind=='normal':
                prop(t,'compression_settings',u.TextureCompressionSettings.TC_NORMALMAP);prop(t,'srgb',False)
            elif kind=='mask':
                prop(t,'compression_settings',u.TextureCompressionSettings.TC_MASKS);prop(t,'srgb',False)
            lib.save_loaded_asset(t)
        t=u.load_asset(full);assert t,name
        return t
    T={}
    for folder in sorted(p for p in haven.iterdir() if p.is_dir()):
        for f in folder.glob('*.jpg'):
            kind='normal' if '_nor_' in f.stem else 'mask' if '_arm_' in f.stem else 'color'
            key=folder.name+'_'+('nor' if kind=='normal' else 'arm' if kind=='mask' else 'diff')
            T[key]=texture(f,'T_PH_'+key,kind)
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
    def custom(mat,code,ins,kind,x,y,extra=()):
        n=node(mat,u.MaterialExpressionCustom,x,y)
        prop(n,'output_type',kind);prop(n,'code',code)
        inputs=[]
        for key,_,_ in ins:
            i=u.CustomInput();prop(i,'input_name',key);inputs.append(i)
        prop(n,'inputs',inputs)
        outs=[]
        for key,t in extra:
            o=u.CustomOutput();prop(o,'output_name',key);prop(o,'output_type',t);outs.append(o)
        if outs:prop(n,'additional_outputs',outs)
        for key,src,pin in ins:link(src,pin,n,key)
        return n
    def scalar(mat,name,v,x,y):return node(mat,u.MaterialExpressionScalarParameter,x,y,parameter_name=name,default_value=float(v))
    def vector(mat,name,v,x,y):return node(mat,u.MaterialExpressionVectorParameter,x,y,parameter_name=name,default_value=u.LinearColor(*v,1.))
    def finish(mat):
        M.recompile_material(mat);lib.save_loaded_asset(mat,False)
        return mat
    # No emissive fill (realism Step 1): the village ambient (editor.bounce_for times Amb, with the
    # town's camera windows) is gone; the sky light and Lumen GI light the masonry. The instances
    # still carry Amb, which no longer does anything.
    # World space projection on three planes (stone courses stay level on every wall), whiteout
    # normal blend, output in world space. Vertex colour: R snow, G wet, B grime or moss.
    # VCW 0 ignores the vertex colour (plain cubes have none); NSnow lays snow on flat tops.
    SURFACE='''float3 n=normalize(N);
float3 w=pow(abs(n),float3(5.,5.,5.));w/=(w.x+w.y+w.z);
float3 q=P*.01/Tile;
float2 ux=float2(q.y,-q.z),uy=float2(q.x+.37,-q.z),uz=float2(q.x+.71,q.y+.29);
float3 b=Texture2DSample(Base,BaseSampler,ux).rgb*w.x+Texture2DSample(Base,BaseSampler,uy).rgb*w.y+Texture2DSample(Base,BaseSampler,uz).rgb*w.z;
float3 a=Texture2DSample(Arm,ArmSampler,ux).rgb*w.x+Texture2DSample(Arm,ArmSampler,uy).rgb*w.y+Texture2DSample(Arm,ArmSampler,uz).rgb*w.z;
float2 tx=(Texture2DSample(Nrm,NrmSampler,ux).rg*2.-1.)*K,ty=(Texture2DSample(Nrm,NrmSampler,uy).rg*2.-1.)*K,tz=(Texture2DSample(Nrm,NrmSampler,uz).rg*2.-1.)*K;
float3 wx=float3(tx+float2(n.y,-n.z),sqrt(saturate(1.-dot(tx,tx)))*n.x);
float3 wy=float3(ty+float2(n.x,-n.z),sqrt(saturate(1.-dot(ty,ty)))*n.y);
float3 wz=float3(tz+float2(n.x,n.y),sqrt(saturate(1.-dot(tz,tz)))*n.z);
float3 nn=normalize(float3(wx.z,wx.x,-wx.y)*w.x+float3(wy.x,wy.z,-wy.y)*w.y+wz*w.z);
float mac=.5+.25*sin(q.x*.61*Tile+sin(q.y*.43*Tile)*2.)+.25*sin(q.y*.53*Tile+q.z*.37*Tile+sin(q.x*.29*Tile));
float lum=dot(b,float3(.3,.59,.11));
float3 c=lerp(b,lum,Ds)*T.rgb*Br*lerp(1.-Mac,1.+Mac,mac);
float3 vc=VC.rgb*VCW;
float m=saturate((vc.b*Mo-.2)*1.6);
c=lerp(c,MC.rgb*(.6+1.2*saturate(lum*2.)),m);
float wet=saturate(vc.g*Wt);
c*=lerp(1.,.6,wet);
float sv=max(vc.r,NS*saturate((n.z-.55)/.3));
// GorgeSnow: less snow in the spray of the gorge (13, 14), metres north 290 to 445.
float gz=smoothstep(-30000.,-28000.,-P.y)*(1.-smoothstep(43000.,45000.,-P.y));
sv*=lerp(1.,GS,gz);
float s=saturate((sv*Sa*(.8+.5*saturate(nn.z))-.14)*1.9-(1.-a.r)*.6);
float2 su=P.xy*.01/1.9;
float3 sb=Texture2DSample(SB,SBSampler,su).rgb*float3(.9,.93,.98);
float2 st=(Texture2DSample(SN,SNSampler,su).rg*2.-1.);
float3 sn=normalize(float3(st+n.xy,sqrt(saturate(1.-dot(st,st)))*n.z));
Nout=normalize(lerp(nn,sn,s));
float r=saturate(a.g*R);r=lerp(r,.2,wet*.8);
Rout=lerp(r,.62,s);
Mout=saturate(Mt*(1.-s));
AOout=lerp(a.r,1.,s);
return lerp(c,sb,s);'''
    surf=new_material('M_VX_Surface')
    prop(surf,'two_sided',True);prop(surf,'tangent_space_normal',False)
    tb=node(surf,u.MaterialExpressionTextureObjectParameter,-1300,-600,parameter_name='Base',texture=T['castle_wall_slates_diff'],sampler_type=COLOR)
    tn=node(surf,u.MaterialExpressionTextureObjectParameter,-1300,-450,parameter_name='Normal',texture=T['castle_wall_slates_nor'],sampler_type=NORMAL)
    ta=node(surf,u.MaterialExpressionTextureObjectParameter,-1300,-300,parameter_name='ARM',texture=T['castle_wall_slates_arm'],sampler_type=MASKS)
    sb=node(surf,u.MaterialExpressionTextureObject,-1300,-150,texture=T['snow_02_diff'],sampler_type=COLOR)
    sn=node(surf,u.MaterialExpressionTextureObject,-1300,0,texture=T['snow_02_nor'],sampler_type=NORMAL)
    ins=[('P',node(surf,u.MaterialExpressionWorldPosition,-1300,150),''),('N',node(surf,u.MaterialExpressionVertexNormalWS,-1300,250),''),
         ('VC',node(surf,u.MaterialExpressionVertexColor,-1300,350),''),('Base',tb,''),('Nrm',tn,''),('Arm',ta,''),('SB',sb,''),('SN',sn,''),
         ('Tile',scalar(surf,'Tile',2.,-1000,-700),''),('T',vector(surf,'Tint',(1,1,1),-1000,-600),''),('Br',scalar(surf,'Bright',1.,-1000,-500),''),
         ('Ds',scalar(surf,'Desat',0.,-1000,-400),''),('Mac',scalar(surf,'Macro',.15,-1000,-300),''),('VCW',scalar(surf,'VCW',1.,-1000,-200),''),
         ('Mo',scalar(surf,'Moss',1.,-1000,-100),''),('MC',vector(surf,'MossColor',(.05,.045,.035),-1000,0),''),('Wt',scalar(surf,'Wet',1.,-1000,100),''),
         ('NS',scalar(surf,'NSnow',0.,-1000,200),''),('Sa',scalar(surf,'Snow',1.,-1000,300),''),('R',scalar(surf,'Rough',1.,-1000,400),''),
         ('Mt',scalar(surf,'Metal',0.,-1000,500),''),('K',scalar(surf,'NormalStrength',1.,-1000,600),''),
         ('GS',scalar(surf,'GorgeSnow',1.,-1000,700),'')]
    sc=custom(surf,SURFACE,ins,F3,-600,0,[('Nout',F3),('Rout',F1),('Mout',F1),('AOout',F1)])
    out_to(sc,'',MP.MP_BASE_COLOR);out_to(sc,'Nout',MP.MP_NORMAL);out_to(sc,'Rout',MP.MP_ROUGHNESS)
    out_to(sc,'Mout',MP.MP_METALLIC);out_to(sc,'AOout',MP.MP_AMBIENT_OCCLUSION)
    finish(surf)
    # Lit glass: leaded diamond panes for windows (Lattice 1), lantern glass, flames (Flame 1).
    # The UV islands of village_meshes.py span .11 to .89 of each unit.
    glow=new_material('M_VX_Glow')
    prop(glow,'two_sided',True)
    gi=[('UV',node(glow,u.MaterialExpressionTextureCoordinate,-900,0),''),('P',node(glow,u.MaterialExpressionWorldPosition,-900,100),''),
        ('C',vector(glow,'Color',(1.,.5,.17),-900,200),''),('I',scalar(glow,'Intensity',3.,-900,300),''),
        ('L',scalar(glow,'Lattice',0.,-900,400),''),('Fl',scalar(glow,'Flame',0.,-900,500),'')]
    ge=custom(glow,'''float2 f=(frac(UV)-.11)/.78;
float n=.82+.18*sin(P.x*.053+P.y*.041+P.z*.02)*sin(P.z*.031+P.x*.017);
float weave=max(abs(frac((f.x+f.y)*6.)-.5),abs(frac((f.x-f.y)*6.)-.5));
float lead=1.-L*.85*smoothstep(.40,.47,weave);
float low=lerp(1.,.75+.5*(1.-f.y),L);
float flame=lerp(1.,saturate(1.2-f.y*1.1+.25*sin(f.x*17.+P.z*.07))*(1.3+.5*sin(P.x*.11+f.y*9.)),Fl);
float3 hue=lerp(float3(1.,1.,1.),lerp(float3(1.,1.25,1.9),float3(1.,.5,.25),saturate(f.y*1.2)),Fl);
return C.rgb*hue*I*n*lead*low*flame;''',gi,F3,-500,0)
    out_to(ge,'',MP.MP_EMISSIVE_COLOR)
    out_to(node(glow,u.MaterialExpressionConstant3Vector,-500,200,constant=u.LinearColor(.02,.015,.01,1)),'',MP.MP_BASE_COLOR)
    out_to(node(glow,u.MaterialExpressionConstant,-500,300,r=.25),'',MP.MP_ROUGHNESS)
    finish(glow)
    def instance(name,parent,s={},v={},t={}):
        path=home+'/MI_VX_'+name
        # The rock has its own master since realism Step 4b (arch_rock.py).
        if name in ('Crag','Cliff','CliffFar') and lib.does_asset_exist(path) and u.load_asset(path).get_base_material().get_name()=='M_HC_Crag':return u.load_asset(path)
        mi=u.load_asset(path) if lib.does_asset_exist(path) else tools.create_asset('MI_VX_'+name,home,u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew())
        M.set_material_instance_parent(mi,parent)
        M.clear_all_material_instance_parameters(mi)
        for k,x in s.items():M.set_material_instance_scalar_parameter_value(mi,k,float(x))
        for k,x in v.items():M.set_material_instance_vector_parameter_value(mi,k,u.LinearColor(*x,1.))
        for k,x in t.items():M.set_material_instance_texture_parameter_value(mi,k,x)
        M.update_material_instance(mi)
        lib.save_loaded_asset(mi,False)
        return mi
    def pbr(name,tex,tile,tint,amb=1.,**kw):
        s=dict(Tile=tile,Amb=amb);v=dict(Tint=tint)
        for k,x in kw.items():
            if isinstance(x,tuple):v[k]=x
            else:s[k]=x
        return instance(name,surf,s,v,dict(Base=T[tex+'_diff'],Normal=T[tex+'_nor'],ARM=T[tex+'_arm']))
    def lit(name,color,intensity,lattice=0.,flame=0.):
        return instance(name,glow,dict(Intensity=intensity,Lattice=lattice,Flame=flame),dict(Color=color))
    MI={
     'Stone':pbr('Stone','castle_wall_slates',2.4,(.42,.44,.47),Desat=.6,NormalStrength=1.2,amb=.85),
     'Dressed':pbr('Dressed','granite_tile',1.5,(.55,.57,.6),Desat=.6,NormalStrength=.9,amb=.9),
     'Oak':pbr('Oak','medieval_wood',1.6,(.3,.24,.19),Desat=.2,amb=.85,Moss=.6),
     'Slate':pbr('Slate','roof_slates_03',2.2,(.42,.45,.5),Desat=.4,Rough=.9,amb=.85,Moss=0.),
     'Plaster':pbr('Plaster','white_rough_plaster',2.6,(.29,.275,.25),Desat=.35,NormalStrength=.8,amb=.8,MossColor=(.06,.055,.045)),
     'Window':lit('Window',(1.,.48,.15),2.6,lattice=1.),
     'Shutter':pbr('Shutter','medieval_wood',1.,(.05,.055,.065),Rough=.35,amb=.6,Snow=0.),
     'Iron':pbr('Iron','rusty_metal_02',1.,(.12,.105,.095),Metal=.55,Rough=.8,NormalStrength=.6,amb=.7),
     'Lamp':lit('Lamp',(1.,.62,.28),9.),
     'Snow':pbr('Snow','snow_02',1.9,(.86,.89,.94),VCW=0.,Rough=.65,amb=1.,Macro=.06),
     'Canvas':pbr('Canvas','brown_leather',1.2,(.4,.22,.16),Desat=.3,amb=.85),
     'Fire':lit('Fire',(1.,.42,.08),5.,flame=1.),
     'Dark':pbr('Dark','medieval_wood',1.,(.035,.03,.028),amb=.6,Snow=0.),
     'Far':pbr('Far','stone_brick_wall_001',3.,(.3,.32,.36),Desat=.8,amb=.9),
     'IceRock':pbr('IceRock','dark_rock',4.,(1.2,1.28,1.4),Desat=.6,NSnow=.3,NormalStrength=1.2,amb=1.8,GorgeSnow=.4),
     'Paving':pbr('Paving','cobblestone_floor_001',2.2,(.27,.275,.29),Desat=.6,amb=.95),
     'Pine':pbr('Pine','dark_rock',3.,(.1,.16,.12),Desat=.9,NormalStrength=.5,amb=.9,Rough=.9),
     'Crag':pbr('Crag','dark_rock',7.,(1.45,1.52,1.65),Desat=.6,NSnow=.62,NormalStrength=1.3,Moss=.6,MossColor=(.07,.08,.05),amb=2.4,GorgeSnow=.35),
     # Rock skins over the steep Landscape (town_props.py): mid grey, layered.
     'Cliff':pbr('Cliff','dark_rock',5.,(1.55,1.62,1.75),Desat=.7,NormalStrength=1.4,Moss=.5,MossColor=(.07,.08,.05),amb=3.),
     # The massif west of the citadel (16 to 18), 250 m and more away: darker, ledge snow.
     'CliffFar':pbr('CliffFar','dark_rock',6.,(1.35,1.41,1.52),Desat=.7,NormalStrength=1.4,Moss=.3,MossColor=(.07,.08,.05),amb=1.),
     # Mist cards in the chasm (town_props.mist_cards): a brighter child of the overlook mist
     # of throne.py (set below, after the instances).
     'Mist':None,
     'Flags':pbr('Flags','cobblestone_floor_001',2.,(.3,.305,.32),Desat=.6,amb=1.15),
     'Slabs':pbr('Slabs','rock_tile_floor',2.6,(.2,.21,.23),Desat=.6,amb=.85),
     'Track':pbr('Track','snow_02',1.9,(.8,.84,.9),Rough=.7,amb=1.,Macro=.06),
     'BridgeIron':pbr('BridgeIron','rusty_metal_02',1.5,(.3,.22,.17),Metal=.45,Rough=.75,amb=.8),
     'KeepStone':pbr('KeepStone','stone_brick_wall_001',2.2,(.31,.33,.37),Desat=.8,NormalStrength=1.1,amb=.8),
     'KeepDressed':pbr('KeepDressed','granite_tile',1.4,(.44,.46,.5),Desat=.7,amb=.9),
     'KeepSlate':pbr('KeepSlate','roof_slates_03',2.,(.3,.32,.36),Desat=.5,amb=.85,Moss=0.),
     'KeepDark':pbr('KeepDark','medieval_wood',1.,(.035,.035,.04),amb=.6,Snow=0.),
     'KeepFar':pbr('KeepFar','stone_brick_wall_001',3.,(.3,.32,.36),Desat=.8,amb=.9),
     # Plain cubes (cathedral greybox, stair walls): no vertex colour, snow on flat tops.
     'KeepBlock':pbr('KeepBlock','stone_brick_wall_001',2.2,(.22,.24,.27),Desat=.8,VCW=0.,NSnow=.9,amb=.5),
     'KeepRoof':pbr('KeepRoof','roof_slates_03',2.,(.3,.32,.36),Desat=.5,VCW=0.,NSnow=.8,amb=.6,Moss=0.),
     # Lancets of the cathedral (town_props.gothic): warm glass, dimmer than a house window.
     'Lancet':lit('Lancet',(1.,.55,.22),1.3),
     'StairBlock':pbr('StairBlock','granite_tile',1.6,(.45,.47,.5),Desat=.6,VCW=0.,NSnow=1.,amb=.9),
    }
    mist_path=assets+'/Throne/MI_TH_TownMist'
    MI['Mist']=u.load_asset(mist_path) if lib.does_asset_exist(mist_path) else tools.create_asset('MI_TH_TownMist',assets+'/Throne',u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew())
    M.set_material_instance_parent(MI['Mist'],u.load_asset(assets+'/Throne/MI_TH_Mist'));M.clear_all_material_instance_parameters(MI['Mist'])
    M.set_material_instance_scalar_parameter_value(MI['Mist'],'Bright',2.)
    M.set_material_instance_scalar_parameter_value(MI['Mist'],'Density',1.)
    M.update_material_instance(MI['Mist']);lib.save_loaded_asset(MI['Mist'],False)
    MI['ValeMist']=vale_mist_material()
    assert all(MI.values()),[k for k,v in MI.items() if not v]
    log(('Town materials',len(MI)))
    # ---------------------------------------------------------------- meshes
    sme=u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
    def import_mesh(name,complex_):
        path=home+'/'+name
        saved=here.parents[2]/'Content'/home[len('/Game/'):]/(name+'.uasset')
        fresh=saved.exists() and saved.stat().st_mtime>(out/(name+'.fbx')).stat().st_mtime
        if not os.environ.get('HC_TOWN_FORCE') and lib.does_asset_exist(path) and fresh:
            # Unchanged since the last import: keep the mesh, refresh its slot materials only.
            mesh=u.load_asset(path)
            for i,sm in enumerate(mesh.get_editor_property('static_materials')):
                slot=str(sm.get_editor_property('material_slot_name')).split('.')[0]
                if slot in MI and mesh.get_material(i)!=MI[slot]:mesh.set_material(i,MI[slot])
            return mesh
        if lib.does_asset_exist(path):
            u.SystemLibrary.collect_garbage()
            assert lib.delete_asset(path),'could not delete '+path
        task=u.AssetImportTask()
        task.filename=str(out/(name+'.fbx'));task.destination_path=home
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
        mesh=u.load_asset(path);assert mesh,name
        bs=sme.get_lod_build_settings(mesh,0)
        for k,v in (('use_full_precision_u_vs',True),('recompute_normals',False),('compute_weighted_normals',False),
                    ('recompute_tangents',False),('remove_degenerates',True),('generate_lightmap_u_vs',False)):
            prop(bs,k,v)
        sme.set_lod_build_settings(mesh,0,bs)
        ns=mesh.get_editor_property('nanite_settings');prop(ns,'enabled',False)
        sme.set_nanite_settings(mesh,ns,apply_changes=True)
        missing=[]
        for i,sm in enumerate(mesh.get_editor_property('static_materials')):
            slot=str(sm.get_editor_property('material_slot_name')).split('.')[0]
            if slot not in MI:missing.append(slot);continue
            mesh.set_material(i,MI[slot])
        assert not missing,(name,missing)
        if complex_:
            b=mesh.get_editor_property('body_setup')
            b.modify();prop(b,'collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        mesh.modify();lib.save_loaded_asset(mesh,False)
        return mesh
    level_actors=[a for a in actors.get_all_level_actors() if isinstance(a,u.StaticMeshActor)]
    def mesh_of(a):
        c=a.static_mesh_component
        return c.get_editor_property('static_mesh') if c else None
    # Collect the users before any reimport: deleting an SM_VX_* asset clears every reference
    # to it, so actors already on the new meshes are found here and given them again.
    users={}
    for a in level_actors:
        sm=mesh_of(a)
        n=str(sm.get_name()) if sm else ''
        key=n[6:] if n.startswith('SM_VX_') else n[5:] if n.startswith('SM_V_') else None
        if key in TOWN:users.setdefault(key,[]).append(a)
    log(('Town users',sum(map(len,users.values()))))
    done={}
    for name in TOWN:
        if STEP4 and not users.get(name):continue   # nothing shows this mesh any more (realism Step 4)
        old=u.load_asset(assets+'/SM_V_'+name)
        flag=old.get_editor_property('body_setup').get_editor_property('collision_trace_flag') if old else None
        complex_=flag==u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
        mesh=import_mesh('SM_VX_'+name,complex_)
        slots=len(mesh.get_editor_property('static_materials'))
        for a in users.get(name,[]):
            a.modify();c=a.static_mesh_component
            c.set_static_mesh(mesh)
            for i in range(slots):c.set_material(i,mesh.get_material(i))
        done[name]=len(users.get(name,[]))
    log(('Town meshes',done))
    # Plain-cube masonry that used the procedural village finish.
    village_mat=u.load_asset(assets+'/M_Village');stairs=u.load_asset(assets+'/M_VillageStairs')
    blocks=0;steps=0;left=[]
    for a in level_actors:
        c=a.static_mesh_component
        if not c or not mesh_of(a):continue
        m=c.get_material(0)
        if m==village_mat:
            a.modify();c.set_material(0,MI['KeepBlock']);blocks+=1
        elif m==stairs:
            a.modify();c.set_material(0,MI['StairBlock']);steps+=1
    for a in level_actors:
        c=a.static_mesh_component
        if c and mesh_of(a) and village_mat in [c.get_material(i) for i in range(c.get_num_materials())]:left.append(a.get_actor_label())
    log(('Town blocks',blocks,'stairs',steps,'still procedural',left[:20]))
    # ---------------------------------------------------------------- dressing (town_props.py)
    # Storm overcast over the village, the gorge, the ascent and the citadel (07 to 18).
    # The town skies (VillageSky, HighClouds, CitadelSky: domes switched by camera y) are retired;
    # the rig's dome is the one sky (realism Step 1).
    group='Town'
    old=[a for a in actors.get_all_level_actors() if str(a.get_folder_path())=='HighCitadel/'+group]
    if old:actors.destroy_actors(old)
    placed=[]
    for f in sorted(out.glob('SM_TP_*.fbx')):
        name=f.stem;solid=name=='SM_TP_Props';dome=name in ('SM_TP_Mist','SM_TP_ValeMist')
        if name=='SM_TP_CitadelSky':continue   # retired with the town skies
        if step4_owns(name[3:]):continue        # the street props of arch.py (realism Step 4)
        mesh=import_mesh(name,solid)
        a=spawn(u.StaticMeshActor,name[3:],(0,0,0),group=group)
        c=a.static_mesh_component;c.set_static_mesh(mesh)
        if solid:c.set_collision_profile_name('BlockAll')
        else:
            c.set_collision_profile_name('NoCollision');c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
        if dome:
            c.set_cast_shadow(False);prop(c,'translucency_sort_priority',-100)
        placed.append(name)
    # The upper terraces (00b, 11, 12) kept the layout.py greyboxes on 15 plots. Hide those
    # boxes and put a house kit in each body's footprint; the plinths take stone.
    lots=site['village']['lots'];kits=[]
    plots=[a for a in actors.get_all_level_actors() if isinstance(a,u.StaticMeshActor) and str(a.get_folder_path()).startswith('HighCitadel/Village/Plots/')]
    for k in range(1,len(site['plots'])+1):
        if str(k) in lots:continue
        parts=[a for a in plots if str(a.get_folder_path())=='HighCitadel/Village/Plots/House_%02d'%k]
        body=None
        for a in parts:
            c=a.static_mesh_component;a.modify()
            if '_Base' in a.get_actor_label():
                c.set_material(0,MI['KeepBlock']);continue
            c.set_visibility(False);c.set_hidden_in_game(True)
            c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
            s=a.get_actor_scale3d()
            if body is None or s.x*s.y*s.z>body[1].x*body[1].y*body[1].z:body=(a,s)
        if not body:continue
        a,s=body;p=a.get_actor_location()
        x,y,z0=p.x/100,-p.y/100,p.z/100-s.z/2
        kit=1+k%5
        if step4_owns('House_%02d_Kit'%k):continue   # arch.py puts a shared Highland house there (realism Step 4)
        shell=spawn(u.StaticMeshActor,'House_%02d_Kit'%k,(x,y,z0),group=group)
        c=shell.static_mesh_component;c.set_static_mesh(u.load_asset(home+'/SM_VX_Plot%d'%kit))
        c.set_collision_profile_name('BlockAll')
        shell.set_actor_scale3d(u.Vector(s.x/9,s.y/11,(s.z+.54*s.x)/10.35))
        kits.append(k)
    log(('Town house kits',kits))
    # Cameras: the actors and views.json follow the table in cameras.py (00b moved, 2026-12-21).
    src=(here/'cameras.py').read_text(encoding='utf-8-sig')
    table=eval(src[src.index('views=')+6:src.index('for k,x,y,z,az')])
    for a in actors.get_all_level_actors():
        for k,x,y,z,az,pitch,fov in table:
            if a.get_actor_label()=='HCW_View_'+k:
                a.modify();a.set_actor_location_and_rotation(vec(x,y,z),u.Rotator(yaw=az-90,pitch=pitch),False,True)
                prop(a.camera_component,'field_of_view',float(fov))
    (out/'views.json').write_text(json.dumps(table))
    # The overview (00b) and the town views see the Landscape walls: rebuild M_Fell (ground.hlsl).
    code=(here/'ground.hlsl').read_text(encoding='utf-8-sig')
    material('Fell',code,u.load_asset(assets+'/T_HighCitadel_Path'));material('Crags','float PathMask=0.;\n'+code)
    # 18 and 19 see the overlook loggia from its shaded side (throne.py stone has no ambient):
    # fill from child instances, set on that actor only, so the hall inside keeps its light.
    th=assets+'/Throne/'
    def child(name,em):
        path=th+'MI_TH_'+name+'Out'
        mi=u.load_asset(path) if lib.does_asset_exist(path) else tools.create_asset('MI_TH_'+name+'Out',assets+'/Throne',u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew())
        M.set_material_instance_parent(mi,u.load_asset(th+'MI_TH_'+name));M.clear_all_material_instance_parameters(mi)
        M.set_material_instance_scalar_parameter_value(mi,'Emissive',em)
        M.update_material_instance(mi);lib.save_loaded_asset(mi,False)
        return mi
    # No emissive fill (realism Step 1): the overlook stone used MI_TH_*Out (emissive 4); it takes
    # the plain instances again, and Lumen GI lights its shaded side.
    for a in actors.get_all_level_actors():
        if a.get_actor_label()=='HCW_TH_Overlook':
            c=a.static_mesh_component;a.modify()
            for i in range(c.get_num_materials()):
                m=c.get_material(i)
                if m and m.get_name().endswith('Out'):c.set_material(i,u.load_asset(th+m.get_name()[:-3]))
    # View 19: a darker aerial haze, so the nearer ridges stand out from the far ones.
    haze=u.load_asset(th+'MI_TH_Haze')
    for k in ('Dark','Light'):M.set_material_instance_vector_parameter_value(haze,k,u.LinearColor(.16,.19,.24,1.))
    M.update_material_instance(haze);lib.save_loaded_asset(haze,False)
    # Painting 19: the overcast stays paler than the ranges (as throne.py sets it), so the peaks
    # stand dark against it; a darker sky turned them into pale cut-outs.
    thsky=u.load_asset(th+'MI_TH_Sky')
    M.set_material_instance_vector_parameter_value(thsky,'Dark',u.LinearColor(.52,.56,.63,1.))
    M.set_material_instance_vector_parameter_value(thsky,'Light',u.LinearColor(.84,.88,.94,1.))
    M.update_material_instance(thsky);lib.save_loaded_asset(thsky,False)
    # Paintings 19 and 20: dark, wet flagstones on the overlook and the cloister walk.
    floor=u.load_asset(th+'MI_TH_Floor')
    M.set_material_instance_vector_parameter_value(floor,'Tint',u.LinearColor(.36,.37,.4,1.))
    M.set_material_instance_scalar_parameter_value(floor,'Snow',.52)
    M.update_material_instance(floor);lib.save_loaded_asset(floor,False)
    # Painting 19: the overlook arch and stair in dark, weathered stone.
    ashlar=u.load_asset(th+'MI_TH_Ashlar')
    M.set_material_instance_vector_parameter_value(ashlar,'Tint',u.LinearColor(.62,.64,.7,1.))
    M.update_material_instance(ashlar);lib.save_loaded_asset(ashlar,False)
    # Paintings 19 and 20: the terrace firs carry snow on their boughs.
    needle=u.load_asset(th+'MI_TH_Needle')
    M.set_material_instance_scalar_parameter_value(needle,'Snow',.4)
    M.set_material_instance_scalar_parameter_value(needle,'Bright',1.2)
    M.update_material_instance(needle);lib.save_loaded_asset(needle,False)
    # Painting 21: the hall's tall windows glow with the cold daylight outside.
    glass=u.load_asset(th+'MI_TH_Glass')
    M.set_material_instance_scalar_parameter_value(glass,'Emissive',14.)
    M.set_material_instance_scalar_parameter_value(glass,'Bright',.6)
    M.set_material_instance_vector_parameter_value(glass,'Tint',u.LinearColor(.42,.5,.62,1.))
    M.update_material_instance(glass);lib.save_loaded_asset(glass,False)
    # Fog and atmosphere belong to the Step 1 rig (rig.py); this script no longer sets them.
    overlook_mist=u.load_asset(th+'MI_TH_Mist')
    M.set_material_instance_scalar_parameter_value(overlook_mist,'Bright',1.)
    # Painting 19: thinner banks, so the forested valley shows through between the mist layers.
    M.set_material_instance_scalar_parameter_value(overlook_mist,'Density',.5)
    M.update_material_instance(overlook_mist);lib.save_loaded_asset(overlook_mist,False)
    # The cathedral greybox: SM_TP_Gothic replaces the stepped M_Roof caps of its buttresses,
    # towers and crossing; the nave roof takes slate.
    roof=u.load_asset(assets+'/M_Roof');caps=0
    for a in actors.get_all_level_actors():
        if not isinstance(a,u.StaticMeshActor) or not str(a.get_folder_path()).startswith('HighCitadel/Crown'):continue
        c=a.static_mesh_component;lab=a.get_actor_label()
        if c.get_material(0)==roof and lab.startswith(('HCW_Buttress_','HCW_WestFront_','HCW_Spire_')):
            a.modify();c.set_visibility(False);caps+=1
        elif c.get_material(0)==roof and lab.startswith('HCW_Nave_'):
            a.modify();c.set_material(0,MI['KeepRoof'])
    log(('Cathedral caps hidden',caps))
    # Fire baskets in the lower village (town_props.py writes their places).
    lights=json.loads((out/'town_lights.json').read_text()) if (out/'town_lights.json').exists() else []
    for i,(x,y,z) in enumerate(lights):
        if step4_owns('Brazier_%d'%i):continue  # arch.py's fire baskets have their own lights
        a=spawn(u.PointLight,'Brazier_%d'%i,(x,y,z),group=group)
        lc=a.get_component_by_class(u.PointLightComponent)
        lc.set_mobility(u.ComponentMobility.MOVABLE);lc.set_intensity(38);lc.set_attenuation_radius(900)
        lc.set_light_color(u.LinearColor(1,.5,.2,1));prop(lc,'source_radius',25.)
    log(('Town fires',len(lights)))
    # Painting 21: cold daylight from the tall north windows over the dais and the far piers.
    both=u.LightingChannels();prop(both,'channel0',True);prop(both,'channel1',True)
    for i,(x,y,z) in enumerate([(236.,717.5,352.5),(240.5,717.5,352.5)]):
        if step4_owns('HallDaylight_%d'%i):continue   # the hall is a map of its own (hub.py)
        a=spawn(u.PointLight,'HallDaylight_%d'%i,(x,y,z),group=group)
        lc=a.get_component_by_class(u.PointLightComponent)
        # 150 cd with Lumen (21 Dec 2026): 600 put the hall 1 EV over SecondPass once the window glass
        # (emissive) and GI lit it as well; off, the far wall lost its cold window light.
        lc.set_mobility(u.ComponentMobility.MOVABLE);lc.set_intensity(150);lc.set_attenuation_radius(2200)
        lc.set_light_color(u.LinearColor(.7,.8,1.,1));prop(lc,'source_radius',120.);prop(lc,'cast_shadows',False)
        prop(lc,'lighting_channels',both)
    # The hearth of the outpost (view 10) lit the back wall flat; a softer fire.
    for a in actors.get_all_level_actors():
        if a.get_actor_label()=='HCW_Hearth':
            a.modify();a.get_component_by_class(u.PointLightComponent).set_intensity(46)
    log(('Town dressing',placed))
apply_town()
if mode=='town' and os.environ.get('HC_SKIP_CHECK'):
    exec(compile((here/'probe.py').read_text(encoding='utf-8-sig'),'probe.py','exec'),globals())
