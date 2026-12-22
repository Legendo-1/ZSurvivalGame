"""Walkthrough 19 to 21 in metres (x east, y north, z elevation): the overlook balcony
and loggia (19), the cloister to the hall doors (20) and the throne hall (21).
Blender, after bake.py:  blender -b --factory-startup --python throne_meshes.py
Writes to Saved/HighCitadel:
  SM_TH_Overlook  balcony, its substructure, the stair to the loggia and the loggia (collision)
  SM_TH_Cloister  stair to the cloister, cloister, chapter house and outer terrace (collision)
  SM_TH_Hall      throne hall shell, nave piers, vaults, windows, dais and floor (collision)
  SM_TH_Iron      railings, lamp posts, lantern frames, candelabras (collision)
  SM_TH_Props     doors, fire pit, throne, furniture and stores (collision)
  SM_TH_Soft      rugs, pelts, banners, maps, flames and lantern glass (no collision)
  SM_TH_Firs      firs with card branches round the overlook and the terrace (no collision)
  SM_TH_Forest    conifers on the floor and slopes of the eastern valley (no collision)
  SM_TH_Mist      mist cards and low cloud of view 19 (no collision)
  T_TH_*.png      generated textures (needles, flame, pelt, map, banner, blueprint, cloud, rug)
  throne_lights.json
Every mesh has named material slots (MATS); throne.py gives each slot its material.
UVs are metres, box projected per face from ORIGIN; the materials set the texture size.
Vertex colour: R snow, G wetness, B grime. Snow lies only where the sky is open above a face:
rays from each upward face to the architecture decide it. Mist cards keep their density in R."""
import bpy, json, math, random
import numpy as np
from math import sin, cos, pi, hypot, radians
from pathlib import Path
here=Path(__file__).resolve().parent
out=here.parents[2]/'Saved/HighCitadel'
geo={'__name__':'throne_geo'}
exec(compile((here/'citadel_ground.py').read_text(encoding='utf-8-sig'),'citadel_ground.py','exec'),geo)
X0=geo['X0'];FO=geo['OVERLOOK_FLOOR'];FL=geo['LOGGIA_FLOOR'];FH=geo['HALL_FLOOR']
ORIGIN=np.array([238.,700.,344.])
HM=np.fromfile(out/'HighCitadel.r16','<u2').reshape(2017,-1).astype('d')*1100/65536
def ground(x,y):
    c=(1000+x)*1.008;r=(1000-y)*1.008
    i=int(c);j=int(r);fx=c-i;fy=r-j
    return float(HM[j,i]*(1-fx)*(1-fy)+HM[j,i+1]*fx*(1-fy)+HM[j+1,i]*(1-fx)*fy+HM[j+1,i+1]*fx*fy)
MATS=['Wall','Ashlar','Floor','FloorIn','Slate','Door','Wood','Planks','Bark','Rug','Banner','Leather',
      'Iron','Brass','Snow','Glow','Fire','Candle','Ember','Ash','Parch','Map','Blueprint','Fur',
      'Needle','Conifer','Bottle','Plant','Soil','Mist','Sky','Haze','Glass']
R=random.Random(1921)
X=np.array([1.,0,0]);Y=np.array([0,1.,0]);Z=np.array([0,0,1.])
LIGHTS=[]
def light(name,x,y,z,intensity,radius,color=(1.,.52,.2),shadows=False,kind='point',**kw):
    LIGHTS.append(dict(name=name,kind=kind,pos=[round(x,3),round(y,3),round(z,3)],intensity=intensity,
                       radius=radius,color=list(color),shadows=shadows,**kw))

# ---------------------------------------------------------------- mesh kit
class Part:
    def __init__(s,name):s.name=name;s.V=[];s.C=[];s.F=[];s.M=[];s.S=[];s.E=[];s.UV=[]
PARTS={};cur=None;EXT=True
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
    if out is not None and np.dot(newell(P),np.asarray(out,float))<0:
        P=P[::-1]
        if uv is not None:uv=uv[::-1]
    i=len(cur.V);cur.V.extend(tuple(p) for p in P);cur.C.extend([col]*len(P))
    cur.F.append(tuple(range(i,i+len(P))));cur.M.append(mat);cur.S.append(smooth);cur.E.append(EXT);cur.UV.append(uv)
def grid(P,mat,smooth=True,closed=False,out=None,ref=None,uvp=None,col=None):
    """Quads over P (nu,nw,3) sharing vertices, closed along u if asked. The winding follows
    out (a vector) or points away from ref (inner points shaped like P), summed over quads."""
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
    cols=np.asarray(col).reshape(-1,3) if col is not None and np.ndim(col)>1 else None
    cur.C.extend([tuple(c) for c in cols] if cols is not None else [col]*(nu*nw))
    for a,a1,b in quads:
        q=[i0+a*nw+b,i0+a1*nw+b,i0+a1*nw+b+1,i0+a*nw+b+1]
        uv=None
        if uvp is not None:uv=[tuple(uvp[a,b]),tuple(uvp[a+1,b]),tuple(uvp[a+1,b+1]),tuple(uvp[a,b+1])]
        if flip:
            q=q[::-1]
            if uv:uv=uv[::-1]
        cur.F.append(tuple(q));cur.M.append(mat);cur.S.append(smooth);cur.E.append(EXT);cur.UV.append(uv)
def ccw2(prof):
    prof=[tuple(map(float,q)) for q in prof]
    a=sum(p[0]*q[1]-q[0]*p[1] for p,q in zip(prof,prof[1:]+prof[:1]))
    return prof if a>0 else prof[::-1]
def extrude(prof,o,ex,ey,ez,z0,z1,mat,caps=(1,1)):
    prof=ccw2(prof);o,ex,ey,ez=(np.asarray(v,float) for v in (o,ex,ey,ez))
    def P(u,v,z):return o+u*ex+v*ey+z*ez
    n=len(prof)
    for k in range(n):
        (u0,v0),(u1,v1)=prof[k],prof[(k+1)%n]
        face([P(u0,v0,z0),P(u1,v1,z0),P(u1,v1,z1),P(u0,v0,z1)],mat,(v1-v0)*ex-(u1-u0)*ey)
    if caps[1]:face([P(u,v,z1) for u,v in prof],mat,ez)
    if caps[0]:face([P(u,v,z0) for u,v in prof],mat,-ez)
def box(x0,x1,y0,y1,z0,z1,mat='Wall',bottom=False):
    extrude([(x0,y0),(x1,y0),(x1,y1),(x0,y1)],(0,0,0),X,Y,Z,z0,z1,mat,(bottom,1))
def boxc(x,y,w,d,z0,z1,mat='Wall',yaw=0.,bottom=False):
    c,s=cos(radians(yaw)),sin(radians(yaw))
    extrude([(-w/2,-d/2),(w/2,-d/2),(w/2,d/2),(-w/2,d/2)],(x,y,0),(c,s,0),(-s,c,0),Z,z0,z1,mat,(bottom,1))
def wallx(prof,y0,y1,mat='Wall'):
    """Profile in (x,z), extruded along y."""
    extrude(prof,(0,0,0),X,Z,Y,y0,y1,mat)
def wally(prof,x0,x1,mat='Wall'):
    """Profile in (y,z), extruded along x."""
    extrude(prof,(0,0,0),Y,Z,X,x0,x1,mat)
def cyl(x,y,z0,z1,r0,r1=None,mat='Ashlar',n=12,caps=(0,1),smooth=True,rot=0.):
    r1=r0 if r1 is None else r1
    th=np.linspace(0,2*pi,n,endpoint=False)+rot
    def ring(r,z):return np.stack([x+r*np.cos(th),y+r*np.sin(th),np.full(n,z)],1)
    P=np.stack([ring(r0,z0),ring(r1,z1)],1)
    ref=np.zeros_like(P);ref[:,0]=(x,y,z0);ref[:,1]=(x,y,z1)
    U=np.r_[th-rot,2*pi]*max((r0+r1)/2,.05)
    uvp=np.stack([np.stack([U,np.full(n+1,z0-ORIGIN[2])],1),np.stack([U,np.full(n+1,z1-ORIGIN[2])],1)],1)
    grid(P,mat,smooth,True,ref=ref,uvp=uvp)
    if caps[1] and r1>1e-4:face(list(P[:,1]),mat,Z)
    if caps[0] and r0>1e-4:face(list(P[:,0]),mat,-Z)
def tube(p,q,r,mat='Iron',n=6,caps=True):
    """Round bar between two points."""
    p=np.asarray(p,float);q=np.asarray(q,float);d=q-p;L=np.linalg.norm(d)
    if L<1e-4:return
    d/=L;a=np.cross(d,Z if abs(d[2])<.9 else X);a/=np.linalg.norm(a);b=np.cross(d,a)
    th=np.linspace(0,2*pi,n,endpoint=False)
    ring=lambda c:np.array([c+r*(cos(t)*a+sin(t)*b) for t in th])
    P=np.stack([ring(p),ring(q)],1);ref=np.stack([np.repeat(p[None],n,0),np.repeat(q[None],n,0)],1)
    grid(P,mat,True,True,ref=ref)
    if caps:face(list(P[:,1]),mat,d);face(list(P[:,0]),mat,-d)
def bar(p,q,w,h,mat='Iron'):
    """Square bar of section w (horizontal) x h between two points."""
    p=np.asarray(p,float);q=np.asarray(q,float);d=q-p;L=np.linalg.norm(d)
    if L<1e-4:return
    d/=L;a=np.cross(d,Z if abs(d[2])<.95 else X);a/=np.linalg.norm(a);b=np.cross(a,d)
    extrude([(-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2)],p,a,b,d,0.,L,mat)
def arch2d(a,rise,n=12):
    """(x, h) from (-a, 0) over (0, rise) to (a, 0): pointed if rise>=a, else segmental."""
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
def arch3(A,B,top,n=12):
    A=np.asarray(A,float);B=np.asarray(B,float)
    a=hypot(*(B[:2]-A[:2]))/2;zs=(A[2]+B[2])/2
    pts=[]
    for x,h in arch2d(a,top-zs,n):
        f=(x+a)/(2*a)
        pts.append(A+(B-A)*f+np.array([0,0,h]))
    return np.array(pts)
def diag3(A,C,n=12):
    th=np.linspace(0,pi/2,n+1);s=1-np.cos(th);h=np.sin(th)
    A=np.asarray(A,float);C=np.asarray(C,float)
    return np.array([[A[0]+(C[0]-A[0])*si,A[1]+(C[1]-A[1])*si,A[2]+(C[2]-A[2])*hi] for si,hi in zip(s,h)])
def sweep(path,prof,side,mat='Ashlar',down_at=None,caps=True,closed=False,smooth=True):
    """Profile (a along side, b along the in-plane normal) swept along path. The normal is
    turned to point down at index down_at (default the middle), so b>0 hangs inside an arch."""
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
def awall(p0,p1,t0,t1,z0,z1,ops=(),mat='Wall',ends=(1,1),top=True,jamb=None,n=12):
    """Wall along the line p0->p1, between offsets t0<t1 along its left normal, with
    openings (c, a, sill, spring, rise): c is measured from p0 along the wall."""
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
    """Wall running along x between y0 and y1; opening centres are absolute x."""
    awall((x0,0.),(x1,0.),y0,y1,z0,z1,[(c-x0,a,s,p,r) for c,a,s,p,r in ops],mat,**kw)
def wall_y(y0,y1,x0,x1,z0,z1,ops=(),mat='Wall',**kw):
    """Wall running along y between x0 and x1; opening centres are absolute y."""
    awall((0.,y0),(0.,y1),-x1,-x0,z0,z1,[(c-y0,a,s,p,r) for c,a,s,p,r in ops],mat,**kw)
TR=[(-.11,-.07),(.11,-.07),(.11,.07),(-.11,.07)]
def tracery(axis,w,c,a,sill,spring,rise,lights=2,depth=.2,mat='Ashlar',head=True):
    """Mullions, sub-arches and a foiled circle in an opening in the plane axis=w
    ('x': a wall along x at y=w, 'y': along y at x=w); c is the opening centre."""
    def P(u,z):return np.array([u,w,z]) if axis=='x' else np.array([w,u,z])
    side=Y if axis=='x' else X
    half=depth/2
    wl=2*a/lights
    for k in range(1,lights):
        u=c-a+wl*k
        if axis=='x':box(u-.06,u+.06,w-half,w+half,sill,spring,mat)
        else:box(w-half,w+half,u-.06,u+.06,sill,spring,mat)
    sub=min(rise*.62,wl*.95)
    for k in range(lights):
        u=c-a+wl*(k+.5)
        pts=[P(u+x,spring+h) for x,h in arch2d(wl/2,sub,10)]
        sweep(pts,[(p[1]*depth/.14,p[0]*.6) for p in TR],side,mat,caps=True)
    if head:
        ztop=spring+rise
        base=spring+sub
        r=min(a*.58,(ztop-base)*.46)
        if r>.12:
            zc=base+(ztop-base)*.48
            th=np.linspace(0,2*pi,28,endpoint=False)
            ring=[P(c+r*cos(f),zc+r*sin(f)) for f in th]
            sweep(ring,[(p[1]*depth/.14,p[0]*.5) for p in TR],side,mat,closed=True)
            nf=6 if r>.5 else 3
            for k in range(nf):
                f0=pi/2+2*pi*k/nf
                cx,cz=c+r*.48*cos(f0),zc+r*.48*sin(f0)
                rf=r*(.38 if nf==6 else .42)
                sweep([P(cx+rf*cos(f),cz+rf*sin(f)) for f in th],[(p[1]*depth/.14,p[0]*.35) for p in TR],side,mat,closed=True)
