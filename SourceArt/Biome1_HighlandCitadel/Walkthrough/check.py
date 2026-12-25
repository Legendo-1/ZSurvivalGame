loaded=actors.get_all_level_actors()
labels=[a.get_actor_label() for a in loaded]
proxies=[a for a in loaded if isinstance(a,u.LandscapeStreamingProxy)]
report=dict(proxies=len(proxies),nonspatial=sum(not a.get_editor_property('is_spatially_loaded') for a in proxies),
    cameras=sum(s.startswith('HCW_View_') for s in labels),houses=len(site['plots']),blocks=sum(isinstance(a,u.StaticMeshActor) for a in loaded),
    player_starts=sum(isinstance(a,u.PlayerStart) for a in loaded))
report['directional_lights']={a.get_actor_label():a.get_component_by_class(u.DirectionalLightComponent).get_editor_property('forward_shading_priority') for a in loaded if isinstance(a,u.DirectionalLight)}
# One sun (realism Step 1): the rig's HC_Sun; the old lights are hidden until they are deleted.
report['visible_suns']=sorted(a.get_actor_label() for a in loaded if isinstance(a,u.DirectionalLight) and a.get_component_by_class(u.DirectionalLightComponent).is_visible())
report['stage_meshes']=[s for s in site['meshes'] if 'HCW_'+s in labels]
if 'HCW_ValleyCanopy' in labels:
    canopy,=[a for a in loaded if a.get_actor_label()=='HCW_ValleyCanopy']
    scale=canopy.get_actor_scale3d()
    report['valley_sky_radius_m']=[scale.x/2,scale.y/2,scale.z/2]
    report['gate_actors']=sum(str(a.get_folder_path())=='HighCitadel/River Gate' for a in loaded)
    def gate_points(part):
        result=[]
        for actor,label in zip(loaded,labels):
            if label.startswith('HCW_'+part+'_') and str(actor.get_folder_path())=='HighCitadel/River Gate':
                loc=actor.get_actor_location()
                result.append([round(loc.x/100,4),round(-loc.y/100,4),round(loc.z/100,4),
                               round(actor.get_actor_rotation().yaw,3)])
        return result
    report['gate_survey']={part:gate_points(part) for part in ['Lantern','Window','GateTower','GateCrown','GateHood','BridgeSpanRing']}
report['camera_offsets_cm']={}
report['camera_angle_errors_deg']={}
for k,x,y,z,az,pitch,fov in json.loads((out/'views.json').read_text()):
    view,=[a for a in loaded if a.get_actor_label()=='HCW_View_'+k]
    loc=view.get_actor_location()
    report['camera_offsets_cm'][k]=round(math.dist((loc.x,loc.y,loc.z),(x*100,-y*100,z*100)),3)
    rot=view.get_actor_rotation()
    report['camera_angle_errors_deg'][k]=round(max(abs((rot.yaw-az+90+180)%360-180),
        abs(rot.pitch-pitch),abs(view.camera_component.get_editor_property('field_of_view')-fov)),4)
shore_lods={}
for a in proxies:
    for c in a.get_components_by_class(u.LandscapeComponent):
        center=u.SystemLibrary.get_component_bounds(c)[0]
        if -41000<center.x<12000 and 48500<center.y<105000:
            lod=str(c.get_editor_property('forced_lod'))
            shore_lods[lod]=shore_lods.get(lod,0)+1
report['shore_lods']=shore_lods
report['terrain_renderer']={
   'nanite_tiles':sum(bool(a.get_editor_property('enable_nanite')) for a in proxies),
   'built_components':sum(1 for a in proxies for c in a.get_components_by_class(u.StaticMeshComponent)
                           if 'Nanite' in c.get_class().get_name() and c.get_editor_property('static_mesh')),
   'shadow_tiles':sum(bool(c.get_editor_property('cast_shadow')) for a in proxies for c in a.get_components_by_class(u.LandscapeComponent))}
log(('Terrain renderer',report['terrain_renderer']))
if report['terrain_renderer']['nanite_tiles']:
    assert report['terrain_renderer']['built_components']>=len(proxies)
atlas=u.load_asset(assets+'/T_LochRelief')
if atlas:
    report['reflection_data']={
        'compression':str(atlas.get_editor_property('compression_settings')),
        'srgb':atlas.get_editor_property('srgb'),
        'resident':atlas.get_editor_property('never_stream')}
