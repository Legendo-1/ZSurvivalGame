"""Walkthrough 19: the eastern valley below the citadel overlook, in metres
(x east, y north, z elevation).

east(x,y,h) widens the old trough under the citadel into a broad valley floor,
pulls the near northern shoulder back, closes the valley with the outer ranges
about 3.5 km east (its far ranges) and raises the pointed peak north-east of the overlook
(painting 19). LAKE is the lake on the valley floor about 2 km out.

bake.py applies it twice: to the Landscape after town(), when the basalt and
pine scatter has already chosen its cells from the earlier heights (so the
random layout of the rest of the map is unchanged), and to the outer range
rings of SM_NorthernRanges, so the two stay continuous at the 1 km border."""
import numpy as np
# Valley axis: from the overlook (240, 664) towards a bearing of 93 degrees.
O=(240.,664.)
AXIS=np.radians(93.)
D=(np.sin(AXIS),np.cos(AXIS))      # along the valley
NRM=(-np.cos(AXIS),np.sin(AXIS))   # across, positive to the north
# Lake centre (along, across), half axes along and across, and water level.
LAKE=(2080.,-25.,600.,215.,100.)
# Side valley from the main floor to the foot of the pointed peak.
SIDE=((430.,742.),(1330.,1310.))
def lake_centre():
    s,t,*_=LAKE
    return (O[0]+s*D[0]+t*NRM[0],O[1]+s*D[1]+t*NRM[1])
def _smooth(a,b,v):
    v=np.clip((v-a)/(b-a),0,1)
    return v*v*(3-2*v)
def _noise(x,y,s,seed):
    g=np.random.default_rng(seed).uniform(-1,1,(512,512)).astype('f')
    u=np.asarray(x)/s+7.31;v=np.asarray(y)/s+3.17
    i=np.floor(u).astype('i');j=np.floor(v).astype('i')
    a=_smooth(0,1,u-i);b=_smooth(0,1,v-j)
    top=g[j%512,i%512]+(g[j%512,(i+1)%512]-g[j%512,i%512])*a
    low=g[(j+1)%512,i%512]+(g[(j+1)%512,(i+1)%512]-g[(j+1)%512,i%512])*a
    return top+(low-top)*b
def east(x,y,h):
    x=np.asarray(x,'d');y=np.asarray(y,'d');h=np.asarray(h,'d')
    dx=x-O[0];dy=y-O[1]
    s=dx*D[0]+dy*D[1]
    t=dx*NRM[0]+dy*NRM[1]
    sp=np.maximum(s,0.)
    f=_noise(x,y,260.,911)
    g=_noise(x,y,70.,912)
    # Floor and side slopes widen down the valley, mostly on the north side: the
    # southern massif stays as the right-hand wall of view 19 and the backdrop of
    # the village views.
    north=_smooth(-40.,40.,t)
    # The south side only opens round the lake, far down the valley.
    south=.03+.09*_smooth(1200.,1900.,s)
    half=60.+(south+(.12-south)*north)*sp+40.*f
    run=150.+(.05+.17*north)*sp
    rise=190.+.13*sp
    floor=101.-.003*sp+5.*g+3.*f
    # The side profile keeps climbing past the run, so the mountains beyond are kept.
    v=np.maximum(abs(t)-half,0.)/run
    side=floor+rise*v**1.35+(14.+.02*sp)*g*np.minimum(v,1.)
    reach=half+run*1.6+90.
    weight=_smooth(reach,half+run*.55,abs(t))*_smooth(18.,95.,s)*_smooth(3900.,2700.,s)
    # The southern massif keeps its old trough wall until the lake.
    weight*=np.maximum(north,_smooth(1200.,1900.,s))
    # Never carve the citadel rock itself.
    weight*=_smooth(262.,300.,x)
    out=np.minimum(h,h+weight*(side-h))
    # Side valley north-east towards the pointed peak, so the overlook looks up it past
    # the dark northern massif on the left.
    ax,ay=SIDE[0];bx,by=SIDE[1]
    L=np.hypot(bx-ax,by-ay);ux,uy=(bx-ax)/L,(by-ay)/L
    a=(x-ax)*ux+(y-ay)*uy;c=-(x-ax)*uy+(y-ay)*ux
    ac=np.clip(a,0.,L)
    width=50.+.14*ac+25.*f
    notch=105.+170.*(ac/L)**1.5+6.*g+np.maximum(abs(c)-width,0.)*(.8+.25*f)
    out=np.minimum(out,out+_smooth(-90.,30.,a)*_smooth(L+350.,L,a)*(notch-out))
    # Lake basin on the floor.
    ls,lt,la,lb,lz=LAKE
    e=np.hypot((s-ls)/la,(t-lt)/lb)
    out=np.minimum(out,np.where(e<1.35,lz-3.+_smooth(.8,1.3,e)*9.+_smooth(1.,1.35,e)*(out-lz-6.),out))
    # Far ranges close the valley about 4.5 km out, in front of the old trough that
    # ran on to the horizon.
    far=_smooth(2700.,4000.,s)
    out=np.maximum(out,(700.+260.*_noise(x,y,520.,913)+120.*f+60.*g+np.maximum(0.,abs(t)-150.)*.25)*far)
    # Pointed peak north-east of the overlook: four sharp ridges, about 880 m.
    px,py=1520.,1450.
    u=(x-px)*.766+(y-py)*.643;w=-(x-px)*.643+(y-py)*.766
    pyramid=880.-780.*((abs(u)**1.25+abs(w*1.15)**1.25)**(1/1.25)/820.)**.92+28.*g+40.*f
    # A lower shoulder to its right, stepping down to the valley.
    qx,qy=1980.,1120.
    shoulder=590.-490.*(np.hypot((x-qx)/560.,(y-qy)/380.))**.9+30.*g
    peaks=np.maximum(pyramid,shoulder)*_smooth(2.,60.,t)
    out=np.maximum(out,peaks)
    return out
