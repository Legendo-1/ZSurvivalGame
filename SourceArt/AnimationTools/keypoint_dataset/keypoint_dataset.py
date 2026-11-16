"""
Synthetic 2D keypoint dataset generator for a rigged character.

Blender 3.6 - 5.x.  Run it headless (recommended, the UI freezes while it works):

    blender -b character.blend -P keypoint_dataset.py -- --out D:/kp_dataset --count 3000

Useful flags (all optional, defaults come from CONFIG below):
    --out DIR            output folder
    --count N            number of samples (3000)
    --start N            first sample index; with the default "skip finished samples"
                         behaviour you can simply re-run after a crash to resume
    --seed N             global seed (every sample is reproducible from seed + index)
    --engine EEVEE|CYCLES
    --res WxH            resolution of ONE view; the saved image is (2*W) x H
    --armature NAME      armature object to use (default: first armature in the scene)
    --overwrite          re-render samples that already exist
    --calibrate-only     print the per-bone joint-limit table and exit (check this first!)

Output:
    OUT/images/000000.png    split screen: left = Camera_Front, right = Camera_Side
    OUT/labels/000000.json   frame number + 2D pixel coords of every bone head/tail
    OUT/skeleton.json        bone list, parents, joint limits, camera setup

Pixel convention: origin at the TOP-LEFT corner of the full split-screen image,
x to the right, y down, continuous coordinates (pixel (i, j) covers [i, i+1) x [j, j+1)).
Side-view x values already include the +W offset of the right half.
Labels are taken at the centre of the motion-blur shutter, i.e. the sharp pose the
blur streaks are centred on.
"""

import argparse
import colorsys
import json
import math
import os
import random
import re
import sys
import time

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Euler, Matrix, Vector

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
CONFIG = dict(
    out_dir="//keypoint_dataset",   # "//" = next to the .blend file
    count=3000,
    start=0,
    seed=1234,
    engine="EEVEE",                 # "EEVEE" (fast) or "CYCLES"
    view_res=(512, 512),            # one view; final image is (2*W) x H
    armature_name=None,             # None = first armature object in the scene

    # Character orientation in the ARMATURE OBJECT's local space.
    # Blender convention: characters face -Y with +Z up.
    front_axis_local=(0.0, -1.0, 0.0),
    up_axis_local=(0.0, 0.0, 1.0),
    side_camera_on="LEFT",          # Camera_Side sits on the character's LEFT
                                    # (= Blender "Right Ortho" view for a -Y-facing character)
    ortho_margin=1.35,              # frame = largest rest-pose extent * margin

    # Bones. None = automatic (see select_bones()).
    pose_bones=None,                # bones that get random rotations
    keypoint_bones=None,            # bones whose head/tail go into the labels
    # Raw local-Euler overrides in degrees, bypassing the name heuristics:
    #   {"mixamorig:LeftForeArm": {"x": (0, 130), "y": (-40, 40), "z": (0, 0)}}
    limit_overrides={},
    range_scale=1.0,                # shrink (<1) or widen (>1) every joint range
    finger_curl_dir="down",         # "down" for palms-down T-pose rigs, "in" for A-pose palms-in
    mute_ik=True,                   # IK would override the random FK rotations

    # Lighting
    hide_existing_lights=True,
    key_strength=3.0,               # sun strength (W/m^2)

    # Motion blur
    blur_probability=0.75,          # fraction of samples rendered with motion blur
    shutter_range=(0.2, 1.0),       # shutter length in frames
    blur_max_deg_per_frame=20.0,    # max angular speed of a joint channel
    blur_max_root_speed=0.04,       # max body translation, fraction of body size per frame
    eevee_blur_steps=4,

    cycles_samples=64,
    eevee_samples=32,
    frame=100,                      # scene frame used for rendering
    overwrite=False,
)

