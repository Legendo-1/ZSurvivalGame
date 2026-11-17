# Animation creation tools

A set of Blender tools that together will create character animations for ZSurvivalGame.
Each tool gets its own subfolder here. This file is the hand-over notes: read it first
in a new session before running or building any of these tools.

**Last updated:** 2026-11-17

## Tools

| # | Tool | Folder | Status |
|---|------|--------|--------|
| 1 | Keypoint dataset generator: random poses → split-screen renders + 2D bone labels | `keypoint_dataset/` | Done, tested on a test rig. Not yet run on a real character |
| 2+ | Not decided yet. The user will describe the next tools after tool 1 has been run on a real character | | |

Add a row here for every new tool.

## Environment

- Blender: `C:\Program Files\Blender Foundation\Blender 5.2\blender.exe` (5.2.3 LTS). Run it yourself, headless,
  with the Bash tool. Don't ask the user to run it.
- The tools are plain Blender Python scripts, run as `blender -b <file.blend> -P <script> -- <args>`.
  They use only `bpy`, `mathutils` and `numpy`, which come with Blender. Nothing to install.
- In Bash, quote the Blender path: `B="/c/Program Files/Blender Foundation/Blender 5.2/blender.exe"; "$B" -b ...`
- Write datasets to `SourceArt/AnimationTools/output/<name>/`. It is ignored by git. Never commit datasets.
- Character sources already in the repo: `SourceArt/Mixamo/` (Pistol, Rifle).

---

## Tool 1: Keypoint dataset generator (`keypoint_dataset/`)

Makes synthetic training data for a 2D keypoint detection model from a rigged character.

| File | What it does |
|------|--------------|
| `keypoint_dataset.py` | The generator |
| `profiles/*.json` | Rig profiles: bone keyword classes, joint limits, facing, finger curl. One per creature type (see below) |
| `make_test_char.py` | Builds a small Mixamo-named T-pose test rig (one box per bone). Use it to check the tool without a real asset |
| `overlay_labels.py` | Draws the labels onto the images (red = head, green = tail) so they can be checked by eye |

### What one sample is

1. Random rotations on the posed bones, kept inside the joint limits (see below).
2. Random lighting: a key sun and a fill sun get random strength, direction, softness and a slight colour tint.
   The world background gets a random colour and strength.
3. Motion blur on about 75 % of samples, using Blender's built-in render motion blur. The pose is keyed at
   frame−1, frame and frame+1 (linear) with a random joint speed and body drift, and the shutter is centred on the
   frame. Labels are the exact pose at the centre of the shutter.
4. Renders `Camera_Front`, then `Camera_Side`. Both are orthographic with the same ortho scale, and the side
   camera is at exactly 90°. The two renders are joined side by side with numpy (Blender can only render
   one camera per image): left = front, right = side.
5. Projects every keypoint bone's head and tail into both views and writes the label JSON.

### Commands

```bash
B="/c/Program Files/Blender Foundation/Blender 5.2/blender.exe"
T="SourceArt/AnimationTools/keypoint_dataset"

# 1. ALWAYS FIRST on a new character: print the per-bone joint limits, no rendering
"$B" -b character.blend -P "$T/keypoint_dataset.py" -- --profile humanoid --calibrate-only

# 2. A small test run, then check the overlays visually (Read the PNGs)
"$B" -b character.blend -P "$T/keypoint_dataset.py" -- --profile humanoid --out SourceArt/AnimationTools/output/test --count 20
"$B" -b -P "$T/overlay_labels.py" -- SourceArt/AnimationTools/output/test 20

# 3. The full run (long, so run it in the background)
"$B" -b character.blend -P "$T/keypoint_dataset.py" -- --profile humanoid --out SourceArt/AnimationTools/output/<name> --count 3000

# Other creature types: a profile name from profiles/, or a path to any .json profile
"$B" -b dragon.blend -P "$T/keypoint_dataset.py" -- --profile dragon --calibrate-only
"$B" -b wolf.blend   -P "$T/keypoint_dataset.py" -- --profile path/to/wolf_boss.json --calibrate-only

# Test rig, if there is no real character yet
"$B" -b --factory-startup -P "$T/make_test_char.py" -- "$PWD/$T/test_char.blend"
```

