"""Crop the Unreal captures to the paintings' frame and put them beside the paintings.

blender -b --factory-startup --python ue/compare_ue.py -- [width]
Reads Saved/HighlandConcept/ue/views/<id>_tall.png and shots.json, writes views/<id>.png and
compare/<id>.png (painting left, Unreal right) and sheet_ue.png / sheet_ue2.png.
"""
import json
import sys
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from img import write_png, resize  # noqa: E402

REPO = HERE.parents[3]
BAKE = REPO / "Saved/HighlandConcept/ue"
ART = REPO / "Docs/Biomes/Biome1_HighlandCitadel/ConceptArt/Walkthrough"
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
WIDTH = int(argv[0]) if argv else 560


def load(path):
    im = bpy.data.images.load(str(path))
    w, h = im.size
    a = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1, :, :3]
    bpy.data.images.remove(im)
    return a


paintings = {p.name.split("_")[0]: p for p in ART.glob("*.jpg")}
shots = json.loads((BAKE / "shots.json").read_text())
(BAKE / "compare").mkdir(exist_ok=True)
rows = []
for k, s in shots.items():
    tall = load(BAKE / "views" / f"{k}_tall.png")
    view = tall[s["crop_top"]:s["crop_top"] + 768]
    write_png(str(BAKE / "views" / f"{k}.png"), view)
    paint = load(paintings[k])
    h = int(round(WIDTH * 768 / 1376))
    pair = np.concatenate([resize(paint, WIDTH, h), resize(view, WIDTH, h)], axis=1)
    write_png(str(BAKE / "compare" / f"{k}.png"), pair)
    rows.append(pair)
gap = np.ones((6, rows[0].shape[1], 3), np.float32)
for name, part in (("sheet_ue.png", rows[:4]), ("sheet_ue2.png", rows[4:])):
    if part:
        out = []
        for r in part:
            out += [r, gap]
        write_png(str(BAKE / name), np.concatenate(out[:-1], axis=0))
print("compare done", list(shots))
