"""Gate 2 build and checks inside Unreal (run headless through run_gate2.ps1).

HC_GATE2_MODE=build  : write Saved/HighlandGate2/gate2.r16 into the landscape, replace the
                       Gate 2 greybox, markers and sightline cameras, save.
HC_GATE2_MODE=verify : dump the landscape and compare it with gate2.r16, trace the five
                       sightlines with the greybox in place, then walk the routes in PIE.
"""
from pathlib import Path
from array import array
import os, sys, json, math, time, traceback
import unreal as u

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
OUT = REPO / "Saved/HighlandGate2"
sys.path.insert(0, str(HERE))
import importlib, gate2_layout as L
importlib.reload(L)

LEVEL = "/Game/Maps/Biome1_HighlandCitadel/L_HC_Phase3A_Test"
DL_ASSET = "/Game/Maps/Biome1_HighlandCitadel/DL_HC_Gate2_Greybox"
PREFIX = "G2_"
GATE2_MODE = os.environ.get("HC_GATE2_MODE", "verify")
levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
N, SP = 2017, 2000 / 2016
results = {}


def report(msg):
    u.log("HCG2 " + str(msg))


def save(name, obj):
    (OUT / (name + ".json")).write_text(json.dumps(obj, indent=1))


def vec(x, y, z):
    return u.Vector(*L.to_ue(x, y, z))


heights = array("H"); heights.frombytes((OUT / "gate2.r16").read_bytes())
assert len(heights) == N * N


def ground(x, y):
    return heights[int(round((2000 - y) / SP)) * N + int(round(x / SP))] * 1100 / 65536


def ground_min(x, y, sx, sy, yaw=0.0):
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    pts = [(x + c * a - s * b, y + s * a + c * b) for a in (-sx / 2, 0, sx / 2) for b in (-sy / 2, 0, sy / 2)]
    return min(ground(px, py) for px, py in pts)


def trace(a, b, ignore=()):
    hit = u.SystemLibrary.line_trace_single(world, a, b, u.TraceTypeQuery.TRACE_TYPE_QUERY1, True, list(ignore),
                                             u.DrawDebugTrace.NONE, True)
    t = hit.to_tuple() if hit else None
    if not t or not t[0]:
        return None, None
    actor = t[9]
    return t[4], (actor.get_actor_label() if actor else None)


def floor_at(x, y):
    p, _ = trace(vec(x, y, 1600), vec(x, y, -30))
    return p.z / 100 if p else None


def eye_at(x, y):
    """Standing eye height: 1.7 m above whatever the player stands on (deck or ground)."""
    f = floor_at(x, y)
    return vec(x, y, max(ground(x, y), f or -1e9) + 1.7)


# ------------------------------------------------------------------ build
def clear_old():
    old = [a for a in actors.get_all_level_actors() if a.get_actor_label().startswith(PREFIX)]
    if old:
        actors.destroy_actors(old)
    report(f"removed {len(old)} old Gate 2 actors")


def spawn_box(b, cube):
    x, y = b["c"]; sx, sy = b["size"][:2]
    if "zc" in b:
        sz, zc = b["size"][2], b["zc"]
    else:
        z0, z1 = b["z"]
        if z0 == "ground":
            g = ground_min(x, y, sx, sy, b["yaw"])
            if z1 is None:      # platform resting on the ground
                z0, z1 = g - 1.0, ground(x, y) + 0.4
            else:
                z0 = g - 1.0
        sz, zc = z1 - z0, (z0 + z1) / 2
    actor = actors.spawn_actor_from_class(u.StaticMeshActor, vec(x, y, zc), u.Rotator(roll=0, pitch=b["pitch"], yaw=-b["yaw"]))
    comp = actor.static_mesh_component
    comp.set_static_mesh(cube)
    actor.set_actor_scale3d(u.Vector(b["size"][0], b["size"][1], sz))
    actor.set_actor_label(PREFIX + b["name"])
    actor.set_folder_path(b["folder"])
    if not b["collide"]:
        comp.set_collision_profile_name("NoCollision")
        comp.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    if b["always"]:
        actor.set_editor_property("is_spatially_loaded", False)
    return actor


