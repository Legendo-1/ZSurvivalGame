# The massing of the first weeks. Step 4 (arch.py) stands in its place, so on the finished map a run would only bring the old boxes back.
if any(u.Name('HC_Step4') in a.tags for a in actors.get_all_level_actors()) and os.environ.get('HC_LAYOUT')!='1':
    raise RuntimeError('layout would put the old boxes next to the buildings of Step 4. HC_LAYOUT=1 does it anyway; then run rig, strip, landscape and arch again.')
# Replace only this generator's previous massing and cameras.
old=[a for a in actors.get_all_level_actors() if a.get_actor_label().startswith('HCW_') and a.get_actor_label()[4:] not in site['meshes']+['CloudCanopy','ValleyCanopy']]
if old:actors.destroy_actors(old)
cube=u.load_asset('/Engine/BasicShapes/Cube')
rng=random.Random(70)
def grey(name,v):
    path=assets+'/M_'+name
    if lib.does_asset_exist(path):return u.load_asset(path)
    return material(name,'return float3(%f,%f,%f);'%(v*.94,v*.98,v))
wall=grey('Block',.27);roof=grey('Roof',.112);trim=grey('Edge',.19)
count=0
gate_frame=None
def box(name,x,y,b,w,d,h,mat=wall,yaw=0,pitch=0,solid=True):
    global count
    count+=1
    if gate_frame:
        cx,cy,px,py,angle,dz=gate_frame
        c=math.cos(math.radians(angle));s=math.sin(math.radians(angle))
        x,y=px+(x-cx)*c+(y-cy)*s,py-(x-cx)*s+(y-cy)*c
        yaw+=angle
        b+=dz
    a=spawn(u.StaticMeshActor,name+'_%04d'%count,(x,y,b+h*.5),u.Rotator(yaw=yaw,pitch=pitch),group)
    c=a.static_mesh_component
    c.set_static_mesh(cube);c.set_material(0,mat);a.set_actor_scale3d(u.Vector(w,d,h))
    if not solid:
        c.set_collision_profile_name('NoCollision')
        c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    return a
def beam(name,a,b,t,depth,mat=trim,solid=False):
    x,y,z=a;dx,dy,dz=b[0]-x,b[1]-y,b[2]-z
    return box(name,x+dx*.5,y+dy*.5,z+dz*.5-t*.5,math.hypot(dx,dy,dz)+.08,depth,t,mat,
        math.degrees(math.atan2(-dy,dx)),math.degrees(math.atan2(dz,math.hypot(dx,dy))),solid)
def gable(name,x,y,b,w,d,h):
    for sign in (-1,1):beam(name,(x+sign*(w/2+.4),y,b),(x,y,b+h),.8,d+.95,roof)
    box(name,x,y,b-.25,w*.54,d,h*.53,roof,solid=False)
def tower(name,x,y,z,w,h,cap=True):
    box(name,x,y,z-4,w,w,h+4)
    box(name,x,y,z+h-1.2,w+1,w+1,1.6,trim)
    if cap:
        for j in range(4):
            r=w*(1-j*.24)
            box(name,x,y,z+h+j*w*.39,r,r,w*.4,roof)
    else:
        for a in [-1,1]:
            for b in [-1,1]:box(name,x+a*(w*.5-.6),y+b*(w*.5-.6),z+h,1.6,1.6,2.3)
def arch(name,x,y,z,span,thick,depth,h,along=False):
    for sign in (-1,1):
        dx=sign*(span+thick)/2
        if name=='Watchtower' and sign<0:
            box(name,52.75,445,272,2.5,3,9)
        else:
            footing=6 if name=='Abbey' else 2
            box(name,x+(0 if along else dx),y+(dx if along else 0),z-footing,
                depth if along else thick,thick if along else depth,h+footing)
        def pt(t):
            v=sign*span*.5*t
            return (x+(0 if along else v),y+(v if along else 0),z+h+span*.42*(1-t**1.55))
        for j in range(3):beam(name,pt(j/3),pt((j+1)/3),thick*.75,depth,trim)
def stairs(name,a,b,width):
    x,y,z=a;dx,dy,dz=b[0]-x,b[1]-y,b[2]-z
    n=math.ceil(dz/.245);l=math.hypot(dx,dy)
    for j in range(n):
        t=(j+.5)/n
        if name=='Alpine' and min(t,1-t)*l<3.4:
            continue  # keep a clear turning circle on the Landscape at each hairpin
        box(name,x+dx*t,y+dy*t,z+dz*(j+1)/n-.48,l/n+.018,width,.51,trim,math.degrees(math.atan2(-dy,dx)),solid=name!='Alpine')