Flags: `--profile NAME|PATH` (default `humanoid`), `--out`, `--count` (3000), `--start`, `--seed`,
`--engine EEVEE|CYCLES`, `--res WxH` (one view; image is 2W×H, default 512x512), `--armature NAME`, `--overwrite`,
`--calibrate-only`. Everything about the rig is in the profile. Render and run settings (lighting, motion blur,
samples, camera margin) are in the `CONFIG` dict at the top of the script.

Re-running the same command resumes: samples whose PNG and JSON both exist are skipped. Every sample is
reproducible from `seed` + its index.

### Output

```
OUT/images/000000.png    (2W x H) split screen
OUT/labels/000000.json   one per image
OUT/skeleton.json        bone list, parents, joint limits, camera matrices, config used, full profile used
OUT/_tmp/                the two single-view renders of the last sample (can be deleted)
```

Label JSON (pixel origin = top-left of the FULL image, x right, y down; side-view x already includes the +W offset):

```json
{
 "frame": 12,
 "image": "images/000012.png",
 "image_size": [1024, 512],
 "bones": {
  "mixamorig:LeftForeArm": {
   "head": {"world": [x, y, z],
            "front": {"x": 612.4, "y": 201.9, "depth": 3.1, "in_frame": true},
            "side":  {"x": 790.0, "y": 202.3, "depth": 2.8, "in_frame": true}},
   "tail": {...}
  }
 },
 "pose_deg":   {"bone": [flex, abd, twist]},
 "motion_blur": {"enabled": true, "shutter_frames": 0.7, "joint_speed_deg_per_frame": 11.2, "root_velocity_per_frame": [...]},
 "lighting":   {"key": {...}, "fill": {...}, "world": {...}}
}
```

### Rig profiles (`keypoint_dataset/profiles/`)

| Profile | For | Status |
|---------|-----|--------|
| `humanoid.json` | Bipeds with arms, legs, fingers (Mixamo, Rigify, CC, Biped names) | Exact port of the old built-in table: same classes and ranges for 873 test bone names, same calibration on the test rig |
| `quadruped.json` | Four legs, horizontal spine, tail, ears | Template, never run on a real rig |
| `dragon.json` | Quadruped + wings (upper / lower / finger), long neck and tail | Template, never run on a real rig |

For a new creature type, copy the closest profile and edit it. For one character that needs special settings
(`pose_bones`, `limit_overrides`), make a copy for that character, e.g. `profiles/wolf_boss.json`.

```json
{
  "name": "humanoid",
  "front_axis_local": [0, -1, 0],
  "up_axis_local": [0, 0, 1],
  "finger_curl_dir": "down",
  "name_prefixes": ["mixamorig\\d*[:_]", "def[-_.]"],
  "joint_classes": [
    {"name": "fixed", "fixed": true, "keywords": ["twist", "pole"], "regex": ["_?end$"]},
    {"name": "shin", "keywords": ["shin", "calf", "knee", "leg"],
     "flex": [0, 115, "back"], "abd": [-2, 2], "twist": [-5, 5]}
  ],
  "generic_class": {"flex": [-10, 10], "abd": [-10, 10], "twist": [-8, 8]}
}
```

| Key | Required | Meaning |
|-----|----------|---------|
| `front_axis_local` | yes | Direction the character faces, in the armature object's local space |
| `up_axis_local` | no (+Z) | Up direction, same space |
| `finger_curl_dir` | if a class uses `finger_curl` | `down` for a palms-down T-pose, `in` for an A-pose with palms facing in |
| `name_prefixes` | no | Regexes removed from the start of the lower-cased bone name before matching |
| `joint_classes` | yes | Ordered list. **First match wins**, so specific classes (`forearm`, `wing_finger`) go before general ones (`arm`, `finger`) |
| `generic_class` | no | Ranges for bones that match no class |
| `pose_bones`, `keypoint_bones` | no | Bone name lists. `null` = automatic |
| `limit_overrides` | no | Raw local XYZ ranges per bone: `{"Bone": {"x": [0, 130], "y": [-40, 40]}}` |
| `range_scale`, `mute_ik` | no | Scale every range (default 1.0); mute IK during the run (default true) |

- A class matches when any `keywords` entry (plain substring) or `regex` entry (Python regex) is found in the
  normalised name. Use a regex for short words that hide inside longer ones: `ear` is inside "r**ear**" and
  "for**ear**m", so the templates use `(^|[^a-z]|left|right)ears?([^a-z]|$)`.
