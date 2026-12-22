"""Run with Blender in background. All design dimensions in metres, north = -UE Y."""
import bpy, math, random, struct, zlib, json
import numpy as np
from pathlib import Path
from math import sin,cos,pi,hypot,degrees,atan2
out=Path(__file__).resolve().parents[3]/'Saved/HighCitadel'
out.mkdir(parents=True,exist_ok=True)
rng=random.Random(719)
R=rng.uniform
def smooth(a,b,t):
    v=np.clip((t-a)/(b-a),0,1)
    return v*v*(3-2*v)
def mix(a,b,t):return a+(b-a)*t
def noise(x,y,s,seed=0):
    g=np.random.default_rng(seed).uniform(-1,1,(512,512)).astype('f')
    u=x/s+13.23; v=y/s+21.45
    i=np.floor(u).astype('i');j=np.floor(v).astype('i')
    a=smooth(0,1,u-i);b=smooth(0,1,v-j)
    return mix(mix(g[j%512,i%512],g[j%512,(i+1)%512],a),
               mix(g[(j+1)%512,i%512],g[(j+1)%512,(i+1)%512],a),b).astype('f')
def ranges(x,y):
    r=np.maximum(abs(x),abs(y))
    f=noise(x,y,230,14)
    h=120+180*smooth(-500,700,y)+f*90
    h+=smooth(240,780,abs(x)+100*f)*(270+220*f)*smooth(-720,150,y)
    h+=smooth(650,1000,y)*220
    h=mix(h,180+smooth(1100,3100,r)*(880+noise(x,y,750,10)*570),smooth(1000,1700,r))
    # distant valley opening beyond the overlook
    trough=abs(y-670+.073*(x-300)+f*49)
    h=mix(h,98+12*f+smooth(56,176,trough)*132,smooth(231,63,trough)*smooth(284,415,x))
    for a,b,w,d,z in [(-1190,1470,590,680,1280),(-1020,1490,410,580,1240),
        (-480,1250,510,680,1030),(-305,1410,390,420,1160),(610,1270,540,660,1140),
        (1040,965,520,320,990),(1400,280,580,290,880),(1730,80,420,490,940),
        (-1340,-440,690,800,740),(-810,-1830,710,610,650),(630,-1420,730,540,570)]:
        h=np.maximum(h,z-(z-100)*np.hypot((x-a)/w,(y-b)/d)**.85)
    rough=smooth(140,580,h)*.95+.05
    for k,s in enumerate([144,68,32,15,7,3,1.5]):
        h+=rough*(.42-abs(noise(x+.36*y,y-.3*x,s,k+43)))*s**.84*2.3
    # Low outer fells at the lake. The snowy horns stand behind the stack.
    low=smooth(-50,-620,y)*smooth(4500,1350,r)
    h=mix(h,68+(h-68)*.36,low)
    h=mix(h,91+(h-91)*.46,smooth(-100,-455,x)*smooth(1200,420,y)*smooth(3100,1300,r))
    return h
N=2017
axis=np.linspace(-1000,1000,N,dtype='f')
def grid(x0,x1,y0,y1):
    i,j=np.searchsorted(axis,[x0,x1]); k,l=np.searchsorted(axis,[y0,y1])
    return np.s_[N-l:N-k,i:j]
def xy(sl):return np.meshgrid(axis[sl[1]],axis[::-1][sl[0]])
X,Y=xy(np.s_[:,:])
H=ranges(X,Y)
n=noise(X,Y,62,19);m=noise(X,Y,18,7);q=noise(X,Y,5,8);p=noise(X,Y,2,2)
fine=q*1.4+m*4+p*.45
rug=24*n+fine*2
def blend(h,t):
    H[:]=mix(H,h,t)
