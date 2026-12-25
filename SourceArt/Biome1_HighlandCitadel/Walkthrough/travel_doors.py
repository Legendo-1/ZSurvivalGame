"""The way between the biome and the throne hall for players: in front of each great door an AZTravelDoor (Source/ZSurvivalGame/World), and beside it the Player Start
where one arrives from the other side. The doors one sees are meshes of the two plans (Architecture/step4_cloister.json, hub_hall.json).
The biome's side: run.ps1 arch with HC_ARCH=doors, and after every rebuild of Step 4. The hub's side: hub.py. Both are checked by run.ps1 check."""
TRAVEL_DOOR, HUB_LEVEL, BIOME_LEVEL = '/Script/ZSurvivalGame.ZTravelDoor', '/Game/Maps/Hub_ThroneHall', '/Game/Maps/Biome1_HighlandCitadel/HighCitadel_Biome1'
# Metres. az: the compass direction from the door to the players. here, there: the Player Start Tags on this side and on the other. The door actor stands clear of the door's leaves, as high as
# a player's middle: range and line of sight are measured to it.
DOORS = {
    'biome': dict(door='HC_Door_ToThroneHall', at=(238.25, 704.9, 345.4), start='Start_Cloister', arrive=(238.25, 703.2, 345.4), az=180., to=HUB_LEVEL, here='ThroneHall', there='Cloister', text='Enter the Throne Hall'),
    'hub': dict(door='HC_Door_ToCloister', at=(0., .45, 1.), start='Start_Hub', arrive=(0., 1.5, .98), az=0., to=BIOME_LEVEL, here='Cloister', there='ThroneHall', text='Return to the Cloister')}


def place_travel(side):
    q = DOORS[side]; old = [a for a in actors.get_all_level_actors() if a.get_actor_label() in (q['door'], q['start'])]; actors.destroy_actors(old) if old else None; turn = u.Rotator(yaw=q['az'] - 90.)
    for cls, label, at in ((u.PlayerStart, q['start'], q['arrive']), (u.load_class(None, TRAVEL_DOOR), q['door'], q['at'])):
        assert cls, 'compile the game first (Source/ZSurvivalGame/World/ZTravelDoor)'; a = actors.spawn_actor_from_class(cls, vec(*at), turn); a.set_actor_label(label); a.set_folder_path('HighCitadel/Travel')
        if side == 'biome': prop(a, 'is_spatially_loaded', False)
        rows = dict(PlayerStartTag=q['here']) if label == q['start'] else dict(DestinationLevel='%s.%s' % (q['to'], q['to'].split('/')[-1]), ArrivalTag=q['there'], TravelText='NSLOCTEXT("HighCitadel", "%s", "%s")' % (label, q['text']))
        for k, v in rows.items(): r = u.HCPolishLib.set_text(a, k, v); assert r == 'OK', (label, k, r)


def check_travel(side):
    """The door leads where it should, one arrives on a floor with room for the player, from there the door is in reach and in sight, and its closed leaves stop whoever walks at them.
    Only some frames after loading (check.py): until then traces find nothing but the landscape."""
    q = DOORS[side]; acts = actors.get_all_level_actors(); door, = [a for a in acts if a.get_class().get_name() == 'ZTravelDoor']; start, = [a for a in acts if isinstance(a, u.PlayerStart) and str(a.get_editor_property('player_start_tag')) != 'None']
    text = '\n'.join(u.HCPolishLib.get_text(door)); assert (door.get_actor_label(), start.get_actor_label(), str(start.get_editor_property('player_start_tag'))) == (q['door'], q['start'], q['here']) and q['to'] + '.' in text and q['there'] in text and q['text'] in text, (side, text)
    w = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world(); q1, none = u.TraceTypeQuery.TRACE_TYPE_QUERY1, u.DrawDebugTrace.NONE; hit = lambda t: t.to_tuple() if t and t.to_tuple()[0] else None
    p, d = start.get_actor_location(), door.get_actor_location(); below = hit(u.SystemLibrary.line_trace_single(w, p, p - u.Vector(0, 0, 250), q1, True, [], none, True)); assert below, (side, 'no floor under the player start')
    room = hit(u.SystemLibrary.capsule_trace_single(w, p + u.Vector(0, 0, 4), p + u.Vector(0, 0, 5), 42., 96., q1, True, [], none, True)); sight = hit(u.SystemLibrary.line_trace_single(w, p + u.Vector(0, 0, 60), d, q1, True, [], none, True))
    up = u.Vector(0, 0, 4); ahead = u.Vector(d.x - p.x, d.y - p.y, 0); leaf = hit(u.SystemLibrary.capsule_trace_single(w, p + up, p + up + ahead + ahead.normal() * 300, 34., 96., q1, True, [], none, True))
    report = dict(above_floor_m=round((p.z - below[4].z) / 100, 2), to_door_m=round(p.distance(d) / 100, 2), room=room is None, door_in_sight=sight is None, stopped_after_m=round(leaf[3] / 100, 2) if leaf else None, by=leaf[9].get_actor_label() if leaf and leaf[9] else None); log(('Travel', side, q['door'], '->', q['to'], q['there'], report))
    assert .9 < report['above_floor_m'] < 1.2 and report['room'] and report['door_in_sight'] and report['to_door_m'] < 2.5 and report['stopped_after_m'], (side, report)