RIB=[(-.13,0.),(.13,0.),(.13,.16),(.05,.3),(-.05,.3),(-.13,.16)]
TRIB=[(-.2,0.),(.2,0.),(.2,.22),(.08,.42),(-.08,.42),(-.2,.22)]
WRIB=[(-.09,0.),(.09,0.),(.09,.13),(-.09,.13)]
def vault(sp,zc,tops=None,boss=None,n=12,web='Wall',rib='Ashlar',walls=(),skip=(),transverse=()):
    """Rib vault over the springers sp [(x,y,z)...] in order round the bay. Edge k joins
    sp[k] and sp[k+1]; walls are wall ribs, skip edges get no rib, transverse get heavy ribs."""
    sp=[np.asarray(p,float) for p in sp];m=len(sp)
    C=np.array([*(np.mean([p[:2] for p in sp],0) if boss is None else boss),zc])
    tops=tops or [zc-.3]*m
    diags=[diag3(A,C,n) for A in sp]
    u=np.linspace(0,1,n+1)[:,None,None];w=np.linspace(0,1,n+1)[None,:,None]
    for k in range(m):
        A,B=sp[k],sp[(k+1)%m]
        E=arch3(A,B,tops[k],n)
        dA,dB=diags[k],diags[(k+1)%m]
        Pw=(1-w)*E[:,None,:]+(1-u)*dA[None,:,:]+u*dB[None,:,:]-(1-u)*(1-w)*A-u*(1-w)*B
        grid(Pw,web,True,out=(0,0,-1))
        if k in skip:continue
        hor=B[:2]-A[:2];side=np.array([-hor[1],hor[0],0.])
        sweep(E,WRIB if k in walls else TRIB if k in transverse else RIB,side,rib)
    for A,Dg in zip(sp,diags):
        hor=C[:2]-A[:2];side=np.array([-hor[1],hor[0],0.])
        sweep(Dg,RIB,side,rib,down_at=-1)
    cyl(C[0],C[1],C[2]-.42,C[2]+.05,.3,.3,rib,8,caps=(1,0),smooth=False)
    cyl(C[0],C[1],C[2]-.5,C[2]-.42,.18,.3,rib,8,caps=(1,0),smooth=False)
def slab(x0,x1,y0,y1,top,bottom,mat='Floor',side='Ashlar',step=.6):
    """Slab with a tessellated top, so vertex colours can vary across it."""
    nx=max(2,int(round((x1-x0)/step))+1);ny=max(2,int(round((y1-y0)/step))+1)
    xs=np.linspace(x0,x1,nx);ys=np.linspace(y0,y1,ny)
    P=np.stack(np.meshgrid(xs,ys,indexing='ij'),-1);P=np.concatenate([P,np.full(P.shape[:2]+(1,),top)],-1)
    grid(P,mat,False,out=Z)
    for (a,b),(c,d),o in [((x0,y0),(x1,y0),-Y),((x1,y0),(x1,y1),X),((x1,y1),(x0,y1),Y),((x0,y1),(x0,y0),-X)]:
        face([(a,b,bottom),(c,d,bottom),(c,d,top),(a,b,top)],side,o)
def stairs(x0,x1,y0,z0,count,rise,tread,y_end,mat='Ashlar',nosing=.03):
    for k in range(count):
        y=y0+k*tread
        if y>=y_end-.01:break
        box(x0,x1,y,y_end,z0,z0+rise*(k+1)-.03,mat)
        box(x0,x1,y-nosing,y_end,z0+rise*(k+1)-.03,z0+rise*(k+1),mat)

def pier(x,y,z0,z1,r=.55,mat='Ashlar',shafts=4,diag=True,base=True,capital=True):
    """Clustered pier: octagonal core with attached shafts, moulded base and capital."""
    zb=z0+(.55 if base else 0.);zc=z1-(.5 if capital else 0.)
    cyl(x,y,zb,zc,r,r,mat,8,caps=(0,0),smooth=False,rot=pi/8)
    for k in range(shafts):
        f=k*pi/2
        cyl(x+r*cos(f),y+r*sin(f),zb,zc,.17*r/.55,None,mat,10,caps=(0,0))
    if diag:
        for k in range(4):
            f=pi/4+k*pi/2
            cyl(x+r*1.02*cos(f),y+r*1.02*sin(f),zb,zc,.11*r/.55,None,mat,8,caps=(0,0))
    if base:
        cyl(x,y,z0,z0+.34,r*1.62,r*1.62,mat,8,caps=(0,1),smooth=False,rot=pi/8)
        cyl(x,y,z0+.34,z0+.46,r*1.45,r*1.36,mat,16,caps=(0,1))
        cyl(x,y,z0+.46,z0+.55,r*1.36,r*1.3,mat,16,caps=(0,1))
    if capital:
        cyl(x,y,zc-.06,zc,r*1.3,r*1.32,mat,16,caps=(1,0))
        cyl(x,y,zc,z1-.16,r*1.2,r*1.6,mat,16,caps=(0,0))
        cyl(x,y,z1-.16,z1,r*1.72,r*1.72,mat,8,caps=(1,1),smooth=False,rot=pi/8)
def pinnacle(x,y,z,w,h,mat='Ashlar'):
    box(x-w/2,x+w/2,y-w/2,y+w/2,z,z+h*.42,mat)
    box(x-w*.6,x+w*.6,y-w*.6,y+w*.6,z+h*.42,z+h*.48,mat)
    cyl(x,y,z+h*.48,z+h,w*.5,.01,mat,4,caps=(0,0),smooth=False,rot=pi/4)
    for k in range(4):
        f=pi/4+k*pi/2
        cyl(x+w*.5*cos(f),y+w*.5*sin(f),z+h*.42,z+h*.62,w*.13,.005,mat,4,caps=(0,0),smooth=False)

# ---------------------------------------------------------------- iron and lights
def railing(p,q,z,h=1.05,post=2.3,mat='Iron',scroll=True):
    p=np.array([p[0],p[1],z],float);q=np.array([q[0],q[1],z],float)
    d=q-p;L=np.linalg.norm(d);d/=L;sd=np.array([-d[1],d[0],0.])
    for zz,w,hh in ((.1,.05,.05),(h-.2,.045,.04),(h-.03,.07,.06),(.42,.04,.035)):
        bar(p+Z*zz,q+Z*zz,w,hh,mat)
    nb=max(2,int(L/.125))
    for k in range(1,nb):
        c=p+d*L*k/nb
        bar(c+Z*.1,c+Z*(h-.03),.022,.022,mat)
        if scroll and k%2==1 and k<nb-1:
            m=c+d*L*.5/nb+Z*(h-.115)
            th=np.linspace(0,2*pi,10,endpoint=False)
            rr=L*.5/nb*.92
            ring=[m+rr*.62*cos(f)*Z+rr*sin(f)*d for f in th]
            sweep(ring,[(-.008,-.008),(.008,-.008),(.008,.008),(-.008,.008)],sd,mat,closed=True)
            ring=[c+d*L*.5/nb+Z*.26+rr*1.15*cos(f)*Z+rr*sin(f)*d for f in th]
            sweep(ring,[(-.008,-.008),(.008,-.008),(.008,.008),(-.008,.008)],sd,mat,closed=True)
    m=max(1,int(round(L/post)))
    for k in range(m+1):
        c=p+d*L*k/m
        boxc(c[0],c[1],.08,.08,z,z+h+.04,mat,math.degrees(math.atan2(d[1],d[0])))
        cyl(c[0],c[1],z+h+.04,z+h+.1,.055,.06,mat,8)
        cyl(c[0],c[1],z+h+.1,z+h+.27,.05,.004,mat,6,caps=(0,0))
def lantern_body(x,y,z,r=.15,h=.36,name='Lantern',intensity=30.,radius=7.,color=(1.,.55,.24),shadows=False):
    """Hexagonal cage lantern centred on its glass; the glass goes to the Soft mesh."""
    keep=cur.name
    cyl(x,y,z-h/2-.05,z-h/2,r*.75,r*1.08,'Iron',6,caps=(1,1),smooth=False)
    cyl(x,y,z+h/2,z+h/2+.05,r*1.2,r*1.2,'Iron',6,caps=(1,1),smooth=False)
    cyl(x,y,z+h/2+.05,z+h/2+.24,r*1.15,.025,'Iron',6,caps=(0,0),smooth=False)
    cyl(x,y,z+h/2+.24,z+h/2+.32,.03,.03,'Iron',6)
    tube((x,y,z+h/2+.32),(x,y,z+h/2+.42),.035,'Iron',8)
    for k in range(6):
        f=k*pi/3
        bar((x+r*cos(f),y+r*sin(f),z-h/2),(x+r*cos(f),y+r*sin(f),z+h/2),.016,.016,'Iron')
    part('SM_TH_Soft',False)
    cyl(x,y,z-h/2,z+h/2,r*.94,r*.94,'Glow',6,caps=(1,1),smooth=False)
    part(keep,EXT_OF[keep])
    light(name,x,y,z,intensity,radius,color,shadows)
def wall_lantern(x,y,z,face_dir,name,**kw):
    """Lantern on a scrolled bracket, standing off the wall in the direction face_dir."""
    dx,dy=face_dir
    cx,cy=x+dx*.48,y+dy*.48
    bar((x,y,z+.42),(cx,cy,z+.42),.035,.035,'Iron')
    bar((x,y,z-.05),(x+dx*.3,y+dy*.3,z+.4),.025,.025,'Iron')
    boxc(x+dx*.015,y+dy*.015,.16 if dx==0 else .03,.03 if dx==0 else .16,z-.15,z+.55,'Iron')
    tube((cx,cy,z+.42),(cx,cy,z+.3),.012,'Iron',4)
    lantern_body(cx,cy,z,name=name,**kw)
def lamp_post(x,y,z,name,intensity=48.,radius=9.):
    cyl(x,y,z,z+.18,.2,.18,'Iron',8,caps=(0,1),smooth=False)
    cyl(x,y,z+.18,z+.5,.11,.08,'Iron',8)
    cyl(x,y,z+.5,z+3.0,.055,.045,'Iron',8)
    for zz in (.55,1.3,2.5,2.95):cyl(x,y,z+zz,z+zz+.06,.08,.08,'Iron',8)
    for k in range(4):
        f=k*pi/2
        bar((x,y,z+2.7),(x+.16*cos(f),y+.16*sin(f),z+3.02),.02,.02,'Iron')
    lantern_body(x,y,z+3.3,.19,.46,name,intensity,radius,shadows=True)
def candle(x,y,z,h=.2,r=.024,flame=True):
    keep=cur.name
    part('SM_TH_Soft',False)
    cyl(x,y,z,z+h,r,r*.95,'Candle',8)
    if flame:
        for f in (0,90):
            c,s=cos(radians(f)),sin(radians(f))
            face([(x-c*.018,y-s*.018,z+h+.005),(x+c*.018,y+s*.018,z+h+.005),(x+c*.018,y+s*.018,z+h+.075),(x-c*.018,y-s*.018,z+h+.075)],
                 'Fire',None,uv=[(0,0),(1,0),(1,1),(0,1)])
    part(keep,EXT_OF[keep])
def candelabra(x,y,z,name,arms=5,h=2.1):
    for k in range(3):
        f=k*2*pi/3
        bar((x,y,z+.32),(x+.32*cos(f),y+.32*sin(f),z+.02),.035,.035,'Iron')
        cyl(x+.32*cos(f),y+.32*sin(f),z,z+.05,.05,.04,'Iron',6)
    cyl(x,y,z+.3,z+h-.25,.035,.03,'Iron',8)
    for zz in (.35,.9,1.5):cyl(x,y,z+zz,z+zz+.08,.07,.05,'Iron',8)
    top=z+h-.25
    for k in range(arms):
        u=(k-(arms-1)/2)*.2
        zz=top+.18-abs(u)*.35
        if u:bar((x,y,top),(x+u,y,zz),.022,.022,'Iron')
        cyl(x+u,y,zz,zz+.03,.06,.065,'Iron',8)
        candle(x+u,y,zz+.03,.16+.04*((k*7)%3))
    light(name,x,y,top+.45,16.,5.)

