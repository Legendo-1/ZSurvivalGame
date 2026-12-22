"""Realism Step 1, stage 3: strip the camera-keyed tricks area by area (Specs/STEP1_LIGHTING_RIG.md).
run.ps1 strip, with HC_STRIP = the areas to rebuild, comma separated, in walk order:
  moor      01-03  no BOUNCE emissive fill on the landscape and the moor materials (Lumen GI and
                   the sky light instead; the town windows on Fell and Crags stay for the town stage),
                   BOUNCE without the moor window, rime by place, far-ground term by place, the lean
                   loch water (M_LochWater), moor mist cards without their camera window, CloudCanopy retired
  town      00b, 07-18  no emissive fill and no town windows on Village, VillageStairs, Block, Roof,
                   Edge, the landscape and the town materials (Amb); no cold-air term in the ground;
                   the 00b vale mist and the chasm mist without camera windows; the town skies
                   (TownClouds, Pass_HighClouds, CitadelSky) retired
  chasm     (with town) the chasm mist bank faded out by distance alone (from 380 m)
  rig       rebuild the Step 1 rig (rig.py) in the same run
  tune      the tuning pass: the loch water material, the cloister lanterns from throne_lights.json
  citadel   19-21  one sun (TH_IndoorSun retired, the rooms on channel 0), no MI_TH_*Out fill on the overlook,
                   the overlook mist without its camera window (edge fade), the overlook backdrop and
                   haze sheets retired
  purge     delete every actor in HighCitadel/Retired (after Step 1 is accepted); list in purged.json
  gate      04-06  no emissive fill on the river gate materials (Amb), BOUNCE without the valley window, river gate haze and mist windows, valley-wall snow
                   by place, no camera sky sheen on the gorge river, ValleyCanopy retired
The edits live in the scripts that build each area (editor.py, ground.hlsl, moor.py ...), so the
area modes and refresh rebuild the same result; this mode only reruns them in order.
Retired actors are hidden and moved to HighCitadel/Retired; the purge stage deletes them.
With HC_SKIP_CHECK set it renders the HC_PROBE shots (probe.py) instead of running check.py."""
AREAS = [a.strip() for a in os.environ.get('HC_STRIP', 'moor').split(',') if a.strip()]


def retire(label):
    found = [a for a in actors.get_all_level_actors() if a.get_actor_label() == label]
    for a in found:
        a.modify()
        for c in a.get_components_by_class(u.SceneComponent):   # meshes and lights
            c.modify()
            prop(c, 'visible', False)
        a.set_actor_hidden_in_game(True)
        a.set_folder_path('HighCitadel/Retired')
    log(('Retired', label, len(found)))


if 'moor' in AREAS:
    code = (here / 'ground.hlsl').read_text(encoding='utf-8-sig')
    mats = surface_materials(code)   # rebuilt in place, except the new water
    water, = [a for a in actors.get_all_level_actors() if a.get_actor_label() == 'HCW_SM_LochAndRiver']
    water.modify(); water.static_mesh_component.modify()
    water.static_mesh_component.set_material(0, mats[site['meshes'].index('SM_LochAndRiver')])
    # The river gate swaps meshes on four bake actors and uses the meshes' own slots (rivergate.py).
    for label in ('HCW_SM_RiverCliffs', 'HCW_SM_GorgeFir', 'HCW_SM_GorgeStones', 'HCW_SM_ValleyTimber'):
        for a in actors.get_all_level_actors():
            if a.get_actor_label() == label:
                c = a.static_mesh_component; m = c.static_mesh
                a.modify(); c.modify()
                for i in range(len(m.get_editor_property('static_materials'))):c.set_material(i, m.get_material(i))
                log(('Slots', label, m.get_name(), [str(c.get_material(i).get_name()) for i in range(c.get_num_materials())]))
    retire('HCW_CloudCanopy')
    exec(compile((here / 'moor.py').read_text(encoding='utf-8-sig'), 'moor.py', 'exec'), globals())
    log(('Stripped', 'moor'))

