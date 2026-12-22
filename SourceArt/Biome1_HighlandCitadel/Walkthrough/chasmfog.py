# Update just the gorge's spray and mist. Keep the route and actors intact.
if os.environ.get('HC_WALKTHROUGH_CLIFFS')=='1':
    result=u.HCCheckpointLib.apply_heights(str(out/'HighCitadel.r16'))
    log(result)
    assert result.startswith('OK')
    u.HCCheckpointLib.prepare_walk()
old=[a for a in actors.get_all_level_actors() if a.get_actor_label().startswith('HCW_ChasmMist_')]
if old:actors.destroy_actors(old)
exec(compile((here/'chasm_mist.py').read_text(),'chasm_mist.py','exec'),globals())
