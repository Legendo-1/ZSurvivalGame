"""Walkthrough 04 to 06 in metres (x east, y north, z elevation): the highland road into the
snowy river valley (04), the gorge road to the outer gate (05) and the outer gate (06).
Blender, after bake.py:  blender -b --factory-startup --python gate_meshes.py
Reads HighCitadel.r16, valley.py (road and river), SM_GorgeFir.fbx (tree sites) and
SM_RiverCliffs.fbx. Writes to Saved/HighCitadel:
  SM_RG_Gate     gatehouse, viaduct and link deck, guard hut, lamp pillars, road posts and
                 spiked barricades (collision)
  SM_RG_Iron     portcullis, winch drums, pulleys and chains, lanterns, railings (no collision)
  SM_RG_Glow     lit window panes and lantern glass (no collision)
  SM_RG_Timber   hoist beams, the split-rail fence of view 04 and the signposts (no collision)
  SM_RG_Firs     the valley firs on the sites of SM_GorgeFir: card-branch firs near the
                 cameras, layered snowy firs further off (no collision)
  SM_RG_Cliffs   the SM_RiverCliffs crags with metre UVs and snow on their ledges (no collision)
  SM_RG_Stones   river boulders, mossy erratics (04) and snow-capped boulders (05, 06)
  SM_RG_Plants   tussocks, heather, frosted grass and bare shrubs (no collision)
  SM_RG_Mist     mist banks and low cloud for views 04 to 06 (no collision)
  rivergate_lights.json
Every mesh has named material slots (MATS); rivergate.py gives each slot its material.
UVs are metres, box projected per face from ORIGIN; the materials set the texture size.
Vertex colour (surfaces): R snow, G wetness, B moss. Plants: R tip, G dry, B tint.
Firs: R snow. Mist: R density, G brightness, B the view the card was set for."""
import bpy, json, math, random, ast
import numpy as np
from math import sin, cos, pi, hypot, radians, atan2
from pathlib import Path
here=Path(__file__).resolve().parent
out=here.parents[2]/'Saved/HighCitadel'
HM=np.fromfile(out/'HighCitadel.r16','<u2').reshape(2017,-1).astype('d')*1100/65536
def ground(x,y):
    c=min(2015.,max(0.,(1000+x)*1.008));r=min(2015.,max(0.,(1000-y)*1.008))
    i=int(c);j=int(r);fx=c-i;fy=r-j
    return float(HM[j,i]*(1-fx)*(1-fy)+HM[j,i+1]*fx*(1-fy)+HM[j+1,i]*(1-fx)*fy+HM[j+1,i+1]*fx*fy)
# The road and the river as valley.py lays them out.
_tree=ast.parse((here/'valley.py').read_text(encoding='utf-8-sig'))
_vals={n.targets[0].id:ast.literal_eval(n.value) for n in _tree.body
       if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id in ('approach','channel')}
_rw=next(n for n in _tree.body if isinstance(n,ast.FunctionDef) and n.name=='river_width').body[0].value
RW_Y,RW_W=(ast.literal_eval(a) for a in _rw.args[1:3])
APPROACH=np.array(_vals['approach'],float);CHANNEL=np.array(_vals['channel'],float)
def road_x(y):return float(np.interp(y,APPROACH[:,1],APPROACH[:,0]))
def road_z(y):return float(np.interp(y,APPROACH[:,1],APPROACH[:,2]))
def axis_x(y):return float(np.interp(y,CHANNEL[:,1],CHANNEL[:,0]))
def water(y):return float(np.interp(y,CHANNEL[:,1],CHANNEL[:,2]))
def width(y):return float(np.interp(y,RW_Y,RW_W))
def river_dist(x,y):return abs(x-axis_x(y))-width(y)
SITE=json.loads((out/'site.json').read_text())
ROAD=np.array([p[:2] for p in SITE['road'] if -430<p[1]<-20],float)
def path_dist(x,y):
    x=np.atleast_1d(np.asarray(x,float));y=np.atleast_1d(np.asarray(y,float))
    best=np.full(x.shape,1e9)
    for a,b in zip(ROAD[:-1],ROAD[1:]):
        d=b-a;l2=d@d+1e-9
        t=np.clip(((x-a[0])*d[0]+(y-a[1])*d[1])/l2,0,1)
        best=np.minimum(best,np.hypot(x-a[0]-t*d[0],y-a[1]-t*d[1]))
    return best
def pd(x,y):return float(path_dist(x,y)[0])
CAM={'04':(-21.5,-357,104.35),'05':(-8.35,-150,125.7),'06':(-3.6,-101,136.15)}
AZ={'04':-.6,'05':-3.25,'06':-7.5};FOV={'04':71,'05':77,'06':70}
def in_view(key,x,y,margin=8.):
    cx,cy,_=CAM[key];h=math.degrees(atan2(x-cx,y-cy))
    return abs((h-AZ[key]+180)%360-180)<FOV[key]/2+margin
def cam_dist(key,x,y):cx,cy,_=CAM[key];return hypot(x-cx,y-cy)
MATS=['Wall','Ashlar','Dressed','Slate','Shingle','Planks','Timber','Wood','Iron','Glow','Floor',
      'Rock','Boulder','Needle','Fir','Bark','Grass','Heather','Twig','Mist']
ORIGIN=np.array([0.,-100.,140.])
X=np.array([1.,0,0]);Y=np.array([0,1.,0]);Z=np.array([0,0,1.])
LIGHTS=[]
def light(name,x,y,z,intensity,radius,color=(1.,.5,.2),shadows=False):
    LIGHTS.append(dict(name=name,pos=[round(x,3),round(y,3),round(z,3)],intensity=intensity,radius=radius,color=list(color),shadows=shadows))
def smooth01(v,a,b):
    t=min(1.,max(0.,(v-a)/(b-a)));return t*t*(3-2*t)

# ---------------------------------------------------------------- mesh kit
class Part:
    def __init__(s,name):s.name=name;s.V=[];s.C=[];s.F=[];s.M=[];s.S=[];s.UV=[];s.E=[]
PARTS={};cur=None;EXT=True;XF=None
def part(name,ext=True):
    global cur,EXT
    cur=PARTS.setdefault(name,Part(name));EXT=ext
def newell(P):
    n=np.zeros(3)
    for a,b in zip(P,P[1:]+P[:1]):
        n+=((a[1]-b[1])*(a[2]+b[2]),(a[2]-b[2])*(a[0]+b[0]),(a[0]-b[0])*(a[1]+b[1]))
    return n
def face(P,mat,out=None,uv=None,smooth=False,col=None):
    P=[np.asarray(p,float) for p in P]
    cols=col if isinstance(col,list) else [col]*len(P)
    if out is not None and np.dot(newell(P),np.asarray(out,float))<0:
        P=P[::-1];cols=cols[::-1]
        if uv is not None:uv=uv[::-1]
    if XF is not None:P=[np.array(XF(*p)) for p in P]
    i=len(cur.V);cur.V.extend(tuple(p) for p in P);cur.C.extend(cols)
    cur.F.append(tuple(range(i,i+len(P))));cur.M.append(mat);cur.S.append(smooth);cur.UV.append(uv);cur.E.append(EXT)
def grid(P,mat,smooth=True,closed=False,ref=None,out=None,uvp=None,col=None):
    P=np.asarray(P,float);nu,nw=P.shape[:2]
    quads=[(a,(a+1)%nu,b) for a in range(nu if closed else nu-1) for b in range(nw-1)]
    flip=False
    if out is not None or ref is not None:
        score=0.
        for a,a1,b in quads:
            q=[P[a,b],P[a1,b],P[a1,b+1],P[a,b+1]]
            o=np.mean(q,0)-np.mean([ref[a,b],ref[a1,b],ref[a1,b+1],ref[a,b+1]],0) if ref is not None else out
            score+=np.dot(newell(q),o)
        flip=score<0
    Q=P.reshape(-1,3)
    if XF is not None:Q=np.array([XF(*p) for p in Q])
    i0=len(cur.V);cur.V.extend(map(tuple,Q))
    cols=np.asarray(col,float).reshape(-1,3) if col is not None and np.ndim(col)>1 else None
    cur.C.extend([tuple(c) for c in cols] if cols is not None else [col]*(nu*nw))
    for a,a1,b in quads:
        q=[i0+a*nw+b,i0+a1*nw+b,i0+a1*nw+b+1,i0+a*nw+b+1]
        uv=None
        if uvp is not None:uv=[tuple(uvp[a,b]),tuple(uvp[a1,b]),tuple(uvp[a1,b+1]),tuple(uvp[a,b+1])]
        if flip:
            q=q[::-1]
            if uv:uv=uv[::-1]
        cur.F.append(tuple(q));cur.M.append(mat);cur.S.append(smooth);cur.UV.append(uv);cur.E.append(EXT)
def ccw2(prof):
    prof=[tuple(map(float,q)) for q in prof]
    a=sum(p[0]*q[1]-q[0]*p[1] for p,q in zip(prof,prof[1:]+prof[:1]))
    return prof if a>0 else prof[::-1]
def extrude(prof,o,ex,ey,ez,z0,z1,mat,caps=(1,1),col=None):
    prof=ccw2(prof);o,ex,ey,ez=(np.asarray(v,float) for v in (o,ex,ey,ez))
    def P(u,v,z):return o+u*ex+v*ey+z*ez
    n=len(prof)
    for k in range(n):
        (u0,v0),(u1,v1)=prof[k],prof[(k+1)%n]
        face([P(u0,v0,z0),P(u1,v1,z0),P(u1,v1,z1),P(u0,v0,z1)],mat,(v1-v0)*ex-(u1-u0)*ey,col=col)
    if caps[1]:face([P(u,v,z1) for u,v in prof],mat,ez,col=col)
    if caps[0]:face([P(u,v,z0) for u,v in prof],mat,-ez,col=col)
def box(x0,x1,y0,y1,z0,z1,mat='Wall',bottom=False,col=None):
    extrude([(x0,y0),(x1,y0),(x1,y1),(x0,y1)],(0,0,0),X,Y,Z,z0,z1,mat,(bottom,1),col)
def boxc(x,y,w,d,z0,z1,mat='Wall',yaw=0.,bottom=False,col=None):
    c,s=cos(radians(yaw)),sin(radians(yaw))
    extrude([(-w/2,-d/2),(w/2,-d/2),(w/2,d/2),(-w/2,d/2)],(x,y,0),(c,s,0),(-s,c,0),Z,z0,z1,mat,(bottom,1),col)
