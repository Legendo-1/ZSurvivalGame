"""Read-only audit of the Fab packs (probe.py, HC_PROBE_EXEC, HC_LEVEL=L_HC_AssetTest, HC_STREAM_TEXTURES=1): size, pivot, triangles per
LOD, Nanite, hulls, materials and textures of every candidate mesh -> Saved/HighCitadel/Step3b/packs.json, and one line-up shot per
group in the packs' own materials. HC_PACK_ROWS picks groups. The line-ups stand in the air above the test map; nothing is saved."""
s3b = out / 'Step3b'; s3b.mkdir(exist_ok=True)
FAB, SPR, FRO, ALD, MEG = '/Game/Fab/Megascans', '/Game/PN_interactiveSpruceForest/Meshes', '/Game/Frostscape/Meshes', '/Game/BlackAlder/Geometry/SimpleWind', '/Game/Megaplant_Library'
sme = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
def found(root, key=lambda p: True):
    return sorted(p.split('.')[0] for p in lib.list_assets(root, True) if '/Textures/' not in p and '/Materials/' not in p and key(p))
rows = {
    'rocks': [p for p in found(FAB + '/3D') if not any(k in p for k in ('Tree',))],
    'deadtrees': [p for p in found(FAB + '/3D') if 'Tree' in p] + [FRO + '/SM_DeadTree'],
    'spruce': found(SPR + '/full') + found(SPR + '/half'), 'sprucesmall': found(SPR + '/small'),
    'hemlock': found(FRO, lambda p: 'Hemlock' in p or 'Bush' in p), 'frostrocks': found(FRO, lambda p: 'Cliff' in p or 'Rock' in p),
    'alderfield': found(ALD, lambda p: 'Field' in p), 'alder': found(ALD, lambda p: 'Forest' in p or 'Sapling' in p),
    'pine': found(MEG + '/Tree_Baltic_Pine/Tree_Baltic_Pine_01', lambda p: 'PVE' not in p and 'Skeleton' not in p) + found(MEG + '/Tree_Dead_Pine/Tree_Dead_Pine_01', lambda p: 'PVE' not in p and 'Skeleton' not in p)}
for d in ('Bilberry', 'Bracken_Fern', 'Common_Fern', 'Cotton_Grass', 'Dead_Shrubs', 'Giant_Reed', 'Grass_Clumps', 'Reed_Grass', 'Tundra_Grass', 'Wheat_Grass'):
    rows[d.lower()] = found(FAB + '/Plants', lambda p, d=d: '/' + d + '_' in p)
only = [k for k in os.environ.get('HC_PACK_ROWS', '').split(',') if k]
report = json.loads((s3b / 'packs.json').read_text()) if (s3b / 'packs.json').exists() else {}
def shapes(m):
    # Not StaticMeshEditorSubsystem's counters: they crash the editor on the spruce meshes.
    b = m.get_editor_property('body_setup')
    if not b: return 'no body'
    s = b.get_editor_property('agg_geom'); return {k: len(s.get_editor_property(k)) for k in ('convex_elems', 'sphyl_elems', 'box_elems', 'sphere_elems') if len(s.get_editor_property(k))}
def material_info(m):
    r = dict(name=m.get_name() if m else None)
    if m:
        r['master'] = m.get_base_material().get_name(); r['blend'] = str(m.get_blend_mode()).split('.')[-1].split(':')[0]
        try: r['textures'] = {str(n): (lambda t: [t.get_path_name().split('.')[0], t.blueprint_get_size_x()] if isinstance(t, u.Texture2D) else str(t))(M.get_material_instance_texture_parameter_value(m, n)) for n in M.get_texture_parameter_names(m)} if isinstance(m, u.MaterialInstanceConstant) else {}
        except Exception as e: r['textures'] = str(e)[:80]
    return r
shots[:] = []; level_y = -1500.
for key, paths in rows.items():
    if only and key not in only: continue
    x = 0.; high = 0.; level_y -= 0.; made = []; base = (-180., -800. - 400. * len(shots), 420.)
    for p in paths:
        log(('Loading', p)); a_ = u.load_asset(p)
        if not isinstance(a_, (u.StaticMesh, u.SkeletalMesh)): log(('Skipped', p, type(a_).__name__)); continue
        st = isinstance(a_, u.StaticMesh); bb = a_.get_bounding_box() if st else None
        bo = a_.get_bounds(); lo = bb.min if st else bo.origin - bo.box_extent; hi = bb.max if st else bo.origin + bo.box_extent
        r = dict(cls=type(a_).__name__, size=[round((getattr(hi, k) - getattr(lo, k)) / 100, 2) for k in 'xyz'], low=[round(getattr(lo, k) / 100, 2) for k in 'xyz'], group=key)
        if st:
            n = a_.get_num_lods(); ns = a_.get_editor_property('nanite_settings')
            r.update(lods=[a_.get_num_triangles(i) for i in range(n)], nanite=bool(ns.enabled), hulls=shapes(a_), materials=[dict(slot=str(s.get_editor_property('material_slot_name')), **material_info(s.get_editor_property('material_interface'))) for s in a_.get_editor_property('static_materials')])
        else: r['materials'] = [dict(slot=str(s.get_editor_property('material_slot_name')), **material_info(s.get_editor_property('material_interface'))) for s in a_.get_editor_property('materials')]
        report[p] = r; log(('Pack mesh', key, a_.get_name(), r['cls'], r['size'], r['low'], r.get('lods'), 'nanite', r.get('nanite'), 'hulls', r.get('hulls'), 'mats', [(m['name'], m.get('master'), m.get('blend')) for m in r['materials']]))
        w = max(r['size'][0], .3); act = actors.spawn_actor_from_object(a_, vec(base[0] + x - r['low'][0], base[1], base[2] - r['low'][2]), u.Rotator(), True)
        made.append(a_.get_name()); x += w + max(.12 * w, .1); high = max(high, r['size'][2])
    if not made: continue
    half = max(x / 2, high / 2 * 16 / 9) * 1.08; dist = half / math.tan(math.radians(25))
    fl = actors.spawn_actor_from_object(u.load_asset('/Engine/BasicShapes/Plane'), vec(base[0] + x / 2, base[1], base[2]), u.Rotator(), True); fl.set_actor_scale3d(u.Vector(half * 3, half * 3, 1))
    (s3b / 'packs.json').write_text(json.dumps(report, indent=1))
    shots.append(['pack_' + key, base[0] + x / 2, base[1] - dist, base[2] + high * .55, 0, -2, 50, 1]); log(('Line-up', key, made))
(s3b / 'packs.json').write_text(json.dumps(report, indent=1))
