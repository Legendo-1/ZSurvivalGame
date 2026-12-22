"""Model the two east-bank shelves and the mountain that carries the crossing."""
import numpy as np

def chasm(H,road):
    sl=np.s_[433:794,1029:1318]
    j,i=np.mgrid[sl]
    x,y=(i-1008)/1.008,(1008-j)/1.008
    h=H[sl]
    def fade(a,b,t):
        s=np.clip((t-a)/(b-a),0,1)
        return s*s*(3.-2.*s)
    def grain(u,v):
        return np.sin(u+.39*v)*np.cos(v-.41*u)+.5*np.sin(2.8*u-v*1.37)+.32*np.cos(3.85*u+2.7*v)
    broad=grain(x*.153,y*.069)
    coarse=grain(x*.53,y*.31)
    fine=grain(x*1.6,y*.87)
    fault=3.35*broad+1.44*coarse+.74*fine
    # Rest the old bridge deck on its new east abutment and open the valley
    # upstream. The approach to the second bridge retains its own elevation.
    weight=fade(212,224,y)*fade(570,542,y)*fade(304,252,x)
    def cut(z,w):
        h[:]+=weight*w*(z-h)
    # Tree-covered shelf across the near gully. It stops short of the upper saddle.
    edge=np.interp(y,[218,234,248,258,271,298,322,353,382,409,423],
                       [38,34,30.9,34,40,56,66,76,84,95,98])
    spur=x-edge+1.14*broad+.39*coarse
    ledge=np.interp(y,[219,238,250,266,290,310,341,368,411],
                      [177,192,200.6,197,191,206,216,224,239])
    ledge+=np.clip(spur-3,0,32)*.31+fault*.51+np.sin(y*.29)
    head=116+.054*y+fault*1.9
    shoulder=fade(-3.65,2.,spur)
    target=head+(ledge-head)*shoulder
    cut(target,fade(26.5,30.,x)*fade(115.,76.,x)*fade(218.,234.,y)*fade(382,345,y))
    # Main gorge runs under the iron arch. Its banks are broken by tall ribs
    # and the notch turns towards the north once past the landing.
    crest=np.interp(y,[308,350,383,405,429,442,451,465,489,517,548],
                   [142,133,125,115,109,106,104,112,128,141,151])
    offset=x-crest
    margin=offset+fault*.64
    floor=111+.045*(y-373)+fault*1.16
    bench=274.+np.clip(y-450,-58,106)*.47+fault
    front=fade(-8.5,1.5,margin)
    low=115+fault*1.1+front*(bench-115-fault*1.1)
    # A broken spine rises above the *outer* edge of the walk, with a very
    # steep west face. Preserve the low sightline across its southern spur.
    spine=bench.copy()
    for u,v,z,k,t in [(165,370,352,1.68,1.91),(160,397,361,1.62,1.94),
                     (141,421,356,1.91,2.15),(174,411,389,2.1,2.31),
                     (219,397,394,1.38,1.93),(252,439,419,1.2,1.93),
                     (258,489,443,1.66,1.31),(258,545,471,1.57,1.87)]:
        slope=np.hypot(k*(x-u+.19*(y-v)+fault*.42),t*(y-v))
        spine=np.maximum(spine,z-slope+fault*1.39+3.2*np.cos(x*.4+y*.18))
    # Cut the saddle at the first turn and expose the stair switchbacks.
    track=1.e5*np.ones_like(h);grade=np.zeros_like(h)
    for a,b in zip(road,road[1:]):
        if not 450<=a[1]<581 or a[0]<157:continue
        u,v,z=a;dx,dy,dz=np.subtract(b,a)
        f=np.clip(((x-u)*dx+(y-v)*dy)/(dx*dx+dy*dy),0,1)
        d=np.hypot(x-u-dx*f,y-v-dy*f)
        grade=np.where(d<track,z+dz*f,grade)
        track=np.minimum(d,track)
    spine=np.minimum(spine,grade+np.maximum(track-5.,0)*2.29+np.maximum(0,2.4*fault))
    rise=fade(3.,19.,margin)*fade(311.,383.,y)
    lip=low+rise*(spine-bench)
    # Preserve the river cut at the bottom and leave daylight below the bridge.
    toe=np.minimum(floor,h)
    east=toe+(lip-toe)*fade(-10,-5,margin)
    cut(east,fade(73.,92.,x)*fade(304,356,y)*fade(5.5,9.,track))
    # Projecting knob on the outside of the eastern summit.
    crest=361.0-np.hypot((x-142)*2.02,(y-416)*2.86)+fault*1.1
    cut(np.maximum(crest,h),fade(100,122,x)*fade(180,152,x)*fade(370,408,y)*fade(439,423,y))
    # A diagonal saddle allows the spires to rise clear of the near ridge
    # from the river gate. Keep its eastern shoulder above the new gate.
    cutline=156.+.305*(y-33)+.69*fault
    saddle=fade(318,380,y)*fade(453,432,y)*fade(87,114,x)*fade(.306,.257,(x-1.5)/(y+44))
    cut(np.minimum(h,cutline),saddle)
    # Grade the inside of each alpine hairpin down to a continuous talus
    # slope. It is exposed on the valley side and rises into rock to the east.
    approach=np.interp(y,[435,450,469,477,493,500,518,527,546,556,568],
                      [272,274,286,290,302,304,317,321,330,333,335])
    ascent=approach+.08*(x-193)+.39*fault+np.maximum(0.,x-229)*1.85
    ascent-=np.maximum(0,170.-x)*1.6*fade(450.,491.,y)
    inside=fade(136,161,x)*fade(260,235,x)*fade(435,450,y)*fade(5.42,9.,track)
    cut(np.minimum(h,ascent),inside)
    # A rock terrace carries the second half of the crossing. The open span
    # ends at the stone gate. Keep a six metre clear lane to the alpine stairs.
    shelf=fade(98.,105.,x)*fade(170.,156.,x)*fade(17.,5.,abs(y-450))
    cut(273.91+.04*coarse*fade(3.,9.,abs(y-450)),shelf*fade(4.95,5.51,track))
    # Keep crag noise and interpolation below the paving across the join.
    h[(x>=95)&(x<152)&(abs(y-450)<4.5)]=np.minimum(h[(x>=95)&(x<152)&(abs(y-450)<4.5)],273.90)
    # The notch between the two masses stays low in the distance.
    cut(np.minimum(h,130+fault+np.maximum(0,y-482)*.57),
        fade(79,92,x)*fade(123,106,x)*fade(457,491,y)*fade(565,537,y))
    # Carry the worn paving east from the bridge onto the spur.
    return sl,fade(4.55,2.5,abs(y-450))*fade(101,110,x)*fade(169,154,x)