def cyl(x,y,z0,z1,r0,r1=None,mat='Wall',n=12,caps=(0,1),smooth=True,rot=0.,col=None):
    r1=r0 if r1 is None else r1
    th=np.linspace(0,2*pi,n,endpoint=False)+rot
    def ring(r,z):return np.stack([x+r*np.cos(th),y+r*np.sin(th),np.full(n,z)],1)
    P=np.stack([ring(r0,z0),ring(r1,z1)],1)
    ref=np.zeros_like(P);ref[:,0]=(x,y,z0);ref[:,1]=(x,y,z1)
    grid(P,mat,smooth,True,ref=ref,col=col)
    if caps[1] and r1>1e-4:face(list(P[:,1]),mat,Z,col=col)
    if caps[0] and r0>1e-4:face(list(P[:,0]),mat,-Z,col=col)
def tube(p,q,r,mat='Iron',n=6,caps=True,r2=None,col=None):
    p=np.asarray(p,float);q=np.asarray(q,float);d=q-p;L=np.linalg.norm(d)
    if L<1e-4:return
    d/=L;a=np.cross(d,Z if abs(d[2])<.9 else X);a/=np.linalg.norm(a);b=np.cross(d,a)
    r2=r if r2 is None else r2
    th=np.linspace(0,2*pi,n,endpoint=False)
    P=np.stack([np.array([p+r*(cos(t)*a+sin(t)*b) for t in th]),np.array([q+r2*(cos(t)*a+sin(t)*b) for t in th])],1)
    ref=np.stack([np.repeat(p[None],n,0),np.repeat(q[None],n,0)],1)
    grid(P,mat,True,True,ref=ref,col=col)
    if caps:
        face(list(P[:,0]),mat,-d,col=col)
        if r2>1e-4:face(list(P[:,1]),mat,d,col=col)
def bar(p,q,w,h,mat='Iron',col=None):
    p=np.asarray(p,float);q=np.asarray(q,float);d=q-p;L=np.linalg.norm(d)
    if L<1e-4:return
    d/=L;a=np.cross(d,Z if abs(d[2])<.95 else X);a/=np.linalg.norm(a);b=np.cross(a,d)
    extrude([(-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2)],p,a,b,d,0.,L,mat,col=col)
def frame(d):
    d=np.asarray(d,float);d=d/np.linalg.norm(d)
    a=np.cross(d,Z if abs(d[2])<.9 else X);a/=np.linalg.norm(a);b=np.cross(d,a)
    return a,b
def ptube(path,radii,mat,n=6,col=None,noise=0.,rng=None,caps=(True,True),smooth=True):
    """Tube along a polyline with per-point radii."""
    path=np.asarray(path,float);m=len(path)
    t=np.gradient(path,axis=0);t/=np.linalg.norm(t,axis=1)[:,None]
    a,b=frame(t[0]);rings=[]
    for i in range(m):
        a=a-np.dot(a,t[i])*t[i];a/=np.linalg.norm(a);b=np.cross(t[i],a)
        ring=[]
        for k in range(n):
            th=2*pi*k/n;r=radii[i]*(1+(rng.uniform(-noise,noise) if rng else 0.))
            ring.append(path[i]+r*(cos(th)*a+sin(th)*b))
        rings.append(ring)
    P=np.array(rings);ref=np.repeat(path[:,None,:],n,1)
    grid(P,mat,smooth,True,ref=ref,col=col)
    if caps[0]:face(list(P[0])[::-1],mat,-t[0],col=col)
    if caps[1]:face(list(P[-1]),mat,t[-1],col=col)
def arch2d(a,rise,n=12):
    """(x, h) from (-a, 0) over (0, rise) to (a, 0): pointed if rise>a, round if rise==a, else segmental."""
    k=n//2
    if rise<=1e-6:return [(-a+2*a*i/n,0.) for i in range(n+1)]
    if rise>=a:
        Rr=(a*a+rise*rise)/(2*a);cx=Rr-a
        top=math.acos(min(1.,max(-1.,-cx/Rr)))
        L=[(cx+Rr*cos(f),Rr*sin(f)) for f in np.linspace(pi,top,k+1)]
    else:
        Rr=(a*a+rise*rise)/(2*rise);cz=rise-Rr
        f0=math.atan2(-cz,-a)
        L=[(Rr*cos(f),cz+Rr*sin(f)) for f in np.linspace(f0,pi/2,k+1)]
    L[0]=(-a,0.);L[-1]=(0.,rise)
    return L+[(-x,z) for x,z in L[-2::-1]]
def sweep(path,prof,side,mat='Ashlar',caps=True,closed=False,smooth=True,down_at=None):
    path=np.asarray(path,float);n=len(path)
    t=(np.roll(path,-1,0)-np.roll(path,1,0)) if closed else np.gradient(path,axis=0)
    t/=np.linalg.norm(t,axis=1)[:,None]
    side=np.asarray(side,float)
    S=side[None,:]-np.sum(t*side[None,:],1)[:,None]*t;S/=np.linalg.norm(S,axis=1)[:,None]
    N=np.cross(t,S)
    i=n//2 if down_at is None else down_at
    if N[i,2]>0:S=-S;N=-N
    ca,cb=np.mean([p[0] for p in prof]),np.mean([p[1] for p in prof])
    ref1=path+ca*S+cb*N;ref=np.stack([ref1,ref1],1)
    m=len(prof)
    for k in range(m):
        (a0,b0),(a1,b1)=prof[k],prof[(k+1)%m]
        grid(np.stack([path+a0*S+b0*N,path+a1*S+b1*N],1),mat,smooth,closed,ref=ref)
    if caps and not closed:
        face([path[0]+a*S[0]+b*N[0] for a,b in prof],mat,-t[0])
        face([path[-1]+a*S[-1]+b*N[-1] for a,b in prof],mat,t[-1])
def awall(p0,p1,t0,t1,z0,z1,ops=(),mat='Wall',ends=(1,1),top=True,jamb=None,n=14):
    """Wall along p0->p1 between offsets t0<t1 along its left normal, with openings
    (c, a, sill, spring, rise); c is measured from p0 along the wall."""
    p0=np.asarray(p0,float);p1=np.asarray(p1,float);L=np.linalg.norm(p1-p0);d=(p1-p0)/L;m=np.array([-d[1],d[0]])
    D=np.array([*d,0.]);M=np.array([*m,0.])
    def P(s,t,z):xy=p0+d*s+m*t;return (xy[0],xy[1],z)
    ops=sorted(ops)
    cuts=[0.]
    for c,a,*_ in ops:cuts+=[c-a,c+a]
    cuts.append(L)
    jm=jamb or mat
    for k in range(0,len(cuts),2):
        s0,s1=cuts[k],cuts[k+1]
        if s1-s0>1e-4:
            for t,sg in ((t0,-1),(t1,1)):face([P(s0,t,z0),P(s1,t,z0),P(s1,t,z1),P(s0,t,z1)],mat,M*sg)
    for c,a,sill,spring,rise in ops:
        xa,xb=c-a,c+a
        if sill>z0+1e-4:
            for t,sg in ((t0,-1),(t1,1)):face([P(xa,t,z0),P(xb,t,z0),P(xb,t,sill),P(xa,t,sill)],mat,M*sg)
            face([P(xa,t0,sill),P(xb,t0,sill),P(xb,t1,sill),P(xa,t1,sill)],jm,Z)
        if spring>sill+1e-4:
            face([P(xa,t0,sill),P(xa,t1,sill),P(xa,t1,spring),P(xa,t0,spring)],jm,D)
            face([P(xb,t0,sill),P(xb,t1,sill),P(xb,t1,spring),P(xb,t0,spring)],jm,-D)
        curve=arch2d(a,rise,n)
        for (u0,h0),(u1,h1) in zip(curve,curve[1:]):
            s0,s1=c+u0,c+u1;za,zb=spring+h0,spring+h1
            face([P(s0,t0,za),P(s1,t0,zb),P(s1,t1,zb),P(s0,t1,za)],jm,D*(zb-za)-Z*(s1-s0))
            if z1>max(za,zb)+1e-4:
                for t,sg in ((t0,-1),(t1,1)):face([P(s0,t,za),P(s1,t,zb),P(s1,t,z1),P(s0,t,z1)],mat,M*sg)
    if ends[0]:face([P(0,t0,z0),P(0,t1,z0),P(0,t1,z1),P(0,t0,z1)],mat,-D)
    if ends[1]:face([P(L,t0,z0),P(L,t1,z0),P(L,t1,z1),P(L,t0,z1)],mat,D)
    if top:face([P(0,t0,z1),P(L,t0,z1),P(L,t1,z1),P(0,t1,z1)],mat,Z)
def wall_x(x0,x1,y0,y1,z0,z1,ops=(),mat='Wall',**kw):
    """Wall along x between y0 and y1; opening centres are absolute x."""
    awall((x0,0.),(x1,0.),y0,y1,z0,z1,[(c-x0,a,s,p,r) for c,a,s,p,r in ops],mat,**kw)
def voussoirs(cx,y,spring,a,rise,depth,width=.55,extra=.5,count=None,mat='Dressed',face_y=-1):
    """Voussoir ring standing proud of a wall plane y (the wall faces -y if face_y<0)."""
    inner=np.array(arch2d(a,rise,48));outer=np.array(arch2d(a+width,rise+width+extra*.0,48))
    count=count or max(9,int(round(((a+rise)*1.6)/.55))|1)
    idx=np.linspace(0,48,count+1).round().astype(int)
    for k in range(count):
        i0,i1=idx[k],idx[k+1]
        q=[inner[i0],inner[i1],outer[i1],outer[i0]]
        mid=np.mean(q,0);q=[mid+(np.array(p)-mid)*.985 for p in q]
        lo=[(cx+p[0],y,spring+p[1]) for p in q];hi=[(cx+p[0],y+face_y*depth,spring+p[1]) for p in q]
        prism(lo,hi,mat)
def prism(lo,hi,mat,col=None):
    lo=[np.asarray(p,float) for p in lo];hi=[np.asarray(p,float) for p in hi]
    c=np.mean(lo+hi,0);n=len(lo)
    for k in range(n):
        q=[lo[k],lo[(k+1)%n],hi[(k+1)%n],hi[k]]
        face(q,mat,np.mean(q,0)-c,col=col)
    face(lo,mat,np.mean(lo,0)-c,col=col);face(hi,mat,np.mean(hi,0)-c,col=col)
def oct8(sx,sy,k):
    return [(-sx+k,-sy),(sx-k,-sy),(sx,-sy+k),(sx,sy-k),(sx-k,sy),(-sx+k,sy),(-sx,sy-k),(-sx,-sy+k)]
