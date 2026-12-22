"""Bake the Biome 1 sky grade into the panorama (realism Step 1).
The one graded panorama feeds both the sky dome (M_HC_SkyDome) and the height fog's
inscattering cubemap (HC_HeightFog), so far mountains fade into the same overcast that is
drawn behind them.
Blender:  blender -b --factory-startup --python sky_grade.py -- SRC.hdr DST.hdr PARAMS_JSON
Lat-long in and out (Radiance .hdr); rows run bottom (nadir) to top (zenith) in Blender.
Grade, in order: desaturate, contrast around 1.2, tint x exposure, darker towards the zenith
(top), a horizon band in the fog colour (haze, up to haze_height in sin(elevation)), and
below the horizon a dark ground that the far terrain hides anyway."""
import sys, json
from pathlib import Path
import numpy as np
import bpy

a = sys.argv[sys.argv.index('--') + 1:]
src, dst = Path(a[0]).resolve(), Path(a[1]).resolve()
P = dict(exposure=.28, saturation=.55, contrast=1.35, tint=(.86, .93, 1.06), top=.7,
         haze=(.24, .32, .43), haze_height=.35, haze_amount=1., ground=(.035, .04, .047), width=0)
P.update(json.loads(a[2]) if len(a) > 2 else {})


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


img = bpy.data.images.load(str(src))
w, h = img.size
px = np.empty(w * h * 4, np.float32)
img.pixels.foreach_get(px)
bpy.data.images.remove(img)
px = px.reshape(h, w, 4)
c = px[..., :3].astype(np.float64)
dz = np.sin(((np.arange(h) + .5) / h - .5) * np.pi)[:, None, None]
l = (c @ np.array([.2126, .7152, .0722]))[..., None]
c = l + (c - l) * P['saturation']
c = (np.maximum(c, 0) / 1.2) ** P['contrast'] * 1.2
c *= np.array(P['tint']) * P['exposure'] * (1 + (P['top'] - 1) * smooth(.05, .85, dz))
haze = np.array(P['haze'])
c = c + (haze - c) * (1 - smooth(0, P['haze_height'], dz)) * P['haze_amount']
below = haze + (np.array(P['ground']) - haze) * np.clip(-dz * 6, 0, 1)
c = np.where(dz < 0, below, c)
if P['width'] and P['width'] < w:   # optional downsample for a lighter cubemap
    k = w // int(P['width'])
    c = c.reshape(h // k, k, w // k, k, 3).mean(axis=(1, 3))
    h, w = c.shape[:2]
out = np.ones((h, w, 4), np.float32)
out[..., :3] = c
im = bpy.data.images.new('graded', w, h, float_buffer=True, alpha=False)
im.pixels.foreach_set(out.ravel())
im.filepath_raw = str(dst)
im.file_format = 'HDR'
dst.parent.mkdir(parents=True, exist_ok=True)
im.save()
band = lambda lo, hi: float(c[(dz[:, 0, 0] >= lo) & (dz[:, 0, 0] < hi)].mean())
print('SKYGRADE', dst, w, h, 'mean below/0-5deg/5-15/15-40/40-90:',
      [round(band(*r), 3) for r in ((-1, 0), (0, .087), (.087, .259), (.259, .643), (.643, 1.01))])
