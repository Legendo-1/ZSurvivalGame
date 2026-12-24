"""Jointed basalt, windblown pines, bank gravel, grasses and old boundary fences."""
from mathutils import Vector
rng.seed(75)
canopy_points=[]
def sample(x,y):
    i=(1000-y)*1.008;j=(1000+x)*1.008
    a=int(i);b=int(j)
    return float(mix(mix(H[a,b],H[a,b+1],j-b),mix(H[a+1,b],H[a+1,b+1],j-b),i-a))
def offpath(x,y):
    return float(d[round((1000-y)*1.008),round((1000+x)*1.008)])
def rod(a,b,r,s,steps=5):
    a=Vector(a);b=Vector(b)
    axis=(b-a).normalized()
    side=axis.orthogonal().normalized();up=axis.cross(side)
    k=len(verts)
    # Taper long stems in sections so the narrow tip still forms complete
    # triangles after the sliver check in the FBX exporter.
    segments=max(1,math.ceil((b-a).length/(min(r,s)*185)))
    for step in range(segments+1):
        center=a.lerp(b,step/segments)
        radius=mix(r,s,step/segments)
        k=len(verts)
        for i in range(steps):
            t=i*2*pi/steps
            verts.append(tuple(center+radius*(side*cos(t)+up*sin(t))))
        if step:join(k-steps,k,steps)
    faces.append(tuple(range(k,k+steps)))
def pebble(x,y,z,w):
    # Tumbled, low-profile stones with a narrower rounded top.
    j=len(verts);a=R(0,pi);v=R(.59,.97)*w;h=R(.39,.79)*w
    for dz,f in [(-.62,.82),(.32,1.),(.85,.61)]:
        k=len(verts)
        for l in range(6):
            b=pi*l/3+R(-.09,.09)
            dx,dy=w*cos(b)*f,v*sin(b)*f
            verts.append((x+dx*cos(a)-dy*sin(a),y+dx*sin(a)+dy*cos(a),z+h*(dz+R(-.11,.11))))
        if k>j:join(k-6,k,6)
    verts.append((x,y,z+h))
    for l in range(6):faces.append((j+12+l,j+12+(l+1)%6,j+18))
def shingle(x,y,z,w):
    j=len(verts);angle=R(0,6.28)
    for i in range(6):
        t=angle+pi*i/3
        verts.append((x+w*cos(t),y+w*.79*sin(t),z+w*R(-.29,.16)))
    verts.extend([(x+w*.15,y-w*.18,z+w*.53),(x,y,z-w*.62)])
    for i in range(6):
        l=j+(i+1)%6
        faces.extend([(j+i,l,j+6),(l,j+i,j+7)])
# The same dark stack breaks both horizons.
for i in range(310):
    a=R(0,2*pi);rad=R(.02,1.12)
    x=-424+22*rad*cos(a);y=-677+16*rad*sin(a)
    h=(1-rad**1.22)*25+R(2,10)+3*sin(a*3)
    rock(x,y,55,R(.9,4.5),max(5,h),R(-3,2))
for x,y,z in [(-424,-674,93),(-430,-680,91),(-418,-680,88),(-393,-680,67),(-454,-682,64)]:
    rock(x,y,55,3.8,z-55,1.9)
# Dipping strata on the right in each opposed view. Since the walkthrough 01-03 pass these
# outcrops are jointed slabs in moor_meshes.py (SM_MR_Slabs); the loop still runs so that
# the random sequence, and so every later mesh, stays the same.
strata_v,strata_f=len(verts),len(faces)
for x,y,h,vx,vy in [(-56.2,-650,7.55,.64,.31),(-47,-656,3.5,.55,.48),
                     (-62,-608,13,.12,.81),(-43,-605,2.9,.12,.81),(-91,-586,6,.26,1)]:
    for i in range(28):
        u=x+R(-5,5);v=y+R(-4,4)
        if offpath(u,v)<4:continue
        z=sample(u,v)
        rise=h*R(.45,1.0)
        # Column joints continue through tapering sections with broken ends.
        width=R(.44,.92)
        count=6
        for j,(t,scale) in enumerate([(-.38,1.25),(.48,1.07),(.91,.96),(1,.76)]):
            k=len(verts)
            for l in range(count):
                a=l*pi/3+.18
                r=width*scale*R(.88,1.12)
                verts.append((u+rise*vx*t+r*cos(a),v+rise*vy*t+r*sin(a),z+t*rise+R(-.18,.18)))
            if j:join(k-count,k,count)
        faces.append(tuple(range(k,k+count)))
    for i in range(92):
        u=x+R(-9,9);v=y+R(-9,9)
        if offpath(u,v)>2:shingle(u,v,sample(u,v),R(.2,1.25))
