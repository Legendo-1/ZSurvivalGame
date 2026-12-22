"""Brightness check for the realism Step 1 captures (Specs/STEP1_LIGHTING_RIG.md, acceptance).
Blender:  blender -b --factory-startup --python brightness.py -- REF_DIR NEW_DIR [OUT_JSON] [PAINT_DIR]
For every NAME.png in NEW_DIR with a NAME.png in REF_DIR it reports:
  ev       log2 of the mean linear luminance, new over reference (0 = same brightness)
  paint    the same for the painting (PAINT_DIR/NAME_*.jpg) over the reference, if given
  clip     share of pixels with a channel at 254 or more (blown out)
  crush    share of pixels with every channel at 2 or less (black)
Pass condition: |ev| <= 0.5, unless the new capture is closer to the painting than the reference.
"""
import sys, json
from pathlib import Path
import numpy as np
import bpy

args = sys.argv[sys.argv.index('--') + 1:]
ref_dir, new_dir = Path(args[0]).resolve(), Path(args[1]).resolve()
out_json = Path(args[2]) if len(args) > 2 and args[2] else None
paint_dir = Path(args[3]).resolve() if len(args) > 3 else None


def load(path):
    img = bpy.data.images.load(str(path))
    img.colorspace_settings.name = 'Non-Color'
    w, h = img.size
    a = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(a)
    bpy.data.images.remove(img)
    return a.reshape(h, w, 4)[:, :, :3]


def stats(rgb):
    lin = np.where(rgb <= .04045, rgb / 12.92, ((rgb + .055) / 1.055) ** 2.4)
    lum = lin @ np.array([.2126, .7152, .0722], np.float32)
    return dict(mean=float(lum.mean()),
                clip=float((rgb.max(2) >= 254 / 255).mean()),
                crush=float((rgb.max(2) <= 2 / 255).mean()))


rows = {}
for new in sorted(new_dir.glob('*.png')):
    ref = ref_dir / new.name
    if not ref.exists():
        continue
    r, n = stats(load(ref)), stats(load(new))
    row = dict(ev=float(np.log2(max(n['mean'], 1e-6) / max(r['mean'], 1e-6))), clip=n['clip'], crush=n['crush'],
               ref_clip=r['clip'], ref_crush=r['crush'])
    if paint_dir:
        paints = sorted(paint_dir.glob(new.stem + '_*.jpg'))
        if paints:
            p = stats(load(paints[0]))
            row['paint'] = float(np.log2(max(p['mean'], 1e-6) / max(r['mean'], 1e-6)))
    rows[new.stem] = row

print('BRIGHTNESS view   ev     paint  clip%  crush%  verdict')
for k, v in rows.items():
    closer = 'paint' in v and abs(v['ev'] - v['paint']) < abs(v['paint'])
    verdict = 'ok' if abs(v['ev']) <= .5 else 'closer to painting' if closer else 'OFF'
    v['verdict'] = verdict
    print('BRIGHTNESS %-5s %+.2f  %s  %5.1f  %6.1f  %s' % (
        k, v['ev'], ('%+.2f' % v['paint']) if 'paint' in v else '  -  ', v['clip'] * 100, v['crush'] * 100, verdict))
if out_json:
    out_json.write_text(json.dumps(rows, indent=1))
