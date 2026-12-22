"""Biome 1 terrain matched to the concept paintings (00b, 05, 11, 14, 03, 01 first; 00 for layout).

Design metres: X east, Y north, origin at the SW corner of the 2 km playable square, Z up.
height(x, y) works on numpy arrays anywhere in the 8 km vista square (-3000..5000), so the
playable heightmap and the vista skirt come from one function and meet without a seam.
Everything here is data plus numpy; Blender's Python runs it (python -I safe, no bpy).
"""
import numpy as np

# ------------------------------------------------------------------ noise

_TABLES = {}


def _table(seed):
    if seed not in _TABLES:
        _TABLES[seed] = np.random.default_rng(seed).uniform(-1, 1, (1031, 1031))
    return _TABLES[seed]


def _s(t):
    return t * t * (3 - 2 * t)


def vnoise(x, y, scale, seed):
    """Smooth value noise in -1..1."""
    t = _table(seed)
    u, v = x / scale + 517.3, y / scale + 211.9
    i, j = np.floor(u).astype(np.int64), np.floor(v).astype(np.int64)
    a, b = _s(u - i), _s(v - j)
    i0, i1, j0, j1 = i % 1031, (i + 1) % 1031, j % 1031, (j + 1) % 1031
    top = t[j0, i0] + (t[j0, i1] - t[j0, i0]) * a
    bot = t[j1, i0] + (t[j1, i1] - t[j1, i0]) * a
    return top + (bot - top) * b


def fbm(x, y, scale, octaves, seed, gain=0.5):
    total, amp, norm = 0.0, 1.0, 0.0
    for o in range(octaves):
        total = total + amp * vnoise(x, y, scale / 2 ** o, seed + o)
        norm += amp
        amp *= gain
    return total / norm


def ridged(x, y, scale, octaves, seed, gain=0.55):
    """Ridged multifractal in 0..1: sharp crests, the look of alpine crags."""
    total, amp, norm, weight = 0.0, 1.0, 0.0, 1.0
    for o in range(octaves):
        n = 1 - np.abs(vnoise(x, y, scale / 2 ** o, seed + 31 * o))
        n = n * n * weight
        weight = np.clip(n * 1.6, 0, 1)
        total = total + amp * n
        norm += amp
        amp *= gain
    return total / norm


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return a + (b - a) * t


# ------------------------------------------------------------------ polylines

def polyline(px, py, pts):
    """Distance to a polyline, plus the index/fraction of the nearest point for attribute lookup.
    pts: list of tuples whose first two values are x, y. Returns (d, seg_index, frac, along_m)."""
    P = np.array([p[:2] for p in pts], float)
    best = np.full(np.shape(px), np.inf)
    seg = np.zeros(np.shape(px), np.int64)
    frac = np.zeros(np.shape(px))
    along = np.zeros(np.shape(px))
    acc = 0.0
    for k in range(len(P) - 1):
        ax, ay = P[k]
        bx, by = P[k + 1]
        dx, dy = bx - ax, by - ay
        L2 = dx * dx + dy * dy
        L = np.sqrt(L2)
        t = np.clip(((px - ax) * dx + (py - ay) * dy) / L2, 0, 1)
        d = np.hypot(px - ax - t * dx, py - ay - t * dy)
        m = d < best
        best = np.where(m, d, best)
        seg = np.where(m, k, seg)
        frac = np.where(m, t, frac)
        along = np.where(m, acc + t * L, along)
        acc += L
    return best, seg, frac, along


def attr(pts, seg, frac, i):
    v = np.array([p[i] for p in pts], float)
    return v[seg] + (v[seg + 1] - v[seg]) * frac


# ------------------------------------------------------------------ the layout (picture-led)
# Water: the river from the High Glacial Tarn, over the Weeping Chasm falls into the slot
# gorge between the village and the Citadel, round into the East Chasm, south along the
# village, west under the town bridge, through the Valley Mouth gorge past the Outer Gate,
# and into Sunken Mirror. Point: (x, y, bed z, half width of the bed, wall steepness tan).
TARN = dict(c=(805, 1712), r=(72, 46), z=612)
RIVER = [
    (806, 1668, 598, 5, 1.4),    # out of the tarn, south along the West Ridge foot
    (810, 1610, 568, 6, 1.8),
    (818, 1555, 528, 6, 2.4),
    (835, 1500, 500, 7, 3.0),
    (855, 1462, 472, 12, 4.0),
    (870, 1448, 452, 17, 6.0),   # Weeping Chasm lip: a 200 m fall pouring over the ledge path 54 m below (10, 11, 12)
    (906, 1470, 250, 18, 9.0),   # plunge pool in the gorge-head bowl (155 m falls)
    (950, 1486, 248, 11, 8.0),   # the slot: wide enough that the Citadel crag stands back (11)
    (1000, 1494, 246, 12, 7.0),
    (1050, 1500, 245, 12, 7.0),
    (1100, 1512, 243, 12, 7.0),
    (1128, 1520, 242, 10, 8.0),
    (1150, 1494, 240, 8, 10.0),  # the slot turns south: head of the East Chasm
    (1138, 1440, 228, 9, 9.0),   # 00b: the gorge runs right beside the Grand Stair, under the crag
    (1114, 1350, 208, 9, 9.0),
    (1114, 1250, 192, 10, 8.0),
    (1140, 1140, 176, 10, 8.0),
    (1145, 1020, 162, 11, 7.0),
    (1140, 920, 150, 12, 6.0),
    (1125, 840, 140, 12, 5.0),
    (1070, 818, 136, 11, 5.0),   # west along the village's south foot
    (1010, 815, 133, 11, 5.0),   # under the town bridge (x ~1012)
    (962, 800, 130, 12, 5.0),
    (950, 760, 127, 12, 5.0),    # turns south into the Valley Mouth gorge (05: seen through the viaduct)
    (955, 710, 124, 13, 5.0),    # under the viaduct, west of the Outer Gate
    (952, 660, 118, 14, 2.2),    # the east bank shelves down from the road to the water (05, left)
    (945, 600, 110, 15, 1.5),
    (950, 520, 92, 17, 2.5),
    (985, 440, 68, 22, 1.2),
    (1010, 410, 50, 30, 0.5),
    (1030, 380, 40, 40, 0.3),    # into Sunken Mirror
]
CHASM = RIVER[12:21]
# Tributary from the west valley through a gorge along the West Ridge foot, joining just above the
# viaduct: the misty gorge seen receding through the viaduct's arches in concept 03.
# (it joins right under the viaduct and runs straight back NNW from there, so concept 05 looks up
# its gorge through the viaduct's arches)
TRIB = [(690, 1010, 232, 6, 2.5), (790, 940, 200, 7, 3.5), (860, 880, 172, 8, 4.5),
        (900, 820, 150, 11, 5.0), (930, 760, 134, 15, 5.0), (952, 716, 125, 22, 5.0)]           # East Chasm: slot corner down to the ravine under the town bridge
