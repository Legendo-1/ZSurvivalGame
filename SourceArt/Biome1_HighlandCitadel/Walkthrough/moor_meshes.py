"""Walkthrough 01 to 03 in metres (x east, y north, z elevation): the loch shore (01), the
shoreline ascent (02) and the highland trail looking back at the loch (03).
Blender, after bake.py:  blender -b --factory-startup --python moor_meshes.py
Reads HighCitadel.r16 and site.json. Writes to Saved/HighCitadel:
  SM_MR_Ruins   the three Gothic ruins on the moor, coursed blocks and voussoirs (collision)
  SM_MR_Slabs   five outcrops of tilted, jointed slabs with their fallen blocks (collision)
  SM_MR_Wood    upturned driftwood stumps and bleached logs on the loch shore (no collision)
  SM_MR_Reeds   bulrushes and reeds round the peat pools of view 01 (no collision)
  SM_MR_Grass   grass tussocks and heather along the trail of views 02 and 03 (no collision)
  SM_MR_Trees   dark forest on the west shore of view 01, Scots pines on the headland (no collision)
  SM_MR_Mist    mist banks and low cloud for views 01 to 03 (no collision)
Every mesh has named material slots (MATS); moor.py gives each slot its material.
UVs are metres, box projected per face; the materials set the texture size.
Vertex colour: R moss, G wetness, B grime. Grass, reeds and trees: R tip, G dry, B tint.
Mist: R density (zero at the card edges), G brightness."""
import bpy, json, math, random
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
SITE=json.loads((out/'site.json').read_text())
ROAD=np.array([p[:2] for p in SITE['road'] if p[1]<-380],float)
def path_dist(x,y):
    x=np.atleast_1d(np.asarray(x,float));y=np.atleast_1d(np.asarray(y,float))
    best=np.full(x.shape,1e9)
    for a,b in zip(ROAD[:-1],ROAD[1:]):
        d=b-a;l2=d@d+1e-9
        t=np.clip(((x-a[0])*d[0]+(y-a[1])*d[1])/l2,0,1)
        best=np.minimum(best,np.hypot(x-a[0]-t*d[0],y-a[1]-t*d[1]))
    return best
def beachxy(r,t):return -310+.965926*r-.258819*t,-893+.258819*r+.965926*t
CAM={'01':(-310,-893,64),'02':(-43.55,-695.8,94.2),'03':(-9,-605,123.7)}
AZ={'01':-15.6,'02':-39.2,'03':-108.3}
MATS=['Ruin','Slab','Wood','Reed','Grass','Heather','Fir','Bark','Crown','Mist']
ORIGIN=np.array([-60.,-640.,100.])
X=np.array([1.,0,0]);Y=np.array([0,1.,0]);Z=np.array([0,0,1.])

# ---------------------------------------------------------------- mesh kit
class Part:
    def __init__(s,name):s.name=name;s.V=[];s.C=[];s.F=[];s.M=[];s.S=[];s.UV=[]
PARTS={};cur=None
def part(name):
    global cur
    cur=PARTS.setdefault(name,Part(name))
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
    i=len(cur.V);cur.V.extend(tuple(p) for p in P);cur.C.extend(cols)
    cur.F.append(tuple(range(i,i+len(P))));cur.M.append(mat);cur.S.append(smooth);cur.UV.append(uv)
def grid(P,mat,smooth=True,closed=False,ref=None,out=None,uvp=None,col=None):
    """Quads over P (nu,nw,3) sharing vertices. The winding points away from ref (points
    shaped like P) or along out; col is one colour or an (nu,nw,3) array."""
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
    i0=len(cur.V);cur.V.extend(map(tuple,P.reshape(-1,3)))
    cols=np.asarray(col,float).reshape(-1,3) if col is not None and np.ndim(col)>1 else None
    cur.C.extend([tuple(c) for c in cols] if cols is not None else [col]*(nu*nw))
    for a,a1,b in quads:
        q=[i0+a*nw+b,i0+a1*nw+b,i0+a1*nw+b+1,i0+a*nw+b+1]
        uv=None
        if uvp is not None:uv=[tuple(uvp[a,b]),tuple(uvp[a1,b]),tuple(uvp[a1,b+1]),tuple(uvp[a,b+1])]
        if flip:
            q=q[::-1]
            if uv:uv=uv[::-1]
        cur.F.append(tuple(q));cur.M.append(mat);cur.S.append(smooth);cur.UV.append(uv)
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
def prism(lo,hi,mat,col=None):
    """Solid between two matching polygons (lists of points), e.g. a voussoir."""
    lo=[np.asarray(p,float) for p in lo];hi=[np.asarray(p,float) for p in hi]
    c=np.mean(lo+hi,0);n=len(lo)
    for k in range(n):
        q=[lo[k],lo[(k+1)%n],hi[(k+1)%n],hi[k]]
        face(q,mat,np.mean(q,0)-c,col=col)
    face(lo,mat,np.mean(lo,0)-c,col=col);face(hi,mat,np.mean(hi,0)-c,col=col)
def frame(d):
    d=np.asarray(d,float);d=d/np.linalg.norm(d)
    a=np.cross(d,Z if abs(d[2])<.9 else X);a/=np.linalg.norm(a);b=np.cross(d,a)
    return a,b
