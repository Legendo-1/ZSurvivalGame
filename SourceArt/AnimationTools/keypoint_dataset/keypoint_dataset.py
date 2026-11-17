"""
Synthetic 2D keypoint dataset generator for a rigged character.

Blender 3.6 - 5.x.  Run it headless (recommended, the UI freezes while it works):

    blender -b character.blend -P keypoint_dataset.py -- --out D:/kp_dataset --count 3000

Useful flags (all optional, defaults come from CONFIG below):
    --profile NAME|PATH  rig profile JSON (bone keyword classes, joint limits, facing,
                         finger_curl_dir). A bare name is looked up in profiles/ next to
                         this script: --profile humanoid, --profile dragon. Default humanoid.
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

    # Rig profile (JSON). A bare name is looked up in profiles/ next to this script.
    # The profile holds everything that depends on the creature type: bone keyword
    # classes + joint limits, facing (front/up axis), finger_curl_dir, and optionally
    # pose_bones / keypoint_bones / limit_overrides / range_scale / mute_ik.
    # See load_profile() and profiles/humanoid.json.
    profile="humanoid",

    side_camera_on="LEFT",          # Camera_Side sits on the character's LEFT
                                    # (= Blender "Right Ortho" view for a -Y-facing character)
    ortho_margin=1.35,              # frame = largest rest-pose extent * margin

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
# Rig profiles (joint limit heuristics)
# ---------------------------------------------------------------------------
# A profile is a JSON file, e.g. profiles/humanoid.json:
#
# {
#   "name": "humanoid",
#   "front_axis_local": [0, -1, 0],      required: facing in the ARMATURE OBJECT's local space
#   "up_axis_local":    [0, 0, 1],       optional (default +Z)
#   "finger_curl_dir":  "down",          needed if a class uses the "finger_curl" direction
#   "name_prefixes":    ["mixamorig\\d*[:_]", "def[-_.]"],   regexes stripped from the start
#                                        of the lower-cased bone name before matching
#   "joint_classes": [                   matched IN ORDER, first match wins
#     {"name": "fixed", "fixed": true, "keywords": ["twist"], "regex": ["_?end$"]},
#     {"name": "shin", "keywords": ["shin", "calf", "knee", "leg"],
#      "flex": [0, 115, "back"], "abd": [-2, 2], "twist": [-5, 5]}
#   ],
#   "generic_class": {"flex": [-10, 10], "abd": [-10, 10], "twist": [-8, 8]},
#   optional per-character keys: pose_bones, keypoint_bones, limit_overrides, range_scale, mute_ik
# }
#
# keywords are plain substrings, regex entries are Python regexes; both are matched
# against the normalised (lower-cased, prefix-stripped) name. A class matches if any
# keyword or regex hits. "fixed": true classes are never posed.
#
# Every posed bone gets three anatomical channels (degrees):
#   flex  [min, max, dir]: main bend. Positive values move the bone's TAIL toward
#                          "dir" in character space; the script works out which
#                          local axis and sign does that, so it is roll-independent.
#   abd   [min, max, dir]: side bend on the other perpendicular axis
#                          (no dir = symmetric range, sign does not matter).
#   twist [min, max]:      rotation around the bone's own Y axis.
# dir is one of: front, back, up, down, out (away from the body midline), in,
# or finger_curl (= the profile's finger_curl_dir).
# Keys starting with "_" are ignored anywhere at the top level (use them for comments).
BASE_DIRS = ("front", "back", "up", "down", "out", "in")
FINGER = "finger_curl"
PROFILE_RIG_KEYS = dict(            # profile key -> default (these end up in cfg)
    front_axis_local=None,          # required
    up_axis_local=(0.0, 0.0, 1.0),
    finger_curl_dir=None,
    pose_bones=None,                # bones that get random rotations (None = automatic, see select_bones())
    keypoint_bones=None,            # bones whose head/tail go into the labels (None = all deform bones)
    # Raw local-Euler overrides in degrees, bypassing the name heuristics:
    #   {"mixamorig:LeftForeArm": {"x": [0, 130], "y": [-40, 40], "z": [0, 0]}}
    limit_overrides={},
    range_scale=1.0,                # shrink (<1) or widen (>1) every joint range
    mute_ik=True,                   # IK would override the random FK rotations
)
PROFILE_KEYS = {"name", "description", "name_prefixes", "joint_classes", "generic_class", *PROFILE_RIG_KEYS}
DEFAULT_GENERIC = dict(flex=[-10, 10], abd=[-10, 10], twist=[-8, 8])


class ProfileError(RuntimeError):
    pass


class JointClass:
    __slots__ = ("name", "pattern", "flex", "abd", "twist", "fixed")

    def __init__(self, name, pattern, flex, abd, twist, fixed):
        self.name, self.pattern, self.flex, self.abd, self.twist, self.fixed = name, pattern, flex, abd, twist, fixed


class Profile:
    def __init__(self, path, data, classes, generic, prefix_re):
        self.path, self.data, self.classes, self.generic, self.prefix_re = path, data, classes, generic, prefix_re
        self.name = data.get("name") or os.path.splitext(os.path.basename(path))[0]

    def normalize(self, bone_name):
        n = bone_name.lower()
        return self.prefix_re.sub("", n) if self.prefix_re else n

    def classify(self, bone_name):
        n = self.normalize(bone_name)
        for cls in self.classes:
            if cls.pattern.search(n):
                return cls
        return self.generic


def script_dir():
    try:
        return os.path.dirname(os.path.abspath(__file__))
    except NameError:
        for i, a in enumerate(sys.argv[:-1]):
            if a in ("-P", "--python"):
                return os.path.dirname(os.path.abspath(sys.argv[i + 1]))
        return os.getcwd()


def resolve_profile_path(spec):
    """A path to a .json file, or a bare name looked up in profiles/ next to the script."""
    cands = [spec]
    if not spec.lower().endswith(".json"):
        cands.append(spec + ".json")
    if not os.path.isabs(spec):
        cands += [os.path.join(script_dir(), "profiles", c) for c in list(cands)]
    for c in cands:
        if os.path.isfile(c):
            return os.path.abspath(c)
    avail = sorted(f[:-5] for f in os.listdir(os.path.join(script_dir(), "profiles"))
                   if f.endswith(".json")) if os.path.isdir(os.path.join(script_dir(), "profiles")) else []
    raise ProfileError(f"Profile '{spec}' not found (looked for {cands}). Available in profiles/: {avail}")


def _parse_channel(where, val, with_dir):
    if not isinstance(val, (list, tuple)) or len(val) not in ((2, 3) if with_dir else (2,)):
        n = "[min, max] or [min, max, dir]" if with_dir else "[min, max]"
        raise ProfileError(f"{where}: expected {n}, got {val!r}")
    lo, hi = val[0], val[1]
    if not all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in (lo, hi)):
        raise ProfileError(f"{where}: min/max must be numbers, got {val!r}")
    if lo > hi:
        raise ProfileError(f"{where}: min {lo} > max {hi}")
    if not with_dir:
        return (float(lo), float(hi))
    d = val[2] if len(val) == 3 else None
    if d is not None and d not in BASE_DIRS + (FINGER,):
        raise ProfileError(f"{where}: direction {d!r} must be one of {list(BASE_DIRS) + [FINGER]} or null")
    return (float(lo), float(hi), d)


def _vec3(where, val):
    if (not isinstance(val, (list, tuple)) or len(val) != 3
            or not all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in val)):
        raise ProfileError(f"{where}: expected [x, y, z], got {val!r}")
    if math.sqrt(sum(v * v for v in val)) < 1e-6:
        raise ProfileError(f"{where}: must not be a zero vector")
    return tuple(float(v) for v in val)


def load_profile(spec):
    """Load + validate a rig profile. Returns (Profile, rig_cfg) where rig_cfg holds the
    PROFILE_RIG_KEYS values (defaults filled in) to merge into the run config."""
    path = resolve_profile_path(spec)
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        raise ProfileError(f"{path}: invalid JSON: {e}") from None
    if not isinstance(data, dict):
        raise ProfileError(f"{path}: top level must be an object")
    unknown = sorted(k for k in data if k not in PROFILE_KEYS and not k.startswith("_"))
    if unknown:
        raise ProfileError(f"{path}: unknown keys {unknown}. Allowed: {sorted(PROFILE_KEYS)}")

    try:
        prefixes = data.get("name_prefixes", [])
        prefix_re = re.compile("^(" + "|".join(prefixes) + ")") if prefixes else None
    except re.error as e:
        raise ProfileError(f"{path}: bad regex in name_prefixes: {e}") from None

    raw_classes = data.get("joint_classes")
    if not isinstance(raw_classes, list) or not raw_classes:
        raise ProfileError(f"{path}: 'joint_classes' must be a non-empty list")
    classes, seen, uses_finger = [], set(), False
    for i, c in enumerate(raw_classes):
        where = f"{path}: joint_classes[{i}]"
        if not isinstance(c, dict) or not c.get("name"):
            raise ProfileError(f"{where}: each class needs a 'name'")
        name = c["name"]
        where = f"{path}: class '{name}'"
        bad = sorted(set(c) - {"name", "keywords", "regex", "flex", "abd", "twist", "fixed"})
        if bad:
            raise ProfileError(f"{where}: unknown keys {bad}")
        if name in seen:
            raise ProfileError(f"{where}: duplicate class name")
        seen.add(name)
        kws, rxs = c.get("keywords", []), c.get("regex", [])
        if isinstance(kws, str): kws = [kws]
        if isinstance(rxs, str): rxs = [rxs]
        if not kws and not rxs:
            raise ProfileError(f"{where}: needs 'keywords' and/or 'regex'")
        alts = [re.escape(k.lower()) for k in kws] + list(rxs)
        try:
            pattern = re.compile("|".join(f"(?:{a})" for a in alts))
        except re.error as e:
            raise ProfileError(f"{where}: bad regex: {e}") from None
        fixed = bool(c.get("fixed", False))
        if fixed:
            flex, abd, twist = (0.0, 0.0, None), (0.0, 0.0, None), (0.0, 0.0)
        else:
            missing = [k for k in ("flex", "abd", "twist") if k not in c]
            if missing:
                raise ProfileError(f"{where}: missing {missing} (or set \"fixed\": true)")
            flex = _parse_channel(f"{where} flex", c["flex"], True)
            abd = _parse_channel(f"{where} abd", c["abd"], True)
            twist = _parse_channel(f"{where} twist", c["twist"], False)
            uses_finger |= FINGER in (flex[2], abd[2])
        classes.append(JointClass(name, pattern, flex, abd, twist, fixed))

    g = data.get("generic_class", DEFAULT_GENERIC)
    if not isinstance(g, dict):
        raise ProfileError(f"{path}: generic_class must be an object")
    generic = JointClass("generic", None,
                         _parse_channel(f"{path}: generic_class flex", g.get("flex", DEFAULT_GENERIC["flex"]), True),
                         _parse_channel(f"{path}: generic_class abd", g.get("abd", DEFAULT_GENERIC["abd"]), True),
                         _parse_channel(f"{path}: generic_class twist", g.get("twist", DEFAULT_GENERIC["twist"]), False),
                         False)
    uses_finger |= FINGER in (generic.flex[2], generic.abd[2])

    rig = {k: data.get(k, v) for k, v in PROFILE_RIG_KEYS.items()}
    if rig["front_axis_local"] is None:
        raise ProfileError(f"{path}: 'front_axis_local' is required, e.g. [0, -1, 0] for a -Y-facing character")
    rig["front_axis_local"] = _vec3(f"{path}: front_axis_local", rig["front_axis_local"])
    rig["up_axis_local"] = _vec3(f"{path}: up_axis_local", rig["up_axis_local"])
    f, u = Vector(rig["front_axis_local"]).normalized(), Vector(rig["up_axis_local"]).normalized()
    if abs(f.dot(u)) > 0.99:
        raise ProfileError(f"{path}: front_axis_local and up_axis_local are (almost) parallel")
    if rig["finger_curl_dir"] is not None and rig["finger_curl_dir"] not in BASE_DIRS:
        raise ProfileError(f"{path}: finger_curl_dir must be one of {list(BASE_DIRS)}")
    if uses_finger and rig["finger_curl_dir"] is None:
        raise ProfileError(f"{path}: a class uses \"{FINGER}\" but 'finger_curl_dir' is not set")
    for k in ("pose_bones", "keypoint_bones"):
        if rig[k] is not None and not (isinstance(rig[k], list) and all(isinstance(b, str) for b in rig[k])):
            raise ProfileError(f"{path}: {k} must be null or a list of bone names")
    if not isinstance(rig["limit_overrides"], dict):
        raise ProfileError(f"{path}: limit_overrides must be an object")
    overrides = {}
    for bone, ov in rig["limit_overrides"].items():
        if not isinstance(ov, dict) or set(ov) - {"x", "y", "z"}:
            raise ProfileError(f"{path}: limit_overrides['{bone}'] must be an object with x/y/z keys")
        overrides[bone] = {k: _parse_channel(f"{path}: limit_overrides['{bone}'].{k}", v, False)
                           for k, v in ov.items()}
    rig["limit_overrides"] = overrides
    if not isinstance(rig["range_scale"], (int, float)) or rig["range_scale"] <= 0:
        raise ProfileError(f"{path}: range_scale must be a positive number")
    return Profile(path, data, classes, generic, prefix_re), rig


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def log(msg):
    print(f"[keypoints] {msg}", flush=True)


def parse_args(cfg):
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser(prog="keypoint_dataset.py")
    p.add_argument("--profile", help="rig profile: path to a .json file, or a name in profiles/ (default humanoid)")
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
    if a.profile: cfg["profile"] = a.profile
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


def select_bones(arm, cfg, prof):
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
        pose = [n for n in pose if not prof.classify(n).fixed or n in cfg["limit_overrides"]]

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


def calibrate_joints(arm, pose_names, axes, body_center, cfg, prof):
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

        jc = prof.classify(name)
        cls_name, flex, abd, twist = jc.name, jc.flex, jc.abd, jc.twist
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
    prof, rig = load_profile(cfg["profile"])
    cfg.update(rig)
    log(f"Profile '{prof.name}' ({prof.path}): {len(prof.classes)} joint classes, "
        f"front {cfg['front_axis_local']}, up {cfg['up_axis_local']}, finger_curl_dir {cfg['finger_curl_dir']}")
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
        pose_names, kp_names = select_bones(arm, cfg, prof)
        if not pose_names:
            raise RuntimeError("No bones selected for posing; set 'pose_bones' in the profile")
        setup_render(scene, cfg)
        cam_front, cam_side, body_center, body_size = setup_cameras(scene, arm, meshes, axes, cfg)
        specs = calibrate_joints(arm, pose_names, axes, body_center, cfg, prof)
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
            profile=dict(name=prof.name, path=prof.path, data=prof.data),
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
