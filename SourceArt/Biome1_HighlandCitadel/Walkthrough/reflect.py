"""Bake half-metre elevation and material samples for the reflected shoreline."""
from pathlib import Path
import struct,zlib
import numpy as np
def reflection_atlas(folder):
    n=2048
    h=np.fromfile(folder/'HighCitadel.r16',dtype='<u2').reshape(2017,2017).astype('f')*(1100./65536)
    coords=(np.arange(n,dtype='f')+.5)*.5
    x=(coords+36)*1.008
    y=np.minimum((1000+coords)*1.008,2015.99)
    i=y.astype(int);j=x.astype(int)
    def row(ii):
        a=h[ii[:,None],j]
        return a+(h[ii[:,None],j+1]-a)*(x-j)[None,:]
    a=row(i)
    a+=(row(i+1)-a)*(y-i)[:,None]
    kind=np.zeros((n,n),dtype='u1')
    def raise_grid(xx,yy,zz,radius,material):
        ix=np.floor((xx+964)*2).astype(int).ravel()
        iy=np.floor(-yy*2).astype(int).ravel()
        grid=np.zeros_like(a)
        for dy in range(-radius,radius+1):
            for dx in range(-radius,radius+1):
                np.maximum.at(grid,((iy+dy).clip(0,n-1),(ix+dx).clip(0,n-1)),zz.ravel())
        kind[grid>a]=material
        np.maximum(a,grid,out=a)
    with np.load(folder/'shore_crags.npz') as data:
        for k in data.files:raise_grid(*data[k],2,60)
    with np.load(folder/'shore_objects.npz') as data:
        rocks=data['rocks']
        # A narrow dilation closes gaps between the rock columns.
        raise_grid(*rocks.T,3,140)
        for cx,cy,base,height,width in data['trees']:
            ix=int((cx+964)*2);iy=int(-cy*2);r=int(np.ceil(2*width))
            if not r<ix<n-r or not r<iy<n-r:continue
            yy,xx=np.ogrid[-r:r+1,-r:r+1]
            shape=base+height*np.clip(1-np.hypot(yy,xx)/max(1,2*width)*.88,0,1)
            patch=np.s_[iy-r:iy+r+1,ix-r:ix+r+1]
            kind[patch][shape>a[patch]]=240
            np.maximum(a[patch],shape,out=a[patch])
    # Split elevation into whole metres and fractional metres for near pools.
    elev=np.clip(a-48,0,254.99)
    rgb=np.stack([np.floor(elev),np.round((elev%1)*255.),kind],axis=-1).astype('u1')
    def chunk(t,p):
        return struct.pack('>I',len(p))+t+p+struct.pack('>I',zlib.crc32(t+p))
    raw=b''.join(b'\0'+r.tobytes() for r in rgb)
    (folder/'T_LochRelief.png').write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',n,n,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b''))
    print('Relief texels by material',np.unique(kind,return_counts=True),flush=True)
reflection_atlas(Path(__file__).resolve().parents[3]/'Saved/HighCitadel')
