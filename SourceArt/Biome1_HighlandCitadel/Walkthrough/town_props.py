"""Walkthrough 07 to 18 dressing, in metres (x east, y north, z elevation).
Blender, after bake.py and village_meshes.py:  blender -b --factory-startup --python town_props.py
Writes to Saved/HighCitadel:
  SM_TP_Rock_<region>  rock skins over the steep Landscape walls the cameras see from 12 to 17:
                       the heightfield block is voxel remeshed (even faces on vertical walls),
                       its steep faces and the small ledges between them kept and pushed out
                       into faceted, layered crags, held back next to the route, with the
                       edges tucked into the ground (no collision; slot Cliff)
  SM_TP_Props          a cart, sacks, log piles, crates and barrels for the lower village (collision)
  SM_TP_Drifts         snow banked against the walls and kerbs of the lower village (no collision)
Slots use the names of town_meshes.py, so town.py gives them the MI_VX_* instances.
Vertex colour: R snow, G wet, B grime or moss."""
import bpy, json, math, random, os
import numpy as np
from math import sin, cos, pi, radians
from pathlib import Path
from mathutils import Matrix
here=Path(__file__).resolve().parent
out=here.parents[2]/'Saved/HighCitadel'
HM=np.fromfile(out/'HighCitadel.r16','<u2').reshape(2017,-1).astype('d')*1100/65536
def heights(x,y):
    """Bilinear heights for arrays of x, y."""
    c=np.clip((1000+np.asarray(x,float))*1.008,0,2015.);r=np.clip((1000-np.asarray(y,float))*1.008,0,2015.)
    i=np.floor(c).astype(int);j=np.floor(r).astype(int);fx=c-i;fy=r-j
    return HM[j,i]*(1-fx)*(1-fy)+HM[j,i+1]*fx*(1-fy)+HM[j+1,i]*(1-fx)*fy+HM[j+1,i+1]*fx*fy
def ground(x,y):return float(heights([x],[y])[0])
SITE=json.loads((out/'site.json').read_text())
ROUTE=np.array([p[:3] for p in SITE['road']],float)
town=SITE['village'];prof=np.array(town['profile'],float)
def road(y):return float(np.interp(y,prof[:,1],prof[:,0]))
def level(y):return float(np.interp(y,prof[:,1],prof[:,2]))
def route_dist(P):
    """Horizontal distance from points to the walking route, counting only route stretches
    within 6 m of the point's height."""
    best=np.full(len(P),1e9)
    for a,b in zip(ROUTE[:-1],ROUTE[1:]):
        d=b[:2]-a[:2];l2=d@d+1e-9
        t=np.clip(((P[:,0]-a[0])*d[0]+(P[:,1]-a[1])*d[1])/l2,0,1)
        q=a[:2]+t[:,None]*d;z=a[2]+t*(b[2]-a[2])
        h=np.hypot(P[:,0]-q[:,0],P[:,1]-q[:,1])
        best=np.where(np.abs(P[:,2]-z)<6.,np.minimum(best,h),best)
    return best
def clip(v):return np.clip(v,0.,1.)
def vnoise3(P,scale,seed):
    """Smooth value noise in 3D (-1..1)."""
    g=np.random.default_rng(seed).uniform(-1,1,(64,64,64))
    q=P/scale;i=np.floor(q).astype(int);f=q-i;f=f*f*(3-2*f)
    out=0.
    for dx in (0,1):
        for dy in (0,1):
            for dz in (0,1):
                w=(f[:,0] if dx else 1-f[:,0])*(f[:,1] if dy else 1-f[:,1])*(f[:,2] if dz else 1-f[:,2])
                out=out+w*g[(i[:,0]+dx)%64,(i[:,1]+dy)%64,(i[:,2]+dz)%64]
    return out
def voronoi(P,cell,seed):
    """Distance to the nearest and second nearest jittered point: chunky rock facets."""
    rng=np.random.default_rng(seed);J=rng.uniform(0,1,(32,32,32,3))
    q=P/cell;i=np.floor(q).astype(int)
    d1=np.full(len(P),9.);d2=np.full(len(P),9.)
    for dx in (-1,0,1):
        for dy in (-1,0,1):
            for dz in (-1,0,1):
                c=i+np.array([dx,dy,dz])
                p=c+J[c[:,0]%32,c[:,1]%32,c[:,2]%32]
                d=np.linalg.norm(q-p,axis=1)
                d2=np.where(d<d1,d1,np.minimum(d2,d));d1=np.minimum(d1,d)
    return d1,d2
