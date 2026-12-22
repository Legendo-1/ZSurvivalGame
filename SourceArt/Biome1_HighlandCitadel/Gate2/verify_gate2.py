"""Check the Gate 2 landscape after the editor run (Blender's Python, needs numpy).

1. The landscape dumped from the reopened map equals the stamped gate2.r16.
2. The Phase 3B landscape dump equals the Phase 3 heightmap PNG (same orientation and codes).
3. Pad cores, the river bed and banks, the tarn, and everything outside the route edit area
   are unchanged from Phase 3B.
4. Summit: at the character's 44.77 deg walkable limit, no ground within 60 m of either Cloven
   Tooth peak connects to anywhere a player can stand. The flood starts from the trail start,
   every route point and every walked point (the greybox decks, bridges and stairs are not in
   the heightmap; the PIE walks prove those links, including the one onto the Crown pad).
Replaces the Phase 3B verify.py check, which asserted the whole landscape was unchanged.
"""
import json, sys
from collections import deque
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
BIOME = HERE.parent
REPO = BIOME.parents[1]
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(BIOME))
import gate2_layout as L
from verify_terrain import read_png

N, SP = 2017, 2000 / 2016
def r16(p): return np.frombuffer(Path(p).read_bytes(), "<u2").reshape(N, N)
stamped = r16(REPO / "Saved/HighlandGate2/gate2.r16")
reopened = r16(REPO / "Saved/HighlandGate2/verify/land.r16")
phase3b = r16(REPO / "Saved/HighlandPhase3B/land.r16")
png = read_png(BIOME / "Terrain/T_HC_Heightmap.png", 16)
out = {}
out["reopened_equals_stamped"] = bool(np.array_equal(reopened, stamped))
out["phase3b_equals_png"] = bool(np.array_equal(phase3b, png))

axis = np.arange(N) * SP
X, Y = axis[None, :].repeat(N, 0), (2000 - axis)[:, None].repeat(N, 1)
keep = np.zeros((N, N), bool)
for name, cx, cy, w, d, z in L.PAD_CORES:
    core = (abs(X - cx) <= w / 2 + 0.01) & (abs(Y - cy) <= d / 2 + 0.01)
    out[f"pad {name} unchanged"] = bool(np.array_equal(reopened[core], phase3b[core]))
    keep |= core
ry, rx = np.array(L.RIVER).T
bed = (Y > 1000) & (Y < 1640) & (abs(X - np.interp(Y, ry, rx)) < L.RIVER_KEEP_OUT)
bed |= np.hypot((X - 800) / 64, (Y - 1620) / 38) < 1.25
out["river bed, banks and tarn unchanged"] = bool(np.array_equal(reopened[bed], phase3b[bed]))
area = np.zeros((N, N), bool)  # the same cells stamp_routes.py works on
area[int((2000 - 1730) / SP):int((2000 - 1140) / SP) + 1, int(730 / SP):int(1330 / SP) + 1] = True
out["outside the route area unchanged"] = bool(np.array_equal(reopened[~area], phase3b[~area]))
changed = reopened != phase3b
out["changed vertices"] = int(changed.sum())
out["changed vertices inside protected areas"] = int((changed & (keep | bed)).sum())

h = reopened.astype(float) * 1100 / 65536
gy, gx = np.gradient(h, SP)
ok = np.degrees(np.arctan(np.hypot(gx, gy))) <= 44.77
def rc(x, y): return int(round((2000 - y) / SP)), int(round(x / SP))
seeds = [rc(1450, 700)] + [rc(p[0], p[1]) for n in L.ROUTES for p in L.route_points(n)]
seeds += [rc(x, y) for w in L.WALKS.values() if isinstance(w, list) for x, y in w]
seen = np.zeros_like(ok); q = deque(seeds); seen[tuple(np.array(seeds).T)] = True
while q:
    r, c = q.popleft()
    for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        rr, cc = r + dr, c + dc
        if 0 <= rr < N and 0 <= cc < N and ok[rr, cc] and not seen[rr, cc]:
            seen[rr, cc] = True; q.append((rr, cc))
out["pads connected to the walkable area"] = {
    name: bool(seen[rc(cx, cy)]) for name, cx, cy, *_ in L.PAD_CORES}
for tip in ((980, 1880), (1036, 1891)):
    r, c = rc(*tip)
    out[f"walkable cells within 60 m of peak {tip}"] = int(seen[r - 60:r + 61, c - 60:c + 61].sum())
print(json.dumps(out, indent=1))
(REPO / "Saved/HighlandGate2/verify_gate2.json").write_text(json.dumps(out, indent=1))