# ---------------------------------------------------------------- 19: overlook and loggia
def overlook():
    part('SM_TH_Overlook')
    # Balcony on the east end of the bastion, overhanging the cut on corbels.
    slab(225.5,244.95,661.9,672.0,FO+.05,FO-.6)
    box(225.3,244.6,662.25,663.1,296.,FO-.6,'Wall')
    box(244.0,244.6,662.25,687.75,296.,FO-.6,'Wall')
    box(225.3,244.95,661.85,662.3,FO-.78,FO-.6,'Ashlar')
    box(244.55,245.0,661.85,687.75,FO-.78,FO-.6,'Ashlar')
    for k in range(22):
        x=225.8+.88*k
        box(x-.15,x+.15,661.95,662.3,FO-1.2,FO-.78,'Ashlar');box(x-.11,x+.11,662.1,662.3,FO-1.5,FO-1.2,'Ashlar')
    for k in range(29):
        y=662.6+.88*k
        box(244.55,244.9,y-.15,y+.15,FO-1.2,FO-.78,'Ashlar');box(244.55,244.7,y-.11,y+.11,FO-1.5,FO-1.2,'Ashlar')
    # Kerbs and railings on the south and east edges.
    box(227.3,244.95,661.9,662.24,FO+.05,FO+.27,'Ashlar')
    box(244.61,244.95,662.24,672.0,FO+.05,FO+.27,'Ashlar')
    part('SM_TH_Iron');railing((227.5,662.07),(244.78,662.07),FO+.27);railing((244.78,662.07),(244.78,671.85),FO+.27)
    part('SM_TH_Overlook')
    # Stepped masonry at the south-west corner.
    box(225.5,227.3,661.9,663.7,FO+.05,FO+.6,'Ashlar');box(225.5,226.75,661.9,663.0,FO+.6,FO+1.05,'Ashlar')
    box(225.5,226.1,661.9,662.5,FO+1.05,FO+1.4,'Ashlar')
    # Flight 1: nine risers into the loggia, a sloped cheek on the west and a ruined wall on the east.
    stairs(236.05,240.45,669.44,FO,8,(FL-FO)/9,.32,672.0)
    wally([(669.3,FO+.05),(672.0,FO+.05),(672.0,FL+.62),(669.6,FO+.62),(669.3,FO+.62)],235.45,236.05,'Ashlar')
    rs=random.Random(19)
    for course in range(12):
        z=FO+.05+course*.29
        y=669.62+rs.uniform(0,.3)
        while y<671.98:
            l=rs.uniform(.42,.75);y1=min(671.98,y+l)
            env=FO+.75+3.1*((y+y1)/2-669.6)/2.4+rs.uniform(-.35,.25)
            if z+.29<env and rs.random()>.06:
                j=rs.uniform(-.035,.035)
                box(240.5+j,241.62+j,y+.01,y1-.01,z,z+.28,'Ashlar' if rs.random()<.6 else 'Wall')
            y=y1
    # Planters for the firs by the stair and the lamp post at the head of the east rail.
    for x,y in ((242.75,670.85),(234.75,670.7),(228.4,670.9)):
        box(x-.62,x+.62,y-.62,y+.62,FO+.05,FO+.58,'Ashlar');box(x-.52,x+.52,y-.52,y+.52,FO+.58,FO+.6,'Soil')
    part('SM_TH_Iron');lamp_post(243.75,669.35,FO+.05,'OverlookLamp',110.,15.);part('SM_TH_Overlook')
    # Evening sky fill on the loggia front and the balcony (the low sun is behind the southern massif).
    light('OverlookSkyFill',236.5,662.5,FO+7.,160.,26.,(.72,.8,1.),False)
    # Loggia: a platform over the bastion, two vaulted bays, open arches to the south,
    # east and north, blind arcading on the west.
    slab(232.9,244.95,672.0,688.1,FL,340.4)
    zs=FL+5.0;top=FL+11.9
    wall_x(232.9,243.55,672.0,672.8,FL,top,[(X0,4.2,FL,zs,4.6)])
    wall_x(232.9,243.55,686.9,687.7,FL,top,[(X0,4.2,FL,zs,4.6)])
    wall_y(672.0,687.7,242.6,243.4,FL,top,[(676.125,3.175,FL,zs,3.6),(683.575,3.175,FL,zs,3.6)])
    wall_y(672.0,687.7,233.1,233.78,FL,top)
    wall_y(672.0,687.7,233.78,233.9,FL,top,[(676.125,2.9,FL+.75,zs-.3,3.3),(683.575,2.9,FL+.75,zs-.3,3.3)],ends=(0,0))
    for yc in (676.125,683.575):
        box(233.25,234.3,yc-2.9,yc+2.9,FL,FL+.46,'Ashlar')
        tracery('y',233.86,yc,2.9,FL+.75,zs-.3,3.3,2,.14)
    for x,y in ((233.5,672.4),(243.0,672.4),(233.5,679.85),(243.0,679.85),(233.5,687.3),(243.0,687.3)):
        pier(x,y,FL,zs,.5)
    vault([(233.5,672.4,zs),(243.,672.4,zs),(243.,679.85,zs),(233.5,679.85,zs)],FL+10.4,walls=(0,1,3),transverse=(2,))
    vault([(233.5,679.85,zs),(243.,679.85,zs),(243.,687.3,zs),(233.5,687.3,zs)],FL+10.4,walls=(1,2,3),skip=(0,))
    box(233.1,243.4,672.4,687.3,FL+10.5,FL+10.95,'Wall')
    for x0,x1,y0,y1 in ((232.8,243.65,671.9,672.9),(232.8,243.65,686.8,687.8),(232.8,233.9,671.9,687.8),(242.5,243.65,671.9,687.8)):
        box(x0,x1,y0,y1,top,top+.16,'Ashlar')
    for x,y in ((233.5,672.4),(233.5,687.3),(243.0,687.3)):pinnacle(x,y,top+.16,.72,2.6)
    # South-east pier: a buttress with a gabled tabernacle and a spire (painting 19).
    box(242.55,243.95,671.45,672.85,FL-2.2,top+.4,'Ashlar')
    box(242.45,244.05,671.35,672.95,top+.4,top+.62,'Ashlar')
    box(242.62,243.88,671.52,672.78,top+.62,top+2.4,'Ashlar')
    for s,(ax,o) in enumerate([('x',671.5),('y',243.86)]):
        if ax=='x':
            box(242.85,243.65,671.42,671.5,top+.8,top+1.9,'Wall')
            sweep([np.array([243.25+x,671.44,top+1.9+h]) for x,h in arch2d(.42,.5,8)],[(-.05,-.06),(.05,-.06),(.05,.06),(-.05,.06)],Y,'Ashlar')
            wallx([(242.55,top+2.4),(243.95,top+2.4),(243.25,top+3.3)],671.42,672.85,'Ashlar')
        else:
            box(243.86,243.94,671.75,672.55,top+.8,top+1.9,'Wall')
            wally([(671.45,top+2.4),(672.85,top+2.4),(672.15,top+3.3)],242.55,243.98,'Ashlar')
    cyl(243.25,672.15,top+2.6,top+5.6,.36,.01,'Ashlar',4,caps=(0,0),smooth=False,rot=pi/4)
    for k in range(4):
        f=pi/4+k*pi/2
        cyl(243.25+.62*cos(f),672.15+.62*sin(f),top+2.4,top+3.4,.1,.005,'Ashlar',4,caps=(0,0),smooth=False)
    # A crack down the tabernacle pier (painting 19).
    for k in range(9):
        zz=top-.5-k*.9;xx=243.3+.08*sin(k*1.7)
        box(xx-.012,xx+.012,671.43,671.45,zz-.9,zz,'Iron')
    # Railings in the east arches.
    part('SM_TH_Iron')
    railing((243.0,673.0),(243.0,679.25),FL,1.0,3.1);railing((243.0,680.45),(243.0,686.7),FL,1.0,3.1)
    part('SM_TH_Overlook')

# ---------------------------------------------------------------- 20: cloister
def cloister():
    part('SM_TH_Cloister')
    # Flight 2: five risers from the loggia under its north arch.
    stairs(234.05,242.45,688.07,FL,4,(FH-FL)/5,.32,689.35)
    slab(234.05,246.3,689.35,699.0,FH,342.0)
    slab(242.45,246.3,687.75,689.35,FH,342.0)
    box(237.55,238.95,689.4,698.95,FH,FH+.006,'FloorIn')
    for x in (237.45,238.95):box(x,x+.1,689.4,698.95,FH,FH+.012,'Ashlar')
    box(245.6,246.3,687.75,699.0,296.,342.0,'Wall')
    box(245.6,250.0,699.0,722.6,296.,FH-.6,'Wall')
    box(245.95,246.3,689.35,699.0,FH,FH+.22,'Ashlar')
    box(243.55,246.3,687.75,688.1,FH,FH+.22,'Ashlar')
    part('SM_TH_Iron')
    railing((246.12,688.0),(246.12,698.9),FH+.22);railing((243.65,687.93),(246.0,687.93),FH+.22,post=2.4)
    lamp_post(245.55,695.55,FH,'TerraceLamp',52.,10.)
    part('SM_TH_Cloister')
    # Chapter house: the left wall of the cloister with blind lancets, under a slate roof.
    zt=FH+10.0
    wall_y(687.75,699.0,222.0,223.2,342.0,zt)
    wall_x(222.0,234.05,687.75,688.95,342.0,zt)
    wall_x(222.0,228.1,697.8,699.0,342.0,zt)
    wall_y(687.75,699.0,232.85,233.93,342.0,zt)
    bays=[(687.75,693.15),(693.15,699.0)]
    ops=[]
    for y0,y1 in bays:
        p0,p1=y0+.3,y1-.3;wl=(p1-p0-.38)/2
        for c in (p0+wl/2,p1-wl/2):ops.append((c,wl/2,FH+.75,FH+4.1,wl*.95))
    wall_y(687.75,699.0,233.93,234.05,FH,FH+8.4,ops,ends=(0,0),top=False)
    for c,a,sill,spring,rise in ops:tracery('y',233.97,c,a,sill,spring,rise,2,.12)
    for (y0,y1) in bays:
        m=(y0+y1)/2
        sweep([np.array([234.02,m+.78*cos(f),FH+6.25+.78*sin(f)]) for f in np.linspace(0,2*pi,30,endpoint=False)],
              [(-.06,-.08),(.06,-.08),(.06,.08),(-.06,.08)],X,'Ashlar',closed=True)
        box(233.95,234.0,m-.7,m+.7,FH+5.55,FH+6.95,'Wall')
        for k in range(4):
            f=pi/4+k*pi/2
            sweep([np.array([234.03,m+.36*cos(f)+.26*cos(g),FH+6.25+.36*sin(f)+.26*sin(g)]) for g in np.linspace(0,2*pi,20,endpoint=False)],
                  [(-.04,-.05),(.04,-.05),(.04,.05),(-.04,.05)],X,'Ashlar',closed=True)
        part('SM_TH_Iron');wall_lantern(234.05,m,FH+2.85,(1,0),'CloisterLantern_%d'%int(m),intensity=38.,radius=7.5);part('SM_TH_Cloister')
        # 38 and 44 cd, radii 7.5 and 7 m (were 70/11 and 80/10): with Lumen they flooded view 20 amber.
        light('CloisterFill_%d'%int(m),237.6,m,FH+5.6,44.,7.,(1.,.64,.38),False)
    # Cold daylight off the snow on the entrance steps (painting 20).
    light('CloisterSteps',238.25,685.9,FH+2.6,260.,10.,(.84,.89,1.),False)
    for y in (688.05,693.15,698.75):
        cyl(234.2,y,FH,FH+3.9,.2,.2,'Ashlar',12,caps=(0,0))
        cyl(234.2,y,FH,FH+.45,.32,.3,'Ashlar',8,caps=(0,1),smooth=False)
        cyl(234.2,y,FH+3.9,FH+4.2,.24,.36,'Ashlar',8,caps=(0,1),smooth=False)
    box(233.93,234.12,687.75,699.0,FH,FH+.42,'Ashlar')
    # Roof of the chapter house.
    for s in (-1,1):
        x_e=228.0+s*6.25
        prof=[(x_e,zt-.2),(228.0,zt+5.2),(228.0,zt+5.55),(x_e,zt+.15)]
        wallx(prof,687.4,699.0,'Slate')
    for y0,y1 in ((687.75,688.95),(697.8,699.0)):
        wallx([(222.0,zt),(234.05,zt),(228.0,zt+5.2)],y0,y1,'Wall')
    # Arcade on the terrace side.
    for y in (693.15,):pier(243.0,y,FH,FH+4.2,.5)
    pier(243.0,698.55,FH,FH+4.2,.5,diag=False)
    zs=FH+4.2
    wall_y(687.7,699.0,242.6,243.4,FH,FH+9.4,[(690.225,2.375,FH,zs,3.15),(696.075,2.375,FH,zs,3.15)])
    vault([(234.05,687.7,zs),(243.,687.7,zs),(243.,693.15,zs),(234.05,693.15,zs)],FH+8.9,walls=(0,1,3),transverse=(2,))
    vault([(234.05,693.15,zs),(243.,693.15,zs),(243.,699.0,zs),(234.05,699.0,zs)],FH+8.9,walls=(1,2,3),skip=(0,))
    # Lean-to roof from the chapter house over the walk.
    prof=[(232.85,FH+10.55),(243.75,FH+9.3),(243.75,FH+9.62),(232.85,FH+10.87)]
    wallx(prof,687.7,699.0,'Slate')
    box(243.35,243.85,687.7,699.0,FH+9.2,FH+9.45,'Ashlar')

