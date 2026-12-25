"""The local fog volumes of the biome (fog_volumes.json): the mist in the Weeping Chasm (12 to 14), behind the iron bridge, between the cathedral and the great rock (07, 15 to 17), and over the east valley (19).
Run by rig.py, and by run.ps1 arch with HC_ARCH=fog. Unreal reads both extinctions per sphere radius, not per metre, and the falloff in hundredths:
until Step 4b the numbers were given per metre, some 400 times too thin, and the radial part was 0, so the volumes drew nothing at all."""
# Painted mist on flat cards: seen from afar their edges drew straight lines across the valley; two of the chasm (chasm_mist.py), 300 m wide, hid the citadel from 13 to 15, and number 24 ended in a curved edge beside the falls.
# And a rock of the first weeks with smooth facets as big as a house, beside the tower path and over the village: the crags of Step 4b stand right behind it.
# The other cards of the chasm followed with the new falls (arch_water.py): they glowed, stood as round balls in 13 and 14, and whitened the water. The fog volume HC_Fog_Chasm and the spray took over.
RETIRED = ('HCW_TP_Mist', 'HCW_TP_ValeMist', 'HCW_TH_Mist', 'HCW_ChasmMist_', 'HCW_SM_Basalt')       # labels, or the start of labels that end in _
def is_retired(label): return any(label == r or r.endswith('_') and label.startswith(r) for r in RETIRED)


def hide_retired():
    """Hides them. town.py, village.py and throne.py place the cards again, so arch.py calls this after every rebuild: the hidden one stays, the new copy goes."""
    kept = set()
    for a in sorted((a for a in actors.get_all_level_actors() if is_retired(a.get_actor_label())), key=lambda a: str(a.get_folder_path()) != 'HighCitadel/Replaced'):
        name = a.get_actor_label()
        if name in kept: actors.destroy_actor(a); continue
        kept.add(name); c = a.static_mesh_component
        if c.get_editor_property('visible'): a.modify(); c.modify(); prop(c, 'visible', False); a.set_actor_hidden_in_game(True); a.set_actor_enable_collision(False); a.set_folder_path('HighCitadel/Replaced'); log(('Hidden', name))


def fog_volumes():
    hide_retired()
    rows = {k: v for k, v in json.loads((here / 'fog_volumes.json').read_text(encoding='utf-8')).items() if k != 'about'}; have = {a.get_actor_label(): a for a in actors.get_all_level_actors() if isinstance(a, u.LocalFogVolume)}
    for name, q in rows.items():
        R = q['radius_m']; a = have.get(name)
        if not a: a = actors.spawn_actor_from_class(u.LocalFogVolume, vec(*q['pos']), u.Rotator()); a.set_actor_label(name); a.set_folder_path('HighCitadel/Rig'); prop(a, 'is_spatially_loaded', False)
        a.modify(); a.set_actor_location(vec(*q['pos']), False, True); a.set_actor_scale3d(u.Vector(1, 1, 1) * (R * .2)); k = a.get_component_by_class(u.LocalFogVolumeComponent); k.modify()
        for n, v in (('radial_fog_extinction', q['radial'] * R), ('height_fog_extinction', q['height'] * R), ('height_fog_falloff', 100. * R / q['thins_m']), ('height_fog_offset', 0.), ('fog_albedo', u.LinearColor(*q['albedo'], 1))): prop(k, n, v)
        log(('Fog volume', name, q['pos'], 'radius', R, 'per radius', round(q['radial'] * R, 3), round(q['height'] * R, 3), 'falloff', round(100. * R / q['thins_m'], 1)))
