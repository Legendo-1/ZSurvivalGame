"""Realism Step 3, PCG (Specs/STEP3_ORGANIC_PALETTE.md, Placement). Run by step3.py. Stages:
  tables   S_HC_PaletteRow and DT_HC_Biome1_Palette: which meshes each layer uses. To swap in a Fab tree or plant, change the
           Mesh cell of its row (or add rows with weights) and generate again; no graph changes.
  graphs   T_HC_PCG_Masks (pcg_masks.py), PCG_BuildPad_Exclusion and the passes below
  pcgtest  all four passes in L_HC_AssetTest, on 100 m plots beside the hand-placed clusters
  grids    the two World Partition runtime grids of HighCitadel_Biome1
  beach    reimports SM_FellFence, which used to hold the script stumps and logs of the beach as well
  unplant  removes everything PCG planted in the biome map, before planting all areas again
  place    all passes on one area (HC_AREA = Moor, RiverGate, Town, Citadel), hero boulders of views 02 and 05, the terrace firs
Four graphs, because each writes to its own partition actors and so to its own runtime grid:
  PCG_HC_Pass1_Trees          Trees_Cliffs   not culled
  PCG_HC_Pass2_Rocks          Trees_Cliffs   not culled (boulders, slab outcrops, cliff faces)
  PCG_HC_Pass2_DeadWood       main grid      150 m (driftwood, stumps, logs, branches, rubble)
  PCG_HC_Pass3_GroundCover    main grid      50 to 100 m, wind off at 70 m
PCG 5.8 can't choose a runtime grid for its partition actors, so place() sets it on them after generating."""
SHARED_PCG = ENV + '/PCG'; PCG = folder + '/PCG'
TABLE = PCG + '/DT_HC_Biome1_Palette'; MASKS = PCG + '/T_HC_PCG_Masks'; ROW = SHARED_PCG + '/S_HC_PaletteRow'
MI = mi_path
# layer, row, mesh, weight, smallest and largest scale, metres sunk at scale 1, material (blank = the mesh's own), stand-in for
ROWS = [
    ('Boulder', 'R3_Boulder', 'SM_HC_Boulder_Large', 5, .5, 1.9, .30, '', ''), ('Boulder', 'R4_Nordic', 'SM_HC_Boulder_Nordic', 6, .6, 1.7, .22, '', ''),
    ('River', 'R3_River', 'SM_HC_Boulder_Large', 5, .4, 1.7, .22, '', ''), ('River', 'R4_River', 'SM_HC_Boulder_Nordic', 6, .5, 1.6, .15, '', ''),
    ('Slab', 'R5_Coast', 'SM_HC_Slab_Coast', 1, .26, .52, 1.4, '', ''),
    ('Strata', 'R5_Strata_Coast', 'SM_HC_Slab_Coast', 3, .30, .56, 3.4, '', ''), ('Strata', 'R5_Strata_Basalt', 'SM_HC_Cliff_Basalt', 4, 1.25, 2.3, 1.25, '', ''),      # tilted ledges with broken outlines (paintings 02 and 03)
    ('Crag', 'R5_Crag_A', 'SM_HC_Slab_Coast', 2, .13, .24, 1.6, '', ''), ('Crag', 'R5_Crag_B', 'SM_HC_Cliff_Basalt', 4, .7, 1.3, .4, '', ''),      # smaller blocks nested against the big ones
    ('Cliff', 'R2_Basalt', 'SM_HC_Cliff_Basalt', 1, 1.3, 2.8, .4, '', ''),
    # The quarry block is sawn flat: only on the steep walls of the gorge and the chasm (cliff_walk.py), where the slope hides its cut sides. Never on the moor.
    ('Gorge', 'R1_Quarry', 'SM_HC_Cliff_Quarry', 2, .9, 1.7, .8, '', ''), ('Gorge', 'R2_Gorge', 'SM_HC_Cliff_Basalt', 3, 1.3, 2.8, .4, '', ''),
    ('Spire', 'R3_SeaStack', 'SM_HC_SeaStack', 1, 3.6, 5.6, .5, '', ''),
    ('Rubble', 'R6_Debris', 'SM_HC_Debris', 6, .6, 1.8, .065, '', ''), ('Rubble', 'R6_Rubble_A', 'SM_HC_Boulder_Large', 4, .12, .34, .12, '', ''), ('Rubble', 'R6_Rubble_B', 'SM_HC_Boulder_Nordic', 3, .12, .32, .15, '', ''),
    ('Driftwood', 'D2_Drift', 'SM_HC_Driftwood', 4, .9, 1.9, .06, 'MI_HC_Driftwood', ''), ('Driftwood', 'D1_Drift', 'SM_HC_Log', 2, .7, 1.3, .16, 'MI_HC_Driftwood_Log', ''),
    ('Driftwood', 'D4_Drift', 'SM_HC_Stump_Gnarled', 5, .7, 1.4, .08, 'MI_HC_ximcbcns', ''),
    ('DriftPebbles', 'D2_Drift_P', 'SM_HC_Driftwood', 4, 1.3, 2.3, -.13, 'MI_HC_Driftwood', ''), ('DriftPebbles', 'D1_Drift_P', 'SM_HC_Log', 3, .8, 1.4, -.04, 'MI_HC_Driftwood_Log', ''),
    ('DriftPebbles', 'D4_Drift_P', 'SM_HC_Stump_Gnarled', 5, .8, 1.5, -.08, 'MI_HC_ximcbcns', ''),
    ('DeadWood', 'D1_Log', 'SM_HC_Log', 3, .7, 1.1, .14, '', ''), ('DeadWood', 'D3_Stump', 'SM_HC_Stump', 4, .7, 1.25, .14, '', ''),
    ('Tree', 'T2_Spruce_A', 'SM_HC_Spruce_Full', 10, .9, 1.7, .15, '', ''), ('Tree', 'T2_Spruce_B', 'SM_HC_Spruce_Tall', 5, .8, 1.3, .15, '', ''), ('Tree', 'T2_Hemlock', 'SM_HC_Hemlock', 4, .55, .95, .15, '', ''),
    ('Tree', 'T1_Pine_Few', 'SM_HC_Pine_C', 1, .6, .9, .12, '', ''),      # no dead pines (SM_HC_Snag_A): 10 m and more of bare trunk reads as a telephone pole
    ('Sapling', 'T2_Young_Spruce', 'SM_HC_Spruce_Full', 3, .26, .50, .15, '', ''), ('Sapling', 'T2_Young_Tall', 'SM_HC_Spruce_Tall', 4, .17, .36, .15, '', ''), ('Sapling', 'T2_Young_Hemlock', 'SM_HC_Hemlock', 2, .12, .22, .15, '', ''),
    ('Pine', 'T1_Pine_B', 'SM_HC_Pine_B', 4, .45, .80, .12, '', ''), ('Pine', 'T1_Pine_C', 'SM_HC_Pine_C', 4, .45, .85, .12, '', ''),
    ('Pine', 'T2_Edge_Spruce', 'SM_HC_Spruce_Tall', 2, .65, 1.05, .15, '', ''), ('Pine', 'T2_Edge_Hemlock', 'SM_HC_Hemlock', 2, .42, .66, .15, '', ''),      # darker, narrower crowns between the pines of a skyline
    ('DeadTree', 'T3_Hawthorn', 'SM_HC_DeadTree_Pruned', 1, .7, 1.15, .15, '', ''),
    ('Tussock', 'G1_Gold', 'SM_HC_Grass_Gold', 6, 1.1, 1.9, .02, '', ''), ('Tussock', 'G1_Clump', 'SM_HC_Grass_Clump', 5, 1.6, 2.8, .03, '', ''), ('Tussock', 'G1_Tall', 'SM_HC_Grass_Tall', 2, .6, 1.0, .05, '', ''),
    ('Heather', 'G2_Heather', 'SM_HC_Heather', 9, 1.0, 1.9, .02, '', ''), ('Heather', 'G5_Shrub', 'SM_HC_DeadShrub', 1, .7, 1.2, .05, '', ''),
    ('Bracken', 'G3_Bracken', 'SM_HC_Bracken', 3, .8, 1.3, .04, '', ''), ('Bracken', 'G3_Fern', 'SM_HC_Fern', 2, .6, 1.0, .03, '', ''),
    ('Reeds', 'G4_Reeds', 'SM_HC_Reeds', 12, .27, .48, .04, '', ''), ('Reeds', 'G4_Cotton', 'SM_HC_CottonGrass', 2, .8, 1.2, .02, '', ''), ('Reeds', 'G1_Bog_Gold', 'SM_HC_Grass_Gold', 20, .9, 1.5, .02, '', ''), ('Reeds', 'G1_Bog_Clump', 'SM_HC_Grass_Clump', 26, 1.6, 2.8, .03, '', ''), ('Reeds', 'G1_Sedge', 'SM_HC_Grass_Tall', 12, .5, .85, .05, '', ''),
]