group='Moor'
# The moor ruins, slab outcrops and shore dressing of views 01 to 03 come from moor.py
# (refresh runs this part of layout.py too).
exec(compile((here/'moor.py').read_text(encoding='utf-8-sig'),'moor.py','exec'),globals())
# The valley dressing, gorge road and outer gate of views 04 to 06 come from rivergate.py
# (in place of the gate.py greyboxes; refresh, valley and gate run it too).
exec(compile((here/'rivergate.py').read_text(encoding='utf-8-sig'),'rivergate.py','exec'),globals())
group='River Gate'
for k,(x,y,z,side,col,j) in enumerate(site['plots'],1):
    if str(k) in site.get('village',{}).get('lots',{}):continue
    name='House_%02d'%k
    group='Village/Plots/'+name
    w=rng.randint(9,12);depth=rng.randint(9,12);h=rng.choice([7,9,10,12])
    box(name,x,y,z-1,w,depth,h+1)
    gable(name,x,y,z+h,w,depth,w*.54)
    box(name,x+side*3,y+3,z+h-1,1.25,1.25,7,trim)
    depth=34 if k in (44,57) else 7
    if col or j>=6:box(name+'_Base',x,y,z-depth,13,13,depth,trim)
group='Village'
for idx,pt in enumerate(site['road']):
    if pt[1] not in (104,136,169) or pt[0]!=0:continue
    a,b=site['road'][idx:idx+2]
    if 'exitroad' in site.get('village',{}):continue
    stairs('HighStreet',a,b,6)
    for sign in [-1,1]:
        beam('StairWall',(sign*3.3,a[1],a[2]+.29),(sign*3.3,b[1],b[2]+.29),1.2,.55,wall,True)
group='Weeping Chasm'
arch('Watchtower',57,450,274,7,3,11,7,True)
# Split the southern pier for a northbound entry and an eastbound exit.
east=spawn(u.StaticMeshActor,'WatchEastPier',(61.25,445,276.5),group=group)
east.static_mesh_component.set_static_mesh(cube)
east.static_mesh_component.set_material(0,wall)
east.set_actor_scale3d(u.Vector(2.5,3,9))
box('Watchtower',57,450,284,12,13,22)
tower('Battlements',57,450,306,12,2,False)
def bridge(name,a,b,w):
    x,y,z=a;dx=b[0]-x;dy=b[1]-y;l=math.hypot(dx,dy)
    def pt(t,offset=0,height=0):return (x+t*dx-offset*dy/l,y+t*dy+offset*dx/l,z+height)
    beam(name,pt(0,0,-.69),pt(1,0,-.69),1.55,w,trim,True)
    for sign in [-1,1]:
        off=sign*(w/2-.17)
        beam(name+'Rail',pt(0,off,.62),pt(1,off,.62),1.12,.25,wall,True)
        for j in range(13):
            xx,yy,zz=pt(j/12,off)
            box(name+'Post',xx,yy,zz,.55,.55,1.65,trim)
            if j<12:
                def under(t):return pt(t,off,-2.4-23*(2*t-1)**2)
                beam('UnderArch',under(j/12),under((j+1)/12),1.35,1.1)
                beam('Brace',under(j/12),pt(j/12,off,-1),.64,.6)
bridge('WatchBridge',(62,450,274),(155,450,274),6)
# Look up the alpine segments by location because the village bends add road samples.
for a,b in zip(site['road'],site['road'][1:]):
    if a[:2] in ([169,450],[216,477],[178,500],[227,527]) and b[2]-a[2]>4:stairs('Alpine',a,b,4)
    if 'exitroad' in site.get('village',{}) or not 231<=a[1]<=420:continue
    beam('CliffRail',(a[0]+3,a[1],a[2]+.6),(b[0]+3,b[1],b[2]+.6),.37,.35)
    box('CliffPost',a[0]+3,a[1],a[2]-.6,.8,.8,2)
group='Crown'
# The chasm bridge, gate and terraces of views 16 to 18 come from citadel.py.
for x in [181,207]:
    for y in [677,705,735]:tower('Buttress',x,y,341,6,42)
box('Cathedral',194,706,339,24,64,38)
gable('Nave',194,706,377,24,64,22)
tower('Spire',194,727,341,13,71)
# The cloister and throne hall of views 19 to 21 come from throne.py.
log(('Blocks',count))
group='Crown/Parapets'
for x in (182,206):
    tower('WestFront',x,672,341,4,49)
    for y in (686,700,714,728):
        beam('Buttress',(x,y,377),(x+(-7 if x<194 else 7),y,363),1.4,1.3)
group='Weeping Chasm'
box('WatchLintel',57,445,281,11,3,3.2,trim)
box('WatchLintel',57,450,283.65,11,13,1.1,trim)
group='Village'
exec(compile((here/'village.py').read_text(encoding='utf-8-sig'),'village.py','exec'),globals())
exec(compile((here/'citadel.py').read_text(encoding='utf-8-sig'),'citadel.py','exec'),globals())
exec(compile((here/'throne.py').read_text(encoding='utf-8-sig'),'throne.py','exec'),globals())
exec(compile((here/'cameras.py').read_text(encoding='utf-8-sig'),'cameras.py','exec'),globals())
