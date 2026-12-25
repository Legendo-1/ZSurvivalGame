"""Rebuild the village up to the 104 m landing. Retain the higher flights."""
cfg=site['village']
lots=cfg['lots']
def replace_village(a):
    label=a.get_actor_label()
    if not label.startswith('HCW_') or step4_owns(label):return False
    if label.startswith(('HCW_PassageSconce_','HCW_InnerArch_','HCW_InnerArchRing_')):return True
    if label in ('HCW_View_07','HCW_View_08','HCW_View_09','HCW_View_10','HCW_View_11','HCW_View_12','HCW_View_13','HCW_View_14','HCW_View_15','HCW_Fire_0','HCW_Fire_5'):return True
    path=str(a.get_folder_path())
    if label in ('HCW_CathedralSpirework','HCW_MistCanopy'):return True
    if path=='HighCitadel/Weeping Chasm' and label.startswith(('HCW_CliffRail_','HCW_CliffPost_',
            'HCW_UnderArch_','HCW_Brace_','HCW_WatchBridgeRail_','HCW_WatchBridgePost_',
            'HCW_MountainGate','HCW_EasternWall','HCW_ChasmMist')):return True
    if path=='HighCitadel/Village':
        if label.startswith(('HCW_HighStreet','HCW_StairWall')):
            return True
        return True
    if path.startswith('HighCitadel/Village/Plots/House_'):
        return str(int(path.split('_')[-1])) in lots
    return path.startswith('HighCitadel/Village/Lower')
if mode=='village':
    old=[a for a in actors.get_all_level_actors() if replace_village(a)]
    log(('Replacing village',len(old)))
    if old:actors.destroy_actors(old)
    r=u.HCCheckpointLib.apply_heights(str(out/'HighCitadel.r16'));log(r);assert r.startswith('OK')
    u.HCCheckpointLib.prepare_walk()
    texture=import_asset('T_HighCitadel_Path')
    mat=material('Fell',(here/'ground.hlsl').read_text(encoding='utf-8-sig'),texture)
    for a in actors.get_all_level_actors():
        if isinstance(a,(u.Landscape,u.LandscapeStreamingProxy)):
            for c in a.get_components_by_class(u.LandscapeComponent):
                center=u.SystemLibrary.get_component_bounds(c)[0]
                if (-13000<center.x<29500 and -56000<center.y<9000):
                    c.modify()
                    if hasattr(c,'set_forced_lod'):c.set_forced_lod(0)
                    else:prop(c,'forced_lod',0)
    src=(here/'cameras.py').read_text(encoding='utf-8-sig')
    exec(compile(src[:src.index('spawn(u.PlayerStart')],'views.py','exec'),globals())
u.SystemLibrary.execute_console_command(world,'Interchange.FeatureFlags.Import.FBX 0')
if mode=='village' and os.environ.get('HC_WALKTHROUGH_CLIFFS')=='1':
    for name in ['SM_NorthernRanges','SM_Basalt','SM_PineBelts','SM_WeepingFalls']:
        if step4_owns(name):continue   # the falls: arch_water.py
        obj,=[a for a in actors.get_all_level_actors() if a.get_actor_label()=='HCW_'+name]
        c=obj.static_mesh_component
        previous=c.get_material(0)
        m=import_asset(name)
        obj.modify();c.set_static_mesh(m);c.set_material(0,previous)
for obj in actors.get_all_level_actors():
    if obj.get_actor_label().startswith('HCW_PassageLight'):
        obj.modify()
        obj.get_component_by_class(u.PointLightComponent).set_intensity(18)
code=(here/'ground.hlsl').read_text(encoding='utf-8-sig')
if mode=='village':
    material('Crags','float PathMask=0.;\n'+code)
    for name,v in [('Block',.27),('Roof',.112),('Edge',.19)]:
        material(name,'return float3(%f,%f,%f);'%(v*.94,v*.98,v))
    material('Spray',code[:code.index('float2 st=')]+(here/'spray.hlsl').read_text(encoding='utf-8-sig'))