def block(c,ex,ey,ez,hx,hy,hz,mat,ch=.05,jit=0.,rng=None,col=None):
    """Box with chamfered edges, half sizes hx, hy, hz along the unit axes ex, ey, ez."""
    c=np.asarray(c,float);ex,ey,ez=(np.asarray(v,float) for v in (ex,ey,ez))
    ch=min(ch,hx*.35,hy*.35,hz*.35)
    rings=[]
    for sx,sy,k,z in ((hx-ch,hy-ch,ch*.6,-hz),(hx,hy,ch,-hz+ch),(hx,hy,ch,hz-ch),(hx-ch,hy-ch,ch*.6,hz)):
        rings.append([c+u*ex+v*ey+z*ez for u,v in oct8(sx,sy,k)])
    if jit and rng is not None:
        rings=[[p+np.array([rng.uniform(-jit,jit) for _ in range(3)]) for p in r] for r in rings]
    for r0,r1 in zip(rings,rings[1:]):
        for k in range(8):
            q=[r0[k],r0[(k+1)%8],r1[(k+1)%8],r1[k]]
            face(q,mat,np.mean(q,0)-c,col=col)
    face(rings[0],mat,-ez,col=col);face(rings[3],mat,ez,col=col)
class Frame:
    """Local (x, y, z) to world: rotate by ang degrees clockwise about (cx, cy), move to (px, py)."""
    def __init__(s,px,py,cx,cy,ang,dz=0.):s.p=(px,py);s.c=(cx,cy);s.k=(cos(radians(ang)),sin(radians(ang)));s.dz=dz
    def __call__(s,x,y,z):
        c,sn=s.k;u,v=x-s.c[0],y-s.c[1]
        return (s.p[0]+u*c+v*sn,s.p[1]-u*sn+v*c,z+s.dz)
def use_frame(f):
    global XF
    XF=f
GATE=Frame(0,-46,0,-46,11.)
BRIDGE=Frame(-37,-31,-34,-32,-12.,2.3)

# ---------------------------------------------------------------- gatehouse (05, 06)
def window_glow(c,n,w,h,spring_h=None):
    """Lit arched pane of width w, height h, centred at c on a plane facing n (horizontal)."""
    keep=cur.name,EXT
    part('SM_RG_Glow',False)
    n=np.asarray(n,float);n/=np.linalg.norm(n);t=np.array([-n[1],n[0],0.])
    sh=spring_h if spring_h is not None else h-w/2
    pts=[c+t*(-w/2)]+[c+t*x+Z*(sh+z) for x,z in arch2d(w/2,h-sh,10)]+[c+t*(w/2)]
    face(pts,'Glow',n)
    part(*keep)
def tower(x,y,sign):
    """Round flanking tower: battered foot, bands, corbelled gallery, bell-cast slate cone."""
    cyl(x,y,137.,146.2,3.32,2.98,'Wall',20,caps=(0,0))
    cyl(x,y,146.2,146.62,3.1,3.1,'Dressed',20,caps=(0,1))
    cyl(x,y,146.62,162.4,2.96,2.96,'Wall',20,caps=(0,0))
    for z in (152.86,158.27):cyl(x,y,z,z+.32,3.05,3.05,'Dressed',20,caps=(1,1))
    # Machicolation: corbels in three steps under the gallery ring.
    for k in range(20):
        f=2*pi*(k+.5)/20;d=np.array([cos(f),sin(f),0.]);t=np.array([-sin(f),cos(f),0.])
        for j,(r0,r1,z0,z1) in enumerate(((2.9,3.12,162.4,162.78),(2.9,3.26,162.78,163.14),(2.9,3.4,163.14,163.5))):
            c=np.array([x,y,0.])+d*(r0+r1)/2
            block((c[0],c[1],(z0+z1)/2),t,d,Z,.17,(r1-r0)/2,(z1-z0)/2,'Dressed',ch=.03)
    cyl(x,y,163.5,163.82,3.42,3.42,'Dressed',24,caps=(1,1))
    cyl(x,y,163.82,169.4,3.3,3.3,'Wall',24,caps=(0,0))
    cyl(x,y,166.2,166.45,3.36,3.36,'Dressed',24,caps=(1,1))
    cyl(x,y,169.4,169.72,3.55,3.58,'Dressed',24,caps=(1,1))
    # Bell-cast cone in slate with a flared eave.
    prof=[(3.95,169.6),(3.6,170.25),(3.18,171.3),(2.4,173.4),(1.5,175.8),(.7,178.1),(.08,180.35)]
    for (r0,z0),(r1,z1) in zip(prof,prof[1:]):cyl(x,y,z0,z1,r0,r1,'Slate',24,caps=(1 if r0==3.95 else 0,0))
    part('SM_RG_Iron')
    tube((x,y,180.2),(x,y,182.4),.05,'Iron',6);cyl(x,y,181.,181.25,.12,.12,'Iron',8,caps=(1,1))
    for f in (0,pi/2):tube((x-.35*cos(f),y-.35*sin(f),181.8),(x+.35*cos(f),y+.35*sin(f),181.8),.025,'Iron',4)
    part('SM_RG_Gate')
    # Windows face down the road, a little outwards; slits light the stair.
    for z0,h,w,r,turn in ((147.3,2.3,.82,2.96,.3),(165.2,2.35,.9,3.3,.25),(155.4,1.1,.16,2.96,.42),(160.,1.1,.16,2.96,.12)):
        f=atan2(-1.,sign*turn);d=np.array([cos(f),sin(f),0.]);t=np.array([-d[1],d[0],0.])
        c=np.array([x,y,z0])+d*(r+.03)
        if w>.5:
            window_glow(c+d*.01,d,w,h)
            # Moulded surround standing proud of the drum: sill, jambs and an arched hood.
            block(c+d*.08+Z*-.12,t,d,Z,w/2+.2,.12,.12,'Dressed',ch=.03)
            for sg in (-1,1):block(c+t*sg*(w/2+.1)+d*.06+Z*(h*.4),t,d,Z,.1,.1,h*.4+.02,'Dressed',ch=.03)
            pts=[c+t*u+Z*(h-w/2+v)+d*.06 for u,v in arch2d(w/2+.1,w/2+.12,10)]
            sweep(pts,[(-.1,-.09),(.1,-.09),(.1,.09),(-.1,.09)],d,'Dressed')
        else:
            part('SM_RG_Iron')
            face([c+t*(-w/2),c+t*(w/2),c+t*(w/2)+Z*h,c+t*(-w/2)+Z*h],'Iron',d)
            part('SM_RG_Gate')
def gatehouse():
    part('SM_RG_Gate')
    use_frame(GATE)
    F=-50.1
    # Central block and the pointed gate arch (opening 7.6 m, apex 13.5 m above the road).
    wall_x(-3.92,3.92,F,-42.0,143.,161.3,[(0.,3.8,143.,152.5,6.0)],'Wall',jamb='Dressed',ends=(1,1),top=False)
    voussoirs(0.,F,152.5,3.8,6.0,.14,width=.62,count=19)
    pts=[(x,F-.16,152.5+z) for x,z in arch2d(4.55,6.78,24)]
    sweep(pts,[(-.13,-.11),(.13,-.11),(.13,.11),(-.13,.11)],Y,'Dressed')
    for sg in (-1,1):
        x0,x1=sorted((sg*3.8,sg*4.25))
        box(x0,x1,F-.22,F,143.,152.5,'Dressed')
        block((sg*4.4,F-.25,152.35),X,Y,Z,.3,.2,.2,'Dressed',ch=.04)
    # Portcullis slot and the dark rebate inside the arch.
    box(-3.92,3.92,F,-42.,161.3,161.72,'Dressed')
    box(-4.05,4.05,F-.22,F+.05,161.3,161.72,'Dressed')
    # Gallery over the arch: three lit lancets behind a thin screen wall.
    ops=[(c,.56,162.3,164.35,.78) for c in (-2.2,0.,2.2)]
    wall_x(-3.92,3.92,F,F+.75,161.72,166.3,ops,'Wall',jamb='Dressed',ends=(0,0),top=False)
    box(-3.92,3.92,F+.75,-42.,161.72,166.3,'Wall')
    for c in (-2.2,0.,2.2):
        window_glow(np.array([c,F+.73,162.3]),(0,-1,0),1.12,2.83)
        box(c-.7,c+.7,F-.28,F+.06,162.12,162.32,'Dressed')
    for sg in (-1,1):box(sg*3.3,sg*3.92,F-.05,-42.,161.72,166.3,'Dressed')
    box(-4.1,4.1,F-.3,-41.8,166.3,166.82,'Dressed')
    # Parapet with a slate roof behind it.
    box(-3.92,3.92,F-.1,F+.5,166.82,167.85,'Wall');box(-4.0,4.0,F-.18,F+.58,167.85,168.08,'Dressed')
    ridge=-45.9
    for y0,y1 in ((F+.5,ridge),(-41.9,ridge)):
        face([(-3.9,y0,167.6),(3.9,y0,167.6),(3.9,ridge,171.3),(-3.9,ridge,171.3)],'Slate',(0,y0-ridge,1.))
    for sg in (-1,1):face([(sg*3.9,F+.5,167.6),(sg*3.9,-41.9,167.6),(sg*3.9,ridge,171.3)],'Wall',(sg,0,0))
    # The barrels behind the towers carry the wall walk.
    for sg in (-1,1):
        x0,x1=sorted((sg*3.92,sg*9.6))
        box(x0,x1,-48.0,-41.6,139.,164.6,'Wall')
        box(x0,x1,-48.1,-41.5,164.6,164.95,'Dressed')
        for k in range(4):
            xm=x0+.4+k*(x1-x0-.8)/3
            box(xm-.45,xm+.45,-41.85,-41.5,164.95,166.,'Wall')
    # Wings: the west wing meets the viaduct link, the east wing is a lodging against the cliff.
    for sg in (-1,1):
        x0,x1=sorted((sg*9.3,sg*17.0))
        box(x0,x1,-47.6,-40.8,137.,163.6,'Wall')
        box(x0-.15,x1+.15,-47.8,-40.6,163.6,163.95,'Dressed')
        for z in (151.2,157.6):box(x0,x1,-47.74,-47.6,z,z+.28,'Dressed')
        if sg<0:
            for k in range(6):
                xm=x0+.45+k*(x1-x0-.9)/5
                box(xm-.42,xm+.42,-47.75,-47.2,163.95,165.25,'Wall')
            box(x0-.1,x1+.1,-47.3,-41.,163.95,164.35,'Wall')
            # Two blind arches and a high lit window.
            for c in (-15.0,-11.4):
                wall_x(c-1.25,c+1.25,-47.95,-47.6,147.2,156.6,[(c,.95,147.4,154.6,1.3)],'Dressed',ends=(1,1))
                box(c-.95,c+.95,-47.62,-47.58,147.4,154.6,'Iron')
                face([(c-.95,-47.6,154.6)]+[(c+u,-47.6,154.6+v) for u,v in arch2d(.95,1.3,10)][1:-1]+[(c+.95,-47.6,154.6)],'Iron',(0,-1,0))
            window_glow(np.array([-13.2,-47.66,158.6]),(0,-1,0),.8,1.75)
            box(-13.75,-12.65,-47.95,-47.6,158.42,158.6,'Dressed')
        else:
            # Hipped slate roof and two lit windows.
            ry=-44.2
            face([(x0-.3,-48.0,163.9),(x1+.3,-48.0,163.9),(x1-1.4,ry,167.5),(x0+1.4,ry,167.5)],'Slate',(0,-1,1))
            face([(x0-.3,-40.4,163.9),(x1+.3,-40.4,163.9),(x1-1.4,ry,167.5),(x0+1.4,ry,167.5)],'Slate',(0,1,1))
            face([(x1+.3,-48.0,163.9),(x1+.3,-40.4,163.9),(x1-1.4,ry,167.5)],'Slate',(1,0,1))
            face([(x0-.3,-48.0,163.9),(x0-.3,-40.4,163.9),(x0+1.4,ry,167.5)],'Slate',(-1,0,1))
            box(12.6,13.4,-43.6,-42.8,165.5,169.4,'Wall');box(12.45,13.55,-43.75,-42.65,169.4,169.6,'Dressed')
            for z0 in (148.6,155.4,160.4):
                window_glow(np.array([13.15,-47.62,z0]),(0,-1,0),.95,1.9)
                box(12.4,13.9,-47.95,-47.6,z0-.2,z0,'Dressed')
                for xx in (12.6,13.7):box(xx-.12,xx+.12,-47.85,-47.6,z0,z0+1.45,'Dressed')
                box(12.4,13.9,-47.85,-47.6,z0+1.45,z0+1.95,'Dressed')
    # The gate passage to the village (07 looks out along it).
    for sg in (-1,1):
        x0,x1=sorted((sg*3.78,sg*4.77))
        box(x0,x1,-42.1,-36.6,143.,154.32,'Wall')
    box(-4.77,4.77,-42.1,-36.6,154.32,156.9,'Dressed')
    for sg in (-1,1):
        x0,x1=sorted((sg*3.62,sg*4.14));box(x0,x1,-37.44,-36.56,143.,154.6,'Dressed')
    # Close the arch above the passage vault, and under the roof behind the parapet.
    box(-3.8,3.8,-42.1,-41.6,156.9,161.3,'Wall')
    box(-3.9,3.9,F+.5,-41.9,166.82,167.6,'Wall')
    for sg in (-1,1):tower(sg*6.65,-48.05,sg)
    machinery()
    use_frame(None)
