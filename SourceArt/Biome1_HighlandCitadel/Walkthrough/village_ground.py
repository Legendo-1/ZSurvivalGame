"""Village landforms. Called by bake.py, or directly to iterate from the saved pre-village survey."""
import json, math, zlib, struct
from pathlib import Path
import numpy as np

def town(H,road,plots):
    # Road profiles are always in metres. Both the curb mesh and Landscape use this table.
    profile=[(1.1,-40,145),(1.8,-33,145),(2.83,-26,145.05),(5.42,-20,145.21),
             (6.52,-15,145.66),(6.37,-10,146.31),(5.24,-5,147.6),(3.00,0,149.12),
             (1.45,6,150.85),(.65,11,152.21),(.05,17,153.81),(-.48,24,155.66),
             (-.52,28,156.61),(-.29,33,157.54),(0,37,158.18),(.19,41,158.86),
             (.22,46,159.86),(0,53,161.35),(0,57,162),(0,63,162),(0,65,162)]
    # Centre, northing, surface, half-width, risers from the preceding landing.
    flights=[(-2.46,69.5,162,2.53,0),(-2.46,72.4,163.4,2.53,8),
             (-0.41,77.1,163.4,2.48,0),(1.45,85.07,166.8,2.48,19),
             (1.39,87.61,166.8,2.48,0),(-1.67,95.35,170.2,2.48,19),
             (-1.04,97.6,170.2,2.53,0),(0,101.55,172,2.53,10)]
    profile+=[p[:3] for p in flights]
    road[ [a[1] for a in road].index(-40):[a[1] for a in road].index(104)+1 ]=profile+[(0,104,172)]
    # centre x, y, footing, width, depth, wall height, gable rise, kit
    lots={
      1:(-6.25,-18.8,145.36,8.5,9.4,2.98,2.16,0),
      2:(-6.85,-5.2,148.45,9.3,11.1,5.68,3.09,4),
      3:(-9.38,8.7,151.35,9.0,12.2,6.8,3.7,2),
      4:(-9.43,22.3,154.82,8.95,11.8,7.88,4.14,5),
      5:(-10.55,35.72,157.68,9.55,12.6,6.21,3.2,3),
      6:(-10.46,75.29,163.42,8.83,11.14,6.24,3.77,4),
      7:(-9.25,89.58,167.97,9.76,12.41,6.72,4.22,4),
      33:(14.47,-16.88,145.44,7.32,8.63,6.59,3.87,4),
      34:(13.75,-4.4,148.38,9.5,11.45,6.6,3.43,1),
      35:(10.91,9.1,151.38,9.2,12.31,7.82,3.78,3),
      36:(9.51,74.1,161.18,8.79,11.73,6.16,3.96,4),
      37:(10.19,89.83,167.42,9.35,12.41,6.41,3.88,4),
    }
    for k,(x,y,z,side,col,j) in enumerate(plots,1):
        if k not in lots and -22<=y<105:
            lots[k]=(x,y,z,10.7,11.4,6.13+(k*7%5)*.72,4.+k%3*.49,1+k%3)
    for lot in [
        (10.28,22.24,154.32,9.35,11.72,7.76,4.05,2),
        (7.65,50.64,160.32,7.11,10.61,4.28,2.67,2),
        (-10.17,49.21,160.66,9.7,11.11,6.47,3.57,2),
        (-19.35,-5.72,152.38,10.15,11.6,7.52,4.27,3),
        (-21.07,9.46,156.3,10.5,11.36,6.7,3.69,2),
        (-22.16,24.32,160.15,10.5,12.2,8.34,3.99,1),
        (-22.88,40,163.15,10.55,12.32,8.6,4.31,2),
        (26.65,-10.42,151.87,10,12.8,7.44,4.4,3),
        (25.12,5.43,155.41,10.3,12.42,6.9,4.31,1),
        (24.81,20.45,158.87,10.86,12.7,6.08,3.32,4),
        (24.42,50.34,163.8,10.6,12.3,7.78,3.72,3),
        (-22.46,56.8,165.6,10.4,11.84,6.7,4.1,1)]:
        plots.append((*lot[:3],1 if lot[0]>0 else -1,1,-1))
        lots[len(plots)]=lot
    # Set back the facades across the service lane. The open interval
    # between the two rows points to the transept across the ravine.
    for k,newx in [(49,41.2),(50,40.3),(51,40.8),(78,27.31)]:
        lots[k]=(newx,*lots[k][1:])
    # Shift the second row onto its outer shelf to keep the north alley open.
    for k,x,y,z in [(52,44.65,111,181),(53,45.68,127,188),(54,46.57,143,191)]:
        lots[k]=(x,y,z,9.23,11.5,6.32,3.98,1)
    # The terrace rises between two rows, then swings out over the last two
    # cottages. Keep the house numbers, including the two deep foundations.
    for side,first in [(-1,8),(1,38)]:
        for j,(xx,y,z) in enumerate([(10.15,105.4,173.7),(10.7,120.6,180.3),
            (9.73,136.1,182.4),(11.65,151.5,189.35),(9.4,168.1,192.35),(11.86,184.1,199.45)]):
            lots[first+j]=(side*xx+(1.15 if side>0 else 0),y+side*1.31,z+side*.4,
                9.41,11.17,6.8+.28*(j%3),4.05,([4,2,1,4,5,2] if side<0 else [2,1,4,3,1,4])[j])
    lots.update({
        14:(-7.97,201.4,202.15,9.55,10.4,5.91,3.4,4),
        24:(-8.13,215.48,203.6,9.5,12.8,6.87,4.14,4),
        32:(-6.56,229.58,205.81,8.87,10.76,5.44,3.25,2),
        44:(15.74,216.51,188.62,9.06,11.64,6.14,3.45,2),
        57:(13.73,232.34,185.96,8.87,11.85,6.28,3.32,4)})
    exitroad=[(0,190,202),(5.12,196,202),(3.68,203.3,202),(2.92,205.6,203.06),
              (.26,212,203.19),(-.54,216,203.51),(-.2,220,204.12),(.86,225,205.46),
              (2.47,232,207.24),(6.65,239,209.02),(7.19,245,210.88),
              (3.82,252,213.73),(1.45,259,216.38),(2.34,267,220.85),(6,277,225)]
    heights=[v[1] for v in road]
    road[heights.index(190):heights.index(277)+1]=exitroad
    # Reserve the actual gable overhangs in plan, even on roofs at different heights.
    # Keep all centre marks fixed. Shorten only the side that faces a tight gap.
    for k in lots:
        for j in lots:
            if j>=k:continue
            p,q=list(lots[k]),list(lots[j])
            clear=[abs(p[t]-q[t])-(p[t+3]+q[t+3])*e for t,e in enumerate((.589,.56))]
            t=int(clear[1]>clear[0])
            if clear[t]<.16:
                cut=math.ceil((.16-clear[t])/(1.12 if t else 1.178)*100)/100
                p[t+3]=round(p[t+3]-cut,2);q[t+3]=round(q[t+3]-cut,2)
                lots[k]=tuple(p);lots[j]=tuple(q)
    for k,(x,y,z,w,d,*_) in lots.items():
        plots[k-1]=(x,y,z,*plots[k-1][3:])
        for k2,(a,b,c,u,v,*_) in lots.items():
            if k2<k: assert max(abs(a-x)-(u+w)/2,abs(b-y)-(v+d)/2)>.85,(k,k2)
    def ramp(t,a,b):
        u=np.clip((t-a)/(b-a),0,1)
        return u*u*(3-2*u)
    part=np.s_[901:1042,976:1043]
    j,i=np.mgrid[part]
    X,Y=(i-1008)/1.008,(1008-j)/1.008
    x,y,z=np.asarray(profile).T
    axis=np.interp(Y,y,x)
    grade=np.interp(Y,y,z)
    dist=np.abs(X-axis)
    def blend(top,t):
        H[part]+=t*(top-H[part])
    zone=ramp(Y,-33,-26)*ramp(Y,102,96)*ramp(X,-27,-25)*ramp(X,32,27)
    blend(grade+np.maximum(0,np.abs(X)-9)*.34,zone*ramp(Y,70,63))
    # The west terrace rises behind the low gate cottage. The market remains at street grade.
    blend(148.43,zone*ramp(X,1.23,.39)*ramp(Y,-13.65,-12.98)*ramp(Y,2,-.7))
    for k,(a,b,c,w,v,*_) in lots.items():
        if abs(a)>27 or b>=100:continue
        e=np.maximum(abs(X-a)-w/2,abs(Y-b)-v/2)
        blend(c-.055,zone*ramp(e,1.65,-.2))
    # Oblique east spur, four risers up to a level hearth.
    gx,gy,gz,angle=7.45,36.,158.88,71
    c=math.cos(math.radians(angle))
    s=math.sin(math.radians(angle))
    U=(X-gx)*c-(Y-gy)*s
    V=(X-gx)*s+(Y-gy)*c
    blend(gz-.23,ramp(abs(U),6.8,5.2)*ramp(V,-2,.65)*ramp(V,13,10))
    blend(grade+.029*np.minimum(dist,4),ramp(dist,5.65,3.26)*ramp(Y,-33,-27)*ramp(Y,73,71))
    blend(148.43,ramp(X,1.19,.37)*ramp(X,-2,-1.5)*ramp(Y,-12.51,-11.81)*ramp(Y,-5,-8))
    blend(gz-.81,ramp(abs(U),3.64,2.7)*ramp(V,-3.5,-2.)*ramp(V,1,-.28))
    blend(gz-.3,ramp(abs(U-.5),4.5,3.69)*ramp(V,-.43,.18)*ramp(V,11.27,10.13))
    # Sheltered exit facing the cathedral. The side alley rejoins the high street.
    blend(gz-.18,ramp(abs(V-4.18),2.45,1.6)*ramp(U,-7.55,-5.8)*ramp(U,-1,-2))
    blend(158.73-.038*(X-6),ramp(Y,39,40.15)*ramp(Y,44.16,42.1)*ramp(X,2.1,4.2)*ramp(X,15,12.5))
    blend(gz-.24,ramp(abs(V-7.03),2.71,1.83)*ramp(U,-6.36,-4.6)*ramp(U,-.9,-1.62))
    blend(158.815,ramp(Y,40.9,41.54)*ramp(Y,44.55,43.24)*ramp(X,7.08,9.44)*ramp(X,16.32,14.33))
    # Level forecourts. Sink the bed beneath the stair treads, including the slanted sections.
    upper=ramp(Y,66,68.6)*ramp(Y,102,98)
    for k in [6,7,36,37]:
        a,b,c,w,v=lots[k][:5]
        e=np.maximum(abs(X-a)-w/2,abs(Y-b)-v/2)
        blend(c-.075,upper*ramp(e,2.35,.52))
    blend(grade-.34*ramp(Y,68.,69.5)*ramp(Y,101.8,100.),ramp(Y,65,68)*ramp(Y,102,101)*ramp(dist,3.09,2.1))
    # Northern escarpment. Cut saddles and radiating ribs into the old flat summit.
    # Protect the cliff path, the whole upper terrace and the waterfall upstream.
    region=np.s_[440:791,834:1026]
    rr,cc=np.mgrid[region]
    nx,ny=(cc-1008)/1.008,(1008-rr)/1.008
    def ridges(x,y):
        return np.sin(x+y*.38)*np.cos(y-.12*x)+.42*np.sin(x*2.74-y*1.63)+.29*np.cos(x*4.97+y*3.56)
    rock=ridges(nx*.18,ny*.081)*4.7+ridges(nx*.69,ny*.41)*2.2+ridges(nx*1.83,ny*1.1)*1.04
    crown=211+(ny-215)*.49+rock
    for a,b,w,d,h in [(-110,256,1.17,1.68,270),(-83,248,1.52,1.89,295),(-71,268,1.67,1.75,296),
                      (-52,252,1.91,1.4,263),(-36,280,1.39,1.59,283),(-20,249,1.21,1.72,277),
                      (-11,241,1.29,1.52,258),(-12,302,1.37,1.87,306),(-4,298,1.68,1.65,314)]:
        fold=nx-a+(ny-b)*.16+rock*.35
        peak=h-np.hypot(w*fold,d*(ny-b))+.45*rock+1.96*np.sin(fold*.56)
        crown=np.maximum(crown,peak)
    track=np.array([r for r in road if 195<=r[1]<=396])
    margin=np.interp(ny,track[:,1],track[:,0])-nx
    weight=ramp(nx,-159,-100)*ramp(ny,217,227)*ramp(ny,390,361)*ramp(margin,6.2,10.4)
    cap=np.minimum(H[region],crown)
    cap=np.maximum(cap,np.minimum(crown,314-np.hypot(1.48*(nx+4),1.53*(ny-298))+rock*.82))
    # Round the shoulder towards the notch before the last descent to the ledge.
    # Retain the surface of the walk and leave a rock apron below the crest.
    limit=223+(ny-258)*.35+np.maximum(0,margin-6.2)*3.28+rock*.57
    cap=np.minimum(cap, np.maximum(limit, 237+rock*.24))
    H[region]+=weight*(cap-H[region])
    # Carry the saddle behind the waterfall. Its old flat rear wall rose
    # above both rows of peaks when looking up the covered street.
    rear=149+.428*ny+rock+4.7*np.cos(nx*.18-ny*.13)
    for x0,y0,h0 in [(-115,408,361),(-58,398,348),(-26,466,377),(-87,490,380)]:
        rear=np.maximum(rear,h0-np.hypot(1.3*(nx-x0)+rock,1.15*(ny-y0))+rock)
    back=ramp(nx,-171,-119)*ramp(nx,12,1)*ramp(ny,346,378)*ramp(ny,560,509)
    back*=ramp(margin,6.2,10.4)
    # Retain the rock under the 341 m lip and both waterfall pools.
    lip=ramp(nx,-53,-37)*ramp(ny,382,396)*ramp(ny,434,419)
    back*=1-lip
    H[region]+=back*np.minimum(0,rear-H[region])
    # A lower lane on the east, beneath the stair landings.
    blend(161.97-.102*np.minimum(8.,Y-66),ramp(X,1.58,2.75)*ramp(X,9.3,6.7)*ramp(Y,65,67)*ramp(Y,82.1,79))
    # Keep the whole first landing at a single elevation between the two flights.
    blend(163.29,ramp(Y,71.4,72.4)*ramp(Y,77.5,76.3)*ramp(X,-6.35,-5.3)*ramp(X,2.76,.91))
    blend(grade-.36,ramp(Y,68,69.5)*ramp(Y,101.8,100)*ramp(dist,3.05,2.12))
    top=np.s_[714:918,934:1136]
    j,i=np.mgrid[top]
    tx,ty=(i-1008)/1.008,(1008-j)/1.008
    def sculpt(goal,weight):
        H[top]+=weight*(goal-H[top])
    upperroute=np.array([v for v in road if 95<v[1]<=304])
    center=np.interp(ty,upperroute[:,1],upperroute[:,0])
    grade2=np.interp(ty,upperroute[:,1],upperroute[:,2])
    off=tx-center
    frac=ramp(ty,101.6,104)*ramp(ty,282,273)
    stone=ridges(tx*.42,ty*.31)+.6*ridges(tx,ty)
    # Cliff face behind the last houses and edge of the hanging road.
    reach=ramp(ty,198,211)*ramp(ty,281,268)
    laneWidth=3.25+.32*np.sin(ty*.42)
    shelf=ramp(tx,-37,-11)*ramp(tx,73,42)*reach
    toe=104+.095*ty+3.8*stone
    western=grade2+np.maximum(-off-3.2,0)*1.65+stone*2.41
    lower=western+(toe-western)*ramp(off+.6*stone,laneWidth+1.38,laneWidth+9.0)
    sculpt(lower,shelf)
    # The chasm opens immediately below the corner. The cliff drops just
    # beyond the parapet and softens around the two lower foundations.
    shoulder=ramp(ty,202,212)*ramp(ty,270,255)*ramp(off,3.61,7.4)*ramp(off,24,14)
    sculpt(np.minimum(H[top],grade2-20.-stone*2),shoulder)
    # Shelves for the lower row taper down into the cleft.
    for k,(a,b,z,w,v,*_) in lots.items():
        if b<100:continue
        delta=np.maximum(abs(tx-a)-w*.5,abs(ty-b)-v*.5)
        sculpt(z-.06,ramp(delta,3.2 if k in (44,57) else 2.35,-.1))
    for lo,hi in [(104,126),(136,158),(169,190),(203.3,205.6)]:
        grade2-=.4*ramp(ty,lo-1,lo+.3)*ramp(ty,hi+1,hi-.1)
    width=np.interp(ty,[100,189,195,201,207,235,251,277],[2.8,2.8,4.95,4.25,3.06,2.84,2.64,3.54])
    sculpt(grade2+.035*np.minimum(3,abs(off)),ramp(abs(off),width+1.59,width-.1)*frac)
    # Flush landings at the ends of the cut steps.
    for row,h in [(104,172),(126,182),(136,182),(158,192),(169,192),(190,202)]:
        sculpt(h-(.123 if row in (104,136,169) else .53),ramp(abs(ty-row),1.89,.65)*ramp(abs(off),3.6,2.25))
    # East promontory and a broken bench of stone under the pines.
    rim=61+6*np.sin(ty*.089)+stone
    head=196+.39*(ty-240)+stone*2.6+9*np.sin(ty*.063)
    bluff=ramp(tx,rim-11,rim)*ramp(tx,117,89)*ramp(ty,201,227)*ramp(ty,290,269)
    sculpt(head,bluff)
    # Opposite wall of the gorge. The ledge and treeline run along the west
    # side of the river, below the sightline from the gate to the cathedral.
    east=np.s_[625:793,1035:1103]
    j,i=np.mgrid[east]
    ex,ey=(i-1008)/1.008,(1008-j)/1.008
    stone2=ridges(ex*.157,ey*.14)*3.7+ridges(ex,ey)*1.6
    face=np.interp(ey,[217,245,262,287,307,335,360,383],[54,39,34,50,65,74,78,86])
    rib=ramp(ex,face-9+stone2*.4,face+3.5)*ramp(ex,88,80)*ramp(ey,216,239)*ramp(ey,379,341)
    bench=np.interp(ey,[217,246,267,281,298,310,348],[160,185,200,211,229,238,273])
    peak=bench+stone2+.28*(ex-face)
    # The castle sits beyond this shoulder. The bench descends before
    # reaching the river, opening a notch over the outpost's north lane.
    limit=150.+.313*(ey-33)+stone2*.67
    notch=ramp(ex,57,69)*ramp(ey,261,286)
    peak+=notch*np.minimum(0,limit-peak)
    H[east]+=rib*np.maximum(0,peak-H[east])
    # Cut a crescent into the near side of the high bank. Leave a wooded
    # shelf in front of the larger rampart to separate its silhouette.
    notch2=ramp(ey,219,233)*ramp(ey,298,274)*ramp(ex,41,53)*ramp(ex,86,77)
    H[east]+=notch2*np.minimum(0,183+.197*(ey-220)+stone2-H[east])
    outlying=np.s_[901:989,1035:1063]
    j,i=np.mgrid[outlying]
    for k in (49,50,51,78):
        a,b,z,w,v=lots[k][:5]
        delta=np.maximum(abs((i-1008)/1.008-a)-w*.5,abs((1008-j)/1.008-b)-v*.5)
        H[outlying]+=ramp(delta,2.3,-.2)*(z-.058-H[outlying])
    bank={}
    exec(compile(Path(__file__).with_name('chasm.py').read_text(),'chasm.py','exec'),bank)
    eastside,walk=bank['chasm'](H,road)
    src=Path(__file__).with_name('pass_ground.py')
    exec(compile(src.read_text(),str(src),'exec'),bank)
    gorge_data=bank['mountain_pass'](H,road)
    src=Path(__file__).with_name('citadel_ground.py')
    exec(compile(src.read_text(),str(src),'exec'),bank)
    before=H.copy()
    citadel_data=bank['citadel'](H,road)
    # pass_meshes.py lays out the older crags against these pre-citadel heights.
    rows,cols=citadel_data[0]
    np.savez(out/'CitadelBase.npz',heights=np.rint(before[rows,cols]*65536/1100).astype('<u2'),
             rows=[rows.start,rows.stop],cols=[cols.start,cols.stop])
    mask=ramp(Y,-39,-32)*ramp(Y,73,68)*ramp(dist,8,6.5)
    return dict(profile=profile,lots=lots,flights=flights,gate=[gx,gy,gz,angle],exitroad=exitroad),[
        (eastside,walk,1.),gorge_data,(part,mask,np.clip(1.-dist/6.,0,1)),(top,frac*ramp(abs(off),16,7),np.clip(1.-abs(off)/6.,0,1)),citadel_data]