# Dry cleft north from the bowl, between the tower rock and the Citadel crag (seen through the
# tower bridge's arch in concept 11).
CLEFT = [(915, 1478, 252, 4, 8.0), (928, 1512, 285, 4, 7.0), (935, 1550, 335, 5, 5.0),
         (930, 1600, 405, 6, 3.0), (918, 1650, 480, 6, 2.0)]
BOWL = dict(c=(897, 1478), r=30, z=252)        # where the falls land
TOWER_ROCK = dict(c=(905, 1510), r=13, z=400)  # pinnacle with the watchtower
# Walkways carved into the rock (x, y, z). The walkthrough (10-13): from the upper village a stair
# climbs onto the slot's south wall; the Pinch ledge runs west, rising gently, under the falls lip
# and over the causeway to the watchtower rock (10, 11); the tower bridge crosses the cleft (12);
# one straight steep stair climbs the snowy shoulder of the crag (12); from its head an iron
# bridge spans the West Chasm to the Citadel's main gate stair (13). No switchbacks.
PINCH_LEDGE = [(1137, 1441, 386), (1095, 1482, 393), (1040, 1465, 394), (990, 1461, 395),
               (945, 1458, 396), (912, 1446, 397), (888, 1440, 398), (876, 1450, 398),
               (876, 1472, 399), (886, 1496, 400), (897, 1508, 400)]
NORTH_LEDGE = [(950, 1528, 400), (958, 1533, 400)]
ASCENT = [(958, 1533, 400), (982, 1660, 497)]          # the Chasm Ascent (12), about 37 degrees, 97 m up
CHASM_HEAD = dict(c=(988, 1664), size=(22, 18), z=497)  # landing at the stair head, the bridge's west end
CHASM_BRIDGE = [(996, 1660, 497), (1031, 1628, 497)]   # iron truss bridge (13)
GATE_STAIR = [(1031, 1628, 497), (1048, 1620, 505)]    # broad flight up to the main gate (13)
WEST_CHASM = [(1012, 1545, 400, 4, 5.0), (1012, 1600, 330, 7, 6.0), (1010, 1650, 320, 8, 6.0),
              (1005, 1700, 340, 7, 5.0), (995, 1750, 380, 5, 4.0)]   # (x, y, floor z, half width, wall tan)
LAKE = dict(c=(1060, 265), r=(440, 195), z=45, depth=26, bay=dict(c=(1190, 60), r=(150, 100)))   # bay: 01
STACK = dict(c=(1150, 335), r=(18, 14), top=112)
FENS = dict(x0=1560, y1=470)
MOOR_KNOLL = dict(c=(1865, 840), h=67, r=150)

# Pads and tiers. The village is a terraced hillside between the river ravine (south), the
# West Ridge foot (west), the East Chasm rim (east) and the slot gorge (north).
VILLAGE_TIERS = [  # (south edge y, z)
    (840, 168), (915, 208), (990, 250), (1065, 288), (1140, 300),
    (1215, 318), (1290, 345), (1365, 385),    # concave above T4: each tier shows above the last (00b)
]
VILLAGE_X = (875, 1172)       # west / east limits at the tier platforms (east = chasm rim)
# Grand Stair: the main street from the lookout on T4 (concept 00b's viewpoint) straight up the
# tiers toward the Citadel, kept clear of houses, with the Village Square east of its foot.
GRAND_STAIR = ((1036, 1040), (1092, 1452))
LOOKOUT = dict(c=(1126, 1090), z=313.3)   # bastion on the chasm rim, where concept 00b is seen from
VILLAGE_TOP = 1455            # north edge of the upper tier at the gorge rim
PINCH = dict(c=(990, 1458), z=395)    # the Pinch ledge lantern (checkpoint)
CITADEL = dict(c=(1105, 1595), size=(150, 84), z=505)
# Crag Ward (00b): two rock ledges on the crag's south-west face just under the Citadel rim, built
# up with tall narrow houses, so the town seems to climb right up to the Citadel's foot.
# Roofs stay under the SW balcony deck (504) so view 14 looks out over them.
# Ledge houses (10): two tall houses on pads at the start of the Pinch ledge, on the walker's left,
# where the top terrace ends; the Pinch wall takes over west of them (11). (x, y, width, storeys)
LEDGE_HOUSES = [(1078, 1467, 9, 3), (1067, 1463, 8, 4)]
LEDGE_HOUSE_Z = 393.5
CRAG_WARD = [dict(x=(998, 1072), y=(1538, 1546), z=470), dict(x=(992, 1078), y=(1547, 1554), z=484)]
SPIRE = dict(c=(1128, 1668), r=60, top=880)
GATE = dict(c=(1012, 705), z=150)
BLUFF = dict(c=(1365, 545), r=(165, 92), z=70)
GROVE = dict(c=(320, 1000), r=100, z=240)
RIBS = dict(c=(1690, 775), along=(0.78, 0.63), length=300, width=90, height=66)   # 03, right of the path

