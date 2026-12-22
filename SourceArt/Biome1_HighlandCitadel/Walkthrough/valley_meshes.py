"""River, trees, stones, grass and roadside timber for cameras 04 to 06."""
rng.seed(1457)
def waterline(y):return float(section(channel,y,2))
def axis_x(y):return float(section(channel,y,0))
def edge(y):return float(river_width(y))
def thresh(x,y):return abs(x-axis_x(y))-edge(y)
def road_x(y):return float(section(approach,y,0))
# Densely sampled ribbon. Submerge its outer margin in the banks.
for i in range(1023):
    y=-406+i*.5
    z=waterline(y);x=axis_x(y);width=edge(y)+2.55
    if y>98:
        x-=1.1*(y-98)
        z-=(y-98)*.38
    k=len(verts)
    for j in range(25):
        u=(j/12-1)*width
        shoal=.5+.5*cos(.83*y+sin(.77*u)+.42*sin(.52*y))
        rise=.053*sin(u*1.9+y*.77+sin(u*.73))+.041*sin(3.7*y+.83*u)+R(-.043,.043)
        rise+=.26*shoal**6*(.56+.44*sin(u*1.08+y*.63))
        verts.append((x+u,y,z+rise-.31*max(0,abs(u)-width+1.5)))
    if i:join(k-25,k,25,False)
export('SM_GorgeRiver',True)
# Layered joints follow a slight rake. Broken ledges catch the snow.
def crag(x,y,z,w,h,lean):
    count=7
    start=R(-pi,pi)
    rings=[(-.24,1.13),(.22,1.),(.39,.93),(.425,1.04),(.66,.87),(.72,.69),(.94,.63),(1.,.43)]
    angles=[start+2*pi*(j+R(-.22,.22))/count for j in range(count)]
    dy=R(-.58,.58)*w
    for ix,(t,r) in enumerate(rings):
        k=len(verts)
        for a in angles:
            s=w*r*R(.78,1.19)
            verts.append((x+s*cos(a)+lean*t,y+.83*s*sin(a)+dy*t,z+h*(t+.045*sin(a+.7)+R(-.018,.018))))
        if ix:join(k-count,k,count)
    faces.append(tuple(range(k,k+count)))
# Shelves on both cliffs. Broken columns rise at the water's edge.
for i in range(3800):
    y=R(-326,-37)
    x=R(-159,117)
    z=sample(x,y)
    if z<waterline(y)+16 or offpath(x,y)<12 or thresh(x,y)<3:continue
    g=hypot(sample(x+.9,y)-sample(x-.9,y),sample(x,y+.9)-sample(x,y-.9))
    if g<1.8:continue
    w=R(.68,3.3)
    if x>-17 and y>-90:w*=.51
    if y<-128 and z>147 and i%4:continue
    if -115<y<-56 and x<-30 and z>165:continue
    crag(x,y,z-w*2.27,w,w*R(2.48,3.58),R(-.34,.34)*w)
for i in range(850):
    y=R(-105,-39);x=axis_x(y)+edge(y)+R(1.7,6.4);z=sample(x,y)
    if offpath(x,y)<4.6 or (-22<x<-11 and -82<y<-72):continue
    w=R(.34,1.65)
    rock(x,y,z-2.45*w,w,2.68*w,w*.17)
# Jointed rock flanks the last bend. Preserve a clear view up the road.
for i in range(165):
    y=R(-87,-40)
    x=float(np.interp(y,[-87,-76,-63,-51,-40],[5.1,6.8,10.4,14.7,18.4]))+R(-1.75,4.1)
    z=sample(x,y)
    w=R(1.18,3.58)
    crag(x+1.7,y,min(z,145.)-5.6,w,R(8,21)+max(0,z-145.)*.54,R(-.4,2.1))
for i in range(156):
    y=R(-76,-39)
    x=float(np.interp(y,[-76,-66,-51,-39],[-35,-34.7,-39,-47]))+R(-5,1)
    z=waterline(y)
    crag(x-1.6,y,z-4.7,R(1.5,3.75),R(8,28),R(-3.4,-.8))
# Broken, stepped talus replaces the straight lower edge of the crags.
saved_state=rng.getstate()
for i in range(840):
    y=R(-116,-43)
    if i%2:
        x=np.interp(y,[-116,-87,-76,-63,-51,-40],[24,5.5,6.3,10.3,14.7,18.4])+R(-2.8,1.5)
        w=R(.24,1.72)
        h=w*R(1.1,5.1)
        z=section(approach,y,2)+R(-.6,2.25)
        if y>-60 and x<12:continue
        lean=R(.12,2.16)
    else:
        x=np.interp(y,[-116,-91,-76,-66,-51,-39],[-37,-35,-34,-34,-39,-47])+R(-3.9,1.2)
        w=R(.46,2.18);h=w*R(1.4,4.6)
        z=waterline(y)+R(-.1,2.1)
        lean=R(-1.92,.12)
    rock(x,y,z-h*.36,w,h,lean)