def build():
    result = u.HCCheckpointLib.apply_heights(str(OUT / "gate2.r16"))
    report(("apply_heights", result)); results["apply_heights"] = result
    assert result.startswith("OK"), result
    u.HCCheckpointLib.finish_ground_rendering()
    clear_old()
    cube = u.load_asset("/Engine/BasicShapes/Cube.Cube")
    spawned = [spawn_box(b, cube) for b in L.BOXES]
    for label, x, y, kind in L.MARKERS:
        g = ground(x, y)
        tp = actors.spawn_actor_from_class(u.TargetPoint, vec(x, y, g + 0.5), u.Rotator())
        tp.set_actor_label(PREFIX + "Marker " + label); tp.set_folder_path("Gate2_Greybox/Markers")
        post = actors.spawn_actor_from_class(u.StaticMeshActor, vec(x, y, g + 2), u.Rotator())
        post.static_mesh_component.set_static_mesh(cube)
        post.static_mesh_component.set_collision_profile_name("NoCollision")
        post.set_actor_scale3d(u.Vector(0.4, 0.4, 4))
        post.set_actor_label(PREFIX + "Marker post " + label); post.set_folder_path("Gate2_Greybox/Markers")
        text = actors.spawn_actor_from_class(u.TextRenderActor, vec(x, y, g + 4.6), u.Rotator(roll=0, pitch=0, yaw=90))
        tc = text.text_render
        tc.set_editor_property("text", label)
        tc.set_editor_property("world_size", 60.0)
        tc.set_editor_property("horizontal_alignment", u.HorizTextAligment.EHTA_CENTER)
        tc.set_editor_property("text_render_color", u.Color(255, 190, 60, 255) if kind != "shortcut" else u.Color(120, 200, 255, 255))
        text.set_actor_label(PREFIX + "Marker text " + label); text.set_folder_path("Gate2_Greybox/Markers")
        spawned += [tp, post, text]
    for label, (x, y), look, _ in L.SIGHTLINES:
        eye = eye_at(x, y)
        cam = actors.spawn_actor_from_class(u.CameraActor, eye, u.MathLibrary.find_look_at_rotation(eye, vec(*look)))
        cam.set_actor_label(PREFIX + "Sightline " + label); cam.set_folder_path("Gate2_Greybox/Sightlines")
        spawned.append(cam)
    starts = [a for a in actors.get_all_level_actors() if isinstance(a, u.PlayerStart)]
    if not starts:
        ps = actors.spawn_actor_from_class(u.PlayerStart, vec(1450, 700, ground(1450, 700) + 1.0), u.Rotator(roll=0, pitch=0, yaw=-120))
        ps.set_actor_label(PREFIX + "PlayerStart Outer Highlands Trail"); ps.set_folder_path("Gate2_Greybox/Markers")
        spawned.append(ps); results["player_start"] = "added at (1450, 700)"
    else:
        results["player_start"] = [[round(c / 100, 1) for c in (s.get_actor_location().x, s.get_actor_location().y, s.get_actor_location().z)] for s in starts]
    try:
        tools = u.AssetToolsHelpers.get_asset_tools()
        asset = u.load_asset(DL_ASSET) if u.EditorAssetLibrary.does_asset_exist(DL_ASSET) else \
            tools.create_asset("DL_HC_Gate2_Greybox", DL_ASSET.rsplit("/", 1)[0], u.DataLayerAsset, u.DataLayerFactory())
        asset.set_editor_property("data_layer_type", u.DataLayerType.EDITOR)
        u.EditorAssetLibrary.save_loaded_asset(asset)
        dls = u.get_editor_subsystem(u.DataLayerEditorSubsystem)
        inst = dls.get_data_layer_instance(asset)
        if not inst:
            params = u.DataLayerCreationParameters(); params.set_editor_property("data_layer_asset", asset)
            inst = dls.create_data_layer_instance(params)
        ok = dls.add_actors_to_data_layer(spawned, inst)
        results["data_layer"] = f"{asset.get_name()} (editor), {len(spawned)} actors, ok={ok}"
    except Exception as e:
        results["data_layer"] = "skipped: " + repr(e)
    report(("data_layer", results["data_layer"]))
    results["spawned"] = len(spawned)
    ok = u.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    results["saved"] = ok
    assert ok