# ---------------------------------------------------------------------------
# Joint limit heuristics
# ---------------------------------------------------------------------------
# Every bone is posed with three anatomical channels:
#   flex  (min, max, dir): main bend. Positive values move the bone's TAIL toward
#                          "dir" in character space; the script works out which
#                          local axis and sign does that, so it is roll-independent.
#   abd   (min, max, dir): side bend on the other perpendicular axis
#                          (dir None = symmetric range, sign does not matter).
#   twist (min, max):      rotation around the bone's own Y axis.
# dir is one of: front, back, up, down, out (away from the body midline), in.
# Patterns are matched in order against the lower-cased bone name with common
# prefixes (mixamorig:, DEF-, ORG-, CC_Base_, ...) removed.
FINGER = "__finger__"  # replaced by CONFIG["finger_curl_dir"]
JOINT_CLASSES = [
    # name,      regex,                                                    flex,               abd,               twist
    ("fixed",    r"(_?end$|twist|(^|[^a-z])(eye|lid|lip|nose|brow|cheek|ear|chin|forehead|temple|tongue|teeth)"
                 r"|weapon|prop|socket|attach|helper|corrective|pole|target|(^|[^a-z])ik([^a-z]|$)|^root$)",
                                                                         (0, 0, None),       (0, 0, None),      (0, 0)),
    ("thumb",    r"thumb",                                               (-15, 25, None),    (-15, 15, None),   (-5, 5)),
    ("finger",   r"(index|middle|ring|pinky|little|finger)",             (-5, 70, FINGER),   (-8, 8, None),     (0, 0)),
    ("toe",      r"(toe|ball)",                                          (-20, 30, "up"),    (0, 0, None),      (0, 0)),
    ("foot",     r"(foot|ankle|heel)",                                   (-35, 20, "up"),    (-12, 12, None),   (-8, 8)),
    ("thigh",    r"(thigh|up_?leg|upper_?leg)",                          (-20, 80, "front"), (-12, 35, "out"),  (-25, 25)),
    ("shin",     r"(shin|calf|knee|lower_?leg|leg)",                     (0, 115, "back"),   (-2, 2, None),     (-5, 5)),
    ("forearm",  r"(forearm|lower_?arm|elbow)",                          (0, 130, "front"),  (-3, 3, None),     (-40, 40)),
    ("hand",     r"(hand|wrist|palm)",                                   (-45, 45, None),    (-20, 20, None),   (-10, 10)),
    ("clavicle", r"(clavicle|collar|shoulder)",                          (-8, 8, None),      (-8, 18, "up"),    (-5, 5)),
    ("upperarm", r"(upper_?arm|arm)",                                    (-30, 80, "front"), (-25, 55, "up"),   (-40, 40)),
    ("jaw",      r"jaw",                                                 (0, 18, "down"),    (-3, 3, None),     (-3, 3)),
    ("neck",     r"neck",                                                (-20, 30, "front"), (-20, 20, None),   (-35, 35)),
    ("head",     r"head",                                                (-20, 25, "front"), (-15, 15, None),   (-30, 30)),
    ("spine",    r"(spine|chest|torso|abdomen|waist)",                   (-12, 25, "front"), (-12, 12, None),   (-15, 15)),
    ("hips",     r"(hips?|pelvis)",                                      (-8, 8, None),      (-8, 8, None),     (-20, 20)),
    ("tail",     r"tail",                                                (-30, 30, None),    (-30, 30, None),   (-10, 10)),
    ("wing",     r"wing",                                                (-35, 35, None),    (-35, 35, None),   (-10, 10)),
]
GENERIC_CLASS = ("generic", None, (-10, 10, None), (-10, 10, None), (-8, 8))

NAME_PREFIX_RE = re.compile(r"^(mixamorig\d*[:_]|def[-_.]|org[-_.]|mch[-_.]|bip\d*[ _]|cc_base_)")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def log(msg):
    print(f"[keypoints] {msg}", flush=True)


def parse_args(cfg):
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser(prog="keypoint_dataset.py")
    p.add_argument("--out")
    p.add_argument("--count", type=int)
    p.add_argument("--start", type=int)
    p.add_argument("--seed", type=int)
    p.add_argument("--engine", choices=["EEVEE", "CYCLES"])
    p.add_argument("--res")
    p.add_argument("--armature")
    p.add_argument("--overwrite", action="store_true")
    p.add_argument("--calibrate-only", action="store_true")
    a = p.parse_args(argv)
    cfg = dict(cfg)
    if a.out: cfg["out_dir"] = a.out
    if a.count is not None: cfg["count"] = a.count
    if a.start is not None: cfg["start"] = a.start
    if a.seed is not None: cfg["seed"] = a.seed
    if a.engine: cfg["engine"] = a.engine
    if a.res:
        w, h = a.res.lower().split("x")
        cfg["view_res"] = (int(w), int(h))
    if a.armature: cfg["armature_name"] = a.armature
    if a.overwrite: cfg["overwrite"] = True
    cfg["calibrate_only"] = a.calibrate_only
    return cfg


def resolve_out_dir(path):
    if path.startswith("//"):
        base = os.path.dirname(bpy.data.filepath) if bpy.data.filepath else os.getcwd()
        path = os.path.join(base, path[2:])
    return os.path.abspath(path)