# ---------------------------------------------------------------- 21: throne hall
ROWS=[700.4,703.9,707.7,711.5,715.3,721.0]
def hall():
    part('SM_TH_Hall')
    zs_a=FH+6.0;za=FH+10.4
    # South wall with the stepped door orders (painting 20).
    wall_x(228.05,233.3,699.0,700.4,FH-.6,za)
    wall_x(243.2,248.45,699.0,700.4,FH-.6,za)
    orders=[(699.0,699.3,2.75,3.45),(699.3,699.6,2.5,3.1),(699.6,699.9,2.25,2.78),(699.9,700.4,2.0,2.45)]
    for y0,y1,a,rise in orders:
        wall_x(233.3,243.2,y0,y1,FH-.6,FH+20.4,[(X0,a,FH,FH+4.4,rise)],ends=(1,1),top=True)
    for k,(y0,y1,a,rise) in enumerate(orders[:3]):
        yy=y1-.02
        for s in (-1,1):
            cyl(X0+s*(a-.02),yy,FH,FH+4.25,.1,.1,'Ashlar',10,caps=(0,0))
            box(X0+s*(a-.02)-.16,X0+s*(a-.02)+.16,yy-.16,yy+.12,FH+4.25,FH+4.42,'Ashlar')
            box(X0+s*(a-.02)-.17,X0+s*(a-.02)+.17,yy-.17,yy+.13,FH,FH+.35,'Ashlar')
        pts=[np.array([X0+x,y0+.03,FH+4.4+h]) for x,h in arch2d(a+.02,rise+.02,16)]
        sweep(pts,[(-.08,-.09),(.08,-.09),(.08,.09),(-.08,.09)],Y,'Ashlar')
    wallx([(233.3,FH+20.4),(243.2,FH+20.4),(X0,FH+26.6)],699.0,700.4,'Wall')
    box(235.4,241.1,698.99,700.4,FH-.6,FH+.008,'Ashlar')
    # Aisle walls with blind arcading per bay.
    for x0,x1,lo,hi in ((228.05,229.33,229.33,229.45),(247.17,248.45,247.05,247.17)):
        wall_y(699.0,722.4,x0,x1,FH-.6,za)
        ops=[((y0+y1)/2,(y1-y0)/2-.35,FH+1.0,FH+3.9,min(2.4,(y1-y0)/2)) for y0,y1 in zip(ROWS,ROWS[1:])]
        wall_y(700.4,721.0,lo,hi,FH,za-.3,ops,ends=(0,0),top=False)
        for c,a,s,p,r in ops:box(lo-.05,hi+.05,c-a,c+a,FH,FH+1.0,'Ashlar')
    # North wall: three lancets with tracery over the dais (painting 21).
    wall_x(228.05,233.3,721.0,722.4,FH-.6,za)
    wall_x(243.2,248.45,721.0,722.4,FH-.6,za)
    wins=[(X0,1.5,FH+3.6,FH+10.4,3.0),(X0-3.35,.72,FH+4.2,FH+10.6,2.0),(X0+3.35,.72,FH+4.2,FH+10.6,2.0)]
    wall_x(233.3,243.2,721.0,722.4,FH-.6,FH+20.4,wins)
    tracery('x',721.55,X0,1.5,FH+3.6,FH+10.4,3.0,3,.24)
    for c in (X0-3.35,X0+3.35):tracery('x',721.55,c,.72,FH+4.2,FH+10.6,2.0,2,.2)
    for c,a,sill,spring,rise in wins:
        for k in range(1,6):
            zz=sill+(spring-sill)*k/6
            box(c-a,c+a,721.5,721.6,zz-.015,zz+.015,'Iron')
    wallx([(233.3,FH+20.4),(243.2,FH+20.4),(X0,FH+26.6)],721.0,722.4,'Wall')
    # Nave arcades, triforium and clerestory.
    ops=[((y0+y1)/2,(y1-y0)/2,FH,zs_a,2.6) for y0,y1 in
         [(700.4,703.15),(704.65,706.95),(708.45,710.75),(712.25,714.55),(716.05,721.0)]]
    tri=[];cle=[]
    for y0,y1 in zip(ROWS,ROWS[1:]):
        p0,p1=y0+.32,y1-.32;w=(p1-p0-.3)/3
        for k in range(3):
            c=p0+w/2+k*(w+.15);tri.append((c,w/2,FH+9.75,FH+10.85,min(.75,w*.7)))
        a=min(.95,(y1-y0)/2-.55);cle.append(((y0+y1)/2,a,FH+12.4,FH+15.6,a*1.7))
    for xn,xa,xf in ((234.0,233.3,233.86),(242.5,243.2,242.64)):
        lo,hi=sorted((xn,xa))
        wall_y(700.4,721.0,lo,hi,FH,FH+9.6,ops,ends=(0,0))
        flo,fhi=sorted((xf,xa))
        wall_y(700.4,721.0,flo,fhi,FH+9.6,FH+11.8,ends=(0,0),top=False)
        tlo,thi=sorted((xn,xf))
        wall_y(700.4,721.0,tlo,thi,FH+9.6,FH+11.8,tri,ends=(0,0),top=False)
        wall_y(700.4,721.0,lo,hi,FH+11.8,FH+20.4,cle,ends=(0,0))
        for c,a,s,p,r in cle:tracery('y',(lo+hi)/2,c,a,s,p,r,2,.18,head=False)
        # Leaded glass in the clerestory keeps the evening sky from flooding the aisles.
        xm=(lo+hi)/2+.03
        for c,a,s,p,r in cle:
            ring=[(c-a,s),(c+a,s)]+[(c+x,p+h) for x,h in arch2d(a,r,12)[::-1]]
            for sg in (-1,1):face([(xm+sg*.005,y,z) for y,z in ring],'Glass',(sg,0,0))
        box(lo-.08,hi+.08,700.4,721.0,FH+9.48,FH+9.62,'Ashlar')
        box(lo-.06,hi+.06,700.4,721.0,FH+11.75,FH+11.88,'Ashlar')
    # Piers, with tall shafts up the nave walls to the high vault.
    for y in ROWS[1:-1]:
        for s,x in ((-1,X0-4.6),(1,X0+4.6)):
            pier(x,y,FH,zs_a,.46)
            xs=x-s*.5
            cyl(xs,y,zs_a,FH+14.5,.16,.16,'Ashlar',10,caps=(0,0))
            cyl(xs,y,FH+14.5,FH+14.8,.22,.34,'Ashlar',8,caps=(1,1),smooth=False)
    for y in (ROWS[0],ROWS[-1]):
        for s,x in ((-1,234.0),(1,242.5)):
            yy=y+(.18 if y<710 else -.18)
            cyl(x-s*.12,yy,FH,FH+14.5,.16,.16,'Ashlar',10,caps=(0,0))
            cyl(x-s*.12,yy,FH+14.5,FH+14.8,.22,.34,'Ashlar',8,caps=(1,1),smooth=False)
    # High vault over the nave, low vaults over the aisles.
    zn=FH+14.8;zc=FH+19.6
    for k,(y0,y1) in enumerate(zip(ROWS,ROWS[1:])):
        vault([(234.0,y0,zn),(242.5,y0,zn),(242.5,y1,zn),(234.0,y1,zn)],zc,
              walls=(1,3)+((0,) if k==0 else ())+((2,) if k==4 else ()),
              transverse=(2,) if k<4 else (),skip=(0,) if k>0 else ())
        for xa,xb in ((229.45,233.3),(243.2,247.05)):
            vault([(xa,y0,zs_a),(xb,y0,zs_a),(xb,y1,zs_a),(xa,y1,zs_a)],FH+9.2,
                  walls=(1,3)+((0,) if k==0 else ())+((2,) if k==4 else ()),
                  transverse=(2,) if k<4 else (),skip=(0,) if k>0 else ())
    # Roofs.
    part('SM_TH_Hall',True)
    for s in (-1,1):
        xo=X0+s*10.4;xi=X0+s*4.95
        wallx([(xo,za-.1),(xi,FH+11.65),(xi,FH+11.95),(xo,za+.2)],698.8,722.6,'Slate')
        xe=X0+s*5.35
        wallx([(xe,FH+20.15),(X0,FH+26.8),(X0,FH+27.2),(xe,FH+20.5)],698.6,722.8,'Slate')
    box(X0-.2,X0+.2,698.6,722.8,FH+26.95,FH+27.35,'Ashlar')
    # Thick fills over the vaults keep Lumen's distance fields closed (no sky leaking in).
    box(233.3,243.2,700.4,721.0,FH+19.7,FH+20.7,'Wall')
    for x0,x1 in ((229.45,233.3),(243.2,247.05)):box(x0,x1,700.4,721.0,FH+9.3,FH+10.5,'Wall')
    for x in (X0-4.95,X0+4.95):
        for y in (699.0,722.4):pinnacle(x,y+(.35 if y<710 else -.35),FH+20.4,.8,3.6)
    # Floor and dais.
    part('SM_TH_Hall',False)
    slab(229.45,247.05,700.4,721.0,FH,FH-.6,'FloorIn',step=1.)
    for k,y in enumerate((716.0,716.5,717.0)):box(234.55,241.95,y,721.0,FH,FH+.2*(k+1),'Ashlar')
    # Buttresses with pinnacles on the aisle walls.
    part('SM_TH_Hall',True)
    for y in ROWS[1:-1]:
        for x0,x1,xp in ((226.75,228.05,227.4),(248.45,249.75,249.1)):
            box(x0,x1,y-.55,y+.55,FH-.6,FH+8.2,'Ashlar')
            wally([(y-.55,FH+8.2),(y+.55,FH+8.2),(y,FH+8.9)],x0,x1,'Ashlar')
            pinnacle(xp,y,FH+8.9,.6,3.2)
    for x,y in ((227.6,699.45),(248.9,699.45),(227.6,721.95),(248.9,721.95)):
        box(x-.75,x+.75,y-.75,y+.75,FH-.6,za+.6,'Ashlar');pinnacle(x,y,za+.6,.75,3.6)

# ---------------------------------------------------------------- 21: furnishings
def door_leaf(hx,hy,sgn,angle):
    """Studded oak leaf hinged at (hx, hy), opened inward by angle; sgn -1 left, +1 right."""
    a=radians(angle)
    U=np.array([-sgn*cos(a),sin(a),0.]);T=np.array([-U[1],U[0],0.])
    w=1.98;t=.13;spring=FH+4.4
    curve=[(x+2.0,h) for x,h in arch2d(2.0,2.45,16) if x<=1e-9]
    outline=[(0.,FH+.02),(w,FH+.02),(w,spring+2.43)]
    for u,h in curve[::-1]:
        if u<w-1e-6:outline.append((u,spring+h-.02))
    o=np.array([hx,hy,0.])
    extrude(outline,o,U,Z,T,0.,t,'Door')
    yaw=math.degrees(math.atan2(U[1],U[0]))
    def P(u,v):return o+U*u+T*v
    for zz in (FH+.6,FH+2.0,FH+3.4,FH+4.6):
        for v in (-.014,t+.014):bar(P(.03,v)+Z*zz,P(w-.06,v)+Z*zz,.028,.1,'Iron')
    for k in range(7):
        for j in range(12):
            u=.15+k*.28;z=FH+.35+j*.38
            if z<spring+1.6:
                q=P(u,-.02);boxc(q[0],q[1],.045,.04,z-.022,z+.022,'Iron',yaw)
    q=P(w-.25,-.07)
    tube((q[0],q[1],FH+2.0),(q[0],q[1],FH+1.75),.018,'Iron')