def ellipse(x,y,w,d):return np.hypot((X-x)/w,(Y-y)/d)
# U-shaped river valley with high shoulders and a narrowing rock throat
delta=abs(X+47+20*np.sin(Y/57)+n*13)
base=133+Y*.145+n*9+fine*.65
blend(base+smooth(53,228,delta)*58,smooth(370,88,delta)*smooth(145,-55,Y))
wall=delta+4*m+q
cliff=smooth(58,94,wall)*smooth(-286,-137,Y)*smooth(143,8,Y)
blend(284+66*n+fine*3+smooth(90,205,delta)*68,cliff*smooth(355,186,delta))
# Moor and basin
lake=ellipse(-395,-660,318,221)+.035*n+.012*m+.006*q
blend(64+78*smooth(.97,1.91,lake)+n*13+fine*.6,smooth(2.38,1.03,lake)*smooth(-312,-505,Y))
blend(44+26*smooth(.74,1.09,lake)+fine*.28,smooth(1.2,1.04,lake))
blend(59+2*n+fine*.34,smooth(1.25,.78,ellipse(-305,-906,186,58)))
blend(53+4*n+fine*.3,smooth(1.09,.88,lake))
blend(111+16*n+fine*.6+Y*.017,smooth(1.22,.55,ellipse(37,-589,207,209)))
bluff=ellipse(-157,-618,86,101)+.07*m+.03*q
blend(101+5*n+fine,smooth(1.2,.86,bluff))
def peak(x,y,w,d,z,drop):
    radius=ellipse(x,y,w,d)+.09*m+.04*q+.012*p
    H[:]=np.maximum(H,z-drop*np.maximum(0,radius)**1.25+fine*1.4)
peak(-424,-677,31,25,108,54)
peak(-411,-677,21,21,102,52)
peak(-450,-690,14,10,76,21)
# village mesa, flanking crags, and a deep incised chasm
ridge=abs(X-6+12*n)
blend(272+Y*.26+rug*1.36,smooth(84,175,ridge)*smooth(415,231,ridge)*smooth(-100,60,Y)*smooth(690,365,Y))
blend(144+(Y+48)*.38+fine+n*9,smooth(129,72,ridge)*smooth(-95,-48,Y)*smooth(295,203,Y))
edge=35+12*np.sin(Y/25)+8*n+3*m+q
blend(238+(Y-214)*.32+rug*.27+smooth(25,62,edge-X)*(144+rug),
      smooth(130,60,abs(X-5))*smooth(192,260,Y)*smooth(564,477,Y))
east=151+19*n+6*m+q
blend(309+(Y-450)*.42+fine+smooth(225,295,X)*(188+rug),smooth(92,155,X)*smooth(301,432,Y)*smooth(623,551,Y)*smooth(406,286,X))
canyon=smooth(-7,14,X-edge)*smooth(-6,13,east-X)*smooth(74,193,Y)*smooth(598,476,Y)
blend(82+.11*Y+fine*2+12*n,canyon)
# North crown and separate bridge cleft
gap=abs(Y-615-9*n-3*m)
blend(122+fine*3+16*n,smooth(52,30,gap)*smooth(6,111,X)*smooth(450,322,X))
mesa=ellipse(218,721,85,88)+.06*n+.025*m+.01*q
blend(358+3*m+fine,smooth(1.32,.84,mesa))
blend(127+fine*3+12*n,smooth(.92,1.23,mesa)*smooth(2.25,1.44,mesa)*smooth(605,662,Y))
peak(185,789,49,52,608,273)
peak(157,769,29,38,538,236)
peak(211,803,29,31,564,232)
# Measured route centreline. Linear interpolation for rivers, shoulders and paths.
road=[(-310,-893,62),(-254,-880,63),(-198,-854,66),(-143,-814,70),(-92,-779,76),
(-66,-742,81),(-37,-711,89),(-47,-681,94),(-24,-653,101),(-11,-614,110),
(23,-579,120),(28,-546,123),(18,-500,118),(-5,-459,110),(-15,-412,105),(-21,-357,101),
(-10,-311,100),(-28,-259,107),(-14,-205,114),(-9,-169,119),(5,-131,126),(-4,-98,135),
(0,-68,142),(0,-46,145),(0,-33,145),(4,-12,149),(0,11,155),(0,42,160),
(0,63,162),(0,72,162),(0,94,172),(0,104,172),(0,126,182),(0,136,182),
(0,158,192),(0,169,192),(0,190,202),(0,208,202),(12,231,210),(17,251,216),
(6,277,225),(21,304,235),(11,328,243),(17,351,251),(10,372,259),(17,392,264),
(35,406,267),(49,420,271),(57,441,274),(57,450,274),(157,450,274),(169,450,274),
(207,469,289),(216,477,290),(181,493,303),(178,500,304),(221,518,320),
(227,527,321),(202,546,332),(206,556,333),(230,568,335),(230,581,335),
(230,647,335),(230,660,341),(230,681,341),(230,694,345),(230,724,345),(230,746,345)]
river=[(-193,-548,60),(-148,-477,68),(-84,-406,82),(-62,-353,91),(-44,-314,95),
(-64,-264,101),(-47,-199,107),(-54,-152,112),(-40,-111,117),(-54,-58,124),(-55,-10,130),
(-64,38,137),(-103,98,160),(-153,160,191),(-224,258,215)]
def stamp(points,width,bank,depth=0,skip=()):
    D=np.full_like(H,1e4); Z=np.zeros_like(H)
    for i,((x,y,z),(a,b,c)) in enumerate(zip(points,points[1:])):
        if i in skip:continue
        w=width+bank+2
        sl=grid(min(x,a)-w,max(x,a)+w,min(y,b)-w,max(y,b)+w)
        u=X[sl]-x;v=Y[sl]-y
        t=np.clip((u*(a-x)+v*(b-y))/((a-x)**2+(b-y)**2),0,1)
        d=np.hypot(u-t*(a-x),v-t*(b-y))
        Z[sl]=np.where(d<D[sl],mix(z,c,t),Z[sl]);D[sl]=np.minimum(D[sl],d)
    blend(Z-depth,smooth(width+bank,width,D))
    return D,Z
