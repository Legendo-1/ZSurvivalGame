"""Comparison sheet: one row per entry, images side by side (each scaled to TILE px wide, 16:9).
Blender:  blender -b --factory-startup --python sheet.py -- OUT.jpg TILE "img1|img2|img3" "img1|img2|img3" ...
A missing image leaves its tile dark grey."""
import sys
from pathlib import Path
import numpy as np
import bpy

args = sys.argv[sys.argv.index('--') + 1:]
out, tile = Path(args[0]).resolve(), int(args[1])
rows = [r.split('|') for r in args[2:]]
th = tile * 9 // 16
cols = max(len(r) for r in rows)
gap = 4
sheet = np.full(((th + gap) * len(rows), (tile + gap) * cols, 4), .12, np.float32)
sheet[:, :, 3] = 1


def load(path):
    img = bpy.data.images.load(str(Path(path).resolve()))
    img.colorspace_settings.name = 'Non-Color'
    img.scale(tile, th)
    a = np.empty(tile * th * 4, np.float32)
    img.pixels.foreach_get(a)
    bpy.data.images.remove(img)
    return a.reshape(th, tile, 4)


for i, row in enumerate(rows):
    y = (len(rows) - 1 - i) * (th + gap)   # Blender rows run bottom up
    for j, p in enumerate(row):
        if p and Path(p).exists():
            sheet[y:y + th, j * (tile + gap):j * (tile + gap) + tile] = load(p)
im = bpy.data.images.new('sheet', sheet.shape[1], sheet.shape[0])
im.colorspace_settings.name = 'Non-Color'
im.pixels.foreach_set(sheet.ravel())
im.filepath_raw = str(out)
im.file_format = 'JPEG'
im.save()
print('SHEET', out, sheet.shape)
