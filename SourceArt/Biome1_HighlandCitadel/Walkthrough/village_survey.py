"""Check the protected heights, lot boundaries, stair approach, and walkthrough framing."""
import math,json,numpy as np
from pathlib import Path
out=Path(__file__).resolve().parents[3]/'Saved/HighCitadel'
previous=out/'_Archive/BeforeVillage'
def read(f):return json.loads(f.read_text())
def height(d):return np.fromfile(d/'HighCitadel.r16','<u2').reshape(2017,-1)
site=read(out/'site.json')
old=read(previous/'site.json')
cfg=site['village']
H=height(out);B=height(previous)
j,i=np.where(B!=H)
x,y=(i-1008)/1.008,(1008-j)/1.008
lower=(x>-27)&(x<51)&(y>-33)&(y<102)
cliff=(x>-159)&(x<18)&(y>217)&(y<390)
cliff|=(x>-171)&(x<12)&(y>346)&(y<560)
before=out/'_Archive/BeforePass'
M=height(before)
J,I=np.where(M!=H)
assert np.all((J>=417)&(J<737)&(I>=909)&(I<1280)), 'Unrelated terrain edits'
prior=read(before/'site.json')
assert site['plots']==prior['plots']
for test in (lambda p:p[1]<=277,lambda p:p[1]>=581):
    assert list(filter(test,site['road']))==list(filter(test,prior['road']))
def sample(x,y,H):return H[np.rint(1008-y*1.008).astype(int),np.rint(1008+x*1.008).astype(int)]*(1100/65536)
upper=((x>-40)&(x<118)&(y>101)&(y<290))|((x>26)&(x<88)&(y>216)&(y<379))
eastbank=(x>23)&(x<304)&(y>212)&(y<585)
assert np.max(sample(np.arange(79,92),450,H))<140.
assert sample(15.,412.,H)<266.4
# The chasm must stay below the bridge, while the snowy bank between
# the first two turns must remain connected to the mountainside.
grid_y,grid_x=np.mgrid[478:504:.5,121:140:.5]
bank_height=sample(grid_x,grid_y,H)
assert np.all(bank_height>272.+.38*(grid_y-478.)), 'Gap in the east slope'
for p,q in zip(site['road'],site['road'][1:]):
    if not 277<=p[1]<581 or p[:2]==[57,450]:continue
    a,b,c=np.linspace(p,q,100).T
    diff=sample(a,b,H)-c
    assert np.max(diff)<.51 and np.min(diff)>-.92,(p,np.min(diff),np.max(diff))
lots=cfg['lots']
mins=[];roofs=[]
for k,(a,b,z,w,d,h,r,t) in lots.items():
    for j,(u,v,c,s,e,_,_,_) in lots.items():
        if int(k)<=int(j):continue
        gap=max(abs(u-a)-(s+w)/2,abs(v-b)-(e+d)/2)
        mins.append((round(gap,3),k,j))
        def roof_box(width,depth,kit):
            return (width*.56,depth*.589) if kit==4 else (width*.589,depth*.56)
        w0,d0=roof_box(w,d,t)
        w1,d1=roof_box(s,e,lots[j][-1])
        roofs.append((round(max(abs(u-a)-w0-w1,abs(v-b)-d0-d1),3),k,j))
    assert site['plots'][int(k)-1][:3]==[a,b,z]
    for s in (-1,1):
        for side in (-1,1):
            assert sample(a+s*(w/2-.48),b+side*(d/2-.48),H)>z-4.42,(k,s,side)
assert min(mins)[0]>.85
assert min(roofs)[0]>.15,min(roofs)
for i,p in enumerate(old['plots'],1):
    if str(i) not in lots:assert site['plots'][i-1]==p
survey=dict(village_vertices=int(sum(lower)),ridge_vertices=int(sum(cliff)),plots=len(site['plots']),
            rebuilt=len(lots),minimum_wall_gap_m=min(mins),minimum_roof_gap_m=min(roofs),east_bank_vertices=int(eastbank.sum()),protected_summit_from_m=581,upper_vertices=int(sum(upper)))
flights=cfg['flights']
# Sweep the lane edges past the rectangular pier caps at each inside turn.
p=np.array(cfg['profile'])
points = np.concatenate([np.linspace(a[:2],b[:2],101) for a,b in zip(p,p[1:]) if a[1]>=63])
posts=[row[:4] for row in flights]+[(np.array(a[:4])+b[:4])*.5 for a,b in zip(flights,flights[1:]) if b[4]>10]
clearance=[]
for x,y,z,w in posts:
    for side in (-1,1):
        path=points+[side*1.5,0]
        dist=np.maximum(0,np.abs(path-[x+side*(w+.19),y])-.39)
        clearance.append((round(float(np.min(np.linalg.norm(dist,axis=1))-.42),3),y,side))
