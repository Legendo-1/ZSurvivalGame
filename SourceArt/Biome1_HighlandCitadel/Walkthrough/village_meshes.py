"""Greybox kits, in metres. UV islands select stone, slate, timber and glass.
Export from Blender after bake.py or village_ground.py."""
import bpy, math, json, random, os
import numpy as np
from math import sin,cos,pi,hypot
from pathlib import Path
out=Path(__file__).resolve().parents[3]/'Saved/HighCitadel'
town=json.loads((out/'site.json').read_text())['village']
rx,ry,rz=np.array(town['profile']).T
def road(y):return float(np.interp(y,ry,rx))
def level(y):return float(np.interp(y,ry,rz))
stone,edge,oak,slate,plaster,glass,shut,iron,light,snow,canvas,fire,dark,far=range(14)
rng=random.Random(570)
V=[];F=[];K=[]
def mesh(name):
    name='SM_V_'+name
    only=os.environ.get('HC_ONLY')
    if only and name not in only.split(','):
        V.clear();F.clear();K.clear();return
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene;scene.unit_settings.system='METRIC'
    m=bpy.data.meshes.new(name)
    m.from_pydata(V,[],F)
    m.update()
    m.calc_loop_triangles()
    # Independent planar UV charts for every face with a guard band between materials.
    pos=np.asarray(V,dtype='d')
    uv=np.empty((len(m.loops),2),dtype='f')
    for f,tag in zip(m.polygons,K):
        a=np.argmax(np.abs(f.normal))
        v=pos[list(f.vertices)][:,[(a+1)%3,(a+2)%3]]
        size=np.ptp(v,axis=0)
        assert size.min()>1.e-5,(name,f.index,size)
        uv[list(f.loop_indices)]=(v-v.min(axis=0))*.78/size+np.array([tag+.11,.11])
    m.uv_layers.new(name='Surface').data.foreach_set('uv',uv.ravel())
    m.update()
    obj=bpy.data.objects.new(name,m);scene.collection.objects.link(obj)
    assert bpy.ops.export_scene.fbx(filepath=str(out/(name+'.fbx')),object_types={'MESH'},
        axis_forward='-Y',axis_up='Z',use_triangles=True,bake_anim=False,
        mesh_smooth_type='FACE',use_tspace=True,apply_scale_options='FBX_SCALE_UNITS')=={'FINISHED'}
    print(name,len(m.loop_triangles),flush=True)
    V.clear();F.clear();K.clear()

def frame(x=0,y=0,z=0,yaw=0):
    global X,Y,Z,C,S
    X,Y,Z=x,y,z
    C=cos(math.radians(yaw));S=sin(math.radians(yaw))
frame()
def pt(x,y,z):return (X+C*x+S*y,Y-S*x+C*y,Z+z)
def shape(verts,faces,k):
    i=len(V)
    V.extend(pt(*p) for p in verts)
    F.extend(tuple(i+t for t in f) for f in faces)
    K.extend([k]*len(faces))
def prism(profile,y,d,k):
    n=len(profile)
    shape([(u,y+side*d/2,v) for side in (-1,1) for u,v in profile],
          [tuple(range(n)),tuple(reversed(range(n,n*2)))]+
          [(i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n)],k)
def box(x,y,z,w,d,h,k=stone):
    l=x-w*.5;r=x+w*.5
    prism([(l,z),(r,z),(r,z+h),(l,z+h)],y,d,k)
def beam(x,z,a,b,y,w,d,k=oak):
    m=w*.5/hypot(a-x,b-z)
    u=(b-z)*m;v=(x-a)*m
    prism([(x+u,z+v),(a+u,b+v),(a-u,b-v),(x-u,z-v)],y,d,k)
def tube(x,y,z,r,t,h,k,n=10):
    shape([(x+cos(i*2*pi/n)*s,y+sin(i*2*pi/n)*s,z+f*h) for f,s in enumerate((r,t)) for i in range(n)],
          [tuple(reversed(range(n))),tuple(range(n,n*2))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],k)
def roof(w,d,z,h,g=slate):
    half=w/2
    prism([(-half,z),(half,z),(0,z+h)],0,d,plaster)
    for s in (-1,1):
        x=s*(half+.42)
        beam(x,z-.25,0,z+h+.21,0,.28,d+.84,g)
        for y in (-1,1):beam(x,z-.25,0,z+h+.21,y*(d/2+.48),.235,.2,oak)
        box(x,0,z-.42,.16,d+.78,.21,oak)
    for s in (-1,1):
        y=s*(d/2+.11)
        box(0,y,z-.08,w+.31,.21,.25,oak)
        box(0,y,z,.21,.21,h,oak)
        for u in (-1,1):
            beam(u*half*.74,z+.11,0,z+h*.79,y,.156,.19)
            box(u*half*.51,y,z,.153,.19,h*.45,oak)
    box(0,0,z+h+.27,.29,d+.97,.24,edge)
def window(x,y,z,w,h,lit=True):
    box(x,y-.013,z-.1,w+.27,.14,h+.26,dark)
    box(x,y-.108,z,w,.087,h,glass if lit else shut)
    for offset in [-.52,0,.52]:
        box(x+w*offset,y-.16,z-.09,.071,.087,h+.21,oak)
    for offset in [0,.7,1]:
        box(x,y-.161,z+h*offset,w+.14,.077,.069,oak)
    box(x,y-.175,z-.17,w+.45,.33,.14,edge)
    box(x,y-.162,z+h+.09,w+.37,.29,.13,oak)