if 'gate' in AREAS:
    code = (here / 'ground.hlsl').read_text(encoding='utf-8-sig')
    surface_materials(code)   # BOUNCE without the valley window, GorgeWater without the sky sheen
    retire('HCW_ValleyCanopy')
    exec(compile((here / 'rivergate.py').read_text(encoding='utf-8-sig'), 'rivergate.py', 'exec'), globals())
    log(('Stripped', 'gate'))

if 'town' in AREAS:
    code = (here / 'ground.hlsl').read_text(encoding='utf-8-sig')
    head = code[:code.index('float2 st=')]
    # The procedural village finishes and the greybox colours (village.py), rebuilt without the
    # town windows of bounce_for(); town.py rebuilds Fell, Crags and the town materials.
    material('Village', head + (here / 'village.hlsl').read_text(encoding='utf-8-sig'), rough=.69)
    vsrc = (here / 'village.py').read_text(encoding='utf-8-sig')
    pre = "climb=material('VillageStairs',code[:code.index('float2 st=')]+\"\"\""
    i = vsrc.index(pre) + len(pre)
    material('VillageStairs', head + vsrc[i:vsrc.index('\"\"\")', i)])
    for name, v in [('Block', .27), ('Roof', .112), ('Edge', .19)]:
        material(name, 'return float3(%f,%f,%f);' % (v * .94, v * .98, v))
    for label in ('HCW_TownClouds', 'HCW_Pass_HighClouds'):
        retire(label)
    exec(compile((here / 'town.py').read_text(encoding='utf-8-sig'), 'town.py', 'exec'), globals())
    log(('Stripped', 'town'))

if 'town' in AREAS or 'chasm' in AREAS:
    csrc = (here / 'chasm_mist.py').read_text(encoding='utf-8-sig')
    exec(compile(csrc[:csrc.index('spray_mist=make_mist()')], 'chasm_mist.py', 'exec'), globals())
    make_mist()   # the chasm cards without their camera windows, faded out by distance
    log(('Stripped', 'chasm'))

if 'rig' in AREAS:
    exec(compile((here / 'rig.py').read_text(encoding='utf-8-sig'), 'rig.py', 'exec'), globals())

if 'tune' in AREAS:
    water_material()   # the loch, rebuilt in place (calmer ripples, smoother)
    lights = {l['name']: l for l in json.loads((out / 'throne_lights.json').read_text())}
    for a in actors.get_all_level_actors():
        name = a.get_actor_label()[len('HCW_TH_'):] if a.get_actor_label().startswith('HCW_TH_') else None
        if name and name.startswith(('CloisterLantern_', 'CloisterFill_')) and name in lights:
            lc = a.get_component_by_class(u.PointLightComponent); a.modify(); lc.modify()
            lc.set_intensity(lights[name]['intensity']); lc.set_attenuation_radius(lights[name]['radius'] * 100)
            log(('Cloister light', name, lights[name]['intensity'], lights[name]['radius']))
    log(('Stripped', 'tune'))

