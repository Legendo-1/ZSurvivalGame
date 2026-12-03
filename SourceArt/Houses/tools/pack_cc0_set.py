"""Packs an ambientCG PNG set for the house materials (added by house #27, the roof-tile set).

Usage (headless Blender):
  blender -b --factory-startup --python pack_cc0_set.py -- <set folder> <asset id> <out folder> <name>
Reads <set folder>/<asset id>_2K-PNG_{Color,NormalDX,Roughness,AmbientOcclusion}.png and writes to <out folder>:
  T_Gothic_<name>_CC0_Albedo.png (the colour map as it is), T_Gothic_<name>_CC0_Normal.png (DirectX normal, as
  Unreal wants it) and T_Gothic_<name>_CC0_ORM.png (R = ambient occlusion, G = roughness, B = metallic 0).
Prints the albedo's mean LINEAR colour (sRGB decoded), the number make_house_materials_ue.TEX_MEAN needs.
"""
import os
import shutil
import sys

import bpy
import numpy as np

src, aid, out, name = sys.argv[sys.argv.index("--") + 1:][:4]
os.makedirs(out, exist_ok=True)


def load(suffix):
    im = bpy.data.images.load(os.path.join(src, f"{aid}_2K-PNG_{suffix}.png"))
    im.colorspace_settings.name = "Non-Color"           # raw values, no conversion
    w, h = im.size
    px = np.empty(w * h * 4, dtype=np.float32)
    im.pixels.foreach_get(px)
    return px.reshape(h, w, 4), w, h


col, w, h = load("Color")
srgb = col[..., :3]
lin = np.where(srgb <= 0.04045, srgb / 12.92, ((srgb + 0.055) / 1.055) ** 2.4)
print("CC0 mean linear albedo", [round(float(c), 4) for c in lin.reshape(-1, 3).mean(0)])
shutil.copyfile(os.path.join(src, f"{aid}_2K-PNG_Color.png"), os.path.join(out, f"T_Gothic_{name}_CC0_Albedo.png"))
shutil.copyfile(os.path.join(src, f"{aid}_2K-PNG_NormalDX.png"), os.path.join(out, f"T_Gothic_{name}_CC0_Normal.png"))
ao, _, _ = load("AmbientOcclusion")
ro, _, _ = load("Roughness")
orm = np.ones((h, w, 4), dtype=np.float32)
orm[..., 0], orm[..., 1], orm[..., 2] = ao[..., 0], ro[..., 0], 0.0
img = bpy.data.images.new("orm", w, h, alpha=False, float_buffer=False)
img.colorspace_settings.name = "Non-Color"
img.pixels.foreach_set(orm.ravel())
img.filepath_raw = os.path.join(out, f"T_Gothic_{name}_CC0_ORM.png")
img.file_format = "PNG"
img.save()
print("CC0 packed ->", out)
