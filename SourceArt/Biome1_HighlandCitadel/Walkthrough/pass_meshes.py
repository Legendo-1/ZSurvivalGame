"""Walkable road, tower greybox, retaining walls and dressed cliff faces."""
def route():
    r=json.loads((out/'site.json').read_text())['road']
    return [np.array([p for p in r if 277<=p[1]<=450 and p[0]<=57],float),
            np.array([p for p in r if 450<=p[1]<=581 and p[0]>=107],float)]
west,east=route()
frame()
def pier(x,y,z,w=.4,h=1.12):
    box(x,y,z-2.6,w,w,2.6+h,stone)
    box(x,y,z+h-.09,w+.084,w+.084,.16,edge)
    box(x,y,z+h+.07,w+.042,w+.042,.048,snow)
def slab(a,b,c,d,depth,material):
    ring=[tuple(t) for t in (a,b,c,d)]
    shape([(x,y,z-depth) for x,y,z in ring]+ring,
         [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],material)
def cross_sections(line):
    tangent=np.diff(line[:,:2],axis=0)
    n=tangent[:,[1,0]]*[1.,-1.]
    n/=np.linalg.norm(n,axis=1)[:,None]
    normals=[n[0]]
    for a,b in zip(n,n[1:]):
        m=(a+b)/(1.+np.dot(a,b))
        normals.append(m)
    return np.array(normals+[n[-1]])