def find_armature(scene, name):
    if name:
        ob = bpy.data.objects.get(name)
        if ob is None or ob.type != 'ARMATURE':
            raise RuntimeError(f"Armature object '{name}' not found")
        return ob
    arms = [o for o in scene.objects if o.type == 'ARMATURE']
    if not arms:
        raise RuntimeError("No armature object in the scene")
    if len(arms) > 1:
        log(f"Several armatures found, using '{arms[0].name}' (pass --armature to choose)")
    return arms[0]


def character_meshes(scene, arm):
    out = []
    for ob in scene.objects:
        if ob.type != 'MESH':
            continue
        uses_arm = any(m.type == 'ARMATURE' and m.object == arm for m in ob.modifiers)
        if uses_arm or ob.parent == arm:
            out.append(ob)
    return out


def normalize_name(name):
    return NAME_PREFIX_RE.sub("", name.lower())


def classify_bone(name):
    n = normalize_name(name)
    for cls in JOINT_CLASSES:
        if re.search(cls[1], n):
            return cls
    return GENERIC_CLASS


def rotation_path(pb):
    return {'QUATERNION': "rotation_quaternion", 'AXIS_ANGLE': "rotation_axis_angle"}.get(
        pb.rotation_mode, "rotation_euler")


def set_bone_rotation(pb, euler_xyz, compat=None):
    """Write an XYZ Euler into the bone's own rotation mode. Returns a value usable as `compat`."""
    mode = pb.rotation_mode
    if mode == 'QUATERNION':
        q = euler_xyz.to_quaternion()
        if compat is not None:
            q.make_compatible(compat)
        pb.rotation_quaternion = q
        return q
    if mode == 'AXIS_ANGLE':
        q = euler_xyz.to_quaternion()
        if compat is not None:
            q.make_compatible(compat)
        axis, angle = q.to_axis_angle()
        pb.rotation_axis_angle = (angle, axis.x, axis.y, axis.z)
        return q
    e = euler_xyz.to_matrix().to_euler(mode, compat) if compat is not None else euler_xyz.to_matrix().to_euler(mode)
    pb.rotation_euler = e
    return e


# ---------------------------------------------------------------------------
# Character frame, bone selection, joint calibration
# ---------------------------------------------------------------------------
def character_axes(arm, cfg):
    m3 = arm.matrix_world.to_3x3()
    up = (m3 @ Vector(cfg["up_axis_local"])).normalized()
    front = m3 @ Vector(cfg["front_axis_local"])
    front = (front - up * front.dot(up)).normalized()
    right = front.cross(up).normalized()          # the character's right-hand side
    return front, right, up


def select_bones(arm, cfg):
    bones = arm.pose.bones
    if cfg["pose_bones"]:
        pose = [b for b in cfg["pose_bones"] if b in bones]
        missing = set(cfg["pose_bones"]) - set(pose)
        if missing:
            log(f"WARNING pose_bones not found: {sorted(missing)}")
    else:
        def driven(pb):
            return any(c.type not in {'LIMIT_ROTATION', 'LIMIT_LOCATION', 'LIMIT_SCALE', 'LIMIT_DISTANCE'}
                       and not c.mute for c in pb.constraints)
        pose = [pb.name for pb in bones if pb.bone.use_deform and not driven(pb)]
        if not pose:
            pose = [pb.name for pb in bones if not driven(pb)]
        pose = [n for n in pose if classify_bone(n)[0] != "fixed" or n in cfg["limit_overrides"]]

    if cfg["keypoint_bones"]:
        kps = [b for b in cfg["keypoint_bones"] if b in bones]
    else:
        kps = [pb.name for pb in bones if pb.bone.use_deform] or [pb.name for pb in bones]
    return pose, kps


def direction_vector(token, axes, head_world, body_center, cfg):
    front, right, up = axes
    if token == FINGER:
        token = cfg["finger_curl_dir"]
    if token in ("out", "in"):
        side = (head_world - body_center).dot(right)
        out = right if side >= 0 else -right
        return out if token == "out" else -out
    return {"front": front, "back": -front, "up": up, "down": -up}[token]


