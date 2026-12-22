"""Walkthrough 16 to 18 meshes, in metres. pass_meshes.py runs this inside the
village_meshes.py bundle (frame, pt, box, beam, tube, prism, shape, sconce, mesh,
slab, rock, fir, ground). Three replaceable greyboxes:
SM_V_CitadelBridge  deck, iron truss, railings, lamps and the gate stair (collision)
SM_V_CitadelGate    gatehouse, vaulted porch, terraces, loggia and courtyard (collision)
SM_V_CitadelRock    crags, chain posts and firs round the bridgehead and promontory
Lantern positions go to Saved/HighCitadel/citadel_lights.json for the editor."""
import json, math, random
import numpy as np
from math import sin, cos, pi, hypot, radians, degrees
geo={'__name__':'citadel_geo'}
src=Path(out).parents[1]/'SourceArt/Biome1_HighlandCitadel/Walkthrough/citadel_ground.py'
exec(compile(src.read_text(),str(src),'exec'),geo)
B0=geo['BRIDGE'][0];B1=geo['BRIDGE'][1];G=geo['GATE'][1]
THETA=degrees(math.atan2(B1[0]-B0[0],B1[1]-B0[1]))
SPAN=math.dist(B0[:2],B1[:2])
FLOOR=geo['GATE_FLOOR']
rust=21
Q=random.Random(16018).uniform
KIT=frame.__globals__
lights=[]

def here():return (KIT['X'],KIT['Y'],KIT['Z'],KIT['C'],KIT['S'])
def back(saved):
    x,y,z,c,s=saved
    frame(x,y,z,degrees(math.atan2(s,c)))
def sub(x,y,z,yaw):
    """Enter a frame placed in the current one; returns the frame to go back to."""
    saved=here()
    wx,wy,wz=pt(x,y,z)
    frame(wx,wy,wz,degrees(math.atan2(saved[4],saved[3]))+yaw)
    return saved
def ccw(profile):
    profile=list(profile)
    area=sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(profile,profile[1:]+profile[:1]))
    return profile if area>0 else profile[::-1]
def wall(profile,y,d,k=stone):prism(ccw(profile),y,d,k)
def light(label,x,y,z,intensity=40.,radius=5.):
    wx,wy,wz=pt(x,y,z)
    lights.append([label,round(wx,3),round(wy,3),round(wz,3),intensity,radius])
def plate(poly,top,depth,k=15):
    """Flat slab over a simple polygon in the current frame."""
    poly=ccw(poly);n=len(poly)
    shape([(x,y,top-depth) for x,y in poly]+[(x,y,top) for x,y in poly],
          [tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],k)