def furnishings():
    part('SM_TH_Props',False)
    door_leaf(236.25,700.32,-1,92);door_leaf(240.25,700.32,1,92)
    # Fire pit between the nave piers.
    fx,fy=X0,709.3
    for course,(z0,z1,off) in enumerate(((FH,FH+.24,0.),(FH+.24,FH+.46,pi/14))):
        for k in range(14):
            a0=off+2*pi*k/14+.012;a1=off+2*pi*(k+1)/14-.012
            ri,ro=.74,1.05+.02*course*0
            prof=[(ri*cos(a0),ri*sin(a0)),(ro*cos(a0),ro*sin(a0)),(ro*cos((a0+a1)/2),ro*sin((a0+a1)/2)),
                  (ro*cos(a1),ro*sin(a1)),(ri*cos(a1),ri*sin(a1))]
            extrude(prof,(fx,fy,0),X,Y,Z,z0+.005,z1-.005*(course==0),'Ashlar')
    cyl(fx,fy,FH,FH+.16,.76,.76,'Ash',20,caps=(0,1))
    part('SM_TH_Soft',False)
    cyl(fx,fy,FH+.16,FH+.2,.5,.3,'Ember',14,caps=(0,1))
    part('SM_TH_Props',False)
    for k,(a,l,z) in enumerate([(0,1.15,.24),(60,1.1,.3),(120,1.15,.26),(30,.9,.4),(95,.95,.42),(150,.9,.37)]):
        c,s=cos(radians(a)),sin(radians(a))
        tube((fx-c*l/2,fy-s*l/2,FH+z),(fx+c*l/2,fy+s*l/2,FH+z-.06),.075,'Bark',8)
    part('SM_TH_Soft',False)
    for k in range(7):
        a=k*pi/7+.2;h=.95+.4*((k*5)%3)/2;w=.62+.18*((k*3)%2)
        r=.16*((k*7)%3)
        cx,cy=fx+r*cos(k*2.1),fy+r*sin(k*2.1)
        c,s=cos(a)*w/2,sin(a)*w/2
        face([(cx-c,cy-s,FH+.18),(cx+c,cy+s,FH+.18),(cx+c,cy+s,FH+.18+h),(cx-c,cy-s,FH+.18+h)],'Fire',None,uv=[(0,0),(1,0),(1,1),(0,1)])
    part('SM_TH_Props',False)
    light('FirePit',fx,fy,FH+1.25,170.,17.,(1.,.46,.16),True)
    light('FirePitGlow',fx,fy,FH+2.6,50.,11.,(1.,.5,.2),False)
    # Bounce from the fire and lanterns onto the high vault and arcades (fill, no shadows).
    light('NaveFill',X0,709.5,FH+9.,90.,17.,(1.,.62,.36),False)
    light('NaveFillNorth',X0,716.,FH+9.5,60.,15.,(1.,.66,.42),False)
    light('AisleFillWest',231.,711.,FH+5.,30.,9.,(1.,.6,.34),False)
    light('AisleFillEast',245.5,711.,FH+5.,30.,9.,(1.,.6,.34),False)
    # Dais: stone table and the throne (painting 21).
    zt=FH+.6
    box(X0-1.45,X0+1.45,718.0,718.95,zt,zt+.1,'Ashlar');box(X0-1.3,X0+1.3,718.1,718.85,zt+.1,zt+.92,'Ashlar')
    box(X0-1.55,X0+1.55,717.92,719.03,zt+.92,zt+1.04,'Ashlar')
    for k in range(4):
        c=X0-.975+.65*k
        box(c-.24,c+.24,718.05,718.1,zt+.25,zt+.8,'Wall')
    for c in (X0-1.05,X0+1.05):
        part('SM_TH_Iron');cyl(c,718.45,zt+1.04,zt+1.1,.08,.06,'Brass',10);cyl(c,718.45,zt+1.1,zt+1.32,.025,.02,'Brass',8)
        cyl(c,718.45,zt+1.32,zt+1.36,.06,.065,'Brass',10);candle(c,718.45,zt+1.36,.24);part('SM_TH_Props',False)
    light('AltarCandles',X0,718.3,zt+1.75,14.,5.)
    ty=719.85
    box(X0-.62,X0+.62,ty-.45,ty+.45,zt,zt+.12,'Wood')
    box(X0-.55,X0+.55,ty-.42,ty+.4,zt+.12,zt+.5,'Wood')
    box(X0-.5,X0+.5,ty-.38,ty+.36,zt+.5,zt+.6,'Rug')
    for s in (-1,1):
        box(X0+s*.62-.07,X0+s*.62+.07,ty-.44,ty+.4,zt+.12,zt+.95,'Wood')
        cyl(X0+s*.62,ty-.4,zt+.95,zt+1.05,.07,.06,'Wood',8)
    box(X0-.62,X0+.62,ty+.3,ty+.48,zt+.12,zt+2.55,'Wood')
    box(X0-.5,X0+.5,ty+.27,ty+.3,zt+.65,zt+2.2,'Rug')
    wallx([(X0-.62,zt+2.55),(X0+.62,zt+2.55),(X0,zt+3.25)],ty+.3,ty+.48,'Wood')
    for s in (-1,1):
        cyl(X0+s*.62,ty+.39,zt+.12,zt+2.75,.08,.08,'Wood',8,smooth=False)
        cyl(X0+s*.62,ty+.39,zt+2.75,zt+3.4,.08,.005,'Wood',4,caps=(0,0),smooth=False)
    cyl(X0,ty+.39,zt+3.15,zt+3.75,.06,.005,'Wood',4,caps=(0,0),smooth=False)
    part('SM_TH_Iron')
    candelabra(235.05,715.55,FH,'CandelabraWest');candelabra(241.45,715.55,FH,'CandelabraEast')
    part('SM_TH_Props',False)
    # West aisle: workbench under a rack of rifles and tools, forge, barrels, table.
    box(229.5,230.55,708.0,711.2,FH+.86,FH+.95,'Wood')
    for x in (229.6,230.45):
        for y in (708.1,711.1):box(x-.05,x+.05,y-.05,y+.05,FH,FH+.86,'Wood')
    box(229.6,230.45,708.1,711.1,FH+.2,FH+.24,'Planks')
    box(229.45,229.55,707.9,711.3,FH+1.15,FH+3.05,'Planks')
    for k,(z,y0,y1) in enumerate([(FH+1.45,708.2,710.6),(FH+1.85,708.3,711.0),(FH+2.25,708.15,710.4),(FH+2.65,708.4,710.9)]):
        gun(229.62,y0,y1,z)
    for k in range(8):
        y=708.3+k*.34
        box(229.56,229.6,y-.02,y+.02,FH+1.2,FH+1.32+.2*(k%3),'Iron')
    gun_flat(230.0,708.4,709.8,FH+.98)
    for k in range(5):boxc(230.1,710.3+k*.16,.12,.06,FH+.95,FH+1.0+.04*(k%2),'Iron')
    box(230.3,230.5,710.9,711.15,FH+.95,FH+1.15,'Wood')
    for (x,y,rr,hh) in ((232.55,711.1,.33,.92),(230.15,706.4,.34,.95),(230.85,706.0,.3,.85),(232.0,717.6,.32,.9)):
        barrel(x,y,FH,rr,hh)
    # Forge with a hood and an anvil (painting 21, behind the second pier on the left).
    box(229.55,231.55,712.8,714.4,FH,FH+.82,'Wall');box(229.6,231.5,712.85,714.35,FH+.82,FH+.9,'Ashlar')
    part('SM_TH_Soft',False)
    cyl(230.55,713.6,FH+.9,FH+.96,.42,.3,'Ember',12)
    for k in range(3):
        a=k*1.05
        face([(230.55-.25*cos(a),713.6-.25*sin(a),FH+.95),(230.55+.25*cos(a),713.6+.25*sin(a),FH+.95),
              (230.55+.25*cos(a),713.6+.25*sin(a),FH+1.45),(230.55-.25*cos(a),713.6-.25*sin(a),FH+1.45)],'Fire',None,uv=[(0,0),(1,0),(1,1),(0,1)])
    part('SM_TH_Props',False)
    extrude([(229.5,712.75),(231.65,712.75),(231.65,714.45),(229.5,714.45)],(0,0,0),X,Y,Z,FH+1.9,FH+2.05,'Iron')
    hood=[(229.5,712.75,FH+2.05),(231.65,712.75,FH+2.05),(231.65,714.45,FH+2.05),(229.5,714.45,FH+2.05)]
    tip=[(229.6,713.25,FH+3.2),(230.4,713.25,FH+3.2),(230.4,713.95,FH+3.2),(229.6,713.95,FH+3.2)]
    for k in range(4):
        face([hood[k],hood[(k+1)%4],tip[(k+1)%4],tip[k]],'Iron',np.array([*(np.mean([hood[k],hood[(k+1)%4]],0)[:2]-np.array([230.5,713.6])),0.]))
    box(229.45,230.45,713.2,714.0,FH+3.2,FH+9.6,'Wall')
    for x in (229.6,231.5):
        for y in (712.85,714.35):bar((x,y,FH+.9),(x,y,FH+1.9),.05,.05,'Iron')
    cyl(232.1,712.6,FH,FH+.5,.2,.14,'Wood',8)
    box(231.85,232.35,712.45,712.75,FH+.5,FH+.72,'Iron')
    box(231.75,231.85,712.5,712.7,FH+.6,FH+.7,'Iron')
    light('Forge',230.55,713.55,FH+1.2,110.,7.,(1.,.36,.1),False)
    box(232.2,233.25,716.0,716.85,FH+.74,FH+.8,'Wood')
    for x in (232.28,233.17):
        for y in (716.08,716.77):box(x-.04,x+.04,y-.04,y+.04,FH,FH+.74,'Wood')
    cyl(232.6,715.6,FH+.42,FH+.47,.2,.2,'Wood',10)
    for k in range(3):cyl(232.6+.15*cos(k*2.1),715.6+.15*sin(k*2.1),FH,FH+.42,.025,.02,'Wood',5)
    for k in range(4):boxc(232.4+.2*k,716.4,.14,.22,FH+.8,FH+.84+.03*k,'Parch',8*k)
    for (x,y,s,z0) in ((230.4,718.5,.62,FH),(230.4,718.5,.5,FH+.62),(231.3,719.6,.7,FH),(229.9,719.7,.55,FH)):
        crate(x,y,s,z0)
    # East aisle: map table, shelves of bottles, a cabinet under a wall map, chests.
    box(244.0,246.05,710.4,711.6,FH+.84,FH+.92,'Wood')
    for x in (244.1,245.95):
        for y in (710.5,711.5):box(x-.05,x+.05,y-.05,y+.05,FH,FH+.84,'Wood')
    box(244.1,245.95,710.5,711.5,FH+.18,FH+.22,'Planks')
    for k in range(3):cyl(244.3+.3*k,711.45,FH+.92,FH+.99,.035,.035,'Parch',8)
    part('SM_TH_Iron');cyl(245.75,711.35,FH+.92,FH+.95,.05,.05,'Brass',8);candle(245.75,711.35,FH+.95,.13);part('SM_TH_Props',False)
    light('MapTable',245.6,711.2,FH+1.35,10.,4.)
    shelves(246.45,712.6,715.9,FH,2.5,5)
    box(246.35,247.05,707.9,710.7,FH,FH+2.3,'Wood');box(246.3,247.05,707.85,710.75,FH+2.3,FH+2.38,'Wood')
    for k in range(5):box(246.4,246.6,708.0+k*.5,708.4+k*.5,FH+2.38,FH+2.58+.06*(k%2),'Leather')
    for z in (FH+.8,FH+1.55):box(246.34,246.36,708.0,710.6,z,z+.02,'Iron')
    box(243.6,245.2,714.6,715.4,FH+.82,FH+.88,'Wood')
    for x in (243.7,245.1):
        for y in (714.7,715.3):box(x-.04,x+.04,y-.04,y+.04,FH,FH+.82,'Wood')
    rb=random.Random(5)
    part('SM_TH_Soft',False)
    for k in range(9):
        x=243.75+.16*k;y=714.85+.2*(k%3)
        h=.24+.1*rb.random();r=.04+.02*rb.random()
        cyl(x,y,FH+.88,FH+.88+h,r,r,'Bottle',8);cyl(x,y,FH+.88+h,FH+.88+h+.09,r*.35,r*.3,'Bottle',6)
    part('SM_TH_Props',False)
    crate(244.55,716.55,.6,FH)
    part('SM_TH_Soft',False)
    for k in range(5):
        x=244.35+.1*k;y=716.45+.08*((k*3)%2)
        for j in range(4):
            a=j*pi/2+k
            face([(x,y,FH+.6),(x+.12*cos(a),y+.12*sin(a),FH+.95),(x+.15*cos(a+.4),y+.15*sin(a+.4),FH+.85)],'Plant',None)
    part('SM_TH_Props',False)
    for (x,y,w,d,h,z0,yaw) in ((245.4,705.5,1.1,.65,.62,FH,4),(245.45,705.55,.95,.6,.55,FH+.62,-3),(246.45,706.75,.9,.6,.6,FH,92),
                               (244.15,703.05,.9,.55,.55,FH,-12)):
        chest(x,y,w,d,h,z0,yaw)
    # Hall lanterns on the piers and walls.
    part('SM_TH_Iron')
    for k,(x,y,dx,dy) in enumerate([(X0-4.6+.66,703.9,1,0),(X0+4.6-.66,703.9,-1,0),(X0-4.6-.66,711.5,-1,0),(X0+4.6+.66,711.5,1,0),
                                    (229.45,706.9,1,0),(247.05,713.9,-1,0),(229.45,716.4,1,0),(247.05,707.0,-1,0),
                                    (X0-4.6+.66,711.5,1,0),(X0+4.6-.66,707.7,-1,0)]):
        wall_lantern(x,y,FH+(3.0 if k<4 or k>7 else 2.7),(dx,dy),'HallLantern_%d'%k,intensity=60.,radius=10.)
    wall_lantern(234.9,698.98,FH+3.1,(0,-1),'DoorLantern',intensity=40.,radius=7.)
    # Painting 21: stores, a writing table and candle stands in the nave, between the piers
    # and clear of the walk down the middle and round the fire pit.
    part('SM_TH_Props',False)
    crate(241.95,705.3,.72,FH);crate(241.9,705.35,.56,FH+.69);crate(241.95,706.25,.6,FH)
    chest(241.85,702.6,.95,.58,.56,FH,94)
    barrel(242.05,713.2,FH,.33,.92)
    # (check.py keeps a walk at x 235.9 clear: the table ends 0.7 m short of it.)
    box(234.3,235.2,705.1,705.95,FH+.78,FH+.85,'Wood')
    for x in (234.4,235.1):
        for y in (705.2,705.85):box(x-.04,x+.04,y-.04,y+.04,FH,FH+.78,'Wood')
    boxc(234.95,705.55,.3,.24,FH+.85,FH+.91,'Leather',12);boxc(234.98,705.5,.26,.2,FH+.91,FH+.95,'Parch',-8)
    part('SM_TH_Iron')
    candelabra(235.4,712.6,FH,'NaveCandles_0');candelabra(241.1,712.6,FH,'NaveCandles_1')
    for k in range(3):candle(234.45+.13*k,705.3+.12*(k%2),FH+.85,.14+.05*k)
    light('NaveTable',234.7,705.5,FH+1.3,12.,4.)
    part('SM_TH_Props',False)
