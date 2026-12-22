"""Render flags of the script meshes, and the landscape's physical materials, set before every save of
HighCitadel_Biome1 (editor.py runs this at the end of each mode that saves; run.ps1 renderflags runs it alone).
Area scripts reimport their meshes with Nanite off and ray tracing on, so this has to run after them.

Why (measured 22 December 2026, view 19 and the seven other views in Specs/STEP2_LANDSCAPE_MATERIAL.md):
  "[VSM] Non-Nanite Marking Job Queue overflow": the two far ranges cast shadows over the whole clipmap.
      Shadows off on them alone clears it.
  "Ray tracing geometry - always resident memory": Unreal keeps the last LOD of every loaded mesh whose ASSET
      supports ray tracing, whatever the component says; visible_in_ray_tracing doesn't lower it. The script
      meshes have one LOD, so all their triangles stay resident. The ranges are 11 MiB of the 236; grass,
      plants and shingle 87; Nanite gives the rock skins a fallback of 12% of their triangles.
The script firs stay in ray tracing: without them the gorge at 05 is 0.09 EV brighter."""
RANGES = ('SM_NorthernRanges', 'SM_WestHorns')
SMALL_PLANTS = ('SM_MR_Grass', 'SM_RG_Plants', 'SM_FellGrass', 'SM_Tussocks', 'SM_RiverHeather', 'SM_MR_Reeds', 'SM_Shingle')
ROCK_SKINS = ('SM_VX_PassRock', 'SM_RG_Cliffs', 'SM_RG_Stones', 'SM_TP_Rock_Spire', 'SM_TP_Rock_Northwest', 'SM_TP_Rock_GorgeW',
              'SM_TP_Rock_GorgeE', 'SM_TP_Rock_Exit', 'SM_TP_Rock_Ascent', 'SM_VX_ChasmWall', 'SM_VX_CitadelRock', 'SM_Basalt')
_sme = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
_seen = {}
for a in actors.get_all_level_actors():
    if not isinstance(a, u.StaticMeshActor): continue
    c = a.static_mesh_component; m = c.static_mesh
    n = m.get_name() if m else ''
    if n in RANGES and (c.get_editor_property('cast_shadow') or c.get_editor_property('visible_in_ray_tracing')):
        a.modify(); c.modify(); c.set_cast_shadow(False); prop(c, 'visible_in_ray_tracing', False)
    if n in RANGES + SMALL_PLANTS + ROCK_SKINS: _seen[n] = (m, c)
_changed = []
for n, (m, c) in sorted(_seen.items()):
    if n in RANGES + SMALL_PLANTS and m.get_editor_property('support_ray_tracing'):
        prop(m, 'support_ray_tracing', False); lib.save_loaded_asset(m, False); _changed.append(n)
    if n in ROCK_SKINS and not m.get_editor_property('nanite_settings').enabled:
        assert c.get_collision_enabled() == u.CollisionEnabled.NO_COLLISION, n   # Nanite would collide with the fallback mesh
        ns = m.get_editor_property('nanite_settings')
        prop(ns, 'enabled', True); prop(ns, 'fallback_target', u.NaniteFallbackTarget.PERCENT_TRIANGLES); prop(ns, 'fallback_percent_triangles', .12)
        _sme.set_nanite_settings(m, ns, apply_changes=True); lib.save_loaded_asset(m, False); _changed.append(n)
log(('Render flags', 'meshes found', len(_seen), 'changed', _changed))
# The editor computes these on a tick; saved without one, the map opens with "256 Landscape actors with physical
# materials need to be rebuilt". Built here, saved with the proxies.
log(('Physical materials: proxies built, still outdated', u.HCGroundLib.build_physical_materials()))
