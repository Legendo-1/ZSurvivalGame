"""Gate 2 greybox layout for Biome 1, in design metres (X east, Y north, Z up, SW origin).

One source of truth for the terrain stamp (stamp_routes.py, Blender's Python) and the
editor build (gate2_editor.py, Unreal's Python). Plain Python only: no numpy, no unreal.
UE centimetres = (100*(X-1000), 100*(1000-Y), 100*Z).
"""
import math

# Protected areas: never written by the stamp.
PAD_CORES = [  # name, cx, cy, width (X), depth (Y), z
    ("Crown Spire", 1060, 1620, 140, 90, 780),
    ("Canyon Pinch", 950, 1340, 22, 60, 420),
    ("Moraine lower", 920, 915, 320, 90, 185),
    ("Moraine middle", 920, 1020, 320, 90, 210),
    ("Moraine upper", 920, 1125, 320, 90, 235),
    ("Valley Mouth", 940, 740, 60, 40, 140),
    ("Lakehead Bluff", 1140, 520, 250, 180, 95),
]
# Valley Artery / Weeping Chasm / Upper Gorge centreline (y, x) from generate_terrain.MAIN.
RIVER = [(1020, 1110), (1174, 1112), (1280, 950), (1340, 914), (1393, 911), (1404, 910),
         (1414, 906), (1540, 841), (1595, 805), (1635, 800)]
RIVER_KEEP_OUT = 14.0  # m either side of the centreline: bed plus banks

# Stamped routes. Each point: (x, y, z or None = terrain, landing). Landings are 10 m flat
# discs; ramps run between landing edges. Half-width in metres.
ROUTES = {
    "A": dict(half_width=2.5, points=[
        (858, 1166, 235, False),   # on the upper terrace, flat lead-in across its north edge
        (858, 1172, 235, False),
        (775, 1210, 280, True),
        (855, 1229, 316, True),
        (775, 1255, 353, True),
        (872, 1264, 397, False),   # rock cut through the end of the west gorge wall
        (884, 1270, 400, False),   # ledge on the inside of the gorge
        (891, 1300, 410, False),
        (889, 1340, 418, False),
        (890, 1362, 420, True),    # bridge abutment
    ]),
    "B": dict(half_width=2.5, points=[
        (1035, 1328, 420, True),   # causeway landing
        (1150, 1385, 484, True),
        (1060, 1468, 542, True),   # Spire Foot shelf
        (1195, 1478, 571, True),
        (1285, 1515, 616, True),
        (1210, 1568, 656, True),
        (1292, 1585, 696, True),   # east shoulder landing
        (1288.5, 1577.5, 696, True),   # flat landing under the south viaduct head platform
    ]),
    "W": dict(half_width=1.75, points=[  # Spire Foot shelf -> Pinch winch top
        (1060, 1468, 542, True),
        (1000, 1430, 530, False),
        (990, 1400, 526, False),
        (988, 1376, 518, True),
    ]),
}
HAIRPIN_SPLIT = 4.0  # m: a hairpin corner becomes two landings 8 m apart, so the legs never overlap


def route_points(name):
    """Route points with hairpin corners (turn > 100 deg) split into two landings."""
    pts = ROUTES[name]["points"]
    out = [pts[0]]
    for prev, cur, nxt in zip(pts, pts[1:], pts[2:]):
        x, y, z, land = cur
        ux, uy = x - prev[0], y - prev[1]; n = math.hypot(ux, uy); ux, uy = ux / n, uy / n
        vx, vy = nxt[0] - x, nxt[1] - y; n = math.hypot(vx, vy); vx, vy = vx / n, vy / n
        turn = math.degrees(math.acos(max(-1, min(1, ux * vx + uy * vy))))
        if land and turn > 100:
            px, py = ux + vx, uy + vy; n = math.hypot(px, py) or 1; px, py = px / n, py / n
            out.append((x - px * HAIRPIN_SPLIT, y - py * HAIRPIN_SPLIT, z, True))
            out.append((x + px * HAIRPIN_SPLIT, y + py * HAIRPIN_SPLIT, z, True))
        else:
            out.append(cur)
    out.append(pts[-1])
    return out


BANK_TAN = 2.0      # cut and fill banks at ~63 degrees (greybox retaining walls / rock faces)
BANK_REACH = 30.0   # m beyond the path edge


def to_ue(x, y, z):
    return (100.0 * (x - 1000), 100.0 * (1000 - y), 100.0 * z)


# ---------------------------------------------------------------- greybox boxes
# Box: dict(name, folder, c=(x, y), z=(bottom, top) or "ground" bottom, size=(sx, sy),
#           yaw=deg CCW from east in design space, always=bool (not spatially loaded),
#           collide=bool)
BOXES = []