# ------------------------------------------------------------------ verify
def check_heights():
    d = OUT / "verify"; d.mkdir(exist_ok=True)
    result = u.HCCheckpointLib.read_geometry(str(d))
    same = result == "OK" and (d / "land.r16").read_bytes() == (OUT / "gate2.r16").read_bytes()
    results["landscape_equals_gate2_r16"] = same; results["read_geometry"] = result
    report(("heights", result, same))


def check_sightlines():
    data = {}
    for label, (x, y), _, targets in L.SIGHTLINES:
        eye = eye_at(x, y); views = {}
        for name, tx, ty, tz, actor_label in targets:
            if tz is None:
                tz = ground(tx, ty) + 2.0
            aim = vec(tx, ty, tz)
            hit, who = trace(eye, aim)
            dist = (hit - aim).length() / 100 if hit else 0.0
            ok = hit is None or dist < 3.0 or bool(actor_label and who and who.startswith(PREFIX + actor_label))
            views[name] = {"visible": bool(ok), "blocked_by": None if ok else who or "terrain", "miss_m": round(dist, 1)}
        data[label] = views
    save("sightlines", data); results["sightlines"] = {k: sum(v["visible"] for v in t.values()) for k, t in data.items()}


def walk_list():
    """L.WALKS, or a JSON {name: [[x, y], ...]} named by HC_GATE2_WALKS_FILE (for spot checks)."""
    f = os.environ.get("HC_GATE2_WALKS_FILE")
    return json.loads(Path(f).read_text()) if f else L.WALKS


def walk_points(name):
    pts = walk_list()[name]
    if pts == "PHASE3B_LEGS_1_2":
        # The Phase 3B ascent crossed the pad at x 944, where the Gate 2 east gatehouse now
        # stands; walk the 6 m passage (x 937-943) instead.
        legs = json.loads((REPO / "Saved/HighlandPhase3B/routes.json").read_text())
        pts = []
        for x, y, z in legs[1] + legs[2]:
            if 734 <= y <= 756 and 925 <= x <= 955:
                x = 940.0
            pts.append(vec(x, y, z))
        return pts
    # Start on whatever floor is there (a deck or the ground); later points only steer in XY.
    return [vec(x, y, max(ground(x, y), floor_at(x, y) or -1e9)) for x, y in pts]


def run_walks():
    moves = {}
    for name in walk_list():
        r = u.HCCheckpointLib.walk_route(walk_points(name), str(OUT / ("walk-" + name + ".txt")))
        moves[name] = r; report((name, r))
    save("walks", moves); results["walks"] = moves


def finish():
    save("results-" + GATE2_MODE, results)
    (OUT / (GATE2_MODE + ".ok")).write_text("OK")


try:
    assert levels.load_level(LEVEL)
    wp = u.WorldPartitionBlueprintLibrary
    wp.load_actors([d.guid for d in wp.get_actor_descs()])
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    if GATE2_MODE == "build":
        build(); finish()
    else:
        check_heights()
        check_sightlines()
        save("results-verify-partial", results)
        u.HCCheckpointLib.prepare_walk()
        u.EditorPythonScripting.set_keep_python_script_alive(True)
        started = time.monotonic()

        def tick(delta):
            play = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world()
            if not play:
                if time.monotonic() - started < 180:
                    return
            elif time.monotonic() - started < 8:
                return
            u.unregister_slate_post_tick_callback(handle)
            try:
                assert play and levels.is_in_play_in_editor()
                run_walks()
                finish()
            except Exception:
                report(traceback.format_exc()); (OUT / "verify.error").write_text(traceback.format_exc())
            finally:
                levels.editor_request_end_play()
                u.EditorPythonScripting.set_keep_python_script_alive(False)
                u.SystemLibrary.quit_editor()
        levels.editor_request_begin_play()
        handle = u.register_slate_post_tick_callback(tick)
except Exception:
    report(traceback.format_exc())
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / (GATE2_MODE + ".error")).write_text(traceback.format_exc())
    raise