# River runs through the mountainside into the lake. Protect both banks.
D,B=stamp(river,15,18)
blend(B+4+fine*.35,smooth(24,12,D))
blend(B-2.8+q*.35,smooth(12,6,D+m+q*.4))
# Terraces cut into both sides of the climb
plots=[]
# Tie side streets to their own tier, keeping the frontages clear.
grade=np.interp(Y,[t[1] for t in road[:38]],[t[2] for t in road[:38]]).astype('f')
blend(grade+np.clip((abs(X)-20)*.31,0,14)+q*.2,
    smooth(83,56,abs(X))*smooth(-55,-29,Y)*smooth(234,212,Y))
blend(grade,smooth(13,8,abs(X))*smooth(-72,-36,Y)*smooth(219,209,Y))
# Alpine switchbacks on one projecting shoulder, with a valley on both sides.
alpine=274+(Y-450)*.53+fine*.6+smooth(215,300,X)*85
blend(alpine,smooth(125,161,X)*smooth(385,277,X)*smooth(413,443,Y)*smooth(598,555,Y))
blend(110+fine*2+n*20,smooth(108,130,X)*smooth(174,148,X)*smooth(449,484,Y)*smooth(601,547,Y))
blend(135+fine*2+12*n,smooth(61,114,X)*smooth(360,269,X)*smooth(551,587,Y)*smooth(661,635,Y))
blend(339+q*.4,smooth(139,184,X)*smooth(282,249,X)*smooth(638,653,Y)*smooth(700,672,Y))
def pad(x,y,w,d,z,fade=4):
    sl=grid(x-w/2-fade,x+w/2+fade,y-d/2-fade,y+d/2+fade)
    e=np.maximum(abs(X[sl]-x)-w/2,abs(Y[sl]-y)-d/2)
    H[sl]=mix(H[sl],z,smooth(fade,0,e))
for side in [-1,1]:
    for col in range(3):
        for j in range(15):
            y=-20+16*j+col*3
            if col==0 and side==1 and j in [3,4]:continue
            if col==0 and j in [5]:continue
            if side==1 and col==2 and j>=11:continue
            if side==-1 and col==2 and j<=4:continue
            if side==-1 and col==1 and j<=2:continue
            if j in [6,11] and col:continue
            x=side*(16+col*21+(3 if j<3 else 0))
            z=round(np.interp(y,[t[1] for t in road[:38]],[t[2] for t in road[:38]]))+col*6
            if side==1 and j>10 and col:z-=19
            pad(x,y,14,14,z,3)
            plots.append((x,y,float(z),side,col,j))
