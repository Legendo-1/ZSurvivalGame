"""Walkthrough 07 to 18: the village, pass and citadel meshes again, with one material slot per
surface for the textured materials of town.py.

Reads the SM_V_* FBX that village_meshes.py writes (with the pass, crossing and citadel meshes),
whose UV islands carry the surface index in the integer part of U, and writes SM_VX_* to
Saved/HighCitadel with:
- a material slot per surface (SLOT below; the citadel's masonry gets the darker Keep slots),
- vertex colour R snow: faces that see the sky and are not sheltered by the mesh itself, in
  patches, more of it on roofs and higher up the route; G wetness; B grime at the foot of the
  walls and moss on the crags; A 1.
The original UVs stay (the window and fire glows use them).
Run after village_meshes.py: blender -b --factory-startup --python town_meshes.py"""
import bpy, os, math
import numpy as np
from pathlib import Path
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
out=Path(__file__).resolve().parents[3]/'Saved/HighCitadel'
SLOT={0:'Stone',1:'Dressed',2:'Oak',3:'Slate',4:'Plaster',5:'Window',6:'Shutter',7:'Iron',8:'Lamp',
      9:'Snow',10:'Canvas',11:'Fire',12:'Dark',13:'Far',14:'IceRock',15:'Paving',16:'Pine',17:'Crag',
      18:'Flags',19:'Slabs',20:'Track',21:'BridgeIron'}
# Meshes built in their own frame (placed by village.py, pass.py) and meshes built in place.
KITS={'Plot0':.8,'Plot1':.8,'Plot2':.8,'Plot3':.8,'Plot4':.8,'Plot5':.8,'Gallery':.8,'Portcullis':.7,
      'Refuge':.75,'Lamp':.7,'WatchHouse':.55,'Spirework':1.,'Belfry':.9}
WORLD=('TurnStairs','Street','CliffLane','Ironwork','CragPines','ChasmWall','EastGate','GorgeWalk',
       'AscentWalk','PassRock','CitadelBridge','CitadelGate','CitadelRock','CathedralFront')
KEEP=('CitadelBridge','CitadelGate','CathedralFront','Spirework','Belfry')
NATURAL=('Crag','Pine','Far')
def region(y):
    """Snow on the route by metres north: lower village, upper village and cliff road, the wet
    gorge walk of 13 and 14, the alpine stairs and the citadel."""
    return np.interp(y,[0,150,250,290,330,430,460,560],[.72,.8,.88,.55,.42,.48,.95,1.])
def vnoise(p,scale,seed):
    g=np.random.default_rng(seed).uniform(-1,1,(256,256))
    u=p[:,0]/scale+p[:,2]/scale*.37;v=p[:,1]/scale+p[:,2]/scale*.61
    i=np.floor(u).astype(int);j=np.floor(v).astype(int);fu=u-i;fv=v-j
    fu=fu*fu*(3-2*fu);fv=fv*fv*(3-2*fv)
    a=g[j%256,i%256];b=g[j%256,(i+1)%256];c=g[(j+1)%256,i%256];d=g[(j+1)%256,(i+1)%256]
    return a+(b-a)*fu+(c-a)*fv+(a-b-c+d)*fu*fv
