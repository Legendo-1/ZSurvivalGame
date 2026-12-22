"""Concept match inside Unreal (headless, through run_concept.ps1; the editor must be closed).

HC_CONCEPT_MODE=build   : landscape heights from concept.r16, ground masks, water bodies, falls sheet,
                          vista skirt, and the concept greybox (CG_ actors, replacing the Gate 2 G2_ ones).
HC_CONCEPT_MODE=verify  : compare the landscape with concept.r16, then walk the main routes in PIE.
HC_CONCEPT_MODE=capture : render the eight concept views (level cameras with the paintings' lens shift).
Everything here comes from Saved/HighlandConcept/ue (bake.py) and ../concept_layout.py.
"""
from pathlib import Path
from array import array
import os, sys, json, math, time, traceback
import unreal as u

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
BAKE = REPO / "Saved/HighlandConcept/ue"
LAYOUT = json.loads((BAKE / "layout.json").read_text())   # from export_layout.py (no numpy in here)

FOLDER = "/Game/Maps/Biome1_HighlandCitadel"
LEVEL = FOLDER + "/L_HC_Phase3A_Test"
GROUND = FOLDER + "/Ground"
DL_ASSET = FOLDER + "/DL_HC_Concept_Greybox"
PREFIX, OLD_PREFIX = "CG_", "G2_"
MODE = os.environ.get("HC_CONCEPT_MODE", "verify")
levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
N, SP = 2017, 2000 / 2016
results = {}


def report(msg):
    u.log("HCCM " + str(msg))


def save(name, obj):
    (BAKE / (name + ".json")).write_text(json.dumps(obj, indent=1))


def vec(x, y, z):
    return u.Vector((x - 1000) * 100, (1000 - y) * 100, z * 100)


heights = array("H"); heights.frombytes((BAKE / "concept.r16").read_bytes())
assert len(heights) == N * N


def ground(x, y):
    r = min(max(int(round((2000 - y) / SP)), 0), N - 1)
    c = min(max(int(round(x / SP)), 0), N - 1)
    return heights[r * N + c] * 1100 / 65536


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
    return t[4], (t[9].get_actor_label() if t[9] else None)


def floor_at(x, y):
    p, _ = trace(vec(x, y, 1600), vec(x, y, -30))
    return p.z / 100 if p else None


def by_label(label):
    return [a for a in actors.get_all_level_actors() if a.get_actor_label() == label]


# ------------------------------------------------------------------ build: ground
def import_texture(png, name):
    task = u.AssetImportTask()
    task.filename = str(png)
    task.destination_path = GROUND
    task.destination_name = name
    task.replace_existing = True
    task.automated = True
    task.save = False
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    tex = u.load_asset(GROUND + "/" + name)
    assert tex, name
    tex.set_editor_property("srgb", False)
    tex.set_editor_property("compression_settings", u.TextureCompressionSettings.TC_MASKS)
    tex.set_editor_property("address_x", u.TextureAddress.TA_CLAMP)
    tex.set_editor_property("address_y", u.TextureAddress.TA_CLAMP)
    assert u.EditorAssetLibrary.save_loaded_asset(tex)


def build_ground():
    r = u.HCCheckpointLib.apply_heights(str(BAKE / "concept.r16"))
    report(("apply_heights", r)); results["apply_heights"] = r
    assert r.startswith("OK"), r
    for png in sorted(BAKE.glob("M_HC_*.png")):
        import_texture(png, png.stem)
    results["masks"] = [p.stem for p in sorted(BAKE.glob("M_HC_*.png"))]
    u.HCCheckpointLib.finish_ground_rendering()


# ------------------------------------------------------------------ build: water
def mesh_from(dm, path):
    if u.EditorAssetLibrary.does_asset_exist(path):
        assert u.EditorAssetLibrary.delete_asset(path), path
    opts = u.GeometryScriptCreateNewStaticMeshAssetOptions()
    opts.set_editor_property("enable_recompute_normals", True)
    opts.set_editor_property("enable_recompute_tangents", True)
    mesh, outcome = u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dm, path, opts)
    assert mesh, (path, outcome)
    assert u.EditorAssetLibrary.save_loaded_asset(mesh, False)
    return mesh