# Mountains drawn as crest polylines: (x, y, crest z). Each ridge: points, flank tan, crag.
RIDGES = [
    # West Ridge above the village (00b left, 14 right): forested slopes rising away from the village.
    dict(pts=[(470, 520, 230), (550, 760, 290), (600, 1000, 340), (630, 1250, 470),
              (620, 1480, 615), (590, 1680, 725), (540, 1950, 720)], tan=0.8, crag=0.9),
    # East Rim: a sloping shelf above the East Chasm, below the village's mid tiers (00b right).
    dict(pts=[(1300, 900, 215), (1310, 1150, 245), (1300, 1400, 300), (1260, 1600, 430)],
         tan=0.55, crag=0.6),
    # East Ridge further out (00b far right, 14 left).
    dict(pts=[(1560, 1180, 500), (1530, 1250, 560), (1510, 1420, 650), (1450, 1650, 700),
              (1380, 1850, 720)], tan=1.4, crag=1.0),
    # North massif behind the Citadel, low enough for the twin peaks to show over it.
    dict(pts=[(420, 2050, 720), (760, 1930, 640), (1000, 1900, 610), (1250, 1880, 660),
              (1500, 1960, 700), (1800, 2100, 760)], tan=0.95, crag=1.0),
    # Valley Mouth walls (05): cliffs both sides of the gorge.
    dict(pts=[(860, 560, 250), (880, 700, 265), (870, 820, 265)], tan=1.6, crag=1.2),
    dict(pts=[(1075, 520, 150), (1085, 590, 195), (1100, 700, 212), (1120, 800, 228)], tan=1.6, crag=1.2),
    # Vista: the twin-pronged Cloven Tooth beyond the north edge, and its range.
    dict(pts=[(300, 2700, 1050), (700, 2780, 1180), (1200, 2830, 1150), (1700, 2700, 1100)],
         tan=0.75, crag=1.0),
    dict(pts=[(-600, 2600, 1100), (0, 2900, 1250), (300, 3300, 1300)], tan=0.6, crag=1.0),
    dict(pts=[(1800, 2500, 1050), (2400, 2800, 1250), (3000, 3300, 1200)], tan=1.0, crag=1.0),
    # Vista west (01 left, snowy range) and east (00b far right).
    dict(pts=[(-400, 1600, 1100), (-200, 2300, 1150)],
         tan=1.0, crag=1.0),
    dict(pts=[(2900, 700, 950), (2900, 1300, 1150), (2650, 2100, 1150)], tan=1.15, crag=1.0),
    # South Wood: a forested ridge beyond the lake's south fens (03 far hills, 14 middle distance).
    dict(pts=[(-200, -650, 270), (400, -780, 340), (1000, -820, 370), (1600, -740, 330), (2100, -560, 300)],
         tan=1.2, crag=0.35),
    # Vista south: rounded highlands beyond the lake (03, 01).
    dict(pts=[(150, -1750, 700), (900, -1800, 760), (1500, -2200, 900)],
         tan=1.0, crag=0.35),
    # The Warden's west ridge: the jagged line of peaks right of the horn in concept 14, behind the
    # Long Water (each point placed on its bearing and height from the 14 balcony).
    dict(pts=[(330, -1380, 800), (21, -1377, 724), (-322, -1454, 838), (-726, -1585, 1160),
              (-1300, -2100, 1150), (-1762, -2589, 1249), (-2390, -2747, 1040), (-3000, -2900, 850)],
         tan=1.8, crag=1.0),
    # The Warden's Shoulder: the great dark massif left of the horn in 14, its top in the cloud.
    dict(pts=[(1750, -2900, 1500), (1300, -2450, 1950), (950, -2150, 1500)], tan=1.6, crag=1.0),
    # far ranges beyond it, right of centre in 14 (kept lower than 14 shows them: 03 sees them too)
    dict(pts=[(-3000, -3700, 900), (-3700, -3600, 1050), (-4700, -3250, 1150), (-5400, -3200, 950)],
         tan=1.0, crag=1.0),
]
TWIN_PEAKS = [(600, 2760, 1560, 170), (770, 2800, 1510, 150)]   # x, y, top, base radius of the horn
# The Warden: the great pointed horn south-west beyond the map, centre of concept 14's view from
# the Citadel balcony; Long Water: the vista lake receding past it (14, right of centre).
HORNS = TWIN_PEAKS + [(519, -1406, 1350, 420)]
LONG_WATER = dict(c=(-1150, -1150), r=(560, 150), axis=(-0.63, -0.78), z=58)