log(report)
u.HCCheckpointLib.finish_ground_rendering()
for actor in loaded:
    if actor.get_actor_label().startswith(('HCW_Outpost','HCW_House_01_Shell','HCW_CoveredLane')):
        component=actor.static_mesh_component
        obj=component.get_editor_property('static_mesh')
        collision=obj.get_editor_property('body_setup')
        log(('Collision',actor.get_actor_label(),str(component.get_collision_profile_name()),
             str(component.get_collision_enabled()),str(collision.get_editor_property('collision_trace_flag')) if collision else 'none'))
def trace(x,y,z):
    hit=u.SystemLibrary.line_trace_single(world,vec(x,y,z+2.2),vec(x,y,z-3),u.TraceTypeQuery.ECC_VISIBILITY,True,[],u.DrawDebugTrace.NONE,True)
    t=hit.to_tuple() if hit else None
    return (t[4].z/100,t[9].get_actor_label() if t[9] else '') if t and t[0] else (None,'')
if 'SM_GorgeRiver' in site['meshes']:
    import ast
    definitions=ast.parse((here/'valley.py').read_text(encoding='utf-8-sig'))
    river=next(ast.literal_eval(node.value) for node in definitions.body
               if isinstance(node,ast.Assign) and getattr(node.targets[0],'id','')=='channel')
    depths=[];missed=[]
    for start,end in zip(river,river[1:]):
        if start[1]<-32:continue
        for i in range(int(end[1]-start[1])):
            t=(i+.5)/(end[1]-start[1])
            x,y,z=[a+(b-a)*t for a,b in zip(start,end)]
            ground_z,owner=trace(x,y,z-2)
            if ground_z is None:ground_z,owner=trace(x+.02,y,z-2)
            if ground_z is None or ground_z>=z:missed.append([x,y,z,ground_z,owner])
            else:depths.append(z-ground_z)
    report['upstream_bed']=dict(samples=len(depths)+len(missed),issues=missed,
        minimum_m=round(min(depths),2) if depths else None,maximum_m=round(max(depths),2) if depths else None)
    log(('Riverbed',len(depths),len(missed),missed[:2]))
bad=[];length=0;checks=0;prev=None;retries=[];obstructions=[]
risers=set()
for i,(a,b) in enumerate(zip(site['road'],site['road'][1:])):
    dist=math.dist(a,b)
    length+=dist
    n=math.ceil(dist/.35)
    for j in range(n):
        x,y,z=[c+(e-c)*j/n for c,e in zip(a,b)]
        # Step 4c: the way ends at the closed door of the cloister (cloister.py); the throne hall behind it is a map of its own.
        if 'cloister' in STEP4_PLANS and x>230 and y>702.6:continue
        floor,label=trace(x,y,z)
        if label=='HCW_LanternStairs' and floor is not None:
            risers.add(round(floor,1))
        if floor is None:
            # Retest both sides of a Landscape triangle seam.
            left,_=trace(x-.015,y,z);right,_=trace(x+.015,y,z)
            if left is None or right is None:
                left,_=trace(x,y-.015,z);right,_=trace(x,y+.015,z)
            if left is not None and right is not None and abs(left-right)<.05:
                floor=(left+right)/2
                retries.append([i,x,y,left,right])
        if j%3==0:
            hit=u.SystemLibrary.capsule_trace_single(world,vec(x,y,z+1.23),vec(x,y,z+1.25),
                42.,73.,u.TraceTypeQuery.ECC_VISIBILITY,False,[],u.DrawDebugTrace.NONE,True)
            t=hit.to_tuple() if hit else None
            if t and t[0]:obstructions.append([i,x,y,z,t[9].get_actor_label() if t[9] else ''])
        checks+=1
        if floor is None or abs(floor-z)>.55 or (prev is not None and abs(floor-prev)>.435):
            bad.append([i,round(x,2),round(y,2),round(z,2),floor,prev,label])
        prev=floor
spur=[]
gx,gy,gz,az=site['village']['gate']
angle=math.radians(az)
last=None
landings=[]
for j in range(65):
    r=-3.6+8.2*max(0,j-24)/40
    x=gx+math.sin(angle)*r
    y=gy+math.cos(angle)*r
    if j<24:
        x*=j/24
        y-=1.07*(1-j/24)
    floor,label=trace(x,y,gz)
    if j>=24 and j%4==0:log(('Hearth trace',j,x,y,floor,label))
    if floor is None or abs(floor-gz)>1.64 or (last is not None and abs(last-floor)>.4):
        spur.append([x,y,floor,label,last])
    if floor is not None:
        last=floor
        if label=='HCW_Outpost':landings.append(round(floor,2))
        hit=u.SystemLibrary.capsule_trace_single(world,vec(x,y,floor+1.14),vec(x,y,floor+1.16),
            42.,94.,u.TraceTypeQuery.ECC_VISIBILITY,False,[],u.DrawDebugTrace.NONE,True)
        t=hit.to_tuple() if hit else None
        if t and t[0]:spur.append([x,y,floor,t[9].get_actor_label() if t[9] else ''])