def machinery():
    """Winch drums on the towers, chains over pulleys to the portcullis, timber hoist frame."""
    part('SM_RG_Iron')
    F=-50.1
    # Portcullis: oak grid with iron straps and spiked feet, hanging two thirds raised.
    bottom=153.6
    for k in range(15):
        u=-3.5+k*.5
        top=152.5+((arch2d(3.8,6.0,96)[np.argmin([abs(p[0]-u) for p in arch2d(3.8,6.0,96)])][1]))-.1
        if top<bottom+.3:continue
        bar((u,F+.9,bottom),(u,F+.9,top),.15,.15,'Timber')
        tube((u,F+.9,bottom),(u,F+.9,bottom-.45),.07,'Iron',6,r2=.005)
    for z in np.arange(bottom+.35,158.4,.62):
        hx=[p for p in arch2d(3.8,6.0,96) if p[1]+152.5>=z]
        if not hx:continue
        span=max(abs(p[0]) for p in hx)-.12 if z>152.5 else 3.62
        bar((-span,F+.78,z),(span,F+.78,z),.12,.12,'Timber')
        bar((-span,F+.69,z+.04),(span,F+.69,z+.04),.06,.02,'Iron')
    # Winch drums on brackets in front of the towers, with spoked hand wheels at both ends;
    # chains run up over pulleys under the corbels and in through slots to the portcullis.
    for sg in (-1,1):
        cx=sg*6.1;y=-52.05;z=150.6
        p=np.array([cx-1.,y,z]);q=np.array([cx+1.,y,z])
        cyl_axis(p,q,.72,'Timber',16)
        for k in range(5):cyl_axis(p+X*(.25+k*.375)-X*.04,p+X*(.25+k*.375)+X*.04,.75,'Iron',16)
        for e,o in ((p,-1),(q,1)):
            cyl_axis(e-X*.06,e+X*.06,.8,'Iron',16)
            w=e+X*o*.16
            cyl_axis(w-X*.04,w+X*.04,1.08,'Iron',20)
            for k in range(8):
                f=k*pi/4;r=np.array([0,cos(f),sin(f)])
                tube(w,w+r*1.05,.035,'Iron',5)
            bar(e+Y*1.3+Z*-1.,e+Y*.02,.14,.18,'Iron');bar(e+Y*1.3+Z*1.,e+Y*.02,.14,.18,'Iron')
        pz=162.0;py=-51.6
        cyl_axis(np.array([cx-.07,py,pz]),np.array([cx+.07,py,pz]),.42,'Iron',16)
        for dz in (-.8,.5):bar((cx,py+1.1,pz+dz),(cx,py,pz),.09,.09,'Iron')
        chain(np.array([cx,y-.74,z]),np.array([cx,py-.42,pz]),sag=0.)
        chain(np.array([cx-sg*.42,py,pz]),np.array([sg*2.9,F+.9,158.0]))
        chain(np.array([cx+sg*.5,y-.74,z]),np.array([cx+sg*.5,y-.74,145.5]),sag=0.)
    # Timber hoist frame across the face above the arch, braced to the towers.
    part('SM_RG_Timber')
    bar((-4.6,F-.75,160.3),(4.6,F-.75,160.3),.36,.42,'Timber')
    bar((-4.6,F-.75,161.05),(4.6,F-.75,161.05),.26,.28,'Timber')
    for sg in (-1,1):
        bar((sg*3.3,F-.75,160.3),(sg*4.45,F-.75,157.3),.22,.22,'Timber')
        bar((sg*1.2,F-.75,160.3),(sg*1.2,F-.75,161.05),.18,.18,'Timber')
        bar((sg*4.5,F-.75,160.6),(sg*4.5,F+.2,160.6),.3,.3,'Timber')
    part('SM_RG_Iron')
    for u in (-3.,-1.,1.,3.):
        bar((u-.03,F-.97,160.0),(u-.03,F-.97,161.3),.06,.02,'Iron')
    part('SM_RG_Gate')
def cyl_axis(p,q,r,mat,n=12):
    """Closed cylinder between p and q."""
    tube(p,q,r,mat,n,True)
def chain(p,q,link=.26,sag=.25):
    """Alternating oval links from p to q with a slight sag."""
    p=np.asarray(p,float);q=np.asarray(q,float);L=np.linalg.norm(q-p)
    n=max(2,int(L/link))
    pts=[p+(q-p)*t-Z*sag*4*t*(1-t)*min(1.,L/6.) for t in np.linspace(0,1,n+1)]
    for k in range(n):
        a,b=pts[k],pts[k+1];d=b-a;l=np.linalg.norm(d)
        if l<1e-4:continue
        d/=l;s,t=frame(d)
        w=s if k%2 else t
        c=(a+b)/2;ring=[]
        for f in np.linspace(0,2*pi,9)[:-1]:ring.append(c+d*cos(f)*l*.62+w*sin(f)*.085)
        sweep(ring+[ring[0]],[(-.024,-.024),(.024,-.024),(.024,.024),(-.024,.024)],np.cross(d,w),'Iron',caps=False)
def viaduct():
    """Masonry viaduct on the gate.py piers: round arches, cutwaters, parapets and a railing."""
    part('SM_RG_Gate')
    use_frame(BRIDGE)
    piers=[-61,-43,-25,-10];spring=151.75
    ops=[]
    for a,b in zip(piers,piers[1:]):
        x0,x1=a+1.8,b-1.8;ops.append(((x0+x1)/2,(x1-x0)/2,108.,spring,(x1-x0)/2))
    wall_x(-68.5,-7.5,-34.9,-29.1,108.,160.9,ops,'Wall',jamb='Wall')
    for c,a,_,s,r in ops:
        voussoirs(c,-34.9,s,a,r,.12,width=.78,count=int(a*2.8)|1)
        voussoirs(c,-29.1,s,a,r,.12,width=.78,count=int(a*2.8)|1,face_y=1)
    for X_ in piers:
        for z in (133.,147.):box(X_-2.0,X_+2.0,-35.1,-28.9,z,z+.42,'Dressed')
        box(X_-2.05,X_+2.05,-35.15,-28.85,spring-.36,spring,'Dressed')
        if X_ in (-43,-25):
            for sg in (-1,1):
                yb=-34.9 if sg<0 else -29.1
                extrude([(-1.8,0.),(1.8,0.),(0.,1.9)],(X_,yb,0),X,Y*sg,Z,108.,146.2,'Wall')
                prism([(X_-1.8,yb,146.2),(X_+1.8,yb,146.2),(X_,yb+sg*1.9,146.2)],[(X_-.2,yb,148.6),(X_+.2,yb,148.6),(X_,yb+sg*.2,148.6)],'Dressed')
    box(-68.7,-7.3,-35.15,-28.85,160.9,161.3,'Dressed')
    box(-68.5,-7.5,-34.9,-29.1,161.3,162.5,'Wall')
    for y0,y1 in ((-34.9,-34.35),(-29.65,-29.1)):
        box(-68.5,-7.5,y0,y1,162.5,163.42,'Wall')
        box(-68.6,-7.4,y0-.08,y1+.08,163.42,163.62,'Dressed')
    box(-68.5,-7.5,-34.35,-29.65,162.5,162.56,'Floor')
    part('SM_RG_Iron')
    for y in (-34.62,-29.38):
        for z in (163.98,164.5):bar((-68.4,y,z),(-7.6,y,z),.04,.04,'Iron')
        for X_ in np.arange(-68.2,-7.5,1.9):bar((X_,y,163.62),(X_,y,164.62),.05,.05,'Iron')
    use_frame(None)
    # The link deck from the viaduct's east end to the back of the west wing.
    part('SM_RG_Gate')
    d=np.array([-.225,-.974]);d/=np.linalg.norm(d);m=np.array([-d[1],d[0]])
    c=np.array([-12.2,-34.2])
    p0=c-d*8.95;p1=c+d*8.95
    awall(p0,p1,-2.6,2.6,162.2,164.8,(),'Wall')
    awall(p0,p1,-2.6,-1.95,164.8,165.75,(),'Wall')
    awall(p0,p1,-2.68,-1.87,165.75,165.95,(),'Dressed')
    awall(p0,p1,1.95,2.6,164.8,165.75,(),'Wall')