def clip(v):return np.clip(v,0.,1.)
def skin(name):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(out/('SM_V_'+name+'.fbx')),axis_forward='-Y',axis_up='Z')
    o=[o for o in bpy.context.scene.objects if o.type=='MESH'][0]
    me=o.data
    me.transform(o.matrix_world);o.matrix_world=Matrix.Identity(4)
    me.update()
    nf=len(me.polygons);nl=len(me.loops)
    uv=np.empty(nl*2);me.uv_layers[0].data.foreach_get('uv',uv);uv=uv.reshape(-1,2)
    ls=np.empty(nf,int);me.polygons.foreach_get('loop_start',ls)
    lt=np.empty(nf,int);me.polygons.foreach_get('loop_total',lt)
    k=np.floor(uv[ls,0]).astype(int)
    keep=name in KEEP
    def slot_of(i):
        s=SLOT.get(int(i),'Stone')
        return 'Keep'+s if keep and s in ('Stone','Dressed','Slate','Dark','Far') else s
    fs=np.array([slot_of(i) for i in k])
    names=sorted(set(fs))
    me.materials.clear()
    for s in names:me.materials.append(bpy.data.materials.new(s))
    idx={s:i for i,s in enumerate(names)}
    me.polygons.foreach_set('material_index',[idx[s] for s in fs])
    V=np.empty(len(me.vertices)*3);me.vertices.foreach_get('co',V);V=V.reshape(-1,3)
    li=np.empty(nl,int);me.loops.foreach_get('vertex_index',li)
    pn=np.empty(nf*3);me.polygons.foreach_get('normal',pn);pn=pn.reshape(-1,3)
    pc=np.empty(nf*3);me.polygons.foreach_get('center',pc);pc=pc.reshape(-1,3)
    fo=np.repeat(np.arange(nf),lt)
    W=V[li];N=pn[fo];S=fs[fo]
    n1=vnoise(W,2.3,21);n2=vnoise(W,.6,22);n3=vnoise(W,3.1,23);n4=vnoise(W,8.,24)
    amount=np.full(nl,KITS[name]) if name in KITS else region(W[:,1])
    slate=np.isin(S,('Slate','KeepSlate'))
    natural=np.isin(S,NATURAL)
    up=np.where(slate,clip((N[:,2]-.12)/.45),clip((N[:,2]-.5)/.32))
    # Sky seen from each upward face; the crags and pines go without (natural, and big).
    sky=np.ones(nf)
    tests=np.nonzero((pn[:,2]>.1)&~np.isin(fs,NATURAL+('Snow','Window','Lamp','Fire')))[0]
    if len(tests):
        tree=BVHTree.FromPolygons(V.tolist(),[tuple(p.vertices) for p in me.polygons])
        dirs=[Vector(d).normalized() for d in ((0,0,1),(.45,0,1),(-.45,0,1),(0,.45,1),(0,-.45,1))]
        for f in tests:
            c=Vector(pc[f]+pn[f]*.03+np.array([0,0,.02]))
            sky[f]=sum(tree.ray_cast(c,d,80.)[0] is None for d in dirs)/len(dirs)
    open_=clip((sky[fo]-.15)/.6)
    patch=np.where(slate,clip(.62+.7*n1+.45*n2),clip(.45+.85*n1+.4*n2))
    snow=up*open_*patch*amount
    crag=S=='Crag'
    cu=clip((N[:,2]-.5+.25*n1+.12*n2)/.32)
    # Crags: a dusting on the ledges, thinnest in the spray of the gorge (13, 14).
    snow=np.where(crag,cu*clip(1.3*amount-.2)*clip(.35+.9*n1+.6*n2),snow)
    pine=S=='Pine'
    snow=np.where(pine,clip((N[:,2]-.05)/.5)*clip(.5+.8*n2+.3*n1)*clip(.3+.8*amount),snow)
    snow=np.where(np.isin(S,('Snow','Track')),1.,snow)
    snow=np.where(np.isin(S,('Window','Lamp','Fire','Shutter')),0.,snow)
    snow=clip(snow)
    gorge=clip((W[:,1]-280.)/20.)*clip((455.-W[:,1])/20.) if name not in KITS else np.zeros(nl)
    paving=np.isin(S,('Paving','Flags','Slabs','Track'))
    wet=np.where(paving,clip(.3+.5*n3+.4*gorge),clip(.12+.3*n3+.45*gorge))*(1-snow)
    if name in KITS:
        foot=clip(1-(W[:,2]+.2)/2.4)
        grime=np.where(np.isin(S,('Stone','Plaster','Dressed','KeepStone','KeepDressed')),clip(foot*(.5+.5*n3)+.12*n2),0.)
        wet=np.maximum(wet,foot*.35*(1-snow))
    else:
        grime=np.where(crag,clip((.2+.55*n4)*(W[:,1]<455)*(N[:,2]>.15)),clip(.1+.3*n3))*(1-snow)
    col=np.stack([snow,clip(wet),clip(grime),np.ones(nl)],1)
    me.color_attributes.new('Col','FLOAT_COLOR','CORNER').data.foreach_set('color',col.astype('f').ravel())
    me.update()
    o.name='SM_VX_'+name;me.name='SM_VX_'+name
    assert bpy.ops.export_scene.fbx(filepath=str(out/('SM_VX_'+name+'.fbx')),object_types={'MESH'},
        axis_forward='-Y',axis_up='Z',use_triangles=True,bake_anim=False,mesh_smooth_type='FACE',
        use_tspace=False,apply_scale_options='FBX_SCALE_UNITS',colors_type='LINEAR')=={'FINISHED'}
    print('SM_VX_'+name,nf,'faces',names,'snow %.2f'%float(snow.mean()),flush=True)
ONLY=set(filter(None,os.environ.get('HC_ONLY','').split(',')))
for name in list(KITS)+list(WORLD):
    if not ONLY or name in ONLY or 'SM_VX_'+name in ONLY:skin(name)
if any(not ONLY or n in ONLY or 'SM_VX_'+n in ONLY for n in ('CragPines','ChasmWall','PassRock')):
    # The paper firs in these three come out again; real trees stand in their place (step3c.py).
    import runpy,sys
    sys.argv=[sys.argv[0],'--',str(out),'write','fresh'];runpy.run_path(str(Path(__file__).with_name('cone_firs.py')))
print('town meshes done',flush=True)