# ------------------------------------------------------------------ helpers
def sel(text, cls=None):
    """An attribute selector from its text form, as typed in the editor: Layer, $Density, $Rotation.Up, $Color.R"""
    s = (cls or u.PCGAttributePropertyInputSelector)(); s.import_text('PCGBegin(%s)PCGEnd' % text); return s


OUT = lambda t: sel(t, u.PCGAttributePropertyOutputSelector)
OUT0 = lambda t: sel(t, u.PCGAttributePropertyOutputNoSourceSelector)


def constant(kind, value):
    c = u.PCGMetadataTypesConstantStruct(); T = u.PCGMetadataTypes
    prop(c, 'type', {'double': T.DOUBLE, 'name': T.NAME, 'vector': T.VECTOR}[kind])
    prop(c, {'double': 'double_value', 'name': 'name_value', 'vector': 'vector_value'}[kind], value); return c


class PG:
    """Builds a PCG graph from scratch."""
    def __init__(self, path, grid=None):
        home, name = path.rsplit('/', 1); ensure_dir(home)
        self.g = u.load_asset(path) if lib.does_asset_exist(path) else tools.create_asset(name, home, u.PCGGraph, None)
        assert self.g, path
        nodes = [n for n in self.g.get_editor_property('nodes')]
        for n in nodes: self.g.remove_node(n)
        if grid: prop(self.g, 'use_hierarchical_generation', True); prop(self.g, 'hi_gen_grid_size', getattr(u.PCGHiGenGrid, 'GRID%d' % grid))
        self.i, self.o, self.x = self.g.get_input_node(), self.g.get_output_node(), 0
    def add(self, cls, title='', at=0, **kw):
        n, s = self.g.add_node_of_type(cls)
        for k, v in kw.items(): prop(s, k, v)
        self.x += 260
        try:
            n.set_node_position(self.x, at * 260)
            if title: prop(n, 'node_title', title)
        except Exception: pass
        return n, s
    @staticmethod
    def pins(n, side): return [str(p.get_editor_property('properties').get_editor_property('label')) for p in n.get_editor_property(side + '_pins')]
    def wire(self, a, b, out='Out', into='In'):
        """PCG only logs a connection to a pin that isn't there, so check first."""
        assert out in self.pins(a, 'output'), (self.g.get_name(), a.get_name(), 'has no output', out, self.pins(a, 'output'))
        assert into in self.pins(b, 'input'), (self.g.get_name(), b.get_name(), 'has no input', into, self.pins(b, 'input'))
        self.g.add_edge(a, out, b, into); return b
    def then(self, a, cls, title='', at=0, out='Out', into='In', **kw):
        n, s = self.add(cls, title, at, **kw); self.wire(a, n, out, into); return n
    def save(self): self.g.force_notification_for_editor(); lib.save_loaded_asset(self.g, False); return self.g
    # -- recurring steps
    def keep(self, a, attribute, low=None, high=None, title='', at=0, out='Out'):
        """Keep the points whose attribute lies between low and high."""
        for value, op in ((low, u.PCGAttributeFilterOperator.GREATER_OR_EQUAL), (high, u.PCGAttributeFilterOperator.LESSER_OR_EQUAL)):
            if value is None: continue
            n, s = self.add(u.PCGAttributeFilteringSettings, title or '%s %s %g' % (attribute, '>=' if value is low and op == u.PCGAttributeFilterOperator.GREATER_OR_EQUAL else '<=', value), at,
                            operator=op, target_attribute=sel(attribute), use_constant_threshold=True, attribute_types=constant('double', float(value)))
            prop(s, 'warn_on_data_missing_attribute', False)
            self.wire(a, n, out, 'In'); a, out = n, 'InsideFilter'
        return a, out
    def chance(self, a, name, low=0., high=1., at=0, out='Out'):
        """A random number per point in an attribute."""
        n, s = self.add(u.PCGAttributeNoiseSettings, name, at, input_source=sel('$Density'), output_target=OUT(name), mode=u.PCGAttributeNoiseMode.SET, noise_min=low, noise_max=high)
        self.wire(a, n, out, 'In'); return n
    def maths(self, a, op, target, x, y=None, z=None, at=0, out='Out'):
        kw = dict(operation=op, input_source1=sel(x), output_target=OUT(target))
        if y: kw['input_source2'] = sel(y)
        if z: kw['input_source3'] = sel(z)
        n, s = self.add(u.PCGMetadataMathsSettings, '', at, **kw)
        pins = [str(p.get_editor_property('properties').get_editor_property('label')) for p in n.get_editor_property('input_pins')]
        used = [p for p in pins if not p.lower().startswith(('overrides', 'execution'))][:1 + bool(y) + bool(z)]
        for p in used: self.wire(a, n, out, p)
        return n
    def attribute(self, a, name, kind, value, at=0, out='Out'):
        n, s = self.add(u.PCGAddAttributeSettings, name, at, output_target=OUT(name), attribute_types=constant(kind, value)); self.wire(a, n, out, 'In'); return n
    def patches(self, a, size, name, at=0, out='Out'):
        """Smooth noise in patches of about size metres, 0 to 1."""
        n, s = self.add(u.PCGSpatialNoiseSettings, '%s, %g m patches' % (name, size), at, mode=u.PCGSpatialNoiseMode.PERLIN2D, iterations=3, contrast=2.2, value_target=OUT0(name),
                        transform=u.Transform(scale=u.Vector(1, 1, 1) * (100. / size)))   # the node's own unit is 100 m
        self.wire(a, n, out, 'In'); return n
    def scatter(self, ground, per_m2, extent, loose=1., at=0, title='Scatter'):
        n, s = self.add(u.PCGSurfaceSamplerSettings, title, at, points_per_squared_meter=per_m2, point_extents=u.Vector(extent, extent, extent), looseness=loose, unbounded=False)
        self.wire(ground, n, 'Out', 'Surface'); return n
    def subgraph(self, a, graph, at=0, out='Out'):
        n, s = self.add(u.PCGSubgraphSettings, graph.get_name(), at); s.set_subgraph(graph); self.wire(a, n, out, 'In'); return n
    def pick(self, a, table, layer, at=0, out='Out', factor=None):
        """Give every point a weighted random row of the palette, its size and its depth in the ground."""
        rows, s = self.add(u.PCGAttributeFilteringSettings, 'Palette: ' + layer, at + 1, operator=u.PCGAttributeFilterOperator.EQUAL, target_attribute=sel('Layer'),
                           use_constant_threshold=True, attribute_types=constant('name', layer)); self.wire(table, rows, 'Out', 'In')
        m, s = self.add(u.PCGMatchAndSetAttributesSettings, 'Pick a mesh', at, match_attributes=False, use_weight_attribute=True, weight_attribute=sel('Weight'))
        self.wire(a, m, out, 'In'); self.wire(rows, m, 'InsideFilter', 'Match Data')
        r = self.chance(m, 'Size', at=at); O = u.PCGMetadataMathsOperation
        r = self.maths(r, O.LERP, 'Scale', 'ScaleMin', 'ScaleMax', 'Size', at); r = self.maths(r, O.MULTIPLY, 'Scale', 'Scale', factor, None, at) if factor else r
        r = self.maths(r, O.MULTIPLY, '$Scale', 'Scale', 'One', None, at)
        return self.maths(r, O.MUL_ADD, '$Position.Z', '$Position.Z', 'Scale', 'SinkCm', at)
    def turn(self, a, yaw=(0, 360), tilt=0., upright=False, at=0, out='Out'):
        n, s = self.add(u.PCGTransformPointsSettings, 'Turn', at, rotation_min=u.Rotator(pitch=-tilt, yaw=yaw[0], roll=-tilt), rotation_max=u.Rotator(pitch=tilt, yaw=yaw[1], roll=tilt), absolute_rotation=upright)
        self.wire(a, n, out, 'In'); return n
    def nest(self, a, table, spots, at=0, title='Crags'):
        """Smaller blocks against a big one: one copy per spot (lowest and highest offset along its own axes, metres), turned a little."""
        for k, (lo, hi) in enumerate(spots):
            n, s = self.add(u.PCGTransformPointsSettings, '%s %d' % (title, k + 1), at + k, offset_min=u.Vector(*(100. * v for v in lo)), offset_max=u.Vector(*(100. * v for v in hi)), absolute_offset=False,
                            rotation_min=u.Rotator(pitch=-7, yaw=-13, roll=-15), rotation_max=u.Rotator(pitch=13, yaw=13, roll=15), absolute_rotation=False)
            self.wire(a, n, 'Out', 'In'); self.spawn(self.pick(n, table, 'Crag', at + k), at + k, title=title)
    def apart(self, a, at=0, out='Out', share=1.):
        """Drop meshes that would grow into each other, the smaller ones first. share: how much of their width counts (crowns may touch)."""
        b, s = self.add(u.PCGBoundsFromMeshSettings, 'Real bounds', at, mesh_attribute=sel('Mesh')); self.wire(a, b, out, 'In')
        if share < 1: b = self.then(b, u.PCGBoundsModifierSettings, 'Crowns may touch', at, mode=u.PCGBoundsModifierMode.SCALE, bounds_min=u.Vector(share, share, 1), bounds_max=u.Vector(share, share, 1))
        return self.then(b, u.PCGSelfPruningSettings, 'Keep apart', at)
    def spawn(self, a, at=0, out='Out', cull=0, wind=False, solid=True, materials=False, title='Spawn', instanced=False):
        n, s = self.add(u.PCGStaticMeshSpawnerSettings, title, at); s.set_mesh_selector_type(u.PCGMeshSelectorByAttribute)
        m = s.get_editor_property('mesh_selector_parameters'); prop(m, 'attribute_name', 'Mesh')
        if materials: prop(m, 'use_attribute_material_overrides', True); prop(m, 'material_override_attributes', ['Material'])
        d = m.get_editor_property('template_descriptor')
        prop(d, 'instance_end_cull_distance', int(cull * 100)); prop(d, 'instance_start_cull_distance', int(cull * 85))
        prop(d, 'mobility', u.ComponentMobility.STATIC)
        if wind: prop(d, 'world_position_offset_disable_distance', 7000 if solid else 3500)
        if instanced: prop(d, 'component_class', u.HierarchicalInstancedStaticMeshComponent)   # plants without Nanite
        if wind and solid: prop(d, 'shadow_cache_invalidation_behavior', u.ShadowCacheInvalidationBehavior.STATIC)       # swaying crowns don't redraw their shadows
        if solid: prop(d, 'use_default_collision', True)
        else:
            b = d.get_editor_property('body_instance'); b.import_text('(CollisionProfileName="NoCollision",CollisionEnabled=NoCollision)'); prop(d, 'body_instance', b); prop(d, 'use_default_collision', False)
        if instanced: prop(d, 'visible_in_ray_tracing', False); prop(d, 'cast_shadow', False)       # moving blades redraw the shadow maps every frame; contact shadows ground them
        prop(m, 'template_descriptor', d); self.wire(a, n, out, 'In'); return n
    def table(self, at=0):
        return self.add(u.PCGLoadDataTableSettings, 'Biome 1 palette', at, data_table=u.load_asset(TABLE), output_type=u.PCGExclusiveDataType.PARAM, synchronous_load=True)[0]
    def ground(self, at=0):
        n, s = self.add(u.PCGGetLandscapeSettings, 'Landscape and its layers', at); return n
    def clear_ground(self, a, exclusion, at=0): return self.subgraph(a, exclusion, at)