def hut():
    """The guard hut of view 06 on its stone base at the head of the drop to the river."""
    part('SM_RG_Gate')
    x,y=-12.34,-93.42
    box(x-2.865,x+2.865,y-2.135,y+2.135,123.,134.91,'Wall')
    box(x-2.975,x+2.975,y-2.315,y+2.315,134.91,135.23,'Planks')
    w,d,z0,z1=3.4,3.18,135.23,137.95
    # Plank walls between corner posts, a sill beam, and a door to the road.
    for sx in (-1,1):
        for sy in (-1,1):boxc(x+sx*(w/2-.09),y+sy*(d/2-.09),.2,.2,z0,z1,'Timber')
    rng=random.Random(9)
    def planks(p,q,o,skip=None):
        p=np.asarray(p,float);q=np.asarray(q,float);L=np.linalg.norm(q-p);t=(q-p)/L
        n=int(L/.19)
        for k in range(n):
            s0=k*L/n;s1=(k+1)*L/n-.012
            if skip and skip[0]<s0+L/n/2<skip[1]:continue
            a=p+t*s0;b=p+t*s1;dz=rng.uniform(-.03,.02)
            face([a+Z*0,b+Z*0,b+Z*(z1-z0+dz),a+Z*(z1-z0+dz)],'Planks',o)
            face([a+o*.05,b+o*.05,b+o*.05+Z*(z1-z0+dz),a+o*.05+Z*(z1-z0+dz)],'Planks',o)
    planks((x-w/2,y-d/2,z0),(x+w/2,y-d/2,z0),np.array([0,-1.,0]))
    planks((x-w/2,y+d/2,z0),(x+w/2,y+d/2,z0),np.array([0,1.,0]))
    planks((x-w/2,y-d/2,z0),(x-w/2,y+d/2,z0),np.array([-1.,0,0]))
    planks((x+w/2,y-d/2,z0),(x+w/2,y+d/2,z0),np.array([1.,0,0]),skip=(1.0,2.0))
    box(x-w/2+.05,x+w/2-.05,y-d/2+.05,y+d/2-.05,z0,z1,'Timber')
    # Door (east, facing the road), lit window (south) and a lantern on the corner post.
    box(x+w/2-.02,x+w/2+.08,y-d/2+1.0,y-d/2+1.95,z0,z0+2.05,'Timber')
    box(x+w/2-.02,x+w/2+.14,y-d/2+.9,y-d/2+2.05,z0+2.05,z0+2.2,'Timber')
    window_glow(np.array([x+.25,y-d/2-.07,z0+1.05]),(0,-1,0),.72,.82,.82)
    for u in (-.47,.47):box(x+.25+u-.06,x+.25+u+.06,y-d/2-.16,y-d/2-.04,z0+.95,z0+1.95,'Timber')
    box(x+.25-.55,x+.25+.55,y-d/2-.2,y-d/2-.04,z0+.86,z0+.98,'Timber')
    box(x+.25-.55,x+.25+.55,y-d/2-.2,y-d/2-.04,z0+1.87,z0+1.99,'Timber')
    part('SM_RG_Iron')
    for u in (-.12,.12):bar((x+.25+u,y-d/2-.09,z0+1.05),(x+.25+u,y-d/2-.09,z0+1.87),.03,.03,'Iron')
    bar((x+.25-.36,y-d/2-.09,z0+1.46),(x+.25+.36,y-d/2-.09,z0+1.46),.03,.03,'Iron')
    lantern(x+w/2+.35,y-d/2+.6,z0+2.1,'HutLantern',bracket=(-1,0),intensity=7.,radius=5.)
    # Shingled roof, ridge north-south, overhanging all round.
    part('SM_RG_Gate')
    zr,ze,ov=139.3,137.85,.45
    for sg in (-1,1):
        o=np.array([sg*.9,0,1.])
        face([(x+sg*(w/2+ov),y-d/2-ov,ze),(x+sg*(w/2+ov),y+d/2+ov,ze),(x,y+d/2+ov,zr),(x,y-d/2-ov,zr)],'Shingle',o)
        face([(x+sg*(w/2+ov),y-d/2-ov,ze-.12),(x+sg*(w/2+ov),y+d/2+ov,ze-.12),(x,y+d/2+ov,zr-.12),(x,y-d/2-ov,zr-.12)],'Timber',-o)
        for yy in (y-d/2-ov,y+d/2+ov):
            face([(x+sg*(w/2+ov),yy,ze),(x+sg*(w/2+ov),yy,ze-.12),(x,yy,zr-.12),(x,yy,zr)],'Timber',(0,yy-y,0))
    for yy,o in ((y-d/2,-1),(y+d/2,1)):
        face([(x-w/2,yy,z1),(x+w/2,yy,z1),(x,yy,zr-.1)],'Planks',(0,o,0))
    bar((x,y-d/2-ov-.05,zr+.05),(x,y+d/2+ov+.05,zr+.05),.18,.14,'Timber')
    part('SM_RG_Iron')
    cyl(x-.9,y+.7,zr-.6,zr+.9,.12,.12,'Iron',8,caps=(0,1))
    cyl(x-.9,y+.7,zr+.9,zr+1.,.2,.2,'Iron',8,caps=(1,1))
def lantern(x,y,z,name,bracket=None,intensity=26.,radius=7.,post=False):
    """Iron lantern: four posts, a pyramid roof, a ring; its glass glows."""
    keep=cur.name,EXT
    part('SM_RG_Iron')
    r=.19;h=.52
    box(x-r-.04,x+r+.04,y-r-.04,y+r+.04,z-.06,z,'Iron')
    for sx in (-1,1):
        for sy in (-1,1):bar((x+sx*r,y+sy*r,z),(x+sx*r,y+sy*r,z+h),.035,.035,'Iron')
    box(x-r-.06,x+r+.06,y-r-.06,y+r+.06,z+h,z+h+.05,'Iron')
    extrude([(-r-.08,-r-.08),(r+.08,-r-.08),(r+.08,r+.08),(-r-.08,r+.08)],(x,y,0),X,Y,Z,z+h+.05,z+h+.08,'Iron')
    for (ax,ay),(bx,by) in (((-1,-1),(1,-1)),((1,-1),(1,1)),((1,1),(-1,1)),((-1,1),(-1,-1))):
        face([(x+ax*(r+.08),y+ay*(r+.08),z+h+.08),(x+bx*(r+.08),y+by*(r+.08),z+h+.08),(x,y,z+h+.34)],'Iron',((ax+bx)/2,(ay+by)/2,.6))
    tube((x,y,z+h+.34),(x,y,z+h+.48),.025,'Iron',6)
    if bracket is not None:
        bx,by=bracket
        bar((x,y,z+h+.42),(x+bx*.45,y+by*.45,z+h+.42),.04,.04,'Iron')
        bar((x+bx*.45,y+by*.45,z-.2),(x+bx*.2,y+by*.2,z+h+.42),.03,.03,'Iron')
    part('SM_RG_Glow',False)
    box(x-r+.02,x+r-.02,y-r+.02,y+r-.02,z+.02,z+h-.02,'Glow')
    part(*keep)
    light(name,x,y,z+h*.55,intensity,radius)
def lamps():
    """Stone pillars with iron lanterns along the last of the road (gate.py's bollards)."""
    part('SM_RG_Gate')
    rng=random.Random(31)
    for i,(x,y,z) in enumerate([(-8.55,-85,137.16),(-1.93,-85,137),(-7.54,-75,139.16),(-6.31,-62.7,141.91),(-5.18,-55,143.7),(2.04,-55,143.7)]):
        g=min(ground(x+dx,y+dy) for dx in (-.4,.4) for dy in (-.4,.4))
        top=z+1.42
        box(x-.5,x+.5,y-.5,y+.5,g-.6,g+.38,'Dressed')
        box(x-.52,x+.52,y-.52,y+.52,g+.38,g+.48,'Dressed')
        box(x-.36,x+.36,y-.36,y+.36,g+.48,top-.22,'Wall')
        box(x-.46,x+.46,y-.46,y+.46,top-.22,top-.08,'Dressed')
        extrude([(-.46,-.46),(.46,-.46),(.46,.46),(-.46,.46)],(x,y,0),X,Y,Z,top-.08,top,'Dressed')
        lantern(x,y,top,'Lamp%d'%i,intensity=34.,radius=8.5)
    for x,y,z in [(-8.2,-80.4,138.03),(-7.64,-70,140.15),(-6.92,-61,142.25)]:
        g=ground(x,y)
        block((x,y,g+.35),X,Y,Z,.28,.26,.75,'Dressed',ch=.08,jit=.02,rng=rng)
        block((x,y,g+1.12),X,Y,Z,.3,.28,.06,'Dressed',ch=.03)
def barricade(p,q,seed,stakes=2.3):
    """Cheval-de-frise: a log on the ground pierced by crossed, sharpened stakes."""
    part('SM_RG_Gate')
    rng=random.Random(seed)
    p=np.array([p[0],p[1],0.]);q=np.array([q[0],q[1],0.])
    d=q-p;L=np.linalg.norm(d);d/=L;sd=np.cross(Z,d)
    n=max(2,int(L/.9))
    pts=[];g=[]
    for t in np.linspace(0,1,n+1):
        c=p+(q-p)*t;gz=ground(c[0],c[1]);pts.append(c+Z*(gz+.62));g.append(gz)
    ptube(pts,[.13]*len(pts),'Timber',8,noise=.06,rng=rng)
    for k,c in enumerate(pts):
        for sg in (-1,1):
            a=radians(38+rng.uniform(-6,6))*sg
            v=Z*cos(a)+sd*sin(a)+d*rng.uniform(-.06,.06)
            lo=c-v*stakes*.42;hi=c+v*stakes*.58
            tube(lo,hi-v*.3,.055,'Timber',6,False);tube(hi-v*.3,hi,.055,'Timber',6,True,r2=.004)