del verts[strata_v:];del faces[strata_f:]
for i in range(1100):
    x=R(-387,-165);y=R(-645,-549)
    z=sample(x,y)
    if 61<z<81 and y<-570:rock(x,y,z-5,R(.9,2.3),R(4,6.7),.8)
reflection_rocks=np.asarray(verts,dtype='f')
export('SM_LochStrata')
def beachxy(r,t):return -310+.965926*r-.258819*t,-893+.258819*r+.965926*t
for i in range(10500):
    t=R(6.7,17) if i<6300 else R(9,46);r=R(-.75,6.7)+t*.327
    x,y=beachxy(r,t);z=sample(x,y)
    if z>59.77 and offpath(x,y)>1.7:
        w=R(.036,.158)*(1+.76*int(i%26==0))
        pebble(x,y,z+R(-.027,.045),w)
# Stones on the moor by the trail. Since the walkthrough 01-03 pass the moor has mossy
# boulders from moor_meshes.py instead; the loop keeps the random sequence.
moor_v,moor_f=len(verts),len(faces)
for i in range(2600):
    x=R(-103,14);y=R(-729,-579);v=offpath(x,y)
    if 1<v<13:
        shingle(x,y,sample(x,y),R(.04,.24) if v<3 else R(.1,.63))
del verts[moor_v:];del faces[moor_f:]
# Separate wet cobbles on the shallow lip of the pool.
for i in range(1750):
    t=R(8.1,16.7);r=R(1.65,4.3)+.18*(t-8.)
    x,y=beachxy(r,t);z=sample(x,y)
    if 59.84<z<60.24:pebble(x,y,z+.018,R(.033,.123))
export('SM_Shingle',True)
# Fences follow the hairpins rather than bridging turns.
for start,end,side in [(17,21,1),(17,24,-1),(25,34,-1),(26,33,1)]:
    prev=None
    for (x,y,_),(u,v,_) in zip(moor[start:end],moor[start+1:end+1]):
        l=hypot(u-x,v-y)
        for j in range(max(1,round(l/3.2))):
            t=j/max(1,round(l/3.2))
            xx=mix(x,u,t)+side*(v-y)/l*3.45
            yy=mix(y,v,t)-side*(u-x)/l*3.45
            z=sample(xx,yy)
            if offpath(xx,yy)<2.3:prev=None;continue
            rod((xx,yy,z-.41),(xx+R(-.2,.2),yy,z+R(.83,1.06)),.069,.059)
            if prev and R(0,1)>.09:
                for dz in [.36,.71]:
                    rod((prev[0],prev[1],prev[2]+dz),(xx,yy,z+dz),.037,.037)
            prev=(xx,yy,z)
# The beach stumps and logs below are scanned driftwood now (realism Step 3, step3_pcg.py). The loops keep the
# random sequence and drop their geometry.
beach_v,beach_f=len(verts),len(faces)
for r,t,s in [(-10.5,17,1.04),(-7.2,16.4,.96),(-4.9,8.76,.71),(7.7,11,.55),(9,16,.51),(14,22,.65)]:
    x,y=beachxy(r,t);z=sample(x,y)-.03
    lean=-.74 if r<-9 else .48
    root=(x,y,z-.21);fork=(x+.19*lean,y+.08,z+.61*s)
    rod(root,fork,.28*s,.148*s,8)
    rod(fork,(x+lean,y-.05,z+1.72*s),.157*s,.067*s,7)
    rod((x+.43*lean,y,z+1.02*s),(x-.35*lean,y-.13,z+1.36*s),.062*s,.022*s,5)
    for i in range(6):
        a=R(0,6.28);l=R(.48,1.46)*s
        mid=(x+cos(a)*l*.57,y+sin(a)*l*.57,z+.42*s)
        rod(fork,mid,.116*s,.071*s)
        rod(mid,(x+cos(a)*l,y+sin(a)*l,z+R(-.14,.18)*s),.072*s,.015*s)
