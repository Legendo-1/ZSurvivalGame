"""Before every commit of this biome: proves that nothing made from a Fab pack is staged. This repository is public.
python -I check_staged.py            looks at `git diff --cached`; exit code 1 if anything is wrong
Three tests on every staged file:
  path      not in a pack folder, nor in Content/Environment/Shared/Fab
  name      not one of the Fab meshes, textures or instances (kit_meshes.json, fab_meshes.json, T_FAB_*)
  content   a .uasset that holds a mesh or a texture must not have been imported from, or named after, the Step 3b exports;
            maps, graphs and tables may point at Fab assets by path (they hold no geometry), and are counted
It also lists the staged files over 10 MB and the ones that need Git LFS but are not in it."""
import json, re, subprocess, sys
from pathlib import Path
here = Path(__file__).resolve().parent; repo = here.parents[2]; meshes = repo / 'SourceArt/Environment/Shared/Meshes'
git = lambda *a: subprocess.run(['git', '-c', 'core.quotepath=off', *a], cwd=repo, capture_output=True, text=True, encoding='utf-8', check=True).stdout
PACKS = ('Content/Fab/', 'Content/Frostscape/', 'Content/PN_interactiveSpruceForest/', 'Content/BlackAlder/', 'Content/Megaplant_Library/', 'Content/MSPresets/', 'Content/Environment/Shared/Fab/')
fab = set(json.loads((meshes / 'kit_meshes.json').read_text())) | set(json.loads((meshes / 'fab_meshes.json').read_text()))
fab -= set(json.loads((meshes / 'meshes.json').read_text()))
rows = [l.split('\t') for l in git('diff', '--cached', '--name-status', '--no-renames').splitlines()]
staged = [p for s, p in rows if s != 'D']; bad, big, points, heavy = [], [], 0, []
for p in staged:
    f = repo / p; stem = Path(p).stem
    if p.startswith(PACKS): bad.append(('path', p)); continue
    if stem in fab or stem.startswith('T_FAB_'): bad.append(('name', p)); continue
    if not f.is_file(): continue
    if f.stat().st_size > 10e6: big.append((round(f.stat().st_size / 1e6, 1), p))
    if f.suffix not in ('.uasset', '.umap', '.fbx', '.png', '.jpg', '.exr', '.raw', '.r16'): continue
    b = f.read_bytes()
    if f.suffix == '.uasset' and '__ExternalActors__' not in p:
        holds = [k for k in (b'StaticMesh\0', b'SkeletalMesh\0', b'Texture2D\0') if k in b and (b'AssetImportData' in b)]
        if holds: heavy.append(p)
        if holds and re.search(rb'Step3b|T_FAB_|Megascans|Quixel|/Frostscape/|/BlackAlder/|/PN_interactive|/Megaplant', b): bad.append(('content', p))
    elif f.suffix == '.fbx' and b'Step3b' in b: bad.append(('content', p))
    points += b'/Environment/Shared/Fab/' in b
    if re.search(rb'/Game/(Fab|Frostscape|PN_interactiveSpruceForest|BlackAlder|Megaplant_Library|MSPresets)/', b): bad.append(('points at a raw pack', p))
lfs = {l.split(' ', 2)[2] for l in git('lfs', 'ls-files').splitlines()}
loose = [p for p in staged if Path(p).suffix in ('.uasset', '.umap', '.fbx', '.png') and p not in lfs]
print('staged', len(rows), '(deleted %d)' % (len(rows) - len(staged)), '| with a mesh or texture inside', len(heavy), '| pointing at the Fab folder by path', points, '| not in LFS', len(loose), loose[:5])
print('over 10 MB:', sorted(big, reverse=True)[:12])
for p in heavy: print('  mesh or texture:', p)
print('FAB CHECK', 'FAILED %d' % len(bad) if bad else 'OK: nothing made from a Fab pack is staged')
for b in bad[:60]: print('  ', *b)
sys.exit(bool(bad))
