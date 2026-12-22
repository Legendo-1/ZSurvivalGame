"""MPC_HC_Grade: the colour grade that the master materials read (Specs/STEP1_LIGHTING_RIG.md).
Run by rig.py, and on its own with run.ps1 landscape, HC_LAND=grade. Landscape reads Rock*, Ground*
and Wetness; the Foliage* values, SnowLine and Wind are for the Step 3 materials."""
GRADE_SCALARS = dict(
    RockDesat=.3,
    # .85 (22 Dec 2026, Gemini's review): the landscape cliffs sit closer to the darker script crags at 05.
    # It also takes 15% off scree and the far ranges and about 7% off cobble and shingle (ground_blend.hlsl).
    RockBright=.85,
    FoliageDesat=.35, FoliageBright=1., GroundDesat=.3, GroundBright=1., Wetness=0., SnowLine=240., Wind=1.)
GRADE_VECTORS = dict(RockTint=(1., 1., 1.), FoliageTint=(1., 1., 1.), GroundTint=(1., 1., 1.))
mpc_path = assets + '/Rig/MPC_HC_Grade'
mpc = u.load_asset(mpc_path) if lib.does_asset_exist(mpc_path) else tools.create_asset('MPC_HC_Grade', assets + '/Rig', u.MaterialParameterCollection, None)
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