# Camera points for the concept views (used by the preview and by Unreal captures).
# name: (eye x, y, z), (look-at x, y, z), horizontal fov
VIEWS = {   # level cameras with a vertical lens shift (the paintings keep verticals parallel)
    "00b": dict(eye=(1056, 1174, 347.0), yaw=97.5, pitch=0.0, fov=91.1, shift=0.157),   # overview, 47 m over the T5 street (fitted to the Citadel and the twin peaks)
    "05": dict(eye=(998, 540, None), yaw=93.9, pitch=0.0, fov=61.0, shift=0.070),
    "11": dict(eye=(1094, 1484.5, 394.7), yaw=182.0, pitch=0.0, fov=68.4, shift=-0.005),
    "02": dict(eye=(1900, 600, 72.0), yaw=166.0, pitch=0.0, fov=80.0, shift=-0.047),  # east end of the moor looking west: ribs and valley wall right, far peak ahead
    "04": dict(eye=(1041, 500, 155.5), yaw=101.8, pitch=0.0, fov=90.0, shift=-0.011),  # approach road, the gate ahead (fit04.py)
    "06": dict(eye=(1011, 708, 151.8), yaw=98.0, pitch=0.0, fov=84.4, shift=0.157),   # Outer Gate passage, up the bridge street (fit06.py)
    "08": dict(eye=(1023, 1084, 290.0), yaw=60.8, pitch=0.0, fov=100.0, shift=0.026),  # Outpost Lane, west gate right (fit08.py)
    "15": dict(eye=(1138.5, 1560, 508.5), yaw=0.0, pitch=0.0, fov=85.0, shift=-0.015),  # cloister walk east to the Throne Hall doors
    "10": dict(eye=(1089, 1481, 395.0), yaw=185.9, pitch=0.0, fov=90.6, shift=-0.037),  # ledge start, houses left (fit10.py)
    "12": dict(eye=(903, 1449, 399.2), yaw=53.2, pitch=0.0, fov=100.0, shift=0.099),  # ledge end, tower ahead-left, stair ahead (fit12.py)
    "13": dict(eye=(984, 1654, 505.0), yaw=-20.0, pitch=0.0, fov=80.0, shift=0.03),  # chasm head, bridge runs off to the gate
    "14": dict(eye=(1041, 1551, 509.0), yaw=-104.0, pitch=0.0, fov=85.0, shift=-0.061),  # SW balcony
    "03": dict(eye=(1850, 827, None), yaw=-134.4, pitch=0.0, fov=90.0, shift=-0.148),
    "01": dict(eye=(1272, -38, 48.3), yaw=95.6, pitch=0.0, fov=76.8, shift=-0.019),
    "07": dict(eye=(1055, 1039.5, None), yaw=7.0, pitch=0.0, fov=75.0, shift=0.095),   # T3 street, east to its gate
    "09": dict(eye=(1042, 1080, None), yaw=103.8, pitch=0.0, fov=90.0, shift=0.0625),  # Bonfire Outpost court
}


# ------------------------------------------------------------------ height

def segments(px, py, pts):
    """Yield (d, t, along, k) per segment, for continuous min/max blends."""
    acc = 0.0
    for k in range(len(pts) - 1):
        ax, ay = pts[k][:2]
        bx, by = pts[k + 1][:2]
        dx, dy = bx - ax, by - ay
        L = float(np.hypot(dx, dy))
        t = np.clip(((px - ax) * dx + (py - ay) * dy) / (L * L), 0, 1)
        yield np.hypot(px - ax - t * dx, py - ay - t * dy), t, acc + t * L, k
        acc += L


def _ridge_height(x, y):
    h = np.full(np.shape(x), -1e4)
    for n, r in enumerate(RIDGES):
        pts = r["pts"]
        jag = 1 + 0.35 * fbm(x, y, 210, 3, 720 + n)
        for d, t, along, k in segments(x, y, pts):
            crest = pts[k][2] + (pts[k + 1][2] - pts[k][2]) * t
            crest = crest + 55 * fbm(along, n * 97.0, 260, 3, 700 + n)
            h = np.maximum(h, crest - d * r["tan"] * jag)
    return h


def _peaks(x, y):
    h = np.full(np.shape(x), -1e4)
    for k, (cx, cy, top, rad) in enumerate(HORNS):
        ang = np.arctan2(y - cy, x - cx)
        r = np.hypot(x - cx, y - cy) * (1 + 0.22 * np.sin(3 * ang + k) + 0.18 * fbm(x, y, 70, 3, 900 + k))
        # a horn: very steep near the top, flaring into buttresses
        horn = np.where(r < rad, top - 2.6 * r, top - 2.6 * rad - 1.1 * (r - rad))
        horn = horn + 40 * ridged(x, y, 90, 4, 910 + k) * smooth((top - horn) / 200)
        h = np.maximum(h, horn)
    return h


# Far ranges: the mountains on every horizon, 3.5 km and more from the map centre. Peak height by
# bearing from the centre (degrees, 0 = east, 90 = north): high alps north and east (00b, 07, 05),
# layered ranges south (14), low hills west and south-west (03's horizon).
FAR_BEARING = [-180, -135, -90, -45, 0, 45, 90, 135, 180]
FAR_PEAK = [650, 800, 1500, 1700, 2000, 2300, 2600, 1500, 650]


def far_ranges(x, y):
    dx, dy = x - 1000, y - 1000
    r = np.hypot(dx, dy)
    amp = np.interp(np.degrees(np.arctan2(dy, dx)), FAR_BEARING, FAR_PEAK)
    ramp = smooth((r - 3500) / 3000)
    wx = 600 * fbm(x, y, 5000, 2, 41)
    m = ridged(x + wx, y - wx, 2200, 5, 43) ** 1.6
    return amp * ramp * (0.08 + 0.92 * m)