pad(0,-46,39,17,145)
pad(0,61,32,14,162)
pad(18,37,22,24,160)
pad(56,448,23,24,274,8)
pad(163,450,22,21,274,9)
pad(222,566,32,26,335,6)
pad(215,709,89,84,341,7)
pad(230,663,45,15,341,6)
pad(230,721,37,61,345,3)
# Preserve air below both long bridges.
skip=[i for i,(a,b) in enumerate(zip(road,road[1:])) if (a[1]==450 and a[0]==57) or a[1]==581]
d,zroad=stamp(road,4.25,5.25,skip=skip)
blend(zroad,smooth(18,5,d)*smooth(-210,-327,Y))
# Cut a shelf and a free drop for the cascade, to the left of the tower.
blend(332+(2*m+q),smooth(1.3,.78,ellipse(-18,411,28,37)))
blend(247+fine,smooth(-11,4,X)*smooth(40,17,X)*smooth(312,360,Y)*smooth(409,399,Y))
blend(267+q,smooth(1.24,.75,ellipse(6,408,44,19)))
blend(112+fine,smooth(40,52,X+q)*smooth(124,86,X)*smooth(31,12,abs(Y-405)))
# A narrow escarpment around the bends. The tower must clear the outer lip.
rim=np.interp(Y,[202,231,251,277,304,328,351,372,392,406],
              [0,12,17,6,21,11,17,10,17,35]).astype('f')
drop=smooth(4,10,X-rim+q*.6)*smooth(95,67,X)*smooth(193,241,Y)*smooth(410,389,Y)
blend(99+.1*Y+fine*2+n*13,drop)
blend(np.minimum(H,235+(Y-309)*.72+fine*.15),smooth(-11,1,X)*smooth(24,8,X)*smooth(324,343,Y)*smooth(398,380,Y))
blend(zroad,smooth(8,4.25,d))
# Keep the full width of the last bridge clear of the summit shoulder.
blend(np.minimum(H,334.65),smooth(9,4,abs(X-230))*smooth(625,634,Y)*smooth(648,643,Y))
blend(100+fine+n*6+smooth(52,150,abs(Y-685+.08*(X-260)))*140,
      smooth(262,354,X)*smooth(189,53,abs(Y-685+.08*(X-260)+n*25))*smooth(953,786,X))
# Roll the shoulder down toward the loch and taper the gorge from the broad low valley.
blend(np.minimum(H,84+fine*.45+5*n),smooth(1.22,.73,ellipse(-116,-591,93,64))*smooth(10,29,d))
blend(np.minimum(H,98+.00175*(X+47)**2+n*11+fine),smooth(-110,-325,Y)*smooth(-490,-380,Y)*smooth(390,72,abs(X))*smooth(9,32,d)*smooth(14,30,D))
blend(155+fine*2+14*n,smooth(258,269,X)*smooth(400,335,X)*smooth(606,655,Y)*smooth(790,721,Y))
pad(250,668,21,22,341,2)
blend(119+n*12+fine,smooth(245,261,X)*smooth(408,363,X)*smooth(676,687,Y)*smooth(768,720,Y))
blend(340+fine,smooth(18,9,abs(X-230))*smooth(753,761,Y)*smooth(823,784,Y))
# Do not bury the cliff road with the exit shoulder.
blend(zroad,smooth(10,5,d)*smooth(180,207,Y)*smooth(278,230,Y))
blend(334+fine*.35,smooth(5,-2,X)*smooth(-35,-24,X)*smooth(388,401,Y)*smooth(429,413,Y))
blend(270+q,smooth(-3,1,X)*smooth(11,7,X)*smooth(387,402,Y)*smooth(433,416,Y))
# Scour the north end of the chasm under the bridge deck.
blend(np.minimum(H,312+fine),smooth(95,141,X)*smooth(318,266,X)*smooth(581,592,Y)*smooth(650,638,Y))
blend(np.minimum(H,332+q),smooth(108,143,X)*smooth(290,242,X)*smooth(628,634,Y)*smooth(651,643,Y))
blend(zroad,smooth(6,4.25,d)*smooth(442,450,Y)*smooth(586,581,Y))
def stage(file):
    src=Path(__file__).with_name(file)
    exec(compile(src.read_text(encoding='utf-8-sig'),str(src),'exec'),globals())
