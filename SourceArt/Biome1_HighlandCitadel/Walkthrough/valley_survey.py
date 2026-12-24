"""Check surveyed elevations, bridge-to-road sight lines and camera projections."""
from pathlib import Path
import json,numpy as np,math
root=Path(__file__).resolve().parent
out=root.parents[2]/'Saved/HighCitadel'
previous=out/'_Archive/BeforeValley'
def load_h(folder):return np.fromfile(folder/'HighCitadel.r16','<u2').reshape(2017,2017)*(1100./65536)
def sample(x,y):return H[np.rint((1000-y)*1.008).astype(int),np.rint((1000+x)*1.008).astype(int)]
prior=json.loads((previous/'site.json').read_text())
town_base=out/'_Archive/BeforeVillage'
site=json.loads((town_base/'site.json').read_text())
H=load_h(town_base)
H0=load_h(previous)
assert site['plots']==prior['plots']
coords=np.arange(2017)/1.008-1000
west=(coords[None,:]>-128)&(coords[None,:]<-27)&(-coords[:,None]<103)
protected=((-coords[:,None]>=-23)&~west)|(-coords[:,None]<=-420)
assert np.array_equal(H[protected],H0[protected])
for px,py,*_ in site['plots']:
    region=np.ix_(abs(coords+py)<=7,abs(coords-px)<=7)
    assert np.array_equal(H[region],H0[region]),(px,py)
last=out/'_Archive/BeforeGorgeFinish'
if last.exists():
    assert site['road']==json.loads((last/'site.json').read_text())['road']
    prior_heights=load_h(last)
    for a,b in zip(site['road'],site['road'][1:]):
        if not -415<=a[1]<-30:continue
        x,y,z=np.linspace(a,b,100).T
        r=np.rint((1000-y)*1.008).astype(int)
        c=np.rint((1000+x)*1.008).astype(int)
        assert np.array_equal(H[r,c],prior_heights[r,c]),a
assert site['road'][:41]==prior['road'][:41] and site['road'][-len(prior['road'][50:]):]==prior['road'][50:]
print('Verified valley baseline and unchanged original village before the 07–09 pass')
current=load_h(out)
assert np.array_equal(H[west],current[west])
assert np.array_equal(H[1042:],current[1042:])
H=current
pts=json.loads((out/'site.json').read_text())['road']
def inspect():
    for a,b in zip(pts,pts[1:]):
        if -446<=a[1]<-23:
            x,y,z=np.linspace(a,b,150).T
            gap=np.max(abs(sample(x,y)-z))
            if gap>.4:print('check grade',a,b,gap)
    import ast
    cams=ast.literal_eval(ast.parse((root/'cameras.py').read_text(encoding='utf-8-sig')).body[0].value)[4:7]
    river=ast.parse((root/'valley.py').read_text(encoding='utf-8-sig'))
    channel=np.array(next(ast.literal_eval(node.value) for node in river.body if isinstance(node,ast.Assign) and getattr(node.targets[0],'id','')=='channel'))
    rows=np.arange(-380,96,.5)
    rx,rz=[np.interp(rows,channel[:,1],channel[:,i]) for i in (0,2)]
    depth=rz-sample(rx,rows)
    print('Minimum channel depth',round(depth.min(),2),'at',rows[depth.argmin()])
    print('Channel above terrain from arch upstream',sum(depth[rows>=-32]>0),'of',sum(rows>=-32))
    assert np.all(depth>0),'Terrain covers the river centreline'
    assert np.all(np.diff(rz)>=0)
    for k,x,y,z,az,pitch,fov in cams:
        print('view',k,'eye above ground',round(z-sample(x,y),2))
        # Width of an exposed 10 m strip in front of the central arch.
        for row in [-62,-54,-46,-38,-32]:
            rx,rz=[np.interp(row,channel[:,1],channel[:,i]) for i in (0,2)]
            surface=np.array([[rx+i,row,rz] for i in np.linspace(-5,5,21)])
            rays=np.linspace(np.tile((x,y,z),(21,1)),surface,450)
            exposed=(sample(rays[:,:,0],rays[:,:,1])-rays[:,:,2]).max(axis=0)<0
            print('River',row,'exposed rays',sum(exposed),'of 21')
        for landmark in [(-.88,-50.6,144.6),(-.95,-50.91,158.54),(-37,-31,164.8),(-37,-32,141.3)]:
            a,b,c=np.radians([az,pitch,fov/2])
            u,v,w=np.array(landmark)-[x,y,z]
            f=u*np.sin(a)+v*np.cos(a)
            right=u*np.cos(a)-v*np.sin(a)
            vertical=w*np.cos(b)-f*np.sin(b)
            depth=w*np.sin(b)+f*np.cos(b)
            proj=.5+np.array([right,-vertical*16/9])/(2*depth*np.tan(c))
            ray=np.linspace((x,y,z),landmark,500).T
            print(landmark,proj.round(3),'terrain above ray',round(max(sample(*ray[:2])-ray[2]),2))
inspect()