def calibrate_joints(arm, pose_names, axes, body_center, cfg):
    """Turn the anatomical classes into per-bone (local axis, sign, min, max) channels.

    The axis/sign of a directional channel is the one that moves the bone tail
    most toward the wanted direction in the REST pose, computed analytically from
    the rest pose-space matrix (independent of bone roll and rig conventions).
    """
    dg = bpy.context.evaluated_depsgraph_get()
    arm_eval = arm.evaluated_get(dg)
    mw3 = arm_eval.matrix_world.to_3x3()
    scale = cfg["range_scale"]
    specs = {}
    for name in pose_names:
        pb = arm.pose.bones[name]
        pbe = arm_eval.pose.bones[name]
        if name in cfg["limit_overrides"]:
            ov = cfg["limit_overrides"][name]
            chans = [(i, 1, *ov.get(k, (0, 0))) for i, k in enumerate("xyz")]
            specs[name] = dict(cls="override", channels=chans)
            continue

        cls_name, _, flex, abd, twist = classify_bone(name)
        rest3 = mw3 @ pbe.matrix.to_3x3()
        head_w = arm_eval.matrix_world @ pbe.head
        tail_local = Vector((0.0, max(pbe.length, 1e-4), 0.0))

        def tail_motion(axis, sign):
            e = [0.0, 0.0, 0.0]
            e[axis] = sign * math.radians(20.0)
            d = Euler(e, 'XYZ').to_matrix() @ tail_local - tail_local
            return (rest3 @ d).normalized()

        def best(token):
            want = direction_vector(token, axes, head_w, body_center, cfg)
            return max(((ax, s) for ax in (0, 2) for s in (1, -1)),
                       key=lambda c: tail_motion(*c).dot(want))

        if flex[2]:
            f_axis, f_sign = best(flex[2])
            a_axis = 2 - f_axis
            a_sign = 1
            if abd[2]:
                want = direction_vector(abd[2], axes, head_w, body_center, cfg)
                a_sign = 1 if tail_motion(a_axis, 1).dot(want) >= 0 else -1
        elif abd[2]:
            a_axis, a_sign = best(abd[2])
            f_axis, f_sign = 2 - a_axis, 1
        else:
            f_axis, f_sign, a_axis, a_sign = 0, 1, 2, 1

        chans = [(f_axis, f_sign, flex[0] * scale, flex[1] * scale),
                 (a_axis, a_sign, abd[0] * scale, abd[1] * scale),
                 (1, 1, twist[0] * scale, twist[1] * scale)]
        # Respect the rig's own rotation locks.
        chans = [(ax, s, 0.0, 0.0) if pb.lock_rotation[ax] else (ax, s, lo, hi) for ax, s, lo, hi in chans]
        specs[name] = dict(cls=cls_name, channels=chans)
    return specs


def print_calibration(specs):
    log("Joint limits (local Euler axis, sign, min..max deg). Positive flex = toward the class direction.")
    for name, sp in specs.items():
        parts = [f"{'XYZ'[ax]}{'+' if s > 0 else '-'} {lo:6.1f}..{hi:6.1f}" for ax, s, lo, hi in sp["channels"]]
        log(f"  {name:40s} {sp['cls']:9s} | " + " | ".join(parts))


# ---------------------------------------------------------------------------
# Scene setup
# ---------------------------------------------------------------------------
def world_points(scene, arm, meshes):
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for ob in meshes:
        ob_eval = ob.evaluated_get(dg)
        pts += [ob_eval.matrix_world @ Vector(c) for c in ob_eval.bound_box]
    if not pts:
        arm_eval = arm.evaluated_get(dg)
        for pb in arm_eval.pose.bones:
            pts += [arm_eval.matrix_world @ pb.head, arm_eval.matrix_world @ pb.tail]
    return pts


def look_matrix(location, look_dir, up):
    z = (-look_dir).normalized()
    x = up.cross(z).normalized()
    y = z.cross(x)
    m = Matrix((x, y, z)).transposed().to_4x4()
    m.translation = location
    return m


def get_or_create(scene, name, kind, light_type=None):
    ob = bpy.data.objects.get(name)
    if ob is not None and ob.type != kind:
        raise RuntimeError(f"Object '{name}' exists but is not a {kind}")
    if ob is None:
        data = bpy.data.cameras.new(name) if kind == 'CAMERA' else bpy.data.lights.new(name, light_type)
        ob = bpy.data.objects.new(name, data)
    if ob.name not in scene.collection.objects and scene.objects.get(ob.name) is None:
        scene.collection.objects.link(ob)
    if kind == 'LIGHT' and ob.data.type != light_type:
        ob.data.type = light_type
    ob.parent = None
    ob.hide_render = False
    return ob