def tube(path,radii,mat,n=7,col=None,noise=0.,rng=None,caps=(True,True),smooth=True):
    """Gnarled tube along a polyline with per-point radii; noise roughens each ring."""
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
def card(c,ua,va,w,h,mat,n=(6,4),col=(1.,1.,0.),bend=0.,edge=True):
    """Soft-edged card: R falls to zero at the border so the material fades it out."""
    c=np.asarray(c,float);nu,nv=n
    P=np.zeros((nu+1,nv+1,3));C=np.zeros((nu+1,nv+1,3));UV=np.zeros((nu+1,nv+1,2))
    nrm=np.cross(ua,va)
    for i in range(nu+1):
        for j in range(nv+1):
            u=i/nu-.5;v=j/nv-.5
            P[i,j]=c+ua*u*w+va*v*h+nrm*bend*(1-4*u*u)
            f=(1-abs(2*u)**2.2)*(1-abs(2*v)**1.6) if edge else 1.
            C[i,j]=(col[0]*max(0.,f),col[1],col[2])
            UV[i,j]=(u*1.35+c[0]*.0031,v*1.35*h/w+c[1]*.0047)
    grid(P,mat,False,out=nrm,uvp=UV,col=C)

# ---------------------------------------------------------------- ruins (views 02, 03)
def arch_curve(a,rise,n=24):
    """Pointed arch (u, h): from (-a, 0) over (0, rise) to (a, 0)."""
    Rr=(a*a+rise*rise)/(2*a);cx=Rr-a
    top=math.acos(min(1.,max(-1.,-cx/Rr)))
    L=[(cx+Rr*cos(f),Rr*sin(f)) for f in np.linspace(pi,top,n//2+1)]
    L[0]=(-a,0.);L[-1]=(0.,rise)
    return np.array(L+[(-x,z) for x,z in L[-2::-1]])
def arch_height(u,a,rise):
    """Intrados height above the springing at offset u (|u|<a)."""
    Rr=(a*a+rise*rise)/(2*a);cx=Rr-a
    x=-abs(u)
    return math.sqrt(max(0.,Rr*Rr-(x-cx)**2))
def ruin_wall(p0,p1,thick,profile,ops,seed,course=(.23,.34),length=(.34,.72),fallen=14,plinth=True):
    """Coursed rubble wall along p0 -> p1. profile: [(s, height above ground)] for the broken
    top; ops: [(s, half span, spring height, apex height)] pointed openings from the ground."""
    rng=random.Random(seed)
    p0=np.array(p0,float);p1=np.array(p1,float);L=np.linalg.norm(p1-p0);d=(p1-p0)/L
    m=np.array([-d[1],d[0]])
    D=np.array([d[0],d[1],0.]);M=np.array([m[0],m[1],0.])
    gs=[min(ground(*(p0+d*s+m*t)) for t in (-thick/2,thick/2)) for s in np.linspace(0,L,40)]
    def gnd(s):return float(np.interp(s,np.linspace(0,L,40),gs))
    sp,hp=zip(*profile)
    jag=[rng.uniform(-.45,.35) for _ in range(int(L/.35)+3)]
    def top(s):
        return gnd(s)+float(np.interp(s,sp,hp))+jag[int(s/.35)]
    z=min(gs)-.7;k=0
    sill=[]
    while True:
        h=rng.uniform(*course);zb,zt=z,z+h
        if zb>max(top(s) for s in np.linspace(0,L,60)):break
        s=-rng.uniform(0,.4) if k%2 else 0.
        while s<L-.05:
            ln=rng.uniform(*length);s0=max(0.,s);s1=min(L,s+ln);s=s+ln
            if s1-s0<.18:continue
            # Jambs are straight: cut the block at the edges of each opening below the arch.
            pieces=[(s0,s1)]
            for c,a,spring,apex in ops:
                base=gnd(c)
                if zb<base+spring+.02:
                    nxt=[]
                    for q0,q1 in pieces:
                        if q1<=c-a or q0>=c+a:nxt.append((q0,q1));continue
                        if zt<=base-.02:nxt.append((q0,q1));continue
                        if q0<c-a:nxt.append((q0,c-a))
                        if q1>c+a:nxt.append((c+a,q1))
                    pieces=nxt
            for q0,q1 in pieces:
                if q1-q0<.12:continue
                sc=(q0+q1)/2
                if zt<gnd(sc)-.35:continue
                t_=top(sc)
                if zb>t_-.05:continue
                hole=False
                for c,a,spring,apex in ops:
                    base=gnd(c);u=sc-c
                    if abs(u)<a+.38 and zt>base+spring-.02:
                        rise=apex-spring
                        ext=arch_height(max(-a-.37,min(a+.37,u)),a+.37,rise+.4) if abs(u)<a+.37 else 0.
                        if zb<base+spring+ext:hole=True
                if hole:continue
                # Loose blocks near the broken top are missing or pulled out a little.
                near=(t_-zt)
                if near<.6 and rng.random()<.22:continue
                out_=rng.uniform(-.03,.03)+(rng.uniform(0,.08) if near<.8 else 0.)
                proud=.07 if (plinth and zt<min(gs)+.25) else 0.
                cx=p0+d*sc+m*out_
                block((cx[0],cx[1],(zb+zt)/2),D,M,Z,(q1-q0)/2-.012,thick/2+proud,h/2-.012,'Ruin',
                      ch=.045,jit=.012,rng=rng)
            continue
        z=zt;k+=1
    # Voussoirs round each opening.
    for c,a,spring,apex in ops:
        base=gnd(c)+spring;rise=apex-spring
        inner=arch_curve(a,rise,22);outer=arch_curve(a+.36,rise+.42,22)
        for i in range(len(inner)-1):
            q=[inner[i],inner[i+1],outer[i+1],outer[i]]
            mid=np.mean(q,0);sh=[(mid+(np.array(p)-mid)*.965) for p in q]
            def P3(uh,t):return np.array([*(p0+d*(c+uh[0])+m*t),base+uh[1]])
            prism([P3(p,-thick/2-.03) for p in sh],[P3(p,thick/2+.03) for p in sh],'Ruin')
    # Fallen blocks round the foot of the wall.
    for i in range(fallen):
        s=rng.uniform(0,L);t=rng.choice((-1,1))*rng.uniform(thick/2+.3,thick/2+2.4)
        x,y=p0+d*s+m*t;g=ground(x,y)
        if path_dist(x,y)[0]<2.4:continue
        hx,hy,hz=rng.uniform(.2,.42),rng.uniform(.18,.32),rng.uniform(.14,.22)
        yaw=rng.uniform(0,2*pi);tilt=rng.uniform(-.35,.35)
        ex=np.array([cos(yaw),sin(yaw),tilt]);ex/=np.linalg.norm(ex)
        ey=np.cross(Z,ex);ey/=np.linalg.norm(ey);ez=np.cross(ex,ey)
        block((x,y,g+hz*.45),ex,ey,ez,hx,hy,hz,'Ruin',ch=.04,jit=.015,rng=rng)
def ruins():
    part('SM_MR_Ruins')
    # Painting 02: the double arch on the crest above the trail (03 sees it far off).
    ruin_wall((-80.4,-638),(-69.6,-638),.82,[(0,1.2),(1.2,2.9),(3.2,5.4),(5.0,5.9),(6.6,5.3),(8.6,3.4),(10.8,1.5)],
              [(3.2,1.33,2.75,4.75),(6.6,1.33,2.75,4.75)],101)
    # Painting 03, left: the double arcade of a nave wall with a low return wall.
    ruin_wall((-28,-634),(-28,-619.6),.95,[(0,1.1),(1.5,2.3),(3.2,4.9),(5.0,5.3),(7.0,5.7),(9.1,5.0),(10.8,3.6),(12.4,2.2),(14.4,1.2)],
              [(5.0,1.32,2.45,4.35),(9.0,1.32,2.45,4.35)],203)
    ruin_wall((-28.4,-634),(-36.5,-635.2),.85,[(0,1.9),(2.,1.5),(4.5,1.1),(6.5,.75),(8.2,.4)],[],204,fallen=9)
    # Painting 03, right: a tall single arch, the stub of its wall and a low wall north of it.
    ruin_wall((-23,-604.6),(-23,-591.5),1.0,[(0,2.6),(1.2,4.3),(2.6,5.4),(4.4,6.0),(5.6,4.4),(6.6,2.2),(8.,1.3),(10.,1.0),(13.1,.7)],
              [(4.0,1.4,2.95,5.05)],305)

# ---------------------------------------------------------------- slab outcrops (views 02, 03)
def outcrop(x,y,height,lean,seed,cols=2,rows=12,dip=57.,width=(.5,.82)):
    """Jointed columns toppled one way like books on a shelf (paintings 02 and 03). rows:
    columns side by side across the lean, row 0 leading; cols: ranks one behind the other.
    Lengths climb from the trailing end to a crest by the leading edge."""
    rng=random.Random(seed)
    lh=np.array([lean[0],lean[1],0.]);lh/=np.linalg.norm(lh)
    s=np.cross(Z,lh);s/=np.linalg.norm(s)
    th=[rng.uniform(*width) for _ in range(rows)]
    off=[];v=0.
    for j in range(rows):
        off.append(v+th[j]/2);v+=th[j]+rng.uniform(.04,.2)
    off=[o-v/2 for o in off]
    ranks=[];u=0.
    for k in range(cols):
        w=rng.uniform(*width)*1.1;ranks.append((u+w/2,w));u+=w+rng.uniform(.05,.16)
    ranks=[(uc-u/2,w) for uc,w in ranks]
    crest=rng.choice((2,3,3))
    notch=rng.uniform(.45,.7)*rows
    # The cluster is centred on (x, y) half way between the feet and the tops of the crest.
    shift=height/math.tan(radians(dip))*.5
    for j in range(rows):
        d=radians(dip+rng.uniform(-4,4)+6.*j/rows)
        a=cos(d)*lh+sin(d)*Z
        if j<crest:env=rng.uniform(.8,.95)
        else:env=1.-.82*((j-crest)/max(1,rows-1-crest))**rng.uniform(.8,1.3)
        # A notch splits off a lower group behind the crest, and some columns are snapped off.
        env*=1.-.32*math.exp(-((j-notch)/1.3)**2)
        if j>=crest and rng.random()<.2:env*=rng.uniform(.45,.75)
        env=max(.12,env*rng.uniform(.82,1.1))
        tw=rng.uniform(-.05,.05)
        for k,(uc,w) in enumerate(ranks):
            Lc=height/sin(d)*env*rng.uniform(.88,1.04)*(1.-.07*k)
            if Lc<.9:continue
            fx,fy=np.array([x,y])+lh[:2]*(-off[j]/sin(d)-shift)+s[:2]*uc
            reach=[(fx+lh[0]*cos(d)*Lc*f,fy+lh[1]*cos(d)*Lc*f) for f in (0.,.5,1.)]
            if min(path_dist(px,py)[0] for px,py in reach)<2.3:continue
            g=ground(fx,fy);bury=1.4
            start=np.array([fx,fy,g])-a*bury;total=Lc+bury;t_=0.
            while t_<total-.25:
                seg=min(total-t_,rng.uniform(1.6,3.8))
                if total-t_-seg<.9:seg=total-t_
                c=start+a*(t_+seg/2)
                # Each block turns a little on its joint.
                ax=a+s*rng.uniform(-.04,.04)+np.cross(a,s)*rng.uniform(-.03,.03);ax/=np.linalg.norm(ax)
                ss=s+np.cross(ax,s)*(tw+rng.uniform(-.03,.03));ss-=np.dot(ss,ax)*ax;ss/=np.linalg.norm(ss)
                rr=np.cross(ax,ss)
                block(c,ss,rr,ax,w/2-.02,th[j]/2-.02,seg/2-.04,'Slab',ch=.06,jit=.025,rng=rng)
                t_+=seg+.07
    # Broken pieces of column at the foot, most of them on the leading side.
    for i in range(rows*3):
        ang=rng.uniform(0,2*pi);dist=rng.uniform(1.,height*.5+3.)
        px,py=np.array([x,y])+np.array([cos(ang),sin(ang)])*dist+lh[:2]*rng.uniform(0,shift)
        if path_dist(px,py)[0]<2.4:continue
        g=ground(px,py)
        side=rng.uniform(*width)*.5;hl=side*rng.uniform(.8,2.4)
        yaw=rng.uniform(0,2*pi);tilt=rng.uniform(-.45,.45)
        ex=np.array([cos(yaw),sin(yaw),tilt]);ex/=np.linalg.norm(ex)
        ey=np.cross(Z,ex);ey/=np.linalg.norm(ey);ez=np.cross(ex,ey)
        block((px,py,g+side*.35),ex,ey,ez,hl,side,side*rng.uniform(.8,1.),'Slab',ch=.05,jit=.03,rng=rng)
SLABS=[(-56.2,-650,9.,(.64,.31),11,2,14,57.),(-47,-656,4.2,(.55,.48),12,2,7,54.),
       (-62,-608,11.5,(-.31,.95),13,4,16,61.),(-43,-605,3.6,(-.31,.95),14,2,7,58.),(-91,-586,6.5,(-.2,1.),15,2,10,60.)]
def boulder(x,y,size,rng,mat='Ruin',sink=.22):
    """A rounded, lumpy boulder sunk into the turf."""
    g=ground(x,y)
    sx=size*rng.uniform(.9,1.25);sy=size*rng.uniform(.75,1.);sz=size*rng.uniform(.72,.95)
    yaw=rng.uniform(0,2*pi);ex=np.array([cos(yaw),sin(yaw),0.]);ey=np.cross(Z,ex)
    lumps=[(rng.uniform(0,2*pi),rng.uniform(-.2,1.2),rng.uniform(.08,.2)) for _ in range(7)]
    ph1,ph2=rng.uniform(0,2*pi),rng.uniform(0,2*pi)
    nu=11;ph=np.linspace(-.5,pi/2,6)
    P=np.zeros((nu,len(ph),3));C=np.zeros((nu,len(ph),3));c=np.array([x,y,g-sz*sink])
    for i in range(nu):
        a=2*pi*i/nu
        for j,p in enumerate(ph):
            r=1.+sum(h*math.exp(-((math.atan2(sin(a-la),cos(a-la)))**2+(p-lp)**2)/.35) for la,lp,h in lumps)+rng.uniform(-.04,.04)
            P[i,j]=c+(ex*sx*cos(p)*cos(a)+ey*sy*cos(p)*sin(a)+Z*sz*sin(p))*r
            # Moss in patches on the crown, damp and grimy round the foot.
            up=max(0.,sin(p));patch=.5+.5*sin(3*a+ph1)*cos(2.2*p+ph2)
            C[i,j]=(min(1.,up*(.2+.75*patch)),.45+.3*(1-up),.3+.35*(1-up))
    grid(P,mat,True,True,ref=np.repeat(c[None,None,:],nu,0).repeat(len(ph),1),col=C)
    face(list(P[:,0])[::-1],mat,-Z)
def slabs():
    part('SM_MR_Slabs')
    for x,y,h,lean,seed,cols,rows,dip in SLABS:outcrop(x,y,h,lean,seed,cols,rows,dip)
    # Mossy boulders on the moor (painting 02) and a few on the highland (painting 03).
    rng=random.Random(171);placed=0
    keep=[(bx,by,h*.9+4.) for bx,by,h,*_ in SLABS]+[(-75,-638,7.),(-28,-627,9.),(-23,-598,8.),(-32,-634.6,5.)]
    for key,(x0,x1),(y0,y1),count,reach in [('02',(-95,-20),(-722,-645),46,55.),('03',(-58,0),(-636,-594),22,45.)]:
        cx,cy,_=CAM[key];n=0
        for i in range(count*30):
            if n>=count:break
            bx=rng.uniform(x0,x1);by=rng.uniform(y0,y1)
            dist=hypot(bx-cx,by-cy)
            if dist>reach or dist<6 or path_dist(bx,by)[0]<2.6:continue
            if any(hypot(bx-kx,by-ky)<kr for kx,ky,kr in keep):continue
            size=rng.uniform(.3,.7)*(1.8 if rng.random()<.2 else 1.)
            boulder(bx,by,size,rng,'Ruin' if rng.random()<.4 else 'Slab');n+=1
        placed+=n
    cx,cy,_=CAM['02']
    for rel,dist,size in [(-31,11.,.75),(36,8.5,.7),(29,15.,.6),(40,13.,.55),(12,21.,.4),(-22,19.,.45)]:
        h=radians(AZ['02']+rel);bx=cx+dist*sin(h);by=cy+dist*cos(h)
        if path_dist(bx,by)[0]>2.2:boulder(bx,by,size,rng,'Ruin',.08);placed+=1
    print('boulders',placed,flush=True)

# ---------------------------------------------------------------- driftwood (view 01)
def stump(x,y,height,seed,lean=(0.,0.)):
    """An upturned stump: a short broken bole and roots that rise and spread like antlers."""
    rng=random.Random(seed);g=ground(x,y)
    base=np.array([x,y,g-.15])
    top=base+np.array([lean[0],lean[1],height*.55])
    n=8
    path=[base+(top-base)*f+np.array([rng.uniform(-.04,.04),rng.uniform(-.04,.04),0]) for f in np.linspace(0,1,6)]
    tube(path,[.26,.24,.22,.2,.18,.16],'Wood',n=9,noise=.12,rng=rng,caps=(False,True))
    for k in range(n):
        ang=2*pi*k/n+rng.uniform(-.3,.3)
        up=rng.random()<.45
        L=rng.uniform(.55,1.05)*height*(1. if up else .8)
        d=np.array([cos(ang),sin(ang),0.])
        start=base+np.array([0,0,rng.uniform(.15,.4)])+d*.12
        pts=[];rad=[]
        for i in range(7):
            f=i/6
            rise=(L*.85*f**1.3 if up else -.25*f+L*.25*sin(f*pi))
            pts.append(start+d*L*(.25+.75*f)*(.55 if up else 1.)+np.array([0,0,rise])+np.array([rng.uniform(-.06,.06) for _ in range(3)]))
            rad.append(.13*(1-.72*f)+.018)
        tube(pts,rad,'Wood',n=6,noise=.15,rng=rng)
        if up and rng.random()<.7:
            j=rng.randint(3,5);p=pts[j];dd=d*rng.uniform(.2,.5)+np.array([rng.uniform(-.3,.3),rng.uniform(-.3,.3),rng.uniform(.2,.5)])
            tube([p,p+dd*.5,p+dd],[rad[j]*.8,rad[j]*.5,.01],'Wood',n=5,noise=.1,rng=rng)
def log(p,q,r,seed,roots=True):
    rng=random.Random(seed)
    p=np.array([p[0],p[1],0.]);q=np.array([q[0],q[1],0.])
    pts=[];rad=[]
    for f in np.linspace(0,1,9):
        x,y=(p+(q-p)*f)[:2]
        pts.append(np.array([x,y,ground(x,y)+r*(.7-.25*f)+rng.uniform(-.02,.02)]))
        rad.append(r*(1.-.45*f))
    tube(pts,rad,'Wood',n=8,noise=.1,rng=rng)
    d=(q-p)/np.linalg.norm(q-p);a=np.cross(Z,d)
    for k in range(rng.randint(2,4)):
        f=rng.uniform(.25,.8);i=int(f*8);b=pts[i]
        dd=a*rng.choice((-1,1))*rng.uniform(.2,.6)+Z*rng.uniform(.2,.6)+d*rng.uniform(-.2,.3)
        tube([b,b+dd*.6,b+dd],[rad[i]*.45,rad[i]*.3,.015],'Wood',n=5,noise=.1,rng=rng)
    if roots:
        for k in range(7):
            ang=2*pi*k/7+rng.uniform(-.3,.3);e=a*cos(ang)+Z*sin(ang)-d*.35
            L=r*rng.uniform(2.,3.6)
            tube([pts[0],pts[0]+e*L*.5+Z*.05,pts[0]+e*L],[r*.38,r*.22,.012],'Wood',n=5,noise=.15,rng=rng)
def driftwood():
    part('SM_MR_Wood')
    for r,t,h,seed,lean in [(-10.15,17.3,2.0,1,(-.25,.05)),(-7.49,16.77,1.55,2,(.15,0)),(-4.96,8.88,1.05,3,(.1,.05)),
                            (7.6,12.28,1.1,4,(.08,.1)),(-13.5,24.,1.6,5,(-.1,.1)),(10.8,21.5,1.3,6,(.05,.05))]:
        x,y=beachxy(r,t);stump(x,y,h,10+seed,lean)
    # The fallen trunk in the left foreground and logs on the shingle.
    for (r0,t0),(r1,t1),rad,seed,roots in [((-7.6,4.4),(-3.4,7.6),.24,21,True),((6.2,9.4),(10.9,8.1),.17,22,False),
                                          ((9.,14.2),(13.6,17.8),.2,23,True),((3.6,15.8),(7.9,13.9),.12,24,False),
                                          ((12.5,10.6),(16.3,12.8),.15,25,False)]:
        log(beachxy(r0,t0),beachxy(r1,t1),rad,seed,roots)

# ---------------------------------------------------------------- reeds (view 01)
def reeds():
    part('SM_MR_Reeds')
    rng=random.Random(301)
    clumps=[]
    for i in range(900):
        r=rng.uniform(-16,4.5);t=rng.uniform(4.5,26)
        x,y=beachxy(r,t);g=ground(x,y)
        if not 59.86<g<60.6:continue
        clumps.append((x,y,g))
        if len(clumps)>=150:break
    for x,y,g in clumps:
        for k in range(rng.randint(3,9)):
            px=x+rng.uniform(-.45,.45);py=y+rng.uniform(-.45,.45);gz=ground(px,py)-.05
            h=rng.uniform(.75,1.5);lean=np.array([rng.uniform(-.12,.12),rng.uniform(-.12,.12),0.])
            top=np.array([px,py,gz+h])+lean*h
            pts=[np.array([px,py,gz])+(top-np.array([px,py,gz]))*f+lean*h*.3*f*f for f in np.linspace(0,1,5)]
            tube(pts,[.009,.008,.007,.006,.004],'Reed',n=4,col=(0.,.5,.2),caps=(False,False),smooth=True)
            if rng.random()<.6:
                # Bulrush head: a dark velvet spike below the tip.
                hp=pts[3];hd=(pts[4]-pts[3]);hd/=np.linalg.norm(hd)
                tube([hp-hd*.08,hp,hp+hd*.09],[.02,.024,.018],'Reed',n=6,col=(1.,.2,.2))
            for b in range(rng.randint(1,3)):
                # Flat blades arching out from the base.
                ang=rng.uniform(0,2*pi);d=np.array([cos(ang),sin(ang),0.]);L=h*rng.uniform(.55,.95)
                side=np.cross(Z,d)*.012
                P=np.zeros((5,2,3));C=np.zeros((5,2,3))
                for i,f in enumerate(np.linspace(0,1,5)):
                    c=np.array([px,py,gz])+d*L*.45*f**1.6+Z*L*(f-.22*f*f)
                    P[i,0]=c-side*(1-f*.8);P[i,1]=c+side*(1-f*.8)
                    C[i]=(f,.6+.4*f,.3)
                grid(P,'Reed',True,out=np.cross(d,Z),col=C)

# ---------------------------------------------------------------- moor grass and heather (02, 03)
def tussock(x,y,g,size,rng,dry):
    n=rng.randint(16,24)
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
    for k in range(rng.randint(34,50)):
        ang=rng.uniform(0,2*pi);rad=size*.5*rng.uniform(0,1)**.6
        px=x+cos(ang)*rad;py=y+sin(ang)*rad
        h=size*rng.uniform(.2,.34)*(1-.6*(rad/(size*.5))**2)
        d=np.array([cos(ang),sin(ang),0.])
        a=rng.uniform(0,pi);ua=np.array([cos(a),sin(a),0.])*rng.uniform(.02,.04)
        c=np.array([px,py,g-.03])
        lean=d*h*rng.uniform(.2,.6)
        b=rng.uniform(0,1)
        q=[c-ua,c+ua,c+ua*.5+Z*h+lean,c-ua*.5+Z*h+lean]
        face(q,'Heather',np.cross(ua,Z),col=[(0.,0.,b),(0.,0.,b),(1.,0.,b),(1.,0.,b)])
def path_stones(key,count,reach,rng):
    """Flat stones pressed into the mud of the track."""
    cx,cy,_=CAM[key];n=0
    for i in range(count*40):
        if n>=count:break
        x=cx+rng.uniform(-reach,reach);y=cy+rng.uniform(-reach,reach)
        if hypot(x-cx,y-cy)>reach or path_dist(x,y)[0]>1.15:continue
        g=ground(x,y);yaw=rng.uniform(0,2*pi)
        ex=np.array([cos(yaw),sin(yaw),rng.uniform(-.08,.08)]);ex/=np.linalg.norm(ex)
        ey=np.cross(Z,ex);ey/=np.linalg.norm(ey);ez=np.cross(ex,ey)
        hx=rng.uniform(.08,.2)
        block((x,y,g-.025),ex,ey,ez,hx,hx*rng.uniform(.5,.9),.04,'Slab',ch=.035,jit=.02,rng=rng,col=(0.,1.,.95));n+=1
def moor_plants():
    part('SM_MR_Grass')
    rng=random.Random(401)
    blocked=[(x,y,h*.6+3.) for x,y,h,*_ in SLABS]+[(-75.3,-638,7.),(-28,-627,9.),(-23,-598,8.),(-32,-634.6,5.)]
    regions=[('02',(-100,-15),(-725,-640),4800,48.),('03',(-62,2),(-640,-592),3400,40.)]
    for key,(x0,x1),(y0,y1),count,reach in regions:
        cx,cy,_=CAM[key]
        xs=np.array([rng.uniform(x0,x1) for _ in range(count*5)]);ys=np.array([rng.uniform(y0,y1) for _ in range(count*5)])
        pd=path_dist(xs,ys);placed=0
        for x,y,p in zip(xs,ys,pd):
            if placed>=count:break
            dist=hypot(x-cx,y-cy)
            if dist>reach or p<1.25:continue
            if rng.random()>(1.15-dist/reach):continue
            if any(hypot(x-bx,y-by)<br for bx,by,br in blocked):continue
            g=ground(x,y)
            if g<61.:continue
            near=p<3.5
            # Heather grows in patches, most of all along the edges of the track.
            patch=.5+.5*sin(x*.23+1.3*sin(y*.11))*sin(y*.19+x*.07)
            if rng.random()<.07+.5*smooth01(patch,.45,.8)+(.1 if near else 0.):heather(x,y,g,rng.uniform(.55,1.),rng)
            else:tussock(x,y,g,rng.uniform(.3,.6)*(1.15 if near else 1.),rng,rng.uniform(0,1))
            placed+=1
        print('moor plants',key,placed,flush=True)
    path_stones('02',150,30.,rng);path_stones('03',80,26.,rng)

# ---------------------------------------------------------------- trees (view 01)
def cone_fir(x,y,z,h,rng,snow):
    r=h*rng.uniform(.17,.22)
    for f0,f1,r0 in ((0.,.55,r),(.33,.8,r*.76),(.6,1.,r*.48)):
        n=7;th=np.linspace(0,2*pi,n,endpoint=False)+rng.uniform(0,1)
        ring=[(x+r0*cos(a)*rng.uniform(.85,1.15),y+r0*sin(a)*rng.uniform(.85,1.15),z+h*f0) for a in th]
        tip=(x+rng.uniform(-.2,.2),y+rng.uniform(-.2,.2),z+h*f1)
        for k in range(n):
            face([ring[k],ring[(k+1)%n],tip],'Fir',np.array([cos(th[k]+pi/n),sin(th[k]+pi/n),.45]),col=(snow,0.,0.))
def scots_pine(x,y,h,rng):
    g=ground(x,y);lean=np.array([rng.uniform(-.6,.6),rng.uniform(-.6,.6),0.])
    top=np.array([x,y,g+h])+lean
    tube([np.array([x,y,g-.5]),np.array([x,y,g+h*.5])+lean*.4,top],[h*.018,h*.014,h*.008],'Bark',n=6,col=(0.,0.,0.))
    for k in range(rng.randint(3,5)):
        c=top+np.array([rng.uniform(-h*.12,h*.12),rng.uniform(-h*.12,h*.12),-rng.uniform(0,h*.2)])
        rx=h*rng.uniform(.13,.2);rz=h*rng.uniform(.045,.07)
        n=8;th=np.linspace(0,2*pi,n,endpoint=False)
        ring=[c+np.array([rx*cos(a),rx*sin(a),0]) for a in th]
        up=c+np.array([0,0,rz]);dn=c-np.array([0,0,rz*.6])
        for i in range(n):
            face([ring[i],ring[(i+1)%n],up],'Crown',ring[i]-c+Z*.5)
            face([ring[(i+1)%n],ring[i],dn],'Crown',ring[i]-c-Z*.5)
        tube([np.array([x,y,g+h*.6])+lean*.6,c],[h*.006,h*.004],'Bark',n=4)
def trees():
    part('SM_MR_Trees')
    rng=random.Random(501)
    cx,cy,_=CAM['01']
    placed=0
    for gx in np.arange(-860.,-430.,5.2):
        for gy in np.arange(-760.,-330.,5.2):
            x=gx+rng.uniform(-2.4,2.4);y=gy+rng.uniform(-2.4,2.4)
            if not (-990<x<990 and -990<y<990):continue
            z=ground(x,y)
            if z<61.5 or z>158+14*sin(x*.031)+22*sin(y*.023+x*.011):continue
            heading=math.degrees(atan2(x-cx,y-cy))
            if heading>-28:continue
            sl=hypot(ground(x+3,y)-z,ground(x,y+3)-z)/3.
            if sl>1.1:continue
            # Dense near the water, thinning out up the slope.
            if rng.random()<smooth01(z,120.,165.)*.85:continue
            h=rng.uniform(8.,24.)*(1.-.3*smooth01(z,90.,160.))*(1.35 if rng.random()<.12 else 1.)
            cone_fir(x,y,z-.4,h,rng,smooth01(z,105.,150.)*rng.uniform(.4,1.))
            placed+=1
    print('west forest',placed,flush=True)
    for x,y,h in [(-212,-512,16),(-196,-506,13),(-183,-516,18),(-171,-509,14),(-160,-521,17),(-148,-516,12),
                  (-136,-528,15),(-128,-520,13),(-262,-505,14),(-290,-512,12)]:
        if ground(x,y)>70:scots_pine(x+rng.uniform(-3,3),y+rng.uniform(-3,3),h,rng)
def smooth01(v,a,b):
    t=min(1.,max(0.,(v-a)/(b-a)));return t*t*(3-2*t)

# ---------------------------------------------------------------- mist (01 to 03)
HOME={'01':.2,'02':.5,'03':.8}
def facing(c,key):
    cx,cy,_=CAM[key];n=np.array([cx-c[0],cy-c[1],0.]);n/=np.linalg.norm(n)
    ua=np.array([-n[1],n[0],0.]);return ua,Z
def card_view(key,rel,elev,dist,wdeg,hdeg,dens,n=(8,5)):
    """A card facing camera key: rel heading and elevation of its centre in degrees, its
    distance, and the angles it spans."""
    cx,cy,cz=CAM[key];hd=radians(AZ[key]+rel)
    x=cx+dist*sin(hd);y=cy+dist*cos(hd);z=cz+dist*math.tan(radians(elev))
    w=2*dist*math.tan(radians(wdeg/2));h=2*dist*math.tan(radians(hdeg/2))
    ua,va=facing((x,y),key)
    card((x,y,z),ua,va,w,h,'Mist',col=(dens,1.,HOME[key]),n=n)
def mist():
    part('SM_MR_Mist')
    rng=random.Random(601)
    # View 01: wisps over the peat pools, a bank along the shingle and the far shore, and
    # low cloud on the eastern massif and the western ridge.
    for i in range(16):
        r=rng.uniform(-22,14);t=rng.uniform(12,48)
        x,y=beachxy(r,t);g=max(60.,ground(x,y))
        ua,va=facing((x,y),'01')
        # Thin over the water, so the loch mirrors the rock and the peaks as painted.
        card((x,y,g+rng.uniform(.4,1.3)),ua,va,rng.uniform(9,22),rng.uniform(1.4,2.6),'Mist',col=(rng.uniform(.18,.34)*(.45 if r<6 else 1.),1.,HOME['01']),bend=rng.uniform(-1,1))
    for rel,elev,dist,wd,hd,dens in [(24,.3,170,26,2.2,.42),(31,.4,120,18,2.8,.36),(14,0.,260,18,1.4,.16),
                                    (-22,.1,420,30,1.3,.14),(-5,0.,380,14,1.,.1),
                                    (22,17.,560,34,11,.6),(33,13.,480,18,8,.48),(-30,10.5,470,22,6,.42)]:
        card_view('01',rel,elev,dist,wd,hd,dens)
    # View 02: mist rising out of the wooded valley to the west and low cloud on the far side.
    for rel,elev,dist,wd,hd,dens in [(-36,-2.,120,20,9,.28),(-30,1.,200,22,8,.3),(-44,-4.,90,14,8,.2),
                                    (-20,4.,420,26,6,.42)]:
        card_view('02',rel,elev,dist,wd,hd,dens)
    # View 03: cloud hanging on the hills beyond the loch, haze over the water and the woods.
    for rel,elev,dist,wd,hd,dens in [(-8,1.5,700,40,5,.5),(22,3.,620,34,6,.5),(-2,-3.,330,22,2.5,.32),
                                    (-30,-6.,110,14,10,.18),(-38,-4.,80,10,9,.15)]:
        card_view('03',rel,elev,dist,wd,hd,dens)

# ---------------------------------------------------------------- export
def vnoise(p,scale,seed):
    g=np.random.default_rng(seed).uniform(-1,1,(256,256))
    u=p[:,0]/scale+p[:,2]/scale*.37;v=p[:,1]/scale+p[:,2]/scale*.61
    i=np.floor(u).astype(int);j=np.floor(v).astype(int);fu=u-i;fv=v-j
    fu=fu*fu*(3-2*fu);fv=fv*fv*(3-2*fv)
    a=g[j%256,i%256];b=g[j%256,(i+1)%256];c=g[(j+1)%256,i%256];d=g[(j+1)%256,(i+1)%256]
    return a+(b-a)*fu+(c-a)*fv+(a-b-c+d)*fu*fv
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
    # Moss on ledges and at the foot of the stones, damp streaks, grime under the ledges.
    g=np.array([ground(x,y) for x,y in W[:,:2]])
    up=np.clip((N[:,2]-.25)/.5,0,1)
    n1=vnoise(W,1.7,21);n2=vnoise(W,.45,22);n3=vnoise(W,3.3,23)
    foot=np.clip(1-(W[:,2]-g)/1.1,0,1)
    moss=np.clip(up*(.55+.7*n1+.35*n2)+foot*(.5+.6*n3)+.25*n2,0,1)
    wet=np.clip(.35+.5*n3+.3*foot,0,1)
    grime=np.clip(.3+.35*n1+.4*(1-np.abs(N[:,2]))*np.clip(.5-n2,0,1),0,1)
    col=np.stack([moss,wet,grime,np.ones(nl)],1)
    expl=[i for i,c in enumerate(p.C) if c is not None]
    if expl:
        Cv=np.full((len(V),3),-1.);Cv[expl]=np.array([p.C[i] for i in expl],float)
        cl=Cv[li];m=cl[:,0]>=0
        col[m,:3]=cl[m]
    me.color_attributes.new('Col','FLOAT_COLOR','CORNER').data.foreach_set('color',col.astype('f').ravel())
    me.uv_layers.new(name='UV').data.foreach_set('uv',uv.astype('f').ravel())
    me.update()
    obj=bpy.data.objects.new(p.name,me);bpy.context.scene.collection.objects.link(obj)
    assert bpy.ops.export_scene.fbx(filepath=str(out/(p.name+'.fbx')),object_types={'MESH'},
        axis_forward='-Y',axis_up='Z',use_triangles=True,bake_anim=False,mesh_smooth_type='FACE',
        use_tspace=False,apply_scale_options='FBX_SCALE_UNITS',colors_type='LINEAR')=={'FINISHED'}
    print(p.name,nf,'faces',names,flush=True)

def mist_texture():
    import zlib,struct
    S=512;yy,xx=np.mgrid[0:S,0:S]/S
    def vn(px,py,seed):
        g=np.random.default_rng(seed).uniform(0,1,(py,px))
        u=xx*px;v=yy*py;i=np.floor(u).astype(int);j=np.floor(v).astype(int);fu=u-i;fv=v-j
        fu=fu*fu*(3-2*fu);fv=fv*fv*(3-2*fv)
        a=g[j%py,i%px];b=g[j%py,(i+1)%px];c=g[(j+1)%py,i%px];d=g[(j+1)%py,(i+1)%px]
        return a+(b-a)*fu+(c-a)*fv+(a-b-c+d)*fu*fv
    f=sum(vn(2*2**k,4*2**k,70+k)*.55**k for k in range(6))/sum(.55**k for k in range(6))
    f=np.clip((f-.3)/.42,0,1);f=f*f*(3-2*f)
    raw=b''.join(b'\0'+row.tobytes() for row in (f*255).astype('u1'))
    def chunk(t_,b_):return struct.pack('>I',len(b_))+t_+b_+struct.pack('>I',zlib.crc32(t_+b_))
    (out/'T_MR_Mist.png').write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',S,S,8,0,0,0,0))+chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b''))
mist_texture()
ruins()
slabs()
driftwood()
reeds()
moor_plants()
trees()
mist()
for p in PARTS.values():export(p)
print('moor meshes done',flush=True)