stage('lake.py')
stage('valley.py')
stage('village_ground.py')
village,village_data=town(H,road,plots)
# Walkthrough 19: open the eastern valley below the overlook. The scatter further down
# chose its cells from `original`, so the random layout elsewhere stays the same.
eastern={}
exec(compile(Path(__file__).with_name('east_valley.py').read_text(encoding='utf-8-sig'),'east_valley.py','exec'),eastern)
H[:]=eastern['east'](X,Y,H)
H=np.clip(H,1,1099)
def png(name,a,depth):
    def chunk(t,b):return struct.pack('>I',len(b))+t+b+struct.pack('>I',zlib.crc32(t+b))
    raw=b''.join(b'\0'+row.tobytes() for row in a)
    (out/name).write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',N,N,depth,0,0,0,0))+chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b''))
encoded=np.rint(H*65536/1100)
png('HighCitadel.png',encoded.astype('>u2'),16)
encoded.astype('<u2').tofile(out/'HighCitadel.r16')
stage('surface.py')
trail=smooth(2.5,1.4,d+q*.46+p*.23)
trail=mix(trail,smooth(1.21,.51,d+q*.17+p*.095),smooth(-450,-530,Y))
trail=mix(trail,smooth(1.85,.69,d+q*.19+p*.13),smooth(-413,-383,Y)*smooth(-31,-52,Y))
lane_area=smooth(-171,-147,Y)*smooth(-30,-43,Y)*smooth(16,9,d)
# A linear distance ramp retains the centre of each rut after bilinear filtering.
lane_width=3.55+.65*smooth(-111,-95,Y)*smooth(-65,-83,Y)
trail=mix(trail,np.clip(1.-d/lane_width,0.,1.),lane_area)
mark_village(trail,village_data)
png('T_HighCitadel_Path.png',(trail*255).astype('u1'),8)
print('Landscape ready',flush=True)
def ground(x,y):
    return float(H[round((1000-y)*1.008),round((1000+x)*1.008)])

# Non-colliding scenery, kept separate by type for replacement.
verts=[];faces=[];meshes=[]
def export(name,smooth_faces=False):
    meshes.append(name)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.unit_settings.system='METRIC'
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    # Planar coordinates per face give the FBX importer a well-defined tangent
    # even for narrow needles, grass tips and near-vertical rock faces.
    framed=name in ('SM_Basalt','SM_LochPines','SM_RiverCliffs','SM_GorgeFir')
    if framed:
        prepare_surface(mesh,verts,name)
    elif len(meshes)>5:
        normals=np.empty(len(mesh.polygons)*3,dtype='f')
        mesh.polygons.foreach_get('normal',normals)
        axis_id=np.abs(normals.reshape(-1,3)).argmax(axis=1)
        starts=np.empty(len(mesh.polygons),dtype='i')
        mesh.polygons.foreach_get('loop_start',starts)
        loops=np.empty(len(mesh.loops),dtype='i')
        mesh.loops.foreach_get('vertex_index',loops)
        axis_id=np.repeat(axis_id,np.diff(np.append(starts,len(loops))))
        pos=np.array(verts,dtype='f')[loops]
        uv=np.take_along_axis(pos,(axis_id[:,None]+[1,2])%3,axis=1)
        uv-=np.repeat(uv[starts],np.diff(np.append(starts,len(loops))),axis=0)
        mesh.uv_layers.new(name='Surface').data.foreach_set('uv',uv.flatten())
        mesh.update()
    obj=bpy.data.objects.new(name,mesh);scene.collection.objects.link(obj)
    if smooth_faces:
        for f in mesh.polygons:f.use_smooth=True
    assert bpy.ops.export_scene.fbx(filepath=str(out/(name+'.fbx')),object_types={'MESH'},
        axis_forward='-Y',axis_up='Z',use_triangles=True,bake_anim=False,
        mesh_smooth_type='FACE',use_tspace=framed,apply_scale_options='FBX_SCALE_UNITS')=={'FINISHED'}
    print(name,len(verts),flush=True)
    verts.clear();faces.clear()
