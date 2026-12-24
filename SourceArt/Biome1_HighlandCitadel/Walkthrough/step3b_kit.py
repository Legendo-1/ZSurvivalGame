"""Realism Step 3b: the Fab part of the palette, in our own folders and on our own materials. Run by step3.py:
  kit      textures and meshes: the prepared scans, pines and snags from Saved/HighCitadel/Step3b/prep, and trimmed copies of
           the plants, spruces and hemlock (their LODs without the billboard; no reference to the packs is left)
  kitmats  one material instance per texture set, and every slot assigned
  kitcheck size, pivot, triangles per LOD, collision, materials and any path that still points into a pack
The packs themselves (Content/Fab, PN_interactiveSpruceForest, Frostscape, BlackAlder, Megaplant_Library) are read, never changed.
Everything made here goes to Content/Environment/Shared/Fab, which Git ignores: the repository is public, the packs' licence is not."""
PREP = out / 'Step3b/prep'; FULL = json.loads((SRC / 'Meshes/fab_meshes.json').read_text())
MG = '/Game/Fab/Megascans/Plants/'
# our mesh: slot, pack mesh name, LOD to start from, share of its triangles per LOD (or the pack LODs to take), cull or tree height, sink, {slot name part: material}
KIT = {
    'SM_HC_Grass_Gold':     ('G1', 'SM_slBjG_VarC', 1, (1., .4, .14), .02, {'': 'reedgrass'}),
    'SM_HC_Grass_Clump':    ('G1', 'SM_rbdoo_VarA', 1, (1., .4, .14), .03, {'': 'clump'}),
    'SM_HC_Grass_Tall':     ('G1', 'SM_tdcrdbur_VarA', 0, (1., .45, .15), .05, {'': 'wheatgrass'}),
    'SM_HC_Heather':        ('G2', 'SM_wmqlahuqx_VarA', 2, (1., .35, .12), .02, {'': 'heather'}),
    'SM_HC_Bracken':        ('G3', 'SM_seEoW_VarA', 0, (1.,), .04, {'': 'bracken'}),
    'SM_HC_Fern':           ('G3', 'SM_rhDso_VarB', 0, (1., .4), .03, {'': 'fern'}),
    'SM_HC_Reeds':          ('G4', 'SM_sjllX_VarA', 0, (1., .4, .16), .04, {'': 'reeds'}),
    'SM_HC_CottonGrass':    ('G4', 'SM_wlykecdia_VarD', 1, (.65, .26, .08), .02, {'': 'cotton'}),
    'SM_HC_DeadShrub':      ('G5', 'SM_vdknafgha_VarG', 0, (1., .5, .2), .05, {'': 'shrub'}),
    'SM_HC_Spruce_Full':    ('T2', 'spruce_full_01', 0, (1., .5, .3, .2), .15, {'trunk': 'sprucebark', 'branch': 'sprucebranch', 'leaf': 'spruceleaf', '': 'spruceleaf'}),
    'SM_HC_Spruce_Tall':    ('T2', 'spruce_half_02', 0, (1., .5, .25, .125), .15, {'trunk': 'sprucebark', 'branch': 'sprucebranch', 'leaf': 'spruceleaf', '': 'spruceleaf'}),
    'SM_HC_Hemlock':        ('T2', 'SM_Hemlock_E', 0, (30000, 12000, 5000, 2000), .15, {'Bark': 'hemlockbark', 'Leaves': 'hemlockleaf', 'Snow': 'hemlockleaf'}),
}
PINES = {k: v for k, v in FULL.items() if k.startswith('SM_HC_Pine_')}
USED_SCANS = ('SM_HC_SeaStack', 'SM_HC_Slab_Coast', 'SM_HC_Cliff_Quarry', 'SM_HC_Cliff_Basalt', 'SM_HC_Debris', 'SM_HC_Boulder_Nordic', 'SM_HC_Stump_Gnarled', 'SM_HC_DeadTree_Pruned', 'SM_HC_Snag_A')
# material: texture set, target mean albedo (linear), desaturation, dry amount, light through, root darkness, root height, wind bend, height (m); trees bend a little, trunk and leaves alike
LEAF = {
    'reedgrass': ('slBjG', (.360, .235, .090), .10, .15, .45, .50, .30, .16, .8), 'clump': ('rbdoo', (.300, .205, .085), .12, .20, .40, .50, .14, .12, .3),
    'wheatgrass': ('tdcrdbur', (.370, .250, .115), .10, .0, .45, .50, .45, .14, 1.3), 'heather': ('wmqlahuqx', (.150, .056, .058), .45, .10, .30, .50, .14, .05, .45),
    'bracken': ('seEoW', (.210, .110, .042), .35, .25, .45, .55, .12, .08, .8), 'fern': ('rhDso', (.082, .076, .032), .30, .30, .40, .60, .15, .08, .7),
    'reeds': ('sjllX', (.240, .172, .080), .30, .30, .40, .50, .60, .10, 2.5), 'cotton': ('wlykecdia', (.210, .185, .135), .35, .10, .35, .50, .15, .14, .8),
    'shrub': ('vdknafgha', (.070, .050, .038), .50, .0, .15, .55, .15, .04, .7),
    'spruceleaf': ('spruceleaf', (.054, .066, .042), .40, .03, .45, 1., 1., .009, 12.), 'hemlockleaf': ('hemlockleaf', (.050, .064, .044), .45, .0, .45, 1., 1., .009, 23.),
    'pineneedles': ('pineneedles', (.078, .096, .060), .30, .02, .45, 1., 1., .009, 21.)}
