import math, sys
import numpy as np
sys.path.insert(0, ".")
import concept_world as Wd
from fit_camera import report
cx, cy = Wd.CITADEL["c"]; cz = Wd.CITADEL["z"]; nx = cx - 10; fy = cy - 30
pairs = [((835, 330), (nx, fy + 2, cz), 3), ((835, 140), (nx, fy + 2, cz + 94), 2),
         ((790, 125), (nx - 28, fy + 5, cz + 132), 1), ((940, 75), (nx + 28, fy + 5, cz + 132), 1),
         ((1048, 150), (cx + 100, cy + 6, cz + 126), 1),
         ((578, 105), Wd.TWIN_PEAKS[0][:3], 2), ((658, 118), Wd.TWIN_PEAKS[1][:3], 2)]
x0 = [1100, 1150, 400, math.radians(100), 0.0, 700, 330]
bounds = [(float(sys.argv[3]), float(sys.argv[4])), (900, 1350), (float(sys.argv[1]), float(sys.argv[2])), (math.radians(60), math.radians(130)), (0, 0), (400, 1400), (150, 600)]
report("00b", pairs, x0, bounds)