def strut(p,q,w,h,k):
    """Box of section w x h between two points of the current frame."""
    p=np.array(p,float);q=np.array(q,float)
    d=q-p;n=np.linalg.norm(d)
    if n<1e-3:return
    d/=n
    up=np.array([0.,0.,1.]) if abs(d[2])<.95 else np.array([1.,0.,0.])
    s=np.cross(d,up);s/=np.linalg.norm(s);t=np.cross(s,d)
    ring=((-1,-1),(1,-1),(1,1),(-1,1))
    c=[tuple(p+s*a*w/2+t*b*h/2) for a,b in ring]+[tuple(q+s*a*w/2+t*b*h/2) for a,b in ring]
    shape(c,[(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],k)
def pointed(x,y,z,s,rise,t,d,k=edge,n=8,fill=None):
    """Pointed arch ring in the x-z plane, springing at z with half span s."""
    c=(rise*rise-s*s)/(2*s);r=c+s
    top=math.acos(c/r)
    def p(side,phi,off):return (x+side*((r+off)*cos(phi)-c),z+(r+off)*sin(phi))
    for side in (-1,1):
        for i in range(n):
            a=top*i/n;b=top*(i+1)/n
            wall([p(side,a,0),p(side,a,t),p(side,b,t),p(side,b,0)],y,d,k)
            if fill is not None:
                u=p(side,a,t);v=p(side,b,t)
                if fill-max(u[1],v[1])>.05 and abs(u[0]-v[0])>.01:
                    wall([u,v,(v[0],fill),(u[0],fill)],y,d*.94,stone)
        if fill is not None:
            u=p(side,0,t)
            wall([(u[0],z),(u[0]+side*.3,z),(u[0]+side*.3,fill),(u[0],fill)],y,d*.94,stone)
def snowcap(x,y,z,w,d,h=.07):box(x,y,z,w+.04,d+.04,h,snow)
def sconce_on_wall(x,y,z,label,intensity=52.,radius=6.,dy=.4):
    box(x,y+dy*.55,z-.5,.08,abs(dy),.07,iron)
    sconce(x,y,z)
    light(label,x,y,z-.2,intensity,radius)
def lamp_post(x,y,z,label):
    tube(x,y,z-.05,.21,.17,.42,iron,8)
    tube(x,y,z+.37,.085,.062,3.15,iron,8)
    for h in (.42,1.1,2.4,3.42):tube(x,y,z+h,.115,.11,.07,iron,8)
    sconce(x,y,z+3.92)
    light(label,x,y,z+3.78,44.,5.2)
def balustrade(p,q,height=1.02,post=3.2,kerb=0.,stones=False,k=iron):
    """Iron railing from p to q, both at the foot of the railing in the current frame."""
    x,y,z=p;u,v,w=q
    saved=sub((x+u)/2,(y+v)/2,(z+w)/2,degrees(math.atan2(y-v,u-x)))
    r=hypot(u-x,v-y)/2;dz=(w-z)/2
    if kerb:
        wall([(-r,-dz-.6),(r,dz-.6),(r,dz+kerb),(-r,-dz+kerb)],0,.42)
        wall([(-r,-dz+kerb),(r,dz+kerb),(r,dz+kerb+.06),(-r,-dz+kerb+.06)],0,.46,snow)
    base=kerb+.02
    for level in (.12,height-.12,height):
        beam(-r,-dz+base+level,r,dz+base+level,0,.045,.05,k)
    n=max(2,round(2*r/.19))
    for j in range(1,n):
        f=j/n;xx=r*(2*f-1);zz=dz*(2*f-1)
        box(xx,0,zz+base,.026,.03,height,k)
        if j%2==0:tube(xx,0,zz+base+height,.035,.005,.12,k,4)
    m=max(1,round(2*r/post))
    for j in range(m+1):
        f=j/m;xx=r*(2*f-1);zz=dz*(2*f-1)
        if stones:
            box(xx,0,zz-.4,.42,.42,base+height+.55)
            box(xx,0,zz+base+height+.12,.5,.5,.1,edge)
            snowcap(xx,0,zz+base+height+.22,.5,.5)
        else:
            tube(xx,0,zz+base-.02,.06,.05,height+.06,k,6)
            tube(xx,0,zz+base+height+.03,.085,.01,.18,k,6)
    back(saved)
def chain_run(points,sag=.34,height=.74):
    for (x,y,z),(u,v,w) in zip(points,points[1:]):
        def at(t):return (x+(u-x)*t,y+(v-y)*t,z+(w-z)*t+height-sag*4*t*(1-t))
        for j in range(10):strut(at(j/10),at((j+1)/10),.045,.05,iron)
    for x,y,z in points:
        tube(x,y,z-.3,.11,.09,1.12,stone,7)
        tube(x,y,z+.82,.13,.12,.09,edge,7)
        tube(x,y,z+.91,.12,.02,.09,snow,7)

# ---------------------------------------------------------------- bridge
def bridge():
    # x along the deck from the bridge start, y to the left, z above the start.
    frame(B0[0],B0[1],B0[2],THETA-90)
    L=SPAN;rise=B1[2]-B0[2]
    def deck(x):return rise*min(max(x/L,0.),1.)
    half=2.8
    slab(np.array([0.,-half,deck(0)]),np.array([L,-half,deck(L)]),np.array([L,half,deck(L)]),np.array([0.,half,deck(0)]),.55,18)
    for s in (-1,1):
        y0=s*(half-.16)
        # Kerb, edge fascia and snow along the gutter.
        wall([(0,deck(0)-.02),(L,deck(L)-.02),(L,deck(L)+.27),(0,deck(0)+.27)],y0,.34,edge)
        wall([(0,deck(0)-.86),(L,deck(L)-.86),(L,deck(L)-.05),(0,deck(0)-.05)],s*(half+.1),.22)
        wall([(0,deck(0)-.03),(L,deck(L)-.03),(L,deck(L)+.035),(0,deck(0)+.035)],s*(half-.62),.58,20)
        wall([(0,deck(0)+.27),(L,deck(L)+.27),(L,deck(L)+.33),(0,deck(0)+.33)],y0,.36,snow)
        balustrade((0,y0,deck(0)+.28),(L,y0,deck(L)+.28),1.02,post=3.52)
        # Riveted lattice girder: straight top chord, shallow fish-belly bottom chord.
        yt=s*2.42;n=10
        def top(x):return deck(x)-.62
        def bot(x):return top(x)-(2.25+1.55*sin(pi*x/L))
        for j in range(n):
            a=L*j/n;b=L*(j+1)/n
            strut((a,yt,top(a)),(b,yt,top(b)),.32,.36,rust)
            strut((a,yt,bot(a)),(b,yt,bot(b)),.34,.42,rust)
            strut((a,yt,top(a)),(b,yt,bot(b)),.14,.2,rust)
            strut((a,yt,bot(a)),(b,yt,top(b)),.14,.2,rust)
            strut((a,yt,top(a)),(a,yt,bot(a)),.2,.24,rust)
            if s>0:
                strut((a,-2.42,top(a)-.05),(a,2.42,top(a)-.05),.18,.3,rust)
                strut((a,-2.42,bot(a)),(b,2.42,bot(b)),.1,.12,rust)
                strut((a,2.42,bot(a)),(b,-2.42,bot(b)),.1,.12,rust)
        strut((L,yt,top(L)),(L,yt,bot(L)),.2,.24,rust)
        for j in range(n+1):
            a=L*j/n
            box(a,yt+s*.19,bot(a)-.25,.5,.04,.5,iron)
    # Abutments carried down into the rock.
    for x0,x1,w,lo in ((-3.2,.35,7.4,-46.),(L-.4,L+6.2,9.4,-52.)):
        box((x0+x1)/2,0,lo,x1-x0,w,-lo-.62)
        box((x0+x1)/2,0,-.92,x1-x0+.3,w+.3,.34,edge)
        for z in (-8.,-17.,-27.):box((x0+x1)/2,0,z,x1-x0+.18,w+.18,.32,edge)
    # Lamps on the left railing only.
    for i,x in enumerate((.55,L*.5,L-.45)):
        lamp_post(x,half+.18,deck(x)+.27,'BridgeLamp_%d'%i)
    # Gate stair: eleven risers to the landing in front of the portal.
    z0=deck(L);n=11;run=4.81;zt=G[2]-B0[2]
    for j in range(n):
        a=L+run*j/n;b=L+run*(j+1)/n;h=z0+(zt-z0)*(j+1)/n
        w=3.55+.5*j/n
        box((a+b)/2,0,z0-1.,b-a+.012,2*w,h-z0+1.,14)
        box(a+.05,0,h-.08,.1,2*w,.085,edge)
        for s in (-1,1):box((a+b)/2,s*(w-.32),h,b-a,.5,.025,20)
    slab(np.array([L+run,-4.15,zt]),np.array([L+run+3.1,-4.15,zt]),np.array([L+run+3.1,4.15,zt]),np.array([L+run,4.15,zt]),1.2,18)
    for s in (-1,1):
        # Cheek walls follow the stair and step up at the landing.
        y0=s*4.3;e=L+run+3.1
        wall([(L-.3,z0-1.2),(e,zt-1.2),(e,zt+1.05),(L+run,zt+1.05),(L,z0+1.05),(L-.3,z0+1.05)],y0,.62)
        wall([(L-.3,z0+1.05),(L,z0+1.05),(L+run,zt+1.05),(e,zt+1.05),(e,zt+1.2),(L+run,zt+1.2),(L,z0+1.2),(L-.3,z0+1.2)],y0,.72,edge)
        wall([(L-.3,z0+1.2),(L,z0+1.2),(L+run,zt+1.2),(e,zt+1.2),(e,zt+1.27),(L+run,zt+1.27),(L,z0+1.27),(L-.3,z0+1.27)],y0,.7,snow)
        box(L-.15,y0,z0-1.,.9,.9,2.6)
        box(L-.15,y0,z0+1.6,1.,1.,.12,edge)
        snowcap(L-.15,y0,z0+1.72,1.,1.)
        lamp_post(L+run+.4,s*4.32,zt+1.2,'StairLamp_%d'%((s+1)//2))
    frame()
    mesh('CitadelBridge')

# ---------------------------------------------------------------- gate, porch, terraces
P0=(197.71,635.15,339.2)
PSI=12.
def vault(x0,x1,y0,y1,zs,zc,n=10,k=stone):
    xc=(x0+x1)/2;yc=(y0+y1)/2;hx=(x1-x0)/2;hy=(y1-y0)/2
    def pr(t):return (1-min(1.,abs(t))**1.75)**.6
    def zz(u,v):return zs+(zc-zs)*max(pr(u),pr(v))
    verts=[];faces=[]
    for i in range(n+1):
        for j in range(n+1):
            u=-1+2*i/n;v=-1+2*j/n
            verts.append((xc+u*hx,yc+v*hy,zz(u,v)))
    for i in range(n):
        for j in range(n):
            a=i*(n+1)+j
            faces.append((a,a+1,a+n+2,a+n+1))
    shape(verts,faces,k)
    box(xc,yc,zc,2*hx,2*hy,.3,k)
    m=16
    for sgn in (-1,1):
        for i in range(m):
            u=-1+2*i/m;w=-1+2*(i+1)/m
            strut((xc+u*hx,yc+sgn*u*hy,zz(u,u)-.14),(xc+w*hx,yc+sgn*w*hy,zz(w,w)-.14),.26,.3,edge)
    for side in (-1,1):
        for i in range(m):
            v=-1+2*i/m;w=-1+2*(i+1)/m
            strut((xc+side*hx,yc+v*hy,zz(1,v)-.12),(xc+side*hx,yc+w*hy,zz(1,w)-.12),.3,.34,edge)
            strut((xc+v*hx,yc+side*hy,zz(v,1)-.12),(xc+w*hx,yc+side*hy,zz(w,1)-.12),.3,.34,edge)
    box(xc,yc,zc-.42,.62,.62,.4,edge)
def shafts(x,y,z0,z1,w,d,k=stone):
    """Clustered pier: core block plus engaged shafts, base and capital."""
    box(x,y,z0-1.,w,d,z1-z0+1.,k)
    for a in (-1,1):
        for b in (-1,1):
            tube(x+a*(w/2),y+b*(d/2),z0,.19,.19,z1-z0,stone,8)
        tube(x+a*(w/2+.14),y,z0,.15,.15,z1-z0,stone,8)
    box(x,y,z0,w+.6,d+.6,.42,edge)
    box(x,y,z1-.38,w+.55,d+.55,.38,edge)
    box(x,y,z1-.02,w+.75,d+.75,.16,edge)
def gatehouse():
    # x across the portal, y into the citadel, z above the gate floor.
    frame(G[0],G[1],G[2],THETA)
    for s in (-1,1):
        box(s*3.35,1.35,-1.5,3.3,2.7,14.5)
        box(s*2.0,3.5 if s<0 else 3.1,-1.,.8,1.6 if s<0 else 4.8,10.)
        # Corner buttresses with pinnacles.
        box(s*5.35,.55,-1.5,1.1,1.5,16.)
        for z in (3.,7.5,12.):box(s*5.35,.4,z,1.25,1.65,.28,edge)
        tube(s*5.35,.55,14.5,.5,.03,5.2,slate,6)
        for z in (15.4,16.6,17.8):tube(s*5.35,.55,z,.08,.08,.08,edge,4)
        for z in (7.6,12.1):tube(s*5.35,-.27,z,.12,.02,.9,slate,4)
        sconce_on_wall(s*2.62,-.42,3.55,'GateLantern_%d'%((s+1)//2),60.,6.,dy=.4)
    pointed(0,1.35,3.15,1.6,2.25,.42,2.7,stone,10,13.)
    pointed(0,-.08,3.15,1.6,2.25,.32,.22,edge,10)
    pointed(0,-.2,3.15,2.05,2.75,.24,.16,edge,10)
    for s in (-1,1):box(s*1.85,-.12,0,.36,.3,3.15,edge)
    box(0,1.35,13.0,10.2,2.9,.5,edge)
    # Steep gable with a rose window over the portal.
    wall([(-5.0,13.5),(5.0,13.5),(0,19.4)],1.35,2.6)
    for s in (-1,1):
        beam(s*5.45,13.25,0,19.85,1.35,.38,3.1,slate)
        beam(s*5.6,13.1,0,19.95,-.05,.18,.16,edge)
    wall([(.95*cos(a*pi/9),15.6+.95*sin(a*pi/9)) for a in range(18)],-.02,.12,dark)
    wall([(1.12*cos(a*pi/9),15.6+1.12*sin(a*pi/9)) for a in range(18)],.03,.08,edge)
    tube(0,1.35,19.4,.3,.02,2.4,slate,6)
    # Floors: apron under the portal and the passage to the porch.
    slab(np.array([-4.3,-.1,0.]),np.array([4.3,-.1,0.]),np.array([4.3,2.7,0.]),np.array([-4.3,2.7,0.]),1.2,18)
    slab(np.array([-1.62,2.7,0.]),np.array([1.62,2.7,0.]),np.array([1.62,6.4,0.]),np.array([-1.62,6.4,0.]),1.2,18)
    box(0,3.45,4.55,4.,1.5,.6)
    light('GatePassage',0,3.4,3.3,70.,7.)
    frame()
def porch():
    # x across the hall (east), y towards the courtyard, z above the floor.
    frame(P0[0],P0[1],P0[2],PSI)
    W=7.75;D=4.75
    plate([(-W,-D),(W,-D),(W,D+.5),(-W,D+.5)],0.,1.,18)
    box(-W+.45,0,-1.,.9,2*D,10.3)
    # Back wall with the passage opening under a lintel at the vault springing.
    for x0,x1 in ((-W,-1.0),(2.8,W)):box((x0+x1)/2,-D+.45,-1.,x1-x0,.9,10.3)
    box(.9,-D+.45,3.6,3.8,.9,5.7)
    box(.9,-D-.02,3.35,4.3,.98,.3,edge)
    # East wall with a door to the lower terrace.
    box(W-.45,-3.85,-1.,.9,1.8,10.3)
    box(W-.45,2.0,-1.,.9,5.5,10.3)
    box(W-.45,-1.85,4.55,.9,2.2,5.75)
    saved=sub(W-.45,-1.85,0,-90)
    pointed(0,0,2.9,1.1,1.6,.3,.95,edge,6,4.55)
    back(saved)
    # North arcade towards the courtyard and the upper terrace.
    shafts(-5.75,D,0.,3.6,1.6,.95)
    box(-6.85,D,-1.,1.8,.95,10.3)
    shafts(.95,D,0.,3.6,2.0,1.05)
    shafts(7.0,D,0.,3.6,1.5,.95)
    pointed(-2.5,D,3.6,2.45,3.3,.52,.95,stone,10,9.3)
    pointed(4.1,D,3.6,2.15,3.3,.52,.95,stone,10,9.3)
    for x,s in ((-2.5,2.45),(4.1,2.15)):
        pointed(x,D-.52,3.6,s,3.3,.22,.12,edge,10)
        pointed(x,D+.52,3.6,s,3.3,.22,.12,edge,10)
    box(0,D,9.3,2*W,.95,.35,edge)
    for x,y in ((-W+.9,-D+.9),(W-.9,-D+.9),(-W+.9,D-.4),(.95,D-.4),(W-.9,D-.4)):
        shafts(x,y,0.,3.6,.7,.7)
    box(.95,-D+.95,3.25,1.,.5,.35,edge)
    vault(-W+.9,.95,-D+.9,D-.4,3.6,8.1)
    vault(.95,W-.9,-D+.9,D-.4,3.6,8.1)
    # Roof slab, parapet and snow.
    box(0,0,9.65,2*W+.5,2*D+.5,.45,slate)
    box(0,0,10.1,2*W+.4,2*D+.4,.05,snow)
    for s in (-1,1):
        box(0,s*(D+.1),10.1,2*W+.5,.5,.85)
        box(s*(W+.1),0,10.1,.5,2*D+.5,.85)
        box(0,s*(D+.1),10.95,2*W+.6,.6,.12,snow)
        box(s*(W+.1),0,10.95,.6,2*D+.6,.12,snow)
    # Lanterns on the south faces of the west and centre piers (view 18).
    sconce_on_wall(-5.75,D-.98,3.3,'PorchWest',52.,6.5,dy=.45)
    sconce_on_wall(.95,D-1.0,2.95,'PorchPier',52.,6.5,dy=.45)
    # Right staircase up through the east arch to the upper terrace.
    n=7;y0=1.15;y1=6.33;zt=1.8
    for j in range(n):
        a=y0+(y1-y0)*j/n;b=y0+(y1-y0)*(j+1)/n;h=zt*(j+1)/n
        box(4.1,(a+b)/2,-.6,4.2,b-a+.012,h+.6,14)
        box(4.1,a+.05,h-.07,4.2,.1,.075,edge)
        box(5.9,(a+b)/2,h,.4,b-a,.022,20)
    # Low cheek wall on the open west side of the stair.
    saved=sub(1.82,0,0,-90)
    wall([(y0-.25,-.6),(y1+.1,-.6),(y1+.1,zt+.6),(y0+.5,.9),(y0-.25,.9)],0,.36)
    wall([(y0-.25,.9),(y0+.5,.9),(y1+.1,zt+.6),(y1+.1,zt+.68),(y0+.5,.98),(y0-.25,.98)],0,.4,snow)
    back(saved)
    frame()

def terraces():
    frame()
    zt=341.0
    # Upper terrace on the east edge of the promontory, reached by the porch stair.
    upper=[(200.98,640.93),(205.09,640.05),(204.86,638.98),(213.65,638.4),(213.65,664.6),
           (205.3,664.6),(205.3,647.2),(201.64,644.03)]
    plate(upper,zt+.034,1.85,18)
    balustrade((213.65,638.6,zt),(213.65,659.6,zt),1.0,post=3.0,kerb=.32,stones=True)
    balustrade((205.0,638.95,zt),(213.45,638.42,zt),1.0,post=2.9,kerb=.32,stones=True)
    balustrade((200.98,640.93,zt),(201.64,644.03,zt),.95,post=4.,kerb=.32,stones=True)
    balustrade((201.64,644.03,zt),(205.25,647.0,zt),.95,post=2.4,kerb=.32,stones=True)
    lamp_post(212.95,645.,zt+.03,'TerraceLamp')
    # Open arcade between the terrace and the courtyard.
    saved=sub(205.3,655.,zt,-90)
    for i in range(5):
        x=-7.6+3.8*i
        shafts(x,0,0.,3.3,.55,.55)
        tube(x,0,6.82,.3,.02,2.1,slate,6)
    for i in range(4):
        x=-5.7+3.8*i
        pointed(x,0,3.3,1.62,2.35,.34,.6,stone,8,6.4)
        box(x,0,-.5,3.25,.42,1.45)
        snowcap(x,0,.95,3.25,.42)
    box(0,0,6.4,16.,.7,.42,edge)
    snowcap(0,0,6.82,16.,.7)
    back(saved)
    # Lower terrace east of the gatehouse, over the masonry front (view 17).
    lower=[(196.2,621.39),(199.0,614.6),(214.6,614.6),(215.3,638.3),(206.3,638.3),
           (204.3,628.9),(200.2,629.7),(200.3,625.4),(198.4,623.6)]
    plate(lower,FLOOR+.034,1.6,18)
    balustrade((199.3,614.9,FLOOR),(214.3,614.9,FLOOR),1.0,post=3.0,kerb=.3,stones=True)
    balustrade((214.95,615.2,FLOOR),(215.1,637.9,FLOOR),1.0,post=3.2,kerb=.3,stones=True)
    lamp_post(213.6,616.0,FLOOR+.03,'LoggiaLamp')
    # Two-row loggia under a flat roof.
    for row in (618.8,622.6):
        for i in range(4):
            shafts(200.8+4.2*i,row,FLOOR,FLOOR+4.3,.8,.8)
        saved=sub(207.1,row,FLOOR,0)
        for i in range(3):
            x=-4.2+4.2*i
            pointed(x,0,4.3,1.7,2.6,.4,.85,stone,9,8.4)
            if row<620:pointed(x,-.47,4.3,1.7,2.6,.18,.1,edge,9)
        back(saved)
    box(207.1,620.7,FLOOR+8.4,13.6,4.9,.5,edge)
    box(207.1,620.7,FLOOR+8.9,13.4,4.7,.08,snow)
    for x in (200.8,205.0,209.2,213.4):
        box(x,618.8,FLOOR+8.9,.62,.62,.6)
        tube(x,618.8,FLOOR+9.5,.38,.02,2.6,slate,6)
    # Substructure: buttressed masonry down the promontory face.
    box(206.8,616.7,FLOOR-31.,15.8,4.2,31.)
    for i in range(4):
        saved=sub(199.6+4.6*i,614.6,FLOOR,0)
        wall([(-.85,-31.),(.85,-31.),(.6,-.5),(-.6,-.5)],-.7,1.4)
        back(saved)
    for i in range(3):
        x=201.9+4.6*i
        box(x,614.55,FLOOR-15.,2.6,.1,9.,dark)
        saved=sub(x,614.5,FLOOR-6.,0)
        pointed(0,0,0.,1.3,1.9,.32,.18,edge,7)
        back(saved)
    for z in (-.55,-11.,-21.):box(206.8,616.6,FLOOR+z,16.2,4.6,.3,edge)
    frame()

def courtyard():
    frame()
    def cz(x,y):
        t=min(1.,max(0.,(y-644.)/20.));t=t*t*(3-2*t)
        u=min(1.,max(0.,(207.5-x)/3.));u=u*u*(3-2*u)
        return FLOOR+1.3*t*u+.01
    ys=np.linspace(642.,668.,14);xs=np.linspace(183.5,205.1,10)
    verts=[]
    for y in ys:
        for x in xs:
            # Clip the south row to the porch and the terrace landing.
            yy=max(y,float(np.interp(x,[183.5,191.2,200.9,201.64,205.1],[642.4,641.9,641.0,644.03,646.9])))
            verts.append((x,yy,cz(x,yy)))
    nx=len(xs)
    faces=[]
    for j in range(len(ys)-1):
        for i in range(nx-1):
            a=j*nx+i
            faces.append((a,a+1,a+nx+1,a+nx))
    shape(verts,faces,18)
    for i in range(nx-1):
        (x,y,z),(u,v,w)=verts[i],verts[i+1]
        shape([(x,y,z),(u,v,w),(u,v,w-1.),(x,y,z-1.)],[(0,3,2,1)],15)
    # Bollards and chains along the walk to the cathedral (view 18).
    posts=[(190.6,647.),(190.0,652.3),(189.4,657.6),(188.8,662.9)]
    chain_run([(x,y,cz(x,y)) for x,y in posts],sag=.3,height=.62)
    for x,y in ((196.4,658.6),(202.3,662.0),(185.2,652.5),(194.2,648.4)):
        z=cz(x,y)
        box(x,y,z-.3,.34,.34,1.05)
        tube(x,y,z+.75,.24,.05,.18,edge,6)
        snowcap(x,y,z+.72,.36,.36,.05)
    # Broken wall behind the centre pier and a ruined lodge by the cathedral.
    z=cz(203.6,649.)
    box(203.9,649.6,z-.5,.8,3.4,4.9)
    for y,h in ((648.3,1.2),(649.4,2.6),(650.6,.8)):box(203.9,y,z+4.4,.8,1.1,h)
    saved=sub(203.9,649.6,z,-90)
    pointed(0,0,1.6,.75,1.15,.18,.9,edge,6)
    back(saved)
    z=cz(199.5,666.)
    box(199.5,666.2,z-.5,4.4,3.,3.6)
    for x,h in ((197.8,1.4),(199.0,.5),(200.6,2.1),(201.4,.9)):box(x,666.2,z+3.1,1.,3.,h)
    snowcap(199.5,666.2,z+3.1,4.4,3.,.06)
    # Parapet along the west rim of the promontory.
    # Starts beyond the left cheek wall of the gate stair, clear of the bridge deck.
    rim=[(186.3,622.8),(183.1,624.8),(181.5,640.),(181.7,668.)]
    for (x,y),(u,v) in zip(rim,rim[1:]):
        z0=FLOOR if y<641 else cz(183.5,y)
        z1=FLOOR if v<641 else cz(183.5,v)
        saved=sub((x+u)/2,(y+v)/2,(z0+z1)/2,degrees(math.atan2(y-v,u-x)))
        r=hypot(u-x,v-y)/2+.3;dz=(z1-z0)/2
        wall([(-r,-dz-2.5),(r,dz-2.5),(r,dz+1.0),(-r,-dz+1.0)],0,.7)
        wall([(-r,-dz+1.0),(r,dz+1.0),(r,dz+1.14),(-r,-dz+1.14)],0,.82,edge)
        wall([(-r,-dz+1.14),(r,dz+1.14),(r,dz+1.21),(-r,-dz+1.21)],0,.8,snow)
        back(saved)
    frame()

def gate():
    gatehouse()
    porch()
    terraces()
    courtyard()
    mesh('CitadelGate')

# ---------------------------------------------------------------- crags, chains and firs
def scenery():
    frame()
    R=Q
    # Stone pillars and an iron panel at the west corner of the top landing (view 16).
    a,b=(166.35,571.6),(163.9,569.0)
    za=max(ground(*a),337.6);zb=max(ground(*b),337.4)
    for (x,y),z in ((a,za),(b,zb)):
        box(x,y,z-1.4,.62,.62,2.95)
        box(x,y,z+1.5,.74,.74,.14,edge)
        snowcap(x,y,z+1.64,.74,.74,.1)
        tube(x,y,z+1.74,.22,.02,.3,edge,6)
    balustrade((a[0],a[1],za),(b[0],b[1],zb),.98,post=9.,kerb=.38)
    # Chain posts along the west edge of the approach to the bridge.
    road=json.loads((Path(out)/'site.json').read_text())['road']
    i=next(k for k,p in enumerate(road) if abs(p[0]-169.3)<.01 and abs(p[1]-578.)<.01)
    line=[tuple(p) for p in road[i:i+4]]
    pts=[]
    for (x,y,z),(u,v,w) in zip(line,line[1:]):
        L=hypot(u-x,v-y);n=max(1,round(L/3.3))
        for j in range(n):
            t=j/n
            pts.append((x+(u-x)*t-(v-y)/L*2.45,y+(v-y)*t+(u-x)/L*2.45,z+(w-z)*t))
    chain_run([(x,y,max(ground(x,y),z-.3)) for x,y,z in pts])
    # The needle in the ravine that closes the right side of view 16.
    nx0,ny0,nz0=geo['NEEDLE']
    for j in range(64):
        z=R(300.,368.)
        spread=2.2+(372.-z)*.2
        a=R(0,2*pi);r=R(0,spread)
        x=nx0+r*cos(a);y=ny0+r*sin(a)*.87
        h=R(4.,9.)*(.6 if z>358 else 1.)
        rock(x,y,z,R(1.7,3.6)*(.7 if z>358 else 1.),R(1.7,3.4)*(.7 if z>358 else 1.),h)
    for x,y,z,h in ((nx0-.6,ny0+.4,368.,5.5),(nx0+1.1,ny0-.8,364.,6.),(nx0-1.6,ny0-1.4,360.,5.)):
        rock(x,y,z,1.5,1.4,h)
    # Broken lip on the north side of the top run, kept off the paving.
    for j in range(40):
        x=R(176,226);y=R(576.,582.)
        if hypot(x-185.2,(y-583.4)*.8)<5:continue
        rock(x,y,ground(x,y)-2.5,R(1.,2.4),R(1.,2.),R(2.2,4.8))
    # West edge of the landing and the bridgehead: boulders on the lip and down the face.
    # Their tops stay below the landing so the valley stays open from view 16.
    for j in range(70):
        y=R(560,603);x=float(np.interp(y,[560,570,580,590,600,603],[158.5,159.,159.,159.5,162,168]))+R(-4.,2.)
        g=ground(x,y)
        if g<300:continue
        top=min(g+R(-1.5,1.),335.4);h=R(5,11)
        rock(x,y,top-h,R(1.6,3.6),R(1.6,3.8),h)
    for j in range(36):
        x=R(163,186);y=R(599.5,607)
        if abs(x-174.5)<4.5 and y<604:continue
        top=min(ground(x,y)+R(-3.,3.),334.6);h=R(8,18)
        rock(x,y,top-h,R(2.,4.4),R(1.6,3.2),h)
    # Dress the new cliff west of the cathedral plateau.
    for j in range(90):
        y=R(644.,748.);x=R(164.,176.)
        g=ground(x,y)
        top=min(g+R(-1.,4.),340.2);h=R(7.,16.)
        rock(x,y,top-h,R(1.8,4.),R(2.2,4.6),h)
    # Promontory faces, from the rim down into the chasm.
    outline=geo['ROCK']
    for (x,y),(u,v) in zip(outline,outline[1:]+outline[:1]):
        L=hypot(u-x,v-y)
        nx,ny=(v-y)/L,-(u-x)/L
        for j in range(int(L/2.2)):
            t=Q(0,1);px=x+(u-x)*t;py=y+(v-y)*t
            if hypot(px-189.,py-618.)<7.:continue
            if 198.<px<215.5 and py<619.5:continue
            for k,(off,sz) in enumerate(((.9,1.),(2.6,1.4),(4.2,1.8))):
                qx=px+nx*(off+Q(-.6,.6));qy=py+ny*(off+Q(-.6,.6))
                if qy>660 and qx>212:continue
                g=ground(qx,qy)
                top=min(FLOOR-.6-.5*k,g+Q(2.,6.))
                h=Q(6,14)*sz
                rock(qx,qy,top-h,Q(1.8,3.6)*sz,Q(1.8,3.6)*sz,h)
    # Dark crags over the prow beside the bridge end (right side of view 17),
    # kept clear of the deck, the trusses and the gate stair cheek.
    for j in range(46):
        x=R(186.,201.);y=R(603.,615.);w=R(1.6,3.4)
        if (x-190.)*.803-(y-620.)*.596<4.9+.8*w:continue
        g=ground(x,y)
        top=min(g+R(.5,3.),FLOOR+R(-1.6,.4));h=R(6.,14.)
        rock(x,y,top-h,w,R(1.6,3.2),h)
    # Crags in the face below the top landing, which view 15 looks up at.
    for j in range(60):
        x=R(156.,206.);y=R(552.,563.)
        g=ground(x,y)
        top=min(g+R(1.,3.5),ground(x,y+3.)-.4,334.2);h=R(4.,10.)
        rock(x,y,top-h,R(1.6,3.6),R(1.4,2.8),h)
    # Rock under the masonry front of the loggia.
    for j in range(30):
        x=R(198,216);y=R(608,614)
        rock(x,y,min(ground(x,y)+3.,FLOOR-14.)-R(6,12),R(2.,4.),R(2.,4.),R(6,12))
    # Shelf below the cut-back plateau corner.
    for j in range(40):
        x=R(218,258);y=R(634,660)
        rock(x,y,ground(x,y)-R(2,6),R(2,5),R(2,5),R(4,10))
    # Firs: terrace (beside the balustrade, clear of the walk), loggia, gate stair and the promontory rim.
    for x,y,h,w in ((212.95,651.4,6.8,1.6),(214.3,628.5,7.6,1.9),(186.3,626.,5.6,1.5),
                    (183.4,633.,7.5,1.8),(183.,650.5,8.2,2.),(216.6,622.,7.,1.7)):
        fir(x,y,h,w)
    mesh('CitadelRock')

# ---------------------------------------------------------------- cathedral west front
def cathedral_front():
    """Gothic veneer on the south face of the cathedral greybox (x 182 to 206, y 674).
    It keeps inside the existing silhouette, so the sightlines from 07, 10 and 15 hold."""
    frame(194.,674.,341.,0)
    # x east across the front, y north into the nave, z above the courtyard pad.
    box(0,-.45,-2.,24.4,.9,3.1)
    box(0,-.95,.9,24.6,.5,.28,edge)
    # Buttresses between the three bays, stepped back twice, with pinnacles.
    for x in (-4.65,4.65,-9.7,9.7):
        box(x,-1.0,-2.,1.4,2.0,14.)
        box(x,-.8,12.,1.25,1.6,10.)
        box(x,-.6,22.,1.1,1.2,13.)
        for z in (12.,22.):wall([(x-.75,z),(x+.75,z),(x+.62,z+1.1),(x-.62,z+1.1)],-1.6 if z<20 else -1.25,.5,edge)
        tube(x,-.6,35.,.62,.04,6.5,slate,6)
        for z in (37.,38.6,40.2):
            for s in (-1,1):box(x+s*.42,-.6,z,.18,.18,.3,edge)
    # Central portal: deep archivolts, jamb shafts, doors and a gabled hood.
    box(0,-.04,0,4.6,.1,8.2,dark)
    box(0,-.12,0,4.2,.12,5.1,oak)
    box(0,-.15,0,.12,.14,5.1,iron)
    for i,(s,t) in enumerate(((2.3,.36),(2.75,.32),(3.2,.3))):
        y=-.4-.42*i
        pointed(0,y,5.3,s,3.3+.35*i,t,.42,edge if i%2==0 else stone,10)
        for side in (-1,1):tube(side*(s+t/2),y,0,.16,.16,5.3,edge,8)
    wall([(-3.7,9.2),(3.7,9.2),(0,15.6)],-1.55,.38,edge)
    wall([(-2.6,9.8),(2.6,9.8),(0,14.2)],-1.78,.1,dark)
    for side in (-1,1):tube(side*3.95,-1.55,8.6,.32,.03,7.6,slate,6)
    # Side portals and the tall lancets above them.
    for x in (-7.15,7.15):
        box(x,-.04,0,2.7,.1,6.,dark)
        box(x,-.12,0,2.4,.12,3.7,oak)
        pointed(x,-.42,3.7,1.35,2.15,.3,.5,edge,8)
        pointed(x,-.42,3.7,1.75,2.6,.28,.32,stone,8)
        box(x,-.04,10.5,2.2,.1,8.6,dark)
        pointed(x,-.3,19.1,1.1,1.8,.26,.45,edge,8)
        for side in (-1,1):box(x+side*1.22,-.3,10.3,.26,.45,8.8,edge)
        box(x,-.3,10.5,.14,.32,8.6,edge)
        for z in (12.8,15.4,17.8):box(x,-.3,z,2.2,.3,.12,edge)
    # Rose window over the portal.
    n=24;R0=3.45;zc=22.
    wall([(R0*cos(a*2*pi/n),zc+R0*sin(a*2*pi/n)) for a in range(n)],-.05,.12,dark)
    for i in range(n):
        a=i*2*pi/n;b=(i+1)*2*pi/n
        wall([(R0*cos(a),zc+R0*sin(a)),((R0+.55)*cos(a),zc+(R0+.55)*sin(a)),((R0+.55)*cos(b),zc+(R0+.55)*sin(b)),(R0*cos(b),zc+R0*sin(b))],-.35,.6,edge)
        wall([(1.25*cos(a),zc+1.25*sin(a)),(1.6*cos(a),zc+1.6*sin(a)),(1.6*cos(b),zc+1.6*sin(b)),(1.25*cos(b),zc+1.25*sin(b))],-.3,.3,edge)
    for i in range(12):
        a=i*pi/6
        strut((1.5*cos(a),-.3,zc+1.5*sin(a)),(R0*cos(a),-.3,zc+R0*sin(a)),.16,.2,edge)
    # Blind gallery and balustrade along the top of the front.
    for i in range(9):
        x=-9.+2.25*i
        box(x,-.25,26.,.3,.4,3.2,edge)
        pointed(x+1.125,-.25,28.2,.95,1.15,.16,.3,edge,6)
    box(0,-.5,29.6,21.,1.,.45,edge)
    box(0,-.55,35.3,24.4,1.1,.4,edge)
    for i in range(23):box(-11.+i*1.,-.55,35.7,.16,.16,.85,edge)
    box(0,-.55,36.55,24.4,.6,.18,edge)
    # Stone gable over the nave roof with a small rose and pinnacles.
    wall([(-11.4,36.),(11.4,36.),(0,57.6)],-.12,.42)
    for side in (-1,1):beam(side*11.9,35.6,0,58.2,-.36,.55,.5,edge)
    wall([(2.1*cos(a*pi/8),45.5+2.1*sin(a*pi/8)) for a in range(16)],-.36,.1,dark)
    wall([(2.5*cos(a*pi/8),45.5+2.5*sin(a*pi/8)) for a in range(16)],-.33,.05,edge)
    for side in (-1,1):tube(side*11.4,-.4,36.,.5,.03,7.,slate,6)
    tube(0,-.3,57.2,.42,.02,4.,slate,6)
    frame()
    mesh('CathedralFront')

bridge()
gate()
scenery()
cathedral_front()
(Path(out)/'citadel_lights.json').write_text(json.dumps(lights,indent=1))
print('Citadel lights',len(lights),flush=True)