report['outpost_samples']=65
report['gallery_stairs']=dict(levels_m=sorted(risers),count=len(risers))
log(('Gallery stair levels',len(risers),sorted(risers)[:5],sorted(risers)[-5:]))
report['outpost_surfaces_m']=sorted(set(landings))
log(('Hearth floor',len(landings),report['outpost_surfaces_m'],spur[:2]))
# Trace the real crossing tower from the two intended landmarks. Render-only
# components are checked separately by the two visibility captures.
report['cathedral_traces']={}
for k,x,y,z,*_ in json.loads((out/'views.json').read_text()):
    if k not in ('07','10'):continue
    samples=[]
    for target in [(194,727,410),(194,727,427),(194,727,461),(182,672,386),(206,672,386)]:
        hit=u.SystemLibrary.line_trace_single(world,vec(x,y,z),vec(*target),u.TraceTypeQuery.ECC_VISIBILITY,True,[],u.DrawDebugTrace.NONE,True)
        t=hit.to_tuple() if hit else None
        samples.append(t[9].get_actor_label() if t and t[0] and t[9] else 'clear')
    report['cathedral_traces'][k]=samples
    log(('Cathedral traces',k,samples))
report['village_lots']=len([s for s in labels if s.startswith('HCW_House_') and s.endswith('_Shell')])
step4_plan=STEP4_ACTORS
locations=[]
for num,(x,y,z,w,d,h,r,kit) in site['village']['lots'].items():
    label='HCW_House_%02d_Shell'%int(num)
    house,=[a for a in loaded if a.get_actor_label()==label]
    p=house.get_actor_location()
    scale=house.get_actor_scale3d()
    locations.append(math.dist((p.x,p.y,p.z),(x*100,-y*100,z*100)))
    # Step 4 houses have their plan in step4_*.json; the older kits are 9 x 11 m.
    plan=step4_plan.get(label[4:],{}).get('plan',(9,11))
    assert abs(scale.x*plan[0]-w)<.01 and abs(scale.y*plan[1]-d)<.01,label
report['max_plot_offset_cm']=max(locations)
assert report['max_plot_offset_cm']<1.
plot_numbers={int(s.split('_')[2]) for s in labels if s.startswith('HCW_House_') and '_Base_' not in s}
assert plot_numbers==set(range(1,1+len(site['plots']))),plot_numbers
report.update(samples=checks,route_m=round(length,2),issues=bad,seam_retests=retries,clearance=obstructions,
              outpost_issues=spur,house_bodies=len(plot_numbers),
              tall_foundations=[s.get_actor_label() for s in loaded if '_Base_' in s.get_actor_label() and s.get_actor_scale3d().z>30])
