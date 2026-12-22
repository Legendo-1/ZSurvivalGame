"""Fit the walkthrough 04 camera (highland approach, Outer Gate ahead, river and viaduct left)."""
import math, sys
sys.path.insert(0, ".")
from fit_camera import report
pairs = [((690, 190), (998, 697, 212), 2),        # west turret spire tip
         ((782, 178), (1026, 697, 212), 2),       # east turret spire tip
         ((737, 398), (1012, 703, 150), 3),       # gate arch, road level
         ((737, 248), (1012, 709, 186), 1),       # gatehouse roof line
         ((455, 298), (916, 709, 173), 1),        # viaduct deck, west end
         ((615, 300), (972, 709, 173), 1)]        # viaduct deck at the gate
x0 = [1010, 420, 140, math.radians(92), 0.0, 1000, 384]
f = lambda fov: 688 / math.tan(math.radians(fov / 2))
bounds = [(900, 1150), (250, 540), (0, 0), (math.radians(60), math.radians(130)), (0, 0), (f(90), f(40)), (150, 600)]
report("04", pairs, x0, bounds)
