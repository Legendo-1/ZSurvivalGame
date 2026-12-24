"""Realism Step 3b, stage fabexport (run by step3.py; HC_LEVEL=L_HC_AssetTest): writes the chosen Fab scans that need work in Blender
(rocks and bare trees, Nanite) and every chosen texture out of the raw packs to Saved/HighCitadel/Step3b/raw. The packs stay as they
are; prepare_fab.py makes the game meshes and the 2K/4K textures from these files, and step3b.py imports them."""
import re
raw = out / 'Step3b/raw'; raw.mkdir(parents=True, exist_ok=True)
F3 = '/Game/Fab/Megascans/3D/'
SCANS = ('wfhkbgwbw', 'vefkehbva', 'ullqbb1ga', 'uchoab3fa', 'ulkiejkva', 'yicqdew', 'ydyqbjds', 'xfplcbf', 'rlthg', 'qlEtl', 'vdeled3va', 'ximcbcns')
PLANTS = ('wmqlahuqx', 'seEoW', 'rhDso', 'wlykecdia', 'vdknafgha', 'sjllX', 'rbdoo', 'slBjG', 'wk2oaeyqx', 'tdcrdbur')
only = [k for k in os.environ.get('HC_FAB', '').split(',') if k]
everything = [p.split('.')[0] for p in lib.list_assets('/Game/Fab/Megascans', True)]


def export(asset_, path, options=None):
    if path.exists() and not os.environ.get('HC_FORCE'): return
    t = u.AssetExportTask(); t.object = asset_; t.filename = str(path); t.automated = True; t.prompt = False; t.replace_identical = True
    if options: t.options = options
    ok = u.Exporter.run_asset_export_task(t); log(('Exported', path.name, ok, round(path.stat().st_size / 1e6, 1) if path.exists() else None)); assert ok, path


for sid in SCANS + PLANTS:
    if only and sid not in only: continue
    mine = [p for p in everything if ('_' + sid + '/') in p]
    if sid in SCANS:
        meshes_ = [p for p in mine if '/StaticMeshes/' in p]; best = next((p for p in meshes_ if 'tier_1' in p), meshes_[0])   # High where there is one: Raw is millions of triangles
        o = u.FbxExportOption(); prop(o, 'export_source_mesh', True); prop(o, 'collision', False); prop(o, 'level_of_detail', False); prop(o, 'vertex_color', False)
        export(u.load_asset(best), raw / (sid + '.fbx'), o)
    for p in mine:
        n = p.rsplit('/', 1)[1]
        if '/Textures/' in p and 'Billboard' not in p and not n.endswith('_H'):
            kind = n.rsplit('_', 1)[1]; export(u.load_asset(p), raw / ('%s_%s.png' % (sid, kind)))
    u.SystemLibrary.collect_garbage()
# ---- trees: textures of the spruce, hemlock, alder and pines, and the pieces of the Megaplant pines.
# The pines are Nanite assemblies: a skeletal trunk plus a list of branch pieces. prepare_pines.py joins them into plain static meshes.
SP = '/Game/PN_interactiveSpruceForest/Textures/MasterTextures/ModelTextures/'; HE = '/Game/Frostscape/Textures/T_Hemlock'; MP = '/Game/Megaplant_Library/'
TREE_TEXTURES = {'spruceleaf_B': SP + 'Leaf_A_02', 'spruceleaf_N': SP + 'Leaf_N', 'spruceleaf_X': SP + 'Leaf_AOSM', 'spruceleaf_O': SP + 'Leaf_O',
                 'sprucebark_B': SP + 'Bark_A_', 'sprucebark_N': SP + 'Bark_N', 'sprucebark_X': SP + 'Bark_AOSH',
                 'sprucebranch_B': SP + 'Branch_A', 'sprucebranch_N': SP + 'Branch_N', 'sprucebranch_X': SP + 'Branch_AOSH',
                 'hemlockleaf_B': HE + 'Leaves_Basecolor', 'hemlockleaf_N': HE + 'Leaves_Normal', 'hemlockleaf_X': HE + 'Leaves_ORSSA',
                 'hemlockbark_B': HE + 'Bark_Basecolor', 'hemlockbark_N': HE + 'Bark_Normal', 'hemlockbark_X': HE + 'Bark_ORM'}
for n in ('Tileable', 'TwoSided_Winter', 'TwoSided_Summer', 'Decoration'):
    for k, s in (('B', 'Albedo'), ('N', 'Normal'), ('X', 'Mask')):
        hit = [p for p in lib.list_assets('/Game/BlackAlder', True) if p.endswith('.T_BlackAlder_%s_%s' % (n, s))]
        if hit: TREE_TEXTURES['alder%s_%s' % (n.lower().replace('_', ''), k)] = hit[0].split('.')[0]
for tree in ('Tree_Baltic_Pine', 'Tree_Dead_Pine'):
    for p in lib.list_assets(MP + tree + '/Textures', True): TREE_TEXTURES['mega_' + p.rsplit('.', 1)[1]] = p.split('.')[0]
if not only or 'trees' in only:
    traw = raw / 'trees'; traw.mkdir(exist_ok=True)
    for n, p in TREE_TEXTURES.items(): export(u.load_asset(p), traw / (n + '.png')); u.SystemLibrary.collect_garbage()
    built = {}
    for path in ('Tree_Baltic_Pine/Tree_Baltic_Pine_01/Baltic_Pine_01_A', 'Tree_Baltic_Pine/Tree_Baltic_Pine_01/Baltic_Pine_01_B', 'Tree_Baltic_Pine/Tree_Baltic_Pine_01/Baltic_Pine_01_C',
                 'Tree_Baltic_Pine/Tree_Baltic_Pine_01/Baltic_Pine_01_D', 'Tree_Dead_Pine/Tree_Dead_Pine_01/Tree_Dead_Pine_A', 'Tree_Dead_Pine/Tree_Dead_Pine_01/Tree_Dead_Pine_C'):
        m = u.load_asset(MP + path); assert m, path; n = m.get_name(); export(m, traw / (n + '.fbx'))
        built[n] = {'assembly': m.get_editor_property('nanite_settings').export_text(), 'slots': [[str(s.get_editor_property('material_slot_name')), s.get_editor_property('material_interface').get_name()] for s in m.get_editor_property('materials')]}
        for q in sorted(set(re.findall(r'MeshObjectPath="([^".]+)', built[n]['assembly']))):
            part = u.load_asset(q); f = traw / (q.rsplit('/', 1)[1] + '.fbx'); export(part, f)
            built.setdefault('parts', {})[q.rsplit('/', 1)[1]] = [[str(s.get_editor_property('material_slot_name')), s.get_editor_property('material_interface').get_name()] for s in part.get_editor_property('materials' if isinstance(part, u.SkeletalMesh) else 'static_materials')]
    (traw / 'assemblies.json').write_text(json.dumps(built)); log(('Exported', 'assemblies', list(built)))

# ---- surfaces: the moss that M_HC_Rock grows, and the cliff rock tried as its detail.
if not only or 'surfaces' in only:
    for sid in ('smkmagnb', 'smokagcp'):
        for p in everything:
            n = p.rsplit('/', 1)[1]
            if ('_' + sid + '/') in p and '/Textures/' in p: export(u.load_asset(p), raw / ('%s_%s.png' % (sid, n.rsplit('_', 1)[1])))