for i in range(420):
    y=R(-41,46);side=(-1,1)[i%2]
    x=axis_x(y)+side*(edge(y)+R(-.6,4.8))
    w=R(.34,1.97)
    z=waterline(y)-.85*w
    if x>-29 or (y>16 and x>-48):continue
    crag(x,y,z,w,w*R(1.15,4.2),side*.26*w)
# The last trees sit on rocky benches behind the flanking walls.
ledges=[(-20.2,-34.4,162.9,15.7),(-16.9,-33,164,10.6),(-23.7,-32.3,160,12.8),
        (17.45,-39,165.8,15.6),(20.6,-37,164.7,12.7),(-47,-41.3,162.9,13.4)]
for x,y,z,h in ledges:
    crag(x,y,z-26,3.6,26.2,0)
    for i in range(7):
        crag(x+R(-2.7,2.7),y+R(-1.8,1.8),z-24,R(1.1,2.),R(16,24),R(-.6,.6))
# Forked skyline seen between the piers. Outcrops taper down to the channel.
for x,y,w,summit in [(-62,-9,4.7,175),(-59.8,-7,3.6,171),(-64,-5,4,168),
                    (-41,-4,4.6,173),(-39,-8,4,176),(-43,0,3.2,169),
                    (-48,5,3.5,165),(-51,9,3.3,163),(-65,3,3,167)]:
    for i in range(11):
        u=x+R(-1.8,1.8);v=y+R(-2.8,2.8)
        top=summit+R(-5.4,.8)
        toe=min(sample(u,v),waterline(v)+4)-2.
        r=R(.52,1.02)*w
        if thresh(u,v)<r*.63:continue
        crag(u,v,toe,r,top-toe,(-1 if u<axis_x(v) else 1)*R(.6,2.3))
# Set the hut on a broken headland that drops to the stream.
for i in range(164):
    x=R(-17.9,-9.28);y=R(-98.1,-90.1)
    if offpath(x,y)<3.62:continue
    h=135.12-.52*max(0.,-x-13.7)-.64*max(0.,-y-95.1)
    w=R(.42,1.7)
    crag(x,y,125.,min(w,offpath(x,y)-2.96),h-125.+R(-1.26,.25),R(0.,.75))
for i in range(95):
    y=R(-149,-118);x=axis_x(y)+(-1 if i%2 else 1)*(edge(y)+R(-.6,3.6))
    if offpath(x,y)<3.6 or (-15.6<x<-11 and -142<y<-136):continue
    w=R(.5,1.96)
    rock(x,y,sample(x,y)-.96*w,w,w*R(1.2,1.84),.23*w)
rng.setstate(saved_state)
export('SM_RiverCliffs')
# Weathered glacial erratics, stream boulders and gravel along the trail.
for i in range(9250):
    y=R(-376,-33);side=1 if i%2==0 else -1
    x=axis_x(y)+side*(edge(y)+R(-2.55,6.3))
    z=sample(x,y)
    if offpath(x,y)<2.25:continue
    w=R(.12,.7)*(2.1 if i%17==0 else 1.)
    if z<waterline(y)-.42:
        if i%5:continue
        z=waterline(y)-.22
    shingle(x,y,z,w*.84)
for i in range(1260):
    y=R(-362,-30);r=R(-1,1)
    if abs(r)<.57 and i%7:continue
    x=axis_x(y)+r*edge(y)
    if offpath(x,y)<3:continue
    w=R(.16,.78)*(1.8 if i%13==0 else 1.)
    shingle(x,y,waterline(y)-R(.06,.46)*w,w)
for i in range(5300):
    y=R(-386,-57);x=road_x(y)+R(-13,17)
    if offpath(x,y)<(2.87 if y>-152 else 1.5) or thresh(x,y)<1.8:continue
    if -20<x<-12 and -84<y<-72:continue
    w=R(.04,.21) if offpath(x,y)<3.6 else R(.15,.92)
    if offpath(x,y)>6 and i%11==0:w*=2.3
    shingle(x,y,sample(x,y),w*(.43 if y<-170 else .68))
