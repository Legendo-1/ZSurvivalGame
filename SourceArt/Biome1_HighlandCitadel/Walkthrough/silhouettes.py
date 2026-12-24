"""Compare projected terrain skyline positions with hand-picked art landmarks."""
import numpy as np,json
from pathlib import Path
out=Path(__file__).resolve().parents[3]/'Saved/HighCitadel'
# Normalized coordinates, top down, mountain and shore skyline excluding trees.
profile={
'01':[(.01,.22),(.08,.253),(.16,.258),(.24,.285),(.29,.184),(.322,.195),(.36,.305),(.43,.342),(.48,.362),(.55,.317),(.62,.32),(.68,.244),(.75,.158),(.81,.19),(.86,.21),(.915,.18),(.99,.139)],
'02':[(.01,.218),(.09,.25),(.18,.253),(.24,.28),(.31,.26),(.38,.295),(.45,.313),(.54,.218),(.6,.25),(.685,.19),(.75,.153),(.79,.181)],
'03':[(.21,.16),(.29,.18),(.38,.17),(.46,.222),(.52,.24),(.62,.20),(.70,.201),(.82,.193),(.92,.158)]}
def with_crags(H,root):
    # Rasterize only the scenic mountain grids over the sampled Landscape.
    with np.load(root/'shore_crags.npz') as meshes:
        grids=[meshes[key] for key in meshes.files]
    for x,y,z in grids:
        i=np.rint((1000-y)*1.008).astype(int)
        j=np.rint((1000+x)*1.008).astype(int)
        for a,b in [(0,0),(0,1),(1,0),(1,1)]:np.maximum.at(H,(i+a,j+b),z)
    return H
def skyline(H,cam,samples,shell):
    x,y,z,a,b,fov=cam
    az,el,half=np.radians([a,b,fov*.5])
    r=(np.array(samples)[:,0]*2-1)[:,None]*np.tan(half)
    d=np.arange(20,1260,1)[None,:]
    h=z
    sx,sy,sz,rx,ry,rz=shell
    for _ in range(4):
        depth=d*np.cos(el)+(h-z)*np.sin(el)
        u=x+d*np.sin(az)+depth*r*np.cos(az)
        v=y+d*np.cos(az)-depth*r*np.sin(az)
        h=H[np.rint((1000-v)*1.008).astype(int).clip(0,2016),np.rint((1000+u)*1.008).astype(int).clip(0,2016)]
    valid=(abs(u)<1000)&(abs(v)<1000)
    valid &= ((u-sx)/rx)**2+((v-sy)/ry)**2+((h-sz)/rz)**2<1.
    above=(h-z)*np.cos(el)-d*np.sin(el)
    ht=np.where(valid,.5-above/(depth*np.tan(half)*1.125),10.)
    i=np.arange(len(samples));j=ht.argmin(axis=1)
    return np.stack([ht[i,j],u[i,j],v[i,j],h[i,j]],axis=1)
def compare(root,shell):
    cameras={v[0]:v[1:] for v in json.loads((root/'views.json').read_text())}
    H=np.fromfile(root/'HighCitadel.r16',dtype='<u2').reshape(2017,2017)*(1100./65536)
    with_crags(H,root)
    return {k:skyline(H,cameras[k],pts,shell)[:,0] for k,pts in profile.items()}
if __name__=='__main__':
    before=compare(out/'_Archive/Before04',(-260,-850,60,920,620,880))
    after=compare(out,(-260,-850,60,920,620,880))
    data={}
    for k,pts in profile.items():
        art=np.array(pts)[:,1]
        data[k]=dict(samples=pts,previous=before[k].tolist(),current=after[k].tolist())
        print(k,len(pts),'sampled rays, mean vertical gap as % of frame height')
        for name,L in [('previous',before[k]),('current',after[k])]:
            print(name,round(100*np.mean(abs(L-art)),2),np.round(L*100,1))
    for name in ('previous','current'):
        errors=np.concatenate([np.abs(np.array(v['samples'])[:,1]-v[name]) for v in data.values()])
        print(name,len(errors),'rays, mean vertical gap (%)',round(100*errors.mean(),2))
    (out/'shore_silhouettes.json').write_text(json.dumps(data,indent=1))