def road_surface(line,up):
    frame()
    normals=cross_sections(line)
    if not up:normals[0]=[1.,0.]
    for i,(a,b) in enumerate(zip(line,line[1:])):
        length=math.dist(a[:2],b[:2])
        dh=b[2]-a[2]
        steps=(up and dh/length>.146) or (not up and i>0 and dh/length>.4)
        n=math.ceil(dh/.166) if steps else max(2,math.ceil(length/1.25))
        def point(t,s,z=None):
            x,y,h=a+(b-a)*t
            u,v=normals[i]*(1-t)+normals[i+1]*t
            return np.array([x+s*u,y+s*v,(h if z is None else z)+.034])
        def width(t):
            if up:return 2.21
            return float(np.interp(a[1]+t*(b[1]-a[1]),[277,302,320,353,374,391,402,415,432,442],[3.,2.08,1.98,1.91,1.93,2.21,2.51,2.18,2.88,2.8]))
        for j in range(n):
            t=j/n;u=(j+1)/n
            top=a[2]+u*dh if steps else None
            l=width(t);r=width(u)
            slab(point(t,-l,top),point(t,l,top),point(u,r,top),point(u,-r,top),.85,19 if steps else 18)
            for side in (-1,1):
                p,q=(point(t,side*l,top),point(u,side*r,top))
                # Seat the paving in the wall without two surfaces sharing a plane.
                lower=np.array([0.,0.,.034])
                slab(p-lower,q-lower,point(u,side*(r-.28),top)-lower,point(t,side*(l-.28),top)-lower,2.74,stone)
                if up or side>0:
                    slab(p+[0,0,.07],q+[0,0,.07],point(u,side*(r-.17),top)+[0,0,.07],point(t,side*(l-.17),top)+[0,0,.07],.16,edge)
            if steps:
                slab(point(t,-l,top)+[0,0,.007],point(t,l,top)+[0,0,.007],point(t+.11/n,l,top)+[0,0,.007],point(t+.11/n,-l,top)+[0,0,.007],.085,edge)
        for side in ((-1,1) if up else (1,)):
            if not up and a[1]>=436:continue
            if up and side==1 and i<6:continue
            if up and side==-1 and i==1:continue
            if up and i==0:continue
            count=max(1,round(length/(2.95 if up else 3.52)))
            for j in range(count):
                t=j/count;u=(j+1)/count
                x,y,z=point(t,side*(width(t)-.08))
                p,q,h=point(u,side*(width(u)-.08))
                if up:
                    tube(x,y,z-.11,.082,.059,1.13,iron,7)
                    tube(x,y,z+.89,.098,.112,.097,edge,7)
                    tube(x,y,z+1.,.085,.014,.15,iron,7)
                else:
                    pier(x,y,z,.415,1.19)
                frame((x+p)/2,(y+q)/2,(z+h)*.5,math.degrees(math.atan2(y-q,p-x)))
                r=hypot(p-x,q-y)*.5
                if up:
                    def chain(f):return (r*(f*2-1),.951+(h-z)*(f-.5)-.28*4*f*(1.-f))
                    for k in range(9):
                        beam(*chain(k/9),*chain((k+1)/9),0,.044,.049,iron)
                    if side<0:
                        prism([(-r,-8),(r,-8),(r,(h-z)*.5),(-r,(z-h)*.5)],0,.41,stone)
                else:
                    for level in (.18,.94,1.047):beam(-r,(z-h)*.5+level,r,(h-z)*.5+level,0,.045,.047,iron)
                    bars=max(4,round(2*r/.205))
                    for k in range(1,bars):
                        f=k/bars;dx=r*(2*f-1);base=(h-z)*(f-.5)
                        box(dx,0,base+.13,.026,.035,1.012,iron)
                        tube(dx,0,base+1.15,.048,.006,.121,iron,5)
                    beam(-r,(z-h)*.5-.09,r,(h-z)*.5-.09,0,.26,.45,edge)
                    if a[1]<399 or a[1]>=411:
                        prism([(-r,-6.9),(r,-6.9),(r,(h-z)*.5-.13),(-r,(z-h)*.5-.13)],0,.54,stone)
                frame()
    if up:
        # West parapet of the fan-shaped stone landing at the end of the arch.
        a=(107.26,455.23,274.084);b=(110.46,457.53,274.138)
        slab(np.array(a),np.array([109.72,452.29,274.023]),np.array([111.86,456.71,274.028]),np.array(b),2.7,18)
        for x,y,z in (a,b):pier(x,y,z,.4,1.26)
        x,y,z=a;u,v,w=b
        frame(x,y,z,math.degrees(math.atan2(y-v,u-x)))
        L=hypot(u-x,v-y)
        beam(0,.056,L,.108,0,.17,.24,edge)
        for h in (.25,1.02,1.13):beam(0,h,L,h+.05,0,.032,.053,iron)
        for j in range(1,17):
            step=L/17
            box(step*j,0,.12,.024,.041,1.,iron)
            if j%2==0:tube(step*j,0,1.1,.049,.005,.192,iron,6)
            if j<16:
                beam(j*step,.82,(j+.5)*step,1.019,0,.024,.031,iron)
                beam((j+.5)*step,1.019,(j+1.)*step,.82,0,.024,.031,iron)
        frame()
    mesh('AscentWalk' if up else 'GorgeWalk')
road_surface(west,False)
road_surface(east,True)

