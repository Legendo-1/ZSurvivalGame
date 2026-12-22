"""Details carried by the watchtower bridge, the chasm and the alpine shoulder."""
def crossing():
    frame()
    # The deck stays on its existing collision slab. The long east return now
    # lies on rock, so the arch only spans the water and the two cliff faces.
    for x in (65.5,105.3):
        box(x,450,118,5.3,9.4,155,stone)
        for z in [238,249,258,269.2,272.4]:
            box(x,450,z,5.95,10.24,1.27,edge)
        for s in (-1,1):
            box(x,450+4.6*s,214,2.56,1.58,59.8,stone)
    for s in (-1,1):
        y=450+s*2.71
        def arch_z(a):return 253.4+16.78*math.sqrt(max(0.,1.-((a-85.4)/19.04)**2))
        for j in range(32):
            a=85.4-19.*cos(pi*j/32)
            b=85.4-19.*cos(pi*(j+1)/32)
            lo=arch_z(a);hi=arch_z(b)
            beam(a,lo,b,hi,y,1.07,1.02,stone)
            beam(a,lo+.79,b,hi+.79,y,.38,1.13,edge)
            if j%2==0:
                box(a,y,lo,.35,.57,273.-lo,iron)
            beam(a,lo-.63,b,hi-.63,y,.29,.99,iron)
        box(84.5,y,272.88,43.,.58,1.08,stone)
        box(84.5,y,273.8,43.,.69,.18,edge)
        for j in range(14):
            x=63.21+j*3.11
            box(x,y,273.65,.33,.37,1.72,stone)
            box(x,y,275.18,.45,.52,.23,edge)
            box(x,y,275.4,.4,.43,.09,snow)
            for n in range(1,12):
                box(x+n*.26,y,273.96,.061,.08,1.25,iron)
            for z in [274.18,274.88,275.15]:
                box(x+1.55,y,z,3.14,.155,.085,iron)
    # The small crenellated opening faces along the road.
    frame(105.4,450,274,-90)
    for s in (-1,1):
        box(3.63*s,0,-2.4,2.84,4.48,12.4,stone)
        for z in (1.34,7.35,9.61):
            box(3.63*s,0,z,3.11,4.76,.44,edge)
        for k in (-.92,.92):
            for y in (-1.76,1.76):
                box(3.63*s+k,y,10.,.88,.94,1.13,stone)
        for y in (-2.28,2.28):
            box(3.63*s,y,5.04,.4,.2,1.61,dark)
    arch(0,0,4.61,2.25,2.36,.61,4.22,edge,19,8.47)
    box(0,0,8.46,5.11,4.32,.25,edge)
    frame()
    mesh('EastGate')

