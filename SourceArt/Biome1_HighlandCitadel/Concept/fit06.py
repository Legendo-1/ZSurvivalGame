"""Fit the walkthrough 06 camera (in the Outer Gate passage, looking up the bridge street)."""
import math, sys
sys.path.insert(0, ".")
from fit_camera import report
pairs = [((812, 545), (1012, 846, 168), 3),       # T1 gatehouse arch, street level
         ((812, 450), (1012, 846, 175), 2),       # arch crown / gallery underside
         ((812, 378), (1012, 846, 184), 2),       # gatehouse eaves
         ((800, 150), (1067, 1570, 637), 1),      # cathedral west spire
         ((825, 200), (1095, 1567, 599), 1)]      # cathedral facade gable
x0 = [1012, 715, 152, math.radians(90), 0.0, 900, 384]
f = lambda fov: 688 / math.tan(math.radians(fov / 2))
bounds = [(995, 1029), (690, 752), (153.5, 154.5), (math.radians(70), math.radians(110)), (0, 0), (f(100), f(55)), (150, 600)]
report("06", pairs, x0, bounds)