# ------------------------------------------------------------------ the palette table
if 'tables' in S3:
    for d in (SHARED_PCG, PCG, ENV + '/Test'): ensure_dir(d)
    # Meshes without hulls never block: branch piles and plants.
    for name, m in MESHES.items():
        mesh = u.load_asset(mesh_path(name))
        if m['hulls'] == 0 and not m.get('capsule'):
            b = mesh.get_editor_property('body_setup'); inst = b.get_editor_property('default_instance'); inst.import_text('(CollisionProfileName="NoCollision",CollisionEnabled=NoCollision)')
            prop(b, 'default_instance', inst); lib.save_loaded_asset(mesh, False)
    struct = u.HCStep3Lib.make_row_struct(ROW, ['Layer:name', 'Mesh:mesh', 'Weight:int', 'ScaleMin:float', 'ScaleMax:float', 'SinkCm:float', 'One:float', 'Material:material', 'StandInFor:name'])
    assert struct, 'row struct'; lib.save_loaded_asset(struct, False)
    if lib.does_asset_exist(TABLE): dt = u.load_asset(TABLE)
    else:
        f = u.DataTableFactory(); prop(f, 'struct', struct); dt = tools.create_asset(TABLE.rsplit('/', 1)[1], PCG, u.DataTable, f)
    full = lambda p: '%s.%s' % (p, p.rsplit('/', 1)[1]) if p else ''
    data = [{'Name': row, 'Layer': layer, 'Mesh': full(mesh if mesh.startswith('/') else mesh_path(mesh)), 'Weight': w, 'ScaleMin': a, 'ScaleMax': b, 'SinkCm': -100. * sink, 'One': 1.,
             'Material': full(MI(mat)) if mat else '', 'StandInFor': stand} for layer, row, mesh, w, a, b, sink, mat, stand in ROWS]
    assert u.DataTableFunctionLibrary.fill_data_table_from_json_string(dt, json.dumps(data)), 'table import'
    lib.save_loaded_asset(dt, False)
    names = [str(n) for n in u.DataTableFunctionLibrary.get_data_table_row_names(dt)]
    log(('Palette table', len(names), 'rows', u.DataTableFunctionLibrary.export_data_table_to_json_string(dt)[:420] if hasattr(u.DataTableFunctionLibrary, 'export_data_table_to_json_string') else names))