if 'SM_GorgeRiver' in site['meshes']:
    # Test a character at both edges of a three metre lane, including the arch.
    sides=dict(offset_m=1.08,radius_m=.42,samples=0,issues=[])
    for a,b in zip(site['road'],site['road'][1:]):
        if not -412<=a[1]<-33:continue
        dx,dy=b[0]-a[0],b[1]-a[1]
        length_xy=math.hypot(dx,dy)
        n=math.ceil(length_xy/.75)
        for j in range(n):
            x,y,z=[s+(e-s)*j/n for s,e in zip(a,b)]
            for off in [-1.08,1.08]:
                u0=x+off*dy/length_xy
                v0=y-off*dx/length_xy
                sides['samples']+=1
                floor,label=trace(u0,v0,z)
                if floor is None:
                    floor,label=trace(u0+.015,v0,z)
                if floor is None or abs(floor-z)>.55:
                    sides['issues'].append(['grade',u0,v0,z,floor,label])
                    continue
                hit=u.SystemLibrary.capsule_trace_single(world,vec(u0,v0,floor+1.14),vec(u0,v0,floor+1.16),
                    42.,94.,u.TraceTypeQuery.ECC_VISIBILITY,False,[],u.DrawDebugTrace.NONE,True)
                t=hit.to_tuple() if hit else None
                if t and t[0]:sides['issues'].append(['clearance',u0,v0,z,t[9].get_actor_label() if t[9] else ''])
    report['gorge_lane']=sides
    log(('Gorge lane',sides['samples'],len(sides['issues']),sides['issues'][:2]))
    lane=dict(samples=0,issues=[])
    for a,b in zip(site['village']['profile'],site['village']['profile'][1:]):
        n=math.ceil(math.dist(a,b)/.55)
        for j in range(n):
            for off in (-1.5,1.5):
                x,y,z=[s+(e-s)*j/n for s,e in zip(a,b)]
                x+=off
                floor,label=trace(x,y,z)
                lane['samples']+=1
                if floor is None or abs(floor-z)>.55:
                    lane['issues'].append([x,y,floor,label])
                    continue
                hit=u.SystemLibrary.capsule_trace_single(world,vec(x,y,floor+1.14),vec(x,y,floor+1.16),
                    42.,94.,u.TraceTypeQuery.ECC_VISIBILITY,False,[],u.DrawDebugTrace.NONE,True)
                t=hit.to_tuple() if hit else None
                if t and t[0]:lane['issues'].append([x,y,floor,t[9].get_actor_label() if t[9] else ''])
    report['village_lane']=lane
    # Sample each tread as well as the landings to catch interference at a skew corner.
    terrace=dict(steps=0,samples=0,issues=[])
    for a,b in zip(site['village']['flights'],site['village']['flights'][1:]):
        n=b[4] or 8
        terrace['steps']+=b[4]
        for i in range(n):
            x,y=[v+(w-v)*(i+.5)/n for v,w in zip(a[:2],b[:2])]
            expected=a[2]+(b[2]-a[2])*(i+1)/n+.034
            for dx in [-1.25,0,1.25]:
                t,label=trace(x+dx,y,expected)
                terrace['samples']+=1
                if label!='HCW_LanternStairs' or t is None or abs(t-expected)>.03:
                    terrace['issues'].append([x+dx,y,expected,t,label])
    report['terrace']=terrace
    if 'exitroad' in site['village']:
        stairs=dict(steps=0,samples=0,issues=[])
        for lo,hi,n in [(104,126,56),(136,158,56),(169,190,56),(203.3,205.6,6)]:
            a,b=[next(p for p in site['road'] if p[1]==y) for y in (lo,hi)]
            stairs['steps']+=n
            for j in range(n):
                x,y=[v+(w-v)*(j+.5)/n for v,w in zip(a[:2],b[:2])]
                z=a[2]+(b[2]-a[2])*(j+1)/n+.045
                for delta in (-1.39,0,1.39):
                    floor,label=trace(x+delta,y,z)
                    stairs['samples']+=1
                    if not floor or abs(floor-z)>.029 or label!='HCW_UpperStreet':
                        stairs['issues'].append((x+delta,y,z,floor,label))
        report['upper_stairs']=stairs
        log(('Upper stairs',stairs['steps'],len(stairs['issues']),stairs['issues'][:3]))
        exterior=dict(samples=0,issues=[])
        for a,b in zip(site['road'],site['road'][1:]):
            if not 104<=a[1]<277:continue
            for j in range(math.ceil((b[1]-a[1])*2)):
                x,y,z=[c+(d-c)*(j+.5)/math.ceil((b[1]-a[1])*2) for c,d in zip(a,b)]
                for off in (-1.12,1.12):
                    floor,label=trace(x+off,y,z)
                    exterior['samples']+=1
                    if not floor or abs(floor-z)>.49:
                        exterior['issues'].append((x+off,y,z,floor,label))
                        continue
                    hit=u.SystemLibrary.capsule_trace_single(world,vec(x+off,y,floor+1.12),vec(x+off,y,floor+1.13),
                        42.,93.,u.TraceTypeQuery.ECC_VISIBILITY,False,[],u.DrawDebugTrace.NONE,True)
                    t=hit.to_tuple() if hit else None
                    if t and t[0]:exterior['issues'].append((x+off,y,z,t[9].get_actor_label() if t[9] else ''))
        report['upper_lane']=exterior
        # Check both sides of the crossing, the east gate and the uphill
        # turns. The mountain has to carry the full width of the trail.
        west_ledge=dict(samples=0,issues=[],approach_m=0)
        crossing=dict(samples=0,issues=[],deck_m=0,ascent_m=0)
        for a,b in zip(site['road'],site['road'][1:]):
            if not 277<=a[1]<581:continue
            section=west_ledge if a[1]<450 else crossing
            dx,dy=b[0]-a[0],b[1]-a[1]
            dist=math.hypot(dx,dy)
            section['approach_m' if a[1]<450 else 'deck_m' if a[1]==b[1] else 'ascent_m']+=math.dist(a,b)
            n=math.ceil(dist/.45)
            for j in range(n):
                u0,v0,z=[c+(d-c)*(j+.5)/n for c,d in zip(a,b)]
                for side in (-1.03,1.03):
                    x,y=u0+side*dy/dist,v0-side*dx/dist
                    floor,label=trace(x,y,z)
                    if floor is None:floor,label=trace(x+.014,y,z)
                    section['samples']+=1
                    if floor is None or abs(floor-z)>.55:
                        section['issues'].append(('grade',x,y,z,floor,label))
                        continue
                    hit=u.SystemLibrary.capsule_trace_single(world,vec(x,y,floor+1.16),vec(x,y,floor+1.17),
                        42.,94.,u.TraceTypeQuery.ECC_VISIBILITY,False,[],u.DrawDebugTrace.NONE,True)
                    t=hit.to_tuple() if hit else None
                    if t and t[0]:section['issues'].append(('blocked',x,y,t[9].get_actor_label() if t[9] else ''))
        report['west_ledge']=west_ledge
        log(('West approach',west_ledge['samples'],len(west_ledge['issues']),west_ledge['issues'][:3]))
        report['mountain_crossing']=crossing
        log(('Mountain route',crossing['samples'],len(crossing['issues']),crossing['issues'][:3]))
        # The citadel: chasm bridge, gate stair, gate passage, porch and its stair to the
        # upper terrace. Same trail width as the mountain route, plus even risers.
        citadel=dict(samples=0,issues=[],risers=[])
        for a,b in zip(site['road'],site['road'][1:]):
            if not 581<=a[1]<673:continue
            dx,dy=b[0]-a[0],b[1]-a[1]
            dist=math.hypot(dx,dy)
            n=math.ceil(dist/.45)
            for j in range(n):
                u0,v0,z=[c+(d-c)*(j+.5)/n for c,d in zip(a,b)]
                for side in (-1.03,1.03):
                    x,y=u0+side*dy/dist,v0-side*dx/dist
                    floor,label=trace(x,y,z)
                    if floor is None:floor,label=trace(x+.014,y,z)
                    citadel['samples']+=1
                    if floor is None or abs(floor-z)>.55:
                        citadel['issues'].append(('grade',x,y,z,floor,label))
                        continue
                    # The capsule starts .37 m up so the riser ahead of a tread does not count;
                    # headroom is still tested to 2.1 m.
                    lift=.15
                    hit=u.SystemLibrary.capsule_trace_single(world,vec(x,y,floor+1.16+lift),vec(x,y,floor+1.17+lift),
                        42.,94.-lift*100,u.TraceTypeQuery.ECC_VISIBILITY,False,[],u.DrawDebugTrace.NONE,True)
                    t=hit.to_tuple() if hit else None
                    if t and t[0]:citadel['issues'].append(('blocked',x,y,t[9].get_actor_label() if t[9] else ''))
            if abs(b[2]-a[2])>1.:
                levels=[]
                n=math.ceil(dist/.04)
                for j in range(n+1):
                    floor,_=trace(*[c+(d-c)*j/n for c,d in zip(a,b)])
                    if floor is not None:levels.append(floor)
                steps=[q-p for p,q in zip(levels,levels[1:]) if abs(q-p)>.08]
                citadel['risers'].append([a[:2],len(steps),round(min(steps),3) if steps else None,round(max(steps),3) if steps else None])
                if not steps or max(steps)>.3 or min(steps)<.12:citadel['issues'].append(('risers',a,b,len(steps)))
        report['citadel_route']=citadel
        log(('Citadel route',citadel['samples'],len(citadel['issues']),citadel['issues'][:3],citadel['risers']))
        # Test the bank between stair runs as well as the actual paving.
        # A continuous road alone cannot catch a gorge extending under a turn.
        shoulder=dict(samples=0,issues=[],minimum_m=999.,maximum_m=0.)
        for yy in range(478,504,2):
            for xx in range(121,140,2):
                start=vec(xx+.13,yy+.17,308.)
                end=vec(xx+.13,yy+.17,108.)
                hit=u.SystemLibrary.line_trace_single(world,start,end,u.TraceTypeQuery.ECC_VISIBILITY,
                    True,[],u.DrawDebugTrace.NONE,True)
                t=hit.to_tuple() if hit else None
                h=t[4].z*.01 if t and t[0] else 0.
                shoulder['samples']+=1
                shoulder['minimum_m']=min(shoulder['minimum_m'],h)
                shoulder['maximum_m']=max(shoulder['maximum_m'],h)
                if h<272.+.38*(yy-478):shoulder['issues'].append([xx,yy,h])
        report['east_bank']=shoulder
        log(('East bank',shoulder['samples'],len(shoulder['issues']),shoulder['issues'][:3]))
        # A sightline through the notch has to continue beyond the bridge.
        # Test solid geometry here and inspect fog, spray and pines in the captures.
        view12=next(p for p in json.loads((out/'views.json').read_text()) if p[0]=='12')
        eye12=view12[1:4]
        ray_factor=(508.-eye12[1])/(450.-eye12[1])
        through=[]
        for tx in (80.,84.,88.,92.):
            for tz in (204.,220.,238.):
                end=[v+ray_factor*(target-v) for v,target in zip(eye12,[tx,450.,tz])]
                hit=u.SystemLibrary.line_trace_single(world,vec(*eye12),vec(*end),u.TraceTypeQuery.ECC_VISIBILITY,True,[],u.DrawDebugTrace.NONE,True)
                t=hit.to_tuple() if hit else None
                if not t or not t[0]:through.append([tx,tz])
        report['under_bridge_sightlines']=dict(attempted=12,clear=len(through),targets=through,end_north_m=508)
        log(('View through bridge',len(through)))
        # Walk out of the uphill opening and turn back into the market.
        north=dict(samples=0,issues=[])
        path=[(gx+math.cos(angle)*a+math.sin(angle)*7.04,gy-math.sin(angle)*a+math.cos(angle)*7.04)
              for a in (.12,-4.65)]+[(11.21,43.),(9.32,41.63),(4.11,41.63),(1.,41.52)]
        prev=None
        for a,b in zip(path,path[1:]):
            count=math.ceil(math.dist(a,b)/.125)
            for j in range(count):
                x,y=[p+(q-p)*j/count for p,q in zip(a,b)]
                floor,label=trace(x,y,158.88)
                north['samples']+=1
                if floor is None or (prev is not None and abs(floor-prev)>.36):
                    north['issues'].append((x,y,floor,prev,label))
                if floor is None:continue
                prev=floor
                hit=u.SystemLibrary.capsule_trace_single(world,vec(x,y,floor+1.14),vec(x,y,floor+1.15),
                    42.,94.,u.TraceTypeQuery.ECC_VISIBILITY,False,[],u.DrawDebugTrace.NONE,True)
                t=hit.to_tuple() if hit else None
                if t and t[0]:north['issues'].append((x,y,floor,t[9].get_actor_label() if t[9] else ''))
        report['north_exit']=north
        log(('Outpost exit',north['samples'],len(north['issues']),north['issues'][:3]))
        log(('Upper lane',exterior['samples'],len(exterior['issues']),exterior['issues'][:3]))
    log(('Terrace',terrace['steps'],terrace['samples'],len(terrace['issues']),terrace['issues'][:3]))
    log(('Village lane',lane['samples'],len(lane['issues']),lane['issues'][:3],spur[:3]))