def build_water():
    water = json.loads((BAKE / "water.json").read_text())
    for label, rows in water.items():
        lake = label in ("Sunken Mirror", "High Glacial Tarn")
        r = u.HCCheckpointLib.set_water(label, lake, [vec(*p[:3]) for p in rows],
                                        [u.Vector2D(p[3] * 100, p[4] * 100) for p in rows])
        report((label, r)); assert r == "OK", (label, r)
    gone = []
    for label in ("Eastern Braid", "Peat Fens Outflow"):       # no such reaches in the concept world
        for a in by_label(label):
            actors.destroy_actor(a); gone.append(label)
    results["water"] = {"set": list(water), "removed": gone}
    # lake surfaces: flat meshes cut to the new shorelines
    for label, name in (("Sunken Mirror", "SM_HC_SunkenMirror_Surface_C"), ("High Glacial Tarn", "SM_HC_Tarn_Surface_C")):
        body, = by_label(label)
        spline = body.get_water_spline()
        n = spline.get_number_of_spline_points() * 4
        pts = [spline.get_location_at_spline_input_key(i / 4, u.SplineCoordinateSpace.WORLD) for i in range(n)]
        cx = (min(p.x for p in pts) + max(p.x for p in pts)) / 2
        cy = (min(p.y for p in pts) + max(p.y for p in pts)) / 2
        dm = u.DynamicMesh()
        u.GeometryScript_Primitives.append_triangulated_polygon(dm, u.GeometryScriptPrimitiveOptions(), u.Transform(),
                                                                [u.Vector2D(p.x - cx, p.y - cy) for p in pts], False)
        body.get_water_body_component().set_editor_property("water_mesh_override", mesh_from(dm, FOLDER + "/Water/" + name))
    # the Weeping Chasm curtain
    falls = json.loads((BAKE / "falls.json").read_text())
    body, = by_label("Weeping Chasm")
    origin = body.get_actor_location()
    buf = u.GeometryScriptSimpleMeshBuffers()
    buf.set_editor_property("vertices", [vec(*v) - origin for v in falls["vertices"]])
    buf.set_editor_property("triangles", [u.IntVector(*t) for t in falls["triangles"]])
    buf.set_editor_property("uv0", [u.Vector2D(*t) for t in falls["uvs"]])
    dm = u.DynamicMesh()
    u.GeometryScript_MeshEdits.append_buffers_to_mesh(dm, buf)
    sheet = mesh_from(dm, FOLDER + "/Water/SM_HC_WeepingChasmSheet_C")
    # a mesh made from geometry script has no material slot, so a component material has nowhere to go
    slot = u.StaticMaterial()
    slot.set_editor_property("material_interface", foam_material())
    slot.set_editor_property("material_slot_name", "Foam")
    sheet.set_editor_property("static_materials", [slot])
    assert u.EditorAssetLibrary.save_loaded_asset(sheet, False)
    results["falls_slots"] = len(sheet.get_editor_property("static_materials"))
    # foam: unlit, two-sided off-white, so the falls read as a bright cascade even deep in the bowl's
    # shadow (11), as under the painting's overcast light; not the dark still-water surface
    assert u.HCCheckpointLib.fit_falls(sheet, foam_material())
    results["falls"] = len(falls["vertices"])


# ------------------------------------------------------------------ build: vista skirt
def build_skirt():
    path = FOLDER + "/SM_HC_VistaSkirt"
    u.SystemLibrary.execute_console_command(world, "Interchange.FeatureFlags.Import.FBX 0")
    task = u.AssetImportTask()
    task.filename = str(BAKE / "SM_HC_VistaSkirt.fbx")
    task.destination_path = FOLDER
    task.destination_name = "SM_HC_VistaSkirt"
    task.replace_existing = True
    task.automated = True
    task.save = True
    opts = u.FbxImportUI()
    opts.set_editor_property("automated_import_should_detect_type", False)
    opts.mesh_type_to_import = u.FBXImportType.FBXIT_STATIC_MESH
    opts.import_mesh = True
    opts.import_materials = False
    opts.import_textures = False
    data = opts.static_mesh_import_data
    data.set_editor_property("convert_scene_unit", True)
    data.set_editor_property("auto_generate_collision", False)
    data.set_editor_property("generate_lightmap_u_vs", False)
    task.options = opts
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    mesh = u.load_asset(path)
    assert mesh
    b = mesh.get_bounding_box()
    results["skirt_bounds_m"] = [round(v / 100) for v in (b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z)]
    skirt = [a for a in actors.get_all_level_actors() if isinstance(a, u.StaticMeshActor)
             and a.static_mesh_component.static_mesh == mesh]
    results["skirt_actors"] = [(a.get_actor_label(), str(a.get_actor_rotation())) for a in skirt]