def arch(x,y,z,r,rise,t,d,k=edge,n=17,fill=0):
    def coord(v,f):return (x+(r+f)*cos(v),z+(rise+f)*sin(v))
    for i in range(n):
        a=pi*(i+.012)/n;b=pi*(i+.988)/n
        e=t*(1.18 if i==n//2 else 1)
        prism([coord(a,0),coord(a,e),coord(b,e),coord(b,0)],y,d,k)
        if fill:
            a=pi*i/n;b=pi*(i+1)/n
            p=coord(a,.04);q=coord(b,.04)
            prism([q,p,(p[0],fill),(q[0],fill)],y,d-.38,stone)
def awning(x,y,z,w):
    for s in (-1,1):
        a=x+s*w*.45
        box(a,y-1.44,-.83,.121,.12,z+.3,oak)
    box(x,y-1.44,z-.68,w+.1,.13,.15,oak)
    for i in range(8):
        a=x+w*((i+.5)/8-.5)
        dip=.14*sin((i+.5)*pi/8)
        shape([(a+l*w/16,y+u,z+v-dip) for u,v in [(0,0),(-.71,-.41),(-1.6,-.55),(-1.6,-.79)] for l in (-1,1)],
          [(0,2,3,1),(2,4,5,3),(4,6,7,5)],canvas)
def facade(w,d,h,kit,sign,side):
    y=-d/2
    box(0,y,-1.37,w,.15,1.76,stone)
    box(0,y,.36,w+.16,.24,.15,edge)
    for i in (-1,1):
        for j in range(8):box(i*(w/2-.16),y,j*.396,.43 if j%2 else .64,.32,.36,edge)
    # Recessed arched door and fanlight.
    box(0,y-.089,-.63,1.55,.17,2.76,dark)
    box(0,y-.19,-.38,1.33,.07,2.57,oak)
    for j in range(7):box((j-3)*.17,y-.247,-.3,.016,.02,2.31,dark)
    for j in (.24,1.48):box(0,y-.27,j,1.2,.05,.092,iron)
    arch(0,y-.2,1.93,.74,.48,.19,.27,edge,11)
    for s in (-1,1):
        box(s*.84,y-.17,-.6,.21,.22,2.55,edge)
        window(s*w*.288,y-.085,.93,.82,1.21,rng.random()<.38)
    if kit==0:
        if side and sign==1:awning(-2,y,2.57,3.56)
        return
    y-=.28
    for z in (3.13,h-.24):
        box(0,y,z,w+.82,.37,.25,oak)
    for j in range(5):
        x=(j-2)*w*.25
        box(x,y,3.31,.18,.18,h-3.22,oak)
        box(x,y+.04,2.64,.23,.49,.58,oak)
    for s in [-1,1]:
        beam(s*w*.47,3.51,s*w*.286,h-.25,y,.14,.141)
    for j in (-1,0,1):
        window(j*w*.278,y-.03,3.96,1.16 if j else 1.49,min(1.95,h-4.4),rng.random()<.59)
    if kit in (2,4) and side and sign==-1:
        box(0,y-.61,3.06,w*.82,1.35,.23,oak)
        for f in (3.32,4.13):box(0,y-1.21,f,w*.82,.14,.116,oak)
        for i in range(23):box(w*.8*(i/22-.5),y-1.21,3.23,.064,.084,.96,oak)
        for i in (-1,1):
            box(i*w*.39,y-.61,4.13,.14,1.2,.12,oak)
            for j in range(3):box(i*w*.31,y-.24-j*.21,2.32+j*.24,.24,.55,.25,oak)
    if kit==3 and side:awning(0,y+.21,2.77,w*.63)
def cottage(kit):
    frame()
    h=3.32 if kit==0 else 6.6
    rise=2.66 if kit==0 else 3.75
    w=9;d=11
    box(0,0,-5.4,w,d,8.7,stone)
    if kit:box(0,0,3.22,w+.51,d+.51,h-3.22,plaster if kit!=3 else stone)
    if kit==4:
        frame(yaw=90)
        roof(d+.45,w+.04,h,rise)
        window(0,-w/2-.36,h+.51,1.39,1.62,True)
        frame()
    else:roof(w+.5,d+.05,h,rise)
    for s in [-1,1]:
        frame(yaw=0 if s==-1 else 180)
        facade(w,d,h,kit,s,False)
        if kit!=4:window(0,-d/2-.42,h+.45,1.08,1.23,kit!=0 and s==1)
        frame(yaw=90 if s==-1 else -90)
        facade(d,w,h,kit,s,True)
    frame()
    x=-2.24 if kit%2 else 2.17
    y=1.63-kit
    box(x,y,h,.98,1.04,rise+.56,stone)
    box(x,y,h+rise+.54,1.25,1.31,.22,edge)
    box(x,y,h+rise+.76,1.17,1.22,.085,snow)
    if kit==5:
        # The corner oriel belongs to the market house, so it goes with that plot.
        frame(yaw=-90)
        box(-4.08,-4.93,3.25,2.79,.85,2.66,oak)
        for u in (-4.89,-4.08,-3.27):
            window(u,-5.38,3.84,.61,1.71,True)
            beam(u-.26,3.12,u+.12,2.65,-4.83,.18,.48,oak)
        for z in (3.19,3.64,5.75):
            box(-4.08,-5.12,z,2.98,1.14,.15,oak)
        box(-4.08,-5.09,5.93,3.13,1.22,.16,slate)
        box(-4.08,-5.1,6.09,3.1,1.18,.088,snow)
    if kit in (1,3,5):
        for s in (-1,1):
            frame(s*3.17,1.7,h+.78,yaw=-90*s)
            box(0,0,-.72,1.98,2.24,1.91,plaster)
            roof(2,2.25,1.17,1.05)
            window(0,-1.21,-.02,.83,.91,False)
    frame()
    mesh('Plot'+str(kit))
for i in range(6):cottage(i)
# The passage is a single structure shared by 07, 08 and 09.
def gallery():
    for s in [-1,1]:
        x=6.74*s
        frame(x,0)
        box(0,0,-2,6.8,8,11.18,stone)
        for a in (-1,1):
            box(0,a*4,2.98,6.93,.84,.48,edge)
            for b in (-1,1):
                box(2.92*b,a*4,-1,.88,.88,10.1,stone)
                for z in [0,3.1,8.53]:
                    box(2.92*b,a*4,z-.33,1.25,1.19,.43,edge)
            box(0,a*4,5.55,.53,.19,1.5,dark)
            box(0,a*4.1,5.66,.21,.18,1.25,glass)
            box(0,a*4.2,7.06,1.1,.38,.22,edge)
        frame(x,0,0)
        box(0,0,8.94,5.64,9.51,3.51,plaster)
        roof(5.67,9.64,12.35,3.55)
        for side in (0,180):
            frame(x,0,0,side)
            window(0,-5.,9.94,1.4,1.34,False)
            for t in [-1,1]:
                box(t*2.68,-4.82,9.,.27,.31,3.48,oak)
                box(t*1.17,-4.85,9.,.2,.3,3.48,oak)
                beam(t*1.2,9.29,t*2.61,10.64,-4.87,.18,.22)
            box(0,-4.84,8.92,5.98,.44,.28,oak)
            box(0,-4.32,8.48,5.88,1.38,.45,slate)
        tube(0,0,16.03,.13,.026,.72,iron,6)
    frame()
    arch(0,0,4.21,3.37,2.9,.66,8.94,edge,21,8.92)
    for k in [-1,1]:
        for j in range(10):
            box(k*3.47,0,-.27+.45*j,.53,8.9,.452,stone)
        box(k*3.59,0,4.04,1.03,9.19,.34,edge)
        box(0,k*4.37,8.36,8.8,.35,.38,oak)
        box(0,k*4.38,9.65,8.8,.41,.19,oak)
        for j in [-3.55,-1.19,1.19,3.55]:
            box(j,k*4.3,8.54,.34,.58,3.09,oak)
            beam(j-.81,11.52,j,10.42,k*4.36,.16,.21)
        for j in range(-9,10):box(j*.41,k*4.38,8.73,.25,.24,.91,oak)
    box(0,0,8.62,8.53,9,.33,oak)
    frame(yaw=90)
    roof(8.67,8.74,11.44,1.72)
    frame()
    frame()
    # Inner timber rib and projecting imposts at the uphill mouth.
    for y in (3.76,4.38):
        arch(0,y,3.19,3.12,1.55,.29,.61,oak,21,7.4)
        box(0,y,4.92,6.65,.52,.26,oak)
        for s in (-1,1):
            box(s*3.18,y,3.5,.62,.7,.24,edge)
            box(s*3.22,y,3.72,.24,.61,1.46,oak)
    for j in range(-6,7):
        x=j*.49
        z=3.23+1.55*math.sqrt(max(0,1.-(x/3.12)**2))
        box(x,4.02,z,.51,.91,.42,oak)
    for s in (-1,1):
        box(s*3.29,3.08,-2,.39,3.15,5.59,stone)
        box(s*3.36,1.65,-2,.49,6.26,6.42,stone)
    mesh('Gallery')
gallery()

def brazier(x,y,z):
    tube(x,y,z+.11,.42,.52,.19,iron)
    tube(x,y,z+.27,.38,.492,.31,fire,13)
    for j in range(13):
        a=j*pi*2/13
        tube(x+.475*cos(a),y+.475*sin(a),z,.023,.047,1.02,iron,5)
        tube(x+.25*cos(a),y+.24*sin(a),z+.45,.135,.009,rng.uniform(.34,.93),fire,6)
    for f in (.47,.84):
        for j in range(13):
            a=j*2*pi/13;b=(j+1)*2*pi/13
            shape([(.514*cos(t)+x,.514*sin(t)+y,z+u) for t in (a,b) for u in (f,f+.052)],[(0,2,3,1)],iron)
def crate(x,y,z,s=.83):
    box(x,y,z,s,s,s,oak)
    for side in (-1,1):
        for u in (-1,1):box(x+s*u*.46,y+side*.51*s,z,.078,.11,s,edge)
        for u in (0,s-.075):box(x,y+s*side*.5,z+u,s,.11,.075,edge)
        beam(x-.41*s,z+.08,x+.41*s,z+s-.08,y+s*side*.52,.086,.1,edge)
def barrel(x,y,z):
    tube(x,y,z,.36,.416,.56,oak,14)
    tube(x,y,z+.56,.416,.36,.51,oak,14)
    for i in (.09,.38,.72,.96):
        r=.435-abs(.5-i)*.106
        tube(x,y,z+i,r,r,.065,iron,14)
    tube(x,y,z+1.07,.34,.31,.035,snow,14)
def outpost():
    for s in (-1,1):
        w=1.44 if s<0 else 2.78
        box(s*(1.84+w/2),0,-1.85,w,.85,7.45,stone)
        box(s*(1.84+w/2),0,5.6,w+.12,.98,.18,edge)
        for j in range(13):
            box(s*2.19,-.39,-.48+j*.469,.65+.088*(j%2),.8,.45,edge)
        box(s*2.25,-.38,3.36,.93,.95,.2,edge)
        box(s*2.21,-.31,5.55,.98,1.14,.23,edge)
        box(s*2.24,-1.18,-1.91,.36,1.86,1.08,stone)
        beam(s*2.24,0,s*2.24,.19,0,.42,1,edge)
        for j in range(4):
            box(s*2.24,-.68-.41*j,-1.22,.43,.48,1.21-.19*j,edge)
    arch(0,0,3.47,1.83,1.66,.29,1.28,edge,17,5.6)
    arch(0,-.31,3.47,1.73,1.62,.116,.91,slate,17)
    box(0,0,5.58,4.38,1.03,.27,edge)
    box(0,0,5.84,4.51,1.17,.1,snow)
    for j in range(4):
        box(0,-.62-j*.406,-1.75,4.16,.416,1.75-j*.2025,edge)
        box(0,-.82-j*.406,-.2025*j-.046,4.24,.083,.048,snow)
    # There is a real opening behind each leaf.
    for s in (-1,1):
        frame(1.8*s,-.39,0,44 if s>0 else 39)
        for j in range(8):
            f=-s*j*.228
            box(f,0,.09,.048,.082,3.34+j*.045,iron)
            tube(f,0,3.42+j*.045,.085,.006,.26,iron,5)
        for z in (.16,.62,1.5,3.25):box(-s*.8,0,z,1.67,.11,.134,iron)
    frame()
    # Uphill arch looks past the fire to the cathedral. Keep the street
    # entrance on the adjacent wall so this is the same room seen from 09.
    frame(-3.14,5.73,0,-90)
    arch(0,0,2.3,3.86,1.95,.29,.82,stone,27,6.1)
    arch(0,-.34,2.3,3.85,1.94,.164,.34,edge,27)
    for x,w in [(-2.08,4.41),(3.68,1.31)]:
        box(x,0,-1.36,w,.69,3.68,stone)
        box(x,0,2.31,w+.05,.74,.12,edge)
    for x in (-3.93,3.92):
        box(x,0,-1.3,.55,.97,4.49,stone)
        box(x,0,3.01,.78,1.16,.28,edge)
    for x in (.144,3.03):
        box(x,0,-1.3,.32,.85,4.01,edge)
        box(x,0,2.7,.4,.92,.115,stone)
    # Two gates stand open on the north landing.
    # Stagger the hinge barrels on opposite faces of the jambs.
    for hinge,side,jamb,angle in [(5.87,1,-2.77,-7),(8.66,-1,-3.14,-10)]:
        frame(jamb,hinge,0,angle)
        tube(0,0,.088,.052,.052,2.6,iron,8)
        for i in range(6):
            x=side*i*.192
            box(x,0,.055,.033,.048,2.61,iron)
            tube(x,0,2.64,.071,.005,.18,iron,4)
        for z in (.11,1.1,1.22,2.48):box(side*.475,0,z,1.035,.067,.076,iron)
    frame()
    box(-3.14,.73,-1.31,.82,1.78,7.06,stone)
    box(-2.86,1.58,-1.27,.67,.59,6.71,stone)
    for x in (.13,2.91):
        frame(x,5.68,0,-90)
        arch(0,0,2.8,3.86,2.0,.16,.265,stone,23,5.75)
    frame()
    # Ribbed barrel vault and a recessed paved floor.
    for i in range(26):
        a=pi*i/26;b=pi*(i+1)/26
        frame(.56,5.72,0,-90)
        prism([(r*cos(t),2.8+.55*r*sin(t)) for t,r in [(a,3.94),(a,4.17),(b,4.17),(b,3.94)]],0,7.28,stone)
    frame()
    for x in (4.38,):
        box(x,4.88,-1.3,.54,9.92,6.86,stone)
        for y in [1.1,5.82]:
            box(x,y,-.12,.98,.9,5.49,edge)
            box(x,y,3.29,1.26,1.16,.3,edge)
    box(.62,9.86,-1.4,7.4,.63,7.13,stone)
    box(-1.18,9.525,0,2.12,.19,2.81,dark)
    arch(-1.18,9.37,2.49,1.,.89,.25,.48,edge,13)
    for x in (-2.3,-.06):box(x,9.35,0,.26,.48,2.54,edge)
    box(.6,4.94,5.78,8.14,9.93,.36,slate)
    arch(.62,9.21,3.3,3.39,1.97,.27,.48,edge,21)
    box(.62,4.82,-1.29,8.01,10.58,1.29,15)
    box(-4.05,7.25,-1.,1.96,3.06,.985,15)
    for x in (-2.58,-1.96,-1.34):
        box(x,4.55,0,.095,.53,.4,oak)
    box(-1.96,4.55,.4,1.57,.5,.109,oak)
    box(-1.96,4.73,.51,1.56,.113,.32,oak)
    barrel(-1.64,9.04,.0)
    crate(-1.16,8.86,0,.57)
    barrel(1.19,9.05,0)
    for x,v,w in ((1.38,.68,.61),(2.08,.69,.72),(1.44,1.22,.54),(2.19,1.28,.55)):
        crate(x,v,0,w)
    frame(-2.53,2.29,0)
    tube(0,0,0,.36,.27,3.25,stone,10)
    for h in (.24,2.98,3.22):tube(0,0,h,.412,.403,.17,edge,10)
    frame()
    flame=len(V)
    brazier(-1.71,3.67,.01)
    for i in range(flame,len(V)):
        x,y,z=V[i]
        V[i]=(-1.71+(x+1.71)*.87,3.67+(y-3.67)*.87,z*.86)
    for x,y in ((-2.36,1.41),(3.39,6.67)):crate(x,y,0)
    crate(1.36,.62,.61,.49)
    crate(2.31,6.78,0,.62)
    crate(1.71,6.66,0,.56)
    crate(2.14,6.82,.62,.43)
    # Rolled blankets on the stowed gear.
    for x,y,z in [(1.51,1.19,.57),(2.2,1.21,.54),(1.7,6.71,.58)]:
        for i in range(12):
            a=i*2*pi/12;b=a+2*pi/12
            shape([(x+d,y+.157*cos(t),z+.157+.157*sin(t)) for t in (a,b) for d in (-.29,.29)],[(0,1,3,2)],canvas)
        for t in (-1,1):box(x+.25*t,y,z,.053,.315,.316,oak)
    barrel(3.49,.91,0)
    mesh('Refuge')
outpost()
def sconce(x,y,z):
    tube(x,y,z-.42,.23,.19,.12,iron,6)
    tube(x,y,z-.32,.15,.242,.529,light,6)
    for j in range(6):
        a=j*2*pi/6
        tube(x+.192*cos(a),y+.192*sin(a),z-.335,.019,.024,.59,iron,5)
    tube(x,y,z+.21,.297,.282,.092,iron,6)
    tube(x,y,z+.302,.3,.061,.196,iron,6)
    tube(x,y,z+.49,.049,.017,.137,iron,6)
def lamp():
    tube(0,0,-.29,.23,.14,.74,iron)
    tube(0,0,.39,.105,.048,2.55,iron)
    for z in (.12,.52,1.37,2.7):tube(0,0,z,.14,.134,.089,iron)
    sconce(0,0,3.24)
    mesh('Lamp')
lamp()
def port():
    # Passage bars and hoists, in outer gate coordinates.
    arch(0,-.09,5.09,3.54,1.78,.53,1.75,stone,31,9.61)
    arch(0,-.96,5.09,3.46,1.77,.142,.216,edge,31)
    for j in range(-7,8):
        x=j*.47
        box(x,.39,6.52,.107,.11,2.12,iron)
        tube(x,.39,6.24,.008,.097,.32,iron,4)
    for j in (6.88,7.5):box(0,.39,j,7.51,.16,.126,iron)
    for s in (-1,1):
        x=3.405*s
        for j in range(10):box(3.67*s,.25,-1+.65*j,.56,.89,.631,stone)
        box(3.64*s,.25,-.27,.86,1.07,.9,edge)
        box(3.64*s,.25,3.54,.84,1.07,.33,edge)
        box(x,-.83,3.36,.87,.092,.08,iron)
        beam(x,3.08,x-s*.42,3.37,-.83,.06,.083,iron)
        start=len(V)
        sconce(s*3.055,-.83,3.73)
        for i in range(start,len(V)):
            a,b,c=V[i]
            V[i]=(.745*a+.255*s*3.055,b,.758*c+.242*3.73)
        box(s*3.74,-2.63,-.07,.17,5.63,7.57,stone)
        # Winch barrel, retaining rings and catches turn across the passage.
        for u in (-1,1):
            box(s*3.54,-2.36+u*.47,-.17,.31,.23,2.69,oak)
        for i in range(7):
            x=s*(3.64-.106*i)
            r=.34 if 0<i<6 else .446
            n=18
            shape([(x+t,-2.36+r*cos(j*pi*2/n),2.28+r*sin(j*pi*2/n)) for t in (-.048,.048) for j in range(n)],
                  [tuple(reversed(range(n))),tuple(range(n,n*2))]+[(j,(j+1)%n,(j+1)%n+n,j+n) for j in range(n)],
                  iron if i in (0,6) else oak)
        box(s*3.,-2.36,2.19,.39,.18,.19,edge)
        tube(s*3.59,-2.13,-.11,.048,.048,5.65,iron)
        for j in range(33):tube(s*3.59,-2.13,j*.149,.07,.068,.089,oak,6)
        for j in (2.08,5.16):
            box(s*3.63,-2.1,j,.52,.54,.46,oak)
            for u in (-1,1):box(s*3.63+u*.225,-2.11,j-.052,.088,.62,.57,iron)
    crate(3.07,2.49,0,.67);barrel(-2.95,2.36,0)
    mesh('Portcullis')
port()
def switchback():
    # Cross sections interpolate in world Y, so each tread closes exactly on the
    # previous edge. The oblique middle flights have level treads even in the turn.
    frame()
    def section(lo,hi,z0,z1,t0,t1,mat):
        x,y,w=lo
        a,b,v=hi
        shape([(x-w,y,z0),(x+w,y,z0),(a+v,b,z1),(a-v,b,z1),
               (x-w,y,t0),(x+w,y,t0),(a+v,b,t1),(a-v,b,t1)],
              [(0,3,2,1),(4,5,6,7),(0,1,5,4),(2,3,7,6),(1,2,6,5),(3,0,4,7)],mat)
    def post(x,y,z,lamp):
        box(x,y,z-1,.62,.62,2.08,stone)
        box(x,y,z+1.06,.78,.78,.17,edge)
        box(x,y,z+1.23,.72,.72,.066,snow)
        if lamp:
            tube(x,y,z+1.23,.103,.057,1.86,iron)
            tube(x,y,z+1.24,.18,.106,.23,iron)
            sconce(x,y,z+3.43)
    stair=town['flights']
    section((-1.58,67.9,2.62),(-2.46,69.5,stair[0][3]),161.22,161.22,162.034,162.034,14)
    for idx,(a,b) in enumerate(zip(stair,stair[1:])):
        n=b[4] or 1
        def cross(f,side=0,w=0,extra=0):
            x,y,z,r=[p+(q-p)*f for p,q in zip(a[:4],b[:4])]
            r=max(r,2.16)
            return (x+side*(r+.19+extra),y,w if side else r)
        for j in range(n):
            top=a[2]+(b[2]-a[2])*(j+1)/n+.034
            p=cross(j/n);q=cross((j+1)/n)
            section(p,q,top-1.1,top-1.1,top,top,14)
            if b[4]:
                section(p,cross((j+.126)/n),top-.074,top-.074,top+.011,top+.011,edge)
                for s in (-1,1):
                    w=.19+.085*math.sin(j*2.62)
                    section(cross(j/n,s,w,-w-.19),cross((j+1)/n,s,w,-w-.19),top-.023,top-.023,top+.027,top+.027,snow)
        for s in (-1,1):
            if not b[4] and s==(-1 if idx in (1,5) else 1):continue
            low=a[2]+.84;high=b[2]+.84
            section(cross(0,s,.205),cross(1,s,.205),low-2.3,high-2.3,low,high,stone)
            section(cross(0,s,.247),cross(1,s,.247),low-.12,high-.12,low+.057,high+.057,edge)
            section(cross(0,s,.207),cross(1,s,.207),low+.047,high+.047,low+.095,high+.095,snow)
            if b[4] and n>10:
                px,py,_=cross(.5,s,.22)
                post(px,py,(a[2]+b[2])*.5,False)
    for i,(x,y,z,w,n) in enumerate(stair):
        w=max(w,2.16)
        for sign in (-1,1):
            post(x+sign*(w+.19),y,z,i in (4,6))
    # Keep the landing overlooking the lower yard and hold the uphill bank in stone.
    for x1,y1,x2,y2,z in [(-12.6,81.93,-2.34,81.93,168.52),
                       (-2.34,81.93,-3.66,92.16,168.52),
                       (4.84,82.16,13.19,82.16,167.41),
                       (4.84,82.16,4.84,90.53,167.41)]:
        length=hypot(x2-x1,y2-y1)
        frame((x1+x2)/2,(y1+y2)/2,z,math.degrees(math.atan2(y1-y2,x2-x1)))
        box(0,0,-7,length,.53,7.18,stone)
        box(0,0,.17,length,.65,.21,edge)
        box(0,0,.38,length,.57,.082,snow)
        for u in [-.46,0,.46]:
            post(length*u,0,0,False)
    frame()
    # Masonry around the upper landing and the narrow tradesmen's lane.
    for x in (-5.7,6.04):
        box(x,75.12,155,.43,13.11,7.28,stone)
        box(x,75.1,162.26,.6,13.15,.15,edge)
    for a,b,h in [(-12,-4.25,167.18),(3.92,12.6,167.06)]:
        box((a+b)/2,80.81,158,b-a,.61,h-158,stone)
        box((a+b)/2,80.81,h,b-a+.2,.71,.25,edge)
    for x,y in [(4.41,79.4),(5.23,79.27),(4.83,78.25),(-5.05,67.43)]:
        barrel(x,y,161.24 if x>0 else 162)
    for x,y,h in [(-4.69,76.42,163.4),(3.22,82,167.86),(4.19,82,167.86)]:
        post(x,y,h,False)
    frame()
    for x,y,w,z in ((-5.25,78.35,3.51,165.),(-4.78,80.16,4.36,165.98),
                    (4.24,79.3,1.65,165.17)):
        box(x,y,160,w,.62,z-160,stone)
        box(x,y,z,w+.15,.73,.18,edge)
        box(x,y,z+.17,w+.11,.68,.091,snow)
    for x in (-6.08,-3.54,4.21,5.58,8.57):
        post(x,80.8,167.13,False)
    mesh('TurnStairs')
switchback()
def street():
    for s in (-1,1):
        for j in range(127):
            y=-36+j*.725
            if s>0 and (30<y<38 or 40.1<y<43.05):continue
            if -29<y<-19:continue
            half=3.13+.53*math.exp(-((y-20)/8)**2)+.62*math.exp(-((y+13)/11)**2)
            x=road(y)+s*half
            angle=math.degrees(math.atan(road(y+.5)-road(y-.5)))
            frame(x,y,level(y),angle+90)
            dz=(level(y+.36)-level(y-.36))*.5
            beam(-.358,dz,.358,-dz,0,.23,.238,edge)
            if rng.random()<.63:beam(-.314,dz+.12,.34,.12-dz,0,.049,.206,snow)
    frame()
    # Low parapet around the outside of the cottage forecourt.
    for y in np.arange(-19.8,1.,.63):
        x=road(y)-3.56
        angle=math.degrees(math.atan(road(y+.5)-road(y-.5)))
        frame(x,y,level(y),angle)
        box(0,0,-.85,.47,.78,1.72,stone)
        box(0,0,.83,.56,.78,.15,edge)
        box(0,0,.98,.54,.75,.068,snow)
    frame()
    # Retaining walls follow the grade at the edge of the cottage and gallery plots.
    for a,b,h in [((-16,-12.4),(.92,-12.4),148.75),((.92,-12.4),(-1.27,-1.),148.75),
                  ((-18,-24.7),(-10.4,-24.7),146.21),((10.45,-22.42),(10.45,-16),146.52),
                  ((-26,-12.51),(-14.1,-12.51),152.88),((-13.34,-12.51),(-13.34,1.52),152.88),
                  ((5.91,43.16),(5.81,43.86),161.48),((8.38,33.12),(6.12,28.39),160.82),
                  ((11.18,44.45),(16.61,44.45),161.99),((16.61,44.45),(16.61,40.9),162.37),
                  ((-10.08,56.94),(-23.77,56.94),166.77),((10.08,56.94),(25,56.94),166.1)]:
        l=math.dist(a,b);n=math.ceil(l/2.73)
        frame((a[0]+b[0])/2,(a[1]+b[1])/2,h,math.degrees(math.atan2(a[1]-b[1],b[0]-a[0])))
        box(0,0,-6,l,.51,5.86,stone);box(0,0,-.19,l,.61,.19,edge);box(0,0,0,l,.53,.071,snow)
        for j in range(n+1):
            x=l*(j/n-.5)
            box(x,0,-5.54,.64,.78,5.69,stone)
            box(x,0,.13,.73,.89,.15,edge)
    frame()
    for s in (-1,1):
        for y in (18.1,19.05,36,45.2,-21.41):
            if s==1 and y==36:continue
            x=road(y)+s*4.58
            barrel(x,y,level(y)+.07)
    # A coal store set into the retaining wall beyond the hearth.
    sconce(12.71,43.77,161.44)
    frame(13.83,44.11,158.8)
    box(0,0,-.23,1.64,.19,2.26,dark)
    for j in range(9):
        box((j-4)*.17,-.11,-.12,.157,.096,2.1,oak)
    for s in [-1,1]:
        box(s*.88,-.13,-.17,.19,.25,2.19,edge)
    for h in (.4,1.66):box(0,-.16,h,1.61,.075,.109,iron)
    arch(0,-.16,1.98,.8,.47,.185,.29,edge,13)
    frame()
    # Store fronts stay outside the turning area for the hearth.
    for x,y in [(-4.42,18.23),(-3.62,18.07),(-4.39,19.08),(4.71,19.42),(4.68,20.2)]:
        crate(x,y,level(y)+.04,.72)
    crate(-4.38,18.31,level(18.23)+.76,.69)
    frame(5.38,23.32,level(23.32),88)
    awning(0,0,3.38,5.4)
    frame()
    for x,y in [(-.14,-16),(.8,-16.34),(1.07,-17.3),(9.53,-22.78),(-4.14,17.04),(4.91,27),(4.89,29.1),(4.81,38.56)]:
        crate(x,y,level(y))
    crate(-4.14,17.04,level(17.04)+.83,.74)
    # Smithy to the west and market awning to the east.
    frame(-3.9,22.66,level(22.66))
    box(-.52,0,-.47,1.38,1.36,1.23,stone)
    box(-.52,.41,.55,1.24,.6,3.22,stone)
    box(-.46,-.07,1.48,1.53,1.62,.21,iron)
    box(-.46,-.24,.78,.66,.56,.26,fire)
    for j in range(6):
        tube(-.72+j*.104,-.39,.99,.107,.014,.18+.32*abs(math.cos(2.1*j)),fire,6)
    for x in (-1.11,.11):box(x,-.18,.66,.24,1.16,.95,stone)
    frame(5.37,22.21,level(22.21),-13)
    awning(0,.83,2.98,2.85)
    barrel(.47,.16,0)
    brazier(-.84,-.12,.04)
    frame(0,0)
    mesh('Street')
street()

def cloud_bank():
    # Recess the cloud layer inside the north pass. The front and distant ridges
    # are actual geometry, so the same opening is visible from the whole street.
    frame()
    # Fog accumulates along the sightline to the sky. Ease the change in
    # depth across both ridges so it cannot draw a line above the pass.
    turns=np.linspace(-pi,pi,321)[:-1]
    def ramp(a,b,x):
        f=max(0,min(1,(x-a)/(b-a)))
        return f*f*(3-2*f)
    rings=24
    n=len(turns)
    for j in range(rings+1):
        t=pi*(j/rings-.5)*.99
        for i,a in enumerate(turns):
            # Let the village see the built cathedral across the chasm.
            # Its spire sits at radius 766 m in this flattened dome.
            r=352.5+ramp(-.385,.02,a)*ramp(.59,.356,a)*(443.+672.*ramp(.163,.087,a)-54*ramp(.124,.186,a)*ramp(.259,.21,a))
            # The cloud deck must clear the ledge and watchtower as well.
            r=max(r,536.+62.*cos(a))
            V.append((r*sin(a)*cos(t),r*cos(a)*cos(t),1.78*r*sin(t)))
            if j:
                v=(j-1)*n+i;w=(j-1)*n+(i+1)%n
                F.append((v,w,w+n,v+n));K.append(0)
    for j in [0,rings]:
        F.append(tuple(j*n+t for t in range(n)))
        K.append(0)
    mesh('NorthClouds')
cloud_bank()

# Upper courses of the existing destination. The origin is the nave at grade,
# the crossing tower is 21 metres aft, the two west towers 34 metres forward.
def spirework():
    frame()
    def turret(x,y,base,w,h,spire):
        box(x,y,base,w,w,h-base,far)
        for z in (base+1,h-.92,h-10):
            box(x,y,z,w*1.075,w*1.075,.97,stone)
        for s in (-1,1):
            for t in (-1,1):
                u=x+s*w*.457;v=y+t*w*.457
                box(u,v,base,w*.155,w*.155,h-base+2.25,far)
                tube(u,v,h+2.15,w*.135,.055,spire*.4,slate,6)
            for i in (-1,0,1):
                box(x+w*.23*i,y+s*w*.5,h-9.4,.123*w,.27,7.7,dark)
                box(x+s*w*.5,y+w*.23*i,h-9.4,.27,.123*w,7.7,dark)
        tube(x,y,h,w*.624,.079,spire,slate,8)
    # The crossing sits over the nave. The two ends of the transept are
    # joined to it, projecting west over the rock and east above the vault.
    turret(0,21,63,23.4,110,32)
    for s in (-1,1):
        for offset in (-9.,9.):
            turret(s*10.15,21+offset,57,3.99,111,10.)
    for side in (-1,1):
        x=side*25.
        box(x,11,44,28,21,22,far)
        box(x,11,65,28.4,22,2.25,stone)
        box(x,11,71,28.6,21.4,1.92,far)
        for i in range(7):
            xx=side*(13+4.15*i)
            box(xx,1.,45,1.39,1.9,28.6,far)
            box(xx,21.,45,1.39,1.9,28.6,far)
            if i%3==0:tube(xx,1.,73.5,1.41,.08,6.3,slate,5)
        turret(side*35.8,10.7,23,8.1,76,14.7)
        # Piers to bedrock to the west, to the throne hall vault to the east.
        if side<0:
            box(-35.8,10.7,-42,9.2,9.25,69,far)
            for y in (4,17):
                beam(-35.8,25,-10.,44,y,4.,3.66,far)
                beam(-35.8,41,-10.,54,y,2.,3.66,far)
        else:
            for y in (5,17):
                beam(13,33,36,47,y,2.23,2.41,far)
    # The east turret rises from the throne hall's east aisle roof (the hall is in throne_meshes.py).
    turret(55.1,7.24,13.5,7.6,54.7,16.1)
    arch(45.38,7.24,37,5.71,9.21,2.0,5.83,far,21,49.22)
    box(45.38,7.24,49.21,12.37,6.53,.94,stone)
    # A recessed window arcade breaks up the central block.
    for x in (-6.,-2.,2.,6.):
        box(x,9.17,78,2.13,.31,14,dark)
        arch(x,9.12,92,1.06,2,.23,.48,stone,9)
    for h in (66,74,94):
        box(0,21,h,24.65,24.65,1.58,stone)
    for x in (-12,12):
        turret(x,-34,44,6.4,71,14.2)
        for y in (-29,-1,29):
            turret(x*1.085,y,39,6.38,56,10.7)
        for z in (42,54):
            beam(x,-1+z,x*.57,z+19,17,1.64,2.21,far)
        for y in (-20,10):
            box(x,y,38,1.6,31,2,far)
            box(x,y,46,1.6,31,1.7,far)
            for j in (-10,-5,0,5,10):box(x,y+j,39.5,1.34,1.34,7,stone)
    for s in (-1,1):
        beam(0,58,s*11.4,43,-32.5,1.3,2.6,far)
        for y in (18,24):
            beam(s*8,78,s*13,51,y,1.85,2.21,far)
    mesh('Spirework')
spirework()

# Stairs, retaining walls and the iron screen follow the same centreline
# used to grade the Landscape. X cross sections leave the centre clear.
def terraces():
    frame()
    rail=[]
    def rail_run(p,q):
        rail.append((p,q))
    def pier(x,y,z,hh=1.29):
        box(x,y,z-2.38,.49,.48,hh+2.38,stone)
        box(x,y,z+hh-.056,.64,.63,.13,edge)
        box(x,y,z+hh+.073,.6,.6,.059,snow)
        box(x,y,z+.19,.55,.55,.13,edge)
    def steps(x0,y0,z0,x1,y1,z1,n,w):
        for j in range(n):
            t=(j+.5)/n
            x=x0+(x1-x0)*t;y=y0+(y1-y0)*t;z=z0+(z1-z0)*(j+1)/n+.045
            d=(y1-y0)/n
            box(x,y,z-1.25,2*w,d+.007,1.25,14)
            box(x,y-.45*d,z-.071,w*2,.072,.078,edge)
            for s in (-1,1):
                box(x+s*w,y,z-2.36,.47,d+.05,3.13,stone)
                box(x+s*w,y,z+.77,.54,d+.04,.15,edge)
                box(x+s*w,y,z+.91,.485,d+.01,.055,snow)
                box(x+s*(w-.36),y,z,.21+.09*sin(j*3.2),d,.014,snow)
                if j%15==0 or j==n-1:pier(x+s*w,y,z,1.06)
    for y,z,u in ((104,172,126),(136,182,158),(169,192,190)):
        steps(0,y,z,0,u,z+10,56,2.85)
        for s in (-1,1):
            for j in range(3):
                h=z+3.28*j
                box(s*4.05,y+3.56+7.1*j,h-4,.44,7.14,6.6,stone)
                box(s*4.05,y+3.56+7.1*j,h+2.6,.57,7.14,.21,edge)
    steps(3.68,203.3,202,2.92,205.6,203.06,6,2.45)
    for x,y,z,w in [(0,104,172,5.7),(0,136,182,5.7),(0,169,192,5.7),(3.68,203.3,202,4.7)]:
        box(x,y-.71,z-1.1,w,1.42,1.134,14)
    for x,y,z,w in [(0,126,182,5.7),(0,158,192,5.7),(0,190,202,5.7),(2.92,205.6,203.06,4.6)]:
        box(x,y+.98,z-1.1,w,1.96,1.14,14)
    # Approach parapets and gate posts.
    for s in (-1,1):
        a,b=(3.68+2.45*s,203.3),(5.46+2.45*s,197.5)
        angle=math.degrees(math.atan2(a[1]-b[1],b[0]-a[0]))
        frame((a[0]+b[0])/2,(a[1]+b[1])/2,202,angle)
        box(0,0,-3.1,6.2,.47,3.88,stone)
        box(0,0,.75,6.25,.51,.139,edge)
        box(0,0,.88,6.25,.49,.067,snow)
    frame()
    # Turn at the outside of the upper stair landing.
    wall=[(5.32,205.64,203.15),(4.44,210,203.32),(4.31,214,203.76),(4.52,217,204.47)]
    for x,y,z in town['exitroad'][6:]:
        wall.append((x+3.03,y,z))
    for p,q in zip(wall,wall[1:]):
        x,y,z=p;u,v,w=q
        n=math.ceil(math.dist(p,q)/3.69)
        for j in range(n):
            def at(t):return (x+(u-x)*t,y+(v-y)*t,z+(w-z)*t)
            a,b,c=at(j/n);i,l,h=at((j+1)/n)
            frame()
            pier(a,b,c,1.38 if j or y>206 else 1.66)
            rail_run((a,b,c),(i,l,h))
            frame((a+i)/2,(b+l)/2,(c+h)*.5,math.degrees(math.atan2(b-l,i-a)))
            r=hypot(i-a,l-b)*.5
            prism([(-r,-8.),(r,-8.),(r,(h-c)/2+.39),(-r,(c-h)/2+.39)],0,.48,stone)
            beam(-r,(c-h)/2+.41,r,(h-c)/2+.41,0,.13,.55,edge)
    frame()
    for x0,x1,y,z in [(-12,-4.16,80.79,167.38),(3.95,11.4,80.81,167.29),(-6.52,-3.91,92.21,168.9)]:
        rail_run((x0,y,z-.41),(x1,y,z-.41))
    for x,y,z in [(1.8,206.85,203.14),(-2.85,213.51,203.55),(-2.93,214.54,203.67),
                  (3.11,78.43,162.79),(-3.64,77.35,163.4)]:
        if x<0 or y<100:crate(x,y,z,.62)
    for x,y,z in [(-3.46,215.6,203.24),(-2.26,229.7,205.88)]:
        for k in range(3):
            box(x+.22*k,y,z-.84,1.64-.42*k,2.08,.87+.135*k,edge)
    mesh('CliffLane')
    for p,q in rail:
        x,y,z=p;u,v,w=q
        frame((x+u)/2,(y+v)/2,(z+w)*.5,math.degrees(math.atan2(y-v,u-x)))
        r=hypot(u-x,v-y)*.5
        n=math.ceil(r*9.1)
        for j in range(1,n):
            t=j/n
            a=r*(2*t-1);b=(w-z)*(t-.5)
            box(a,0,b+.43,.042,.061,.814,iron)
            tube(a,0,b+1.243,.069,.006,.153,iron,4)
        for v0 in (.57,1.08,1.205):beam(-r,(z-w)*.5+v0,r,(w-z)*.5+v0,0,.05,.072,iron)
    frame()
    mesh('Ironwork')
terraces()

def uplands():
    frame()
    g=np.fromfile(out/'HighCitadel.r16',dtype='<u2').reshape(2017,2017)*(1100./65536)
    def ground(x,y):return g[round(1008-1.008*y),round(1008+1.008*x)]
    rand=random.Random(5092)
    R=rand.uniform
    def fir(x,y,h,w):
        z=ground(x,y)
        tube(x,y,z-2.,h*.019,h*.002,h+2.,oak,6)
        lean=R(-.06,.06)*h
        for j in range(8):
            f=.18+.097*j
            a=R(0,6.28)
            width=(1.-f)*w
            ring=[];n=18
            for k in range(n):
                b=a+k*pi*2/n
                radius=width*R(.57,.73) if k%2 else width*R(.92,1.24)
                ring.append((x+f*lean+radius*cos(b),y+radius*sin(b),z+f*h+R(-.027,.023)*h))
            shape(ring+[(x+(f+.179)*lean,y,z+(f+.19)*h)],[(k,(k+1)%n,n) for k in range(n)],16)
    def rock(x,y,z,w,d,h):
        ring=[];faces=[];n=9
        lean=R(-.26,.26)
        for j,(f,size) in enumerate([(-1.06,.8),(-.25,1.),(.41,.92),(.88,.8),(1.,.54)]):
            for k in range(n):
                a=pi*2*k/n+.28+.05*j
                s=size*R(.74,1.13)
                ring.append((x+w*(s*cos(a)+f*lean),y+d*s*sin(a),z+h*(f+R(-.095,.095))))
                if j:
                    a0=(j-1)*n+k;b0=(j-1)*n+(k+1)%n
                    faces.append((a0,b0,b0+n,a0+n))
        faces.append(tuple(range(4*n,5*n)))
        shape(ring,faces,17)
    for _ in range(123):
        y=R(235,299)
        x=np.interp(y,[235,245,259,277,299],[4.3,7.19,1.45,6,17])-R(7.7,20.2)
        rock(x,y,ground(x,y)-1,R(1.48,3.84),R(2,5.4),R(3,12.6))
    for _ in range(79):
        y=R(232,275)
        x=61+6*sin(y*.089)+R(-6.,2.5)
        rock(x,y,ground(x,y)-3.,R(2.4,6.3),R(1.9,6.),R(4.8,11.))
    for _ in range(47):
        y=R(239,270);x=61+6*sin(y*.089)+R(1.,18.5)
        fir(x,y,R(5,17),R(1.38,3.65))
    for _ in range(31):
        y=R(257,321);x=R(26,41)
        fir(x,y,R(7,20),R(1.6,3.4))
    for _ in range(57):
        x=R(-95,-37);y=R(278,358)
        fir(x,y,R(5.25,13.2),R(1.48,2.96))
    for x,y in [(11.83,242.91),(12.7,244.7),(13.71,245.16),(11.58,250.5)]:
        fir(x,y,R(4.6,6.8),1.8)
    for _ in range(124):
        y=R(274,358)
        x=np.interp(y,[217,245,262,287,307,335,360],[54,39,34,50,65,74,78])+R(-6.6,4.3)
        rock(x,y,ground(x,y)-4,R(1.5,5),R(1.5,5.6),R(4,15))
    for _ in range(28):
        y=R(273,321)
        x=np.interp(y,[217,245,262,287,307,335,360],[54,39,34,50,65,74,78])+R(3,14.)
        fir(x,y,R(6.6,17),R(1.65,3.65))
    for _ in range(98):
        y=R(235,264)
        x=np.interp(y,[235,245,259,277],[4.3,7.19,1.45,6])+R(6.8,9.8)
        h=np.interp(y,[235,245,259,277],[208,210.88,216.38,225])
        rock(x,y,h-32,R(1.42,3.07),R(1.,3.25),R(14,19.6))
    for x in (62,107):
        box(x,450,115,5,10.4,158,stone)
        for j in range(24):
            rock(x+R(-6,5),450+R(-6,4),187,R(3.4,6.8),R(4,8),R(49,82))
    for x,y,h,w in [(42,248,14,3.8),(44.1,248.9,19,3.92),(42.5,252,11,3.2),(39.2,255,12.31,2.64),
                (44.5,258,9.21,2.5),(37,259,8.4,2.12)]:
        if x>43:fir(x,y,h,w)
    # Recessed footings for the bridge arch at the two cliff faces.
    for x in (66.4,104.6):
        box(x,450,150.,6.01,10.3,102.45,far)
        for j in range(9):
            rock(x+R(-3.3,3.3),450+R(-4.1,4.1),187,R(2.3,4.44),R(3.8,6.7),R(51,66))
    # Keep the blocks under the road leading up to the first new bend.
    for j in range(145):
        y=R(244,278)
        x,h=[float(np.interp(y,*np.array([(a[1],a[k]) for a in town['exitroad']]).T)) for k in (0,2)]
        rock(x+R(5.4,9.1),y,h-35,R(1.72,3.27),R(2.,3.91),R(19.,34.))
    # Broken pine shelves and rocky knuckles on the near shore.
    for j in range(59):
        y=R(236,264);x=R(32,42)+.27*(250-y)
        h=ground(x,y)
        rock(x,y,h-R(6.,11.),R(1.78,4.13),R(1.8,3.83),R(7.,12.))
    for j in range(13):
        y=R(231,252); x=R(48.8,54.3)
        fir(x,y,R(6.7,18.4),R(1.35,3.2))
    for x in [66.,105.2]:
        # Carry the haunches into masonry on both banks down to bedrock.
        for dx in (-1.,1.):
            box(x,450+dx*2.65,105,7.8,2.25,152,stone)
            box(x,450+dx*2.65,255,8.2,2.6,2.4,edge)
        for j in range(19):
            rock(x+R(-4,3),450+R(-5,4),180,R(2.8,6.),R(4.,8.),R(62,78))
    mesh('CragPines')
    bundle=dict(globals(),ground=ground,rock=rock,fir=fir)
    src=Path(__file__).with_name('crossing_meshes.py')
    exec(compile(src.read_text(),str(src),'exec'),bundle)
    src=Path(__file__).with_name('pass_meshes.py')
    if src.exists() and not globals().get("skip_pass",False):exec(compile(src.read_text(),str(src),'exec'),bundle)
uplands()
