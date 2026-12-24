"""Walkthrough 16 to 18, in metres, east / north / elevation.
The last alpine run turns west along a new ledge to the top of the stairs
(view 16). A short iron bridge crosses the chasm to a rock promontory that
carries the gate, the vaulted porch and the lower terrace (views 17 and 18).
Called by village_ground.town() after pass_ground.py. Run it directly with
NumPy to rebuild only this part from the copies in Saved/HighCitadel/_Archive/BeforeCitadel."""
from pathlib import Path
import json, struct, zlib
import numpy as np
# Hairpin above the last flight, the westward run and the top landing.
TOP=[(225.5,565.2,334.0),(226.4,568.4,334.3),(222.,570.,334.5),(211.,569.8,334.8),
     (196.,570.6,335.3),(183.,571.2,337.8),(171.5,571.5,338.0),(169.3,578.,338.0),
     (169.8,586.,337.0),(171.3,592.8,336.2)]
# Deck of the chasm bridge, the gate stair and the passage into the porch.
BRIDGE=[(173.24,597.41,336.0),(190.,620.,336.4)]
GATE=[(192.86,623.86,339.2),(194.65,626.27,339.2),(197.6,630.3,339.2),(198.34,632.36,339.2),(201.85,634.89,339.2),
      (203.09,640.75,341.),(209.6,649.6,341.),(211.2,662.,341.),(213.2,669.5,341.)]
# Walkthrough 19 to 21 (throne_meshes.py): east along the bastion to the overlook, up
# nine risers into the loggia, five more into the cloister, through the hall doors and
# round the fire pit to the foot of the dais. X0 is the axis of the cloister and hall.
X0=238.25
THRONE=[(225.,667.6,341.),(234.,666.4,341.),(X0,668.4,341.),(X0,669.44,341.),(X0,672.,343.2),
        (X0,679.,343.2),(X0,687.4,343.2),(X0,689.6,344.4),(X0,694.,344.4),(X0,701.6,344.4),
        (235.9,704.8,344.4),(235.9,711.4,344.4),(X0,713.9,344.4)]
CITADEL=TOP+BRIDGE+GATE+THRONE
# Floors of the overlook, loggia and cloister with the hall.
OVERLOOK_FLOOR=341.;LOGGIA_FLOOR=343.2;HALL_FLOOR=344.4
# Promontory outline (counter-clockwise) and the courtyard in front of the cathedral.
ROCK=[(185.5,614.5),(191.5,613.4),(197.,614.6),(200.5,618.6),(214.5,618.6),(215.5,632.),(214.5,652.),
      (213.5,666.),(181.,666.),(180.5,640.),(182.5,624.)]