export('SM_GorgeStones')
# Stands on the benches, leaving the road, viaduct and gate silhouettes open.
for i in range(2150):
    if i<950:
        x,y=R(-137,86),R(-344,-105)
    elif i<1330:
        x,y=R(-99,-49),R(-346,-182)
    elif i<1750:
        x,y=R(-11,35),R(-338,-227)
    elif i<1940:
        x,y=R(-80,-32),R(-175,-49)
    else:
        x,y=R(8,46),R(-152,-39)
    z=sample(x,y)
    if offpath(x,y)<8.2 or thresh(x,y)<5 or z>waterline(y)+71:continue
    if x<road_x(y) and x>axis_x(y) and y>-245:continue
    if y>-94 and -46<x<21:continue
    if y<-270 and -49<x<1 and y<-311:continue
    if abs(sample(x+1,y)-sample(x-1,y))>2.4:continue
    if sin(x*.084+y*.04)+sin(.166*y-.027*x)<-.41 and i%8:continue
    if y<-280 and abs(x-road_x(y))<19:continue
    if y<-180 and z>waterline(y)+24:continue
    if z>152 and y<-107:continue
    if y<-292 and -65<x<-44 and i%3:continue
    pine(x,y,R(5.5,13.8)*(.61 if y<-180 else .92),i%19==0,1.5,boughs=(y>-153 and i%3==0))
for cx,cy,size in [(-57,-315,10),(-53,-322,8),(-4,-321,6),(1,-312,8),
                   (7,-126,12),(10,-118,16),(10,-99,11),(-40,-115,8),(-50,-96,10),
                   (13,-81,14),(-53,-78,17),(-49,-69,19),(-46,-64,16),
                   (-41,-105,15),(-42,-99,13),(-38,-95,12),(9,-103,16)]:
    pine(cx,cy,size,False,1.59,boughs=True)
for x,y,z,h in ledges:pine(x,y,h,False,1.42,z-.34,True)
for cx,cy,h in [(-38,-112,12.6),(-41,-108,15),(-36,-116,8),(-31,-128,6),
                (8,-124,14),(9,-119,11.4),(6,-111,9.1),(-51,-325,9),(-50,-320,8),(-4,-327,8.6)]:
    if thresh(cx,cy)>1.25:pine(cx,cy,h,False,1.69,boughs=True)
for i in range(290):
    y=R(-292,-157)
    x=axis_x(y)-R(11,38) if i%2 else road_x(y)+R(14,42)
    if sample(x,y)>waterline(y)+26:continue
    pine(x,y,R(4.9,11.4),False,1.38)
saved_state=rng.getstate()
for i in range(29):
    y=R(-125,-97)
    x=R(-43,-35)
    if sample(x,y)<waterline(y)+15 and thresh(x,y)>1.8:
        pine(x,y,R(5,13),False,1.5)
rng.setstate(saved_state)
export('SM_GorgeFir')
# Low roadside tufts. Keep the wheel tracks and riverbed exposed.
for i in range(25600):
    if i<8500:y=R(-356,-321)
    elif i<14300:y=R(-143,-109)
    elif i<18600:y=R(-91,-63)
    else:y=R(-369,-82)
    x=road_x(y)+R(-9,11)
    if offpath(x,y)<(2.39 if y>-152 else 1.23) or thresh(x,y)<.6:continue
    if sin(x*2+y*.74+sin(y))+.57*cos(x*3.1-y*.43)<-.6:continue
    z=sample(x,y);h=R(.084,.36)*(.81 if y>-180 else 1.42)
    for j in range(5):
        a=R(0,2*pi);u=x+R(-.17,.17);v=y+R(-.17,.17)
        k=len(verts)
        verts.extend([(u-.018*cos(a),v-.018*sin(a),z-.09),
                      (u+.018*cos(a),v+.018*sin(a),z-.09),
                      (u+.16*cos(a)+.034,v+.17*sin(a),z+h*R(.61,1.3))])
        faces.append((k,k+1,k+2))
export('SM_RiverHeather')
previous=None
for y in np.arange(-357.,-284.,2.55):
    x=road_x(y)+3.62+.36*sin(y*.4)+1.38*max(0.,min(1.,(-y-337)/14.))
    z=sample(x,y)
    rod((x,y,z-.24),(x+R(-.24,.24),y,z+R(.9,1.26)),.078,.065,6)
    if previous and R(0.,1.)>.05:
        a,b,c=previous
        for dz in [.42,.82]:rod((a,b,c+dz),(x,y,z+dz),.049,.038)
    previous=x,y,z
for y,side in [(-139,-1),(-331,-1)]:
    x=road_x(y)+side*(4.9 if y==-139 else 4.2)
    z=sample(x,y)
    rod((x,y,z-.2),(x,y,z+1.92),.089,.074,7)
    for j in range(2):
        a=(-1)**j
        rod((x-a*.26,y,z+1.21+.38*j),(x+a*1.05,y,z+1.37+.38*j),.142,.113,4)
export('SM_ValleyTimber')