for i in range(12):
    r,t=R(7.4,13),R(8.5,18)
    x,y=beachxy(r,t);a,b=beachxy(r-R(1.4,3.5),t+R(-1,1))
    rod((x,y,sample(x,y)+.04),(a,b,sample(a,b)+.04),.086,.059,7)
# Driftwood is bleached near the crown and splits into roots in the peat.
for r,t,dx,dy,diam in [(-5.85,9.4,2.25,-1.46,.126),(-9.25,16.55,3.8,.44,.104),
                     (8.3,12.6,-3.38,1.8,.105),(7.65,10.4,-2.31,-.47,.084),
                     (11.1,18.3,-4.8,-.71,.149),(-6.8,13.3,2.7,-.44,.066)]:
    prev=None
    for j in range(9):
        f=j/8
        x,y=beachxy(r+dx*f+.08*sin(f*5),t+dy*f+.11*sin(f*6))
        z=max(60.,sample(x,y))+diam*.82
        a=(x,y,z)
        if prev:rod(prev,a,diam*(1.29-.6*f),diam*(1.22-.6*f),8)
        if j in (2,4,7):rod(a,(x+R(-.32,.26),y+.16,z+R(.17,.43)),diam*.42,.018)
        prev=a
del verts[beach_v:];del faces[beach_f:]
# The upturned stumps are in moor_meshes.py (SM_MR_Wood) since the walkthrough 01-03 pass.
# This loop keeps the random sequence and drops its geometry.
stumps_v,stumps_f=len(verts),len(faces)
for r,t,height in [(-10.15,17.3,2.25),(-7.49,16.77,1.71),(-4.96,8.88,1.1),(7.6,12.28,1.17)]:
    x,y=beachxy(r,t);z=max(59.97,sample(x,y))
    axis=-.51 if r<-9 else .41
    for j in range(12):
        a=j*pi/6
        start=(x+.14*cos(a),y+.14*sin(a),z+.47)
        knee=(x+.49*cos(a),y+.53*sin(a),z+R(.18,.48))
        tip=(x+R(.8,1.48)*cos(a),y+R(.8,1.48)*sin(a),z+R(-.21,.08))
        rod(start,knee,.087,.062);rod(knee,tip,.062,.013)
        if j%3==0:
            rod((x,y,z+.31),(x+axis+R(-.2,.2),y+R(-.2,.2),z+height*R(.66,1.1)),.113,.013,6)
del verts[stumps_v:];del faces[stumps_f:]
# 24 pale, bare trees stood at the front of the pine stand here, up to 31 m of trunk without a crown: telephone poles on the skyline of view 03.
# The planted forest replaced them (realism Step 3c). The loop keeps the random sequence and drops its geometry.
saved=rng.getstate();poles_v,poles_f=len(verts),len(faces)
for i in range(24):
    x=R(-144,-113);y=R(-698,-687)
    z=sample(x,y);h=R(18,31)
    if z<72:continue
    lean=R(-1.,1.)
    rod((x,y,z-.7),(x+lean,y,z+h),.238,.047,6)
    for j in range(17):
        f=R(.23,.98);a=R(0,2*pi);w=R(1.4,3.65)*(1.14-f)
        root=(x+lean*f,y,z+h*f)
        tip=(root[0]+w*cos(a),y+w*sin(a),root[2]+R(.08,.99))
        rod(root,tip,.089,.021,4)
        rod(tip,(tip[0]+.53*cos(a),tip[1]+.39*sin(a),tip[2]+.57),.031,.013,4)
rng.setstate(saved)
del verts[poles_v:];del faces[poles_f:]
export('SM_FellFence')
# Open woodland on the far shore, with irregular branch whorls.
for i in range(4300):
    x=R(-792,-94);y=R(-841,-427)
    if i<700:x=R(-258,-99);y=R(-561,-449)
    if 700<=i<900:x=R(-95,-62);y=R(-722,-679)
    z=sample(x,y)
    if z<63 or z>128 or offpath(x,y)<6:continue
    if 700<=i<900:
        if y>-714 or x>-87:continue
    elif (x>-370 and y<-590) or (x>-372 and y<-534 and R(0,1)<.86):continue
    if -358<x<-115 and y<-490 and i%3:continue
    h=R(3.6,9.4);w=h*R(.092,.156)
    canopy_points.append((x,y,z,h,w))
    rod((x,y,z-1),(x,y,z+.93*h),.18,.036,4)
    for j in range(5):
        k=len(verts);f=j/5
        for l in range(7):
            a=l*2*pi/7+f*4
            radius=w*(1.1-f)*R(.55,1.4)
            verts.append((x+cos(a)*radius,y+sin(a)*radius,z+h*(.13+.85*f+R(-.085,.06))))
        verts.append((x,y,z+h*(.56+.57*f)))
        for l in range(7):faces.append((k+l,k+(l+1)%7,k+7))
