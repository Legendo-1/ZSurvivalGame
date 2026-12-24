"""Measure projected route and gate landmarks on the 960 x 540 reference."""
import json, math
from pathlib import Path
out=Path(__file__).resolve().parents[3]/'Saved/HighCitadel'
def read(path):return json.loads(path.read_text(encoding='utf-8-sig'))
def measure(directory):
    cam=next(row for row in read(directory/'views.json') if row[0]=='06')
    _,x,y,z,az,pitch,fov=cam
    a,b,f=math.radians(az),math.radians(pitch),480/math.tan(math.radians(fov/2))
    def project(point):
        X,Y,Z=point[:3]
        right=(X-x)*math.cos(a)-(Y-y)*math.sin(a)
        north=(X-x)*math.sin(a)+(Y-y)*math.cos(a)
        up=(Z-z)*math.cos(b)-north*math.sin(b)
        depth=north*math.cos(b)+(Z-z)*math.sin(b)
        return 480+f*right/depth,270-f*up/depth
    line=[project(p) for p in read(directory/'site.json')['road'] if y+1<p[1]<=-46]
    road={}
    for row in (540,480,440,410,390,370):
        for (u,v),(r,s) in zip(line,line[1:]):
            if v>=row>=s and v>s:
                road[str(row)]=round(u+(r-u)*(row-v)/(s-v),1)
                break
    checks=read(directory/'checks.json')
    if (directory/'rivergate_lights.json').exists() and not checks.get('gate_survey',{}).get('GateCrown'):
        # The gatehouse of gate_meshes.py: the two lanterns nearest the camera, the upper
        # tower windows and the apex of the arch (gate frame turned 11 degrees).
        lights=read(directory/'rivergate_lights.json')
        lamps=[l['pos'] for l in lights if l['name'] in ('Lamp0','Lamp1')]
        windows=[[-8.329,-49.76,166.4],[6.314,-52.607,166.4]]
        yaw=11.
        peak=[-.782,-50.025,158.5]
    elif 'gate_survey' in checks:
        actors=checks['gate_survey']
        lamps=sorted(actors['Lantern'],key=lambda v:v[1])[:2]
        windows=sorted(actors['Window'],key=lambda v:-v[2])[:2]
        yaw=actors['GateCrown'][0][3]
        arch=sorted(actors['GateHood'],key=lambda v:-v[2])[:2]
        peak=[sum(v[i] for v in arch)*.5 for i in range(3)]
    else:
        # Original module centres from the saved pre-bend layout.
        lamps=[[-6.6,-74,141.96],[1.4,-74,141.96]]
        windows=[[-7.8,-50.93,163.33],[7.8,-50.93,163.33]]
        yaw=0
        peak=[0,-50.08,160.25]
    pairs=[project(p) for p in sorted(windows)+sorted(lamps)+[peak]]
    return {'road_centres':road,'gate_yaw_degrees':yaw,'landmarks':[[round(q,1) for q in pair] for pair in pairs]}
if __name__=='__main__':
    targets=[[509,107],[679,77],[363,357],[642,358],[602,190]]
    summary={'image_size':[960,540],'sequence':['left window','right window','left lamp','right lamp','arch crest'],
             'reference_points':targets,'before_turn':measure(out/'_Archive/BeforeBend'),
             'previous':measure(out/'_Archive/BeforeGorgeFinish'),'current':measure(out)}
    for key in ('before_turn','previous','current'):
        data=summary[key]
        data['mean_landmark_error_px']=round(sum(math.dist(p,q) for p,q in zip(data['landmarks'],targets))/len(targets),1)
    (out/'gate_survey.json').write_text(json.dumps(summary,indent=2))
    print(summary)
