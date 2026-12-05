"""Build north-up terrain constraints from Section 3 in southwest-origin metres."""
import struct
import zlib
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parent
# P2 length is inferred from the schematic. P3 has three 90 m terraces
# and two 15 m risers. Only buildable interiors receive a value of 255.
PADS = [
    ("Crown Spire", 1060, 1620, 140, 90, 780, 22),
    ("Canyon Pinch", 950, 1340, 22, 60, 420, 9),
    ("Moraine lower", 920, 915, 320, 90, 185, 7.5),
    ("Moraine middle", 920, 1020, 320, 90, 210, 7.5),
    ("Moraine upper", 920, 1125, 320, 90, 235, 7.5),
    ("Valley Mouth", 940, 740, 60, 40, 140, 8),
    ("Lakehead Bluff", 1140, 520, 250, 180, 95, 25),
]


def write_png(file, samples, bits):
    """Write single-channel linear grayscale samples without color transforms."""
    def chunk(name, payload):
        return (struct.pack(">I", len(payload)) + name + payload
                + struct.pack(">I", zlib.crc32(name + payload)))

    height, width = samples.shape
    header = struct.pack(">IIBBBBB", width, height, bits, 0, 0, 0, 0)
    pixels = samples.astype(">u2" if bits == 16 else "u1")
    scanlines = b"".join(b"\x00" + row.tobytes() for row in pixels)
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
                     + chunk(b"IDAT", zlib.compress(scanlines)) + chunk(b"IEND", b""))


def constraints(size):
    coords = np.linspace(0, 2000, size)
    x, y = coords[None, :], coords[::-1, None]
    blend = np.zeros((size, size))
    elevation = np.zeros_like(blend)
    for _, cx, cy, width, depth, metres, feather in PADS:
        dx = np.maximum(abs(x - cx) - width / 2, 0)
        dy = np.maximum(abs(y - cy) - depth / 2, 0)
        t = np.clip(1 - np.hypot(dx, dy) / feather, 0, 1)
        weight = t * t * (3 - 2 * t)
        elevation[weight > blend] = metres
        blend = np.maximum(blend, weight)
    return blend, elevation


def export_regions(size):
    """Allocate spatial biome weights with 50 m transition bands."""
    coords = np.linspace(0, 2000, size)
    x, y = coords[None, :], coords[::-1, None]

    def transition(distance):
        return np.clip(0.5 + distance / 50, 0, 1)

    # Spend the remaining coverage in order at junctions, then quantize
    # cumulative coverage so every pixel sums to exactly 255.
    boundaries = [
        ("AlpineMassif", transition(y - 1420)),
        ("PeatFens", transition(np.minimum(x - 1540, 460 - y))),
        ("LakeBasin", transition(np.minimum(x - 540, 580 - y))),
        ("BorealRavines", transition(740 - x)),
        ("EastMoors", transition(x - 1220)),
        ("GlacialValley", 1.0),
    ]
    remaining = np.ones((size, size))
    for name, share in boundaries:
        after = remaining * (1 - share)
        weight = np.rint(255 * remaining) - np.rint(255 * after)
        write_png(ROOT / "Terrain" / f"M_HC_Biome_{name}.png", weight, 8)
        remaining = after


if __name__ == "__main__":
    blend, elevation = constraints(2048)
    inputs = ROOT / "GaeaInputs"
    write_png(inputs / "PadBlend.png", np.rint(blend * 65535), 16)
    write_png(inputs / "PadElevation.png", np.rint(elevation / 1100 * 65535), 16)
    final, _ = constraints(2017)
    write_png(ROOT / "Terrain" / "M_HC_BuildPads.png", (final == 1) * 255, 8)
    export_regions(2017)
