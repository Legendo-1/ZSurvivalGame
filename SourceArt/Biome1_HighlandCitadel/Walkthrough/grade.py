"""MPC_HC_Grade: the colour grade that the master materials read (Specs/STEP1_LIGHTING_RIG.md).
Run by rig.py, and on its own with run.ps1 landscape, HC_LAND=grade. Landscape reads Rock*, Ground*
and Wetness; the Foliage* values, SnowLine and Wind are for the Step 3 materials, Arch* for the buildings of Step 4.

The collection may not grow. Unreal packs four scalars, or one vector, into a slot; when the number of slots changes, the
collection gets a new ID, every material that reads it recompiles, and all 256 landscape tiles count as outdated and are saved
again (273 MB in Git, for 28 changed bytes per tile). Now: 12 scalars and 3 vectors = 6 slots, full."""
GRADE_SCALARS = dict(
    RockDesat=.3,
    # .85 (22 Dec 2026, Gemini's review): the landscape cliffs sit closer to the darker script crags at 05.
    # It also takes 15% off scree and the far ranges and about 7% off cobble and shingle (ground_blend.hlsl).
    RockBright=.85,
    FoliageDesat=.35, FoliageBright=1., GroundDesat=.3, GroundBright=1., Wetness=0., SnowLine=240., Wind=1.,
    # Buildings (realism Step 4, M_HC_Arch_Master).
    # ArchWarmth: the tint in one number, 0 neutral, below 0 colder, above 0 warmer.
    ArchDesat=.12, ArchBright=1., ArchWarmth=-.07)
GRADE_VECTORS = dict(RockTint=(1., 1., 1.), FoliageTint=(1., 1., 1.), GroundTint=(1., 1., 1.))
mpc_path = assets + '/Rig/MPC_HC_Grade'
mpc = u.load_asset(mpc_path) if lib.does_asset_exist(mpc_path) else tools.create_asset('MPC_HC_Grade', assets + '/Rig', u.MaterialParameterCollection, None)
slots = lambda scalars, vectors: -(-scalars // 4) + vectors
had = slots(len(mpc.get_editor_property('scalar_parameters')), len(mpc.get_editor_property('vector_parameters')))
assert not had or had == slots(len(GRADE_SCALARS), len(GRADE_VECTORS)) or os.environ.get('HC_GRADE_GROW'), 'MPC_HC_Grade would change size: every landscape tile would be saved again (see the top of grade.py). HC_GRADE_GROW=1 does it anyway.'
for kind, struct, values in (('scalar_parameters', u.CollectionScalarParameter, GRADE_SCALARS),
                             ('vector_parameters', u.CollectionVectorParameter, GRADE_VECTORS)):
    # Keep the existing entries: materials find a parameter by the id inside its entry, not by its name.
    have = {str(p.get_editor_property('parameter_name')): p for p in mpc.get_editor_property(kind)}
    rows = []
    for name, value in values.items():
        p = have.get(name) or struct()
        prop(p, 'parameter_name', name)
        prop(p, 'default_value', value if kind.startswith('scalar') else u.LinearColor(*value, 1))
        rows.append(p)
    prop(mpc, kind, rows)
lib.save_loaded_asset(mpc, False)
log(('Grade', {str(p.get_editor_property('parameter_name')): round(p.get_editor_property('default_value'), 3) for p in mpc.get_editor_property('scalar_parameters')}))