GATE_FLOOR=339.2
# Crest of the rock needle in the ravine east of the bridgehead.
NEEDLE=(202.,596.,362.)
def citadel(H,road):
    """Sculpt H in place, splice the route into road and return the path mask data."""
    a=next(i for i,r in enumerate(road) if tuple(r[:2])==(230,568))
    b=next(i for i,r in enumerate(road) if tuple(r[:2])==(230,681))
    # The old cloister steps and throne road beyond (230, 681) end the list; the new route replaces them.
    assert b==len(road)-4,(b,len(road))
    road[a:]=[tuple(p) for p in CITADEL]
    sl=np.s_[236:470,1118:1300]
    j,i=np.mgrid[sl]
    x,y=(i-1008)/1.008,(1008-j)/1.008
    h=H[sl]
    def f(a,b,v):
        t=np.clip((v-a)/(b-a),0,1)
        return t*t*(3-2*t)
    def waves(x,y):
        return np.sin(x+.21*y)*np.cos(y-.15*x)+.42*np.sin(2.31*x-.79*y)+.29*np.cos(4.1*x+3.4*y)
    w=waves(x*.13,y*.087)
    r=waves(x*.61,y*.36)
    crag=w*3.1+r*1.4+waves(x*1.4,y*.96)*.6
    def blend(z,weight):
        h[:]+=weight*(z-h)
    def route(points):
        d=np.full(x.shape,999.);g=d.copy()
        for (a,b,z),(u,v,h1) in zip(points,points[1:]):
            dx=u-a;dy=v-b
            t=np.clip(((x-a)*dx+(y-b)*dy)/(dx*dx+dy*dy),0,1)
            dist=np.hypot(x-a-t*dx,y-b-t*dy)
            g=np.where(dist<d,z+(h1-z)*t,g);d=np.minimum(d,dist)
        return d,g
    def polygon(points):
        """Signed distance in metres, negative inside."""
        p=np.array(points+[points[0]],float)
        d=np.full(x.shape,1e9);inside=np.zeros(x.shape,bool)
        for (a,b),(u,v) in zip(p,p[1:]):
            dx=u-a;dy=v-b
            t=np.clip(((x-a)*dx+(y-b)*dy)/(dx*dx+dy*dy),0,1)
            d=np.minimum(d,np.hypot(x-a-t*dx,y-b-t*dy))
            cross=((b>y)!=(v>y))&(x<a+(y-b)*dx/(dy+1e-12))
            inside^=cross
        return np.where(inside,-d,d)
    # Open the corner of the old plateau east of the terrace so the porch,
    # the terrace and the bridge look out over the eastern valley.
    corner=np.maximum(np.maximum(218.-x,x-262.),np.maximum(633.-y,y-661.))
    blend(np.minimum(h,232.+.9*crag+.6*np.maximum(0.,y-640.)),f(3.5,-2.5,corner+.35*r))
    # A narrow ledge rises from the hairpin to the top landing, then widens
    # into the bridgehead. Its outside falls in broken steps to the chasm.
    td,tz=route(TOP)
    u=np.maximum(0.,td-3.4)
    ledge=tz-.3-2.4*u-.22*u*u+crag*.55*f(3.,7.,td)-f(10.,15.,td)*400.
    landing=polygon([(162.5,564.),(179.,564.5),(180.,577.),(178.5,590.),(176.5,598.),(165.5,599.5),(162.,588.),(163.5,576.)])
    plaza=np.interp(y,[560.,578.,586.,593.,600.],[338.,338.,337.,336.2,336.])-.32
    v=np.maximum(0.,landing)
    plaza=plaza-2.6*v-.2*v*v+crag*.5*f(.5,4.,landing)
    mass=np.maximum(ledge,plaza)
    # Never bury the flight below the new run.
    pd,pz=route([tuple(q) for q in road[a-6:a]])
    mass=np.minimum(mass,pz-.3+np.maximum(0.,pd-2.8)*1.6)
    region=f(150.,158.,x)*f(232.,226.,x)*f(552.,561.,y)*f(607.,601.,y)
    blend(np.maximum(h,mass),region)
    # A rock needle in the ravine east of the bridgehead closes the right side of
    # view 16. From view 15 it stands just right of the bell tower, and view 17
    # looks past it. citadel_meshes.py stacks crags on it up to about 372 m.
    needle=np.hypot(x-NEEDLE[0],(y-NEEDLE[1])*1.15)
    tip=NEEDLE[2]-np.maximum(0.,needle-3.)**1.1*3.+crag*1.5
    blend(np.maximum(h,tip),f(15.,10.,needle))
    # Open the valley west of the cathedral plateau (views 16 and 17): the old
    # ridge at 355 to 360 m becomes a cliff falling to the valley floor.
    floor=150.+6.*waves(x*.05,y*.05)+np.maximum(0.,x-171.)**1.35*38.+crag*2.
    blend(np.minimum(h,floor),f(112.,124.,x)*f(181.,176.,x)*f(636.,646.,y)*f(752.,738.,y))
    # Promontory under the gate, porch and lower terrace. Top flat at gate level;
    # the faces drop to the chasm with a battered rock profile.
    out=polygon(ROCK)
    top=np.full(x.shape,GATE_FLOOR-.2)
    # Courtyard rises gently towards the cathedral.
    top+=f(644.,664.,y)*f(207.5,204.5,x)*1.3
    # Terrace along the east edge at the upper level.
    terrace=f(204.6,205.4,x)*f(637.8,638.8,y)
    top=np.where(terrace>0,top+terrace*(341.-.2-top),top)
    face=top-np.maximum(0.,out)**1.08*3.1+crag*.9*f(.3,3.,out)
    face=np.maximum(face,120.+crag)
    weight=f(6.,0.,out)*f(167.,174.,x)*f(228.,221.,x)*f(600.,606.,y)*f(674.,668.,y)
    blend(np.where(out<0,top,np.maximum(np.minimum(h,top),face)),weight)
    # Cut the stair well into the corner of the promontory at the bridge end.
    sd,sz=route([(186.,614.6,336.4),BRIDGE[1],GATE[0]])
    blend(np.minimum(h,sz-.35),f(4.6,3.9,sd))
    # Keep the drop under the bridge and in front of the gate stair open.
    bd,bz=route(BRIDGE)
    blend(np.minimum(h,bz-24.+crag),f(4.5,2.5,bd)*f(186.,182.,x)*f(176.,180.,x))
    # Open the ravine along the east side of the span, short of the gate abutment (view 17).
    (bx,by,_),(ex,ey,_)=BRIDGE
    span=np.hypot(ex-bx,ey-by);ux,uy=(ex-bx)/span,(ey-by)/span
    along=(x-bx)*ux+(y-by)*uy
    side=(x-bx)*uy-(y-by)*ux
    blend(np.minimum(h,330.-np.maximum(0.,side-3.4)**1.1*3.+crag),
          f(3.,3.6,side)*f(14.,11.,side)*f(4.,8.,along)*f(26.5,24.,along))
    # Walkthrough 19: cut the east end of the bastion back to a cliff under the overlook,
    # the loggia and the outer cloister terrace, down to the shelf of the old corner cut.
    edge=244.6+.35*crag
    bastion=f(edge,edge+1.4,x)*f(658.,662.,y)*f(691.,687.,y)
    blend(np.minimum(h,244.+.9*crag+.3*np.maximum(0.,y-664.)),bastion)
    # Keep the ground below the floors of the loggia, the cloister with its terrace and the hall.
    def rect(x0,x1,y0,y1):return f(x0-.3,x0,x)*f(x1+.3,x1,x)*f(y0-.3,y0,y)*f(y1+.3,y1,y)
    blend(np.minimum(h,LOGGIA_FLOOR-.5),rect(232.8,244.8,671.8,687.8))
    blend(np.minimum(h,HALL_FLOOR-.55),np.maximum(rect(233.9,249.8,687.4,699.2),rect(227.9,249.8,698.9,722.6)))
    # Grade the walkable route itself.
    rd,rz=route(TOP+BRIDGE[:1])
    # Under the paved walk the ground sits below the slab; past its end it meets the paving.
    blend(rz-.28+.25*f(576.8,578.6,y)+.016*rd,f(3.9,2.35,rd)*f(560.,566.,y))
    gd,gz=route(GATE[1:])
    blend(np.minimum(h,gz-.22),f(3.4,1.6,gd)*f(623.,627.,y))
    # Path mask: replace the old crown route with the new line.
    full=[tuple(p) for p in road[a-6:a+len(CITADEL)+3]]
    ld,_=route(full)
    mask=f(158.,164.,x)*f(262.,256.,x)*f(553.,559.,y)*f(700.,694.,y)
    lane=np.clip(1.-ld/3.2,0,1)*(1.-f(2.,.5,bd)*f(596.,599.,y)*f(621.,618.,y))
    return (sl,mask,lane)