def gun(x,y0,y1,z):
    """Musket lying along y on pegs against the west wall."""
    L=y1-y0
    box(x-.03,x+.03,y0,y0+L*.34,z-.06,z+.04,'Wood')
    box(x-.025,x+.025,y0+L*.34,y0+L*.62,z-.025,z+.03,'Wood')
    tube((x,y0+L*.5,z+.01),(x,y1,z+.01),.014,'Iron',6)
    box(x-.03,x+.03,y0+L*.36,y0+L*.42,z+.03,z+.07,'Iron')
    for y in (y0+L*.3,y0+L*.75):box(x-.04,x+.03,y-.015,y+.015,z-.07,z-.03,'Wood')
def gun_flat(x,y0,y1,z):
    L=y1-y0
    box(x-.04,x+.04,y0,y0+L*.36,z,z+.08,'Wood');box(x-.025,x+.025,y0+L*.36,y0+L*.66,z,z+.05,'Wood')
    tube((x,y0+L*.5,z+.04),(x,y1,z+.04),.014,'Iron',6)
def barrel(x,y,z,r,h):
    n=16
    th=np.linspace(0,2*pi,n,endpoint=False)
    zs=np.linspace(0,1,7)
    bulge=1+.12*np.sin(pi*zs)
    P=np.array([[[x+r*b*cos(t),y+r*b*sin(t),z+h*f] for f,b in zip(zs,bulge)] for t in th])
    ref=np.array([[[x,y,z+h*f] for f in zs] for t in th])
    U=np.r_[th,2*pi]*r
    uvp=np.array([[[u,z+h*f-ORIGIN[2]] for f in zs] for u in U])
    grid(P,'Planks',True,True,ref=ref,uvp=uvp)
    face(list(P[:,-1]),'Planks',Z);face(list(P[:,0]),'Planks',-Z)
    for f in (.1,.3,.7,.9):
        b=1+.12*sin(pi*f)
        cyl(x,y,z+h*f-.025,z+h*f+.025,r*b+.008,r*b+.008,'Iron',16,caps=(0,0))
def crate(x,y,s,z0):
    box(x-s/2,x+s/2,y-s/2,y+s/2,z0,z0+s*.96,'Planks')
    for zz in (z0,z0+s*.96-.06):
        for (a,b,c,d) in ((x-s/2-.01,x+s/2+.01,y-s/2-.01,y-s/2+.05),(x-s/2-.01,x+s/2+.01,y+s/2-.05,y+s/2+.01),
                          (x-s/2-.01,x-s/2+.05,y-s/2-.01,y+s/2+.01),(x+s/2-.05,x+s/2+.01,y-s/2-.01,y+s/2+.01)):
            box(a,b,c,d,zz,zz+.06,'Wood')
def chest(x,y,w,d,h,z0,yaw):
    c,s=cos(radians(yaw)),sin(radians(yaw))
    boxc(x,y,w,d,z0,z0+h*.72,'Leather',yaw)
    ex=np.array([c,s,0.]);ey=np.array([-s,c,0.])
    prof=[(-d/2,0.),(d/2,0.),(d/2*.82,h*.18),(0.,h*.28),(-d/2*.82,h*.18)]
    extrude(prof,np.array([x,y,z0+h*.72]),ey,Z,ex,-w/2,w/2,'Leather')
    for u in (-w*.36,w*.36):
        o=np.array([x,y,0.])+ex*u
        boxc(o[0],o[1],.06,d+.02,z0,z0+h*.72+.01,'Iron',yaw)
    o=np.array([x,y,0.])-ey*(d/2+.01)
    boxc(o[0],o[1],.12,.03,z0+h*.55,z0+h*.75,'Brass',yaw)
def shelves(x,y0,y1,z,h,n):
    box(x,247.05,y0,y0+.06,z,z+h,'Wood');box(x,247.05,y1-.06,y1,z,z+h,'Wood')
    box(246.98,247.05,y0,y1,z,z+h,'Planks')
    rb=random.Random(9)
    for k in range(n):
        zz=z+.12+k*(h-.2)/(n-1)
        box(x,247.0,y0+.06,y1-.06,zz-.035,zz,'Wood')
        if k==n-1:continue
        part('SM_TH_Soft',False)
        yy=y0+.15
        while yy<y1-.2:
            r=.035+.025*rb.random();hh=.18+.14*rb.random()
            if rb.random()<.75:
                cyl(x+.2+.15*rb.random(),yy,zz,zz+hh,r,r,'Bottle',8)
                cyl(x+.2,yy,zz+hh,zz+hh+.07,r*.35,r*.3,'Bottle',6)
            else:
                part('SM_TH_Props',False);box(x+.1,x+.45,yy-.04,yy+.04,zz,zz+hh*1.1,'Leather');part('SM_TH_Soft',False)
            yy+=2*r+.04+.05*rb.random()
        part('SM_TH_Props',False)

def soft():
    part('SM_TH_Soft',False)
    def mat_on_floor(x,y,w,d,yaw,mat,z=FH+.012,uv=True):
        c,s=cos(radians(yaw)),sin(radians(yaw))
        pts=[(x+c*u-s*v,y+s*u+c*v,z) for u,v in ((-w/2,-d/2),(w/2,-d/2),(w/2,d/2),(-w/2,d/2))]
        face(pts,mat,Z,uv=[(0,0),(1,0),(1,1),(0,1)] if uv else None)
        if mat=='Rug':
            for k in range(4):
                a,b=pts[k],pts[(k+1)%4]
                face([(a[0],a[1],FH+.001),(b[0],b[1],FH+.001),(b[0],b[1],z),(a[0],a[1],z)],mat,
                     np.array([*(np.add(a[:2],b[:2])/2-np.array([x,y])),0.]))
    mat_on_floor(235.0,709.6,2.0,3.0,4,'Rug');mat_on_floor(241.6,709.9,2.2,3.0,-6,'Rug')
    mat_on_floor(X0,713.9,1.5,3.5,0,'Rug',FH+.016)
    mat_on_floor(236.2,703.5,2.1,1.4,12,'Fur',FH+.02);mat_on_floor(240.2,704.2,2.3,1.5,-17,'Fur',FH+.02)
    mat_on_floor(243.8,706.7,1.4,1.0,9,'Map',FH+.006)
    face([(247.03,708.3,FH+2.6),(247.03,710.2,FH+2.6),(247.03,710.2,FH+3.9),(247.03,708.3,FH+3.9)],'Map',-X,uv=[(0,0),(1,0),(1,1),(0,1)])
    face([(244.3,710.55,FH+.925),(245.6,710.55,FH+.925),(245.6,711.4,FH+.925),(244.3,711.4,FH+.925)],'Map',Z,uv=[(0,0),(1,0),(1,1),(0,1)])
    for y0,y1,z0,z1 in ((711.7,712.55,FH+1.55,FH+2.3),(712.65,713.4,FH+1.7,FH+2.45)):
        face([(229.47,y0,z0),(229.47,y1,z0),(229.47,y1,z1),(229.47,y0,z1)],'Blueprint',X,uv=[(0,0),(1,0),(1,1),(0,1)])
    mat_on_floor(231.4,712.0,.9,.6,20,'Blueprint',FH+.008)
    # Banners on the nave walls between the shafts (painting 21).
    for x,sgn in ((234.24,1),(242.26,-1)):
        for y in (709.6,713.4):
            w=1.15;top=FH+10.6;L=3.4
            cols=7;rows=9
            P=np.zeros((cols,rows,3));uvp=np.zeros((cols,rows,2))
            for i in range(cols):
                u=i/(cols-1)
                for j in range(rows):
                    v=j/(rows-1)
                    tail=L+(.55*(1-abs(2*u-1)))
                    zz=top-v*tail
                    P[i,j]=(x+sgn*(.04*sin(u*pi*2+v*1.3)+.06*v),y-w/2+u*w,zz)
                    uvp[i,j]=(u,1-v*tail/(L+.55))
            grid(P,'Banner',True,uvp=uvp)
            part('SM_TH_Iron');bar((x+sgn*.02,y-w/2-.1,top+.03),(x+sgn*.02,y+w/2+.1,top+.03),.04,.04,'Iron');part('SM_TH_Soft',False)

# ---------------------------------------------------------------- firs
def fir(x,y,z,h,seed,scale_w=1.):
    r=random.Random(seed)
    part('SM_TH_Firs',False)
    cyl(x,y,z-.3,z+h*.93,.032*h,.006*h,'Bark',7)
    levels=int(h/.27)
    for k in range(levels):
        t=.1+.9*k/levels
        zl=z+t*h
        L=(.1+.95*(1-t)**1.05)*.3*h*scale_w*r.uniform(.85,1.12)+.12
        nb=r.choice((5,6,6,7))
        rot=r.uniform(0,2*pi)
        for b in range(nb):
            a=rot+2*pi*b/nb+r.uniform(-.25,.25)
            d=np.array([cos(a),sin(a),0.]);sd=np.array([-sin(a),cos(a),0.])
            W=.5*L+.18
            droop=L*r.uniform(.18,.36)
            seg=4
            for tilt in (.62,-.62):
                P=np.zeros((seg+1,2,3));C=np.zeros((seg+1,2,3))
                for i in range(seg+1):
                    u=i/seg
                    c=np.array([x,y,zl])+d*L*u+Z*(-droop*u**1.6+.06*u)
                    for j,vv in enumerate((-.5,.5)):
                        P[i,j]=c+sd*vv*W*cos(tilt*.9)+Z*abs(vv)*W*sin(abs(tilt))*(-.55)
                        C[i,j]=(min(1.,.25+.85*u+r.uniform(-.15,.15)),0.,.3)
                uvp=np.array([[(u,0.),(u,1.)] for u in np.linspace(0,1,seg+1)])
                grid(P,'Needle',True,uvp=uvp,col=C)
    for a in (0,pi/2):
        d=np.array([cos(a),sin(a),0.])
        top=z+h*.9;L=h*.14
        P=np.array([[[x,y,top]+d*(-.25),[x,y,top]+d*.25],[[x,y,top+L]+d*(-.06),[x,y,top+L]+d*.06]])
        grid(P,'Needle',True,uvp=np.array([[(0,0),(0,1)],[(1,0),(1,1)]]),col=np.full((2,2,3),(.7,0,.3)))
