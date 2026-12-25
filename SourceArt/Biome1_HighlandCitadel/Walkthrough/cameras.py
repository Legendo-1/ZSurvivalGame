# Heading clockwise from north. Third person eye above tread.
views=[
('00b',-75,-20,200,20,10,52),
('01',-310,-893,64,-15.6,-2.65,76),
('02',-43.55,-695.8,94.2,-39.2,-4.7,83),
('03',-9,-605,123.7,-108.3,-14.85,79),
('04',-21.5,-357,104.35,-.6,1.7,71),
('05',-8.35,-150,125.7,-3.25,10.6,77),
('06',-3.6,-101,136.15,-7.5,17.5,70),
('07',1.53,-44.42,148.,.85,5.35,77.5),
('08',1.14,11,156.6,-9.12,14.5,76.3),
('09',0,26.5,158.8,16.6,14.4,78),
('10',11.35,33.71,160.22,-1.25,2.86,75),
('11',.13,60.13,163.73,-1.41,9.65,79),
('12',8.25,194.1,205.47,-6.73,4.5,84),
('13',14.38,326.,253.05,2.96,3.05,95.2),
('14',9.23,364.,265.32,26.6,1.77,73),
('15',112.,447.5,276.6,9.,10.,84.),
('16',167.92,565.93,341.,1.,11.,90),
('17',173.43,586.94,339.3,12.,8.5,80),
('18',197.,633.,341.,12,4.7,94),
('19',229.,654.,346.,55,-6,88),
('20',238.7,686.9,346.1,5,2,96)]                    # 21, the throne hall, has its own map: hub.py
for k,x,y,z,az,pitch,fov in views:
    if mode=='village' and k not in ('07','08','09','10','11','12','13','14','15'):continue
    if mode=='pass' and k not in ('13','14','15'):continue
    if mode=='citadel' and k not in ('16','17','18'):continue
    if mode=='throne' and k not in ('19','20'):continue
    if mode in ('valley','gate') and k not in ('04','05','06','07'):continue
    a=spawn(u.CameraActor,'View_'+k,(x,y,z),u.Rotator(yaw=az-90,pitch=pitch),'Walkthrough')
    prop(a.camera_component,'field_of_view',float(fov))
    prop(a.camera_component,'aspect_ratio',16/9)
(out/'views.json').write_text(json.dumps(views))
spawn(u.PlayerStart,'Lakeshore',(-310,-893,63.14),u.Rotator(yaw=-105.6),'Start')
sun=spawn(u.DirectionalLight,'WinterSun',(0,0,900),u.Rotator(pitch=-34,yaw=-135),'Light')
sc=sun.get_component_by_class(u.DirectionalLightComponent)
sc.set_mobility(u.ComponentMobility.MOVABLE)
sc.set_intensity(3.4)
prop(sc,'forward_shading_priority',1)
fill=spawn(u.DirectionalLight,'CloudLight',(0,0,850),u.Rotator(pitch=-46,yaw=-61),'Light')
fillc=fill.get_component_by_class(u.DirectionalLightComponent)
fillc.set_mobility(u.ComponentMobility.MOVABLE)
fillc.set_cast_shadows(False)
fillc.set_intensity(2.55)
prop(fillc,'forward_shading_priority',0)
prop(fillc,'atmosphere_sun_light',False)
fillc.set_light_color(u.LinearColor(.72,.83,1,1))
sky=spawn(u.SkyLight,'Overcast',(0,0,600),group='Light')
sc=sky.get_component_by_class(u.SkyLightComponent)
sc.set_mobility(u.ComponentMobility.MOVABLE)
prop(sc,'source_type',u.SkyLightSourceType.SLS_SPECIFIED_CUBEMAP)
prop(sc,'cubemap',u.load_asset('/Engine/MapTemplates/Sky/DaylightAmbientCubemap'))
prop(sc,'lower_hemisphere_is_black',False)
sc.set_intensity(1.65)
spawn(u.SkyAtmosphere,'Atmosphere',(0,0,0),group='Light')
fog=spawn(u.ExponentialHeightFog,'Mist',(0,0,135),group='Light')
fc=fog.get_component_by_class(u.ExponentialHeightFogComponent)
fc.set_fog_density(.027)
fc.set_fog_height_falloff(.003)
prop(fc,'fog_inscattering_luminance',u.LinearColor(.24,.32,.43,1))
fc.set_start_distance(3200)
# The throne hall keeps its own fire and lanterns (throne.py).
for i,(x,y,z) in [(0,(19,40,162)),(5,(0,61,167))]:
    if 'village' in site:continue
    light=spawn(u.PointLight,'Fire_%d'%i,(x,y,z),group='Light')
    lc=light.get_component_by_class(u.PointLightComponent)
    lc.set_mobility(u.ComponentMobility.MOVABLE)
    lc.set_intensity(245)
    lc.set_attenuation_radius(1500)
    lc.set_light_color(u.LinearColor(1,.48,.21,1))
u.get_editor_subsystem(u.UnrealEditorSubsystem).set_level_viewport_camera_info(vec(-310,-893,64),u.Rotator(yaw=-105.6,pitch=-2.65))