def setup_cameras(scene, arm, meshes, axes, cfg):
    front, right, up = axes
    pts = world_points(scene, arm, meshes)

    def extent(axis):
        vals = [p.dot(axis) for p in pts]
        return min(vals), max(vals)

    (f0, f1), (r0, r1), (u0, u1) = extent(front), extent(right), extent(up)
    center = front * (f0 + f1) / 2 + right * (r0 + r1) / 2 + up * (u0 + u1) / 2
    size = max(f1 - f0, r1 - r0, u1 - u0) * cfg["ortho_margin"]
    w, h = cfg["view_res"]
    aspect = w / h
    ortho = size * max(aspect, 1.0 / aspect)
    dist = size * 3.0

    side_dir = -right if cfg["side_camera_on"].upper() == "LEFT" else right
    cams = {}
    for name, offset_dir in (("Camera_Front", front), ("Camera_Side", side_dir)):
        cam = get_or_create(scene, name, 'CAMERA')
        cam.data.type = 'ORTHO'
        cam.data.ortho_scale = ortho
        cam.data.sensor_fit = 'AUTO'
        cam.data.shift_x = cam.data.shift_y = 0.0
        cam.data.clip_start = 0.01
        cam.data.clip_end = dist * 4.0
        cam.matrix_world = look_matrix(center + offset_dir * dist, -offset_dir, up)
        cams[name] = cam
    return cams["Camera_Front"], cams["Camera_Side"], center, size


def setup_render(scene, cfg):
    r = scene.render
    if cfg["engine"] == "CYCLES":
        r.engine = 'CYCLES'
        scene.cycles.samples = cfg["cycles_samples"]
        scene.cycles.use_denoising = True
        r.use_persistent_data = True
    else:
        for ident in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'):   # 4.2-4.5 / other versions
            try:
                r.engine = ident
                break
            except TypeError:
                continue
        scene.eevee.taa_render_samples = cfg["eevee_samples"]
        if hasattr(scene.eevee, "motion_blur_steps"):
            scene.eevee.motion_blur_steps = cfg["eevee_blur_steps"]
    w, h = cfg["view_res"]
    r.resolution_x, r.resolution_y = w, h
    r.resolution_percentage = 100
    r.pixel_aspect_x = r.pixel_aspect_y = 1.0
    r.use_border = False
    r.use_multiview = False
    r.use_file_extension = True
    r.image_settings.file_format = 'PNG'
    r.image_settings.color_mode = 'RGBA'
    r.image_settings.color_depth = '8'
    r.image_settings.compression = 15


def set_motion_blur(scene, enabled, shutter):
    r, ee = scene.render, scene.eevee
    for owner in (r, ee):                       # render.* (Cycles, EEVEE 4.2+), eevee.* (EEVEE < 4.2)
        if hasattr(owner, "use_motion_blur"):
            owner.use_motion_blur = enabled
        if hasattr(owner, "motion_blur_shutter"):
            owner.motion_blur_shutter = max(shutter, 0.01)
        if hasattr(owner, "motion_blur_position"):
            owner.motion_blur_position = 'CENTER'


def setup_world(scene):
    if scene.world is None:
        scene.world = bpy.data.worlds.new("KP_World")
    world = scene.world
    try:
        world.use_nodes = True      # deprecated (always on) in newer versions
    except Exception:
        pass
    bg = None
    if world.node_tree:
        bg = next((n for n in world.node_tree.nodes if n.type == 'BACKGROUND'), None)
    return world, bg


def random_tint(rng, max_sat, value=1.0):
    return colorsys.hsv_to_rgb(rng.random(), rng.uniform(0.0, max_sat), value)


def randomize_lighting(rng, key, fill, world, bg, axes, cfg):
    front, right, up = axes

    def aim(light, az_deg, el_deg):
        az, el = math.radians(az_deg), math.radians(el_deg)
        to_light = (math.cos(el) * (math.cos(az) * front + math.sin(az) * right) + math.sin(el) * up).normalized()
        light.matrix_world = look_matrix(Vector((0, 0, 0)), -to_light, up if abs(to_light.dot(up)) < 0.99 else front)
        return list(to_light)

    key_az, key_el = 35 + rng.uniform(-35, 35), 45 + rng.uniform(-15, 15)
    fill_az, fill_el = -65 + rng.uniform(-30, 30), 20 + rng.uniform(-10, 15)
    key_e = cfg["key_strength"] * rng.uniform(0.7, 1.3)
    fill_e = key_e * rng.uniform(0.15, 0.45)
    key_c, fill_c = random_tint(rng, 0.12), random_tint(rng, 0.12)

    info = dict(key=dict(direction_to_light=aim(key, key_az, key_el), strength=key_e, color=list(key_c)),
                fill=dict(direction_to_light=aim(fill, fill_az, fill_el), strength=fill_e, color=list(fill_c)))
    key.data.energy, key.data.color = key_e, key_c
    fill.data.energy, fill.data.color = fill_e, fill_c
    key.data.angle = math.radians(rng.uniform(0.5, 5.0))
    fill.data.angle = math.radians(rng.uniform(2.0, 10.0))

    w_col = random_tint(rng, 0.10, rng.uniform(0.25, 0.7))
    w_str = rng.uniform(0.4, 1.0)
    if bg is not None:
        bg.inputs["Color"].default_value = (*w_col, 1.0)
        bg.inputs["Strength"].default_value = w_str
    else:
        world.color = w_col
    info["world"] = dict(color=list(w_col), strength=w_str)
    return info