CROWN = {'spruceleaf': 2.3, 'hemlockleaf': 2.4, 'pineneedles': 5.}      # crown radius at the foot (m): where a branch reaches out into the open and holds snow (foliage.hlsl)
FILL = {'pineneedles': 1.83, 'hemlockleaf': 1.83, 'spruceleaf': 1.38}      # leaf mask times this from 75 m on (1 within 15 m), against the master's clip value of .33:
# past 150 m the needles lost their crowns and left bare trunks (measured in views 01 and 03; Nanite at full detail did not help). At 3.3 far crowns turn into solid blobs.
GROUND_SNOW = {'heather': .5, 'bracken': .45, 'fern': .45, 'shrub': .5, 'reeds': .15, 'cotton': .2}      # share of the ground's snow the small plants carry; trees carry all of it
BARK = {   # texture set, target albedo, desaturation, moss, bend, height
    'sprucebark': ('sprucebark', (.060, .052, .046), .60, .45, .009, 12.), 'sprucebranch': ('sprucebranch', (.050, .043, .036), .60, .1, .009, 12.), 'hemlockbark': ('hemlockbark', (.055, .046, .040), .55, .45, .009, 23.),
    'pinebark': ('pinebark', (.110, .066, .040), .40, .25, .009, 21.), 'pinenubs': ('pinenubs', (.080, .058, .042), .50, .1, .009, 21.),
    'deadpinebark': ('deadpinebark', (.150, .140, .125), .75, .2, 0., 23.), 'deadpineplates': ('deadpineplates', (.120, .100, .082), .65, .2, 0., 23.), 'deadpinebroken': ('deadpinebroken', (.140, .125, .110), .70, .1, 0., 23.)}
LOOK_FAB = {   # as LOOK in step3.py
    'wfhkbgwbw': ('Rock', (.045, .047, .052), .85, 1., .35, .5, .7, 1.), 'vefkehbva': ('Rock', (.074, .080, .088), .80, 1., .55, 1., .8, 1.), 'uchoab3fa': ('Rock', (.062, .067, .076), .85, 1., .35, 1., .5, 1.),
    'yicqdew': ('Rock', (.050, .053, .059), .60, 1., .40, .6, .4, 1.), 'ydyqbjds': ('Rock', (.105, .110, .116), .80, 1., .2, .09, .2, 1.), 'xfplcbf': ('Rock', (.072, .076, .062), .50, 1., .9, .25, .4, 1.),
    'ximcbcns': ('Bark', (.240, .226, .202), .82, 1., .1, .10, 0., 1.), 'vdeled3va': ('Bark', (.070, .062, .054), .60, 1., .5, .3, 0., 1.)}
