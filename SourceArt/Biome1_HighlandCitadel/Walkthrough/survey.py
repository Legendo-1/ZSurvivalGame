import numpy as np,json
from pathlib import Path
out=Path(__file__).resolve().parents[3]/'Saved/HighCitadel'
site=json.loads((out/'site.json').read_text())
H=np.fromfile(out/'HighCitadel.r16',dtype='<u2').reshape(2017,2017)* (1100./65536)
def ground(x,y):return H[np.rint((1000-y)*1.008).astype(int),np.rint((1000+x)*1.008).astype(int)]
def los(a,b):
    x,y,z=np.linspace(a,b,401).T
    diff=ground(x,y)-z;i=diff.argmax()
    print(a[:2],b[:2],round(diff[i],2), np.round([x[i],y[i]]))
for a,b in [((-310,-893,64),(-424,-677,108)),((22,-580,122),(-424,-677,108)),((-21,-357,103),(-55,-23,164)),((0,-49,147),(194,727,433)),((0,202,205),(57,450,305)),((19,309,239),(57,450,305)),((19,309,239),(0,405,329)),((11,375,263),(50,450,290)),((128,450,277),(194,727,431)),((205,555,336),(230,665,352)),((230,588,338),(230,665,352)),((245,672,343),(950,600,115))]:los(a,b)
for i,(a,b) in enumerate(zip(site['road'],site['road'][1:])):
    if i in (49,61):continue
    x,y,z=np.linspace(a,b,301).T;g=ground(x,y)
    if abs(g-z).max()>.55:print(i,round(abs(g-z).max(),2))
if (out/'views.json').exists():
    for k,x,y,z,*_ in json.loads((out/'views.json').read_text()):
        print(k,round(z-ground(x,y),1))
