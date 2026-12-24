"""Realism Step 3: download the Poly Haven (CC0) scans of Docs/Biomes/Biome1_HighlandCitadel/Specs/STEP3_ORGANIC_PALETTE.md.
python -I fetch_models.py <dest> <sources.md>   (Blender's Python; one subfolder per asset)
Per asset: <id>.fbx, <id>_diff.jpg (sRGB colour), <id>_nor_dx.jpg (DirectX normal), <id>_arm.jpg (R ambient occlusion,
G roughness, B metal), and _alpha.png for plants. 2K; 4K for the hero cliffs R1 and R2. Checks every file's MD5 against
the one the site publishes. Writes the source, licence, authors and triangle count of each asset to <sources.md>."""
import hashlib, json, sys, time, urllib.request
from pathlib import Path

ASSETS = [  # slot, Poly Haven id, texture size, what it is for
    ('R1', 'rock_face_01', '4k', 'Cliff face, tall (fallback until a Fab basalt cliff is chosen)'),
    ('R2', 'mountainside', '4k', 'Cliff face, wide or ledge (fallback)'),
    ('R3', 'boulder_01', '2k', 'Boulder, large'),
    ('R4', 'rock_moss_set_01', '2k', 'Boulder group, mossy'),
    ('R5', 'rock_face_02', '2k', 'Slab outcrop, tilted (fallback)'),
    ('D1', 'dead_tree_trunk_02', '2k', 'Fallen log'),
    ('D2', 'dead_tree_trunk', '2k', 'Short log, loch driftwood'),
    ('D3', 'tree_stump_01', '2k', 'Stump'),
    ('D4', 'dry_branches_medium_01', '2k', 'Branch pile'),
    ('G3 stand-in', 'fern_02', '2k', 'Bracken stand-in for testing, until the Fab ground cover arrives'),
]
MAPS = [('Diffuse', 'jpg', 'diff'), ('nor_dx', 'jpg', 'nor_dx'), ('arm', 'jpg', 'arm'), ('Alpha', 'png', 'alpha')]
UA = {'User-Agent': 'asset-fetch/1.0'}


def get(url):
    for attempt in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=180) as r:
                return r.read()
        except Exception:
            if attempt == 3: raise
            time.sleep(3 * (attempt + 1))


def fetch(entry, target):
    if not (target.exists() and hashlib.md5(target.read_bytes()).hexdigest() == entry['md5']):
        data = get(entry['url'])
        assert hashlib.md5(data).hexdigest() == entry['md5'], ('MD5 differs', entry['url'])
        target.write_bytes(data)
    print('GOT', target.name, target.stat().st_size, flush=True)


dest = Path(sys.argv[1]); dest.mkdir(parents=True, exist_ok=True)
rows = []
for slot, sid, size, use in ASSETS:
    info = json.loads(get('https://api.polyhaven.com/info/' + sid))
    files = json.loads(get('https://api.polyhaven.com/files/' + sid))
    folder = dest / sid; folder.mkdir(exist_ok=True)
    fetch(files['fbx'][size]['fbx'], folder / (sid + '.fbx'))
    for key, ext, tag in MAPS:
        if key not in files: continue
        kind = files[key][size]
        ext = ext if ext in kind else ('png' if 'png' in kind else 'jpg')
        fetch(kind[ext], folder / ('%s_%s.%s' % (sid, tag, ext)))
    dims = [round(v / 1000, 2) for v in info['dimensions']]
    rows.append((slot, sid, use, info['polycount'], dims, size, ', '.join(info['authors'])))
out = ['# Sources of the shared environment assets', '',
       'Every asset here has a licence that allows a commercial game. Written by `Scripts/fetch_models.py` on %s.' % time.strftime('%d %B %Y').lstrip('0'), '',
       '## Models from Poly Haven', '',
       'Licence: **CC0** (public domain, no attribution needed; https://polyhaven.com/license). Triangle counts are the ones the site gives for the download; the game meshes are listed in STEP3_ORGANIC_PALETTE.md.', '',
       '| Slot | Asset | Use | Triangles | Size (m) | Textures | Authors | Licence |', '|---|---|---|---|---|---|---|---|']
for slot, sid, use, tris, dims, size, who in rows:
    out.append('| %s | [%s](https://polyhaven.com/a/%s) | %s | %s | %s | %s | %s | CC0 |' % (slot, sid, sid, use, format(tris, ','), ' × '.join(map(str, dims)), size.upper(), who))
ground = [('Rock', 'rock_face_03'), ('Scree', 'gravel_stones'), ('Turf', 'sparse_grass'), ('Forest', 'forest_ground_04'), ('Mud', 'brown_mud_02'), ('Snow', 'snow_02'), ('Shingle', 'river_small_rocks'), ('Cobble', 'cobblestone_floor_001')]
out += ['', '## Ground textures from Poly Haven (Step 2)', '', 'Licence: **CC0**. 2K, in `Biome1_HighlandCitadel/Textures/PolyHavenGround/`.', '', '| Landscape layer | Asset | Licence |', '|---|---|---|']
out += ['| %s | [%s](https://polyhaven.com/a/%s) | CC0 |' % (n, s, s) for n, s in ground]
old = Path(sys.argv[2]).read_text(encoding='utf-8') if Path(sys.argv[2]).exists() else ''
out += ['', old[old.index('## Fab'):].rstrip() if '## Fab' in old else '## Fab', '']      # the Fab section is written by hand: keep it
Path(sys.argv[2]).write_text('\n'.join(out), encoding='utf-8')
print('DONE', len(rows))
