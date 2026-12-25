# Greybox modules, dimensions in metres. Gate and bridge share a deck.
group='River Gate'
stone=material('GateStone','''float bed=.94+.045*sin(P.z*.12)+.045*sin(P.x*.023+sin(P.z*.017));
return float3(.097,.106,.121)*bed*(.79+.19*abs(N.x)+.39*saturate(N.z));''')
rim=material('GateEdge','return float3(.136,.154,.174)*(.87+.45*saturate(N.z));')
slate=material('GateSlate','return float3(.021,.027,.036)*(.94+.62*saturate(N.z));')
glow=material('GateGlow','return float3(2.75,1.04,.24);')
glass=material('GateGlass','return float3(1.17,.61,.219);')
def vault(name,left,right,y,z,rise,top,depth,pointed=False):
    mid=(left+right)/2
    def at(t):
        u=abs(2*t-1)
        arch=(1-u)**.59 if pointed else math.sqrt(max(0.,1-u*u))
        return (left+(right-left)*t,y,z+rise*arch)
    for i in range(14):
        a,b=at(i/14),at((i+1)/14)
        base=(a[2]+b[2])*.5
        box(name,(a[0]+b[0])*.5,y,base,b[0]-a[0]+.012,depth,top-base,stone)
        beam(name+'Ring',a,b,1.06 if pointed else 1.38,depth+.48,rim,True)
        if pointed:beam('GateReveal',(a[0],y,a[2]-.65),(b[0],y,b[2]-.65),.49,depth+.14,slate)
# The bridge recedes to the right, opposite the gatehouse.
gate_frame=(-34,-32,-37,-31,-12.,2.3)
piers=[-61,-43,-25,-10]
for i,x in enumerate(piers):
    box('RiverPier',x,-32,110,3.6,5.8,51.3,stone)
    for z in [133,147,159.8]:box('PierCourse',x,-32,z,4.3,6.4,1.1,rim)
    if i:vault('BridgeSpan',piers[i-1]+1.6,x-1.6,-32,147.5,11.65,161.35,5.)
box('Viaduct',-38,-32,161.25,61,6.4,1.25,rim)
for y in [-34.8,-29.2]:
    box('Parapet',-38,y,162.5,61,.51,.78,stone)
    for j in range(16):box('Coping',-8-j*4,y,162.5,.61,.71,1.22,rim)
gate_frame=None
box('GateLink',-12.2,-34.2,163.54,5.2,17.9,1.26,rim,13.)
box('LinkWall',-14.5,-34.7,164.8,.66,17.9,1.16,stone,13.)
# The road reaches the gate on the normal to the arch, then turns north.
gate_frame=(0,-46,0,-46,11.,0.)
vault('GateArch',-3.8,3.8,-46,152.5,6.04,167.,8.,True)
box('GateCrown',0,-46,166.5,11.7,8.68,.72,rim)
box('GallerySill',0,-50.12,161.6,10.5,.7,.52,rim)
for x in [-3.4,-1.7,0,1.7,3.4]:
    box('Gallery',x,-50.07,162.12,1.2,.19,3.18,slate,solid=False)
    for sign in [-1,1]:
        beam('GalleryHead',(x+sign*.64,-50.17,165.2),(x,-50.17,165.84),.22,.19,rim)
for x in range(-7,8):
    h=6.48-.072*x*x
    box('RaisedGrille',x*.475,-49.1,151.72,.147,.22,h,slate,solid=False)
for z in [152.27,153.08,154.86]:box('GrilleRail',0,-49.1,z,7.18,.17,.19,slate,solid=False)
# Eight-sided towers with narrow corner facets and a wider gallery.
cap_mesh=u.load_asset('/Engine/BasicShapes/Cone')
def drum(label,x,z,r,h,mat):
    # Four rectangles spanning opposite sides of a regular octagon.
    for yaw in [0,45,90,135]:
        box(label,x,-48.05,z,r*math.tan(math.pi/8),r,h,mat,yaw)