# Serrated crowns and bare snags at the nearer tree line.
needles=random.Random(176)
def pine(x,y,h,snag,breadth=1.,base_z=None,boughs=False):
    z=sample(x,y) if base_z is None else base_z
    r=h*R(.084,.13)*breadth
    if not snag:canopy_points.append((x,y,z,h,r))
    rod((x,y,z-1),(x+.22,y,z+h),h*(.011 if snag else .008),.036,6)
    for i in range(12):
        f=.13+.068*i
        height=z+h*f
        radius=r*(1.18-f)*R(.78,1.22)
        if snag:
            a=R(0,6.28)
            rod((x+.22*f,y,height),(x+cos(a)*radius,y+sin(a)*radius,height+R(.2,1.3)),.073,.019,4)
            continue
        k=len(verts)
        for l in range(16):
            a=l*pi/8+i*3.5
            d=R(.79,1.31)*radius*(.37 if l%2 else 1)
            verts.append((x+d*cos(a),y+d*sin(a),height+h*R(-.046,.022)))
        verts.append((x+.14,y,height+h*(.174-.076*f)))
        for l in range(16):faces.append((k+l,k+(l+1)%16,k+16))
        if boughs or (y<-670 and x>-166 and h>15):
            # Irregular skirts of hanging boughs layered over the inner crown.
            for b in range(9):
                a=2*pi*(b+needles.uniform(-.25,.25))/9+i*2.32
                radial=radius*needles.uniform(.82,1.45)
                dx=radial*cos(a);dy=radial*sin(a)
                dz=needles.uniform(.07,.38)*radial
                k=len(verts)
                verts.extend([(x+.16,y,height+.61*radial),
                    (x+.66*dx+.235*dy,y+.66*dy-.235*dx,height-.18*radial),
                    (x+dx,y+dy,height-dz),
                    (x+.7*dx-.23*dy,y+.7*dy+.23*dx,height-.28*radial),
                    (x+.62*dx,y+.62*dy,height+.18*radial)])
                faces.extend([(k,k+1,k+4),(k+1,k+2,k+4),(k+2,k+3,k+4),(k+3,k,k+4)])
for i in range(730):
    if i<300: x,y=R(-159,-63),R(-740,-677)
    elif i<500:x,y=R(-219,-104),R(-603,-547)
    elif i<640:x,y=R(-251,-124),R(-587,-553)
    else:x,y=R(-240,-162),R(-626,-591)
    if offpath(x,y)<6 or sample(x,y)<62:continue
    if y<-675:
        if y>-703 or (x>-107 and y>-718):continue
        h=R(22,42)*min(1.15,max(.48,1.13-(abs(x)-93)*.009))
    else:
        if x>-154 and y<-558:continue
        h=R(6,14)
    pine(x,y,h,i%9==0)
for i in range(340):
    x=R(-205,-127);y=R(-605,-565)
    if offpath(x,y)<12 or sample(x,y)<67:continue
    pine(x,y,R(6,13),i%14==0)
for i in range(44):
    x=R(-153,-122);y=R(-712,-690)
    if sample(x,y)>62:pine(x,y,R(12,23),i%3==0)
# Snowline in the west, clumps on the crest and a stand of silver snags.
for i in range(920):
    x=R(-773,-449);y=R(-581,-430);z=sample(x,y)
    if z<67 or z>118+7*sin(.087*x) or i%4 and x>-503:continue
    h=R(3.8,10.4);w=h*.13
    canopy_points.append((x,y,z,h,w))
    for f in (.04,.33,.59):
        k=len(verts)
        for j in range(7):
            a=j*2*pi/7
            verts.append((x+w*(1-f)*cos(a),y+w*(1-f)*sin(a),z+h*f+R(-.28,.29)))
        verts.append((x,y,z+h*(.61+.39*f+.15)))
        for j in range(7):faces.append((k+j,k+(j+1)%7,k+7))
for i in range(146):
    x=R(-254,-169);y=R(-597,-562)
    if sample(x,y)>70 and (x>-213 or i%4==0):
        pine(x,y,R(9,19),i%12==0)
