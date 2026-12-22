"""python sky.py <view> : the terrain skyline (v per u) and what makes it."""
import sys
from raycast import W, skyline
V = W.VIEWS[sys.argv[1]]
for u in [i / 20 for i in range(21)]:
    v, r = skyline(V, u)
    print(f"u {u:.2f}  v {v:.3f}  " + ("" if r is None else f"({r[0][0]:.0f}, {r[0][1]:.0f}, {r[0][2]:.0f}) at {r[1]:.0f} m"))