def timber_works():
    """The split-rail fence of view 04 and the signposts at the forks (05 and the moor)."""
    part('SM_RG_Timber')
    rng=random.Random(41)
    prev=None;k=0
    for y in np.arange(-356.5,-284.,2.55):
        x=road_x(y)+3.62+.36*sin(y*.4)+1.38*max(0.,min(1.,(-y-337)/14.))
        g=ground(x,y);h=rng.uniform(1.15,1.42);lean=np.array([rng.uniform(-.06,.06),rng.uniform(-.05,.05),0.])
        top=np.array([x,y,g+h])+lean*h
        # Split posts: a rough pentagon that narrows a little to the top.
        ptube([np.array([x,y,g-.35]),np.array([x,y,g+h*.5])+lean*h*.5,top],[.085,.075,.068],'Wood',5,noise=.15,rng=rng)
        if prev is not None and rng.random()>.04:
            px,py,pg,ph,plean=prev
            for zz in (.42,.9):
                if rng.random()<.07:continue
                a=np.array([px,py,pg+zz])+plean*zz+np.array([0,0,rng.uniform(-.04,.04)])
                b=np.array([x,y,g+zz])+lean*zz+np.array([0,0,rng.uniform(-.04,.04)])
                mid=(a+b)/2-Z*rng.uniform(.02,.07)
                ptube([a,mid,b],[.058,.062,.055],'Wood',5,noise=.18,rng=rng)
            if k%3==1:
                a=np.array([px,py,pg+.1])+plean*.1;b=np.array([x,y,g+.98])+lean
                ptube([a,b],[.05,.045],'Wood',5,noise=.15,rng=rng)
        prev=(x,y,g,h,lean);k+=1
    for y,side in [(-139,-1),(-331,-1)]:
        x=road_x(y)+side*(4.9 if y==-139 else 4.2);g=ground(x,y)
        ptube([np.array([x,y,g-.4]),np.array([x+.03,y,g+2.25])],[.1,.085],'Wood',6,noise=.08,rng=rng)
        for j,(zz,ang,L) in enumerate(((1.72,15.,1.25),(1.3,-20.,1.1))):
            dv=np.array([cos(radians(ang)),sin(radians(ang)),0.])
            c=np.array([x,y,g+zz])+dv*L*.45+np.cross(Z,dv)*.07*(1 if j else -1)
            prof=[(-L/2,-.12),(L/2-.18,-.12),(L/2,0.),(L/2-.18,.12),(-L/2,.12)]
            extrude(prof,c,dv,Z,np.cross(Z,dv),-.025,.025,'Wood')
        cyl(x+.03,y,g+2.25,g+2.33,.12,.02,'Wood',6)

