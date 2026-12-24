from pathlib import Path
import numpy as np,json
out=Path(__file__).resolve().parents[3]/'Saved/HighCitadel'
def read(f):return np.fromfile(f,dtype='<u2').reshape(2017,2017)* (1100./65536)
H=read(out/'HighCitadel.r16')
old=read(out/'_Archive/Before01/HighCitadel.r16')
def ground(x,y):
    return H[np.rint((1000-y)*1.008).astype(int),np.rint((1000+x)*1.008).astype(int)]
def sight(a,b):
    x,y,z=np.linspace(a,b,500).T
    delta=ground(x,y)-z
    i=delta.argmax()
    print(a[:2],b[:2],round(delta[i],2),np.round([x[i],y[i]]))
print('changed samples north of the shore, including western pass',np.count_nonzero(H[:1432]!=old[:1432]))
for a in [(-310,-893,64),(-9,-605,123.7)]:
    for z in (60,74,94):sight(a,(-424,-677,z))
    x,y,z=np.linspace(a,(-424,-677,60),500).T
    print('open water',np.sum(ground(x,y)<60))
for a,b in [((-43.55,-695.8,94.2),(-77,-638,105.4)),((-43.55,-695.8,94.2),(-52,-647,107)),((-9,-605,123.7),(-54,-590,122))]:sight(a,b)
for a in [-49,-43,-38,-34,-30,-27,-20,-15,-8,1,10,20]:
    t=np.arange(55,1170,1);x=-310+np.sin(np.radians(a))*t;y=-893+np.cos(np.radians(a))*t
    inside=(np.abs(x)<=1000)&(np.abs(y)<=1000)
    x=x[inside];y=y[inside];t=t[inside]
    g=ground(x,y)
    angle=np.degrees(np.arctan2(g-64,t));i=angle.argmax()
    print(a,round(angle[i],1),np.round([x[i],y[i],g[i]]))
print('arch',ground(-79,-638),'ribs',ground(-60,-649),ground(-62,-608))
current=json.loads((out/'site.json').read_text())
prior=json.loads((out/'_Archive/Before01/site.json').read_text())
pts=current['road']
pre_valley=read(out/'_Archive/BeforeValley/HighCitadel.r16')
assert np.array_equal(pre_valley[:1432,833:],old[:1432,833:]),'Unexpected changes in shoreline baseline'
assert np.array_equal(H[1432:],pre_valley[1432:]),'Shoreline heights changed'
before_town=read(out/'_Archive/BeforeVillage/HighCitadel.r16')
assert np.array_equal(before_town[:1031,981:],old[:1031,981:]),'Unexpected changes east of the tributary before village pass'
assert np.array_equal(before_town[:905,833:],old[:905,833:]),'Unexpected changes north of the tributary before village pass'
assert prior['plots']==json.loads((out/'_Archive/BeforeVillage/site.json').read_text())['plots']
assert prior['road'][10:15]==pts[36:41]
# Preserve the original high route through the previous pass, then check
# that exactly the designed 13 to 15 section has taken its place.
from pass_ground import WEST,EAST
before_pass=json.loads((out/'_Archive/BeforePass/site.json').read_text())['road']
assert [p for p in prior['road'] if p[1]>=277]==[p for p in before_pass if p[1]>=277]
assert pts==([p for p in before_pass if p[1]<277]+[list(p) for p in WEST[:-1]+EAST]+
            [p for p in before_pass if p[1]>581])
for i,(a,b) in enumerate(zip(pts[:41],pts[1:])):
    x,y,z=np.linspace(a,b,51).T
    assert abs(ground(x,y)-z).max()<=.42,('Grade issue',i,abs(ground(x,y)-z).max())

# Project shared landmarks into the actual 16:9 walkthrough cameras. The
# measurements are fractions of the width and height from the upper left.
def project(camera,point):
    x,y,z,az,pitch,fov=camera
    a,b,c=np.radians([az,pitch,fov/2])
    dx,dy,dz=np.array(point)-[x,y,z]
    ahead=dx*np.sin(a)+dy*np.cos(a)
    depth=ahead*np.cos(b)+dz*np.sin(b)
    assert depth>0,(camera,point)
    r=dx*np.cos(a)-dy*np.sin(a)
    up=dz*np.cos(b)-ahead*np.sin(b)
    return .5+np.array([r,-up*16/9])/(2*depth*np.tan(c))
if (out/'views.json').exists():
    cameras={v[0]:v[1:] for v in json.loads((out/'views.json').read_text())}
    for k,label,target in [('01','west peak',(-661,-358,200)),('01','island',(-424,-674,93)),
                           ('02','arch',(-77,-638,105.4)),('02','basalt',(-52,-647,ground(-57,-650)+8.8)),
                           ('03','island',(-424,-674,93)),('03','west arch',(-28,-625,114.8)),
                           ('03','east arch',(-23,-600.6,118.5))]:
        print(k,label,project(cameras[k],target).round(3))