log(('Clearance',len(obstructions),obstructions[:3]))
log(('Route',checks,len(bad),bad[:4]))
(out/'checks.json').write_text(json.dumps(report,indent=1))
dest=out/'Views';dest.mkdir(exist_ok=True)
cam=actors.spawn_actor_from_class(u.SceneCapture2D,u.Vector(0,0,150000),transient=True)
comp=cam.get_component_by_class(u.SceneCaptureComponent2D)
prop(comp,'capture_every_frame',False)
prop(comp,'capture_on_movement',False)
prop(comp,'capture_source',u.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
# The captures show the map's own post-process volumes, auto exposure and bloom, with no overrides
# (realism rule 5, Specs/STEP1_LIGHTING_RIG.md). The view state persists so that the eye adaptation
# settles. Lumen does not run in this scene capture: the 21 views use the viewport (viewport_shot).
prop(comp,'always_persist_rendering_state',True)
VIEW_FRAMES=int(os.environ.get('HC_CAPTURE_FRAMES','32'))
# The 21 views go through the level viewport (the game renderer, with Lumen); HC_VIEW_METHOD=scene
# uses the scene capture, which runs without Lumen GI and reflections here.
VIEW_METHOD=os.environ.get('HC_VIEW_METHOD','viewport')
VIEWPORT_FRAMES=int(os.environ.get('HC_VIEWPORT_FRAMES','96'))
u.HCCheckpointLib.finish_ground_rendering()
target=u.RenderingLibrary.create_render_target2d(world,1152,648,u.TextureRenderTargetFormat.RTF_RGBA8)
prop(comp,'texture_target',target)
assert len(proxies)==256 and report['cameras']==21 and report['player_starts']==2,report      # the lake shore, and behind the door to the throne hall
exec(compile((here/'travel_doors.py').read_text(encoding='utf-8'),'travel_doors.py','exec'),globals());check_travel('biome')
assert report['house_bodies']==len(site['plots']) and len(report['tall_foundations'])==2,report
assert not (bad or obstructions or spur or lane['issues'] or sides['issues'] or missed), 'Route checks failed. See Saved/HighCitadel/checks.json'
assert len(landings)>18,'Outpost stairs or hearth floor lack collision'
assert not terrace['issues'] and terrace['steps']==56
if 'upper_lane' in report:
    assert 'HCW_MountainGate' in labels and 'HCW_EasternWall' in labels
    assert len(through)>=9,through
    assert not report['east_bank']['issues'],report['east_bank']['issues'][:4]
    assert west_ledge['samples']>750 and not west_ledge['issues'],west_ledge['issues'][:5]
    assert crossing['samples']>1000 and not crossing['issues'],crossing['issues'][:5]
    assert not report['upper_lane']['issues'] and not report['upper_stairs']['issues'] and not report['north_exit']['issues']
assert report['visible_suns']==['HC_Sun'] and report['directional_lights'].get('HC_Sun')==1,report['visible_suns']
assert [s for s in report['stage_meshes'] if s not in REPLACED]==[s for s in site['meshes'] if s not in REPLACED and not step4_owns(s)]
assert max(report['camera_offsets_cm'].values())<1.
assert max(report['camera_angle_errors_deg'].values())<.01

# Nanite needs separate rendered frames to request and install the visible pages.
def capture_views():
    # The sky light captures the scene once (real-time capture off). Recapture it now that every
    # actor, shader and texture is in, as the game does once streaming has settled.
    for a in actors.get_all_level_actors():
        for c in a.get_components_by_class(u.SkyLightComponent):
            if c.is_visible():c.recapture_sky();log(('Sky recapture',a.get_actor_label()))
    for _ in range(4):yield
    for k,x,y,z,az,pitch,fov in json.loads((out/'views.json').read_text()):
        if VIEW_METHOD=='viewport':
            yield from viewport_shot(k,x,y,z,az,pitch,fov,dest,VIEWPORT_FRAMES)
            log(('Rendered',k,'viewport'))
            continue
        prop(comp,'fov_angle',float(fov))
        cam.set_actor_location_and_rotation(vec(x,y,z),u.Rotator(pitch=pitch,yaw=az-90),False,True)
        for _ in range(VIEW_FRAMES):
            comp.capture_scene()
            yield
        u.HCCheckpointLib.finish_ground_rendering()
        comp.capture_scene()
        yield
        u.RenderingLibrary.export_render_target(world,target,str(dest),k+'.png')
        log(('Rendered',k))
    viewport_done()
    # Additional eye-height captures on the crossing itself. These are
    # temporary captures, independent of the 21 placed composition cameras.
    if 'HCW_MountainGate' in labels:
        crossing_out=out/'Crossing'
        crossing_out.mkdir(exist_ok=True)
        for title,x,y,z,az,pitch in [
                ('00a_West',14.18,326.,249.4,-5.,5.),
                ('00b_Falls',8.2,364.,261.65,22.,4.),
                ('01_Ravine',41.5,414.6,269.64,40,5),
                ('02_Bridge',77.,450.,274.,86,5),
                ('03_Landing',111.9,453.5,274.,12,11),
                ('04_Climb',121.66,468.9,277.06,-17,13)]:
            surface,actor=trace(x,y,z)
            assert surface is not None,(title,x,y,z)
            cam.set_actor_location_and_rotation(vec(x,y,surface+1.75),u.Rotator(pitch=pitch,yaw=az-90),False,True)
            prop(comp,'fov_angle',90.)
            for _ in range(16):
                comp.capture_scene()
                yield
            u.HCCheckpointLib.finish_ground_rendering()
            u.RenderingLibrary.export_render_target(world,target,str(crossing_out),title+'.png')
            log(('Walking view',title,x,y,surface,actor))
    # Eye-height captures between views 15 and 18, along the citadel route.
    if 'HCW_CitadelGate' in labels:
        citadel_out=out/'Citadel'
        citadel_out.mkdir(exist_ok=True)
        for title,x,y,z,az,pitch in [
                ('15a_StairTop',224.6,566.6,334.3,-78.,4.),
                ('15b_Landing',192.,570.7,335.4,-60.,4.),
                ('16a_Approach',169.6,584.,337.2,12.,4.),
                ('17a_BridgeMid',181.6,608.7,336.2,36.6,4.),
                ('17b_GateStair',191.4,621.9,337.6,36.6,6.),
                ('17c_Passage',196.6,629.,339.2,36.6,3.),
                ('18a_PorchStairTop',203.3,641.4,341.,22.,2.),
                ('18b_Terrace',210.4,656.,341.,2.,2.),
                ('18c_Courtyard',194.5,650.,339.8,-4.,9.)]:
            surface,actor=trace(x,y,z)
            assert surface is not None,(title,x,y,z)
            cam.set_actor_location_and_rotation(vec(x,y,surface+1.75),u.Rotator(pitch=pitch,yaw=az-90),False,True)
            prop(comp,'fov_angle',90.)
            for _ in range(16):
                comp.capture_scene()
                yield
            u.HCCheckpointLib.finish_ground_rendering()
            u.RenderingLibrary.export_render_target(world,target,str(citadel_out),title+'.png')
            log(('Walking view',title,x,y,surface,actor))
    # Establish that the destination itself contributes to the entry view. Hide
    # just the cathedral in the transient capture, never in the level or editor.
    assert 'HCW_EastBellKeep' not in labels
    if 'HCW_View_07' in labels:
        church=[a for a in loaded if str(a.get_folder_path()) in ('HighCitadel/Crown','HighCitadel/Step4/Cathedral') and
                a.get_actor_label().startswith(('HCW_Cathedral','HCW_Nave_','HCW_Spire_','HCW_Buttress_','HCW_WestFront_'))]
        assert any(a.get_actor_label().startswith('HCW_Cathedral_') for a in church)
        proof=out/'Cathedral';proof.mkdir(exist_ok=True)
        view=next(v for v in json.loads((out/'views.json').read_text()) if v[0]=='07')
        view10=next(v for v in json.loads((out/'views.json').read_text()) if v[0]=='10')
        view15=next(v for v in json.loads((out/'views.json').read_text()) if v[0]=='15')
        for title,x,y,z,az,pitch,fov in [view,view10,view15,('GateEye',1.53,-44.42,146.75,.85,5.35,77.5),
                ('GateExit',1.42,-39,146.75,0,6,77.5),('Approach',1.05,-35,146.75,0,6,77.5)]:
            prop(comp,'fov_angle',float(fov))
            cam.set_actor_location_and_rotation(vec(x,y,z),u.Rotator(pitch=pitch,yaw=az-90),False,True)
            for suffix,excluded in [('',[]),('_hidden',church)]:
                comp.clear_hidden_components()
                for obj in excluded:comp.hide_actor_components(obj)
                for _ in range(16):
                    comp.capture_scene()
                    yield
                u.HCCheckpointLib.finish_ground_rendering()
                u.RenderingLibrary.export_render_target(world,target,str(proof),title+suffix+'.png')
        log(('Cathedral visibility test',len(church)))

def capture_hub():
    """View 21 stands on a map of its own (hub.py): change to it, walk the whole hall, take the picture."""
    global world
    actors.destroy_actor(cam)
    assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level(hub_map),hub_map      # `levels` holds the stairs here
    world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    for _ in range(900):                                    # the collision of a map that has just loaded comes a little later
        yield
        t=u.SystemLibrary.line_trace_single(world,vec(0,1.5,1),vec(0,1.5,-1),u.TraceTypeQuery.TRACE_TYPE_QUERY1,True,[],u.DrawDebugTrace.NONE,True)
        if t and t.to_tuple()[0]:break
    hub_script();hub_check()
    yield from hub_capture()

def capture_all():
    yield from capture_views()
    yield from capture_hub()
run_capture(capture_all())