# Tower origin is the centre of the crossing, at road level.
def tower():
    frame()
    box(0,0,-1.6,13.12,13.12,1.625,18)
    for x in (-4.69,4.69):
        for y in (-4.69,4.69):
            box(x,y,-2.37,3.46,3.46,10.4,stone)
    for yaw in [0,-90,90,180]:
        frame(0,0,0,yaw)
        if yaw in (0,-90):
            arch(0,-4.67,4.91,3.02,2.76,.53,3.28,edge,23,8.41)
            arch(0,-6.38,4.91,3.02,2.76,.38,.36,slate,21)
            for s in (-1,1):box(3.2*s,-6.33,-.29,.38,.42,5.32,edge)
        else:box(0,-5.55,-1,6.1,1.78,9.73,stone)
        for s in (-1,1):
            box(5.62*s,-6.16,-1.7,1.53,1.2,25.52,stone)
            for z in (1.3,8.,15.03,21.85):
                box(5.62*s,-6.24,z,1.71,1.44,.29,edge)
        for x in (-3.33,0,3.33):
            for z in (10.51,17.32):
                box(x,-6.11,z,.58,.19,2.38,dark)
                box(x,-6.22,z-.16,.99,.41,.23,edge)
                arch(x,-6.28,z+2.35,.32,.56,.15,.25,edge,8)
        for j in range(11):
            box((j-5)*1.1,-6.26,21.59,.57,1.14,1.12,stone)
        for x in (-6.16,-3.08,0,3.08,6.16):
            box(x,-6.11,23.5,1.71,1.67,2.89 if abs(x)>5 else 2.16,stone)
            h=26.26 if abs(x)>5 else 25.58
            box(x,-6.11,h,1.88,1.82,.4,edge)
            box(x,-6.11,h+.4,1.84,1.76,.118,snow)
    frame()
    box(0,0,8.,12.15,12.15,15.43,stone)
    for z in (8.1,14.9,22.61,23.38):
        size=12.93 if z<20 else 13.78
        box(0,0,z,size,size,.56,edge)
    # Slender corbels support the head of the lookout.
    for ang in (0,90,180,270):
        frame(0,0,0,ang)
        for i in range(-6,7):
            prism([(i-.21,21.03),(i+.21,21.03),(i+.33,22.73),(i-.33,22.73)],-6.65,.69,stone)
            box(i,-6.7,22.27,.68,.74,.15,edge)
        if ang==90:
            # Blind arch on the west facade. The working exits face south and east.
            arch(0,-6.16,4.27,2.,1.93,.34,.42,edge,19)
            box(0,-6.094,.15,3.98,.24,4.18,dark)
            for side in (-1,1):box(side*2.15,-6.23,0,.33,.4,4.41,edge)
    frame()
    # The base is continuous with the bridge. Taper the wall above it.
    for i,(x,y,z) in enumerate(V):
        factor=1.-.114*min(1.,max(0.,z/8.))
        V[i]=(x*factor,y*factor,z)
    mesh('WatchHouse')