def mark_village(trail,data):
    for part,mask,lane in data:
        trail[part]+=mask*(lane-trail[part])

if __name__=='__main__' and 'stage' not in globals():
    out=Path(__file__).resolve().parents[3]/'Saved/HighCitadel'
    old=out/'_Archive/BeforeVillage'
    site=json.loads((old/'site.json').read_text())
    H=np.fromfile(old/'HighCitadel.r16','<u2').reshape(2017,-1).astype('d')*1100/65536
    site['village'],mask_data=town(H,site['road'],site['plots'])
    def chunk(t,b):return struct.pack('>I',len(b))+t+b+struct.pack('>I',zlib.crc32(t+b))
    png=(old/'T_HighCitadel_Path.png').read_bytes()
    raw=np.frombuffer(zlib.decompress(png[41:-16]),'u1').reshape(2017,2018)
    assert not raw[:,0].any()
    trail=raw[:,1:].astype('d')/255
    mark_village(trail,mask_data)
    encoded=np.rint(H*65536/1100)
    encoded.astype('<u2').tofile(out/'HighCitadel.r16')
    for name,a,depth in [('T_HighCitadel_Path.png',np.rint(trail*255).astype('u1'),8),('HighCitadel.png',encoded.astype('>u2'),16)]:
        raw=b''.join(b'\0'+row.tobytes() for row in a)
        (out/name).write_bytes(png[:8]+chunk(b'IHDR',struct.pack('>IIBBBBB',2017,2017,depth,0,0,0,0))+chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b''))
    (out/'site.json').write_text(json.dumps(site))
    print('Village plots',len(site['plots']))