if 'graphs' in S3:
    t = import_texture(G / 'pcg_masks.png', PCG, 'T_HC_PCG_Masks', False, TC.TC_VECTOR_DISPLACEMENTMAP, clamp=True)
    prop(t, 'mip_gen_settings', u.TextureMipGenSettings.TMGS_NO_MIPMAPS); lib.save_loaded_asset(t, False)
    # ---- PCG_BuildPad_Exclusion: reads the mask into $Color and drops every point on a route, pad, ruin or water.
    e = PG(SHARED_PCG + '/PCG_BuildPad_Exclusion')
    img, s = e.add(u.PCGTextureSamplerSettings, 'Masks of the biome', 1, use_absolute_transform=True, transform=u.Transform(scale=u.Vector(100000, 100000, 1)),
                   use_density_source_channel=False, filter=u.PCGTextureFilter.POINT, force_editor_only_cpu_sampling=True, synchronous_load=True)
    s.set_texture(t) if hasattr(s, 'set_texture') else prop(s, 'texture', t)
    smp, s = e.add(u.PCGSampleTextureSettings, 'Read masks', 0, density_merge_function=u.PCGDensityMergeOperation.IGNORE if hasattr(u.PCGDensityMergeOperation, 'IGNORE') else u.PCGDensityMergeOperation.SET)
    e.wire(e.i, smp, 'In', 'Point'); e.wire(img, smp, 'Out', 'BaseTexture')
    a, out_ = e.keep(smp, '$Color.R', None, .3, 'Off routes, pads, ruins and water'); e.wire(a, e.o, out_, 'Out'); exclusion = e.save()
    # The same reading without the exclusion, for driftwood and cliffs that stand at the water's edge.
    e = PG(SHARED_PCG + '/PCG_ReadMasks')
    img, s = e.add(u.PCGTextureSamplerSettings, 'Masks of the biome', 1, use_absolute_transform=True, transform=u.Transform(scale=u.Vector(100000, 100000, 1)),
                   use_density_source_channel=False, filter=u.PCGTextureFilter.POINT, force_editor_only_cpu_sampling=True, synchronous_load=True)
    s.set_texture(t) if hasattr(s, 'set_texture') else prop(s, 'texture', t)
    smp, s = e.add(u.PCGSampleTextureSettings, 'Read masks', 0); e.wire(e.i, smp, 'In', 'Point'); e.wire(img, smp, 'Out', 'BaseTexture'); e.wire(smp, e.o, 'Out', 'Out'); reading = e.save()

    # ---- Pass 2, rocks: boulders on the moor and valley, slab outcrops, cliff faces.
    g = PG(PCG + '/PCG_HC_Pass2_Rocks', 256); land, table = g.ground(3), g.table(5)
    a = g.scatter(land, .026, 60, 1., 0, 'Boulders'); a = g.subgraph(a, exclusion, 0)
    a, o_ = g.keep(a, 'Shingle', None, .2, 'Not on the shingle', 0); a, o_ = g.keep(a, '$Color.G', None, .05, 'Not on the beach', 0, o_)
    a, o_ = g.keep(a, '$Rotation.Up.Z', .80, None, 'Under 37 degrees', 0, o_); a = g.patches(a, 26, 'Patch', 0, o_)
    a, o_ = g.keep(a, 'Patch', .42, None, 'Boulder fields', 0); a, o_ = g.keep(a, '$Color.B', None, .1, 'Not in the outcrops', 0, o_)
    a = g.pick(a, table, 'Boulder', 0, o_); a = g.turn(a, tilt=9, at=0); a = g.apart(a, 0); g.spawn(a, 0, title='Boulders')
    a = g.scatter(land, .16, 50, 1., 18, 'River stones'); a = g.subgraph(a, reading, 18); a, o_ = g.keep(a, '$Color.A', .26, .34, 'Banks of the river', 18); a = g.patches(a, 7, 'Patch', 18, o_); a, o_ = g.keep(a, 'Patch', .40, None, 'In groups', 18)
    a = g.pick(a, table, 'River', 18, o_); a = g.turn(a, tilt=12, at=18); a = g.apart(a, 18, share=.7); g.spawn(a, 18, title='River stones')
    a = g.scatter(land, .012, 90, 1., 6, 'Slabs'); a = g.subgraph(a, exclusion, 6); a, o_ = g.keep(a, '$Color.B', .15, None, 'In the outcrops', 6)
    r, s = g.add(u.PCGAttributeRemapSettings, 'Lean of this outcrop', 6, input_source=sel('$Color.B'), output_target=OUT('Yaw'))
    for k, v in (('InRangeMin', .2), ('InRangeMax', 1.), ('OutRangeMin', 0.), ('OutRangeMax', 360.)): prop(s, k, v)
    g.wire(a, r, o_, 'In'); a = g.chance(r, 'Wobble', -9, 9, 6); a = g.maths(a, u.PCGMetadataMathsOperation.ADD, 'Yaw', 'Yaw', 'Wobble', None, 6)
    a = g.chance(a, 'Dip', -30, -12, 6); a = g.chance(a, 'Pitch', -5, 5, 6)
    n, s = g.add(u.PCGMetadataMakeRotatorSettings, 'Lean', 6, operation=u.PCGMetadataMakeRotatorOp.MAKE_ROT_FROM_ANGLES, input_source1=sel('Dip'), input_source2=sel('Pitch'), input_source3=sel('Yaw'), output_target=OUT('$Rotation'))
    for p in n.get_editor_property('input_pins')[:3]: g.wire(a, n, 'Out', str(p.get_editor_property('properties').get_editor_property('label')))
    a = g.pick(n, table, 'Slab', 6); g.spawn(a, 6, title='Slab outcrops'); g.nest(n, table, (((2.6, -2.2, -.6), (3.8, -.6, .4)), ((-3.8, .6, -.6), (-2.6, 2.4, .4))), 7, 'Crags at the slabs')
    a = g.scatter(land, .02, 60, 1., 15, 'Strata'); a = g.subgraph(a, exclusion, 15); a, o_ = g.keep(a, '$Color.B', .15, None, 'In the outcrops', 15)
    r, s = g.add(u.PCGAttributeRemapSettings, 'Lean of this outcrop', 15, input_source=sel('$Color.B'), output_target=OUT('Yaw'))
    for k, v in (('InRangeMin', .2), ('InRangeMax', 1.), ('OutRangeMin', -90.), ('OutRangeMax', 270.)): prop(s, k, v)       # the block's length points where the slabs lean
    g.wire(a, r, o_, 'In'); a = g.chance(r, 'Wobble', -27, 27, 15); a = g.maths(a, u.PCGMetadataMathsOperation.ADD, 'Yaw', 'Yaw', 'Wobble', None, 15)
    a = g.chance(a, 'Rise', 12, 36, 15); a = g.chance(a, 'Roll', -17, 17, 15)
    n, s = g.add(u.PCGMetadataMakeRotatorSettings, 'Stand on end', 15, operation=u.PCGMetadataMakeRotatorOp.MAKE_ROT_FROM_ANGLES, input_source1=sel('Roll'), input_source2=sel('Rise'), input_source3=sel('Yaw'), output_target=OUT('$Rotation'))
    for p in n.get_editor_property('input_pins')[:3]: g.wire(a, n, 'Out', str(p.get_editor_property('properties').get_editor_property('label')))
    a = g.pick(n, table, 'Strata', 15); g.spawn(a, 15, title='Tilted strata')
    # Beside its raised end (x = along the block): one a little longer, one a little shorter, one under it. So the end reads as broken columns, not a box.
    g.nest(n, table, (((.9, 1.2, -.5), (2.1, 2.1, .5)), ((-.4, -2.2, -.6), (1.0, -1.3, .4)), ((.2, -.7, -1.9), (1.4, .7, -1.2))), 16)
    a = g.scatter(land, .035, 100, .9, 9, 'Cliff faces'); a = g.subgraph(a, reading, 9); a, o_ = g.keep(a, '$Color.A', .38, .65, 'Cliffs of the mask', 9)
    a = g.attribute(a, 'UpV', 'vector', u.Vector(0, 0, 1), 9, o_); a = g.maths(a, u.PCGMetadataMathsOperation.MULTIPLY, 'Face', '$Rotation.Up', 'OneV', None, 9) if False else a
    n, s = g.add(u.PCGMetadataMakeRotatorSettings, 'Face out of the slope', 9, operation=u.PCGMetadataMakeRotatorOp.MAKE_ROT_FROM_YZ, input_source1=sel('$Rotation.Up'), input_source2=sel('UpV'), output_target=OUT('$Rotation'))
    for p in n.get_editor_property('input_pins')[:2]: g.wire(a, n, 'Out', str(p.get_editor_property('properties').get_editor_property('label')))
    a = g.turn(n, (-16, 16), 7, at=9); f, fo = g.keep(a, '$Color.A', None, .46, 'Shore and headland', 9); f = g.pick(f, table, 'Cliff', 9, fo); g.spawn(f, 9, title='Cliff faces')
    f, fo = g.keep(a, '$Color.A', .46, None, 'Walls of the gorge', 14); f = g.pick(f, table, 'Gorge', 14, fo); g.spawn(f, 14, title='Gorge walls')
    # The pinnacle of painting 01: big closed rocks, stretched upright, tallest in the middle.
    a = g.scatter(land, .022, 100, .8, 12, 'Spire'); a = g.subgraph(a, reading, 12); a, o_ = g.keep(a, '$Color.A', .68, None, 'Top of the sea stack', 12)
    r, s = g.add(u.PCGAttributeRemapSettings, 'Taller in the middle', 12, input_source=sel('$Color.A'), output_target=OUT('Rise'))
    for k, v in (('InRangeMin', .7), ('InRangeMax', 1.), ('OutRangeMin', .34), ('OutRangeMax', 1.15)): prop(s, k, v)
    g.wire(a, r, o_, 'In'); a = g.turn(r, tilt=9, upright=True, at=12); a = g.pick(a, table, 'Spire', 12, factor='Rise')
    a = g.attribute(a, 'Stretch', 'double', 1.25, 12); a = g.maths(a, u.PCGMetadataMathsOperation.MULTIPLY, '$Scale.Z', '$Scale.Z', 'Stretch', None, 12); g.spawn(a, 12, title='Sea stack'); g.save()

    # ---- Pass 2, dead wood and rubble.
    g = PG(PCG + '/PCG_HC_Pass2_DeadWood', 128); land, table = g.ground(3), g.table(5)
    a = g.scatter(land, .10, 50, 1., 0, 'Driftwood'); a = g.subgraph(a, reading, 0); a, o_ = g.keep(a, '$Color.G', .12, None, 'Storm line of the loch', 0)
    a = g.chance(a, 'Luck', 0, 1, 0, o_); a = g.maths(a, u.PCGMetadataMathsOperation.SUBTRACT, 'Luck', '$Color.G', 'Luck', None, 0); a, o_ = g.keep(a, 'Luck', 0, None, 'More on the beach', 0)
    f, fo = g.keep(a, '$Color.A', .1, .35, 'On the loose pebbles', 1, o_); f = g.pick(f, table, 'DriftPebbles', 1, fo); f = g.turn(f, tilt=4, at=1); f = g.apart(f, 1); g.spawn(f, 1, cull=150, materials=True, title='Driftwood on the pebbles')
    f, fo = g.keep(a, '$Color.A', None, .1, 'Beside them', 0, o_); a = g.pick(f, table, 'Driftwood', 0, fo); a = g.turn(a, tilt=5, at=0); a = g.apart(a, 0); g.spawn(a, 0, cull=150, materials=True, title='Driftwood')
    a = g.scatter(land, .02, 50, 1., 6, 'Stumps and logs'); a = g.subgraph(a, exclusion, 6); a, o_ = g.keep(a, 'Forest', .25, None, 'On the forest floor', 6); a, o_ = g.keep(a, '$Rotation.Up.Z', .82, None, 'Under 35 degrees', 6, o_)
    a = g.pick(a, table, 'DeadWood', 6, o_); a = g.turn(a, tilt=4, at=6); a = g.apart(a, 6); g.spawn(a, 6, cull=150, title='Stumps, logs and branches')
    a = g.scatter(land, .14, 20, 1., 9, 'Rubble'); a = g.subgraph(a, exclusion, 9); a = g.patches(a, 9, 'Patch', 9); a, o_ = g.keep(a, 'Patch', .74, None, 'In patches', 9); a, o_ = g.keep(a, '$Rotation.Up.Z', .72, None, 'Under 44 degrees', 9, o_)
    a = g.pick(a, table, 'Rubble', 9, o_); a = g.turn(a, tilt=14, at=9); g.spawn(a, 9, cull=150, title='Rubble'); g.save()

    # ---- Pass 1, trees: forest floor first, thin elsewhere, none above the treeline.
    g = PG(PCG + '/PCG_HC_Pass1_Trees', 256); land, table = g.ground(3), g.table(5)
    a = g.scatter(land, .11, 80, 1., 0, 'Trees'); a = g.subgraph(a, exclusion, 0)
    f, fo = g.keep(a, '$Color.A', .09, .15, 'Young trees only', 15); f, fo = g.keep(f, '$Rotation.Up.Z', .79, None, 'Under 38 degrees', 15, fo); f = g.patches(f, 16, 'Group', 15, fo); f, fo = g.keep(f, 'Group', .52, None, 'In groups', 15); f = g.chance(f, 'Few', 0, 1, 15, fo); f, fo = g.keep(f, 'Few', None, .3, 'Fewer', 15)
    b = g.pick(f, table, 'Sapling', 15, fo); b = g.turn(b, tilt=3, upright=True, at=15); b = g.apart(b, 15, share=.8); g.spawn(b, 15, wind=True, title='Young trees')
    a, o_ = g.keep(a, '$Color.A', None, .04, 'Not in a view, not on pebbles', 0); a, o_ = g.keep(a, '$Rotation.Up.Z', .79, None, 'Under 38 degrees', 0, o_)
    a = g.patches(a, 40, 'Line', 0, o_)
    r, s = g.add(u.PCGAttributeRemapSettings, 'Treeline moves 30 m with the noise', 0, input_source=sel('Line'), output_target=OUT('Top'))
    for k, v in (('InRangeMin', 0.), ('InRangeMax', 1.), ('OutRangeMin', 25000.), ('OutRangeMax', 28000.)): prop(s, k, v)
    g.wire(a, r); a = g.maths(r, u.PCGMetadataMathsOperation.SUBTRACT, 'Below', 'Top', '$Position.Z', None, 0); a, o_ = g.keep(a, 'Below', 0, None, 'Below the treeline', 0)
    a = g.chance(a, 'Luck', 0, 1, 0, o_)
    r, s = g.add(u.PCGAttributeRemapSettings, 'Thins out from 220 m', 0, input_source=sel('Below'), output_target=OUT('Room'))
    for k, v in (('InRangeMin', 0.), ('InRangeMax', 4500.), ('OutRangeMin', .1), ('OutRangeMax', 1.)): prop(s, k, v)
    g.wire(a, r); a = g.maths(r, u.PCGMetadataMathsOperation.SUBTRACT, 'Luck', 'Room', 'Luck', None, 0); a, o_ = g.keep(a, 'Luck', 0, None, 'Thinning', 0)
    f, fo = g.keep(a, '$Color.B', .04, .1, 'Pines of the headland', 9, o_); b = g.chance(f, 'Few', 0, 1, 9, fo); b, fo = g.keep(b, 'Few', None, .35, 'Loose groups', 9); b = g.pick(b, table, 'Pine', 9, fo); b = g.turn(b, yaw=(-32, 32), tilt=3, upright=True, at=9); b = g.apart(b, 9, share=.6); g.spawn(b, 9, wind=True, title='Pines')
    f, fo = g.keep(a, 'Forest', .25, None, 'Forest', 0, o_); f, fo = g.keep(f, '$Color.B', None, .04, 'Off the headland', 0, fo); b = g.pick(f, table, 'Tree', 0, fo); b = g.turn(b, tilt=2, upright=True, at=0); b = g.apart(b, 0, share=.55); g.spawn(b, 0, wind=True, title='Trees')
    f, fo = g.keep(a, '$Color.B', .02, .04, 'Fir sites of the gate', 12, o_); f, fo = g.keep(f, 'Forest', None, .25, 'On snow and rock', 12, fo); b = g.pick(f, table, 'Tree', 12, fo); b = g.turn(b, tilt=2, upright=True, at=12); b = g.apart(b, 12, share=.55); g.spawn(b, 12, wind=True, title='Trees of the gate')
    f, fo = g.keep(a, 'Forest', None, .25, 'Open moor', 6, o_); f, fo = g.keep(f, 'Line', .66, None, 'A few places only', 6, fo); b = g.chance(f, 'Lone', 0, 1, 6, fo); b, fo = g.keep(b, 'Lone', None, .025, 'One in forty', 6)
    b = g.pick(b, table, 'DeadTree', 6, fo); b = g.turn(b, tilt=3, upright=True, at=6); g.spawn(b, 6, title='Lone dead trees'); g.save()

    # ---- Pass 3, ground cover.
    g = PG(PCG + '/PCG_HC_Pass3_GroundCover', 128); land, table = g.ground(3), g.table(5)
    a = g.scatter(land, 2.4, 18, 1., 0, 'Ground cover'); a = g.subgraph(a, reading, 0); e_, eo = g.keep(a, '$Color.R', .5, .7, 'Edge of a track', 1); a, o_ = g.keep(a, '$Color.R', None, .1, 'Within 90 m of a route', 0); a, o_ = g.keep(a, '$Rotation.Up.Z', .80, None, 'Under 37 degrees', 0, o_); g.wire(e_, a, eo, 'In'); a = g.patches(a, 14, 'Patch', 0, o_)
    f, fo = g.keep(a, 'Forest', .2, None, 'Under the trees', 0); f, fo = g.keep(f, 'Patch', .42, None, 'In patches', 0, fo); b = g.pick(f, table, 'Bracken', 0, fo); b = g.turn(b, tilt=6, at=0); g.spawn(b, 0, cull=100, wind=True, solid=False, instanced=True, title='Bracken')
    f, fo = g.keep(a, 'Turf', .6, None, 'Moor turf', 6); h, ho = g.keep(f, 'Patch', .58, None, 'Heather patches', 6, fo); b = g.pick(h, table, 'Heather', 6, ho); b = g.turn(b, tilt=6, at=6); g.spawn(b, 6, cull=50, wind=True, solid=False, instanced=True, title='Heather')
    s_, so = g.keep(a, 'Snow', .35, None, 'Through the snow', 18); s_, so = g.keep(s_, 'Patch', .44, None, 'In patches', 18, so); s_ = g.chance(s_, 'Few', 0, 1, 18, so); s_, so = g.keep(s_, 'Few', None, .8, 'Fewer', 18); b = g.pick(s_, table, 'Tussock', 18, so); b = g.turn(b, tilt=6, at=18); g.spawn(b, 18, cull=50, wind=True, solid=False, instanced=True, title='Grass through the snow')
    h, ho = g.keep(f, 'Patch', None, .58, 'Between the heather', 9, fo); b = g.pick(h, table, 'Tussock', 9, ho); b = g.turn(b, tilt=6, at=9); g.spawn(b, 9, cull=50, wind=True, solid=False, instanced=True, title='Tussock grass')
    a = g.scatter(land, 7., 14, 1., 12, 'Reeds'); a = g.subgraph(a, reading, 12); f = a; a, o_ = g.keep(a, '$Color.G', .12, None, 'Shore', 12); a, o_ = g.keep(a, '$Color.A', None, .15, 'Not on the shingle', 12, o_); a = g.patches(a, 11, 'Patch', 12, o_); a, o_ = g.keep(a, 'Patch', .55, None, 'Reed beds', 12); a = g.chance(a, 'Few', 0, 1, 12, o_); a, o_ = g.keep(a, 'Few', None, .43, 'As dense as before', 12)
    b = g.pick(a, table, 'Reeds', 12, o_); b = g.turn(b, tilt=3, upright=True, at=12); g.spawn(b, 12, cull=100, wind=True, solid=False, instanced=True, title='Reeds')
    a, o_ = g.keep(f, '$Color.B', .11, .15, 'Peat pools', 15); a = g.patches(a, 3.2, 'Clump', 15, o_); a, o_ = g.keep(a, 'Clump', .38, None, 'In clumps', 15); b = g.pick(a, table, 'Reeds', 15, o_); b = g.turn(b, tilt=3, upright=True, at=15); g.spawn(b, 15, cull=100, wind=True, solid=False, instanced=True, title='Reeds of the pools'); g.save()
    log(('Graphs built', [str(a) for a in lib.list_assets(PCG, False)] + [str(a) for a in lib.list_assets(SHARED_PCG, False)]))