for i in range(71):
    x=R(-145,-103);y=R(-706,-691)
    if sample(x,y)>74:pine(x,y,R(17,32),i%3!=0)
np.savez_compressed(out/'shore_objects.npz',trees=np.array(canopy_points,dtype='f'),rocks=reflection_rocks)
export('SM_LochPines')
for i in range(21100):
    if i<2700:
        x,y=beachxy(R(-12,4),R(7.8,18.8))
    elif i<10000:
        x=R(-69,-21);y=R(-715,-667)
    else:
        x=R(-80,-3);y=R(-639,-583)
    z=sample(x,y)
    if offpath(x,y)<.98 or z<59.92 or sin(x*.93+sin(y*.84))+cos(y*.65)<-.85:continue
    s=R(.08,.34)
    for j in range(6):
        a=R(0,6.28);u=x+R(-.16,.16);v=y+R(-.16,.16)
        k=len(verts)
        verts.extend([(u-.026*cos(a),v-.026*sin(a),z-.1),(u+.026*cos(a),v+.026*sin(a),z-.1),
                      (u+.13*cos(a)+.09,v+.21*sin(a),z+s*R(.68,1.35))])
        faces.append((k,k+1,k+2))
# Low, irregular peat clumps just above the water, interleaved with reeds.
for i in range(3800):
    r=R(-10,3.6);t=R(8,18)
    x,y=beachxy(r,t);z=sample(x,y)
    if z<59.97 or z>60.42 or offpath(x,y)<2:continue
    w=R(.059,.21)
    shingle(x,y,z-.026,w)
# Gather moss on the shallow margin. A few small islands interrupt the
# smooth water contour where the one-metre Landscape grid is too coarse.
saved=rng.getstate()
for r,t,l,w in [(-3.28,10.58,1.3,.53),(-1.5,8.78,1.35,.51),
                (-.34,9.22,.69,.42),(1.81,10.46,.73,.4),(.53,12.51,.63,.32),
                (-6.21,14.33,2.,.63),(-2.28,14.39,1.49,.37)]:
    for j in range(215):
        a=R(0,2*pi);q=R(0,1.03)**.58
        x,y=beachxy(r+cos(a)*q*l,t+sin(a)*q*w)
        z=max(59.93+.18*(1.-q),sample(x,y))
        shingle(x,y,z,R(.064,.237))
        if j%4==0:
            for k in range(9):
                dx=R(-.11,.11);dy=R(-.09,.09)
                i0=len(verts)
                verts.extend([(x+dx-.013,y+dy,z),(x+dx+.013,y+dy,z),(x+dx*1.6+.028,y+dy*1.4,z+R(.16,.38))])
                faces.append((i0,i0+1,i0+2))
rng.setstate(saved)
export('SM_Tussocks')
# Fine, bent grass blades in the first few metres around the trail.
for i in range(12500):
    if i<5450:x,y=R(-59,-41),R(-696,-673)
    elif i<11000:x,y=R(-33,-11),R(-620,-600)
    else:x,y=beachxy(R(-9,1.5),R(8,17))
    z=sample(x,y)
    if offpath(x,y)<.91 or z<59.96:continue
    h=R(.075,.28)
    for j in range(5):
        a=R(0,2*pi);le=R(.45,1.28)*h
        u=x+R(-.085,.085);v=y+R(-.085,.085)
        w=R(.007,.014)
        dx,dy=w*sin(a),-w*cos(a)
        sx,sy=le*cos(a)*.62+.042,le*sin(a)*.62
        k=len(verts)
        verts.extend([(u-dx,v-dy,z-.055),(u+dx,v+dy,z-.055),
            (u+dx+.29*sx,v+dy+.29*sy,z+.57*le),(u-dx+.29*sx,v-dy+.29*sy,z+.57*le),
            (u+sx,v+sy,z+le)])
        faces.extend([(k,k+1,k+2,k+3),(k+3,k+2,k+4)])
export('SM_FellGrass')
stage('shore_crags.py')
crag_grids=list(ridges(noise,smooth))
np.savez_compressed(out/'shore_crags.npz',*[np.stack(g) for g in crag_grids])
for xx,yy,base in crag_grids:
    rows,cols=xx.shape
    for r in range(rows):
        k=len(verts)
        verts.extend(zip(xx[r],yy[r],base[r]))
        if r:join(k-cols,k,cols,False)
export('SM_WestHorns',True)