CAPSULE = {'SM_HC_Hemlock': (.30, 3.)}
KIT_JSON = SRC / 'Meshes/kit_meshes.json'
_dir = lambda slot: '%s/%s' % (FAB, FAMILY[slot[0]])
_tex = lambda sid: FAB + '/' + ('GroundCover' if any(sid == v[0] for k, v in LEAF.items() if v[8] < 5) else 'Trees' if sid in {v[0] for v in list(LEAF.values()) + list(BARK.values())} or sid == 'vdeled3va' else 'DeadWood' if sid == 'ximcbcns' else 'Rocks') + '/Textures/T_FAB_%s_' % sid
_red = lambda: globals().setdefault('_AR', u.AssetRegistryHelpers.get_asset_registry())


def fab_capsule(mesh, radius, length):
    """One upright capsule round the trunk, and nothing else, as the simple collision."""
    b = mesh.get_editor_property('body_setup'); g = b.get_editor_property('agg_geom'); e = u.KSphylElem()
    prop(e, 'center', u.Vector(0, 0, length * 50)); prop(e, 'radius', radius * 100); prop(e, 'length', max(length - 2 * radius, .1) * 100)
    for k in ('convex_elems', 'box_elems', 'sphere_elems'): prop(g, k, [])
    prop(g, 'sphyl_elems', [e]); prop(b, 'agg_geom', g); prop(b, 'collision_trace_flag', u.CollisionTraceFlag.CTF_USE_SIMPLE_AS_COMPLEX)


def fab_import(file, dest, name):
    t = u.AssetImportTask(); t.filename = str(file); t.destination_path = dest; t.destination_name = name; t.automated = True; t.save = False; t.replace_existing = True
    o = u.FbxImportUI(); prop(o, 'automated_import_should_detect_type', False); o.mesh_type_to_import = u.FBXImportType.FBXIT_STATIC_MESH; o.import_mesh = True; o.import_materials = False; o.import_textures = False
    d = o.static_mesh_import_data
    for k, v in (('convert_scene_unit', True), ('auto_generate_collision', False), ('generate_lightmap_u_vs', False), ('one_convex_hull_per_ucx', True), ('combine_meshes', True),
                 ('normal_import_method', u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)): prop(d, k, v)
    t.options = o; tools.import_asset_tasks([t]); m = u.load_asset(dest + '/' + name); assert m, name; return m


def build_flags(mesh):
    for i in range(mesh.get_num_lods()):
        bs = sme.get_lod_build_settings(mesh, i)
        for k, v in (('recompute_normals', False), ('recompute_tangents', True), ('use_mikk_t_space', True), ('remove_degenerates', True), ('generate_lightmap_u_vs', False)): prop(bs, k, v)
        sme.set_lod_build_settings(mesh, i, bs)


def nanite(mesh, on, triangles=0):
    ns = mesh.get_editor_property('nanite_settings'); prop(ns, 'enabled', on)
    if on: prop(ns, 'fallback_target', u.NaniteFallbackTarget.PERCENT_TRIANGLES); prop(ns, 'fallback_percent_triangles', min(1., max(.01, 3000. / triangles)))
    sme.set_nanite_settings(mesh, ns, apply_changes=True)


