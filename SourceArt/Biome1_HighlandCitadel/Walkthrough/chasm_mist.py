"""Depth-faded patches of spray, low valley fog and a distant cloud saddle."""
def make_mist():
    path=assets+'/M_ChasmMist'
    m=u.load_asset(path) if lib.does_asset_exist(path) else tools.create_asset('M_ChasmMist',assets,u.Material,u.MaterialFactoryNew())
    M.delete_all_material_expressions(m)
    prop(m,'two_sided',True)
    prop(m,'blend_mode',u.BlendMode.BLEND_TRANSLUCENT)
    prop(m,'shading_model',u.MaterialShadingModel.MSM_UNLIT)
    def node(cls,x,y):return M.create_material_expression(m,cls,x,y)
    pos=node(u.MaterialExpressionWorldPosition,-1110,0)
    uv=node(u.MaterialExpressionTextureCoordinate,-1110,200)
    eye=node(u.MaterialExpressionCameraPositionWS,-1110,410)
    def expr(body,kind,y):
        c=node(u.MaterialExpressionCustom,-740,y)
        prop(c,'code',body);prop(c,'output_type',kind)
        sources=[('P',pos),('UV',uv),('Eye',eye)]
        inputs=[]
        for key,src in sources:
            v=u.CustomInput();prop(v,'input_name',key);inputs.append(v)
        prop(c,'inputs',inputs)
        for key,src in sources:assert M.connect_material_expressions(src,'',c,key)
        return c
    shader=(here/'ground.hlsl').read_text(encoding='utf-8-sig').split('float2 st=')[0]+"""
float2 q=UV*2.-1.;
float2 w=float2(p.x+.23*p.y,p.z);
float broken=field.sampleAt(.11*w+float2(0.,.02*p.y));
float eddies=field.sampleAt(.27*w+broken*.24)+.49*field.sampleAt(.64*w);
float ripple=field.sampleAt(.83*w)+.42*field.sampleAt(w*2.16);
float density=.62+.24*broken+.15*eddies+.064*ripple;
float r=dot(q,q);
float plume=1.-smoothstep(.07,1.,r+.15*broken+.049*eddies);
float d=distance(Eye*.01,p);
float opacity=plume*density*.76;
if(p.y < -490.){
    float bank=1.-smoothstep(.22,1.,r+.147*broken+.08*eddies);
    opacity=bank*(.76+.09*broken+.06*eddies);
    opacity*=1.-smoothstep(145.,185.,p.x+9.*broken);
    opacity*=smoothstep(55.,156.,d);
    // By distance alone (no camera window): from 380 m on the height fog carries the haze;
    // from the overview (00b, 576 m) the bank stood as a pale wall over the ranges.
    opacity*=1.-smoothstep(380.,560.,d);
}
return saturate(opacity)*smoothstep(3.,18.,d)*(1.-smoothstep(.92,1.,r));
"""
    alpha=expr(shader,u.CustomMaterialOutputType.CMOT_FLOAT1,250)
    shade=expr("""
float3 haze=float3(.64,.74,.84);
float3 cloud=float3(1.31,1.48,1.64);
return lerp(haze,cloud,smoothstep(240.,400.,P.z*.01))*(.94+.055*sin(P.y*.001+UV.y*3.));
""",u.CustomMaterialOutputType.CMOT_FLOAT3,-160)
    fade=node(u.MaterialExpressionDepthFade,-280,230)
    prop(fade,'fade_distance_default',430.)
    assert any(M.connect_material_expressions(alpha,'',fade,pin) for pin in ('','InOpacity','Opacity','In Opacity'))
    assert M.connect_material_property(fade,'',u.MaterialProperty.MP_OPACITY)
    assert M.connect_material_property(shade,'',u.MaterialProperty.MP_EMISSIVE_COLOR)
    M.recompile_material(m)
    lib.save_loaded_asset(m,False)
    return m
spray_mist=make_mist()
plane=u.load_asset('/Engine/BasicShapes/Plane')
def patch(i,x,y,z,w,h,angle):
    a=spawn(u.StaticMeshActor,'ChasmMist_%02d'%i,(x,y,z),u.Rotator(roll=90,yaw=angle),'Weeping Chasm')
    c=a.static_mesh_component
    c.set_static_mesh(plane)
    a.set_actor_scale3d(u.Vector(w,h,1))
    c.set_material(0,spray_mist)
    c.set_collision_profile_name('NoCollision')
    c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    prop(c,'cast_shadow',False)
for idx,p in enumerate([
    (30,263,164,43,37,-23),(42,300,154,53,45,-18),(48,352,157,46,68,-16),
    (48,371,179,61,48,4),(56,377,188,48,42,-19),(61,390,159,58,71,22),
    (53,389,201,38,48,23),(61,397,222,26,45,-46),(83,424,173,66,88,-14),
    (47,351,177,44,24,7),(60,345,165,73,39,-8),(39,316,181,51,30,2),
    (42,288,164,62,24,8),(49,380,203,27,49,8),(99,470,189,89,93,6),(112,518,285,298,276,2),(106,547,304,296,238,-6),
    (14,407,268,29,14,-14),(23,407,267,31,11,27),(11,402,268.8,16,8,-42),(20,411,272,17,8,4),(33,393,245,20,34,-11),(83,478,226,60,80,20),
    (13,403,268,26,14,4),(26,402,269,18,11,-11),(39,382,221,34,57,-5),
    (40,387,207,54,67,-12),(47,408,230,61,42,5),(46,384,199,52,38,-17),(60,414,220,56,51,-13),(66,421,231,48,37,7),
    (78,524,249,69,43,-6),(56,537,274,62,29,-13),(32,536,281,62,36,17),
    (16,405,269,36,16,4),(15,401,266,29,10,-14),(26,410,270,20,15,-18),(19,408,275,27,14,-28),
    (24,394,260,14,21,14),(33,390,249,20,33,-23),(34,387,232,27,47,-13),
    (29,380,211,35,31,6),(48,389,218,48,27,-3),(65,429,255,35,21,1),
    (84,489,249,59,68,-21),(64,510,236,72,57,-13),(81,511,263,62,39,17),
    (15,272,215,47,18,-4),(33,325,186,47,23,15)]):
    patch(idx,*p)
