"""Realism Step 2: download the Poly Haven (CC0) ground sets of Specs/STEP2_LANDSCAPE_MATERIAL.md at 2K.
python -I fetch_ground.py <dest> [<set> ...]   (Blender's Python; dest gets one subfolder per set)
Without set names it fetches the eight sets the landscape uses. The other candidates were tried or
set aside on 21 December 2026 and are no longer kept in the repo: name one to get it back.
Per set: <id>_diff_2k.jpg (sRGB colour), <id>_nor_dx_2k.jpg (DirectX normal, Unreal's convention),
<id>_arm_2k.jpg (R ambient occlusion, G roughness, B metal), <id>_disp_2k.png (height)."""
import json, sys, time, urllib.request
from pathlib import Path

SETS = ['rock_face_03',            # Rock     (others: dark_rock, cliff_side, lichen_rock)
        'gravel_stones',           # Scree    (rocks_ground_05, rocky_trail)
        'sparse_grass',            # Turf     (withered_grass)
        'forest_ground_04',        # Forest   (forest_floor)
        'brown_mud_02',            # Mud      (muddy_tracks, mud_forest)
        'snow_02',                 # Snow     (snow_03)
        'river_small_rocks',       # Shingle  (dry_river_pebbles)
        'cobblestone_floor_001']   # Cobble
MAPS = [('Diffuse', 'jpg', 'diff'), ('nor_dx', 'jpg', 'nor_dx'), ('arm', 'jpg', 'arm'), ('Displacement', 'png', 'disp')]
UA = {'User-Agent': 'texture-fetch/1.0'}


def get(url):
    for attempt in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
                return r.read()
        except Exception as e:
            if attempt == 3: raise
            time.sleep(3 * (attempt + 1))


dest = Path(sys.argv[1])
wanted = sys.argv[2:] or SETS
dest.mkdir(parents=True, exist_ok=True)
licence = []
for sid in wanted:
    files = json.loads(get('https://api.polyhaven.com/files/' + sid))
    folder = dest / sid
    folder.mkdir(exist_ok=True)
    for key, ext, tag in MAPS:
        url = files[key]['2k'][ext]['url']
        target = folder / ('%s_%s_2k.%s' % (sid, tag, ext))
        if not target.exists() or target.stat().st_size == 0:
            target.write_bytes(get(url))
        print('GOT', target.name, target.stat().st_size, flush=True)
    licence.append(sid)
(dest / 'README.txt').write_text(
    'Textures from Poly Haven (https://polyhaven.com), CC0 licence. Fetched %s for realism Step 2\n'
    '(Specs/STEP2_LANDSCAPE_MATERIAL.md) by Walkthrough/fetch_ground.py, 2K.\n'
    'Each folder: <id>_diff (sRGB colour), <id>_nor_dx (DirectX normal), <id>_arm (R ambient occlusion,\n'
    'G roughness, B metal), <id>_disp (height).\nSets: %s\n' % (time.strftime('%Y-%m-%d'), ', '.join(sorted(p.name for p in dest.iterdir() if p.is_dir()))))
print('DONE', len(licence))
