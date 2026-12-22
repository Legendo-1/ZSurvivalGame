"""Realism Step 2: pack the ground textures for the landscape layers (Specs/STEP2_LANDSCAPE_MATERIAL.md).
blender -b --factory-startup --python pack_ground.py -- <Textures/PolyHavenGround> <Saved/HighCitadel/Ground/tex> <set> [<set> ...]
Per set: T_PH_<set>_D.png = albedo RGB (sRGB, as downloaded) + height in alpha (the displacement map,
stretched between its 1st and 99th percentiles), for BC7. The normal (BC5) and the roughness/AO map
(arm, BC1) are imported as downloaded. Also writes T_HC_Macro.png: four tiling noise fields (R, G, B, A)
for the macro variation, 1024 square."""
import sys, json
from pathlib import Path
import numpy as np
import bpy

args = sys.argv[sys.argv.index('--') + 1:]
src, dst, sets = Path(args[0]), Path(args[1]), args[2:]
dst.mkdir(parents=True, exist_ok=True)


def load(path):
    img = bpy.data.images.load(str(path))
    img.colorspace_settings.name = 'Non-Color'          # raw values, no colour management
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32); img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    return px.reshape(h, w, 4)


def save(path, rgba):
    h, w, _ = rgba.shape
    img = bpy.data.images.new(path.stem, w, h, alpha=True, float_buffer=False)
    img.colorspace_settings.name = 'Non-Color'
    img.pixels.foreach_set(np.clip(rgba, 0, 1).astype(np.float32).ravel())
    img.filepath_raw = str(path); img.file_format = 'PNG'; img.save()
    bpy.data.images.remove(img)


means = {}
for sid in sets:
    diff = load(src / sid / ('%s_diff_2k.jpg' % sid))
    disp = load(src / sid / ('%s_disp_2k.png' % sid))[..., 0]
    assert diff.shape[:2] == disp.shape, (sid, diff.shape, disp.shape)
    lo, hi = np.percentile(disp, [1, 99])
    diff[..., 3] = np.clip((disp - lo) / max(hi - lo, 1e-4), .005, 1)   # never 0: the PNG import rewrites RGB there
    save(dst / ('T_PH_%s_D.png' % sid), diff)
    lin = np.where(diff[..., :3] <= .04045, diff[..., :3] / 12.92, ((diff[..., :3] + .055) / 1.055) ** 2.4)
    arm = load(src / sid / ('%s_arm_2k.jpg' % sid))
    means[sid] = {'albedo': [round(float(v), 4) for v in lin.mean((0, 1))], 'rough': round(float(arm[..., 1].mean()), 3),
                  'ao': round(float(arm[..., 0].mean()), 3)}
    print('PACKED', sid, diff.shape, round(float(lo), 3), round(float(hi), 3), flush=True)

(dst / 'means.json').write_text(json.dumps(means, indent=1))   # linear means: landscape.py sets the layer tints from them
print('MEANS', json.dumps(means), flush=True)

# Tiling macro noise: white noise shaped to 1/f^1.7 in the frequency domain (periodic by construction).
rng = np.random.default_rng(1729)
n = 1024
f = np.fft.fftfreq(n)
rad = np.hypot(*np.meshgrid(f, f))
fields = []
for lo_cut, slope in ((2., 1.9), (3., 1.7), (5., 1.6), (12., 1.5)):
    spec = np.fft.fft2(rng.standard_normal((n, n)))
    k = rad * n
    spec *= np.where(k < 1, 0, (np.maximum(k, lo_cut) ** -slope))
    a = np.real(np.fft.ifft2(spec))
    lo, hi = np.percentile(a, [1, 99])
    fields.append(np.clip((a - lo) / (hi - lo), 0, 1))
save(dst / 'T_HC_Macro.png', np.stack(fields, axis=2).astype(np.float32))
print('MACRO', n, flush=True)