# ---------------------------------------------------------------------------
# Pose + motion
# ---------------------------------------------------------------------------
def sample_pose(rng, specs):
    """Per bone, per channel: triangular distribution between the limits, peaking at
    the neutral pose (0 clamped into range) so most poses are natural, extremes rarer."""
    pose = {}
    for name, sp in specs.items():
        vals = []
        for _, _, lo, hi in sp["channels"]:
            mode = min(max(0.0, lo), hi)
            vals.append(rng.triangular(lo, hi, mode))
        pose[name] = vals
    return pose


def channels_to_euler(spec, vals):
    e = [0.0, 0.0, 0.0]
    for (ax, s, _, _), v in zip(spec["channels"], vals):
        e[ax] += s * math.radians(v)
    return Euler(e, 'XYZ')


def clamp_vals(spec, vals):
    return [min(max(v, lo), hi) for (_, _, lo, hi), v in zip(spec["channels"], vals)]


def clear_temp_action(arm):
    ad = arm.animation_data
    if ad and ad.action:
        act = ad.action
        ad.action = None
        if act.get("kp_temp"):
            bpy.data.actions.remove(act)


def apply_sample(arm, specs, pose, rng, cfg, base_loc, body_size):
    """Sets the pose. With motion blur, keys frame-1 / frame / frame+1 (linear) so the
    shutter (centred on `frame`) sees joint and body motion; the pose at `frame`
    is exactly the sampled pose, so labels stay exact."""
    F = cfg["frame"]
    clear_temp_action(arm)
    arm.location = base_loc
    use_blur = rng.random() < cfg["blur_probability"]
    blur = dict(enabled=use_blur)

    if not use_blur:
        for name, vals in pose.items():
            set_bone_rotation(arm.pose.bones[name], channels_to_euler(specs[name], vals))
        return blur

    shutter = rng.uniform(*cfg["shutter_range"])
    speed = rng.uniform(0.0, 1.0) ** 0.7               # overall amount of motion this sample
    max_v = cfg["blur_max_deg_per_frame"] * speed
    root_v = Vector([rng.gauss(0.0, 1.0) for _ in range(3)])
    if root_v.length > 1e-6:
        root_v = root_v.normalized() * cfg["blur_max_root_speed"] * body_size * rng.uniform(0.0, 1.0) * speed

    for name, vals in pose.items():
        pb, sp = arm.pose.bones[name], specs[name]
        vel = [0.0 if hi == lo else rng.gauss(0.0, max_v / 2.0) for (_, _, lo, hi) in sp["channels"]]
        keys = [(F - 1, clamp_vals(sp, [v - d for v, d in zip(vals, vel)])),
                (F + 1, clamp_vals(sp, [v + d for v, d in zip(vals, vel)])),
                (F, vals)]
        compat = set_bone_rotation(pb, channels_to_euler(sp, vals))
        path = rotation_path(pb)
        for f, kv in keys:
            set_bone_rotation(pb, channels_to_euler(sp, kv), compat)
            pb.keyframe_insert(data_path=path, frame=f, group=name)

    for f, sign in ((F - 1, -1), (F + 1, 1), (F, 0)):
        arm.location = base_loc + root_v * sign
        arm.keyframe_insert(data_path="location", frame=f)
    arm.animation_data.action["kp_temp"] = True

    blur.update(shutter_frames=shutter, joint_speed_deg_per_frame=max_v,
                root_velocity_per_frame=list(root_v))
    return blur