SCREEN = {1: [1.], 2: [1., .12], 3: [1., .28, .09], 4: [1., .45, .2, .08]}
if 'kit' in S3:
    u.SystemLibrary.execute_console_command(world, 'Interchange.FeatureFlags.Import.FBX 0'); force = [k for k in os.environ.get('HC_KIT', '').split(',') if k]
    sets = [(v[0], True) for v in LEAF.values()] + [(v[0], False) for v in BARK.values()] + [(k, False) for k in LOOK_FAB]
    for sid, leaf in sets:
        base = _tex(sid); dest, n = base.rsplit('/', 1); ensure_dir(dest)
        for k, srgb, comp in (('D', True, TC.TC_BC7), ('N', False, TC.TC_NORMALMAP), ('M', False, TC.TC_MASKS)):
            if lib.does_asset_exist(base + k) and sid not in force: continue
            t = import_texture(PREP / (n + k + '.png'), dest, n + k, srgb, comp)
            if leaf and k == 'D':       # keep the leaves' cover in the mips, so far plants don't thin out
                t = u.load_asset(base + k); prop(t, 'do_scale_mips_for_alpha_coverage', True); prop(t, 'alpha_coverage_thresholds', u.Vector4(0, 0, 0, .33)); lib.save_loaded_asset(t, False)
    kit = json.loads(KIT_JSON.read_text()) if KIT_JSON.exists() else {}
    for name in list(USED_SCANS) + list(PINES):
        m = FULL[name]; dest = _dir(m['slot']); ensure_dir(dest); path = dest + '/' + name; kit[name] = m
        if lib.does_asset_exist(path) and name not in force: continue
        mesh = fab_import(PREP / (name + '.fbx'), dest, name); pine = name in PINES
        for i in range(1, len(m.get('lods', [1]))): assert sme.import_lod(mesh, i, str(PREP / ('%s_LOD%d.fbx' % (name, i)))) == i, (name, i)
        build_flags(mesh); nanite(mesh, not pine, m['triangles'])
        if pine: sme.set_lod_screen_sizes(mesh, [1., .45, .16])
        if m.get('capsule'): fab_capsule(mesh, *m['capsule'])
        lib.save_loaded_asset(mesh, False); log(('Imported', name, [mesh.get_num_triangles(i) for i in range(mesh.get_num_lods())]))
    packs = ['/Game/Fab/Megascans/Plants', '/Game/PN_interactiveSpruceForest/Meshes', '/Game/Frostscape', '/Game/BlackAlder']
    found = {str(d.asset_name): str(d.package_name) for d in _red().get_assets(u.ARFilter(class_paths=[u.TopLevelAssetPath('/Script/Engine', 'StaticMesh')], package_paths=packs, recursive_paths=True))}
    for name, (slot, src_, start, chain, sink, mats) in KIT.items():
        dest = _dir(slot); ensure_dir(dest); path = dest + '/' + name
        if lib.does_asset_exist(path) and name in kit and name not in force: continue      # measured when it was made: later the Nanite fallback hides the real count
        if not lib.does_asset_exist(path) or name in force:
            source = u.load_asset(found[src_]); assert source, src_
            if lib.does_asset_exist(path): lib.delete_asset(path)
            mesh = lib.duplicate_asset(found[src_], path); assert mesh, name
            if mesh.get_editor_property('nanite_settings').enabled: nanite(mesh, False)
            assert sme.remove_lods(mesh), name
            if start: r = sme.set_lod_from_static_mesh(mesh, 0, source, start, True); assert r == 0, (name, r)
            # LOD 0 may itself be reduced from a far denser source mesh, so LOD 0 keeps its share; the others count from LOD 0.
            keep = 1. if start else sme.get_lod_reduction_settings(mesh, 0).get_editor_property('percent_triangles')
            if chain[0] > 1:          # triangle counts, for a mesh whose LOD 0 is only a Nanite fallback
                now = mesh.get_num_triangles(0); full = now / max(keep, 1e-4); chain = [c / full for c in chain]; keep = 1.; log(('Source mesh', name, now, round(full)))
            if len(chain) > 1:
                o = u.StaticMeshReductionOptions(); prop(o, 'auto_compute_lod_screen_size', False)
                prop(o, 'reduction_settings', [u.StaticMeshReductionSettings(percent_triangles=min(1., p / chain[0] if i else p * keep), screen_size=s) for i, (p, s) in enumerate(zip(chain, SCREEN[len(chain)]))]); assert sme.set_lods(mesh, o) == len(chain), name
            if name in CAPSULE: fab_capsule(mesh, *CAPSULE[name])
            if slot[0] == 'G': prop(mesh, 'support_ray_tracing', False)
            lib.save_loaded_asset(mesh, False)
        mesh = u.load_asset(path); b = mesh.get_bounding_box(); tr = [mesh.get_num_triangles(i) for i in range(mesh.get_num_lods())]
        kit[name] = dict(slot=slot, source=src_, triangles=tr[0], lods=tr, size=[round((b.max.x - b.min.x) / 100, 3), round((b.max.y - b.min.y) / 100, 3), round((b.max.z - b.min.z) / 100, 3)], hulls=0, sink=sink, fab=True,
                         **({'capsule': list(CAPSULE.get(name, (.2, 3.)))} if slot[0] == 'T' else {})); log(('Kit', name, kit[name]))
    KIT_JSON.write_text(json.dumps(kit, indent=1))
