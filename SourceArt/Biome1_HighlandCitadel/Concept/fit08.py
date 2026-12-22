"""Fit the walkthrough 08 camera (Outpost Lane: outpost west gate on the right, lane gate ahead)."""
import math, sys
sys.path.insert(0, ".")
from fit_camera import report
OZ = 288
pairs = [((1100, 95), (1031.4, 1088, OZ + 6), 2),     # outpost west gate, arch crown
         ((1100, 570), (1031.4, 1088, OZ), 2),        # outpost west gate, threshold
         ((370, 430), (1024, 1132, OZ), 3),           # lane gate, road level
         ((370, 255), (1024, 1132, OZ + 13), 2),      # lane gate, gallery top
         ((430, 30), (1067, 1570, 637), 1)]           # Citadel, west tower spire
x0 = [1022, 1072, OZ + 2.5, math.radians(80), 0.0, 800, 384]
f = lambda fov: 688 / math.tan(math.radians(fov / 2))
bounds = [(1016, 1031), (1055, 1086), (OZ + 1.5, OZ + 4), (math.radians(40), math.radians(120)), (0, 0), (f(100), f(55)), (150, 600)]
report("08", pairs, x0, bounds)