- `"fixed": true` classes are never posed and need no ranges.
- Top-level keys starting with `_` are ignored (use `_notes` for comments). Any other unknown key, a bad direction,
  min > max or a bad regex stops the script with a message naming the file and the class.

### Joint limits: how they work

- Each bone is classed by name with the profile's `joint_classes` (see above).
- Each class sets three ranges in degrees: **flex** (main bend), **abd** (side bend) and **twist** (around the bone).
  Flex is given as a direction (front / back / up / down / out / in / finger_curl), meaning "positive values move
  the bone's tail that way". Abd can have a direction too; without one the range is symmetric.
- A direction only works if the bone can actually move its tail that way. A bone that points forward (a quadruped's
  spine, a dragon's neck) can't move its tail "front", so those profiles use up / down for them.
- `calibrate_joints()` finds which local axis and sign does that, from the rest-pose matrix. This makes it work
  whatever the bone roll or rig convention: knees always bend back, elbows always forward.
- Values are drawn from a triangular distribution that peaks at the neutral pose, so extreme poses are rare.
- Rotation locks set on the rig are respected. IK and Spline IK constraints are muted during the run and restored afterwards.
- Bones classed `fixed` are never posed: `*_End`, twist bones, face bones, IK/pole/target bones, `root`.
- Changes per character go in the profile: `limit_overrides`, `range_scale`, `finger_curl_dir`, `pose_bones`
  and `keypoint_bones`.
- Chains (neck, spine, tail) add up: the ranges are per bone, so a 10-bone tail with ±15° per bone can curl a lot.

### Checklist for a new character

1. **Profile:** pick the profile for the creature type with `--profile`. All profiles assume the character faces −Y
   in the armature's object space. If not, change `front_axis_local` in (a copy of) the profile.
2. Run `--calibrate-only`. The first log line shows which profile was loaded. Check that thighs and shins, upper
   arms and forearms (and wings, tails) got sensible ranges, and that no important bone is classed `generic` or
   `fixed` by mistake. If one is, add its keyword to the right class in the profile.
3. **Which bones get posed:** by default, deform bones that have no constraints driving them. On a Rigify or other
   control rig, the deform bones are driven by constraints, so random rotations on them get overridden. List the
   FK control bones in `pose_bones` instead.
4. Run 20 samples and look at the overlays. Look for broken meshes (A-pose upper arms going into the torso,
   hyperextended fingers) and tighten the ranges if needed.
5. Then start the full run in the background.

### Verified (2026-11-16, Blender 5.2.3, test rig from `make_test_char.py`)

- Calibration is correct on the test rig: knees flex back, elbows forward, and the thigh's sideways range is
  mirrored left/right.
- In the overlays, the labels sit exactly on the joints in both views, for sharp and for motion-blurred samples,
  with both EEVEE and Cycles.
- Speed: about 1 s per sample with EEVEE at 384×384 per view, about 1.7 s with Cycles (64 samples) at 256×256.
  A real character will be slower.

### Known limits

- No occlusion flags: a joint hidden behind another body part still gets `in_frame: true`. Only the frame bounds are checked.
- The joint limits are heuristics. They make broken meshes unlikely but can't rule them out. Always look at a test batch.
- The cameras are fixed (no camera jitter). The frame size comes from the rest-pose bounding box × `ortho_margin` (1.35).
- The script creates or updates `Camera_Front`, `Camera_Side`, `KP_Key` and `KP_Fill`, and changes the render settings.
  It restores the pose, the animation, IK muting and the visibility of the existing lights. It never saves the .blend.

### Technical details checked during the build (Blender 5.x)

- The EEVEE engine is called `BLENDER_EEVEE_NEXT` in 4.2–4.5 and `BLENDER_EEVEE` in other versions. The script tries both.
- Motion blur settings are on `scene.render.*` for Cycles and EEVEE 4.2+, and on `scene.eevee.*` for older EEVEE.
  The script sets whichever exist.
- For the split-screen image, PNGs are loaded with `bpy.data.images.load`, read with `pixels.foreach_get`, joined,
  and written with a new byte image's `save()`. Don't use `save_render()`: it applies the view transform a second time.
- The temporary pose keys go in an action marked `kp_temp`. It is deleted every sample so actions don't pile up.
  New keys are set to LINEAR through the user preferences, which are restored afterwards.
