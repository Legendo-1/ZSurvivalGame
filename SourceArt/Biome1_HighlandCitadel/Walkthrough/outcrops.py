"""Update only the non-colliding cliff details. Keep roads and ground untouched."""
def update_outcrops():
    a,=[a for a in actors.get_all_level_actors() if a.get_actor_label()=='HCW_Pass_PassRock']
    c=a.static_mesh_component
    # town.py, run after this mode, puts the textured SM_VX_PassRock back on the actor.
    assert c.get_editor_property('static_mesh').get_name() in ('SM_V_PassRock','SM_VX_PassRock')
    surface=u.load_asset(assets+'/M_Village')
    u.SystemLibrary.execute_console_command(world,'Interchange.FeatureFlags.Import.FBX 0')
    mesh=import_asset('SM_V_PassRock')
    a.modify()
    c.set_static_mesh(mesh)
    c.set_material(0,surface)
    c.set_collision_profile_name('NoCollision')
    assert c.get_material(0).get_name()=='M_Village'
    log(('Saved cliff mesh',mesh.get_name()))
update_outcrops()