if __name__=='__main__' and 'stage' not in globals():
    out=Path(__file__).resolve().parents[3]/'Saved/HighCitadel'
    old=out/'_Archive/BeforeCitadel'
    site=json.loads((old/'site.json').read_text())
    H=np.fromfile(old/'HighCitadel.r16','<u2').reshape(2017,-1).astype('d')*1100/65536
    before=H.copy()
    sl,mask,lane=citadel(H,site['road'])
    np.savez(out/'CitadelBase.npz',heights=np.rint(before[sl]*65536/1100).astype('<u2'),
             rows=[sl[0].start,sl[0].stop],cols=[sl[1].start,sl[1].stop])
    def chunk(t,b):return struct.pack('>I',len(b))+t+b+struct.pack('>I',zlib.crc32(t+b))
    png=(old/'T_HighCitadel_Path.png').read_bytes()
    raw=np.frombuffer(zlib.decompress(png[41:-16]),'u1').reshape(2017,2018)
    assert not raw[:,0].any()
    trail=raw[:,1:].astype('d')/255
    trail[sl]+=mask*(lane-trail[sl])
    H=np.clip(H,1,1099)
    encoded=np.rint(H*65536/1100)
    encoded.astype('<u2').tofile(out/'HighCitadel.r16')
    for name,a,depth in [('T_HighCitadel_Path.png',np.rint(trail*255).astype('u1'),8),('HighCitadel.png',encoded.astype('>u2'),16)]:
        raw=b''.join(b'\0'+row.tobytes() for row in a)
        (out/name).write_bytes(png[:8]+chunk(b'IHDR',struct.pack('>IIBBBBB',2017,2017,depth,0,0,0,0))+chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b''))
    (out/'site.json').write_text(json.dumps(site))
    print('Citadel route',len(site['road']))