if KIT_JSON.exists(): MESHES.update(json.loads(KIT_JSON.read_text()))


def fab_tint(sid, target, desat):
    m = next(FULL[p + sid]['albedo'] for p in ('leaf_', 'plant_', 'bark_') if p + sid in FULL); l = sum(x * y for x, y in zip(m, LUM)); return tuple(t / max(v + (l - v) * desat, 1e-3) for t, v in zip(target, m)), l


if 'kitmats' in S3:
    ensure_dir(MATS); ensure_dir(MATS + '/Instances')
    masters = {'Rock': surface_master('Rock'), 'Bark': surface_master('Bark'), 'Foliage': foliage_master()}; made = {}
    maps = lambda sid: {'Colour': u.load_asset(_tex(sid) + 'D'), 'Normal': u.load_asset(_tex(sid) + 'N'), 'AO Roughness': u.load_asset(_tex(sid) + 'M')}
    # The smaller mips keep the leaf area of the full one: without this thin blades fade away within 15 m.
    for sid in sorted({v[0] for v in LEAF.values()}):
        t = u.load_asset(_tex(sid) + 'D')
        if not t.get_editor_property('do_scale_mips_for_alpha_coverage'): prop(t, 'do_scale_mips_for_alpha_coverage', True); prop(t, 'alpha_coverage_thresholds', u.Vector4(0, 0, 0, .33)); lib.save_loaded_asset(t, False)
    for key, (sid, target, desat, dry, through, dark, foot, bend, high) in LEAF.items():
        t, l = fab_tint(sid, target, desat)
        made[key] = instance('MI_HC_' + key, masters['Foliage'], maps(sid), [('Desaturate', desat), ('Dry amount', dry), ('Light through leaves', through), ('Root darkness', dark), ('Root height (m)', foot), ('Wind bend', bend), ('Plant height (m)', high),
                                                                             ('Crown radius (m)', CROWN.get(key, .5)), ('Leaf brightness', l), ('Leaf fill far away', FILL.get(key, 1.)), ('Snow', .75 if key == 'hemlockleaf' else 1.), ('Snow from snowy ground', 1. if high > 5 else GROUND_SNOW.get(key, .3))], [('Tint', t)])
        o = made[key].get_editor_property('base_property_overrides')
        if o.get_editor_property('override_opacity_mask_clip_value'): prop(o, 'override_opacity_mask_clip_value', False); prop(made[key], 'base_property_overrides', o); M.update_material_instance(made[key]); lib.save_loaded_asset(made[key], False)
    for key, (sid, target, desat, moss, bend, high) in BARK.items():
        t, l = fab_tint(sid, target, desat)
        made[key] = instance('MI_HC_' + key, masters['Bark'], maps(sid), [('Desaturate', desat), ('Moss', moss), ('Ground blend height (m)', .35), ('Mesh height (m)', high), ('Buried share of the height', .15 / high), ('Mean brightness of the colour texture', l),
                                                                          ('Wind bend', bend), ('Plant height (m)', high)], [('Tint', t)])
        if bend: M.set_material_instance_static_switch_parameter_value(made[key], 'Tree wind', True); M.update_material_instance(made[key]); lib.save_loaded_asset(made[key], False)
    for sid, (kind, target, desat, rough, moss, blend, detail, snow) in LOOK_FAB.items():
        m = next(v for k, v in FULL.items() if v.get('source') == sid and k in USED_SCANS); high = m['size'][2]; l = sum(a * b for a, b in zip(m['albedo'], LUM))
        t = tuple(a / max(v + (l - v) * desat, 1e-3) for a, v in zip(target, m['albedo']))
        sca = [('Desaturate', desat), ('Roughness scale', rough), ('Snow', snow), ('Moss', moss), ('Ground blend height (m)', blend), ('Mesh height (m)', high), ('Buried share of the height', m['sink'] / high), ('Mean brightness of the colour texture', l), ('AO strength', 1.)]
        if kind == 'Rock': sca += [('Detail strength', detail), ('Detail tiling', m['metres_per_uv'] / .9)]
        made[sid] = instance('MI_HC_' + sid, masters[kind], maps(sid), sca, [('Tint', t)])
    for key in ('spruceleaf', 'hemlockleaf', 'xfplcbf'): snowy('MI_HC_' + key)
    made['back'] = made['rock_face_02_back'] = u.load_asset(MATS + '/Instances/MI_HC_rock_face_02_back')      # the landscape's tiling cliff rock, box-mapped at 3 m
    for name, m in json.loads(KIT_JSON.read_text()).items():
        mesh = u.load_asset(mesh_path(name)); used = []
        for i, s in enumerate(mesh.get_editor_property('static_materials')):
            slot_name = str(s.get_editor_property('material_slot_name')); old = s.get_editor_property('material_interface'); hint = slot_name + ' ' + (old.get_name() if old else '')
            if name in KIT and old and old.get_name().startswith('MI_HC_'): mesh.set_material(i, made[old.get_name()[6:]]); used.append((slot_name, old.get_name())); continue      # named in an earlier run
            if name in KIT: key = next(v for k, v in KIT[name][5].items() if k in hint)
            elif 'slots' in m: key = next(k for k in sorted(list(BARK) + list(LEAF), key=len, reverse=True) if slot_name.startswith(k))
            else: key = 'back' if slot_name.startswith('back') else m['source']
            if not (old and old.get_name().startswith('MI_HC_')) or name in USED_SCANS or 'slots' in m: mesh.set_material(i, made[key])
            used.append((slot_name, mesh.get_material(i).get_name()))
        if m['slot'][0] == 'G': b = mesh.get_editor_property('body_setup'); q = b.get_editor_property('default_instance'); q.import_text('(CollisionProfileName="NoCollision",CollisionEnabled=NoCollision)'); prop(b, 'default_instance', q)
        lib.save_loaded_asset(mesh, False); log(('Materials', name, used))