def firs():
    sites=[(242.75,670.85,FO+.58,5.2),(234.75,670.7,FO+.58,6.4),(228.4,670.9,FO+.58,4.4)]
    for x,y,h in ((247.6,692.1,8.6),(249.4,697.0,6.5),(247.2,689.4,4.2),(250.6,691.2,10.)):
        g=ground(x,y);sites.append((x,y,g,max(h,FH+h*.75-g)))
    for x,y,h in ((222.0,684.5,7.),(219.5,690.,8.5),(226.0,724.5,7.5),(251.5,686.0,9.)):
        sites.append((x,y,ground(x,y),h))
    for k,(x,y,z,h) in enumerate(sites):fir(x,y,z,h,100+k)

E={}
exec(compile((here/'east_valley.py').read_text(encoding='utf-8-sig'),'east_valley.py','exec'),E)
def terrain_height():
    """Landscape heights inside the 2 km square, SM_NorthernRanges beyond it."""
    ranges=None
    try:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.fbx(filepath=str(out/'SM_NorthernRanges.fbx'),axis_forward='-Y',axis_up='Z')
        obj=[o for o in bpy.context.scene.objects if o.type=='MESH'][0]
        from mathutils.bvhtree import BVHTree
        dg=bpy.context.evaluated_depsgraph_get()
        ranges=(BVHTree.FromObject(obj,dg),obj.matrix_world.copy())
    except Exception as e:print('ranges',e)
    from mathutils import Vector
    def height(x,y):
        if -995<x<995 and -995<y<995:return ground(x,y)
        if ranges is None:return None
        tree,mw=ranges;inv=mw.inverted()
        o=inv@Vector((x,y,3000.));dvec=(inv.to_3x3()@Vector((0,0,-1))).normalized()
        hit=tree.ray_cast(o,dvec)
        return (mw@hit[0]).z if hit[0] is not None else None
    return height
def forest():
    """Conifers over the floor and lower slopes of the eastern valley (painting 19)."""
    part('SM_TH_Forest')
    lx,ly=E['lake_centre']();ls,lt,la,lb,lz=E['LAKE']
    rng=np.random.default_rng(1919)
    height=HEIGHT
    D=np.array(E['D']);N=np.array(E['NRM']);O=np.array(E['O'])
    pts=[]
    for gx in np.arange(262.,2800.,4.1):
        for gy in np.arange(300.,1700.,4.1):
            x=gx+rng.uniform(-1.9,1.9);y=gy+rng.uniform(-1.9,1.9)
            s=(x-O[0])*D[0]+(y-O[1])*D[1];t=(x-O[0])*N[0]+(y-O[1])*N[1]
            if s<25 or s>2700:continue
            spacing=4.1 if s<900 else 5.5 if s<1700 else 7.5
            if spacing>4.1 and rng.random()>(4.1/spacing)**2:continue
            if hypot((s-ls)/(la+25),(t-lt)/(lb+25))<1.:continue
            z=height(x,y)
            if z is None or z>360. or z<lz+1.5:continue
            zz=[height(x+3,y),height(x,y+3)]
            if any(v is None for v in zz):continue
            slope=hypot(zz[0]-z,zz[1]-z)/3.
            if slope>1.15:continue
            if z>240 and rng.random()<(z-240)/120:continue
            pts.append((x,y,z))
    print('forest trees',len(pts),flush=True)
    for x,y,z in pts:
        h=rng.uniform(13.,25.)*(1.-.25*max(0.,(z-180.)/150.))
        r=h*rng.uniform(.17,.23)
        snow=float(np.clip(.35+.4*rng.random(),0,1))
        tiers=((0.,.55,r,r*.45),(.35,.82,r*.78,r*.25),(.62,1.,r*.5,.01))
        for f0,f1,r0,r1 in tiers:
            n=6;th=np.linspace(0,2*pi,n,endpoint=False)+rng.uniform(0,1)
            ring0=[(x+r0*cos(a),y+r0*sin(a),z+h*f0) for a in th]
            tip=(x,y,z+h*f1)
            col=(snow,0.,.2)
            for k in range(n):
                face([ring0[k],ring0[(k+1)%n],tip],'Conifer',
                     np.array([cos(th[k]+pi/n),sin(th[k]+pi/n),.45]),col=col)

def mist():
    """Camera-facing mist curtains and low cloud layers in the eastern valley (painting 19).
    R is the card's density, faded towards its edges; UVs tile the cloud texture."""
    part('SM_TH_Mist',False)
    height=HEIGHT
    rng=np.random.default_rng(2019)
    C=np.array([232.2,656.8,345.])
    D=np.array(E['D']);N=np.array(E['NRM']);O=np.array(E['O'])
    def card(c,w,h,normal,dens,flat=False,n=8):
        normal=np.asarray(normal,float);normal/=np.linalg.norm(normal)
        if flat:
            ua=np.array([-normal[1],normal[0],0.]);va=np.array([normal[0],normal[1],0.])
        else:
            ua=np.array([-normal[1],normal[0],0.]);ua/=np.linalg.norm(ua);va=Z
        o=rng.uniform(0,1,2);bend=rng.uniform(-.12,.12)*w
        P=[];col=[];uvs=[]
        for j in range(n+1):
            v=j/n;row=[]
            for i in range(n+1):
                u=i/n
                q=c+ua*(u-.5)*w+va*(v-.5)*h+(normal*bend*(1-(2*u-1)**2) if not flat else Z*bend*.06*(1-(2*u-1)**2))
                edge=sin(pi*u)**.9*(sin(pi*v)**.8 if flat else sin(pi*min(1.,v*.9+.1))**1.1)
                row.append(q);col.append((dens*edge,rng.uniform(.85,1.),0.));uvs.append((o[0]+u*w/420.,o[1]+v*h/420.))
            P.append(row)
        base=len(cur.V)
        for j in range(n+1):
            for i in range(n+1):
                cur.V.append(tuple(P[j][i]));cur.C.append(col[j*(n+1)+i])
        for j in range(n):
            for i in range(n):
                a=base+j*(n+1)+i;f=(a,a+1,a+n+2,a+n+1)
                cur.F.append(f);cur.M.append('Mist');cur.S.append(True);cur.E.append(False)
                cur.UV.append([uvs[k-base] for k in f])
    count=0
    # Named banks from painting 19: under the pointed peak, over the lake, along the right cliff.
    for bear,dist,z,w,h,d in ((38.,1250.,300.,700.,150.,.95),(50.,1700.,330.,900.,170.,.9),(30.,2300.,420.,800.,160.,.8),
                              (78.,1900.,190.,800.,120.,.85),(88.,2400.,230.,900.,140.,.8),(70.,1400.,200.,500.,90.,.7),
                              (100.,700.,260.,380.,110.,.75),(104.,520.,330.,300.,90.,.6),(96.,900.,180.,420.,80.,.7),
                              (60.,2900.,520.,1200.,220.,.7),(84.,3300.,420.,1300.,200.,.75)):
        a=radians(bear);c=np.array([C[0]+dist*sin(a),C[1]+dist*cos(a),z])
        card(c,w,h,(-sin(a),-cos(a),0.),d);count+=1
    for s in np.arange(260.,4300.,95.):
        half=180.+.22*s
        for t in rng.uniform(-half,half,2):
            x,y=O+D*s+N*t
            z=height(x,y)
            if z is None:continue
            c=np.array([x,y,0.])
            to=C-c;dist=hypot(to[0],to[1])
            bearing=math.degrees(math.atan2(-to[0],-to[1]))%360
            if dist<450 or abs((bearing-63+180)%360-180)>60:continue
            w=rng.uniform(220,520)*(1+s/2600);h=w*rng.uniform(.16,.3)
            base=max(z,140.)+rng.uniform(-10,55)
            if base>430:continue   # mist lies in the valley, the slopes above stay dark (painting 19)
            c[2]=base+h*.45
            card(c,w,h,(to[0],to[1],0.),rng.uniform(.22,.6));count+=1
    for k in range(34):
        s=rng.uniform(500,3800);t=rng.uniform(-.8,.8)*(180+.22*s)
        x,y=O+D*s+N*t;z=height(x,y)
        if z is None:continue
        c=np.array([x,y,max(z,150.)+rng.uniform(25,90)])
        if s<900:continue
        w=rng.uniform(450,1100);card(c,w,w*rng.uniform(.45,.8),(D[0],D[1],0.),rng.uniform(.12,.28),flat=True);count+=1
    # The overcast backdrop (a cylinder 11 km out) and the aerial-perspective haze sheets round the
    # overlook are retired (realism Step 1): the rig's dome and height fog do both from every view.
    print('mist cards',count,flush=True)

# ---------------------------------------------------------------- generated textures
def save_png(name,rgba):
    h,w=rgba.shape[:2]
    img=bpy.data.images.new(name,w,h,alpha=True)
    img.pixels.foreach_set(np.flipud(np.clip(rgba,0,1)).astype('f').ravel())
    img.filepath_raw=str(out/(name+'.png'));img.file_format='PNG';img.save()
def stamp(A,C,x0,y0,x1,y1,r,col):
    H,W=A.shape
    n=int(hypot(x1-x0,y1-y0)*1.4)+2
    for t in np.linspace(0,1,n):
        x=x0+(x1-x0)*t;y=y0+(y1-y0)*t
        i0,i1=int(max(0,x-r)),int(min(W-1,x+r));j0,j1=int(max(0,y-r)),int(min(H-1,y+r))
        A[j0:j1+1,i0:i1+1]=1;C[j0:j1+1,i0:i1+1]=col
def cloud_texture():
    rng=np.random.default_rng(77)
    n=512;f=np.fft.fftfreq(n)*n;fx,fy=np.meshgrid(f,f);k=np.hypot(fx,fy);k[0,0]=1.
    out_=np.zeros((n,n))
    for e,w in ((1.55,1.),(1.25,.35)):
        spec=(k**-e)*np.exp(2j*pi*rng.uniform(0,1,(n,n)));spec[0,0]=0
        v=np.real(np.fft.ifft2(spec));v=(v-v.mean())/v.std();out_+=w*v
    out_=(out_-out_.min())/(out_.max()-out_.min())
    billow=1-np.abs(2*out_-1)
    a=np.clip((.55*out_+.45*billow-.3)/.5,0,1)
    save_png('T_TH_Cloud',np.dstack([a,a,a,np.ones_like(a)]))