def join(a,b,num,loop=True):
    for i in range(num if loop else num-1):
        j=(i+1)%num
        faces.append((a+i,a+j,b+j,b+i))
# Outer ranges share the landscape boundary
def ring(n,r):
    t=np.arange(n)*2/n-1; w=np.ones(n)
    x=r*np.r_[t,w,-t,-w];y=r*np.r_[-w,t,w,-t]
    if r>1000:
        h=ranges(x,y)
        z=mix(h,horizon(x,y,h),np.maximum(smooth(-420,-550,y),smooth(1000,1280,r)))
        # Distant crest seen through the notch north of the market. Blend into the
        # existing range outside the Landscape so the entire playable rim is unchanged.
        if 1000<r<1340:
            grain=16*noise(x,y,31,571)+11*noise(x,y,12,202)
            cap=np.maximum.reduce([alt-np.hypot(ax*(x-cx+.17*(y-cy)),1.59*(y-cy))+grain
                for cx,cy,ax,alt in [(31,1136,2.26,731),(66,1115,1.77,825),
                                    (119,1155,1.73,801),(171,1120,1.9,710)]])
            coverage=smooth(1000,1080,y)*smooth(1340,1210,y)*smooth(-8,55,x)*smooth(283,163,x)
            z=mix(z,np.maximum(cap,z),coverage)
        z=eastern['east'](x,y,z)
    else:z=H[np.rint((1000-y)*1.008).astype(int),np.rint((1000+x)*1.008).astype(int)]
    return np.stack([x,y,z],axis=1).tolist()
prev=0
for num,r in [(2016,1000),(1008,1003),(504,1009),(252,1021)]+[(252,r) for r in range(1035,1730,20)]+[(126,r) for r in range(1740,4200,40)]+[(126,r) for r in range(4200,8401,120)]:
    b=len(verts); verts.extend(ring(num,r));n2=4*num
    if prev:
        stride=prev//n2
        for i in range(n2):
            l=b-prev+i*stride;j=b-prev+(i*stride+stride)%prev
            faces.append((l,b+i,b+(i+1)%n2))
            if stride==2:faces.append((l,b+(i+1)%n2,l+1))
            faces.append((l+stride-1,b+(i+1)%n2,j))
    prev=n2
export('SM_NorthernRanges',True)
def disk(x,y,z,w,h):
    k=len(verts)
    for i in range(96):
        a=2*pi*i/96
        verts.append((x+w*cos(a),y+h*sin(a),z))
    faces.append(tuple(range(k,k+96)))
disk(-395,-660,60,357,251)
# The lake on the floor of the eastern valley (east_valley.LAKE), seen from the overlook.
lx,ly=eastern['lake_centre']()
disk(lx,ly,eastern['LAKE'][4],eastern['LAKE'][2]+30,eastern['LAKE'][3]+30)
def ribbon(points,width):
    for i,(x,y,z) in enumerate(points):
        a,b,_=points[max(i-1,0)];c,e,_=points[min(i+1,len(points)-1)]
        s=width/hypot(e-b,c-a); k=len(verts)
        for sign in (-1,1):verts.append((x+sign*s*(e-b),y-sign*s*(c-a),z))
        if i:join(k-2,k,2,False)
ribbon(river[:3],12)
ribbon(river[12:],12)
ribbon([(88,140,97),(98,245,109),(95,370,123),(99,461,133),(114,519,139)],14)
export('SM_LochAndRiver',True)
# Use the same random state for scenery outside the ravine.
for _ in range(14*41*2):R(0,1)
# The upper falls feed the shelf pool. Water passes below the stone walk
# and goes over the outer lip in separate, overlapping ribbons.
stage('falls.py')
def rock(x,y,z,w,h,lean=0):
    count=rng.randint(5,8)
    angles=[(i+R(-.24,.24))*2*pi/count for i in range(count)]
    for j,(t,s) in enumerate([(-.3,1.12),(.34,1),(.85,.85),(1,.59)]):
        k=len(verts)
        for a in angles:
            f=R(.83,1.18)*w*s
            verts.append((x+cos(a)*f+t*lean,y+sin(a)*f*.77,z+h*(t+.081*cos(a)+R(-.045,.045))))
        if j:join(k-count,k,count)
    faces.append(tuple(range(k,k+count)))