if 'kitlods' in S3:
    for k in ('M_HC_Foliage', 'M_HC_Bark'):
        mm = u.load_asset(MATS + '/' + k)
        if not mm.get_editor_property('used_with_nanite'): prop(mm, 'used_with_nanite', True); M.recompile_material(mm); lib.save_loaded_asset(mm, False); log(('Used with Nanite', k))
    # Measured in the biome (view 03, 23 December 2026): the plants' triangles cost 4 ms in the base and velocity passes, the trees' Lumen cards 1.8 ms.
    # So the plants switch detail sooner and get a fourth level from about 20 m on, and the trees get no Lumen cards (they stay in ray tracing).
    for name, m in json.loads(KIT_JSON.read_text()).items():
        mesh = u.load_asset(mesh_path(name))
        if m['slot'][0] == 'G' and len(KIT[name][3]) > 2:
            keep = sme.get_lod_reduction_settings(mesh, 0).get_editor_property('percent_triangles'); c = KIT[name][3]; shares = [keep] + [x / c[0] for x in c[1:]] + [.045]
            o = u.StaticMeshReductionOptions(); prop(o, 'auto_compute_lod_screen_size', False)
            prop(o, 'reduction_settings', [u.StaticMeshReductionSettings(percent_triangles=p, screen_size=s) for p, s in zip(shares, (1., .35, .14, .055))]); assert sme.set_lods(mesh, o) == 4, name
        if m['slot'][0] == 'T':
            bs = sme.get_lod_build_settings(mesh, 0)
            if bs.get_editor_property('max_lumen_mesh_cards') != 0: prop(bs, 'max_lumen_mesh_cards', 0); sme.set_lod_build_settings(mesh, 0, bs)
        # The pines stay on their own three card levels: Nanite thins crossed cards to sticks past 150 m. HC_TREE_LODS=1 puts every tree on plain levels.
        if m['slot'][0] == 'T' and name not in PINES and not os.environ.get('HC_TREE_LODS'):
            ns = mesh.get_editor_property('nanite_settings')
            prop(ns, 'shape_preservation', u.NaniteShapePreservation.PRESERVE_AREA); prop(ns, 'enabled', True); prop(ns, 'fallback_target', u.NaniteFallbackTarget.PERCENT_TRIANGLES); prop(ns, 'fallback_percent_triangles', min(1., 2500. / m['triangles']))
            sme.set_nanite_settings(mesh, ns, apply_changes=True); got = mesh.get_num_triangles(0)
            if got > 3500: prop(ns, 'fallback_percent_triangles', ns.get_editor_property('fallback_percent_triangles') * 2500. / got); sme.set_nanite_settings(mesh, ns, apply_changes=True)      # counted from a denser source
        elif m['slot'][0] == 'T' and name not in USED_SCANS: nanite(mesh, False)
        lib.save_loaded_asset(mesh, False); log(('Levels', name, [mesh.get_num_triangles(i) for i in range(mesh.get_num_lods())]))