# ---------------------------------------------------------------- export
def export(name,V,F,slots,col,smooth=0.,uv=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    me=bpy.data.meshes.new(name)
    me.from_pydata(np.asarray(V).tolist(),[],[tuple(int(i) for i in f) for f in F])
    names=sorted(set(slots))
    for s in names:me.materials.append(bpy.data.materials.new(s))
    idx={s:i for i,s in enumerate(names)}
    me.polygons.foreach_set('material_index',[idx[s] for s in slots])
    me.update()
    nl=len(me.loops);li=np.empty(nl,int);me.loops.foreach_get('vertex_index',li)
    C=np.asarray(col,float)
    lc=np.ones((nl,4));lc[:,:3]=C[li] if len(C)==len(V) else C
    me.color_attributes.new('Col','FLOAT_COLOR','CORNER').data.foreach_set('color',lc.astype('f').ravel())
    W=np.asarray(V,float)[li]
    U=np.asarray(uv,float)[li] if uv is not None else W[:,:2]*.5
    me.uv_layers.new(name='UV').data.foreach_set('uv',U.astype('f').ravel())
    if smooth:
        # Smooth within a rock face, sharp where faces break: the normals are exported as they are.
        me.shade_smooth();me.set_sharp_from_angle(angle=radians(smooth))
    me.update()
    obj=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(obj)
    assert bpy.ops.export_scene.fbx(filepath=str(out/(name+'.fbx')),object_types={'MESH'},
        axis_forward='-Y',axis_up='Z',use_triangles=True,bake_anim=False,mesh_smooth_type='FACE',
        use_tspace=False,apply_scale_options='FBX_SCALE_UNITS',colors_type='LINEAR')=={'FINISHED'}
    print(name,len(me.polygons),'faces',names,flush=True)
# ---------------------------------------------------------------- rock skins
LEDGE=60.    # openings up to this size (square metres) are closed: a hole in the skin looks into the dark gap behind it
def edges_of(F):
    """The edges of all faces, and which of them belong to a single face."""
    n=F.shape[1];E=np.sort(np.stack([F,np.roll(F,-1,1)],2).reshape(-1,2),1)
    e,inv,cnt=np.unique(E,axis=0,return_inverse=True,return_counts=True);return e,inv.reshape(len(F),n),cnt
def small_ledges(F,left,allowed,vox):
    """Those of the faces left out that form a patch of at most LEDGE, all of it allowed."""
    ids=np.flatnonzero(left)
    if not len(ids):return left
    _,E,_=edges_of(F[ids]);lab=np.arange(len(ids))
    while True:                                          # the patches grow together over shared edges
        low=np.full(E.max()+1,len(ids));np.minimum.at(low,E.ravel(),np.repeat(lab,E.shape[1]))
        new=np.minimum(lab,low[E].min(1))
        if (new==lab).all():break
        lab=new
    size=np.bincount(lab,minlength=len(ids))*vox*vox*(1 if F.shape[1]==4 else .5)
    shut=np.bincount(lab,~allowed[ids],minlength=len(ids))>0
    add=np.zeros(len(F),bool);add[ids]=(size<=LEDGE)[lab]&~shut[lab];return add
REGIONS={
 # name: x0,x1,y0,y1, voxel, snow, wet, seed
 'GorgeW':(-32,24,284,446,.7,.2,.3,1),
 'GorgeE':(24,116,372,478,1.,.25,.3,2),
 'Exit':(-62,122,214,332,1.,.45,.25,3),
 'Ascent':(114,206,438,566,1.,.75,.1,4),
 'Northwest':(-26,156,684,888,1.5,1.,.05,5),
 # The crown spire behind the cathedral (16, 17, 00b): its steep Landscape faces read as slabs.
 'Spire':(150,222,742,868,1.,.45,.05,6),
}
def rock(name,x0,x1,y0,y1,vox,snowy,wetness,seed):
    step=.5 if vox<1 else 1.
    xs=np.arange(x0,x1+1e-6,step);ys=np.arange(y0,y1+1e-6,step)
    X,Y=np.meshgrid(xs,ys);H=heights(X.ravel(),Y.ravel()).reshape(X.shape)
    nx,ny=len(xs),len(ys);zb=H.min()-6.
    top=np.stack([X.ravel(),Y.ravel(),H.ravel()],1);bot=top.copy();bot[:,2]=zb
    V=np.concatenate([top,bot]);n=nx*ny
    F=[]
    for j in range(ny-1):
        for i in range(nx-1):
            a=j*nx+i;F.append((a,a+1,a+nx+1,a+nx));F.append((n+a,n+a+nx,n+a+nx+1,n+a+1))
    def side(ids):
        for a,b in zip(ids[:-1],ids[1:]):F.append((a,b,n+b,n+a))
    side([i for i in range(nx)][::-1]);side([(ny-1)*nx+i for i in range(nx)])
    side([j*nx for j in range(ny)]);side([j*nx+nx-1 for j in range(ny)][::-1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    me=bpy.data.meshes.new('block');me.from_pydata(V.tolist(),[],F);me.update()
    obj=bpy.data.objects.new('block',me);bpy.context.scene.collection.objects.link(obj)
    bpy.context.view_layer.objects.active=obj;obj.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    m=obj.modifiers.new('r','REMESH');m.mode='VOXEL';m.voxel_size=vox;m.adaptivity=0.
    bpy.ops.object.modifier_apply(modifier='r')
    me=obj.data
    nv=len(me.vertices);V=np.empty(nv*3);me.vertices.foreach_get('co',V);V=V.reshape(-1,3)
    fl=np.empty(len(me.polygons),int);me.polygons.foreach_get('loop_total',fl)
    li=np.empty(len(me.loops),int);me.loops.foreach_get('vertex_index',li)
    assert (fl==4).all() or (fl==3).all(),set(fl)
    F=li.reshape(len(fl),fl[0])
    pn=np.empty(len(fl)*3);me.polygons.foreach_get('normal',pn);pn=pn.reshape(-1,3)
    pc=V[F].mean(1)
    # Keep the steep faces of the top surface, a metre inside the block's edges.
    hs=heights(pc[:,0],pc[:,1])
    inside=(pc[:,0]>x0+1.5)&(pc[:,0]<x1-1.5)&(pc[:,1]>y0+1.5)&(pc[:,1]<y1-1.5)&(pc[:,2]>zb+2.)
    keep=(pn[:,2]<.62)&(np.abs(pc[:,2]-hs)<vox*2.5+.5)&inside
    # The small ledges between them stay as well, except where somebody walks.
    keep|=small_ledges(F,inside&~keep,(route_dist(pc)>3.5)|(pn[:,2]<.62),vox)
    F=F[keep];pn=pn[keep]
    used=np.unique(F);remap=np.full(len(V),-1);remap[used]=np.arange(len(used));V=V[used];F=remap[F]
    # Vertex normals (area weighted) and steepness.
    vn=np.zeros_like(V)
    for k in range(F.shape[1]):np.add.at(vn,F[:,k],pn)
    vn/=np.linalg.norm(vn,axis=1,keepdims=True)+1e-9
    steep=clip((.62-vn[:,2])/.2)
    # Layered crags: chunky facets, horizontal strata, vertical joints, broken by fbm.
    d1,d2=voronoi(V*np.array([1.,1.,.7]),3.4*max(1.,vox)**1.6,seed)
    facet=clip((d2-d1)*1.6)
    fb=vnoise3(V,7.,seed+10)*.6+vnoise3(V,2.6,seed+11)*.3+vnoise3(V,1.1,seed+12)*.12
    strata=np.abs(np.sin(V[:,2]*.9+fb*2.2+.15*V[:,0]))
    joints=np.abs(np.sin((V[:,0]*.7-V[:,1]*.5)*1.1+fb*3.))
    d=.35+1.15*facet+.45*strata*(.5+.5*fb)+.3*(1-joints)+.5*fb
    d=np.clip(d,.25,2.6)*(.35+.65*steep)
    gully=np.zeros(len(V))
    if name=='Northwest':
        # Seen from 200 m and more (16, 17): broken ribs and gullies down the face, crossed by
        # broad ledges 7 to 9 m apart that hold the snow (painting 16: a snowy mountain, not
        # a fluted wall).
        s_=.9*V[:,0]+.4*V[:,1]
        w_=np.sin(s_/2.6+fb*1.8+.08*V[:,2])
        gully=clip(-w_*1.4+.2*vnoise3(V,6.,seed+30))
        band=clip(np.sin(V[:,2]*.5+fb*4.+.05*s_+2.*vnoise3(V,18.,seed+40))*1.6)*clip(.55+vnoise3(V,26.,seed+41))
        d=d+1.3*(1-np.abs(w_))**1.5*steep-.9*gully*steep+2.2*band*steep
    near=clip((route_dist(V)-1.7)/2.2)
    d=d*near+.06*(1-near)
    # The skin ends in the ground: its last two rings of points run back to it, the edge itself goes under.
    e,_,cnt=edges_of(F);ring=np.full(len(V),3);ring[e[cnt==1].ravel()]=0
    for k in (1,2):
        r=ring.copy();np.minimum.at(r,e[:,0],ring[e[:,1]]+1);np.minimum.at(r,e[:,1],ring[e[:,0]]+1);ring=r
    d=d*np.array([0.,.4,.75,1.])[ring]
    V=V+vn*d[:,None];rim=np.flatnonzero(ring==0)
    for k in range(20):
        out_=rim[V[rim,2]>heights(V[rim,0],V[rim,1])-.12]
        V[out_]-=vn[out_]*.12+np.array([0.,0.,.05])
    # Face normals after displacement for snow on the ledges.
    a=V[F[:,1]]-V[F[:,0]];b=V[F[:,2]]-V[F[:,0]];fn=np.cross(a,b);fn/=np.linalg.norm(fn,axis=1,keepdims=True)+1e-9
    ledge=np.zeros(len(V))
    for k in range(F.shape[1]):np.maximum.at(ledge,F[:,k],fn[:,2])
    # Snow lies on the ledges in drifts, in patches that run along the strata.
    n1=vnoise3(V*np.array([1.,1.,2.5]),9.*vox,seed+20);n2=vnoise3(V,1.3,seed+21)
    snow=clip((ledge-.58+.15*n1)/.25)*clip(.35+1.1*n1+.25*n2)*snowy
    if name=='Northwest':
        # Snow lies in the gullies in long streaks and on the broken top of the massif.
        streak=clip(gully*1.3-.55+.35*vnoise3(V*np.array([1.,1.,.25]),5.,seed+31))
        top=clip((V[:,2]-395.)/15.)
        patch=clip(.6+1.3*vnoise3(V,14.,seed+42)+.4*vnoise3(V,5.,seed+43))
        # Broad zones: snowfields over the gentler ground in some, bare rock in others, so the
        # ledge snow does not line up in columns along every rib.
        zone=clip(.5+1.7*vnoise3(V,45.,seed+44)+.35*vnoise3(V,16.,seed+45))
        field_=clip((ledge-.4+.2*n1)/.28)*clip(zone*1.5-.55)
        snow=clip(np.maximum(np.maximum(snow*1.15*patch*(.35+.65*zone),field_),streak*(.3+.4*top)*(.4+.6*zone))*snowy)
    wet=clip(wetness*(.6+.6*n2))*(1-snow)
    moss=clip((.3+.6*n1)*wetness*1.4)*(1-snow)*(vn[:,2]>-.2)
    slot='CliffFar' if name in ('Northwest','Spire') else 'Cliff'
    export('SM_TP_Rock_'+name,V,F,[slot]*len(F),np.stack([snow,wet,moss],1),smooth=38.)
# ---------------------------------------------------------------- props kit
class Part:
    def __init__(s):s.V=[];s.F=[];s.M=[];s.C=[]
PARTS={}
cur=None
def part(name):
    global cur
    cur=PARTS.setdefault(name,Part())
XF=np.eye(4)
def at(x,y,z,yaw=0.):
    global XF
    c,s=cos(radians(yaw)),sin(radians(yaw))
    XF=np.array([[c,-s,0,x],[s,c,0,y],[0,0,1,z],[0,0,0,1.]])
def face(pts,mat,col=(0,0,0)):
    i=len(cur.V)
    for p in pts:
        q=XF@np.array([p[0],p[1],p[2],1.]);cur.V.append(q[:3]);cur.C.append(col)
    cur.F.append(tuple(range(i,i+len(pts))));cur.M.append(mat)
def box(x0,x1,y0,y1,z0,z1,mat,col=(0,0,0),top=None):
    p=[(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
    for f in ((0,3,2,1),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)):face([p[i] for i in f],mat,col)
    face([p[i] for i in (4,5,6,7)],mat,top if top is not None else col)
def cyl(cx,cy,z0,z1,r0,r1,mat,n=12,col=(0,0,0),cap=True,axis='z',capcol=None):
    """A frustum along z (or along x / y for wheels and logs)."""
    def P(t,r,h):
        a,b=r*cos(t),r*sin(t)
        if axis=='z':return (cx+a,cy+b,h)
        if axis=='x':return (h,cx+a,cy+b)
        return (cx+a,h,cy+b)
    ts=[2*pi*k/n for k in range(n)]
    for k in range(n):
        t0,t1=ts[k],ts[(k+1)%n]
        face([P(t0,r0,z0),P(t1,r0,z0),P(t1,r1,z1),P(t0,r1,z1)],mat,col)
    if cap:
        face([P(t,r1,z1) for t in ts],mat,capcol if capcol is not None else col)
        face([P(t,r0,z0) for t in reversed(ts)],mat,col)
def barrel(x,y,z,yaw=0.,s=1.,snow=.8):
    at(x,y,z,yaw)
    prof=[(0,.34),(.18,.4),(.45,.44),(.72,.4),(.9,.34)]
    for (h0,r0),(h1,r1) in zip(prof[:-1],prof[1:]):cyl(0,0,h0*s,h1*s,r0*s,r1*s,'Oak',14,cap=False)
    face([(.33*s*cos(2*pi*k/14),.33*s*sin(2*pi*k/14),.87*s) for k in range(14)],'Oak',(snow,0,0))
    for h in (.1,.3,.6,.8):
        r=(.4+.04*(1-abs(h-.45)/.45))*s+.012
        cyl(0,0,h*s,h*s+.05*s,r,r,'Iron',14,cap=False)
def crate(x,y,z,yaw=0.,w=.8,snow=.7):
    at(x,y,z,yaw)
    box(-w/2,w/2,-w/2,w/2,0,w*.92,'Oak',top=(snow,0,0))
    for u in (-1,1):
        for v in (-1,1):box(u*w/2-.04,u*w/2+.04,v*w/2-.04,v*w/2+.04,0,w*.94,'Oak')
    for v in (-1,1):box(-w/2-.03,w/2+.03,v*w/2-.03,v*w/2+.03,w*.4,w*.5,'Oak')
def sack(x,y,z,yaw=0.,s=1.):
    at(x,y,z,yaw)
    n=10;rows=[(0,.3),(.15,.36),(.35,.34),(.5,.26),(.6,.12)]
    for (h0,r0),(h1,r1) in zip(rows[:-1],rows[1:]):
        cyl(0,0,h0*s,h1*s,r0*s,r1*s*1.,'Canvas',n,cap=False)
    face([(.12*s*cos(2*pi*k/n),.12*s*sin(2*pi*k/n),.6*s) for k in range(n)],'Canvas',(.5,0,0))
def logs(x,y,z,yaw=0.,n=7,l=1.6):
    """A stack of split logs, n on the bottom row, one fewer on each row above."""
    at(x,y,z,yaw);r=.11
    for row in range(min(4,n)):
        m=n-row
        for i in range(m):
            cx=(i-(m-1)/2)*.23;cz=.11+row*.2
            cyl(cx,cz,-l/2,l/2,r*(1.+.1*((i*7+row)%3)),r,'Oak',8,axis='y',col=(.35 if row==min(4,n)-1 else 0,0,.2))
def wheel(cx,cz,y,r=.55):
    for k in range(16):
        t0,t1=2*pi*k/16,2*pi*(k+1)/16
        face([(cx+r*cos(t0),y-.05,cz+r*sin(t0)),(cx+r*cos(t1),y-.05,cz+r*sin(t1)),(cx+r*cos(t1),y+.05,cz+r*sin(t1)),(cx+r*cos(t0),y+.05,cz+r*sin(t0))],'Iron')
        ri=r-.08
        face([(cx+ri*cos(t0),y+.06,cz+ri*sin(t0)),(cx+ri*cos(t1),y+.06,cz+ri*sin(t1)),(cx+r*cos(t1),y+.06,cz+r*sin(t1)),(cx+r*cos(t0),y+.06,cz+r*sin(t0))],'Oak')
        face([(cx+ri*cos(t0),y-.06,cz+ri*sin(t0)),(cx+r*cos(t0),y-.06,cz+r*sin(t0)),(cx+r*cos(t1),y-.06,cz+r*sin(t1)),(cx+ri*cos(t1),y-.06,cz+ri*sin(t1))],'Oak')
    for k in range(8):
        t=pi*k/4;e=.025
        a=np.array([cos(t),sin(t)]);n_=np.array([-sin(t),cos(t)])*e
        p0=np.array([cx,cz])+a*.1;p1=np.array([cx,cz])+a*(r-.07)
        face([(p0[0]-n_[0],y,p0[1]-n_[1]),(p1[0]-n_[0],y,p1[1]-n_[1]),(p1[0]+n_[0],y,p1[1]+n_[1]),(p0[0]+n_[0],y,p0[1]+n_[1])],'Oak')
    cyl(cx,cz,y-.12,y+.12,.1,.1,'Oak',8,axis='y')
def cart(x,y,z,yaw=0.):
    at(x,y,z,yaw)
    box(-1.2,1.2,-.62,.62,.62,.72,'Oak',top=(.6,0,0))
    for v in (-1,1):box(-1.2,1.2,v*.62-.04,v*.62+.04,.72,1.02,'Oak')
    box(1.16,1.24,-.62,.62,.72,1.0,'Oak')
    for v in (-1,1):box(-2.9,-1.2,v*.42-.04,v*.42+.04,.62,.7,'Oak')
    box(-1.1,1.1,-.75,.75,.5,.56,'Oak')
    for v in (-1,1):wheel(0,.55,v*.82)
    # A load of sacks and a crate on the bed.
    c,s=cos(radians(yaw)),sin(radians(yaw))
    for u,v,sz in [(-.65,-.22,.9),(.05,.2,.85),(.62,-.18,1.)]:
        sack(x+c*u-s*v,y+s*u+c*v,z+.72,yaw+u*40,sz)
    crate(x+c*.6-s*.25,y+s*.6+c*.25,z+.72,yaw+8,.62)
def drift(x,y,yaw,l,w,h):
    """A snow bank: a flattened half ellipsoid sunk into the ground."""
    g=ground(x,y)
    at(x,y,g-.06,yaw)
    nu,nv=14,5
    P=[[None]*(nv+1) for _ in range(nu)]
    rng=random.Random(int(x*13+y*7))
    for i in range(nu):
        t=2*pi*i/nu
        for j in range(nv+1):
            p=(pi/2)*j/nv
            k=1+.12*sin(3*t+rng.uniform(0,6))*cos(p)
            P[i][j]=(l/2*cos(t)*cos(p)*k,w/2*sin(t)*cos(p)*k,h*sin(p)*(1+.15*cos(2*t)))
    for i in range(nu):
        for j in range(nv):
            a,b=P[i][j],P[(i+1)%nu][j];c,d=P[(i+1)%nu][j+1],P[i][j+1]
            face([a,b,c,d],'Snow',(1,0,0))
LIGHTS=[]
def lower_village():
    part('SM_TP_Props')
    # View 07: a loaded cart and stores just inside the gate, west of the street.
    y=-27.5;cart(road(y)-4.1,y,level(y)+.02,74)
    for x,y,yaw in [(-3.3,-30.6,10),(-3.95,-31.4,35),(4.6,-27.9,-12)]:
        barrel(road(y)+x,y,ground(road(y)+x,y),yaw)
    for x,y,w in [(5.0,-29.8,.8),(5.3,-31.,.7),(-4.4,-24.6,.75)]:
        crate(road(y)+x,y,ground(road(y)+x,y),17*x,w)
    for x,y in [(4.4,-26.6),(4.85,-26.2),(-4.6,-23.6)]:
        sack(road(y)+x,y,ground(road(y)+x,y),x*30)
    logs(road(-33.)+4.8,-33.,ground(road(-33.)+4.8,-33.),90,7,1.5)
    # View 08: the smithy's coal and the market's stock on the street edges.
    for x,y,yaw in [(-4.5,14.9,0),(-4.65,15.7,30),(4.75,16.3,0),(-4.55,25.5,20)]:
        barrel(road(y)+x,y,level(y)+.05,yaw)
    for x,y,w in [(4.65,13.8,.7),(4.75,14.6,.6),(-4.6,9.3,.8)]:
        crate(road(y)+x,y,level(y)+.05,9*y,w)
    for x,y in [(4.4,24.6),(4.7,25.2),(-4.3,24.1)]:
        sack(road(y)+x,y,level(y)+.05,y*21)
    logs(road(26.6)-4.5,26.6,level(26.6)+.05,90,7,1.4)
    # Painting 08: a fire basket at the right of the street, the smithy's fire at the left.
    # town.py puts a warm light over each (town_lights.json).
    def brazier(x,y,z,s=1.):
        at(x,y,z,0.)
        for k in range(3):
            a=2*pi*k/3+.3;cx,cy=.3*s*cos(a),.3*s*sin(a)
            box(cx-.03,cx+.03,cy-.03,cy+.03,0,.8*s,'Iron')
        cyl(0,0,.72*s,1.02*s,.3*s,.42*s,'Iron',10,cap=False)
        for h in (.8,.95):cyl(0,0,h*s,h*s+.04,.33*s+.12*(h-.72)/.3,.35*s+.12*(h-.72)/.3,'Iron',10,cap=False)
        cyl(0,0,.74*s,.92*s,.31*s,.38*s,'Fire',10,cap=True)
        for k,(dx,dy,hh) in enumerate([(0,0,.75),(.12,.06,.55),(-.1,.1,.5),(.02,-.13,.45)]):
            cyl(dx*s,dy*s,.9*s,(.9+hh)*s,.14*s,.01,'Fire',6,cap=False)
        LIGHTS.append((x,y,z+1.35*s))
    y=17.5;brazier(road(y)+4.0,y,level(y)+.05)
    y=21.;brazier(road(y)-4.2,y,level(y)+.05,1.1)
    # View 10: stores and bedrolls along the west wall of the refuge, a barrel to the east.
    def bedroll(x,y,z,yaw):
        at(x,y,z,yaw);cyl(0,.17,-.38,.38,.16,.16,'Canvas',10,axis='y',col=(.2,0,0))
        for v in (-.22,.22):cyl(0,.17,v-.02,v+.02,.168,.168,'Iron',10,axis='y',cap=False)
    # In the refuge's own frame (gate, yaw 71): the walk from the street to the hearth runs
    # along local y at x 0 (check.py keeps 0.42 m round it clear), camera 10 stands at x 3.4.
    gx,gy,floor,gyaw=town['gate'];ca,sa=cos(radians(gyaw)),sin(radians(gyaw))
    def refuge(lx,ly):return gx+ca*lx+sa*ly,gy-sa*lx+ca*ly
    x,y=refuge(1.5,1.75);crate(x,y,floor,-gyaw+4,.82,0.);crate(x,y,floor+.76,-gyaw-7,.7,0.)
    bedroll(x,y,floor+1.41,-gyaw+2)
    x,y=refuge(1.05,2.05);sack(x,y,floor,20,.9)
    x,y=refuge(1.6,4.4);barrel(x,y,floor,0,1.,0.)
    part('SM_TP_Drifts')
    rng=random.Random(77)
    for side in (-1,1):
        y=-34.
        while y<58.:
            l=rng.uniform(1.4,3.2)
            if rng.random()<.72:
                half=3.45+.53*math.exp(-((y-20)/8)**2)+.62*math.exp(-((y+13)/11)**2)
                x=road(y)+side*(half+rng.uniform(.15,.5))
                yaw=math.degrees(math.atan(road(y+.5)-road(y-.5)))+90
                drift(x,y,yaw,l,rng.uniform(.6,1.),rng.uniform(.16,.34))
            y+=l*rng.uniform(.9,1.5)
def gothic():
    """The Gothic crown of the cathedral greybox (paintings 00b, 15 to 18): pinnacles with
    crockets on the buttresses and along the eaves, spires on the two front towers and over
    the crossing, and lit lancets with mullions in the side walls. town.py hides the stepped
    M_Roof caps these replace. Greybox: nave x 182 to 206, north 674 to 738, walls to 377 m."""
    part('SM_TP_Gothic');at(0,0,0)
    S=(.25,0,.1);T=(.6,0,0)
    def pinnacle(x,y,z,r,h,shaft=None,n=8,corners=False):
        sh=shaft if shaft is not None else h*.35
        box(x-r*1.25,x+r*1.25,y-r*1.25,y+r*1.25,z,z+r*.6,'KeepDressed',S,top=T)
        cyl(x,y,z+r*.6,z+sh,r,r*.92,'KeepDressed',n,S,cap=False)
        cyl(x,y,z+sh,z+sh+r*.25,r*1.12,r*1.12,'KeepDressed',n,S,capcol=T)
        cyl(x,y,z+sh+r*.25,z+h,r*1.05,r*.04,'KeepSlate' if r>1.5 else 'KeepDressed',n,S,cap=False)
        # Crockets up the edges of the cone and a finial.
        k=0
        for t in np.linspace(.18,.82,4 if r<1 else 6):
            zz=z+sh+r*.25+t*(h-sh-r*.25);rr=r*1.05*(1-t)+r*.04*t
            for j in range(n):
                if (j+k)%2:continue
                a=2*pi*j/n;cx,cy=x+(rr+r*.1)*cos(a),y+(rr+r*.1)*sin(a);s_=max(.12,r*.14)
                box(cx-s_,cx+s_,cy-s_,cy+s_,zz,zz+s_*1.6,'KeepDressed',S)
            k+=1
        cyl(x,y,z+h,z+h+max(.3,r*.35),max(.12,r*.12),.01,'Iron',6,(0,0,0),cap=False)
        if corners:
            for dx in (-1,1):
                for dy in (-1,1):pinnacle(x+dx*r*1.15,y+dy*r*1.15,z+r*.6,r*.28,h*.45)
    # Buttress caps (the stepped M_Roof boxes at 383 to 392).
    for x in (181.,207.):
        for y in (677.,705.,735.):pinnacle(x,y,383.,1.7,17.,corners=True)
    # Front towers (caps at 390 to 396) and the crossing (caps at 412 to 432).
    for x in (182.,206.):pinnacle(x,672.,390.,2.,26.,corners=True)
    pinnacle(194.,727.,412.,5.6,52.,shaft=9.,n=8,corners=True)
    # Pinnacles along the eaves and a parapet line.
    for x in (182.4,205.6):
        box(x-.35,x+.35,676.,736.,377.,377.9,'KeepDressed',S,top=T)
        for y in np.arange(683.,733.,7.):
            if min(abs(y-c) for c in (677.,705.,735.))<4.:continue
            pinnacle(x,y,377.9,.45,7.,n=6)
    # Lancets in the west and east walls between the buttresses: warm glass, stone mullions.
    for x,side in ((182.,-1.),(206.,1.)):
        f=x+side*.12
        for y in (686.,696.,714.,726.):
            w=1.6;z0,z1=349.,367.
            for (a0,a1) in ((y-w,y-.12),(y+.12,y+w)):
                face([(f,a0,z0),(f,a1,z0),(f,a1,z1),(f,a0,z1)] if side>0 else [(f,a1,z0),(f,a0,z0),(f,a0,z1),(f,a1,z1)],'Lancet')
            face([(f,y-w,z1),(f,y+w,z1),(f,y,z1+3.2)] if side>0 else [(f,y+w,z1),(f,y-w,z1),(f,y,z1+3.2)],'Lancet')
            m=x+side*.3
            box(min(x,m),max(x,m),y-.16,y+.16,z0,z1+2.6,'KeepDark')
            box(min(x,m),max(x,m),y-w-.3,y+w+.3,z0-.6,z0,'KeepDressed',S,top=T)
            for zz in (355.,361.):box(min(x,m),max(x,m),y-w,y+w,zz-.1,zz+.1,'KeepDark')
def export_part(name):
    p=PARTS[name]
    export(name,np.array(p.V),p.F,p.M,np.array([c for c in p.C],float))
def citadel_sky():
    """The overcast dome for 16 to 18 (editor.py shows it from the top of the ascent to the
    porch): a flattened sphere round the cathedral rock, faces turned in."""
    cx,cy,cz,R,H=200.,640.,330.,900.,650.
    n,m=96,24;V=[];F=[]
    for j in range(m+1):
        t=-.12*pi+(.62*pi)*j/m
        for i in range(n):
            a=2*pi*i/n;V.append((cx+R*cos(a)*cos(t),cy+R*sin(a)*cos(t),cz+H*sin(t)))
    for j in range(m):
        for i in range(n):
            a,b=j*n+i,j*n+(i+1)%n;F.append((a,a+n,b+n,b))
    F.append(tuple(m*n+i for i in range(n)))
    export('SM_TP_CitadelSky',np.array(V),F,['CitadelSky']*len(F),np.zeros((len(V),3)))
def mist_cards():
    """Mist in the chasm west of the citadel and on the face of the massif beyond it
    (paintings 16 to 18): cards turned to the top of the stairs (view 16), kept left of the
    cathedral. Slot Mist (MI_TH_Mist of throne.py: R density, G brightness, UV tiles the cloud)."""
    C=np.array([167.92,565.93,341.]);rng=np.random.default_rng(1617)
    V=[];F=[];col=[];uv=[]
    def card(c,w,h,dens,n=8):
        to=C[:2]-c[:2];nrm=to/np.linalg.norm(to)
        ua=np.array([-nrm[1],nrm[0],0.]);o=rng.uniform(0,1,2);bend=rng.uniform(-.1,.1)*w;base=len(V)
        for j in range(n+1):
            v=j/n
            for i in range(n+1):
                t=i/n
                q=c+ua*(t-.5)*w+np.array([0,0,(v-.5)*h])+np.array([nrm[0],nrm[1],0.])*bend*(1-(2*t-1)**2)
                edge=sin(pi*t)**.9*sin(pi*min(1.,v*.9+.1))**1.1
                V.append(q);col.append((dens*edge,rng.uniform(.85,1.),0.));uv.append((o[0]+t*w/420.,o[1]+v*h/420.))
        for j in range(n):
            for i in range(n):
                a=base+j*(n+1)+i;F.append((a,a+1,a+n+2,a+n+1))
    # Over open ground only (the soft edge of M_TH_Mist hides a card within 40 m of a face).
    count=0
    for dist in (120.,170.,230.,290.,350.):
        for bear in np.arange(-56.,-9.,6.):
            b=bear+rng.uniform(-2.,2.);w=dist*rng.uniform(.3,.4)
            if b+math.degrees(w/2/dist)>-8.:continue
            a=radians(b);x,y=C[0]+dist*sin(a),C[1]+dist*cos(a)
            g=ground(x,y)
            if g>290.:continue
            h=w*rng.uniform(.25,.35);z=min(g+rng.uniform(40.,85.),325.)
            card(np.array([x,y,z]),w,h,.8);count+=1
    # Tall, faint veils nearer the stairs: the massif behind reads as mountains in cloud.
    for dist in (85.,120.,160.,205.):
        for bear in np.arange(-62.,-12.,7.):
            b=bear+rng.uniform(-2.,2.);w=dist*rng.uniform(.45,.6)
            if b+math.degrees(w/2/dist)>-10.:continue
            a=radians(b);x,y=C[0]+dist*sin(a),C[1]+dist*cos(a)
            g=ground(x,y)
            if g>300.:continue
            h=w*rng.uniform(.5,.7);z=min(g+h*.5+rng.uniform(5.,25.),372.)
            card(np.array([x,y,z]),w,h,.8);count+=1
    print('mist cards',count,flush=True)
    export('SM_TP_Mist',np.array(V),F,['Mist']*len(F),np.array(col),uv=np.array(uv))
def vale_mist():
    """Painting 00b: cloud drifting in the gorge between the village and the citadel. Cards
    turned to camera 00b; their material (town.py M_TP_ValeMist) shows only near that camera."""
    C=np.array([-75.,-20.,200.]);rng=np.random.default_rng(2000)
    V=[];F=[];col=[];uv=[]
    def card(c,w,h,dens,n=8):
        to=C[:2]-c[:2];nrm=to/np.linalg.norm(to)
        ua=np.array([-nrm[1],nrm[0],0.]);o=rng.uniform(0,1,2);bend=rng.uniform(-.1,.1)*w;base=len(V)
        for j in range(n+1):
            v=j/n
            for i in range(n+1):
                t=i/n
                q=c+ua*(t-.5)*w+np.array([0,0,(v-.5)*h])+np.array([nrm[0],nrm[1],0.])*bend*(1-(2*t-1)**2)
                edge=sin(pi*t)**.9*sin(pi*min(1.,v*.9+.1))**1.1
                V.append(q);col.append((dens*edge,rng.uniform(.85,1.),0.));uv.append((o[0]+t*w/380.,o[1]+v*h/380.))
        for j in range(n):
            for i in range(n):
                a=base+j*(n+1)+i;F.append((a,a+1,a+n+2,a+n+1))
    count=0
    for dist in np.arange(230.,700.,55.):
        for bear in np.arange(2.,42.,6.):
            b=bear+rng.uniform(-2.5,2.5);a=radians(b)
            # The citadel (bearing 17 to 27, 560 m on) stays clear above the cloud, as painted.
            if dist>540. and 12.<b<31.:continue
            x,y=C[0]+dist*sin(a),C[1]+dist*cos(a)
            g=ground(x,y)
            if g>345.:continue
            w=dist*rng.uniform(.18,.32);h=w*rng.uniform(.18,.3)
            z=g+h*.3+rng.uniform(8.,40.)
            card(np.array([x,y,z]),w,h,rng.uniform(.35,.6));count+=1
    print('vale mist cards',count,flush=True)
    export('SM_TP_ValeMist',np.array(V),F,['ValeMist']*len(F),np.array(col),uv=np.array(uv))
ONLY=set(filter(None,os.environ.get('HC_ONLY','').split(',')))
if not ONLY or 'SM_TP_Mist' in ONLY:mist_cards()
if not ONLY or 'SM_TP_ValeMist' in ONLY:vale_mist()
for name,r in REGIONS.items():
    if not ONLY or 'SM_TP_Rock_'+name in ONLY:rock(name,*r)
lower_village()
gothic()
(out/'town_lights.json').write_text(json.dumps([[round(v,3) for v in p] for p in LIGHTS]))
if not ONLY or 'SM_TP_CitadelSky' in ONLY:citadel_sky()
for name in PARTS:
    if not ONLY or name in ONLY:export_part(name)
print('town props done',flush=True)
