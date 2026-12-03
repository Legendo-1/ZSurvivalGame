"""Imports a packed CC0 set (tools/pack_cc0_set.py) into /Game/CityArt/Textures/CC0/ (added by house #27).

Run in the open editor through ue_house.py with CC0_DIR=<folder of the packed PNGs> CC0_NAME=<name>, e.g.
  "$PY" -I SourceArt/Houses/tools/ue_house.py SourceArt/Houses/tools/import_cc0_ue.py TannersTiledTenement \
        CC0_DIR=C:/Users/Lenovo/Downloads/CC0/RoofingTiles012A/packed CC0_NAME=rooftile
Each texture copies the settings of the slate set's texture of the same kind (compression, sRGB, LOD group,
address, max size), so the new set samples like the old ones in M_Cathedral_Stone.
"""
import os

import unreal

DIR, NAME = CC0_DIR, CC0_NAME  # noqa: F821 (set by ue_house.py)
DEST = "/Game/CityArt/Textures/CC0"
eal = unreal.EditorAssetLibrary
PROPS = ("compression_settings", "srgb", "lod_group", "address_x", "address_y", "max_texture_size", "mip_gen_settings",
         "flip_green_channel")


def log(msg):
    unreal.log(f"[CC0Import] {msg}")


tasks = []
for kind in ("Albedo", "Normal", "ORM"):
    t = unreal.AssetImportTask()
    t.filename = os.path.join(DIR, f"T_Gothic_{NAME}_CC0_{kind}.png")
    t.destination_path = DEST
    t.destination_name = f"T_Gothic_{NAME}_CC0_{kind}"
    t.automated = True
    t.replace_existing = True
    t.save = False
    tasks.append(t)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
for kind in ("Albedo", "Normal", "ORM"):
    path = f"{DEST}/T_Gothic_{NAME}_CC0_{kind}"
    tex = eal.load_asset(path)
    ref = eal.load_asset(f"{DEST}/T_Gothic_slate_CC0_{kind}")
    vals = {}
    for p in PROPS:
        try:
            vals[p] = ref.get_editor_property(p)
        except Exception:                       # a property this engine version does not have
            pass
    tex.set_editor_properties(vals)
    eal.save_asset(path, only_if_is_dirty=False)
    log(f"{path}: {tex.blueprint_get_size_x()}x{tex.blueprint_get_size_y()} {vals}")
log("DONE")