if 'kitcheck' in S3:
    rows, bad = {}, []
    for name, m in json.loads(KIT_JSON.read_text()).items():
        mesh = u.load_asset(mesh_path(name)); b = mesh.get_bounding_box(); g = mesh.get_editor_property('body_setup').get_editor_property('agg_geom'); tree, plant = m['slot'][0] == 'T', m['slot'][0] == 'G'
        deps = {str(p) for p in _red().get_dependencies(mesh_path(name), u.AssetRegistryDependencyOptions(True, True, False, False, False)) or []}
        seen, todo = set(), list(deps)
        while todo:
            p = todo.pop()
            if p in seen or not p.startswith('/Game/'): continue
            seen.add(p); todo += [str(q) for q in _red().get_dependencies(p, u.AssetRegistryDependencyOptions(True, True, False, False, False)) or []]
        r = rows[name] = dict(slot=m['slot'], size=[round((b.max.x - b.min.x) / 100, 2), round((b.max.y - b.min.y) / 100, 2), round((b.max.z - b.min.z) / 100, 2)], low=round(b.min.z / 100, 2), nanite=bool(mesh.get_editor_property('nanite_settings').enabled), source_triangles=m['triangles'],
                             lods=[mesh.get_num_triangles(i) for i in range(mesh.get_num_lods())], hulls=len(g.get_editor_property('convex_elems')), capsules=len(g.get_editor_property('sphyl_elems')), ray_tracing=bool(mesh.get_editor_property('support_ray_tracing')),
                             materials=[mesh.get_material(i).get_name() for i in range(len(mesh.get_editor_property('static_materials')))], packs=sorted(p for p in seen if p.startswith(('/Game/Fab', '/Game/PN_', '/Game/Frost', '/Game/Black', '/Game/Mega')) or 'T_FAB_' in p and not p.startswith(FAB + '/')))
        ok = dict(size=all(abs(x - y) < .02 + .02 * y for x, y in zip(r['size'], m['size'])), collision=(r['capsules'] == 1 and not r['hulls']) if tree else (r['hulls'] == m['hulls'] and not r['capsules']), ours=all(x.startswith('MI_HC_') for x in r['materials']),
                  packs=not r['packs'], budget=r['source_triangles'] <= (60000 if tree and not r['nanite'] else 300000 if not plant else 3300), rt=not (plant and r['ray_tracing']))
        if not all(ok.values()): bad.append((name, [k for k, v in ok.items() if not v]))
        log(('Kit check', name, r))
    (test_out / 'kit.json').write_text(json.dumps(rows, indent=1)); log(('Kit result', 'all %d right' % len(rows) if not bad else 'FAILED ' + str(bad)))