for sign in [-1,1]:
    x=sign*6.65
    box('GateBarrel',x,-45.14,139,5.78,6.32,27.7,stone)
    drum('GateTower',x,137,5.52,27.15,stone)
    drum('GalleryTurret',x,164,6.04,5.53,stone)
    for z,r in [(144.45,6.09),(146.88,5.97),(152.86,5.84),(158.27,5.91),(163.49,6.4),(169.28,6.53)]:
        drum('TowerBand',x,z,r,.37,rim)
    for edge in [-1,1]:
        box('Buttress',x+edge*1.12,-50.85,143,.32,.35,20.5,rim)
    for z,h in [(146.7,1.19),(165.45,2.39)]:
        box('Recess',x,-51.14,z-.28,1.38,.28,h+.56,slate,solid=False)
        box('Window',x,-51.32,z,.54,.17,h,glass,solid=False)
        box('WindowSill',x,-51.27,z-.32,1.5,.41,.21,rim)
        for side in (-1,1):
            beam('Lintel',(x+side*.63,-51.29,z+h),(x,-51.29,z+h+.64),.19,.24,rim)
    # Independent replaceable engine primitives for both spires.
    cap=box('Spire',x,-48.05,169.59,7.52,7.52,10.66,slate,solid=False)
    cap.static_mesh_component.set_static_mesh(cap_mesh)
    box('Finial',x,-48.05,179.8,.18,.18,1.72,rim,solid=False)
    box('Wing',sign*13.16,-44.2,137,7.7,6.8,27.54,stone)
    box('WingCap',sign*13.16,-44.2,164.42,8.04,7.25,.59,rim)
    box('WingCourse',sign*13.16,-44.2,160.68,7.95,7.15,.51,rim)
    for j in range(3):
        xj=sign*(3.71+j*.36)
        box('GateJamb',xj,-50.13,144,.34,1.22,8.58,[slate,rim,stone][j])
        box('JambFoot',xj,-50.2,144,.53,1.5,2.,rim)
        for m in range(7):
            def crown(t):
                return (sign*(.04+(3.65+.36*j)*t),-50.37,152.54+(5.55+.49*j)*(1.-t)**.59)
            beam('GateHood',crown(m/7),crown((m+1)/7),.44,1.02,[slate,rim,stone][j])
    for j in range(3):
        box('WingBay',sign*(10.52+2.48*j),-47.66,161.29,1.84,.27,2.86,slate)
        box('WingPier',sign*(10.52+2.48*j),-47.68,144,.45,.38,16.66,rim)
    box('PassageWall',sign*4.27,-39.39,143,.99,5.44,11.6,stone)
    box('PassagePilaster',sign*3.88,-37,143,.52,.88,11.6,rim)
    if 'village' not in site:box('PassageSconce',sign*3.51,-37.84,148.79,.18,.24,.64,glass,solid=False)
box('PassageVault',0,-39.4,154.32,9.52,5.5,2.57,stone)
if 'village' not in site:vault('InnerArch',-3.62,3.62,-37.2,150.59,2.08,154.62,1.14)
gate_frame=None
for side in [-1,1]:
    if step4_owns('PassageLight'+str(side)):continue                 # Step 4 hangs lanterns there (arch.py)
    x=side*3.48
    light=spawn(u.PointLight,'PassageLight'+str(side),(1.55+x,-38.31-.19*x,149.13),group=group)
    lc=light.get_component_by_class(u.PointLightComponent)
    lc.set_mobility(u.ComponentMobility.MOVABLE)
    lc.set_cast_shadows(False)
    lc.set_intensity(24 if 'village' in site else 118)
    lc.set_attenuation_radius(520)
    lc.set_light_color(u.LinearColor(1,.53,.25,1))
# The hut is outside the carriageway, with a recessed front door.
gate_frame=(0,0,-.63,-.14,0.,0.)
box('WardenBase',-11.71,-93.28,123,5.73,4.27,11.94,stone)
box('WardenDeck',-11.64,-93.28,134.91,5.95,4.63,.32,rim)
box('Warden',-11.78,-93.28,135.2,3.4,3.18,3.05,stone)
for s in [-1,1]:
    beam('HutRoof',(-11.78+s*2.03,-93.28,138.25),(-11.78,-93.28,139.12),.31,3.84,slate)
box('HutDoor',-9.99,-93.28,135.2,.2,1.39,2.52,slate)
box('HutLight',-9.87,-93.28,136.54,.11,.4,.67,glass,solid=False)
box('HutWindow',-11.41,-94.93,136.37,.72,.13,.86,glow,solid=False)
gate_frame=None
# Low boundary posts recede toward the left tower.
for x,y,z in [(-8.2,-80.4,138.03),(-7.64,-70,140.15),(-6.92,-61,142.25)]:
    box('RoadMarker',x,y,z-.65,.74,.78,1.55,stone)
    box('MarkerCap',x,y,z+.86,.86,.88,.17,rim)
for i,(x,y,z) in enumerate([(-8.55,-85,137.16),(-1.93,-85,137),(-7.54,-75,139.16),(-6.31,-62.7,141.91),(-5.18,-55,143.7),(2.04,-55,143.7)]):
    box('Bollard',x,y,z-2.54,.72,.72,3.97,stone)
    box('LampBase',x,y,z+1.4, .84,.84,.25,rim)
    box('Lantern',x,y,z+1.65,.32,.32,.62,glow)
    for s in [-1,1]:box('LampFrame',x+s*.18,y-.20,z+1.62,.052,.055,.73,slate)
    box('LampTop',x,y,z+2.27,.64,.64,.19,slate)
    box('LampFinial',x,y,z+2.46,.15,.15,.17,slate)
    light=spawn(u.PointLight,'Lamp'+str(i),(x,y+.38,z+2.16),group=group)
    lc=light.get_component_by_class(u.PointLightComponent)
    lc.set_mobility(u.ComponentMobility.MOVABLE)
    lc.set_cast_shadows(False)
    lc.set_intensity(39)
    lc.set_attenuation_radius(630)
    lc.set_light_color(u.LinearColor(1,.46,.13,1))