if 'citadel' in AREAS:
    th = assets + '/Throne/'
    for label in [a.get_actor_label() for a in actors.get_all_level_actors() if str(a.get_folder_path()) == 'HighCitadel/Retired']:
        retire(label)   # again, now that retire() hides lights too
    # One sun: no TH_IndoorSun, the rooms back on lighting channel 0 (throne.py no longer splits them).
    retire('HCW_TH_IndoorSun')
    rooms = 0
    for a in actors.get_all_level_actors():
        if a.get_actor_label() in ('HCW_TH_Cloister', 'HCW_TH_Hall', 'HCW_TH_Props', 'HCW_TH_Soft'):
            c = a.static_mesh_component
            ch = u.LightingChannels(); prop(ch, 'channel0', True); prop(ch, 'channel1', False)
            a.modify(); c.modify(); prop(c, 'lighting_channels', ch); rooms += 1
    log(('Rooms on channel 0', rooms))
    # The overlook stone without the emissive Out instances (town.py no longer assigns them).
    for a in actors.get_all_level_actors():
        if a.get_actor_label() == 'HCW_TH_Overlook':
            c = a.static_mesh_component; a.modify(); c.modify()
            for i in range(c.get_num_materials()):
                m = c.get_material(i)
                if m and m.get_name().endswith('Out'):
                    c.set_material(i, u.load_asset(th + m.get_name()[:-3])); log(('Overlook slot', i, m.get_name()))
    # The overlook backdrop and haze sheets (slots Sky and Haze of SM_TH_Mist) are retired: an
    # invisible material on those slots until throne_meshes.py, which no longer builds them, runs.
    path = assets + '/M_HC_Retired'
    hidden = u.load_asset(path) if lib.does_asset_exist(path) else tools.create_asset('M_HC_Retired', assets, u.Material, u.MaterialFactoryNew())
    M.delete_all_material_expressions(hidden)
    prop(hidden, 'blend_mode', u.BlendMode.BLEND_MASKED); prop(hidden, 'shading_model', u.MaterialShadingModel.MSM_UNLIT)
    zero = M.create_material_expression(hidden, u.MaterialExpressionConstant, -300, 0)
    assert M.connect_material_property(zero, '', u.MaterialProperty.MP_OPACITY_MASK)
    M.recompile_material(hidden); lib.save_loaded_asset(hidden, False)
    for a in actors.get_all_level_actors():
        if a.get_actor_label() == 'HCW_TH_Mist':
            c = a.static_mesh_component; mesh = c.static_mesh; a.modify(); c.modify()
            for i, sm in enumerate(mesh.get_editor_property('static_materials')):
                slot = str(sm.get_editor_property('material_slot_name'))
                if slot.split('.')[0] in ('Sky', 'Haze'):
                    c.set_material(i, hidden); log(('Overlook slot retired', i, slot))
    # The overlook mist without its camera window, faded edge-on (throne.py, M_TH_Mist and M_TH_Sky).
    tsrc = (here / 'throne.py').read_text(encoding='utf-8-sig')
    i = tsrc.index("    # Mist cards: translucent, unlit, soft where they meet the ground and near the camera.")
    j = tsrc.index("    def instance(name,parent,s={},v={},t={}):")
    k = tsrc.index("    # ---------------------------------------------------------------- textures")
    # apply_throne() from its textures to its mist: the helpers and surface materials (rebuilt as
    # they were), then the mist. Not its top, which deletes and respawns the citadel actors.
    head = "def apply_throne():\n    group='Throne'\n    home=assets+'/Throne'\n"
    exec(compile(head + tsrc[k:i] + tsrc[i:j] + "    return mist, sky\n", 'throne_mist.py', 'exec'), globals())
    mist_mat, sky_mat = apply_throne()
    # The hall daylight fills at 150 cd with Lumen (town.py sets the same).
    for a in actors.get_all_level_actors():
        if a.get_actor_label().startswith('HCW_HallDaylight_'):
            lc = a.get_component_by_class(u.PointLightComponent); a.modify(); lc.modify(); lc.set_intensity(150.)
    log(('Stripped', 'citadel', mist_mat.get_name(), sky_mat.get_name()))

if 'purge' in AREAS:
    # Step 1 done (Kevin's PIE check and benchmark, 21 Dec 2026): delete the retired actors for
    # good. The list goes to Saved/HighCitadel/purged.json.
    gone = [a for a in actors.get_all_level_actors() if str(a.get_folder_path()) == 'HighCitadel/Retired']
    rows = sorted((a.get_actor_label(), a.get_class().get_name()) for a in gone)
    (out / 'purged.json').write_text(json.dumps(rows, indent=1))
    if gone: actors.destroy_actors(gone)
    left = [a for a in actors.get_all_level_actors() if str(a.get_folder_path()) == 'HighCitadel/Retired']
    assert not left, left
    log(('Purged', len(rows), rows))

if os.environ.get('HC_SKIP_CHECK'):
    exec(compile((here / 'probe.py').read_text(encoding='utf-8-sig'), 'probe.py', 'exec'), globals())