# ---------------------------------------------------------------------------
# Labels + rendering
# ---------------------------------------------------------------------------
def project(scene, cam, co, x_offset, w, h):
    ndc = world_to_camera_view(scene, cam, co)
    x = ndc.x * w + x_offset
    y = (1.0 - ndc.y) * h
    in_frame = 0.0 <= ndc.x <= 1.0 and 0.0 <= ndc.y <= 1.0 and ndc.z > 0.0
    return dict(x=round(x, 3), y=round(y, 3), depth=round(ndc.z, 5), in_frame=in_frame)


def compute_keypoints(scene, arm, kp_names, cam_front, cam_side, w, h):
    dg = bpy.context.evaluated_depsgraph_get()
    arm_eval = arm.evaluated_get(dg)
    mw = arm_eval.matrix_world
    bones = {}
    for name in kp_names:
        pbe = arm_eval.pose.bones[name]
        entry = {}
        for joint, co in (("head", mw @ pbe.head), ("tail", mw @ pbe.tail)):
            entry[joint] = dict(world=[round(c, 5) for c in co],
                                front=project(scene, cam_front, co, 0, w, h),
                                side=project(scene, cam_side, co, w, w, h))
        bones[name] = entry
    return bones


def render_view(scene, cam, path):
    scene.camera = cam
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def load_rgba(path, w, h):
    img = bpy.data.images.load(path, check_existing=False)
    try:
        if len(img.pixels) != w * h * 4:
            raise RuntimeError(f"Unexpected render size for {path}: {tuple(img.size)}")
        buf = np.empty(w * h * 4, dtype=np.float32)
        img.pixels.foreach_get(buf)
    finally:
        bpy.data.images.remove(img)
    return buf.reshape(h, w, 4)


def save_rgba(path, arr):
    h, w = arr.shape[:2]
    img = bpy.data.images.new("kp_composite", w, h, alpha=True, float_buffer=False)
    try:
        img.pixels.foreach_set(np.ascontiguousarray(arr, dtype=np.float32).ravel())
        img.filepath_raw = path
        img.file_format = 'PNG'
        img.save()
    finally:
        bpy.data.images.remove(img)


