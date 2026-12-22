"""Tiny PNG/JPEG helpers on numpy arrays (no PIL in Blender's Python)."""
import struct
import zlib
from pathlib import Path

import numpy as np


def write_png(path, rgb):
    """rgb: HxWx3 (or HxW) floats 0..1 or uint8."""
    a = np.asarray(rgb)
    if a.dtype != np.uint8:
        a = np.clip(np.rint(a * 255), 0, 255).astype(np.uint8)
    if a.ndim == 2:
        a = np.repeat(a[:, :, None], 3, 2)
    h, w, _ = a.shape

    def chunk(name, payload):
        return struct.pack(">I", len(payload)) + name + payload + struct.pack(">I", zlib.crc32(name + payload))
    raw = b"".join(b"\x00" + a[r].tobytes() for r in range(h))
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                          + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


def relief(h, step, light=(-0.6, 0.55, 0.6), zmin=0, zmax=1100):
    gy, gx = np.gradient(h, step)
    gy = -gy  # rows run north to south
    lx, ly, lz = light
    n = np.sqrt(1 + gx ** 2 + gy ** 2)
    shade = np.clip((-gx * lx - gy * ly + lz) / n / np.sqrt(lx * lx + ly * ly + lz * lz), 0, 1)
    t = np.clip((h - zmin) / (zmax - zmin), 0, 1)
    # hypsometric tint: green-brown lowland, grey rock, white heights
    stops = np.array([[0.18, 0.24, 0.16], [0.42, 0.38, 0.28], [0.45, 0.44, 0.43], [0.92, 0.93, 0.95]])
    pos = np.array([0, 0.15, 0.45, 1.0])
    col = np.stack([np.interp(t, pos, stops[:, c]) for c in range(3)], -1)
    return col * (0.35 + 0.75 * shade[..., None])


def resize(img, w, h):
    """Nearest-ish box resize for previews."""
    H, W = img.shape[:2]
    ys = (np.arange(h) * H / h).astype(int)
    xs = (np.arange(w) * W / w).astype(int)
    return img[ys][:, xs]
