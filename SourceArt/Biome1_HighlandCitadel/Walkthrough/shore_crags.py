"""Scenic crags with buried skirts. Each polygon patch is a shared 3D surface."""
def ridges(noise,smooth):
    import numpy as np
    for x0,x1,y0,y1,peaks in [
       (-803,-458,-498,-215,[(-661,-358,97,92,190,10),(-625,-358,74,92,184,10),
                         (-642,-358,117,113,168,0),(-706,-361,125,108,157,0),
                         (-587,-312,98,71,135,0)]),
       (-250,-79,-395,-185,[(-204,-289,107,117,198,1),(-176,-276,95,96,192,1),
                         (-137,-288,92,110,181,1),(-114,-264,73,106,186,1)])]:
        xx,yy=np.meshgrid(np.linspace(x0,x1,222),np.linspace(y0,y1,168))
        base=np.full_like(xx,39.)
        warp=2.6*noise(xx,yy,15,510)+1.2*noise(xx,yy,7,515)
        for cx,cy,w,l,z,crest in peaks:
            t=np.hypot((xx-cx+warp+.12*(yy-cy))/w,(yy-cy)/l)
            profile=z-(z-77)*t**(.89 if x0<-300 else 1.54)+crest*smooth(.32,.09,t)
            base=np.maximum(base,profile)+np.maximum(0,20.-abs(base-profile))**2/80.
        for j,scale in enumerate([31,13,7,3]):
            base+=scale**.71*1.2*(.43-abs(noise(xx+yy*.31,yy*.78,scale,j+241)))
        edge=np.minimum(np.minimum(xx-x0,x1-xx),np.minimum(yy-y0,y1-yy))
        base=36+(base-36)*smooth(0,21,edge)
        yield xx,yy,base