finish=material('Village',code[:code.index('float2 st=')]+(here/'village.hlsl').read_text(),rough=.69)
climb=material('VillageStairs',code[:code.index('float2 st=')]+"""
float2 q=p.xy+p.z*float2(.121,.77);
float grit=field.sampleAt(q*3.47)+.55*field.sampleAt(q*12.93);
float3 rock=float3(.135,.153,.177)*(.92+.16*grit);
float3 snow=float3(.31,.37,.43)*(.91+.135*grit);
float border=smoothstep(1.54,3.39,abs(p.x)+grit*.62);
float edge=smoothstep(.29,.46,abs(frac(p.z*4.1)-.5));
return lerp(rock,snow,smoothstep(.51,1.12,.29*grit+edge*.23+border+.35*abs(N.z)));
""")
for obj in actors.get_all_level_actors():
    if obj.get_actor_label().startswith(('HCW_HighStreet_','HCW_StairWall_')):
        obj.modify()
        obj.static_mesh_component.set_material(0,climb)
sky=material('VillageSky',(here/'town_sky.hlsl').read_text(encoding='utf-8-sig'))
group='Village/Lower'
# The cloud card TownClouds is retired: the rig's sky dome is the one sky (realism Step 1).
exec(compile((here/'chasm_mist.py').read_text(),'chasm_mist.py','exec'),globals())
parts={}
for piece in ['Plot0','Plot1','Plot2','Plot3','Plot4','Plot5','TurnStairs','Gallery','Street','Portcullis','Refuge','Lamp','Spirework','CliffLane','Ironwork','CragPines','ChasmWall','EastGate']:
    m=import_asset('SM_V_'+piece)
    if piece not in ('Portcullis','Spirework','CragPines','Ironwork','ChasmWall'):
        bs=m.get_editor_property('body_setup')
        if bs:
            bs.modify()
            prop(bs,'collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
            m.modify()
            lib.save_loaded_asset(m,False)
    parts[piece]=m
def module(piece,label,x,y,z,az=0,scale=(1,1,1),path=group):
    if step4_owns(label):return None   # built by arch.py (realism Step 4)
    a=spawn(u.StaticMeshActor,label,(x,y,z),u.Rotator(yaw=az),path)
    c=a.static_mesh_component
    c.set_static_mesh(parts[piece]);c.set_material(0,finish)
    a.set_actor_scale3d(u.Vector(*scale))
    if piece in ('Portcullis','Spirework','CragPines','Ironwork','ChasmWall'):c.set_collision_profile_name('NoCollision')
    else:c.set_collision_profile_name('BlockAll')
    return a
for num,(x,y,z,w,d,h,r,kit) in lots.items():
    name='House_%02d'%int(num)
    yaw=180 if num=='2' else 0
    module('Plot'+str(kit),name+'_Shell',x,y,z,yaw,(w/9,d/11,(h+r)/(5.98 if kit==0 else 10.35)),'Village/Plots/'+name)
module('Gallery','CoveredLane',0,61,162)
# Add the upper courses directly on the cathedral across the Crown Bridge.
if not step4_owns('CathedralSpirework'):   # arch.py builds the whole cathedral (realism Step 4)
    nave,=[a for a in actors.get_all_level_actors() if a.get_actor_label().startswith('HCW_Cathedral_')]
    anchor=nave.get_actor_location()
    module('Spirework','CathedralSpirework',anchor.x/100,-anchor.y/100,anchor.z/100-17,path='Crown')
module('TurnStairs','LanternStairs',0,0,0)
module('Street','VillageCurbs',0,0,0)
module('CliffLane','UpperStreet',0,0,0)
module('Ironwork','CliffBalustrade',0,0,0)
module('CragPines','WestRim',0,0,0)
module('EastGate','MountainGate',0,0,0,path='Weeping Chasm')
module('ChasmWall','EasternWall',0,0,0,path='Weeping Chasm')
for num in (44,57):
    x,y,z,w,d=lots[str(num)][:5]
    a=spawn(u.StaticMeshActor,'House_%02d_Base_Ledge'%num,(x,y,z-18),group='Village/Plots/House_%02d'%num)
    a.static_mesh_component.set_static_mesh(u.load_asset('/Engine/BasicShapes/Cube'))
    a.static_mesh_component.set_material(0,u.load_asset(assets+'/M_Edge'))
    a.set_actor_scale3d(u.Vector(w+.12,d+.12,35.8))
module('Portcullis','PassageHoist',1.679,-37.362,145,11)
gx,gy,gz,angle=cfg['gate']
module('Refuge','Outpost',gx,gy,gz,angle)
def warm(label,xyz,intensity,radius):
    a=spawn(u.PointLight,label,xyz,group=group+'/Light')
    lc=a.get_component_by_class(u.PointLightComponent)
    lc.set_mobility(u.ComponentMobility.MOVABLE)
    lc.set_cast_shadows(False)
    lc.set_intensity(intensity);lc.set_attenuation_radius(radius*100)
    lc.set_light_color(u.LinearColor(1,.455,.16,1))
a=math.radians(angle)
warm('Hearth',(gx-1.71*math.cos(a)+3.67*math.sin(a),gy+1.71*math.sin(a)+3.67*math.cos(a),gz+1.19),46,5.79)
warm('Embers',(10.43,38.39,159.28),36,3.46)
warm('HearthThreshold',(gx,gy,gz+1.64),17,3.9)
warm('PortLeft',(-1.1,-38.07,148.61),15,3.5)
warm('PortRight',(4.33,-39.23,148.61),15,3.5)
warm('AlleyLantern',(12.7,43.31,161.44),19,3.74)
warm('Smithy',(-4.37,22.12,156.46),67,3.65)
warm('Brazier',(4.47,21.89,156.31),82,4.29)
def street_grade(y):
    for a,b in zip(cfg['profile'],cfg['profile'][1:]):
        if a[1]<=y<=b[1]:
            return a[2]+(b[2]-a[2])*(y-a[1])/(b[1]-a[1])
for i,(x,y) in enumerate([(1.36,-21.32),(8.55,-20.4),(3.34,-9.85),(9.87,-9.85),
    (-1.82,2.9),(5.85,2.9),(-3.48,27.9),(3.21,27.9),(-3.56,43.9),(3.58,43.9),(-3.74,66.),(3.74,66.),(-3.3,36.1)]):
    z=street_grade(y)+.08
    module('Lamp','VillageLamp_%02d'%i,x,y,z,path=group+'/Light')
    warm('Amber_%02d'%i,(x,y-.14,z+3.24),40,4.49)
log(('Built lower village',len(lots)))
for k in (4,6):
    x,y,z,w,n=cfg['flights'][k]
    for sign in (-1,1):
        if k==1 and sign==1:continue
        warm('StairLamp_%d_%d'%(k,sign),(x+sign*(w+.19),y-.15,z+3.43),42,4.2)

for i,(x,y,z) in enumerate([(-5.05,73.23,163.4),(4.14,73.66,161.19),
        (3.81,97.73,170.32),(-3.7,126.74,182),(3.73,158.8,192),
        (-1.53,209.81,203.26),(-1.78,223.42,205.06)]):
    module('Lamp','UpperLamp_%02d'%i,x,y,z)
    warm('UpperLight_%02d'%i,(x,y,z+3.23),40,5.4)
for i,(x,y,z) in enumerate([(-5.72,72.34,164.31),(5.03,70.71,163.32),
                  (4.41,82.41,169.75),(-1.77,216.48,205.86)]):
    warm('UpperDoor_%02d'%i,(x,y,z),34,4.65)

exec(compile((here/'pass.py').read_text(),'pass.py','exec'),globals())