def write_json(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1)
    os.replace(tmp, path)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    cfg = parse_args(CONFIG)
    scene = bpy.context.scene
    view_layer = bpy.context.view_layer
    arm = find_armature(scene, cfg["armature_name"])
    meshes = character_meshes(scene, arm)
    out_dir = resolve_out_dir(cfg["out_dir"])
    img_dir, lbl_dir, tmp_dir = (os.path.join(out_dir, d) for d in ("images", "labels", "_tmp"))
    for d in (img_dir, lbl_dir, tmp_dir):
        os.makedirs(d, exist_ok=True)
    w, h = cfg["view_res"]
    F = cfg["frame"]
    log(f"Armature '{arm.name}', meshes {[m.name for m in meshes]}, output {out_dir}")

    # ---- state to restore afterwards
    prefs = bpy.context.preferences.edit
    saved = dict(interp=prefs.keyframe_new_interpolation_type, frame=scene.frame_current,
                 camera=scene.camera, location=arm.location.copy())
    ad = arm.animation_data_create()
    saved["action"] = ad.action
    saved["use_nla"] = ad.use_nla
    saved["rot"] = {pb.name: (pb.rotation_quaternion.copy(), pb.rotation_euler.copy(),
                              tuple(pb.rotation_axis_angle)) for pb in arm.pose.bones}
    muted_ik = []
    hidden_lights = []

    try:
        prefs.keyframe_new_interpolation_type = 'LINEAR'
        ad.action = None
        ad.use_nla = False
        if cfg["mute_ik"]:
            for pb in arm.pose.bones:
                for c in pb.constraints:
                    if c.type in {'IK', 'SPLINE_IK'} and not c.mute:
                        c.mute = True
                        muted_ik.append(c)

        # Rest pose for calibration / framing.
        for pb in arm.pose.bones:
            pb.rotation_quaternion = (1, 0, 0, 0)
            pb.rotation_euler = (0, 0, 0)
            pb.rotation_axis_angle = (0, 0, 1, 0)
        scene.frame_set(F)
        view_layer.update()

        axes = character_axes(arm, cfg)
        pose_names, kp_names = select_bones(arm, cfg)
        if not pose_names:
            raise RuntimeError("No bones selected for posing; set CONFIG['pose_bones']")
        setup_render(scene, cfg)
        cam_front, cam_side, body_center, body_size = setup_cameras(scene, arm, meshes, axes, cfg)
        specs = calibrate_joints(arm, pose_names, axes, body_center, cfg)
        print_calibration(specs)
        log(f"Posing {len(pose_names)} bones, exporting {len(kp_names)} keypoint bones (head + tail)")
        if cfg["calibrate_only"]:
            return

        if cfg["hide_existing_lights"]:
            for ob in scene.objects:
                if ob.type == 'LIGHT' and not ob.name.startswith("KP_") and not ob.hide_render:
                    ob.hide_render = True
                    hidden_lights.append(ob)
        key = get_or_create(scene, "KP_Key", 'LIGHT', 'SUN')
        fill = get_or_create(scene, "KP_Fill", 'LIGHT', 'SUN')
        world, bg = setup_world(scene)

        parents = {}
        for n in kp_names:
            p = arm.pose.bones[n].parent
            while p is not None and p.name not in kp_names:
                p = p.parent
            parents[n] = p.name if p else None
        write_json(os.path.join(out_dir, "skeleton.json"), dict(
            armature=arm.name,
            image_size=[2 * w, h],
            views={"front": dict(camera=cam_front.name, x_offset=0, width=w, height=h,
                                 matrix_world=[list(r) for r in cam_front.matrix_world]),
                   "side": dict(camera=cam_side.name, x_offset=w, width=w, height=h,
                                matrix_world=[list(r) for r in cam_side.matrix_world])},
            ortho_scale=cam_front.data.ortho_scale,
            pixel_origin="top-left, x right, y down",
            keypoint_bones=kp_names,
            parents=parents,
            posed_bones={n: dict(cls=s["cls"], channels=[dict(axis="XYZ"[a], sign=sg, min_deg=lo, max_deg=hi)
                                                          for a, sg, lo, hi in s["channels"]])
                         for n, s in specs.items()},
            config={k: v for k, v in cfg.items() if isinstance(v, (int, float, str, bool, list, tuple, type(None)))},
        ))

        base_loc = arm.location.copy()
        tmp_front = os.path.join(tmp_dir, "front.png")
        tmp_side = os.path.join(tmp_dir, "side.png")
        first, last = cfg["start"], cfg["start"] + cfg["count"]
        t0, done = time.time(), 0

        for i in range(first, last):
            stem = f"{i:06d}"
            img_path = os.path.join(img_dir, stem + ".png")
            lbl_path = os.path.join(lbl_dir, stem + ".json")
            if not cfg["overwrite"] and os.path.exists(img_path) and os.path.exists(lbl_path):
                continue

            rng = random.Random(cfg["seed"] * 1_000_003 + i)
            pose = sample_pose(rng, specs)
            blur = apply_sample(arm, specs, pose, rng, cfg, base_loc, body_size)
            set_motion_blur(scene, blur["enabled"], blur.get("shutter_frames", 0.5))
            lighting = randomize_lighting(rng, key, fill, world, bg, axes, cfg)

            scene.frame_set(F)
            view_layer.update()
            bones = compute_keypoints(scene, arm, kp_names, cam_front, cam_side, w, h)

            render_view(scene, cam_front, tmp_front)
            render_view(scene, cam_side, tmp_side)
            split = np.concatenate([load_rgba(tmp_front, w, h), load_rgba(tmp_side, w, h)], axis=1)
            save_rgba(img_path, split)

            write_json(lbl_path, dict(
                frame=i,
                image=f"images/{stem}.png",
                image_size=[2 * w, h],
                bones=bones,
                pose_deg={n: [round(v, 3) for v in vals] for n, vals in pose.items()},
                motion_blur=blur,
                lighting=lighting,
            ))

            done += 1
            el = time.time() - t0
            eta = el / done * (last - i - 1)
            log(f"{i + 1 - first}/{last - first}  {el / done:.2f}s/sample  ETA {eta / 60:.1f} min")

        log(f"Finished: {done} new samples in {(time.time() - t0) / 60:.1f} min -> {out_dir}")

    finally:
        clear_temp_action(arm)
        set_motion_blur(scene, False, 0.5)
        prefs.keyframe_new_interpolation_type = saved["interp"]
        ad.action = saved["action"]
        ad.use_nla = saved["use_nla"]
        arm.location = saved["location"]
        for pb in arm.pose.bones:
            q, e, aa = saved["rot"][pb.name]
            pb.rotation_quaternion, pb.rotation_euler, pb.rotation_axis_angle = q, e, aa
        for c in muted_ik:
            c.mute = False
        for ob in hidden_lights:
            ob.hide_render = False
        scene.camera = saved["camera"] or scene.camera
        scene.frame_set(saved["frame"])


if __name__ == "__main__":
    main()