survey['minimum_stair_post_clearance_m']=min(clearance)[0]
assert survey['minimum_stair_post_clearance_m']>0,sorted(clearance)[:3]

survey['steps']=[dict(count=b[4],rise_cm=round(100*(b[2]-a[2])/b[4],2),
                      run_cm=round(100*(b[1]-a[1])/b[4],2)) for a,b in zip(flights,flights[1:]) if b[4]]
assert max(s['rise_cm'] for s in survey['steps'])<=18
views={r[0]:r[1:] for r in read(out/'views.json')}
for k in ('07','08','09','10','11','12','13','14','15'):
    x,y,z,a,b,fov=views[k]
    a,b,c=np.deg2rad([a,b,fov/2])
    f=576/math.tan(c)
    def project(u,v,w):
        right=(u-x)*math.cos(a)-(v-y)*math.sin(a)
        ahead=(u-x)*math.sin(a)+(v-y)*math.cos(a)
        up=(w-z)*math.cos(b)-ahead*math.sin(b)
        depth=(w-z)*math.sin(b)+ahead*math.cos(b)
        return [round(576+f*right/depth),round(324-f*up/depth)]
    if k in ('13','14'):
        survey[k]=dict(tower=project(57,450,300.8), bridge=project(57,450,274),
                       upper_pool=project(17.73,410.65,266.08), east_gate=project(105.4,450,285.13))
        continue
    if k=='15':
        survey[k]=dict(stair=project(116.56,464,274.52),bend=project(114.58,485.3,281.8),
                       cathedral_spire=project(194,727,483))
        continue
    if k=='10':
        survey[k]=dict(fire=project(10.363,38.812,159.52),cathedral_spire=project(194,727,483))
        continue
    if k=='11':
        survey[k]=dict(first_step=project(-2.46,69.5,162.21),landing=project(-2.46,72.4,163.4))
        continue
    if k=='12':
        survey[k]=dict(stair=project(3.68,203.3,202.18),tower=project(57,450,300.8),bridge=project(57,450,274),falls=project(31,400,266.3),east_gate=project(105.4,450,285.13))
        continue
    survey[k]=dict(floor=project(0,56.6,162),crown=project(0,56.6,169.11),
                   roof=[project(xi,55.7,178.32) for xi in (-6.74,6.74)])
    survey[k]['cathedral_spire']=project(194,727,483)
    if k=='09':survey[k]['fire']=project(10.363,38.812,159.52)
# Hand-picked image landmarks. The paintings have different resolutions.
# These positions compare composition only. They cannot detect occlusion.
import csv
landmarks=[('07','cathedral_spire',852,97),('10','cathedral_spire',934,22),
           ('10','fire',532,548),('11','first_step',459,656),
           ('12','stair',390,700),('12','tower',908,156),('12','falls',825,230),('12','east_gate',1030,196),
           ('13','tower',870,173),('13','bridge',870,303),('13','upper_pool',601,337),('13','east_gate',1019,274),
           ('14','tower',713,43),('14','bridge',713,329),('14','upper_pool',382,341),('14','east_gate',1015,274),
           ('15','stair',947,573),('15','bend',680,390)]
with (out/'VillageFraming.csv').open('w',newline='',encoding='utf-8-sig') as f:
    writer=csv.writer(f)
    writer.writerow(('View','Landmark','Painting X at 1152','Painting Y at 648','Projected X','Projected Y',
                     'Horizontal offset (px)','Vertical offset (px)'))
    for k,part,px,py in landmarks:
        w,h=(1376,768) if k in ('10','13') else (1344,756)
        x,y=round(1152*px/w),round(648*py/h)
        u,v=survey[k][part]
        writer.writerow((k,part,x,y,u,v,u-x,v-y))
with (out/'LowerVillagePlots.csv').open('w',newline='',encoding='utf-8-sig') as f:
    writer=csv.writer(f)
    writer.writerow(('Outliner actor','UE X (cm)','UE Y (cm)','Ground Z (cm)','Wall width (m)','Wall depth (m)','Approx. ridge above grade (m)','Greybox mesh','UE yaw (degrees)'))
    for k in sorted(lots,key=int):
        x,y,z,w,d,h,r,kit=lots[k]
        writer.writerow(('HCW_House_%02d_Shell'%int(k),round(100*x),round(-100*y),round(100*z),w,d,round(h+r,2),'SM_V_Plot'+str(kit),180 if k=='2' else 0))
(out/'VillagePlots.csv').write_bytes((out/'LowerVillagePlots.csv').read_bytes())
print(survey)
(out/'village_survey.json').write_text(json.dumps(survey,indent=1))