# ------------------------------------------------------------------ build: greybox
def spawn_box(b, cube):
    x, y = b["c"]; sx, sy = b["size"][:2]
    if "zc" in b:
        sz, zc = b["size"][2], b["zc"]
    else:
        z0, z1 = b["z"]
        if z0 == "ground":
            g = ground_min(x, y, sx, sy, b["yaw"])
            z0, z1 = (g - 1.0, ground(x, y) + 0.4) if z1 is None else (g - 1.0, z1)
        sz, zc = z1 - z0, (z0 + z1) / 2
    a = actors.spawn_actor_from_class(u.StaticMeshActor, vec(x, y, zc), u.Rotator(roll=0, pitch=b["pitch"], yaw=-b["yaw"]))
    comp = a.static_mesh_component
    comp.set_static_mesh(cube)
    a.set_actor_scale3d(u.Vector(b["size"][0], b["size"][1], sz))
    a.set_actor_label(PREFIX + b["name"])
    a.set_folder_path("ConceptGreybox/" + b["folder"].split("/")[-1])
    if not b["collide"]:
        comp.set_collision_profile_name("NoCollision")
        comp.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    if b["always"]:
        a.set_editor_property("is_spatially_loaded", False)
    return a


def view_eye(V):
    x, y, z = V["eye"]
    return x, y, (ground(x, y) + 1.7 if z is None else z)


def build_greybox():
    old = [a for a in actors.get_all_level_actors()
           if a.get_actor_label().startswith((OLD_PREFIX, PREFIX)) and not isinstance(a, u.PlayerStart)]
    results["removed_greybox"] = {"G2_": sum(a.get_actor_label().startswith(OLD_PREFIX) for a in old),
                                  "CG_": sum(a.get_actor_label().startswith(PREFIX) for a in old)}
    if old:
        actors.destroy_actors(old)
    cube = u.load_asset("/Engine/BasicShapes/Cube.Cube")
    spawned = [spawn_box(b, cube) for b in LAYOUT["boxes"]]
    for label, x, y, kind in LAYOUT["markers"]:
        g = ground(x, y)
        tp = actors.spawn_actor_from_class(u.TargetPoint, vec(x, y, g + 0.5), u.Rotator())
        tp.set_actor_label(PREFIX + "Marker " + label); tp.set_folder_path("ConceptGreybox/Markers")
        text = actors.spawn_actor_from_class(u.TextRenderActor, vec(x, y, g + 4.6), u.Rotator(roll=0, pitch=0, yaw=90))
        tc = text.text_render
        tc.set_editor_property("text", label)
        tc.set_editor_property("world_size", 60.0)
        tc.set_editor_property("horizontal_alignment", u.HorizTextAligment.EHTA_CENTER)
        tc.set_editor_property("text_render_color", u.Color(255, 190, 60, 255))
        text.set_actor_label(PREFIX + "Marker text " + label); text.set_folder_path("ConceptGreybox/Markers")
        spawned += [tp, text]
    for k, V in LAYOUT["views"].items():
        cam = actors.spawn_actor_from_class(u.CameraActor, vec(*view_eye(V)), u.Rotator(roll=0, pitch=V["pitch"], yaw=-V["yaw"]))
        cc = cam.camera_component
        cc.set_editor_property("field_of_view", float(V["fov"]))
        cc.set_editor_property("aspect_ratio", 1376 / 768)
        cam.set_actor_label(PREFIX + f"Concept View {k} (lens shift {V.get('shift', 0):+.3f})")
        cam.set_folder_path("ConceptGreybox/Views")
        spawned.append(cam)
    # the falls curtain as a plain actor too: the sheet inside the river water body does not render
    sheet = FOLDER + "/Water/SM_HC_WeepingChasmSheet_C"
    if u.EditorAssetLibrary.does_asset_exist(sheet):
        body, = by_label("Weeping Chasm")
        fa = actors.spawn_actor_from_class(u.StaticMeshActor, body.get_actor_location(), u.Rotator())
        fc = fa.static_mesh_component
        fc.set_static_mesh(u.load_asset(sheet))
        fc.set_material(0, foam_material())
        fc.set_collision_profile_name("NoCollision")
        fc.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
        fa.set_actor_label(PREFIX + "Weeping Chasm falls")
        fa.set_folder_path("ConceptGreybox/Water")
        fa.set_editor_property("is_spatially_loaded", False)
        spawned.append(fa)
        o, e = fa.get_actor_bounds(False)
        results["falls_actor_m"] = [round(v / 100, 1) for v in (o.x, o.y, o.z, e.x, e.y, e.z)]
    starts = [a for a in actors.get_all_level_actors() if isinstance(a, u.PlayerStart)]
    ax, ay = LAYOUT.get("player_start", [1012, 858])   # the bottom village street (T1), facing up the village
    for s in starts:
        s.set_actor_location(vec(ax, ay, ground(ax, ay) + 1.0), False, False)
        s.set_actor_rotation(u.Rotator(roll=0, pitch=0, yaw=-90.0), False)
    results["player_starts"] = len(starts)
    try:
        tools = u.AssetToolsHelpers.get_asset_tools()
        asset = u.load_asset(DL_ASSET) if u.EditorAssetLibrary.does_asset_exist(DL_ASSET) else \
            tools.create_asset("DL_HC_Concept_Greybox", FOLDER, u.DataLayerAsset, u.DataLayerFactory())
        asset.set_editor_property("data_layer_type", u.DataLayerType.EDITOR)
        u.EditorAssetLibrary.save_loaded_asset(asset)
        dls = u.get_editor_subsystem(u.DataLayerEditorSubsystem)
        inst = dls.get_data_layer_instance(asset)
        if not inst:
            p = u.DataLayerCreationParameters(); p.set_editor_property("data_layer_asset", asset)
            inst = dls.create_data_layer_instance(p)
        results["data_layer"] = bool(dls.add_actors_to_data_layer(spawned, inst))
    except Exception as e:
        results["data_layer"] = "skipped: " + repr(e)
    results["spawned"] = len(spawned)


