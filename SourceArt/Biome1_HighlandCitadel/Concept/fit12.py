"""Fit the walkthrough 12 camera (tower bridge, stair ahead) to the current world."""
import math, sys
sys.path.insert(0, ".")
from fit_camera import report
pairs = [((275, 80), (905, 1510, 431), 2),        # watchtower crown
         ((285, 505), (905, 1516, 399), 1),       # tower foot at deck level
         ((688, 450), (956, 1530, 400), 3),       # stair foot (gate posts)
         ((600, 325), (982, 1660, 497), 2),       # stair head
         ((870, 300), (1095, 1553, 505), 1)]      # Citadel shelf front edge
x0 = [900, 1500, 402, math.radians(40), 0.0, 700, 384]
f = lambda fov: 688 / math.tan(math.radians(fov / 2))
bounds = [(885, 945), (1440, 1459), (399, 402), (math.radians(-20), math.radians(110)), (0, 0), (f(100), f(70)), (200, 600)]
report("12", pairs, x0, bounds)