def box(name, folder, x, y, sx, sy, z0, z1, yaw=0.0, always=False, collide=True):
    BOXES.append(dict(name=name, folder=folder, c=(x, y), z=(z0, z1), size=(sx, sy),
                      yaw=yaw, always=always, collide=collide, pitch=0.0))


def slab(name, folder, p0, p1, width, thick, always=False, collide=True, ground_to=None):
    """A deck or ramp whose top surface runs from p0=(x,y,z) to p1. ground_to: extend down."""
    (x0, y0, z0), (x1, y1, z1) = p0, p1
    L = math.hypot(x1 - x0, y1 - y0)
    yaw = math.degrees(math.atan2(y1 - y0, x1 - x0))
    pitch = math.degrees(math.atan2(z1 - z0, L))
    length = math.hypot(L, z1 - z0)
    cx, cy, cz = (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2
    # move the centre down by half the thickness along the slab normal
    n = math.radians(pitch)
    cz -= thick / 2 * math.cos(n)
    cx += thick / 2 * math.sin(n) * math.cos(math.radians(yaw))
    cy += thick / 2 * math.sin(n) * math.sin(math.radians(yaw))
    BOXES.append(dict(name=name, folder=folder, c=(cx, cy), zc=cz, size=(length, width, thick),
                      yaw=yaw, pitch=pitch, always=always, collide=collide))


def parapets(name, folder, p0, p1, width, height=1.1, always=False):
    (x0, y0, z0), (x1, y1, z1) = p0, p1
    L = math.hypot(x1 - x0, y1 - y0)
    nx, ny = -(y1 - y0) / L, (x1 - x0) / L
    for side, s in (("L", 1), ("R", -1)):
        o = s * (width / 2 + 0.2)
        slab(f"{name}_Parapet{side}", folder, (x0 + nx * o, y0 + ny * o, z0 + height),
             (x1 + nx * o, y1 + ny * o, z1 + height), 0.4, height, always)


# Valley Mouth (pad 140 m): gate across the pad with a 6 m passage, twin turrets, viaduct.
F = "Gate2_Greybox/ValleyMouth"
box("Gatehouse_W", F, 931, 745, 12, 12, 140, 158)
box("Gatehouse_E", F, 949, 745, 12, 12, 140, 158)
box("Gatehouse_Lintel", F, 940, 745, 6, 12, 148, 158)
box("Turret_W", F, 922, 745, 9, 9, 140, 170)
box("Turret_E", F, 958, 745, 9, 9, 140, 170)
VIADUCT = ((968, 732, 140), (1038, 732, 140))
slab("Viaduct_Deck", F, *VIADUCT, 8, 2)
parapets("Viaduct", F, *VIADUCT, 8)
box("Viaduct_Pier_1", F, 990, 732, 4, 8, "ground", 138)
box("Viaduct_Pier_2", F, 1014, 732, 4, 8, "ground", 138)

# Moraine village: two house rows along an 8 m street on each terrace. A 40 m lane at
# x 900-940 stays open (old ascent route), and so do the stair feet at x 800 and x 1040.
F = "Gate2_Greybox/Village"
HOUSE_X = [776, 822, 866, 974, 1018, 1062]
for t, (street, z) in enumerate([(915, 185), (1020, 210), (1125, 235)], start=1):
    for row, cy in (("S", street - 11), ("N", street + 11)):
        for i, hx in enumerate(HOUSE_X):
            if t == 2 and row == "N" and hx == 1062:
                continue  # Bonfire Outpost
            h = 13 + (i * 5 + t * 3 + (row == "N") * 2) % 6
            box(f"T{t}_House_{row}{i + 1}", F, hx, cy, 12, 14, z, z + h)
            box(f"T{t}_House_{row}{i + 1}_Roof", F, hx, cy, 12, 7, z + h, z + h + 5)
# Stairs: one straight flight per riser link at x 800 and x 1040, 30 degrees, 4 m wide,
# 25 m rise over 43.3 m. Continuous ramp collision; steps are dressing for later.
# The flight tops out 3 m short of the upper terrace edge onto a 6 m landing, so the
# terrain bank between terraces stays under it everywhere (checked to 0.0 m).
for link, (y_top, z_low) in enumerate([(975, 185), (1080, 210)], start=1):
    for sx in (800, 1040):
        run = 25 / math.tan(math.radians(30))
        p0, p1 = (sx, y_top - 3 - run, z_low), (sx, y_top - 3, z_low + 25)
        slab(f"Stair_T{link}T{link + 1}_X{sx}", F, p0, p1, 4, 0.6)
        parapets(f"Stair_T{link}T{link + 1}_X{sx}", F, p0, p1, 4, 0.9)
        slab(f"Stair_T{link}T{link + 1}_X{sx}_Landing", F, p1, (sx, y_top + 3, z_low + 25), 4, 0.6)
# Bonfire Outpost: walled courtyard with a south gate, T2 east.
for nm, x, y, sx, sy in [("N", 1060, 1063.7, 24, 0.6), ("W", 1048.3, 1052, 0.6, 24), ("E", 1071.7, 1052, 0.6, 24),
                         ("S_W", 1052.5, 1040.3, 9, 0.6), ("S_E", 1067.5, 1040.3, 9, 0.6)]:
    box(f"Outpost_Wall_{nm}", F, x, y, sx, sy, 210, 216)
box("Outpost_Brazier", F, 1060, 1054, 1.5, 1.5, 210, 211.2)
# Chapel with bell tower, T3 north strip (village landmark).
box("Chapel_Nave", F, 812, 1155, 26, 13, 235, 249)
box("Chapel_Roof", F, 812, 1155, 26, 6, 249, 255)
box("Chapel_Tower", F, 795, 1155, 7, 7, 235, 270)
# Cable-cage lower station on T3, north-east.
box("CableCage_LowerStation", F, 1040, 1162, 10, 10, 235, 247, always=True)

# Canyon Pinch (pad x 939-961, y 1310-1370, 420 m)
F = "Gate2_Greybox/CanyonPinch"
box("Watchtower", F, 955, 1345, 10, 10, 420, 446, always=True)
box("Watchtower_Crown", F, 955, 1345, 12, 12, 446, 448, always=True)
box("Gate_W", F, 943, 1320, 8, 8, 420, 428)
box("Gate_E", F, 957, 1320, 8, 8, 420, 428)
box("Gate_Lintel", F, 950, 1320, 6, 8, 424, 428)
BRIDGE = ((887, 1362, 420), (942, 1362, 420))
slab("Bridge_Deck", F, *BRIDGE, 6, 1.5)
parapets("Bridge", F, (891, 1362, 420), (939, 1362, 420), 6)
CAUSEWAY = [(959, 1314, 420), (984, 1297, 420), (1006, 1297, 420), (1037, 1330, 420)]
for i, (a, b) in enumerate(zip(CAUSEWAY, CAUSEWAY[1:]), start=1):
    slab(f"Causeway_Deck_{i}", F, a, b, 6, 2)
    parapets(f"Causeway_{i}", F, a, b, 6)
for i, (x, y, _) in enumerate(CAUSEWAY[1:3], start=1):
    box(f"Causeway_Bend_{i}", F, x, y, 7, 7, 418, 420, yaw=0)
    box(f"Causeway_Pier_{i}", F, x, y, 5, 5, "ground", 418)
box("Winch_LowerPlatform", F, 957, 1366, 6, 6, 420, 420.4)
box("Winch_UpperPlatform", F, 988, 1376, 6, 6, "ground", None)  # top set from the stamp

# Crown Spire (pad x 990-1130, y 1575-1665, 780 m)
F = "Gate2_Greybox/Crown"
box("ThroneRoom_Nave", F, 1060, 1622, 26, 66, 780, 804, always=True)
box("ThroneRoom_Roof", F, 1060, 1622, 12, 66, 804, 818, always=True)
for nm, x in (("W", 1040), ("E", 1080)):
    box(f"SouthTower_{nm}", F, x, 1586, 10, 10, 780, 840, always=True)
    box(f"SouthTower_{nm}_Spire", F, x, 1586, 4, 4, 840, 860, always=True)
box("Keep", F, 1112, 1648, 14, 14, 780, 830, always=True)
# Main portal in the south front, between the towers. Dressing only: the nave stays a solid
# box until the interior is built.
box("MainPortal_JambW", F, 1055, 1588, 3, 2, 780, 796, always=True)
box("MainPortal_JambE", F, 1065, 1588, 3, 2, 780, 796, always=True)
box("MainPortal_Arch", F, 1060, 1588, 13, 2, 796, 800, always=True)
# Upper Terrace parapets along the south and west rims (open where the south stair arrives,
# x 1056-1064), and the SW balcony.
box("Terrace_Parapet_S_W", F, 1026, 1575.3, 60, 0.5, 780, 780.9)
box("Terrace_Parapet_S_E", F, 1097, 1575.3, 66, 0.5, 780, 780.9)
box("Terrace_Parapet_W", F, 990.3, 1624, 0.5, 82, 780, 780.9)
box("Balcony_Deck", F, 993, 1571, 10, 8, 779, 780)
box("Balcony_Parapet_S", F, 993, 1567.2, 10, 0.4, 780, 780.9)
box("Balcony_Parapet_W", F, 988.2, 1571, 0.4, 8, 780, 780.9)
box("Balcony_Parapet_E", F, 997.8, 1569, 0.4, 4, 780, 780.9)
# Cable cage top station with a headframe that sticks out 8 m past the south rim.
box("CableCage_TopStation", F, 1100, 1581, 10, 10, 780, 792, always=True)
box("CableCage_Headframe", F, 1100, 1572, 4, 8, 792, 797, always=True)
CABLE = ((1100, 1568.5, 795), (1040, 1166.5, 246))
slab("CableCage_Cable", F, *CABLE, 0.4, 0.4, always=True, collide=False)
box("CableCage_Cage", F, 1100, 1566, 3, 3, 789, 792.5, always=True, collide=False)

# Main approach to the Citadel front (changed at Gate 2 to match concept 01). From the last
# east-shoulder landing (1292, 1585, 696) an arched viaduct swings south-west, clear of the
# switchback below it, bends on a tall pier and runs west along the foot of the south face,
# crossing the cleft (bed ~570 m) to a corner buttress. A stair on buttresses then climbs
# under the cathedral front in two flights to a forecourt in front of the main portal. The
# south face itself is a sheer 180 m wall, so the stair is built, not cut.
F = "Gate2_Greybox/CrownApproach"
SOUTH_VIADUCT = [(1287, 1576, 696), (1240, 1525, 699), (1146, 1556, 710)]
# Head platform on the stamped flat link (route B's last point), flush at 696 m and clear of
# the arriving switchback's south edge.
box("SouthViaduct_Head", F, 1288.5, 1577.5, 7, 7, "ground", 696, always=True)
for i, (a, b) in enumerate(zip(SOUTH_VIADUCT, SOUTH_VIADUCT[1:]), start=1):
    slab(f"SouthViaduct_Deck_{i}", F, a, b, 6, 2, always=True)
    parapets(f"SouthViaduct_{i}", F, a, b, 6, always=True)
    yaw = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    ts = (0.5,) if i == 1 else (0.25, 0.5, 0.75)
    for j, t in enumerate(ts, start=1):
        box(f"SouthViaduct_{i}_Pier_{j}", F, a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, 5, 7,
            "ground", a[2] + (b[2] - a[2]) * t - 2, yaw=yaw, always=True)
box("SouthViaduct_Bend", F, 1240, 1525, 9, 9, "ground", 699, always=True)
FLIGHT_1 = ((1136, 1556, 710), (1030, 1556, 766))   # 106 m run, 56 m rise: 27.8 deg
FLIGHT_2 = ((1030, 1563, 766), (1056, 1563, 780))   # 26 m run, 14 m rise: 28.3 deg
box("SouthStair_Buttress_1", F, 1141, 1556, 10, 10, "ground", 710, always=True)
box("SouthStair_Buttress_2", F, 1025, 1559.5, 10, 15, "ground", 766, always=True)
box("SouthStair_Top", F, 1060, 1569.5, 8, 17, "ground", 780, always=True)
for nm, flight in (("1", FLIGHT_1), ("2", FLIGHT_2)):
    slab(f"SouthStair_Flight_{nm}", F, *flight, 4, 0.6, always=True)
    parapets(f"SouthStair_Flight_{nm}", F, *flight, 4, 0.9, always=True)
    (fx0, fy, fz0), (fx1, _, fz1) = flight
    n = max(1, int(abs(fx1 - fx0) // 27))
    for i in range(1, n + 1):
        t = i / (n + 1)
        box(f"SouthStair_Flight_{nm}_Pier_{i}", F, fx0 + (fx1 - fx0) * t, fy, 3, 4, "ground",
            fz0 + (fz1 - fz0) * t - 0.7, always=True)
box("SouthStair_Top_Parapet_S", F, 1060, 1561.2, 8, 0.4, 780, 780.9, always=True)
box("SouthStair_Top_Parapet_W", F, 1056.2, 1570.5, 0.4, 9, 780, 780.9, always=True)
box("SouthStair_Top_Parapet_E", F, 1063.8, 1568, 0.4, 14, 780, 780.9, always=True)

# ---------------------------------------------------------------- markers and cameras
MARKERS = [  # label, x, y, kind
    ("Arrival from hub (Outer Highlands Trail)", 1450, 700, "arrival"),
    ("Fast travel: Bonfire Outpost", 1060, 1052, "travel"),
    ("Checkpoint: Canyon Pinch lantern", 945, 1332, "travel"),
    ("Fast travel: Citadel courtyard", 1115, 1620, "travel"),
    ("Shortcut: gate culvert (outside)", 1020, 724, "shortcut"),
    ("Shortcut: gate culvert (inside)", 966, 765, "shortcut"),
    ("Shortcut: Pinch winch top", 988, 1376, "shortcut"),
    ("Shortcut: Pinch winch bottom", 957, 1366, "shortcut"),
    ("Shortcut: cable cage top", 1100, 1586, "shortcut"),
    ("Shortcut: cable cage bottom", 1040, 1152, "shortcut"),
]
# Sightline cameras: label, eye (x, y), look-at (x, y, z), targets [(name, x, y, z, actor label or None)]
# A target counts as seen if the ray is clear, ends within 3 m of it, or first hits a greybox
# actor whose label starts with the given prefix (any house of that terrace row, say).
CITADEL_TOP = ("Citadel south tower", 1040, 1586, 838, "SouthTower_W")
SIGHTLINES = [
    ("1 Outer Highlands Trail", (1450, 700), (1060, 1620, 800), [
        CITADEL_TOP, ("Citadel keep", 1112, 1648, 828, "Keep"),
        ("Cloven Tooth west", 980, 1880, 1076, None), ("Cloven Tooth east", 1036, 1891, 1096, None),
        ("Sunken Mirror sea-stack", 1240, 260, 108, None), ("Basalt ribs, SW end", 1500, 1049, None, None)]),
    ("2 Outer Gate approach", (940, 620), (940, 745, 160), [
        ("Gate turret W", 922, 745, 168, "Turret_W"), ("Gate turret E", 958, 745, 168, "Turret_E"), CITADEL_TOP]),
    ("3 Moraine lower terrace, south edge", (920, 875), (1060, 1620, 800), [
        ("Terrace 2 roofs", 974, 1031, 228, "T2_House"), ("Terrace 3 roofs", 974, 1136, 253, "T3_House"),
        ("Weeping Chasm spray above the lip", 906, 1414, 525, None), CITADEL_TOP,
        ("Cloven Tooth west peak", 980, 1880, 1076, None), ("Cloven Tooth east peak", 1036, 1891, 1096, None)]),
    ("4 Canyon Pinch bridge", (915, 1362), (910, 1404, 470), [
        ("Falls face, upper drop", 906, 1404, 500, None), ("Spray plume above the lip", 906, 1414, 540, None),
        ("Plunge pool", 911, 1393, 421, None),
        CITADEL_TOP]),
    ("4b Canyon Pinch ledge, looking back", (892, 1298), (974, 1136, 250), [
        ("Terrace 3 roofs", 974, 1136, 255, "T3_House")]),
    ("5 Crown balcony (Upper Terrace)", (993, 1567.8), (920, 1020, 210), [  # at the south parapet
        ("Terrace 1 roofs", 866, 904, 202, "T1_House"), ("Terrace 2 roofs", 866, 1009, 229, "T2_House"),
        ("Gate turret E", 958, 745, 168, "Turret_E"), ("Bleached Grove tree tops (25 m)", 320, 1000, 264, None),
        ("Sunken Mirror centre", 1130, 240, 46, None), ("Sunken Mirror sea-stack", 1240, 260, 108, None),
        ("Basalt ribs", 1640, 1140, None, None)]),
]
# Walk tests in PIE (points in design metres; z is taken from the ground at run time).
WALKS = {
    "route-A": [(858, 1160)] + [p[:2] for p in route_points("A")[1:]] +
               [(939, 1362), (945, 1356), (945, 1330), (950, 1320), (952, 1313)] + [c[:2] for c in CAUSEWAY],
    "route-B": [p[:2] for p in route_points("B")] + [
        (1240, 1525), (1146, 1556), (1136, 1556), (1030, 1556), (1025, 1556), (1025, 1563),
        (1030, 1563), (1056, 1563), (1060, 1564), (1060, 1576), (1060, 1580),   # forecourt
        (1090, 1579), (1090, 1600), (1115, 1620)],                               # courtyard
    "winch-access": [p[:2] for p in route_points("W")],
    "terrace-stairs": [(800, 912), (800, 925), (800, 980), (800, 1020), (1040, 1020), (1040, 1030), (1040, 1085), (1040, 1125)],
    "approach-to-terrace-1": "PHASE3B_LEGS_1_2",  # the Phase 3B ascent legs, gate approach -> lower terrace
}