def base_height(x, y):
    """Mountains, valleys and vista before the river and the built features."""
    wx = 90 * fbm(x, y, 700, 3, 11)
    wy = 90 * fbm(x, y, 700, 3, 12)
    crag = ridged(x + wx, y + wy, 420, 6, 13)            # 0..1
    detail = fbm(x, y, 60, 4, 14)
    # Low land: valley floors, moors, lake shore. Gentle and rolling.
    low = 60 + 30 * fbm(x, y, 900, 3, 15)
    # moors east of the valley mouth (03): rolling 130-280
    moor_w = smooth((x - 1180) / 160) * smooth((y - 380) / 120) * smooth((1250 - y) / 220)
    moor = np.interp(y, [420, 560, 700, 850, 1000, 1250], [50, 55, 72, 122, 175, 235])   # low towards the lake (03 sees it)
    # Moor Knoll: the rise the moor path comes over (03 looks down from it to the lake and the ribs)
    kx, ky = MOOR_KNOLL["c"]
    moor = moor + MOOR_KNOLL["h"] * np.exp(-((x - kx) ** 2 + (y - ky) ** 2) / MOOR_KNOLL["r"] ** 2)
    rough_m = mix(0.35, 1.0, smooth((y - 640) / 160))            # the lower moor is flat, boggy ground
    low = mix(low, moor + rough_m * (35 * fbm(x, y, 380, 4, 16) + 14 * fbm(x, y, 120, 3, 17)), moor_w)
    # fens south-east: flat peat, 1-12 m
    fen_w = smooth((x - FENS["x0"]) / 140) * smooth((FENS["y1"] - y) / 120)
    low = mix(low, 48 + 4 * fbm(x, y, 90, 3, 18), fen_w)       # peat at the lake's level
    # south peat fen along the lake's south shore (01's foreground)
    sfen = smooth((x - 880) / 120) * smooth((1750 - x) / 120) * smooth((150 - y) / 60) * smooth((y + 260) / 80)
    low = mix(low, 45.9 + 1.4 * fbm(x, y, 45, 3, 23), sfen)    # peat hags and pools
    # boreal valley west (the tributary): 120-260
    west_w = smooth((760 - x) / 200) * smooth((y - 300) / 200)
    low = mix(low, 120 + 0.12 * np.clip(y - 300, 0, 1700) + 40 * fbm(x, y, 300, 3, 19), west_w)
    # valley floor north of the gate rising to the village
    h = low
    r = _ridge_height(x, y)
    rr = r + (40 + 120 * smooth((r - 300) / 600)) * (crag - 0.45) * 1.0
    h = np.maximum(h, rr)
    h = np.maximum(h, _peaks(x, y))
    h = np.maximum(h, far_ranges(x, y))
    h = h + (2.5 + 9 * smooth((h - 250) / 400)) * detail
    return h


def long_water(x, y, h):
    lx, ly = LONG_WATER["c"]
    ux, uy = LONG_WATER["axis"]
    s = (x - lx) * ux + (y - ly) * uy
    q = -(x - lx) * uy + (y - ly) * ux
    e = np.hypot(s / LONG_WATER["r"][0], q / LONG_WATER["r"][1])
    bed = np.where(e < 1, LONG_WATER["z"] - 15, LONG_WATER["z"] + 2 + (e - 1) * LONG_WATER["r"][1] * 3.0)
    return np.minimum(h, bed)


def lake_and_shore(x, y, h):
    cx, cy = LAKE["c"]
    rx, ry = LAKE["r"]
    e = np.hypot((x - cx) / rx, (y - cy) / ry)
    bx_, by_ = LAKE["bay"]["c"]
    e = np.minimum(e, np.hypot((x - bx_) / LAKE["bay"]["r"][0], (y - by_) / LAKE["bay"]["r"][1]))
    e = e * (1 + 0.06 * fbm(x, y, 160, 3, 40))
    bed = LAKE["z"] - LAKE["depth"] * smooth((1 - e) / 0.6)
    # steep wooded banks north and west; the south shore and the east are low fen and shingle (01)
    flat = np.maximum(smooth((cy - y) / 90), smooth((x - cx - 150) / 150))
    shore = LAKE["z"] + 1.0 + np.maximum(e - 1, 0) * mix(380, 45, flat)
    reach = mix(0.5, 1.3, flat)
    h = np.where(e < 1, np.minimum(h, bed), np.minimum(h, np.maximum(shore, mix(shore, h, smooth((e - 1.0) / reach)))))
    # sea stack: jagged, near-vertical basalt island
    sx, sy = STACK["c"]
    a = np.arctan2(y - sy, x - sx)
    rs = np.hypot((x - sx) / STACK["r"][0], (y - sy) / STACK["r"][1]) * (1 + 0.25 * np.sin(5 * a) + 0.2 * fbm(x, y, 8, 3, 41))
    stack = STACK["top"] - 30 * rs ** 3 + 6 * fbm(x, y, 6, 3, 42)
    stack = np.where(rs < 1.25, stack, LAKE["z"] - 30)
    h = np.maximum(h, stack)
    # Lakehead Bluff: flat-topped headland, cliff to the lake
    bx, by = BLUFF["c"]
    rb = np.hypot((x - bx) / BLUFF["r"][0], (y - by) / BLUFF["r"][1]) * (1 + 0.12 * fbm(x, y, 70, 3, 43))
    top = BLUFF["z"] + 3 * fbm(x, y, 40, 3, 44) - 6 * smooth((rb - 0.6) / 0.4)
    cliff = mix(top, LAKE["z"] - 3, smooth((rb - 1.0) / 0.12))
    h = np.where(rb < 1.12, np.maximum(cliff, np.where(rb < 1.0, top, cliff)), h)
    return h


