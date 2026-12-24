"""Step 3b probe (HC_PROBE_EXEC): how the Megaplant pines are built, and whether they turn into a plain static mesh.
Reads only; writes Saved/HighCitadel/Step3b/pine.json."""
root_ = '/Game/Megaplant_Library/'
info_ = {}
for path in ('Tree_Baltic_Pine/Tree_Baltic_Pine_01/Baltic_Pine_01_A', 'Tree_Dead_Pine/Tree_Dead_Pine_01/Tree_Dead_Pine_A'):
    found = [p.split('.')[0] for p in lib.list_assets(root_ + path.split('/')[0], True) if p.split('.')[0].endswith('/' + path.rsplit('/', 1)[1])]
    m = u.load_asset(found[0]); ns = m.get_editor_property('nanite_settings'); t = ns.export_text()
    r = info_[m.get_name()] = {'path': found[0], 'nanite_text_length': len(t), 'nanite_text': t[:6000], 'lods': m.get_lod_num() if hasattr(m, 'get_lod_num') else None}
    try:
        d = u.DynamicMesh(); o = u.GeometryScriptCopyMeshFromAssetOptions(); l = u.GeometryScriptMeshReadLOD()
        f = u.GeometryScript_AssetUtils
        d = f.copy_mesh_from_skeletal_mesh(m, d, o, l)
        d = d[0] if isinstance(d, tuple) else d
        r['base_triangles'] = d.get_triangle_count(); b = u.GeometryScript_MeshQueries.get_mesh_bounding_box(d); r['base_box'] = [b.min.to_tuple(), b.max.to_tuple()]
    except Exception as e: r['copy_error'] = repr(e)[:400]
    log(('Pine', m.get_name(), {k: v for k, v in r.items() if k != 'nanite_text'}, t[:700]))
info_['variants'] = [p.split('.')[0] for p in lib.list_assets(root_ + 'Tree_Baltic_Pine', True) if 'Pine_0' in p.rsplit('/', 1)[1] and u.EditorAssetLibrary.find_asset_data(p).asset_class_path.asset_name == 'SkeletalMesh']
log(info_['variants'])
(out / 'Step3b/pine.json').write_text(json.dumps(info_, indent=1))
# Which textures the tree materials use, and how many triangles the pine's branch pieces have.
trees_ = {}
AR = u.AssetRegistryHelpers.get_asset_registry()
hits_ = AR.get_assets(u.ARFilter(class_paths=[u.TopLevelAssetPath('/Script/Engine', 'StaticMesh')], package_paths=['/Game/PN_interactiveSpruceForest', '/Game/Frostscape', '/Game/BlackAlder', '/Game/Megaplant_Library/Tree_Baltic_Pine'], recursive_paths=True))
for d in hits_:
    n = str(d.asset_name)
    if not (n.endswith(('spruce_full_01', 'spruce_half_02', 'SM_Hemlock_E', 'SM_BlackAlder_Field_05')) or n.startswith('Branch')): continue
    m = d.get_asset(); b = m.get_bounding_box()
    r = trees_[str(d.package_name)] = {'lods': [m.get_num_triangles(i) for i in range(m.get_num_lods())], 'box': [b.min.to_tuple(), b.max.to_tuple()], 'slots': []}
    for s in m.get_editor_property('static_materials'):
        mi = s.get_editor_property('material_interface'); tex_ = {}
        if mi:
            for p in M.get_texture_parameter_names(mi):
                v = M.get_material_instance_texture_parameter_value(mi, p) if isinstance(mi, u.MaterialInstanceConstant) else M.get_material_default_texture_parameter_value(mi, p)
                tex_[str(p)] = v.get_path_name().split('.')[0] if v else None
        r['slots'].append([str(s.get_editor_property('material_slot_name')), mi.get_path_name().split('.')[0] if mi else None, tex_])
    log(('Tree', n, r['lods'], [s[:2] for s in r['slots']]))
(out / 'Step3b/trees.json').write_text(json.dumps(trees_, indent=1))