def textures():
    cloud_texture()
    rng=np.random.default_rng(5)
    # Fir branch: a shoot with side twigs, all set with needles; u along the branch.
    W,H=512,256
    A=np.zeros((H,W));C=np.zeros((H,W,3))
    def env(u):return max(0.,sin(pi*min(1.,.1+.95*u)))**.6
    def green():return np.array([.16,.24,.15])*rng.uniform(.7,1.25)+np.array([0,rng.uniform(-.02,.03),rng.uniform(-.01,.02)])
    def shoot(x0,y0,dx,dy,L,nl):
        stamp(A,C,x0,y0,x0+dx*L,y0+dy*L,1.1,np.array([.24,.18,.12]))
        t=0.
        while t<L:
            x=x0+dx*t;y=y0+dy*t
            for sg in (-1,1):
                ang=sg*rng.uniform(.85,1.3);c,s=cos(ang),sin(ang)
                nx,ny=dx*c-dy*s,dx*s+dy*c
                l=nl*rng.uniform(.7,1.1)*(1-.45*t/L)
                stamp(A,C,x,y,x+nx*l,y+ny*l,.8,green())
            t+=2.4
    shoot(3,H/2,1,0,W-10,13)
    for k in range(24):
        u=(k+.7)/25;x=3+u*(W-24)
        for sg in (-1,1):
            a=radians(rng.uniform(40,58));dx,dy=cos(a),sg*sin(a)
            L=min(env(u)*(H/2-12)/sin(a)*rng.uniform(.8,1.),(W-6-x)/dx)
            if L>8:shoot(x,H/2,dx,dy,L,10*(.55+.45*env(u)))
    C[A==0]=np.array([.15,.21,.14])
    save_png('T_TH_Needle',np.dstack([C,A]))
    # Flame: three tongues, white-yellow core to red edges.
    W,H=128,256
    v=1-np.arange(H)[:,None]/(H-1);u=np.arange(W)[None,:]/(W-1)*2-1
    I=np.zeros((H,W))
    for ox,hh,ww in ((0.,1.,.55),(-.35,.68,.33),(.38,.6,.3)):
        vv=v/hh
        wd=ww*np.clip(1-vv,0,1)**.65*(1+.25*np.sin(vv*9+ox*5))*np.clip(vv*6,0,1)**.4
        I=np.maximum(I,np.clip(1-np.abs(u-ox-.08*np.sin(vv*5))/np.maximum(wd,1e-3),0,1)*np.clip(1-vv,0,1)**.35)
    I=I**1.2
    col=np.dstack([np.clip(.9+.3*I,0,1),np.clip(.25+.85*I**1.3,0,1),np.clip(.05+.75*I**3.,0,1)])
    save_png('T_TH_Flame',np.dstack([col,np.clip(I*1.4,0,1)]))
    # Pelt: brown fur with a darker spine and an irregular outline with leg stubs.
    W=H=256
    yy,xx=np.mgrid[0:H,0:W]/255.*2-1
    ang=np.arctan2(yy,xx)
    rad=.72+.06*np.sin(ang*7)+.04*np.sin(ang*13+1)
    for a0 in (.7,2.45,-.7,-2.45):rad=rad+.2*np.exp(-((np.angle(np.exp(1j*(ang-a0))))/.16)**2)
    rad=rad+.25*np.exp(-((np.angle(np.exp(1j*(ang-pi))))/.1)**2)
    rr=np.hypot(xx*.85,yy*1.15)
    mask=(rr<rad).astype(float)
    streak=np.sin(xx*40+np.sin(yy*9)*3)*.5+.5
    noise=rng.uniform(0,1,(H,W))
    base=np.array([.42,.33,.24])*(.75+.25*streak[...,None])*(.85+.3*noise[...,None])
    base*=(1-.35*np.exp(-(yy/.18)**2))[...,None]
    base*=(.7+.3*np.clip(1-rr/rad,0,1)**.3)[...,None]
    save_png('T_TH_Pelt',np.dstack([base,mask]))
    # Map: parchment with coasts, mountains, a compass rose and a border.
    W,H=512,384
    yy,xx=np.mgrid[0:H,0:W].astype(float)
    p=np.array([.8,.7,.52])*(.9+.1*np.sin(xx/37.)*np.sin(yy/23.))[...,None]
    blot=sum(np.exp(-((xx-rng.uniform(0,W))**2+(yy-rng.uniform(0,H))**2)/(2*rng.uniform(15,50)**2))*.18 for _ in range(10))
    p*=(1-blot)[...,None]
    A=np.zeros((H,W));Cc=np.zeros((H,W,3))
    ink=np.array([.25,.17,.1])
    for k in range(3):
        y0=rng.uniform(80,300);pts=[(x,y0+40*np.sin(x/60.+k)+15*np.sin(x/17.)) for x in np.linspace(20,W-20,60)]
        for a,b in zip(pts,pts[1:]):stamp(A,Cc,a[0],a[1],b[0],b[1],1.,ink)
    for k in range(40):
        x=rng.uniform(40,W-40);y=rng.uniform(40,H-40);s=rng.uniform(5,10)
        stamp(A,Cc,x-s,y+s,x,y-s,.6,ink);stamp(A,Cc,x,y-s,x+s,y+s,.6,ink)
    cx,cy=W-80,80
    for k in range(16):
        a=k*pi/8;l=40 if k%2==0 else 22
        stamp(A,Cc,cx,cy,cx+l*cos(a),cy+l*sin(a),.8 if k%4 else 1.4,ink)
    th=np.linspace(0,2*pi,80)
    for a,b in zip(th,th[1:]):stamp(A,Cc,cx+30*cos(a),cy+30*sin(a),cx+30*cos(b),cy+30*sin(b),.7,ink)
    for x0,y0,x1,y1 in ((10,10,W-10,10),(W-10,10,W-10,H-10),(W-10,H-10,10,H-10),(10,H-10,10,10)):
        stamp(A,Cc,x0,y0,x1,y1,1.5,ink)
    p=p*(1-A[...,None])+Cc*A[...,None]
    save_png('T_TH_Map',np.dstack([p,np.ones((H,W))]))
    # Rug: a knotted field with a medallion, guard stripes and a patterned border.
    W,H=512,768
    yy,xx=np.mgrid[0:H,0:W].astype(float)
    u_=xx/W;v_=yy/H
    edge=np.minimum(np.minimum(u_,1-u_)*W/H,np.minimum(v_,1-v_))
    field=np.zeros((H,W,3))+np.array([.36,.08,.06])
    lat=(np.sin(xx/9.)*np.sin(yy/9.)>.55)
    field[lat]=np.array([.2,.06,.05])
    dx_=(u_-.5)*W;dy_=(v_-.5)*H
    med=np.abs(dx_)/150+np.abs(dy_)/230
    field[med<1]=np.array([.1,.12,.2]);field[(med<.72)]=np.array([.62,.48,.3]);field[med<.5]=np.array([.36,.08,.06])
    field[(np.abs(med-1)<.03)|(np.abs(med-.72)<.025)]=np.array([.8,.66,.42])
    star=(np.abs(np.sin(np.arctan2(dy_,dx_)*8))*(1-med*2)>.45)&(med<.5)
    field[star]=np.array([.1,.12,.2])
    bands=[(.0,.025,[.62,.5,.34]),(.025,.035,[.1,.12,.2]),(.035,.095,[.12,.16,.26]),(.095,.105,[.75,.62,.4]),(.105,.115,[.36,.08,.06])]
    for a,b_,c in bands:field[(edge>=a)&(edge<b_)]=np.array(c)
    motif=(edge>=.035)&(edge<.095)&(np.sin((xx+yy)/7.)*np.sin((xx-yy)/7.)>.3)
    field[motif]=np.array([.68,.5,.3])
    rng2=np.random.default_rng(9)
    wear=.78+.22*np.clip(vnoise(np.stack([xx.ravel()/40.,yy.ravel()/40.,np.zeros(xx.size)],1),1.,5).reshape(H,W)+.5,0,1)
    knots=.9+.1*rng2.random((H,W))
    field*=(wear*knots)[...,None]
    save_png('T_TH_Rug',np.dstack([field,np.ones((H,W))]))
    # Banner: dark ochre with a gold border, a gold ring and a chevron.
    W,H=128,512
    yy,xx=np.mgrid[0:H,0:W].astype(float)
    b=np.zeros((H,W,3))+np.array([.3,.17,.07])
    gold=np.array([.8,.6,.28])
    border=(xx<8)|(xx>W-9)|(yy<10)
    b[border]=gold
    rr=np.hypot(xx-W/2,yy-170)
    b[(rr>30)&(rr<38)]=gold
    chev=(np.abs(yy-260-np.abs(xx-W/2)*.8)<7)&(np.abs(xx-W/2)<44)
    b[chev]=gold
    b[(np.abs(xx-W/2)<4)&(yy>140)&(yy<200)]=gold;b[(np.abs(yy-170)<4)&(np.abs(xx-W/2)<30)]=gold
    b*=(.85+.15*np.sin(xx/6.))[...,None]
    save_png('T_TH_Banner',np.dstack([b,np.ones((H,W))]))
    # Blueprint: pale lines on blue.
    W,H=256,256
    yy,xx=np.mgrid[0:H,0:W].astype(float)
    b=np.zeros((H,W,3))+np.array([.16,.27,.48])
    b[(xx%16<1)|(yy%16<1)]=np.array([.3,.42,.62])
    A=np.zeros((H,W));Cc=np.zeros((H,W,3))
    for y0 in (70,140,200):
        stamp(A,Cc,30,y0,220,y0-10,1.,np.array([.85,.9,.95]));stamp(A,Cc,30,y0+8,120,y0+4,1.,np.array([.85,.9,.95]))
        stamp(A,Cc,30,y0,30,y0+25,1.,np.array([.85,.9,.95]))
    b=b*(1-A[...,None])+Cc*A[...,None]
    save_png('T_TH_Blueprint',np.dstack([b,np.ones((H,W))]))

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
    ext=np.array(p.E,bool)[fo]
    up=np.clip((N[:,2]-.42)/.4,0,1)
    n1=vnoise(W,1.9,11);n2=vnoise(W,.5,12);n3=vnoise(W,2.7,13)
    sky=np.ones(nl)
    if SHELTER is not None and p.name!='SM_TH_Forest':
        from mathutils import Vector
        dirs=[Vector(d).normalized() for d in ((0,0,1),(.55,0,1),(-.55,0,1),(0,.55,1),(0,-.55,1))]
        for l in np.nonzero(ext&(up>0))[0]:
            o=Vector(W[l]+N[l]*.04+Z*.03)
            sky[l]=sum(SHELTER.ray_cast(o,d,60.)[0] is None for d in dirs)/len(dirs)
    open_=np.clip((sky-.15)/.55,0,1)
    if SHELTER is not None and p.name!='SM_TH_Forest':
        # Snow blows in a few metres under a roof from open sky nearby.
        from mathutils import Vector
        dirs8=[Vector((cos(a),sin(a),0.)) for a in np.linspace(0,2*pi,8,endpoint=False)]
        upv=Vector((0,0,1));drift=np.zeros(nl)
        for l in np.nonzero(ext&(up>0)&(sky<.35))[0]:
            o=Vector(W[l]+Z*.3);best=0.
            for r in (.8,1.7,2.7,3.8,5.,6.5):
                w_=1-r/9.
                if w_<=best:break
                for d in dirs8:
                    if SHELTER.ray_cast(o,d,r)[0] is not None:continue
                    if SHELTER.ray_cast(o+d*r,upv,60.)[0] is None:best=w_;break
            drift[l]=best
        open_=np.maximum(open_,np.minimum(1.,1.25*drift))
    if p.name=='SM_TH_Cloister':
        # Painting 20: snow blown into the walk, banked at both edges, the middle path trodden clear.
        x_,y_=W[:,0],W[:,1]
        walk=(x_>234.)&(x_<243.5)&(y_>687.9)&(y_<699.2)
        bank=np.maximum(np.clip(1-(x_-234.05)/1.7,0,1),np.clip(1-(242.5-x_)/2.6,0,1))
        steps=(y_<689.4)*.75
        trod=np.clip(np.abs(x_-238.25)/.9,0,1)*np.clip(np.abs(np.abs(x_-238.25)-1.6)/.25,.35,1)
        open_=np.where(walk,np.maximum(open_,np.maximum(np.maximum(bank,steps),.62*trod)*(.75+.25*n2)),open_)
        boost=np.where(walk,1.8,1.)
    else:boost=1.
    snow=np.clip(ext*up*open_*np.clip(.42+.85*n1+.4*n2,0,1)*boost,0,1)
    wet=ext*(1-snow)*np.clip(.3+.45*n3,0,1)*(N[:,2]>.5)
    z=W[:,2]
    floors=np.array([FO,FL,FH])
    below=np.where(z[:,None]+.05>=floors[None,:],floors[None,:],-1e9).max(1)
    hf=np.where(below>0,z-below,99.)
    vert=np.abs(N[:,2])<.5
    grime=np.clip(.22+.22*n3+.1*n2+vert*.5*np.clip(1-hf/1.3,0,1),0,1)
    if p.name=='SM_TH_Hall':
        # Soot from the hearth, forge and lamps darkens the hall walls upwards.
        inside=(W[:,0]>228.)&(W[:,0]<248.5)&(W[:,1]>700.)&(W[:,1]<721.5)&(z<FH+20.)
        grime=np.where(inside&vert,np.clip(grime+.55*np.clip((z-FH-2.2)/4.,0,1),0,1),grime)
    if p.name in ('SM_TH_Cloister','SM_TH_Overlook'):
        fl=ext&(up>.9)
        print(p.name,'snow on floors: mean %.3f, >.25 %.3f, sheltered %.3f'%(snow[fl].mean(),(snow[fl]>.25).mean(),(sky[fl]<.35).mean()),flush=True)
    col=np.stack([snow,wet,grime,np.ones(nl)],1)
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

SHELTER=None
EXT_OF={'SM_TH_Overlook':True,'SM_TH_Cloister':True,'SM_TH_Hall':False,'SM_TH_Iron':True,
        'SM_TH_Props':False,'SM_TH_Soft':False,'SM_TH_Firs':False,'SM_TH_Forest':True,'SM_TH_Mist':False}
for name,ext in EXT_OF.items():part(name,ext)
textures()
overlook()
cloister()
hall()
furnishings()
soft()
firs()
HEIGHT=terrain_height()
forest()
mist()
from mathutils.bvhtree import BVHTree
_V=[];_F=[]
for name in ('SM_TH_Overlook','SM_TH_Cloister','SM_TH_Hall'):
    q=PARTS[name];o=len(_V);_V.extend(q.V);_F.extend(tuple(i+o for i in f) for f in q.F)
SHELTER=BVHTree.FromPolygons(_V,_F)
print('shelter',len(_F),flush=True)
for p in PARTS.values():export(p)
(out/'throne_lights.json').write_text(json.dumps(LIGHTS,indent=1))
print('Throne lights',len(LIGHTS),flush=True)
