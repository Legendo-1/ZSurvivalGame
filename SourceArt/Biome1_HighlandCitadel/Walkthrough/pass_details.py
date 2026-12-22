"""Exposed strata at the two lips, snow ribbons against the stairs, near debris."""
frame()
def seam(x,y,z,w,d,h,tilt,tag=17):
    # Angular split blocks, with inclined bedding and a narrow weathered cap.
    poly=[(-1.,-.37),(-.84,-.88),(-.29,-1.),(.37,-.92),(.91,-.7),
          (1.,.18),(.66,.93),(-.63,1.),(-1.,.47)]
    n=len(poly)
    vs=[];fs=[]
    for j,(t,radius) in enumerate(((-1.,.84),(-.58,.97),(.67,1.),(.95,.91))):
        for i,(dx,dy) in enumerate(poly):
            a=dx*(radius+R(-.068,.068))
            b=dy*(radius+R(-.096,.091))
            vs.append((x+w*(a-.061*t),y+d*(b+.043*t),z+h*(t+R(-.104,.1))+tilt*w*a+.1*b))
            if j:
                u=n*(j-1)+i;v=n*(j-1)+(i+1)%n
                fs.append((u,v,v+n,u+n))
    fs.append(tuple(range(3*n,4*n)))
    fs.append(tuple(reversed(range(n))))
    shape(vs,fs,tag)
# Tall sloping spine to the east of the upper fall, broken into courses.
for i in range(18):
    t=i/17
    for j in range(3):
        x=24.38+j*3.46+2.76*(1.-t)
        y=411.2+t*8.23+j*1.78
        z=267.89+i*1.87-.7*j
        seam(x,y,z,2.75+R(-.18,.45),3.2+R(-.45,.32),R(.91,1.36),-.24)
    seam(4.52-.13*i,411.55+t*8.44,267.96+i*1.82,3.1,3.54,R(1.,1.41),-.22)
    if i<13:seam(12.93-t*2.15,414.93+t*4.74,266.95+i*1.94,1.23,2.26,1.13,-.18)
# Descending buttress between the stream and the lookout.
for j in range(5):
    for i in range(24):
        top=264.+j*.72
        x=34.2+3.9*j+.076*i+1.18*sin(i*.6+j)
        y=406.5+5.41*j-.091*i+.73*sin(j*1.919+i*.74)
        z=top-1.2-i*2.61
        seam(x+R(-.55,.68),y,z,R(2.61,4.06),R(3.38,4.62),R(1.32,2.03),R(-.36,.13))
        if i in (3,9,15,21):rock(x,y+1.,z-9.,4.12,3.9,10.1)
# Individual outward-dipping slabs on the inside corner of each bend.
for a,b in zip(west,west[1:]):
    if not 320<a[1]<397:continue
    dx,dy=(b-a)[:2];d=hypot(dx,dy)
    for t in np.arange(0,1,1.27/d):
        x,y,z=a+(b-a)*t
        for sign in (-1.,1.):
            u=x+sign*dy/d*3.02;v=y-sign*dx/d*3.02
            gap=near(u,v,west)
            if gap<2.17:continue
            size=min(1.38,(gap-1.65)*.8)
            for j in range(6):
                recessed=(1.29+.44*sin(v*.93)+.19*sin(u*4.1)) if sign>0 else 0.
                seam(u+.054*j*sign,v,z-.66-j*.84-recessed,size*.91,size*1.28,.49,-.14)
            if sign<0:
                for j in range(5):
                    seam(u-.05*j,v,z+j*.89,size*.81,size,.56,-.21)
        for j in range(9):
            t2=R(.0,1.)
            u,v,h=a+(b-a)*t2
            s=R(1.57,2.32)*(-1 if j<7 else 1)
            u+=s*dy/d;v-=s*dx/d
            if near(u,v,west)<1.56:continue
            w=R(.053,.27)
            rock(u,v,h+.01,w,.73*w,w*R(.45,.85))
# A pair of framing trees grow from a shelf near the rock pinch.
for x,y,z,h,w in [(5.,344.2,254.44,10.7,2.7),(.1,353.4,259.8,13.,3.2),
                   (2.8,358.,262.93,12.4,2.96),(6.63,386.15,265.66,9.6,2.64),
                   (35.11,424.,278.4,12.46,3.64),(38.8,428.,279.,11.,3.2),
                   (41.92,431.,277.6,8.81,2.92),(47.2,436.,276.2,8.37,2.52)]:
    if near(x,y,west)<2.9:continue
    seam(x,y,z-1.65,1.66,1.82,1.61,-.16)
    conifer(x,y,h,w,base=z-.49)
# Snow lies along the treads and banks up at the outside of the turns.
# Roll the outer edge into the Landscape, keeping the paving and collision clear.
normals=cross_sections(east)
for i,(a,b) in enumerate(zip(east,east[1:])):
    if i<1 or i>19:continue
    length=math.dist(a[:2],b[:2])
    n=math.ceil(length/.47)
    grade=(b[2]-a[2])/length
    for side in (-1.,1.):
        rim=[]
        for j in range(n+1):
            t=j/n
            x,y,z=a+(b-a)*t
            u,v=normals[i]*(1.-t)+normals[i+1]*t
            wav=sin(x*1.42-y*.29)*.109+.064*cos(y*2.67)+.028*sin(y*4.4-x*.7)
            edge=1.55+wav*1.32+.09*sin(.68*x)
            h=.121 if grade>.146 else .036
            span=3.18 if side<0 else 3.31
            row=[]
            for off,dz in [(edge,-.057),(1.97+wav,.032),(2.35+wav,.086),(2.65,.069),
                           (span-.09,-.26 if side<0 else -.076),(span+.64,-1.57)]:
                X0=x+side*off*u;Y0=y+side*off*v
                top=z+h+dz+wav*min(1.,max(0.,off-1.6))
                if off>2.52:
                    h0=max(z-2.,min(z+.4,ground(X0,Y0)))
                    top=min(top,h0+.38+.38*wav)
                if off>2.31 and near(X0,Y0,east)<1.96:top=min(top,ground(X0,Y0)-.11)
                row.append((X0,Y0,top))
            if rim:
                for k in range(5):
                    q=[rim[k],rim[k+1],row[k+1],row[k]]
                    if side<0:q.reverse()
                    shape(q,[(0,1,2),(0,2,3)],20)
            rim=row
# A wind-scoured stone lip on the west side of the ascent.
for j in range(9):
    y=464+j*3.23
    x=105.6+.35*(y-464)
    top=273.+.29*(y-464)-2.3
    for k in range(7):
        seam(x-k*.26,y,top-k*2.16,3.06,3.41,1.34,-.13)
# Scree against the right-hand bank.
for j in range(201):
    x=R(114.63,149.52);y=R(454.,499.)
    if near(x,y,east)<3.55:continue
    z=ground(x,y)
    if z<271.:continue
    w=R(.15,1.4)
    seam(x,y,z-.22,w,1.07*w,w*R(.27,.92),-.18)