# Tilted basalt ribs flank the ruined arches in the two opposed views.
for a,b,size in [(6,-654,14),(34,-624,10),(-62,-563,13),(-393,-679,10),(-421,-675,9)]:
    for j in range(17):
        x=a+R(-9,9); y=b+R(-7,7);h=size*R(.44,1.05)
        rock(x,y,ground(x,y)-2,R(1,3.8),h,h*(.65 if a>-100 else .14))
verts.clear();faces.clear() # Moor outcrops replaced by jointed columns
gy,gx=np.gradient(original);slope=np.hypot(gx,gy)
cells=np.argwhere((slope>1.25)&(before_valley_d>15)&(D>17)&(Y>-390)&(X>-535)&(X<535)&(Y<885))
for i,j in np.random.default_rng(76).permutation(cells)[:2550]:
    x=float(axis[j]);y=-float(axis[i]);z=float(H[i,j])
    if -34<x<45 and 225<=y<280:continue
    if -65<x<72 and -59<y<225 or -13<x<67 and 382<y<427 or 161<x<272 and 641<y<755:continue
    if 39<x<172 and 429<y<466 or 125<x<274 and 440<y<665 or -24<x<65 and 207<y<412:continue
    w=R(2,10)
    nv,nf=len(verts),len(faces)
    rock(x,y,z-w*2,w,w*R(2,4.4),w*.21)
    # Keep basalt attached to the ridges above the village. Exposed pillars used to
    # project through the summit and remain visible in front of the low cloud bank.
    if (-182<x<156 and 195<y<386) or (-178<x<12 and 386<=y<560) or (75<x<163 and -4<y<195):
        limit=max(1.1,min(4.,w*.47))
        offset=min(0.,z+limit-max(p[2] for p in verts[nv:]))
        for k in range(nv,len(verts)):
            px,py,pz=verts[k]
            verts[k]=(px,py,pz+offset)
    if (-410<y<-24 and -225<x<185) or (-24<=y<103 and -128<x<-27):del verts[nv:];del faces[nf:]
for i,j in np.random.default_rng(27).permutation(np.argwhere((old_d>5.5)&(old_d<32)&(Y<-75)&(original>60)))[:950]:
    w=R(.13,1.55)
    nv,nf=len(verts),len(faces)
    rock(float(axis[j]),-float(axis[i]),float(H[i,j])-.4*w,w,w*R(.6,1.34))
    if -float(axis[i])<=-420 or (-410<-float(axis[i])<-24 and -225<float(axis[j])<185):del verts[nv:];del faces[nf:]
export('SM_Basalt')
for _ in range(24200):
    x=R(-940,940);y=R(-957,841);i=round((1000-y)*1.008);j=round((x+1000)*1.008)
    z=float(original[i,j])
    if old_d[i,j]<12 or D[i,j]<13 or z<65 or z>R(242,402) or slope[i,j]>.82:continue
    if (-94<x<95 and -78<y<250) or (x>145 and y>435 and x<312):continue
    if (y<-390 and x>-181 and x<305) or (-60<x<160 and y>250):continue
    if n[i,j]+m[i,j]*.6<.02:continue
    h=R(5,18); w=h*R(.105,.172)
    if y<-420 or (-413<y<-22 and -232<x<188) or (x<-174 and y<476 and ((i+j)%3!=0 or before_valley[i,j]>130)):
        for _ in range(18):R(-1,.3)
        continue
    z=float(H[i,j])
    for t,scale in [(0,1),(.29,.83),(.55,.59)]:
        k=len(verts)
        for j in range(6):
            a=j*pi/3+t*2
            verts.append((x+w*cos(a)*scale,y+w*sin(a)*scale,z+h*t+R(-1,.3)))
        verts.append((x,y,z+h*(t+.55*scale+.14)))
        for j in range(6):faces.append((k+j,k+(j+1)%6,k+6))
export('SM_PineBelts')
stage('lake_meshes.py')
stage('reflect.py')
stage('valley_meshes.py')
(out/'site.json').write_text(json.dumps(dict(road=road,plots=plots,meshes=meshes,village=village)))
stage('village_meshes.py')