def river_cut(x, y, h):
    cut = np.full(np.shape(x), 1e4)
    dmin = np.full(np.shape(x), 1e4)
    rough = 1 + 0.25 * fbm(x, y, 25, 3, 51)
    for chan in (RIVER, CLEFT, TRIB):
        for d, t, along, k in segments(x, y, chan):
            p, q = chan[k], chan[k + 1]
            bed = p[2] + (q[2] - p[2]) * t
            w = (p[3] + (q[3] - p[3]) * t) * (1 + 0.25 * fbm(along, 3.0, 60, 2, 50))
            kk = p[4] + (q[4] - p[4]) * t
            e = np.maximum(d - w, 0)
            wall = bed + e * kk * rough + (e / 45) ** 2 * 30      # steepens with distance: no far creases
            floor = bed + 0.8 * fbm(x, y, 12, 2, 52) * smooth(d / w)
            cut = np.minimum(cut, np.where(d < w, floor, wall))
            dmin = np.minimum(dmin, d)
    # the gorge-head bowl under the falls
    bx, by = BOWL["c"]
    rb = np.hypot(x - bx, y - by) * (1 + 0.12 * fbm(x, y, 18, 3, 53))
    cut = np.minimum(cut, BOWL["z"] + np.maximum(rb - BOWL["r"], 0) * 9 * rough)
    # High Glacial Tarn in its cirque under the north massif
    tx, ty = TARN["c"]
    et = np.hypot((x - tx) / TARN["r"][0], (y - ty) / TARN["r"][1])
    tarn = np.where(et < 1, TARN["z"] - 12 * smooth((1 - et) / 0.6), TARN["z"] + 1 + np.maximum(et - 1, 0) ** 1.6 * 90)
    cut = np.minimum(cut, tarn)
    return np.minimum(h, cut), dmin, None


def riser_y(i, x):
    """South foot of the rock riser up to tier i (1..7) at x; it wanders +-12 m about the tier line.
    The riser climbs over the next 7 m, so tier i's flat starts at riser_y(i, x) + 7."""
    ys = VILLAGE_TIERS[i][0]
    xa = np.asarray(x, dtype=float)
    r = ys - 12 * fbm(xa, np.full(xa.shape, float(ys)), 55, 3, 60)
    return float(r) if np.ndim(r) == 0 else r


def village(x, y, h):
    """Terraced hillside: tier platforms with rock risers, rising north to the gorge rim."""
    x0, x1 = VILLAGE_X
    edge = 12 * fbm(x, y, 55, 3, 60)
    zt = np.full(np.shape(x), float(VILLAGE_TIERS[0][1]))
    for i, ((ys, z), (ys2, z2)) in enumerate(zip(VILLAGE_TIERS, VILLAGE_TIERS[1:]), start=1):
        step = smooth((y - riser_y(i, x)) / 7.0)            # 7 m riser = near-vertical rock
        zt = zt + (z2 - z) * step
    zt = zt + 0.004 * (x - 1020) + 1.0 * fbm(x, y, 30, 2, 61)   # slight cross fall, no billiard tables
    # Village footprint with irregular west edge (climbs into the ridge) and east chasm rim.
    # east edge: the East Chasm centreline, so the chasm wall is the village's east rim
    ry = np.array([p[1] for p in CHASM])[::-1]
    rx = np.array([p[0] for p in CHASM])[::-1]
    east = np.interp(y, ry, rx) + 25
    inside_x = smooth((x - x0 + edge * 1.5) / 25) * smooth((east - x) / 6)
    inside_y = smooth((y - VILLAGE_TIERS[0][0] + 22) / 18) * smooth((VILLAGE_TOP - y + edge) / 10)
    m = inside_x * inside_y
    return mix(h, zt, m), m


def pinch_and_citadel(x, y, h):
    # Citadel shelf: flat, with a sheer face to the gorge.
    # the West Chasm between the crag's west shoulder and the Citadel shelf (13), cut before the
    # shelf is laid so the shelf keeps its sheer west face
    for d, t, along, k in segments(x, y, WEST_CHASM):
        p, q = WEST_CHASM[k], WEST_CHASM[k + 1]
        bed = p[2] + (q[2] - p[2]) * t
        w = p[3] + (q[3] - p[3]) * t
        e = np.maximum(d - w, 0)
        h = np.minimum(h, bed + 1.5 * fbm(x, y, 10, 2, 54) + e * (p[4] + (q[4] - p[4]) * t) * (1 + 0.3 * fbm(x, y, 20, 3, 55)))
    cx, cy = CITADEL["c"]
    sx, sy = CITADEL["size"]
    q = np.maximum(np.abs(x - cx) / (sx / 2), np.abs(y - cy) / (sy / 2))
    q = q * (1 + 0.05 * fbm(x, y, 30, 2, 71))
    h = np.where(q < 1.0, CITADEL["z"], mix(CITADEL["z"], h, smooth((q - 1.0) / 0.06)))
    # 00b: the crag under the Citadel is rugged rock, not a smooth wall: below the shelf rim its
    # flanks fall at 60-75 degrees, broken into ribs and buttresses (spurs fall slower than gullies)
    dist = np.maximum(q - 1.0, 0) * min(sx, sy) / 2
    rib = ridged(x, y, 22, 3, 78)
    crag = CITADEL["z"] - 1.0 - dist * (1.6 + 2.4 * (1 - rib)) - 6 * fbm(x, y, 14, 3, 79) * smooth(dist / 6)
    h = np.where(q >= 1.0, np.maximum(h, np.minimum(crag, CITADEL["z"] - 0.5)), h)
    # The spire: a basalt column with fluted sides, rising far above the Citadel.
    spx, spy = SPIRE["c"]
    a = np.arctan2(y - spy, x - spx)
    r = np.hypot(x - spx, y - spy) / SPIRE["r"] * (1 + 0.14 * np.sin(7 * a) + 0.1 * np.sin(3 * a + 1)
                                                   + 0.12 * fbm(x, y, 18, 3, 72))
    col = SPIRE["top"] - 120 * r ** 3 - 25 * r + 10 * fbm(x, y, 9, 3, 73) + 30 * ridged(x, y, 40, 3, 74)
    col = np.where(r < 1, col, mix(col, -1e4, smooth((r - 1) / 0.12)))
    h = np.maximum(h, col)
    return h


