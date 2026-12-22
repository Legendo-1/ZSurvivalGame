"""Stack compare images vertically: blender -b --python stack.py -- out.png a.png b.png ..."""
import sys
from pathlib import Path
import bpy
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import img
args = sys.argv[sys.argv.index("--") + 1:]
rows = []
for p in args[1:]:
    im = bpy.data.images.load(p)
    w, h = im.size
    rows.append(np.array(im.pixels[:], np.float32).reshape(h, w, 4)[::-1, :, :3])
W = max(r.shape[1] for r in rows)
rows = [np.pad(r, ((0, 4), (0, W - r.shape[1]), (0, 0)), constant_values=1) for r in rows]
img.write_png(args[0], np.concatenate(rows, 0))