# ------------------------------------------------------------------ generating
def volume(label, graph, x0, x1, y0, y1, seed=42, far=False):
    """A partitioned PCG volume over a walkthrough rectangle (metres, y north). Its partition actors stream; it doesn't.
    far = seen past 512 m through HLOD. The layer goes on the volume before anything is generated: PCG names its partition actors after it, so setting it on
    them afterwards crashes the next generation (PCGSubsystem.cpp, 'This actor is expected to be invalid')."""
    for a in actors.get_all_level_actors():
        if a.get_actor_label() == label:
            for c in a.get_components_by_class(u.PCGComponent): c.cleanup(True)
            actors.destroy_actor(a)
    v = actors.spawn_actor_from_class(u.PCGVolume, vec((x0 + x1) / 2, (y0 + y1) / 2, 150), u.Rotator())
    v.set_actor_label(label); v.set_folder_path('HighCitadel/PCG'); prop(v, 'is_spatially_loaded', False)
    if far and lib.does_asset_exist(HLOD): prop(v, 'hlod_layer', u.load_asset(HLOD))
    o, e = v.get_actor_bounds(False); s = v.get_actor_scale3d()
    v.set_actor_scale3d(u.Vector(s.x * (x1 - x0) * 50 / max(e.x, 1), s.y * (y1 - y0) * 50 / max(e.y, 1), s.z * 60000 / max(e.z, 1)))
    c = v.get_component_by_class(u.PCGComponent); prop(c, 'seed', seed); c.set_graph(u.load_asset(graph)); prop(c, 'is_component_partitioned', True)
    return v, c