def east_shelf(x, y, h):
    """The East Chasm's far rim stays below the village lookout (00b: we look down into the chasm
    and across to a forested rim), rising north toward the Citadel crag and east to the ridge."""
    # 00b: past the gorge the far rim rises to about the upper village's height, forested
    shelf = np.interp(y, [880, 1050, 1150, 1250, 1350, 1450, 1560], [205, 250, 300, 345, 368, 390, 430])
    shelf = shelf + np.maximum(x - 1200, 0) * 0.35 + 8 * fbm(x, y, 70, 3, 77)
    # only the strip beside the chasm: further east the moor and the East Ridge take over (02, 01
    # see open moor and hills there, not a mesa)
    m = smooth((x - 1125) / 15) * smooth((1480 - x) / 140) * smooth((1560 - y) / 40) * smooth((y - 840) / 40)
    return mix(h, shelf, m)


def ribs(x, y, h):
    cx, cy = RIBS["c"]
    ux, uy = RIBS["along"]
    s = (x - cx) * ux + (y - cy) * uy          # along the rib field
    t = -(x - cx) * uy + (y - cy) * ux         # across
    inside = smooth((RIBS["length"] / 2 - np.abs(s)) / 60) * smooth((RIBS["width"] / 2 - np.abs(t)) / 40)
    # tilted slabs: sawtooth across, broken along
    rows = t / 26 + 0.5 * fbm(x, y, 40, 2, 80)
    saw = rows - np.floor(rows)
    broken = smooth((fbm(x, y, 34, 3, 81) + 0.15) / 0.3)
    slab = RIBS["height"] * saw ** 1.5 * broken
    return h + slab * inside


def grove(x, y, h):
    gx, gy = GROVE["c"]
    g = np.hypot(x - gx, y - gy)
    return mix(h, GROVE["z"] + 3 * fbm(x, y, 40, 2, 90), smooth((GROVE["r"] - g) / 45))


def gate_area(x, y, h):
    """Valley Mouth: the road shelf east of the river, the gate, and the approach road south."""
    gx, gy = GATE["c"]
    road_x = gx + np.interp(y, [500, 540, 700, 760], [20, 0, 0, 0])
    road = np.abs(x - road_x) < 22
    # the approach crests where concept 05 is taken (y 540) and runs steadily down to the gate, so
    # the whole road and the gate's foot are in sight
    zroad = np.interp(y, [450, 500, 540, 705, 760], [144, 151, 153.8, 150, 152])
    m = smooth((26 - np.abs(x - road_x)) / 10) * smooth((y - 492) / 12) * smooth((775 - y) / 12)
    h = mix(h, zroad + 0.5 * fbm(x, y, 12, 2, 95), m)
    # east of the road the valley wall stands up as a sheer rock face, not a ramp (05 right)
    foot = road_x + 25 + 3 * fbm(x, y, 40, 2, 96)
    ztop = np.interp(y, [530, 580, 640, 720], [175, 205, 214, 216])   # under 03's skyline
    wall = zroad + (ztop - zroad + 6 * fbm(x, y, 18, 3, 97)) * smooth((x - foot) / 9)
    fade = smooth((y - 535) / 25) * smooth((735 - y) / 15) * smooth((1092 - x) / 14)
    h = np.maximum(h, mix(h, wall, fade))
    # no rock fin between the road and the river gorge: the road edge drops straight into it (05)
    rx = np.interp(y, [520, 600, 660, 710, 760, 800], [950, 945, 952, 955, 950, 962])
    m2 = smooth((x - rx - 4) / 8) * (x < road_x) * smooth((y - 530) / 30) * smooth((760 - y) / 12)
    return mix(h, np.minimum(h, zroad - 1), m2)


# The approach road: from the moor (the PlayerStart, where travellers arrive) down past the lake
# head and up along the valley wall's south foot to the gate road's crest. (x, y, road z)
APPROACH = [(1660, 770, 100), (1580, 735, 84), (1490, 700, 74), (1400, 672, 80), (1310, 645, 86),
            (1255, 600, 84), (1215, 560, 93), (1170, 535, 108), (1125, 522, 124), (1080, 512, 139),
            (1032, 505, 151), (1022, 525, 153)]