# ---------------------------------------------------------------- firs (04 to 06)
def gorge_tree_sites():
    """Trunk bases and heights of SM_GorgeFir (bake.py), read back from its FBX."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(out/'SM_GorgeFir.fbx'),axis_forward='-Y',axis_up='Z')
    o=[o for o in bpy.context.scene.objects if o.type=='MESH'][0]
    me=o.data;mw=np.array(o.matrix_world)
    V=np.empty(len(me.vertices)*3);me.vertices.foreach_get('co',V);V=V.reshape(-1,3)@mw[:3,:3].T+mw[:3,3]
    li=np.empty(len(me.loops),int);me.loops.foreach_get('vertex_index',li)
    lt=np.empty(len(me.polygons),int);me.polygons.foreach_get('loop_total',lt)
    starts=np.r_[0,np.cumsum(lt)[:-1]];first=li[np.repeat(starts,lt)]
    lab=np.arange(len(V))
    while True:
        mm=np.minimum(lab[li],lab[first]);new=lab.copy();np.minimum.at(new,li,mm);np.minimum.at(new,first,mm);new=new[new]
        if np.array_equal(new,lab):break
        lab=new
    u_,inv,cnt=np.unique(lab,return_inverse=True,return_counts=True)
    lo=np.full((len(u_),3),1e9);hi=np.full((len(u_),3),-1e9);np.minimum.at(lo,inv,V);np.maximum.at(hi,inv,V)
    ext=hi-lo
    trunk=(ext[:,2]>2.)&(np.max(ext[:,:2],1)<1.2)&(cnt%6==0)
    sites=[((lo[i,0]+hi[i,0])/2,(lo[i,1]+hi[i,1])/2,lo[i,2]+1.,ext[i,2]-1.) for i in np.nonzero(trunk)[0]]
    print('gorge fir sites',len(sites),flush=True)
    return sites
def snow_of(y):
    """Little snow on the trees of the highland (04), heavy snow in the gorge (05, 06)."""
    return .36+.56*smooth01(y,-300.,-175.)
def card_fir(x,y,z,h,seed,snow):
    """Fir of needle cards: drooping branches in whorls, snow loading the outer, upper parts."""
    r=random.Random(seed)
    part('SM_RG_Firs',False)
    cyl(x,y,z-.4,z+h*.94,.034*h,.006*h,'Bark',7,caps=(0,0),col=(0.,0.,0.))
    levels=int(h/.3)
    for k in range(levels):
        t=.08+.9*k/levels
        zl=z+t*h
        L=(.12+.95*(1-t)**1.05)*.3*h*r.uniform(.82,1.12)+.14
        nb=r.choice((5,6,6,7))
        rot=r.uniform(0,2*pi)
        for b in range(nb):
            a=rot+2*pi*b/nb+r.uniform(-.25,.25)
            d=np.array([cos(a),sin(a),0.]);sd=np.array([-sin(a),cos(a),0.])
            W=.5*L+.2
            droop=L*r.uniform(.22,.42)
            seg=4
            for tilt in (.6,-.6):
                P=np.zeros((seg+1,2,3));C=np.zeros((seg+1,2,3))
                for i in range(seg+1):
                    u=i/seg
                    c=np.array([x,y,zl])+d*L*u+Z*(-droop*u**1.6+.05*u)
                    for j,vv in enumerate((-.5,.5)):
                        P[i,j]=c+sd*vv*W*cos(tilt*.9)+Z*abs(vv)*W*sin(abs(tilt))*(-.55)
                        C[i,j]=(min(1.,snow*(.35+.9*u)+r.uniform(-.12,.12)) if snow>0 else 0.,0.,.3)
                uvp=np.array([[(u,0.),(u,1.)] for u in np.linspace(0,1,seg+1)])
                grid(P,'Needle',True,uvp=uvp,col=C)
    for a in (0,pi/2):
        d=np.array([cos(a),sin(a),0.])
        top=z+h*.9;L=h*.13
        P=np.array([[[x,y,top]+d*(-.25),[x,y,top]+d*.25],[[x,y,top+L]+d*(-.06),[x,y,top+L]+d*.06]])
        grid(P,'Needle',True,uvp=np.array([[(0,0),(0,1)],[(1,0),(1,1)]]),col=np.full((2,2,3),(snow*.7,0,.3)))
def skirt_fir(x,y,z,h,seed,snow):
    """Fir of layered, ragged skirts that droop at the tips; snow lies on the upper faces."""
    r=random.Random(seed)
    part('SM_RG_Firs',True)
    cyl(x,y,z-.4,z+h*.35,.03*h,.02*h,'Bark',5,caps=(0,0),col=(0.,0.,0.))
    R=h*r.uniform(.17,.22)
    tiers=max(7,min(17,int(h/.85)))
    for k in range(tiers):
        t=k/tiers
        zt=z+h*(.1+.83*t)
        rt=R*(1-t)**.92+.18
        n=12;rot=r.uniform(0,2*pi)
        apex=np.array([x,y,zt+rt*.32+h*.04])
        ring=[];col=[]
        for i in range(n):
            a=rot+2*pi*i/n+r.uniform(-.1,.1)
            rr=rt*(1. if i%2==0 else .68)*r.uniform(.85,1.15)
            droop=rr*r.uniform(.28,.5)
            ring.append(np.array([x+rr*cos(a),y+rr*sin(a),zt-droop]))
            col.append(min(1.,snow*(.6 if i%2==0 else .9)+r.uniform(-.15,.15)))
        for i in range(n):
            j=(i+1)%n
            face([ring[i],ring[j],apex],'Fir',np.array([*(ring[i][:2]+ring[j][:2]-2*apex[:2])/2,.8]),
                 col=[(col[i],0.,0.),(col[j],0.,0.),(snow*.85,0.,0.)])
        under=np.array([x,y,zt-rt*.55])
        for i in range(n):
            j=(i+1)%n
            face([ring[j],ring[i],under],'Fir',np.array([0,0,-1.]),col=[(col[j]*.45,0.,0.),(col[i]*.45,0.,0.),(0.,0.,0.)])
    face([np.array([x+.12,y,z+h*.9]),np.array([x-.12,y,z+h*.9]),np.array([x,y,z+h*1.03])],'Fir',(0,1,0),col=(snow*.5,0.,0.))
    face([np.array([x,y+.12,z+h*.9]),np.array([x,y-.12,z+h*.9]),np.array([x,y,z+h*1.03])],'Fir',(1,0,0),col=(snow*.5,0.,0.))
def firs(sites):
    hero=0;far=0
    for i,(x,y,z,h) in enumerate(sites):
        near=any(cam_dist(k,x,y)<lim and in_view(k,x,y,12.) and y>CAM[k][1]-2 for k,lim in (('04',55.),('05',80.),('06',85.)))
        sn=snow_of(y)
        if near:card_fir(x,y,z,h,1000+i,sn);hero+=1
        else:skirt_fir(x,y,z,h,1000+i,sn);far+=1
    print('firs: card',hero,'skirt',far,flush=True)

# ---------------------------------------------------------------- cliffs, stones, plants
def cliffs():
    """SM_RiverCliffs (bake.py) again, with metre UVs and snow on the ledges."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(out/'SM_RiverCliffs.fbx'),axis_forward='-Y',axis_up='Z')
    o=[o for o in bpy.context.scene.objects if o.type=='MESH'][0]
    me=o.data;mw=np.array(o.matrix_world)
    V=np.empty(len(me.vertices)*3);me.vertices.foreach_get('co',V);V=V.reshape(-1,3)@mw[:3,:3].T+mw[:3,3]
    li=np.empty(len(me.loops),int);me.loops.foreach_get('vertex_index',li)
    part('SM_RG_Cliffs')
    i0=len(cur.V);cur.V.extend(map(tuple,V));cur.C.extend([None]*len(V))
    for f in li.reshape(-1,3):
        cur.F.append(tuple(i0+f));cur.M.append('Rock');cur.S.append(False);cur.UV.append(None);cur.E.append(True)
    print('cliff faces',len(li)//3,flush=True)
def boulder(x,y,size,rng,snow=0.,moss=0.,wet=.3,sink=.2,mat='Boulder',z=None,flat=1.):
    """A rounded, lumpy boulder sunk into the ground. R snow on the crown, B moss, G wet."""
    g=ground(x,y) if z is None else z
    sx=size*rng.uniform(.9,1.25);sy=size*rng.uniform(.75,1.);sz=size*rng.uniform(.74,1.02)*flat
    yaw=rng.uniform(0,2*pi);ex=np.array([cos(yaw),sin(yaw),0.]);ey=np.cross(Z,ex)
    lumps=[(rng.uniform(0,2*pi),rng.uniform(-.2,1.2),rng.uniform(.1,.3)) for _ in range(8)]
    ph1,ph2=rng.uniform(0,2*pi),rng.uniform(0,2*pi)
    nu=10;ph=np.linspace(-.5,pi/2,6)
    P=np.zeros((nu,len(ph),3));C=np.zeros((nu,len(ph),3));c=np.array([x,y,g-sz*sink])
    for i in range(nu):
        a=2*pi*i/nu
        for j,p in enumerate(ph):
            r=1.+sum(hh*math.exp(-((math.atan2(sin(a-la),cos(a-la)))**2+(p-lp)**2)/.35) for la,lp,hh in lumps)+rng.uniform(-.04,.04)
            P[i,j]=c+(ex*sx*cos(p)*cos(a)+ey*sy*cos(p)*sin(a)+Z*sz*sin(p))*r
            up=max(0.,sin(p));patch=.5+.5*sin(3*a+ph1)*cos(2.2*p+ph2)
            C[i,j]=(min(1.,snow*smooth01(up,.4,.85)*smooth01(patch,.15,.55)),min(1.,wet+.35*(1-up)),min(1.,moss*up*(.3+.9*patch)))
    grid(P,mat,True,True,ref=np.repeat(c[None,None,:],nu,0).repeat(len(ph),1),col=C)
    face(list(P[:,0])[::-1],mat,-Z,col=(0.,.5,0.))
def stones():
    part('SM_RG_Stones')
    rng=random.Random(611);n=0
    # River boulders: in the stream and along both banks, wet, with snow above the water upstream.
    for i in range(2400):
        y=rng.uniform(-380.,-30.);side=rng.choice((-1,1))
        off=rng.uniform(-1.,1.)*width(y)*.95 if rng.random()<.45 else side*(width(y)+rng.uniform(-1.2,4.5))
        x=axis_x(y)+off
        if pd(x,y)<2.6:continue
        g=ground(x,y);w=water(y)
        inside=abs(off)<width(y)
        size=rng.uniform(.22,.7)*(1.8 if rng.random()<.08 else 1.)
        if inside and rng.random()<.72:continue
        z=max(g,w-size*.35) if inside else g
        sn=snow_of(y)*(0. if z<w+.15 else 1.)*rng.uniform(.6,1.1)
        boulder(x,y,size,rng,snow=sn,moss=(.15 if y<-250 else 0.),wet=.75 if z<w+.6 else .35,z=z,sink=.3)
        n+=1
    # The highland of view 04: a scatter of big grey erratics in the grass, mossy on top.
    for i in range(4000):
        x=rng.uniform(-75.,60.);y=rng.uniform(-352.,-215.)
        if pd(x,y)<3.2 or river_dist(x,y)<2.:continue
        if rng.random()>(.075 if cam_dist('04',x,y)<70 else .03):continue
        g=ground(x,y)
        if hypot(ground(x+2,y)-g,ground(x,y+2)-g)>1.6:continue
        size=rng.uniform(.45,1.1)*(1.9 if rng.random()<.15 else 1.)
        boulder(x,y,size,rng,snow=rng.uniform(0.,.35),moss=rng.uniform(.25,.75),wet=.2,sink=.22);n+=1
    # The gorge road of views 05 and 06: snow-capped boulders on the verges and the slopes.
    for i in range(1500):
        y=rng.uniform(-175.,-50.);x=road_x(y)+rng.uniform(-18.,22.)
        if pd(x,y)<2.9 or river_dist(x,y)<.5:continue
        if hypot(x+12.4,y+93.4)<4.5:continue
        if rng.random()>.22:continue
        g=ground(x,y)
        size=rng.uniform(.35,.95)*(1.8 if rng.random()<.12 else 1.)
        boulder(x,y,size,rng,snow=rng.uniform(.7,1.),moss=.15,wet=.2,sink=.24);n+=1
    # Big foreground stones placed for the paintings.
    for x,y,s,sn,mo in [(-27.,-338.,1.05,.15,.9),(-14.,-342.,.75,.1,.8),(-8.,-330.,1.3,.2,1.),(2.,-318.,.95,0.,.9),
                        (-31.,-316.,.8,.2,.5),(-16.,-140.,1.1,1.,0.),(-15.,-131.,.8,1.,0.),(3.,-138.,1.25,1.,.1),
                        (6.,-128.,.9,1.,.1),(-12.,-120.,.7,1.,0.),(4.,-112.,1.,1.,0.)]:
        if pd(x,y)>2.6:boulder(x,y,s,rng,snow=sn,moss=mo,wet=.3,sink=.28);n+=1
    print('stones',n,flush=True)
def tussock(x,y,g,size,rng,dry,frost=0.):
    n=rng.randint(14,22)
    for b in range(n):
        ang=rng.uniform(0,2*pi);d=np.array([cos(ang),sin(ang),0.])
        L=size*rng.uniform(.6,1.15);splay=rng.uniform(.25,.7)
        o=np.array([x,y,g-.03])+d*rng.uniform(0,.07*size*3)
        side=np.cross(Z,d)*rng.uniform(.006,.012)
        P=np.zeros((4,2,3));C=np.zeros((4,2,3))
        for i,f in enumerate(np.linspace(0,1,4)):
            c=o+d*L*splay*f**1.5+Z*L*(f-.3*splay*f*f)
            w=1-f*.85
            P[i,0]=c-side*w;P[i,1]=c+side*w
            C[i]=(f,dry,rng.uniform(0,1))
        grid(P,'Grass',True,out=np.cross(d,Z),col=C)
def heather(x,y,g,size,rng):
    for k in range(rng.randint(30,46)):
        ang=rng.uniform(0,2*pi);rad=size*.5*rng.uniform(0,1)**.6
        px=x+cos(ang)*rad;py=y+sin(ang)*rad
        h=size*rng.uniform(.2,.34)*(1-.6*(rad/(size*.5))**2)
        d=np.array([cos(ang),sin(ang),0.])
        a=rng.uniform(0,pi);ua=np.array([cos(a),sin(a),0.])*rng.uniform(.02,.04)
        c=np.array([px,py,g-.03]);lean=d*h*rng.uniform(.2,.6);b=rng.uniform(0,1)
        face([c-ua,c+ua,c+ua*.5+Z*h+lean,c-ua*.5+Z*h+lean],'Heather',np.cross(ua,Z),col=[(0.,0.,b),(0.,0.,b),(1.,0.,b),(1.,0.,b)])
def shrub(x,y,h,rng):
    """A bare, twiggy shrub."""
    g=ground(x,y)
    def branch(p,d,L,r,depth):
        q=p+d*L
        ptube([p,(p+q)/2+np.array([rng.uniform(-.05,.05) for _ in range(3)]),q],[r,r*.8,r*.55],'Twig',4,caps=(False,True))
        if depth<3:
            for k in range(rng.randint(2,3)):
                nd=d+np.array([rng.uniform(-.7,.7),rng.uniform(-.7,.7),rng.uniform(0,.5)]);nd/=np.linalg.norm(nd)
                branch(q,nd,L*rng.uniform(.5,.75),r*.6,depth+1)
    for k in range(rng.randint(4,7)):
        d=np.array([rng.uniform(-.5,.5),rng.uniform(-.5,.5),1.]);d/=np.linalg.norm(d)
        branch(np.array([x+rng.uniform(-.2,.2),y+rng.uniform(-.2,.2),g-.05]),d,h*rng.uniform(.3,.45),.025,0)
def plants():
    part('SM_RG_Plants')
    rng=random.Random(711)
    # View 04: tussocks and heather on both verges, thicker near the track.
    cx,cy,_=CAM['04'];placed=0
    for i in range(30000):
        if placed>=5200:break
        x=road_x(cy)+rng.uniform(-35.,40.);y=rng.uniform(-362.,-285.)
        p=pd(x,y);dist=hypot(x-cx,y-cy)
        if p<1.3 or dist>80 or river_dist(x,y)<.4 or not in_view('04',x,y,6.):continue
        if rng.random()>(1.2-dist/80.)*(1.25 if p<4 else 1.):continue
        g=ground(x,y)
        patch=.5+.5*sin(x*.21+1.3*sin(y*.12))*sin(y*.17+x*.06)
        if rng.random()<.04+.36*smooth01(patch,.5,.85)+(.08 if p<3.5 else 0.):heather(x,y,g,rng.uniform(.5,1.05),rng)
        else:tussock(x,y,g,rng.uniform(.3,.62)*(1.15 if p<3.5 else 1.),rng,rng.uniform(.2,1.))
        placed+=1
    print('04 plants',placed,flush=True)
    # Views 05 and 06: dry grass standing out of the snow along the road and the river.
    placed=0
    for i in range(20000):
        if placed>=2600:break
        y=rng.uniform(-172.,-52.);x=road_x(y)+rng.uniform(-14.,16.)
        p=pd(x,y)
        if p<2.4 or river_dist(x,y)<.3 or hypot(x+12.4,y+93.4)<3.5:continue
        if rng.random()>(.9 if p<5 else .35):continue
        g=ground(x,y)
        tussock(x,y,g,rng.uniform(.22,.48),rng,rng.uniform(.6,1.));placed+=1
    print('gorge grass',placed,flush=True)
    for x,y,h in [(-30.,-330.,1.6),(-34.,-312.,1.9),(-27.,-300.,1.3),(-38.,-292.,2.2),(-12.,-322.,1.1),(4.,-305.,1.4),
                  (-24.,-276.,1.5),(-16.,-150.,1.2),(-19.,-132.,1.4),(5.,-145.,1.)]:
        if pd(x,y)>2.:shrub(x,y,h,rng)

# ---------------------------------------------------------------- mist (04 to 06)
HOME={'04':.2,'05':.5,'06':.8}
def card(c,ua,va,w,h,mat,n=(6,4),col=(1.,1.,0.),bend=0.):
    c=np.asarray(c,float);nu,nv=n
    P=np.zeros((nu+1,nv+1,3));C=np.zeros((nu+1,nv+1,3));UV=np.zeros((nu+1,nv+1,2))
    nrm=np.cross(ua,va)
    for i in range(nu+1):
        for j in range(nv+1):
            u=i/nu-.5;v=j/nv-.5
            P[i,j]=c+ua*u*w+va*v*h+nrm*bend*(1-4*u*u)
            f=(1-abs(2*u)**2.2)*(1-abs(2*v)**1.6)
            C[i,j]=(col[0]*max(0.,f),col[1],col[2])
            UV[i,j]=(u*1.35+c[0]*.0031,v*1.35*h/w+c[1]*.0047)
    grid(P,mat,False,out=nrm,uvp=UV,col=C)
def card_view(key,rel,elev,dist,wdeg,hdeg,dens,bright=1.):
    cx,cy,cz=CAM[key];hd=radians(AZ[key]+rel)
    x=cx+dist*sin(hd);y=cy+dist*cos(hd);z=cz+dist*math.tan(radians(elev))
    w=2*dist*math.tan(radians(wdeg/2));h=2*dist*math.tan(radians(hdeg/2))
    n=np.array([cx-x,cy-y,0.]);n/=np.linalg.norm(n);ua=np.array([-n[1],n[0],0.])
    card((x,y,z),ua,Z,w,h,'Mist',col=(dens,bright,HOME[key]),n=(8,5))
def mist():
    part('SM_RG_Mist',False)
    # View 04: mist lying along the river and the forest edges, low cloud on both massifs,
    # a bank in the throat of the gorge below the gate.
    for rel,elev,dist,wd,hd,dens in [(-14,-.6,95,16,1.6,.4),(-9,-.2,150,14,1.4,.42),(6,.6,230,10,1.8,.55),(-3,1.2,300,8,2.4,.62),
                                    (-19,3.5,120,12,3.,.42),(17,3.,135,12,3.,.4),(-33,12.,200,14,5.,.38),(31,13.,210,12,4.,.36),
                                    (-24,6.,150,18,7.,.5),(-29,9.5,230,16,6.,.46),(22,7.5,190,20,5.,.5),(28,10.5,260,16,5.,.42),
                                    (-8,8.,330,14,5.,.5),(14,9.,320,14,4.5,.46),(2,4.2,250,6,2.6,.4)]:
        card_view('04',rel,elev,dist,wd,hd,dens)
    # View 05: spray and mist over the river at the foot of the left cliff, in the gorge
    # under the viaduct, and drifting off the right cliff.
    for rel,elev,dist,wd,hd,dens in [(-24,-1.,45,14,5.,.34),(-17,1.5,75,10,6.,.4),(-12,4.,95,7,5.,.42),(18,8.,70,14,8.,.32),
                                    (-30,6.,60,12,10.,.3),(6,2.,120,8,3.,.3)]:
        card_view('05',rel,elev,dist,wd,hd,dens)
    # View 06: mist through the arches of the viaduct and at the foot of the cliffs.
    for rel,elev,dist,wd,hd,dens in [(-26,-4.,62,16,8.,.38),(-14,-6.,80,10,6.,.34),(-34,2.,40,12,10.,.28),(24,2.,32,12,9.,.26),
                                    (-20,8.,95,10,6.,.3)]:
        card_view('06',rel,elev,dist,wd,hd,dens)

# ---------------------------------------------------------------- export
def vnoise(p,scale,seed):
    g=np.random.default_rng(seed).uniform(-1,1,(256,256))
    u=p[:,0]/scale+p[:,2]/scale*.37;v=p[:,1]/scale+p[:,2]/scale*.61
    i=np.floor(u).astype(int);j=np.floor(v).astype(int);fu=u-i;fv=v-j
    fu=fu*fu*(3-2*fu);fv=fv*fv*(3-2*fv)
    a=g[j%256,i%256];b=g[j%256,(i+1)%256];c=g[(j+1)%256,i%256];d=g[(j+1)%256,(i+1)%256]
    return a+(b-a)*fu+(c-a)*fv+(a-b-c+d)*fu*fv
SHELTER=None
def export(p):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    V=np.array(p.V,float)
    me=bpy.data.meshes.new(p.name)
    me.from_pydata(V.tolist(),[],p.F)
    names=[m for m in MATS if m in set(p.M)]
    for m in names:me.materials.append(bpy.data.materials.new(m))
    idx={m:i for i,m in enumerate(names)}
    me.polygons.foreach_set('material_index',[idx[m] for m in p.M])
    me.polygons.foreach_set('use_smooth',[bool(s) for s in p.S])
    me.update()
    nl=len(me.loops);nf=len(me.polygons)
    li=np.empty(nl,int);me.loops.foreach_get('vertex_index',li)
    lt=np.empty(nf,int);me.polygons.foreach_get('loop_total',lt)
    ls=np.empty(nf,int);me.polygons.foreach_get('loop_start',ls)
    pn=np.empty(nf*3);me.polygons.foreach_get('normal',pn);pn=pn.reshape(-1,3)
    fo=np.repeat(np.arange(nf),lt)
    W=V[li];P=W-ORIGIN;N=pn[fo]
    ax=np.argmax(np.abs(N),1)[:,None]
    uv=np.where(ax==2,P[:,[0,1]],np.where(ax==0,P[:,[1,2]],P[:,[0,2]]))
    for f in [i for i,u in enumerate(p.UV) if u is not None]:
        uv[ls[f]:ls[f]+lt[f]]=p.UV[f]
    fmat=np.array([p.M[i] for i in range(nf)])[fo]
    n1=vnoise(W,1.9,11);n2=vnoise(W,.5,12);n3=vnoise(W,2.7,13);n4=vnoise(W,7.,14)
    ext=np.array(p.E,bool)[fo]
    # Snow lies on faces that see the sky; steeper roofs and the drums hold a little.
    slate=np.isin(fmat,('Slate','Shingle'))
    up=np.where(slate,np.clip((N[:,2]-.18)/.5,0,1),np.clip((N[:,2]-.42)/.4,0,1))
    sky=np.ones(nl)
    if SHELTER is not None and p.name in ('SM_RG_Gate','SM_RG_Timber','SM_RG_Iron'):
        from mathutils import Vector
        dirs=[Vector(d).normalized() for d in ((0,0,1),(.5,0,1),(-.5,0,1),(0,.5,1),(0,-.5,1))]
        for l in np.nonzero(ext&(up>0))[0]:
            o=Vector(W[l]+N[l]*.04+Z*.03)
            sky[l]=sum(SHELTER.ray_cast(o,d,60.)[0] is None for d in dirs)/len(dirs)
    region=np.array([snow_of(y) for y in W[:,1]])
    if p.name=='SM_RG_Cliffs':
        # Snow on the ledges and in the joints, more of it up the gorge and higher up.
        high=np.clip((W[:,2]-120.)/50.,0,1)
        amount=np.clip(.35+.6*region+.25*high,0,1)
        up=np.clip((N[:,2]-.5+.25*n1+.12*n2)/.32,0,1)
        snow=np.clip(up*amount*np.clip(.6+.7*n1+.5*n2,0,1),0,1)
        wet=np.clip(.2+.3*n3,0,1)*(1-snow)
        moss=np.clip((.25+.5*n4)*(1-region)*(N[:,2]>.2),0,1)
    else:
        open_=np.clip((sky-.15)/.55,0,1)
        snow=np.clip(ext*up*open_*np.clip(.45+.85*n1+.4*n2,0,1)*(.45+.55*region),0,1)
        wet=ext*(1-snow)*np.clip(.25+.4*n3,0,1)
        g=np.array([ground(x,y) for x,y in W[:,:2]]) if p.name in ('SM_RG_Gate','SM_RG_Timber') else np.zeros(nl)+1e9
        foot=np.clip(1-(W[:,2]-g)/1.5,0,1)
        moss=np.clip(foot*(.35+.6*n3)+.15*n2,0,1)*(1-region*.6)
    col=np.stack([snow,wet,moss,np.ones(nl)],1)
    expl=[i for i,c in enumerate(p.C) if c is not None]
    if expl:
        Cv=np.full((len(V),3),-1.);Cv[expl]=np.array([p.C[i] for i in expl],float)
        cl=Cv[li];m=cl[:,0]>=0
        col[m,:3]=cl[m]
    if p.name=='SM_RG_Firs':
        # Needle cards keep their own snow; the skirts hold it on their upper faces only.
        sk=fmat=='Fir'
        col[sk,0]*=np.where(N[sk,2]>0,np.clip((N[sk,2]-.1)/.5,0,1),1.)*np.clip(.7+.6*n2[sk],0,1)
    me.color_attributes.new('Col','FLOAT_COLOR','CORNER').data.foreach_set('color',col.astype('f').ravel())
    me.uv_layers.new(name='UV').data.foreach_set('uv',uv.astype('f').ravel())
    me.update()
    obj=bpy.data.objects.new(p.name,me);bpy.context.scene.collection.objects.link(obj)
    assert bpy.ops.export_scene.fbx(filepath=str(out/(p.name+'.fbx')),object_types={'MESH'},
        axis_forward='-Y',axis_up='Z',use_triangles=True,bake_anim=False,mesh_smooth_type='FACE',
        use_tspace=False,apply_scale_options='FBX_SCALE_UNITS',colors_type='LINEAR')=={'FINISHED'}
    print(p.name,nf,'faces',names,flush=True)

ONLY=set(filter(None,__import__('os').environ.get('HC_ONLY','').split(',')))
sites=gorge_tree_sites()
for name in ('SM_RG_Gate','SM_RG_Iron','SM_RG_Glow','SM_RG_Timber','SM_RG_Firs','SM_RG_Cliffs','SM_RG_Stones','SM_RG_Plants','SM_RG_Mist'):
    part(name,name not in ('SM_RG_Glow','SM_RG_Mist'))
gatehouse()
viaduct()
hut()
lamps()
barricade((-10.7,-88.9),(-7.9,-88.0),51)
barricade((-.4,-81.6),(3.6,-80.6),52)
barricade((1.9,-61.8),(6.6,-60.6),53)
barricade((-9.4,-95.2),(-7.6,-94.4),54)
barricade((.2,-90.5),(3.4,-89.8),55)
timber_works()
firs(sites)
cliffs()
stones()
plants()
mist()
from mathutils.bvhtree import BVHTree
_V=[];_F=[]
for name in ('SM_RG_Gate','SM_RG_Timber'):
    q=PARTS[name];o=len(_V);_V.extend(q.V);_F.extend(tuple(i+o for i in f) for f in q.F)
SHELTER=BVHTree.FromPolygons(_V,_F)
for p in PARTS.values():
    if not ONLY or p.name in ONLY:export(p)
(out/'rivergate_lights.json').write_text(json.dumps(LIGHTS,indent=1))
print('River gate lights',len(LIGHTS),flush=True)
print('gate meshes done',flush=True)
