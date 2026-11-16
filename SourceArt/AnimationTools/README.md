# Animation creation tools

A set of Blender tools that together will create character animations for ZSurvivalGame.
Each tool gets its own subfolder here. This file is the hand-over notes: read it first
in a new session before running or building any of these tools.

**Last updated:** 2026-11-16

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
"$B" -b character.blend -P "$T/keypoint_dataset.py" -- --calibrate-only

# 2. A small test run, then check the overlays visually (Read the PNGs)
"$B" -b character.blend -P "$T/keypoint_dataset.py" -- --out SourceArt/AnimationTools/output/test --count 20
"$B" -b -P "$T/overlay_labels.py" -- SourceArt/AnimationTools/output/test 20

# 3. The full run (long, so run it in the background)
"$B" -b character.blend -P "$T/keypoint_dataset.py" -- --out SourceArt/AnimationTools/output/<name> --count 3000

# Test rig, if there is no real character yet
"$B" -b --factory-startup -P "$T/make_test_char.py" -- "$PWD/$T/test_char.blend"
```

Flags: `--out`, `--count` (3000), `--start`, `--seed`, `--engine EEVEE|CYCLES`, `--res WxH` (one view; image is 2W×H,
default 512x512), `--armature NAME`, `--overwrite`, `--calibrate-only`. Everything else is in the `CONFIG` dict at
the top of the script.

Re-running the same command resumes: samples whose PNG and JSON both exist are skipped. Every sample is
reproducible from `seed` + its index.

### Output

```
OUT/images/000000.png    (2W x H) split screen
OUT/labels/000000.json   one per image
OUT/skeleton.json        bone list, parents, joint limits, camera matrices, config used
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

### Joint limits: how they work

- Each bone is classed by name. Common prefixes are removed first: `mixamorig:`, `DEF-`, `ORG-`, `MCH-`, `CC_Base_`, `bip`.
  The class table is `JOINT_CLASSES` in the script.
- Each class sets three ranges in degrees: **flex** (main bend), **abd** (side bend) and **twist** (around the bone).
  Flex is given as a direction (front / back / up / down / out / in), meaning "positive values move the bone's tail
  that way".
- `calibrate_joints()` finds which local axis and sign does that, from the rest-pose matrix. This makes it work
  whatever the bone roll or rig convention: knees always bend back, elbows always forward.
- Values are drawn from a triangular distribution that peaks at the neutral pose, so extreme poses are rare.
- Rotation locks set on the rig are respected. IK and Spline IK constraints are muted during the run and restored afterwards.
- Bones classed `fixed` are never posed: `*_End`, twist bones, face bones, IK/pole/target bones, `root`.
- Changes per character go in `CONFIG`: `limit_overrides` (raw local XYZ ranges per bone), `range_scale`,
  `finger_curl_dir` ("down" for a palms-down T-pose, "in" for an A-pose with palms facing in), `pose_bones` and `keypoint_bones`.

### Checklist for a new character

1. **Facing:** the script assumes the character faces −Y in the armature's object space. If not, set `front_axis_local`.
2. Run `--calibrate-only`. Check that thighs and shins, upper arms and forearms got sensible ranges, and that
   no important bone is classed `generic` or `fixed` by mistake.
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
