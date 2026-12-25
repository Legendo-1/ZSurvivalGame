"""Two watercourses divided at the lip. Profiles are in metres.
bake.py still runs this, but the map hides its mesh (SM_WeepingFalls): waterfall.py makes the falls since Step 4."""
import math
def torrent(profile,angle,phase,width,n=35):
    # More rings near the lips, with breakup along a strand instead of
    # disconnected jitter on every strip across it.
    profile=np.array(profile,float)
    points=[]
    for a,b in zip(profile,profile[1:]):
        count=max(2,math.ceil(np.linalg.norm(b[:3]-a[:3])/1.17))
        for t in range(count):
            points.append(a+(b-a)*(t/count))
    points.append(profile[-1])
    for i,(x,y,z,spread) in enumerate(points):
        k=len(verts)
        for j in range(n):
            t=2*j/(n-1)-1.
            strand=.12*sin(14*t+phase+.11*z)+.069*sin(45*t-.032*z)+.05*sin(74*t+phase+.69*z)
            spray=.08*sin(8*t-.73*z+phase)+.066*cos(21*t+.27*z)
            u=width*spread*(t+.037*sin(t*11.+phase+.35*z)+.023*cos(.74*z+t*7.))+.28*strand
            verts.append((x+u*cos(angle)+.31*spray,y+u*sin(angle)+strand+spray,z+.71*strand+.47*spray))
        if i:join(k-n,k,n,False)
# Offset the two crests and reunite the streams beneath the causeway.
torrent([(15.92,426,292.12,1.1),(15.57,420.5,292.08,.94),(15.6,418.1,291.81,.94),
    (15.85,416.32,290.65,.96),(16.,415.,288.38,.91),(16.46,413.43,283.,.87),
    (17.27,412.1,275.08,.99),(17.48,411.77,272,1.05),(18.3,410.32,265.66,1.27)],-.11,1.4,4.3)
torrent([(8.42,425,292.22,1.26),(8.35,420,292.2,1.),(8.32,417.64,291.78,1.),
    (8.68,416.43,290.66,.92),(9.07,414.76,286.9,.86),(9.92,413.1,279.1,.87),
    (10.45,412.22,276.6,.91),(11.46,411.,272.,1.31),(13.,409.23,265.57,1.56)],-.23,2.86,2.34)
for j in range(4):
    t=j*.48
    torrent([(20.27+t,419.6,291.97-.18*t,1.),(20.37+t,417.33,290.91-.18*t,1.),
             (21.11+t,415.26,286.-t,.86),(21.54+t,414.04,277.3,1.46),(22.24+t,411.21,265.83,1.9)],-.083,j,.23,7)
disk(17.73,410.65,266.08,9.56,6.12)
torrent([(17.45,411,266.19,1.13),(21,406,266.16,1.11),(24.9,402.5,266.07,.98),
         (26.,399.87,266.04,1.),(26.57,398.,265.22,.91),(27.34,396.84,263.71,.84),
         (28.21,395.92,260.9,.83),(28.97,395.,257.27,.74),(29.92,394.,251.4,.81),
         (30.73,393.39,247.83,.98),(31.36,392.91,246.1,.92),(32.73,391.54,241.9,1.21),
         (34.7,390.68,230.,1.12),(36.11,389.44,214.,1.41),(38.9,388.,185,1.69),
         (41.88,386,149.,2.12),(44.,385,113.,2.28)],.53,1.81,4.64)
for j in range(5):
    x=30.12+.77*j
    torrent([(x,404.,266.17,1.),(x,401.5+.39*j,266.,.84),(x+.81,399.12+.33*j,264.,.57),
        (x+1.36,398.27+.31*j,258.-j*.45,.78),(x+1.76,397.+j*.24,252.,.71),
        (x+3.,395.27,246.4,1.11),(x+4.34,394,241.,1.3),(x+5.06,393.,225.,1.31),
        (x+9.,391.,205.,1.81),(x+12,385.,112.,2.2)],.47,j+.76,[.84,.44,.18,.25,.15][j],11)
for j in range(5):
    offset=j*.22
    torrent([(21.19+offset,402.,266.12,.7),(22.42+offset,398.33,265.92,.85),
        (23.15+offset,396.15,263.6,.62),(24.1+offset,395.,258.,1.1),
        (25.35+offset,393.54,252.,1.75),(25.83+offset,392.7,245.,1.1),
        (27.34+offset,391.2,237.,2.27),(30.38+offset,389.6,224.,2.6),
        (37.9+offset,387.25,196.,3.51),(41.8+offset,384.,117.,3.92)],.49,j+.28,.19,8)
disk(54,389,121.4,23.91,12.51)
export('SM_WeepingFalls',True)