# ------------------------------------------------------------------ verify
def walks():
    return LAYOUT["walks"]


def check_heights():
    d = BAKE / "verify"; d.mkdir(exist_ok=True)
    r = u.HCCheckpointLib.read_geometry(str(d))
    same = (d / "land.r16").read_bytes() == (BAKE / "concept.r16").read_bytes()
    results["landscape_equals_concept_r16"] = same; results["read_geometry"] = r
    report(("heights", r, same))


def run_walks():
    moves = {}
    for name, pts in walks().items():
        p3 = [vec(x, y, max(ground(x, y), floor_at(x, y) or -1e9)) for x, y in pts]
        r = u.HCCheckpointLib.walk_route(p3, str(BAKE / ("walk-" + name.split(",")[0].replace(" ", "-") + ".txt")))
        moves[name] = r; report((name, r))
    save("walks", moves); results["walks"] = moves


def foam_material():
    path = FOLDER + "/Water/M_HC_FallsFoam"
    if u.EditorAssetLibrary.does_asset_exist(path):
        return u.load_asset(path)
    mel = u.MaterialEditingLibrary
    mat = u.AssetToolsHelpers.get_asset_tools().create_asset("M_HC_FallsFoam", FOLDER + "/Water", u.Material,
                                                             u.MaterialFactoryNew())
    mat.set_editor_property("shading_model", u.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property("two_sided", True)
    c = mel.create_material_expression(mat, u.MaterialExpressionConstant3Vector, -300, 0)
    c.set_editor_property("constant", u.LinearColor(3.4, 3.6, 3.8, 1.0))   # as bright as sunlit snow in the capture
    mel.connect_material_property(c, "", u.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(mat)
    u.EditorAssetLibrary.save_loaded_asset(mat)
    return mat


# ------------------------------------------------------------------ capture
def capture():
    dest = BAKE / "views"; dest.mkdir(exist_ok=True)
    # the sun follows each camera (from behind the viewer, a little to one side), so every view is
    # front-lit like the paintings' overcast light; extra directional fills added nothing here
    key = actors.spawn_actor_from_class(u.DirectionalLight, u.Vector(0, 0, 150000), u.Rotator(pitch=-38, yaw=-115), transient=True)
    key.get_component_by_class(u.DirectionalLightComponent).set_intensity(8.0)
    key.get_component_by_class(u.DirectionalLightComponent).set_cast_shadows(False)   # no cast shadows from what is behind the viewer
    # ambient from a sky light (extra directional lights add next to nothing here): one sky light only is
    # active, so reuse the level's if it has one (the capture run does not save the map)
    skies = [a for a in actors.get_all_level_actors() if isinstance(a, u.SkyLight)] or         [actors.spawn_actor_from_class(u.SkyLight, u.Vector(0, 0, 150000), u.Rotator(), transient=True)]
    for sky in skies:
        sc = sky.get_component_by_class(u.SkyLightComponent)
        sc.set_mobility(u.ComponentMobility.MOVABLE)
        sc.set_editor_property("source_type", u.SkyLightSourceType.SLS_SPECIFIED_CUBEMAP)
        sc.set_editor_property("cubemap", u.load_asset("/Engine/MapTemplates/Sky/DaylightAmbientCubemap"))
        sc.set_editor_property("lower_hemisphere_is_black", False)
        sc.set_intensity(1.5)
        sc.recapture_sky()
    results["sky_lights"] = len(skies)
    cam = actors.spawn_actor_from_class(u.SceneCapture2D, u.Vector(0, 0, 150000), transient=True)
    comp = cam.get_component_by_class(u.SceneCaptureComponent2D)
    comp.set_editor_property("capture_every_frame", False)
    comp.set_editor_property("capture_on_movement", False)
    comp.set_editor_property("capture_source", u.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
    pp = comp.get_editor_property("post_process_settings")
    for name, val in (("auto_exposure_min_brightness", 1.0), ("auto_exposure_max_brightness", 1.0)):
        pp.set_editor_property("override_" + name, True); pp.set_editor_property(name, val)
    comp.set_editor_property("post_process_settings", pp)
    flags = []
    for name in ("Fog", "Bloom", "EyeAdaptation", "MotionBlur"):
        f = u.EngineShowFlagsSetting(); f.set_editor_property("show_flag_name", name); f.set_editor_property("enabled", False)
        flags.append(f)
    comp.set_editor_property("show_flag_settings", flags)
    u.HCCheckpointLib.finish_ground_rendering()
    shots = {}
    for k, V in LAYOUT["views"].items():
        dv = V.get("shift", 0.0) * 1376
        h = int(768 + 2 * abs(dv)) // 2 * 2
        target = u.RenderingLibrary.create_render_target2d(world, 1376, h, u.TextureRenderTargetFormat.RTF_RGBA8)
        comp.set_editor_property("texture_target", target)
        comp.set_editor_property("fov_angle", float(V["fov"]))
        cam.set_actor_location_and_rotation(vec(*view_eye(V)), u.Rotator(roll=0, pitch=V["pitch"], yaw=-V["yaw"]), False, True)
        key.set_actor_rotation(u.Rotator(roll=0, pitch=-40, yaw=-V["yaw"] - 25), False)
        comp.capture_scene()                           # first render requests any missing shaders
        u.HCCheckpointLib.finish_ground_rendering()    # wait for them, else new materials draw as the default
        comp.capture_scene()
        u.RenderingLibrary.export_render_target(world, target, str(dest), f"{k}_tall.png")
        shots[k] = {"height": h, "crop_top": int(round(abs(dv) - dv)), "eye": view_eye(V)}
    save("shots", shots)
    for a in (cam, key):
        actors.destroy_actor(a)


def finish():
    save("results-" + MODE, results)
    (BAKE / (MODE + ".ok")).write_text("OK")


try:
    assert levels.load_level(LEVEL)
    wp = u.WorldPartitionBlueprintLibrary
    wp.load_actors([d.guid for d in wp.get_actor_descs()])
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    if MODE == "greybox":
        build_greybox(); report("greybox done")
        results["saved"] = bool(u.EditorLoadingAndSavingUtils.save_dirty_packages(True, True))
        assert results["saved"]
        finish()
    elif MODE == "build":
        build_ground(); report("ground done")
        build_water(); report("water done")
        build_skirt(); report("skirt done")
        build_greybox(); report("greybox done")
        results["saved"] = bool(u.EditorLoadingAndSavingUtils.save_dirty_packages(True, True))
        assert results["saved"]
        finish()
    elif MODE == "capture":
        capture(); finish()
    else:
        check_heights()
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
                run_walks(); finish()
            except Exception:
                report(traceback.format_exc()); (BAKE / "verify.error").write_text(traceback.format_exc())
            finally:
                levels.editor_request_end_play()
                u.EditorPythonScripting.set_keep_python_script_alive(False)
                u.SystemLibrary.quit_editor()
        levels.editor_request_begin_play()
        handle = u.register_slate_post_tick_callback(tick)
except Exception:
    report(traceback.format_exc())
    (BAKE / (MODE + ".error")).write_text(traceback.format_exc())
    raise