def partition_actors(): return [a for a in actors.get_all_level_actors() if isinstance(a, u.PCGPartitionActor)]


def count_instances():
    n = {}
    for a in partition_actors() + [a for a in actors.get_all_level_actors() if isinstance(a, u.PCGVolume)]:
        for c in a.get_components_by_class(u.InstancedStaticMeshComponent):
            if c.static_mesh and c.get_instance_count(): k = c.static_mesh.get_name(); n[k] = n.get(k, 0) + c.get_instance_count()
    return dict(sorted(n.items()))


def check_instances():
    """Where every instance stands, against pcg_check.raw: nothing on a route, in a building or a ruin; only driftwood,
    cliff faces and the sea stack may stand at the water; no tree above 280 m. Footprints of the bigger ones are tested too."""
    raw = (G / 'pcg_check.raw').read_bytes(); report = {}
    cell = lambda x, y: (min(max(int((y + 100000) * 2048 / 200000), 0), 2047) * 2048 + min(max(int((x + 100000) * 2048 / 200000), 0), 2047)) * 3
    for a in partition_actors():
        for c in a.get_components_by_class(u.InstancedStaticMeshComponent):
            if not c.static_mesh: continue
            name = c.static_mesh.get_name(); mat = c.get_material(0).get_name() if c.get_material(0) else ''
            slot = MESHES.get(name, {}).get('slot', 'R')[0]; kind = 'driftwood' if 'Driftwood' in mat or 'ximcbcns' in mat else {'T': 'tree', 'G': 'plant', 'D': 'dead wood'}.get(slot, 'cliff' if any(k in name for k in ('Cliff_Basalt', 'SeaStack')) else 'rock')
            r = report.setdefault(kind, dict(n=0, on_route_or_building=0, reaches_track=0, in_water=0, highest=0)); n = c.get_instance_count(); b = c.static_mesh.get_bounding_box()
            for i in range(0, n, max(1, n // 1500)):
                t = c.get_instance_transform(i, True); t = t[1] if isinstance(t, tuple) else t; p = t.translation
                k = cell(p.x, p.y)
                r['n'] += 1; r['on_route_or_building'] += raw[k + 1] > (127 if kind == 'plant' else 90); r['highest'] = max(r['highest'], round(p.z / 100))        # about 100 = the grown-over edge of a track, for grass only
                r['in_water'] += raw[k] > 200 and raw[k + 1] <= 127 and raw[k + 2] < 100
                if kind not in ('plant', 'tree') and max(b.max.x - b.min.x, b.max.y - b.min.y) * t.scale3d.x > 150:
                    # The mask has a 1.6 m margin round the track, so a point deep inside it is on the track itself.
                    foot = [u.MathLibrary.transform_location(t, u.Vector(b.max.x * fx, b.max.y * fy, (b.max.z - b.min.z) * .2)) for fx in (-.8, -.4, 0, .4, .8) for fy in (-.8, -.4, 0, .4, .8)]
                    r['reaches_track'] += any(all(raw[cell(w.x + dx, w.y + dy) + 1] > 90 for dx in (-160, 0, 160) for dy in (-160, 0, 160)) for w in foot)
    log(('Instance check', report)); return report


def generate(jobs, after):
    """Ticks the editor until PCG itself says it is idle, then assigns the runtime grids. (Resting instance counts are no proof: the trees may still be on their way.)"""
    idle = 0
    for tick in range(20000):            # graphs changed in this session make every planted area refresh first
        yield
        idle = idle + 1 if not u.HCStep3Lib.pcg_busy() else 0
        if idle > 60: break
    assert idle > 60, 'PCG never came to rest before planting'
    before = count_instances()            # other areas may be planted already: wait until ours appear
    for v, c, wide in jobs: c.generate(True)
    last, still, seen = None, 0, set(); plants = any('GroundCover' in c.get_graph().get_name() for v, c, wide in jobs)
    for tick in range(20000):
        yield
        if tick % 20: continue
        if u.HCStep3Lib.pcg_busy(): still = 0; continue
        now = count_instances(); still = still + 1 if now == last and now != before else 0; last = now
        seen = {MESHES.get(k, {}).get('slot', 'R')[0] for k, n in now.items() if n != before.get(k, 0)}
        if still >= (10 if not plants or 'G' in seen else 150): break
    assert still >= 10 and last != before and (not plants or 'G' in seen), ('not everything was generated', seen)
    log(('New in this area', {k: v - before.get(k, 0) for k, v in last.items() if v != before.get(k, 0)}))
    log(('PCG generated', 'ticks', tick, 'partition actors', len(partition_actors()), 'instances', sum(last.values()), last))
    wide_graphs = {c.get_graph().get_name() for v, c, wide in jobs if wide}; grids = {}; mode_far = any(v.get_editor_property('hlod_layer') for v, c, wide in jobs)
    for a in partition_actors():
        names = {g.get_name() for g in (c.get_graph() for c in a.get_components_by_class(u.PCGComponent)) if g}
        if not names: continue
        grid = 'Trees_Cliffs' if names & wide_graphs else 'None'
        a.modify(); prop(a, 'runtime_grid', grid if grid != 'None' else u.Name('None')); prop(a, 'is_spatially_loaded', True)
        layer = a.get_editor_property('hlod_layer'); assert (layer is not None) == (grid != 'None' and lib.does_asset_exist(HLOD) and mode_far), ('wrong HLOD layer', a.get_name(), layer)
        grids.setdefault(grid, []).append(a.get_actor_label())
    log(('Runtime grids of the partition actors', {k: len(v) for k, v in grids.items()}, 'sizes (m)', sorted({round(a.get_actor_bounds(False)[1].x / 50) for a in partition_actors()})))
    placed = check_instances(); assert not any(r['on_route_or_building'] or r['reaches_track'] for r in placed.values()), placed
    after({'instances': last, 'check': placed})
    exec(compile((here / 'renderflags.py').read_text(encoding='utf-8'), 'renderflags.py', 'exec'), globals())
    assert u.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)


def run_later(sequence):
    """Runs a generator on editor ticks and finishes the runner's job, like probe.py does."""
    def tick(dt):
        if sequence.gi_running: return
        try: next(sequence); return
        except StopIteration: (out / (mode + '.ok')).write_text(os.environ['HC_RUN_ID']); log('Done ' + mode)
        except Exception: log(traceback.format_exc())
        u.unregister_slate_post_tick_callback(globals()['capture_handle']); u.EditorPythonScripting.set_keep_python_script_alive(False)
    globals()['capture_sequence'] = sequence; globals()['capture_handle'] = u.register_slate_post_tick_callback(tick); u.EditorPythonScripting.set_keep_python_script_alive(True)


if 'pcgtest' in S3:
    assert world.get_path_name().startswith(folder + '/L_HC_AssetTest.'), 'set HC_LEVEL=L_HC_AssetTest'
    jobs = []
    for label, graph, wide, box in (('PCG_Test_Pass1_Trees', 'PCG_HC_Pass1_Trees', True, (-372, -4, -996, -629)), ('PCG_Test_Pass2_Rocks', 'PCG_HC_Pass2_Rocks', True, (-372, -4, -996, -629)),
                                    ('PCG_Test_Pass2_DeadWood', 'PCG_HC_Pass2_DeadWood', False, (-372, -4, -996, -629)), ('PCG_Test_Pass3_GroundCover', 'PCG_HC_Pass3_GroundCover', False, (-372, -4, -996, -629))):
        v, c = volume(label, PCG + '/' + graph, *box); jobs.append((v, c, wide))
    run_later(generate(jobs, lambda n: (test_out / 'pcg_counts.json').write_text(json.dumps(n, indent=1))))

if 'beach' in S3:      # SM_FellFence without the old beach stumps and logs (lake_meshes.py)
    import_asset('SM_FellFence')

if 'unplant' in S3:      # everything PCG planted in the biome map, volumes and partition actors; place each area again afterwards, every one in its own session
    assert world.get_path_name().startswith(folder + '/HighCitadel_Biome1.'); pa = partition_actors(); vols = [a for a in actors.get_all_level_actors() if isinstance(a, u.PCGVolume)]
    assert all(a.get_actor_label().startswith('HC_PCG_') for a in vols), 'a volume that is not ours'; log(('Unplanted', len(pa), 'partition actors', len(vols), 'volumes', sum(count_instances().values()), 'instances')); actors.destroy_actors(pa); actors.destroy_actors(vols)
    assert not partition_actors() and u.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)

