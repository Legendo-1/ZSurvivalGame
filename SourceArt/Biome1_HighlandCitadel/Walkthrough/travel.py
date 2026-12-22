"""PIE traversal of the loaded map using the real player pawn and its own movement component."""
import unreal as u
import math, os, time, json, traceback
from pathlib import Path
out=Path(__file__).resolve().parents[3]/'Saved/HighCitadel'
# From y 277 up the alpine stairs, across the chasm bridge and through the citadel
# gate and porch to the upper terrace past view 18.
route=[v for v in json.loads((out/'site.json').read_text())['road'] if 277<=v[1]<=676]
level='/Game/Maps/Biome1_HighlandCitadel/HighCitadel_Biome1'
levels=u.get_editor_subsystem(u.LevelEditorSubsystem)
sub=u.get_editor_subsystem(u.UnrealEditorSubsystem)
assert levels.load_level(level)
def log(msg):u.log('HCW '+str(msg))
state=dict(waypoint=0,ticks=0,elapsed=0.,passed=False,stops=[],air=0,furthest=0.,worst_height=0.)
started=time.monotonic()
def close(problem=''):
    if 'ended' in state:return
    state['ended']=time.monotonic()-started
    state['error']=problem
    (out/'travel.json').write_text(json.dumps(state,indent=1))
    log(('PIE route',state['passed'],state['waypoint'],problem))
    if state['passed']:(out/'travel.ok').write_text(os.environ['HC_RUN_ID'])
    if sub.get_game_world():levels.editor_request_end_play()
def step(dt):
    if 'ended' in state:
        if not sub.get_game_world() or time.monotonic()-started>state['ended']+10.:
            u.unregister_slate_post_tick_callback(handle)
            u.EditorPythonScripting.set_keep_python_script_alive(False)
        return
    w=sub.get_game_world()
    if time.monotonic()-started>260:return close('Time limit')
    pawn=u.GameplayStatics.get_player_character(w,0) if w else None
    if not pawn:
        if time.monotonic()-started>44:return close('No PIE character')
        return
    tick=float(u.GameplayStatics.get_time_seconds(w))
    if tick<.65 or tick<=state['elapsed']:return
    state['elapsed']=tick
    if state['waypoint']==0:
        state['pawn']=pawn.get_class().get_name()
        state['radius_cm']=pawn.capsule_component.get_scaled_capsule_radius()
        state['half_height_cm']=pawn.capsule_component.get_scaled_capsule_half_height()
        state['speed_cm_s']=pawn.character_movement.get_max_speed()
        state['start']=tick
        x,y,z=route[0]
        pawn.set_actor_location_and_rotation(u.Vector(x*100,-y*100,z*100+state['half_height_cm']+16),u.Rotator(yaw=-90.),False,True)
        state['waypoint']=1
        state['best']=1e9
        state['last']=tick
        log(('Start PIE',state['pawn'],state['speed_cm_s'],len(route)))
        return
    state['ticks']+=1
    loc=pawn.get_actor_location()
    x,y,z=loc.x/100,-loc.y/100,(loc.z-state['half_height_cm'])/100
    index=state['waypoint']
    a,b,h=route[index]
    x0,y0,z0=route[index-1]
    t=min(1.,max(0.,((x-x0)*(a-x0)+(y-y0)*(b-y0))/((a-x0)**2+(b-y0)**2)))
    delta=math.hypot(x-(x0+t*(a-x0)),y-(y0+t*(b-y0)))
    err=abs(z-z0-t*(h-z0))
    state['furthest']=max(state['furthest'],delta)
    state['worst_height']=max(state['worst_height'],err)
    if pawn.character_movement.is_falling():state['air']+=1
    d=math.hypot(a-x,b-y)
    if d+.04<state['best']:
        state['best']=d
        state['last']=tick
    if tick-state['last']>3. or delta>2. or err>1.4:
        return close('Stopped near '+str((x,y,z))+' on approach to '+str(route[index]))
    if d<.54:
        state['stops'].append([index,x,y,z,tick])
        if index%5==0 or b in [450,581,620,676]:log(('Walked to',index,round(x,1),round(y,1),round(z,1)))
        if index==len(route)-1:
            state['passed']=True
            return close()
        state['waypoint']+=1
        a,b,h=route[index+1]
        state['best']=1e9
        state['last']=tick
        d=math.hypot(a-x,b-y)
    pawn.add_movement_input(u.Vector((a-x)/d,(y-b)/d,0.),1.,False)
def guarded(dt):
    try:step(dt)
    except Exception:
        msg=traceback.format_exc();log(msg)
        close(msg)
levels.editor_request_begin_play()
handle=u.register_slate_post_tick_callback(guarded)
u.EditorPythonScripting.set_keep_python_script_alive(True)
log('Requested PIE')