def chasm_rocks(ground,rock,fir):
    frame()
    rand=random.Random(74291)
    R=rand.uniform
    # Horizontal ledges break the full height of the east face. Keep the
    # cliffs clear of the deck, the summit switchbacks and the river mouth.
    for j in range(166):
        y=R(373,446)
        rim=np.interp(y,[350,383,405,429,442,451,465,489,517],[133,125,115,109,106,104,112,128,141])
        x=rim+R(-4.8,2.4)
        z=268.+.46*(y-450)+R(-9.,1.)
        root=R(96.,142.)
        if 427<y<465:z=min(261,z)
        # Vary the size of the upper and lower courses independently.
        for k in range(2):
            mid=root*.45+z*.55
            a,b=(root,mid+4.) if k==0 else (mid-7.,z)
            rock(x+R(-1.9,1.),y,(a+b)/2,R(3.65,7.1),R(3.7,8.),(b-a)*.49)
    for j in range(240):
        x=R(119.,185.);y=R(364.,430.)
        h=ground(x,y)
        if h<231:continue
        rock(x,y,h-7.9,R(3.,7.9),R(3.,6.5),R(6.,17.))
    for j in range(112):
        y=R(421,548);x=R(237.,281.)
        rock(x,y,ground(x,y)-7.,R(3.,6.7),R(3.,8.1),R(8.,21.))
    for j in range(63):
        y=R(419,436);x=R(110,145)
        if 238<ground(x,y)<307:fir(x,y,R(4.,9.4),R(1.1,2.1))
    # Broken strata on the near side of the chasm. Retain exposed rock
    # between the last village roofs and the pine bench.
    for j in range(116):
        y=R(227.,282.)
        x=np.interp(y,[218,234,248,258,271,298],[38,34,30.9,34,40,56])+R(-.7,1.9)
        top=np.interp(y,[219,238,250,266,290],[177,192,200.6,197,191])+R(-4.45,.2)
        rock(x,y,top-21.,R(1.65,3.83),R(1.5,3.51),R(15.,20.9))
        rock(x-1.5,y,146,R(1.4,4.35),R(1.5,5.03),R(22.9,30.3))
    for j in range(87):
        y=R(238,261)
        x=R(32.1,46.4)
        z=ground(x,y)
        if z<187:continue
        rock(x,y,z-1.31,R(.4,1.52),R(.54,1.63),R(.85,1.87))
    # Tiered branches on the near evergreens give the treeline an open edge.
    for x,y,h,w in [(39.4,250.5,12.9,4.18),(43.3,252,15.7,4.62),(41,255,8.8,3.2),
               (46.8,249,16.6,4.43),(41.1,244,9,2.82),(37.1,257.8,6.5,2.17),
               (43.2,260,10.5,3.45),(37.86,247.25,8.6,2.43),(40,266,7.7,2.92)]:
        conifer(x,y,h,w,randfn=R)
    conifer(35.65,251.3,8.54,2.4,True,randfn=R)
    # Windswept pine above the lip, leaning out over the water.
    x,y=34.3,249.3
    z=ground(x,y)
    for s in (-1,1):
        frame(x,y,z,-16)
        if s<0:
            beam(.3,-.61,-.39,1.66,0,.31,.29,oak)
            beam(-.39,1.66,-1.6,2.62,0,.24,.25,oak)
            beam(-1.6,2.62,-1.8,3.43,0,.14,.16,oak)
        beam(-.51,1.88,-.57+s*1.47,2.22,0,.13,.14,oak)
        frame()
    for j in range(51):
        a=R(-3.15,.97)
        b=R(-1.54,.9);c=2.15+max(0,1.-abs(a+1.92)*.47)*1.34+R(-.26,.36)
        tube(x+a,y+b,z+c,.34,.74,.41,16,6)
        tube(x+a,y+b,z+c+.36,.74,.156,.35,16,6)
    mesh('ChasmWall')

def conifer(x,y,h,w,dead=False,base=None,randfn=None):
    z=ground(x,y) if base is None else base
    R=randfn or conifer_rng.uniform
    start=len(V)
    tube(x,y,z-1.63,.031*h,.063,h+1.63,oak,9)
    for j in range(9 if dead else 14):
        t=.22+j*(.08 if dead else .054)
        r=w*(1.-t)**.8
        if dead:
            frame(x,y,z+h*t,j*137)
            beam(0,0,r,.27*r,0,.095,.082,oak)
            beam(r*.57,r*.16,r*.79,r*.57,0,.061,.05,oak)
            frame()
            continue
        for k in range(7):
            a=2*pi*k/7+1.2*j+R(-.16,.16)
            l=R(.59,1.36)*r
            u,v=cos(a),sin(a)
            def point(s,b,c):
                return (x+l*(s*u-b*v),y+l*(s*v+b*u),z+t*h+c*l)
            shape([point(.05,0,.16),point(.7,-.235,-.14),point(1.,0,-.13),
                point(.7,.235,-.16),point(.44,0,.11),point(.38,0,-.28)],
                [(0,1,4),(4,1,2),(4,2,3),(0,4,3),(0,5,1),(1,5,2),(2,5,3),(3,5,0)],16)
    for j in range(start,len(V)):
        u,v,a=V[j]; t=max(0,(a-z)/h)
        V[j]=(u-.042*h*t*t,v+.028*h*t,a)
conifer_rng=random.Random(1371)
crossing()
chasm_rocks(ground,rock,fir)