if 'grids' in S3: log(('Runtime grids', u.HCStep3Lib.configure_grids(12800, 25600, 'Trees_Cliffs', 25600, 51200)))

if 'place' in S3:
    assert world.get_path_name().startswith(folder + '/HighCitadel_Biome1.'), 'place works in the biome map'
    # One area at a time: HC_AREA. For each pass its rectangle (walkthrough metres: x0, x1, y0, y1). The rectangles never overlap:
    # two volumes over the same ground would plant it twice. The script meshes PCG replaced are listed in editor.py, REPLACED.
    AREAS = {
        'Moor': {'Trees': [(-880., 20., -960., -540.), (-880., -260., -540., -320.)], 'Rocks': (-470., 20., -960., -540.), 'DeadWood': (-470., 20., -960., -540.), 'GroundCover': (-470., 60., -960., -540.)},
        'RiverGate': dict.fromkeys(('Trees', 'Rocks', 'DeadWood', 'GroundCover'), (-260., 260., -540., -20.)),
        'Town': dict.fromkeys(('Trees', 'Rocks', 'DeadWood', 'GroundCover'), (-260., 260., -20., 520.)),
        'Citadel': dict.fromkeys(('Trees', 'Rocks', 'DeadWood', 'GroundCover'), (60., 420., 520., 860.)),
    }
    AREA = os.environ.get('HC_AREA', 'Moor'); regions = AREAS[AREA]; jobs = []
    boxes = [(k, b) for d in AREAS.values() for k, bs in d.items() for b in (bs if isinstance(bs, list) else [bs])]
    for n, (k, a) in enumerate(boxes):
        for k2, b in boxes[:n]: assert k != k2 or a[0] >= b[1] or b[0] >= a[1] or a[2] >= b[3] or b[2] >= a[3], ('areas overlap', k, a, b)
    for key, name, wide in (('Trees', 'Pass1_Trees', True), ('Rocks', 'Pass2_Rocks', True), ('DeadWood', 'Pass2_DeadWood', False), ('GroundCover', 'Pass3_GroundCover', False)):
        for k, box in enumerate(regions[key] if isinstance(regions[key], list) else [regions[key]]):
            v, c = volume('HC_PCG_%s_%s%s' % (AREA, key, k + 1 if k else ''), PCG + '/PCG_HC_' + name, *box, far=wide); jobs.append((v, c, wide))

    # Hero rocks: the six mossy boulders of painting 02, on the spots the script boulders had (moor_meshes.py, slabs()).
    # azimuth from the view's axis, metres from the camera, mesh, scale. Plain actors: move or turn them by hand.
    HEROES = {'RiverGate': [('05', -19, 11.5, 'Nordic', 1.4, 60), ('05', -31, 9.5, 'Large', .7, 20), ('05', -25, 10., 'Nordic', .7, 200), ('05', 31, 13., 'Nordic', 1.1, 150), ('05', 37, 9.5, 'Large', .6, 300)]}       # the snowy boulders by the signpost; the yard before the gate (06) stays free
    HERO = [(-31, 11., 'Nordic', 1.2, 40), (36, 8.5, 'Nordic', 1.1, 150), (29, 15., 'Large', 1.0, 80), (40, 13., 'Nordic', .9, 200), (12, 21., 'Nordic', .8, 10), (-22, 19., 'Large', .8, 300)]
    import array as _array
    _h = _array.array('H'); _h.frombytes((G / 'land.r16').read_bytes()); _raw = (G / 'pcg_check.raw').read_bytes()

    def _z(x, y): c = min(max((x + 1000) * 1.008, 0), 2015.9); r = min(max((1000 - y) * 1.008, 0), 2015.9); i, j = int(c), int(r); f, g = c - i, r - j; q = lambda a, b: _h[b * 2017 + a] * 1100 / 65536; return (q(i, j) * (1 - f) + q(i + 1, j) * f) * (1 - g) + (q(i, j + 1) * (1 - f) + q(i + 1, j + 1) * f) * g

    tag = '' if AREA == 'Moor' else AREA + '_'
    for a in actors.get_all_level_actors():
        if a.get_actor_label().startswith('HC_Hero_Boulder_' + tag) and (tag or a.get_actor_label()[16:].isdigit()): actors.destroy_actor(a)
    _views = {v[0]: v for v in json.loads((out / 'views.json').read_text())}
    for k, (view, rel, dist, letter, scale, yaw) in enumerate([('02',) + h for h in HERO] if AREA == 'Moor' else HEROES.get(AREA, ())):
        _v = _views[view]
        az = math.radians(_v[4] + rel); x, y = _v[1] + dist * math.sin(az), _v[2] + dist * math.cos(az)
        if _raw[(int((1000 - y) * 1.024) * 2048 + int((x + 1000) * 1.024)) * 3 + 1] > 127: log(('Hero rock on the track, skipped', k)); continue
        nx, ny = (_z(x - .8, y) - _z(x + .8, y)) / 1.6, (_z(x, y - .8) - _z(x, y + .8)) / 1.6
        a = actors.spawn_actor_from_class(u.StaticMeshActor, vec(x, y, _z(x, y) - .24 * scale), u.MathLibrary.make_rot_from_zx(u.Vector(nx, -ny, 1), u.MathLibrary.get_forward_vector(u.Rotator(yaw=yaw))))
        a.set_actor_label('HC_Hero_Boulder_%s%d' % (tag, k + 1)); a.set_folder_path('HighCitadel/PCG/Hero rocks'); a.set_actor_scale3d(u.Vector(scale, scale, scale))
        a.static_mesh_component.set_static_mesh(u.load_asset(mesh_path('SM_HC_Boulder_' + letter))); a.static_mesh_component.set_collision_profile_name('BlockAll')
        prop(a, 'is_spatially_loaded', True); prop(a, 'runtime_grid', 'Trees_Cliffs')
    log(('Hero rocks', len([a for a in actors.get_all_level_actors() if a.get_actor_label().startswith('HC_Hero_Boulder')])))

    # Hero trees: the sheltered firs of the citadel terrace and overlook (views 16 to 21), on the sites of SM_TH_Firs
    # (throne_meshes.py, firs()): x, y, floor (None = the ground), height in metres, mesh, yaw. Plain actors: move or turn them by hand.
    if AREA == 'Citadel':
        for a in actors.get_all_level_actors():
            if a.get_actor_label().startswith('HC_Hero_Fir'): actors.destroy_actor(a)
        FO, FH_ = 341., 344.4          # OVERLOOK_FLOOR and HALL_FLOOR of citadel_ground.py
        FIRS = [(242.75, 670.85, 1, 5.2, 'Full', 20), (234.75, 670.7, 1, 6.4, 'Full', 140), (228.4, 670.9, 1, 4.4, 'Full', 260), (247.4, 692.6, 0, 5.2, 'Tall', 75), (247.3, 697.2, 0, 3.8, 'Full', 200),
                (247.1, 694.6, 0, 2.6, 'Tall', 310), (247.6, 699.4, 0, 6.4, 'Tall', 10), (222., 684.5, None, 7., 'Full', 100), (219.5, 690., None, 8.5, 'Full', 230), (226., 724.5, None, 7.5, 'Full', 330), (251.5, 686., None, 9., 'Tall', 160)]
        for k, (x, y, floor, h, kind, yaw) in enumerate(FIRS):
            m = u.load_asset(mesh_path('SM_HC_Spruce_' + kind)); tall = MESHES['SM_HC_Spruce_' + kind]['size'][2]; z = FO + .58 if floor == 1 else _z(x, y)
            # floor 0: h is the part above the hall terrace, the foot stands on the narrow shoulder behind its railing (x 246.1). Past x 248 the rock falls away 15 m
            # per metre, and a tree rooted there would be 60 to 100 m tall, with needles as big as paddles.
            if floor == 0: h = FH_ + h - z; assert h < 24, ('this fir would be a giant', k + 1, h)
            f = h / tall; a = actors.spawn_actor_from_class(u.StaticMeshActor, vec(x, y, z - .15 * f), u.Rotator(yaw=yaw)); a.set_actor_label('HC_Hero_Fir_%02d' % (k + 1)); a.set_folder_path('HighCitadel/PCG/Hero trees')
            a.set_actor_scale3d(u.Vector(f, f, f)); a.static_mesh_component.set_static_mesh(m); a.static_mesh_component.set_collision_profile_name('BlockAll'); prop(a, 'is_spatially_loaded', True); prop(a, 'runtime_grid', 'Trees_Cliffs')
        log(('Hero firs', len(FIRS)))

    run_later(generate(jobs, lambda n: (test_out / (AREA.lower() + '_counts.json')).write_text(json.dumps(n, indent=1))))
