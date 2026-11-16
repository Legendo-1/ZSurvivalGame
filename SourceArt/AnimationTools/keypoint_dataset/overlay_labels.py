"""
Draws the labels of a keypoint dataset back onto its images, to check them by eye.
Red = bone head, green = bone tail. Writes DATASET/overlays/<stem>.png.

    blender -b -P overlay_labels.py -- D:/kp_dataset [max_images]
"""
import json
import os
import sys

import bpy
import numpy as np

args = sys.argv[sys.argv.index("--") + 1:]
ds = os.path.abspath(args[0])   # Blender won't load images from cwd-relative paths
limit = int(args[1]) if len(args) > 1 else 20
out_dir = os.path.join(ds, "overlays")
os.makedirs(out_dir, exist_ok=True)

for f in sorted(os.listdir(os.path.join(ds, "labels")))[:limit]:
    lbl = json.load(open(os.path.join(ds, "labels", f), encoding="utf-8"))
    img = bpy.data.images.load(os.path.join(ds, lbl["image"]), check_existing=False)
    w, h = img.size
    px = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    px = px.reshape(h, w, 4)
    for bone in lbl["bones"].values():
        for joint, col in (("head", (1, 0, 0)), ("tail", (0, 1, 0))):
            for view in ("front", "side"):
                p = bone[joint][view]
                x, y = int(p["x"]), int(h - 1 - p["y"])   # Blender pixel rows are bottom-up
                px[max(y - 2, 0):y + 3, max(x - 2, 0):x + 3, :3] = col
    out = bpy.data.images.new("overlay", w, h)
    out.pixels.foreach_set(px.ravel())
    out.filepath_raw = os.path.join(out_dir, f.replace(".json", ".png"))
    out.file_format = 'PNG'
    out.save()
    bpy.data.images.remove(out)
    print(f"{f}: blur={lbl['motion_blur'].get('enabled')}", flush=True)
