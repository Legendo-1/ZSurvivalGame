"""Fit the walkthrough 10 camera (top-terrace exit, falls ahead, tower right) to the current world."""
import math, sys
sys.path.insert(0, ".")
from fit_camera import report
pairs = [((700, 172), (842, 1460, 452), 3),       # falls lip
         ((868, 172), (905, 1510, 431), 3),       # watchtower crown
         ((866, 300), (905, 1514, 400), 1),       # tower foot
         ((1010, 300), (954, 1528, 401), 1),      # far end of the tower bridge
         ((655, 300), (945, 1458, 397), 1)]       # Pinch ledge railing far end (lantern bend)
x0 = [1140, 1435, 392, math.radians(176), 0.0, 900, 384]
f = lambda fov: 688 / math.tan(math.radians(fov / 2))
bounds = [(1030, 1200), (1380, 1520), (380, 420), (math.radians(150), math.radians(200)), (0, 0), (f(95), f(55)), (200, 560)]
report("10", pairs, x0, bounds)