def approach_road(x, y, h):
    best_d = np.full(np.shape(x), 1e9)
    best_z = np.zeros(np.shape(x))
    for d, t, along, k in segments(x, y, APPROACH):
        (ax, ay, az), (bx, by, bz) = APPROACH[k], APPROACH[k + 1]
        z = az + (bz - az) * t
        closer = d < best_d
        best_d = np.where(closer, d, best_d)
        best_z = np.where(closer, z, best_z)
    shoulder = np.minimum(6 + 0.8 * np.abs(best_z - h), 30)   # banks of 50 degrees or more, cut or fill
    return mix(h, best_z + 0.3 * fbm(x, y, 10, 2, 98), smooth((4 + shoulder - best_d) / shoulder))


def height(x, y):
    x = np.asarray(x, float)
    y = np.asarray(y, float)
    h = base_height(x, y)
    h = lake_and_shore(x, y, h)
    h = long_water(x, y, h)
    h = ribs(x, y, h)
    h = east_shelf(x, y, h)
    h, vm = village(x, y, h)
    h = gate_area(x, y, h)
    h = approach_road(x, y, h)
    h = pinch_and_citadel(x, y, h)
    h, d, bed = river_cut(x, y, h)
    h = gorge_head(x, y, h)
    return np.clip(h, 0, 3000)   # the playable heightmap is clipped to 0..1100 m where it is baked


def gorge_head(x, y, h):
    """Tower rock pinnacle and the walkways carved into the gorge walls (cut and fill)."""
    tx, ty = TOWER_ROCK["c"]
    a = np.arctan2(y - ty, x - tx)
    r = np.hypot(x - tx, y - ty) / TOWER_ROCK["r"] * (1 + 0.12 * np.sin(5 * a) + 0.1 * fbm(x, y, 8, 2, 75))
    rock = np.where(r < 1, TOWER_ROCK["z"], TOWER_ROCK["z"] - (r - 1) * 160)
    h = np.maximum(h, rock)
    for L in CRAG_WARD:   # after the river cut, so the slot wall keeps the ledges
        inx = smooth((x - L["x"][0]) / 3) * smooth((L["x"][1] - x) / 3)
        iny = smooth((y - L["y"][0]) / 1.5) * smooth((L["y"][1] - y) / 1.5)
        h = np.where(inx * iny > 0.5, L["z"], h)
    # Pinch wall (11): rock climbs from the ledge's inner (south) edge, so the ledge is cut into a cliff
    # with the wall on the walker's left, and the top tier's houses are out of sight below it.
    wall = np.full(np.shape(x), np.inf)
    dmin = polyline(x, y, PINCH_LEDGE[1:7])[0]
    for d, t, along, k in segments(x, y, PINCH_LEDGE[1:7]):
        (ax, ay), (bx, by) = PINCH_LEDGE[1 + k][:2], PINCH_LEDGE[2 + k][:2]
        # the nearest segment decides the side, else far segments' extended lines leak rock north
        inner = ((bx - ax) * (y - ay) - (by - ay) * (x - ax) > 0) & (d <= dmin + 1e-6)
        rise = PINCH["z"] + (d - 4.0) * 5 * (1 + 0.3 * fbm(x, y, 9, 2, 81))
        wall = np.where(inner, np.minimum(wall, rise), wall)
    m = smooth((x - 940) / 10) * smooth((1060 - x) / 6) * smooth((y - 1438) / 5)
    wall = np.where(np.isfinite(wall), np.minimum(wall, 433 + 5 * fbm(x, y, 16, 3, 82)), -1e4)
    h = np.where(wall > h, h + (wall - h) * m, h)
    # one solid block at ledge level for the ledge houses, filling the hollow between the ledge and T8
    edge = 1465 + (x - 1040) * 17 / 55 - 1.0   # up to the ledge path (segment (1095, 1482)-(1040, 1465))
    h = np.where((x > 1058) & (x < 1092) & (y > 1442) & (y < edge), np.maximum(h, LEDGE_HOUSE_Z), h)
    hx, hy = CHASM_HEAD["c"]
    q = np.maximum(np.abs(x - hx) / (CHASM_HEAD["size"][0] / 2), np.abs(y - hy) / (CHASM_HEAD["size"][1] / 2))
    h = np.where(q < 1.0, CHASM_HEAD["z"], np.where(q < 1.6, np.maximum(h, CHASM_HEAD["z"] - (q - 1.0) * 40), h))
    for path, half, drop in ((PINCH_LEDGE, 2.6, -1), (NORTH_LEDGE, 2.6, -1), (ASCENT, 2.6, 0), (GATE_STAIR, 4.0, 0)):
        for d, t, along, k in segments(x, y, path):
            (ax, ay, az), (bx, by, bz) = path[k], path[k + 1]
            z = az + (bz - az) * t
            h = np.where(d < half, z, h)
            if drop:   # the drop side falls away: no rock lip between the walkway and the gorge
                L = np.hypot(bx - ax, by - ay)
                side = ((bx - ax) * (y - ay) - (by - ay) * (x - ax)) / L * drop   # > 0 on the drop side
                lip = (side > half) & (side < half + 10) & (t > 0) & (t < 1)
                h = np.where(lip, np.minimum(h, z - 0.4 - (side - half) * 4), h)
    return h


def playable(n=2017, rows=128):
    """The 2 km heightmap, north-up rows (row 0 = y 2000)."""
    xs = np.linspace(0, 2000, n)
    out = np.empty((n, n))
    for r in range(0, n, rows):
        ys = 2000 - xs[r:r + rows]
        X, Y = np.meshgrid(xs, ys)
        out[r:r + rows] = height(X, Y)
    return out