tower()
# Stepped crags are separate scenery so the wall edges can overhang the terrain.
def sides():
    frame()
    R=random.Random(8381).uniform
    # No crag can cross the paved section, including the inside of each hairpin.
    def near(x,y,line):
        d=line[1:,:2]-line[:-1,:2]
        q=np.array([x,y])-line[:-1,:2]
        t=np.clip((q*d).sum(1)/(d*d).sum(1),0,1)
        return np.min(np.linalg.norm(q-t[:,None]*d,axis=1))
    def ridge(x,y,w,d,base,cap,lean=0.):
        z=(cap+base)*.5
        level=(cap-base)*.5
        # A hundred metre rock face should have a broken rim, without
        # turning each small top facet into a multi-storey spike.
        first=len(V)
        rock(x,y,z,w,d,level)
        if level>7:
            for j in range(first,len(V)):
                a,b,c=V[j]
                f=(-1.06,-.25,.41,.88,1.)[(j-first)//9]
                V[j]=(a,b,z+f*level+(c-z-f*level)*min(1.,10.5/level))
    for i in range(240):
        y=R(279,390)
        x=np.interp(y,west[:,1],west[:,0]);z=np.interp(y,west[:,1],west[:,2])
        k=R(5.23,13.35)
        p=x-k
        dist=near(p,y,west)
        if dist<4.:continue
        top=z+min((dist-2)*2.48,R(4.,22.8))+3.*sin(y*.31)
        if y>381:top=min(top,272)
        ridge(p,y,min(.55*(dist-2),3.2),min(.63*(dist-2),4.26),z-8,top)
    # Close framing rocks at each of the two bends.
    for x,y,w,d,h in [(7.23,331.42,1.78,2.54,10.32),(5.84,334.09,1.62,1.89,12.37),
          (6.11,338.89,1.84,1.85,12.1),(5.49,342.62,1.87,1.45,8.1),
          (5.35,370.,1.84,2.29,14.4),(4.86,373.1,2.11,2.07,12.5),(6.26,376.8,1.84,1.85,11.68),
          (7.35,379.42,1.85,2.17,8.2),(8.29,382.21,1.97,1.72,6.81)]:
        if near(x,y,west)<max(w,d)+1.64:continue
        z=np.interp(y,west[:,1],west[:,2])
        ridge(x,y,w,d,z-4.,z+h)
    for i in range(134):
        y=R(277,399)
        x=np.interp(y,west[:,1],west[:,0]);z=np.interp(y,west[:,1],west[:,2])
        d=R(3.84,5.31)
        # Spread the ribs at the foot, leaving the paved rock shelf clear.
        top=z-R(7.4,12.17)
        ridge(x+d,y,R(1.,2.52),R(1.2,3.2),123.,top)
        rock(x+d*.68,y,z-R(8.8,11.),R(1.,1.83),R(.7,1.5),R(3.,4.31))
    # Broken sandstone flanks the upper pour and holds the lookout.
    for _ in range(97):
        x=R(-13.,31);y=R(418,437)
        if 3.2<x<23 and y<425:continue
        z=R(286.,299.)+.6*abs(x-14)
        ridge(x,y,R(2.,4.2),R(1.3,3.72),262.,z)
    for _ in range(83):
        x=R(31,61)
        y=np.interp(x,[29,38,48,61],[403,407,413,426])+R(-1.,3.)
        cap=np.interp(x,[29,38,48,61],[265.,266.,268.,271.])
        # Recess the eastern edge of the lookout. Keep the exposed
        # faces below and west of the approach to the bridge.
        y=max(y,369.9+(x-9.23)*1.473+1.31*sin(x))
        ridge(x,y,R(1.8,4.7),R(2.,3.7),126.,cap-R(5.,12.))
    for _ in range(164):
        y=R(358,437)
        x=np.interp(y,[358,379,394,413,437],[72,72,74,88,102])+R(-4.71,5.53)
        top=249+(.26*(y-395))+R(-6.,9.5)+3.*sin(y*.26)
        if y>420:top=min(top,259.)
        ridge(x,y,R(2.22,5.7),R(2.8,7.2),109.,top)
        rock(x+.61,y,top-1,R(2.,5.),R(2.72,5.37),R(1.31,6.3))
    for _ in range(110):
        y=R(397,439);x=R(92.,129.)
        if x<105 and y>414:continue
        h=ground(x,y)
        if h>242:
            rock(x,y,h-4.,R(1.86,5.46),R(1.96,4.9),R(5.,13.))
    # A distant spine frames the chapel from the ascent.
    for _ in range(58):
        x=R(222,253);y=R(794,827)
        roof=570.-np.hypot((x-240)*2.77,(y-811)*3.21)+R(-11.,27.)
        rock(x,y,(roof+292)*.5,R(5.4,14.23),R(6.8,18.27),(roof-292)*.5)
    # Cliff to the left of the ascending road. Keep its face below the ledge.
    for _ in range(170):
        y=R(468.,567.)
        x=np.interp(y,[468,485,505,519,533,546,553,566],[104,107,115,122,127,141,156,174])+R(-5.,3.)
        top=np.interp(y,[468,485,505,519,533,546,553,566],[276,281,288,297,302,312,315,322])-R(6.,14.)
        ridge(x,y,R(1.46,4.52),R(2.1,4.96),136.,top)
    for _ in range(161):
        y=R(455,551); x=np.interp(y,[455,474,502,519,537,551],[132,139,157,172,194,223])+R(0,23.)
        if near(x,y,east)<10.9:continue
        rock(x,y,ground(x,y)-6.,R(2.,5.4),R(2.5,6.8),R(5.,13.))
    for _ in range(516):
        line=east if R(0,1)<.61 else west
        a,b=line[int(R(1,len(line)-1)):][:2]
        f=R(0,1)
        x,y,z=a+(b-a)*f
        # Talus and cobbles between the path and the foot of the crag.
        dx,dy=(b-a)[:2];d=hypot(dx,dy)
        s=R(2.38,5.5)*(1 if (line is east and R(0,1)<.62) else -1)
        x+=dy/d*s;y-=dx/d*s
        gap=near(x,y,line)
        if gap<2.45 or (line is west and y>435):continue
        h=ground(x,y)
        if abs(h-z)>5.:continue
        w=min(gap-2.23,R(.18,1.1))
        rock(x,y,h-.09,w,.72*w,w*R(.44,1.31))
    for x,y in [(3.5,346),(3.52,348),(4.2,341),(2.6,354),(1.2,379),(-2.,390),(-1.,381)]:
        if near(x,y,west)<4.2:continue
        fir(x,y,R(8.2,12.71),R(1.57,2.65))
    for _ in range(126):
        y=R(401,467);x=R(-24,40)
        if x>5 and y<434:continue
        if ground(x,y)>269:fir(x,y,R(5.4,12.45),R(1.41,2.46))
    for _ in range(92):
        x=R(96.,133.);y=R(374,439)
        if ground(x,y)>239 and x>106-.29*(425-y):
            fir(x,y,R(7.7,15.1),R(1.85,3.3))
    # Fill fractured terrain edges with ledges below the road surface.
    for line in (west,east):
        for a,b in zip(line,line[1:]):
            if line is west and (a[1]<305 or a[1]>416):continue
            dx,dy=(b-a)[:2];d=hypot(dx,dy)
            for t in np.linspace(0,1,math.ceil(d/1.04),endpoint=False):
                for sign in [-1,1]:
                    x,y,z=a+(b-a)*t
                    if line is west and y>394 and y<408 and sign==1:continue
                    gap=R(3.5,4.39)
                    x+=sign*dy/d*gap;y-=sign*dx/d*gap
                    dist=near(x,y,line)
                    if dist<2.83:continue
                    inside=line is west and sign<0
                    w=min((dist-1.68)*.84,2.94)
                    if not inside and line is east and sign>0 and y<514:continue
                    if inside:
                        high=R(2.1,6.7) if y<385 else R(.6,2.)
                        rock(x,y,z-1.,w,w,high)
                    else:
                        ceiling=z-(R(4.45,6.73) if line is west else R(.89,1.68))
                        h=R(2.,5.1)
                        rock(x,y,ceiling-h,w,1.18*w,h)
                        rock(x+sign*dy/d*1.13,y-sign*dx/d*1.13,z-8.7,R(1.89,3.4),R(1.79,3.17),R(4.68,6.65))
                        if dist>3.27 and R(0,1)<.48:
                            rock(x,y,ceiling,w*.71,w*.87,R(.31,1.09))
    # Broad broken shelves behind the cathedral trail, falling into the cleft.
    for j in range(135):
        x=R(-37,93); y=R(552,603)
        top=300+.46*(74.-x)+13.*sin(x*.078)+9.*sin(y*.24)+R(-8.,11.)
        top-=max(0,x-71.)*2.4
        if x>64 and y<570:top=min(top,248.)
        ridge(x,y,R(3.,10.3),R(4.,12.),152.,top)
    # A sloping crest behind the falls gives the tower a mountain backdrop.
    for j in range(91):
        x=R(22,60);y=R(482,504)
        cap=334.-1.59*(x-22)+sin(x*.57)*4.1+R(-5,7.)
        ridge(x,y,R(2.,4.8),R(2.53,6.41),209.,cap)
    for x,y,h,w in [(3.56,344,14.,3.),(4.7,344.6,16.,3.),(4.55,350.,12.,3.),(2.75,379.,13.,3.),
                     (3.8,382.2,11.,2.7),(1.,385.,12.,3.2),(24.6,427,13.,3.),(28.,430.,15.,3.25),
                     (31.,433.,11.,3.),(87.,393.,18.,3.7),(91.,397,20.,4.2),(93.,394,14.,3.8),
                     (92.,409.,21.,4.),(94.,417.,19.,3.9),(95.,421.,17.,4.2),(117.,430.,16.,3.7),
                     (110.,430.,18.,3.4),(120.,427.,21.,4.3),(116.,421.,20.,4.),(121.,415.,18.,4.4)]:
        if x<10 and near(x,y,west)<4.67:continue
        shelf=ground(x,y)
        if x>70 and shelf<245:continue
        if x>70:
            shelf=max(shelf+2.,267.+.32*(y-388))
            ridge(x,y,3.32,3.57,204.,shelf)
        else:shelf+=3.
        conifer(x,y,h,w,base=shelf-.88)
    detail=Path(__file__).with_name('pass_details.py')
    exec(compile(detail.read_text(),str(detail),'exec'),dict(globals(),ridge=ridge,near=near,R=R))
    mesh('PassRock')
def legacy_sides():
    """Keep the crags of views 13 to 15 exactly as they were before walkthrough 16 to 18.
    Lay them out against the old end of the route and the pre-citadel terrain, then drop
    only the pieces that stood where the citadel reshaped the ground or route."""
    global east,ground,rock,mesh
    walk,ground_new,rock_new,mesh_new=east,ground,rock,mesh
    data=np.load(out/'CitadelBase.npz')
    (r0,r1),(c0,c1)=data['rows'],data['cols'];old=data['heights']
    def ground_old(x,y):
        r=round(1008-1.008*y);c=round(1008+1.008*x)
        if r0<=r<r1 and c0<=c<c1:return old[r-r0,c-c0]*(1100./65536)
        return ground_new(x,y)
    pieces=[]
    def rock_logged(x,y,z,w,d,h):
        v0,f0=len(V),len(F)
        rock_new(x,y,z,w,d,h)
        pieces.append((x,y,v0,len(V),f0,len(F)))
    def near_walk(x,y):
        a=walk[:-1,:2];d=walk[1:,:2]-a;q=np.array([x,y])-a
        t=np.clip((q*d).sum(1)/(d*d).sum(1),0,1)
        return np.min(np.linalg.norm(q-t[:,None]*d,axis=1))
    def mesh_filtered(name):
        dropF=np.zeros(len(F),bool);dropV=np.zeros(len(V),bool)
        for x,y,v0,v1,f0,f1 in pieces:
            if abs(ground_old(x,y)-ground_new(x,y))>.25 or (y>556. and near_walk(x,y)<3.):
                dropV[v0:v1]=True;dropF[f0:f1]=True
        remap=np.cumsum(~dropV)-1
        F[:]=[tuple(int(remap[i]) for i in f) for f,gone in zip(F,dropF) if not gone]
        K[:]=[k for k,gone in zip(K,dropF) if not gone]
        V[:]=[v for v,gone in zip(V,dropV) if not gone]
        print('PassRock pieces dropped for the citadel',int(sum(1 for p in pieces if dropV[p[2]:p[3]].any())),flush=True)
        mesh_new(name)
    east=np.array([p for p in walk if p[1]<565]+[(230,568,335),(230,581,335)],float)
    ground,rock,mesh=ground_old,rock_logged,mesh_filtered
    try:sides()
    finally:east,ground,rock,mesh=walk,ground_new,rock_new,mesh_new
legacy_sides()

# Behind the nearer skyline, leave enough depth at the middle of the pass
# for the existing cathedral and its spire to clear the cloud layer.
def mountain_clouds():
    frame()
    n=128
    def rise(a,b,x):
        v=min(1.,max(0.,(x-a)/(b-a)))
        return v*v*(3.-2.*v)
    for j in range(19):
        t=pi*(j/18-.5)*.997
        for i in range(n):
            a=-pi+2*pi*i/n
            r=190.+rise(-.073,.237,a)*rise(.95,.56,a)*185.
            V.append((110+r*sin(a)*cos(t),448+r*cos(a)*cos(t),277+2.15*r*sin(t)))
            if j:
                v=(j-1)*n+i;w=(j-1)*n+(i+1)%n
                F.append((v,w,w+n,v+n));K.append(0)
    for j in (0,18):
        F.append(tuple(j*n+i for i in range(n)));K.append(0)
    mesh('HighClouds')
mountain_clouds()

# Walkthrough 16 to 18: chasm bridge, citadel gate and the rock round them.
src=Path(__file__).with_name('citadel_meshes.py')
exec(compile(src.read_text(),str(src),'exec'),dict(globals()))
