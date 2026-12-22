# Refresh the approach materials without reimporting terrain or collision.
def pass_finish():
    terrain=(here/'ground.hlsl').read_text(encoding='utf-8-sig')
    common=terrain[:terrain.index('float2 st=')]
    masonry=material('Village',common+(here/'village.hlsl').read_text(encoding='utf-8-sig'),rough=.69)
    code=(here/'town_sky.hlsl').read_text(encoding='utf-8-sig')
    material('VillageSky',code)
    clouds=material('HighClouds',code)
    # Only one of the domes should be visible from any point on the trail.
    for a in actors.get_all_level_actors():
        name=a.get_actor_label()
        if name=='HCW_Pass_HighClouds' or name.startswith('HCW_WatchBridge_'):
            a.modify()
            a.static_mesh_component.set_material(0,clouds if name=='HCW_Pass_HighClouds' else masonry)
pass_finish()
