"""Greybox for the concept-matched Biome 1 (buildings, bridges, stairs, paths), in design metres.

Same box format as Gate2/gate2_layout.py, so the Unreal builder can place it:
  dict(name, folder, c=(x, y), z=(bottom, top) with "ground" allowed, size=(sx, sy), yaw, pitch,
       always, collide)  or a slab: c, zc, size=(length, width, thick), yaw, pitch.
Plain Python: no numpy, no unreal. Heights come from concept_world (terrain) where a box says
"ground"; the builders resolve that.
"""
import math

from concept_world import (riser_y, VILLAGE_TIERS, VILLAGE_X, VILLAGE_TOP, PINCH, CITADEL, GATE, CHASM, GRAND_STAIR, LOOKOUT,
                           PINCH_LEDGE, NORTH_LEDGE, CRAG_WARD, LEDGE_HOUSES, LEDGE_HOUSE_Z, ASCENT, CHASM_HEAD, CHASM_BRIDGE, GATE_STAIR, TOWER_ROCK)

BOXES = []


def box(name, folder, x, y, sx, sy, z0, z1, yaw=0.0, always=False, collide=True):
    BOXES.append(dict(name=name, folder=folder, c=(x, y), z=(z0, z1), size=(sx, sy),
                      yaw=yaw, always=always, collide=collide, pitch=0.0))


def slab(name, folder, p0, p1, width, thick, always=False, collide=True):
    (x0, y0, z0), (x1, y1, z1) = p0, p1
    L = math.hypot(x1 - x0, y1 - y0)
    yaw = math.degrees(math.atan2(y1 - y0, x1 - x0))
    pitch = math.degrees(math.atan2(z1 - z0, L))
    length = math.hypot(L, z1 - z0)
    cx, cy, cz = (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2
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


def house(name, folder, x, y, w, d, z, storeys, yaw=0.0, always=False):
    """A tall narrow town house with a steep gable roof (00b, 07): walls, then two roof planes at
    about 55 degrees meeting at a ridge along the house's depth (gable ends face the street)."""
    h = 3.6 * storeys + 1.5
    box(name, folder, x, y, w, d, z - 1.5, z + h, yaw=yaw, always=always)
    if yaw:
        box(name + "_Roof", folder, x, y, w * 0.62, d + 0.8, z + h, z + h + 0.55 * w, yaw=yaw, always=always)
        return
    ridge = z + h + 1.43 * (w / 2 + 0.5)       # tan 55 degrees
    box(name + "_Gable", folder, x, y, w * 0.5, d, z + h, z + h + 0.5 * (ridge - z - h), always=always)
    for side, sgn in (("W", -1), ("E", 1)):
        slab(f"{name}_Roof{side}", folder, (x + sgn * (w / 2 + 0.5), y, z + h), (x, y, ridge), d + 0.8, 0.5,
             always=always)


def chimney(name, folder, x, y, z, top, always=False):
    box(name, folder, x, y, 1.6, 1.6, z, top, always=always)


def east_rim(y):
    """x of the East Chasm rim (village side) at latitude y."""
    pts = sorted((p[1], p[0]) for p in CHASM)
    for (ya, xa), (yb, xb) in zip(pts, pts[1:]):
        if ya <= y <= yb:
            return xa + (xb - xa) * (y - ya) / (yb - ya) - 22
    return pts[-1][1] - 22 if y > pts[-1][0] else pts[0][1] - 22


def axis_x(y):
    (x0, y0), (x1, y1) = GRAND_STAIR
    return x0 + (x1 - x0) * (y - y0) / (y1 - y0)


OUT_C = (1044, 1088)
LANE_X = 1024          # Outpost Lane centre line (08)   # Bonfire Outpost courtyard centre: T4, astride the Grand Stair (09)


def keep_clear(t, cx, cy, w):
    """Grand Stair street (both sides 13 m) and the Village Square east of its foot (T4, T5)."""
    # (the T3 flight starts 70 m south of the axis's start, so both T3 rows stay open)
    if GRAND_STAIR[0][1] - 50 < cy < GRAND_STAIR[1][1] and abs(cx - axis_x(cy)) < 13 + w / 2:
        return True
    # Bonfire Outpost courtyard and the street north from its gate (concept 09)
    if abs(cx - OUT_C[0]) < 16 + w / 2 and OUT_C[1] - 14 < cy < OUT_C[1] + 22:
        return True
    # Outpost Lane (08): a street along the outpost's west wall, from the T4 front up to the lane gate
    if t == 3 and abs(cx - LANE_X) < 6 + w / 2:
        return True
    # the T3 street gate (concept 07) stands free between the house rows
    if t == 2 and abs(cx - 1100) < 5 + w / 2:
        return True
    return False


# ---------------------------------------------------------------- the village (8 tiers)
F = "Concept/Village"
TIER_DEPTH = 75
STAIR_X = {0: (905, 1100), 1: (1010, 1088), 2: (920,), 3: (1000,), 4: (910, 1060), 5: (1040,), 6: (930,)}
STAIRS = []   # (tier index from, x, p0, p1)
for t, (ys, z) in enumerate(VILLAGE_TIERS):
    y_top = ys + TIER_DEPTH
    # tiers 5-8 keep a promenade along the East Chasm rim (concept 00b is taken from it)
    xmin, xmax = VILLAGE_X[0] + 14, east_rim(ys + 30) - (24 if t >= 3 else 6)
    gaps = list(STAIR_X.get(t, ()))   # a flight crosses the whole tier it climbs from
    # houses stand at the back of each tier, against the next riser; the front is a street with a
    # parapet on the drop (seen from below the rows stack up the hill, as in concept 00b)
    # a front row on the terrace edge (00b: the rows stack straight up the hill with no open
    # terraces between them), leaving the 9 m street along the drop and gaps where flights land
    landing = list(STAIR_X.get(t - 1, ())) + gaps
    for row, cy, dep in (("F", ys + 17, 13), ("S", ys + 38, 15), ("N", ys + 62, 17)):
        if t == len(VILLAGE_TIERS) - 1 and row == "N":
            cy, dep = ys + 64, 14
        if row == "F" and t == 0:
            continue                      # T1's front is the town bridge landing
        x = xmin
        i = 0
        while x < xmax - 8:
            w = 9 + (i * 7 + t * 3 + (row == "N") * 5 + (row == "F") * 2) % 6
            cx = x + w / 2
            clear = landing if row == "F" else gaps
            if all(abs(cx - g) > 9 + w / 2 for g in clear) and not keep_clear(t, cx, cy, w):
                storeys = 3 + (i * 5 + t * 7 + (row == "S")) % 3
                zb = z
                if t == 3 and cx > axis_x(cy) + 13:
                    # the Lookout Quarter: tall houses on a rock step beside the Chasm Lookout,
                    # towering over the viewer as in concept 00b's left foreground
                    zb, storeys = z + 12, 5 + i % 2
                    box(f"T{t + 1}_Plinth_{row}{i + 1:02d}", F, cx, cy, w + 1.5, dep + 1.5, z - 1, zb)
                house(f"T{t + 1}_House_{row}{i + 1:02d}", F, cx, cy, w, dep, zb, storeys)
                if (i + t) % 3 == 0:
                    chimney(f"T{t + 1}_Chimney_{row}{i + 1:02d}", F, cx + w * 0.3, cy, zb, zb + 3.6 * storeys + 9)
            x += w + 1.2 + (i * 3 % 4) * 0.8
            i += 1
    # stairs up the riser to the next tier, along the rock face (30 deg), 4 m wide
    if t < len(VILLAGE_TIERS) - 1:
        z2 = VILLAGE_TIERS[t + 1][1]
        rise = z2 - z
        run = rise / math.tan(math.radians(30))
        y_r = VILLAGE_TIERS[t + 1][0]
        grand = [round(axis_x(y_r))] if GRAND_STAIR[0][1] < y_r < GRAND_STAIR[1][1] else []
        for sx in sorted(set(list(STAIR_X.get(t, ())) + grand)):
            y_top = riser_y(t + 1, sx) + 7          # where the next tier's flat starts at this x
            p0 = (sx, y_top - 3 - run, z)
            p1 = (sx, y_top + 4, z2)
            # straight flight north, its top landing on the next tier's edge
            slab(f"Stair_T{t + 1}_X{sx}", F, p0, (sx, y_top + 1, z2), 5, 0.8)
            parapets(f"Stair_T{t + 1}_X{sx}", F, p0, (sx, y_top + 1, z2), 5, 1.0)
            STAIRS.append((t, sx, p0, p1))

# Street gate over the T3 middle street at its east end (concept 07 looks east through it).
t3y, t3z = VILLAGE_TIERS[2]
sgx, sgy = 1100, t3y + 50
# 16 m across, arch 6 m wide and 7 m high, a timber gallery on top (roof ridge about 12 m up)
box("StreetGate_N", F, sgx, sgy + 5.5, 8, 5, t3z - 1, t3z + 8)
box("StreetGate_S", F, sgx, sgy - 5.5, 8, 5, t3z - 1, t3z + 8)
box("StreetGate_Span", F, sgx, sgy, 8, 6, t3z + 7, t3z + 8)
box("StreetGate_Gallery", F, sgx, sgy, 7, 17, t3z + 8, t3z + 11)
box("StreetGate_Roof", F, sgx, sgy, 8, 18, t3z + 11, t3z + 12.5)

# Chasm Lookout: a bastion on the rim at the Village Square's south-east corner (concept 00b's view),
# a stair down to the square.
lx, ly = LOOKOUT["c"]
box("Lookout_Bastion", F, lx, ly, 16, 16, "ground", LOOKOUT["z"], always=True)
for nm, dx, dy, sx_, sy_ in (("N", 0, 7.8, 16, 0.5), ("E", 7.8, 0, 0.5, 16), ("S", 0, -7.8, 16, 0.5)):
    box(f"Lookout_Parapet_{nm}", F, lx + dx, ly + dy, sx_, sy_, LOOKOUT["z"], LOOKOUT["z"] + 1.1, always=True)
slab("Lookout_Stair", F, (lx - 8, ly - 3, LOOKOUT["z"]), (lx - 52, ly - 3, VILLAGE_TIERS[3][1]), 4, 0.8, always=True)

# Bonfire Outpost: walled courtyard on T4 astride the Grand Stair: the stair street enters by the south
# gate and leaves by the north gate, straight on up to the Citadel (concept 09).
OZ = VILLAGE_TIERS[3][1]
ox, oy = OUT_C
for nm, x, y, sx, sy in [("S_W", ox - 9.7, oy - 12, 5.4, 1.2), ("S_E", ox + 4.7, oy - 12, 15.4, 1.2),
                         ("W_S", ox - 12.4, oy - 7.5, 1.2, 9), ("W_N", ox - 12.4, oy + 7.5, 1.2, 9),
                         ("E", ox + 12.4, oy, 1.2, 24),
                         ("N_W", ox - 6.7, oy + 12, 11.4, 1.2), ("N_E", ox + 7.7, oy + 12, 9.4, 1.2)]:
    box(f"Outpost_Wall_{nm}", F, x, y, sx, sy, OZ - 1, OZ + 6)
box("Outpost_Brazier", F, ox - 4, oy - 2, 1.5, 1.5, OZ, OZ + 1.2)
box("Outpost_Arch_N", F, ox + 1, oy + 12, 5, 1.6, OZ + 5, OZ + 7.5)        # north gate, 4 m
box("Outpost_Arch_S", F, ox - 5, oy - 12, 5, 1.6, OZ + 5, OZ + 7.5)        # south gate, 4 m, on the T3 flight
# west gate onto Outpost Lane (08: the walker passes it on the right), a tall pointed arch 6 m wide
box("Outpost_Arch_W", F, ox - 12.4, oy, 1.6, 7, OZ + 6, OZ + 10)
for nm, dy in (("S", -3.8), ("N", 3.8)):
    box(f"Outpost_ArchPier_W{nm}", F, ox - 12.4, oy + dy, 2.2, 1.6, OZ - 1, OZ + 10)
# lane gate over the north end of Outpost Lane, before the T5 riser: posts, gallery, roof (08 ahead)
for nm, dx in (("W", -6.5), ("E", 6.5)):
    box(f"LaneGate_{nm}", F, LANE_X + dx, 1132, 3, 5, OZ - 1, OZ + 9)
box("LaneGate_Span", F, LANE_X, 1132, 10, 5, OZ + 8, OZ + 9)
box("LaneGate_Gallery", F, LANE_X, 1132, 16, 6, OZ + 9, OZ + 13)
box("LaneGate_Roof", F, LANE_X, 1132, 17, 7, OZ + 13, OZ + 14.5)
# vaulted hall along the south wall (09 is taken from under it)
box("Outpost_Vault", F, ox, oy - 5.8, 26, 12.4, OZ + 7, OZ + 8.2)

# ---------------------------------------------------------------- Valley Mouth (concept 05)
F = "Concept/ValleyMouth"
gx, gy, gz = GATE["c"][0], GATE["c"][1], GATE["z"]
# Outer Gate (05): two towers close beside a tall arch (13 x 24 m), side wings, the viaduct
# leaving the west wing at deck level.
# the body behind the arch, with the gate passage through it (10 m wide, 24 m high)
box("Gatehouse_Body_W", F, gx - 11, gy + 4, 12, 14, gz - 2, gz + 36, always=True)
box("Gatehouse_Body_E", F, gx + 11, gy + 4, 12, 14, gz - 2, gz + 36, always=True)
box("Gatehouse_Body_Vault", F, gx, gy + 4, 10, 14, gz + 24, gz + 36, always=True)
box("Gatehouse_Arch_W", F, gx - 9.5, gy - 6, 6, 6, gz - 2, gz + 24, always=True)
box("Gatehouse_Arch_E", F, gx + 9.5, gy - 6, 6, 6, gz - 2, gz + 24, always=True)
box("Gatehouse_Lintel", F, gx, gy - 6, 25, 6, gz + 24, gz + 36, always=True)
box("Gatehouse_Roof", F, gx, gy + 2, 30, 16, gz + 36, gz + 42, always=True)
box("Gatehouse_WingW", F, gx - 28, gy + 2, 24, 16, gz - 2, gz + 30, always=True)
box("Gatehouse_WingE", F, gx + 23, gy + 2, 14, 16, gz - 2, gz + 30, always=True)
for nm, tx in (("W", gx - 14), ("E", gx + 14)):
    box(f"Turret_{nm}", F, tx, gy - 8, 10, 10, gz - 2, gz + 44, always=True)
    box(f"Turret_{nm}_Spire", F, tx, gy - 8, 6, 6, gz + 44, gz + 62, always=True)
# Viaduct: from the gatehouse's west flank across the river gorge to the west cliff, 3 arches.
VIADUCT = ((gx - 40, gy + 4, gz + 23), (916, gy + 4, gz + 23))
slab("Viaduct_Deck", F, *VIADUCT, 7, 3, always=True)
parapets("Viaduct", F, *VIADUCT, 7, always=True)
for i, px in enumerate((966, 941), start=1):
    box(f"Viaduct_Pier_{i}", F, px, gy + 4, 6, 7, "ground", gz + 20, always=True)
# Town bridge: the road north from the gate over the river ravine into the lower village.
TOWN_BRIDGE = ((gx, 752, gz + 2), (gx, 838, VILLAGE_TIERS[0][1]))
# Walkthrough 06: through the Outer Gate the road becomes a street at once. The town bridge is an
# inhabited bridge: an 8 m street between rows of tall houses, ending at the T1 gatehouse (an arch
# under a timber gallery), with the Citadel high above beyond it.
slab("TownBridge_Deck", F, *TOWN_BRIDGE, 24, 2.5, always=True)
for i, py in enumerate((775, 805, 836), start=1):
    box(f"TownBridge_Pier_{i}", F, gx, py, 26, 7, "ground", gz + 2 + (py - 752) / 86 * 16 - 3, always=True)
deck_z = lambda yy: max(gz + 0.5, TOWN_BRIDGE[0][2] + (yy - 752) / 86 * (TOWN_BRIDGE[1][2] - TOWN_BRIDGE[0][2]))
for side, sx in (("W", -1), ("E", 1)):
    yy, i = 718.0, 0   # from right behind the gate vault: the causeway, then the bridge (06)
    while yy < 830:
        w = 8 + (i * 3 + (sx > 0) * 2) % 4
        house(f"BridgeStreet_{side}{i + 1:02d}", F, gx + sx * 8.5, yy + w / 2, 7, w, deck_z(yy + w / 2), 3 + (i + (sx > 0)) % 2,
              always=True)
        yy += w + 0.6
        i += 1
ty_ = 846
for nm, sx in (("W", -1), ("E", 1)):
    box(f"T1Gate_Tower{nm}", F, gx + sx * 9, ty_, 6, 6, VILLAGE_TIERS[0][1] - 1, VILLAGE_TIERS[0][1] + 20, always=True)
box("T1Gate_Gallery", F, gx, ty_, 12, 7, VILLAGE_TIERS[0][1] + 7, VILLAGE_TIERS[0][1] + 15, always=True)
box("T1Gate_Roof", F, gx, ty_, 13, 8, VILLAGE_TIERS[0][1] + 15, VILLAGE_TIERS[0][1] + 17, always=True)

# ---------------------------------------------------------------- Canyon Pinch (concept 11)
F = "Concept/CanyonPinch"
cz = CITADEL["z"]


def railing(name, path, side):
    """Iron railing on one side of a walkway polyline (side +1 = left of travel, -1 = right)."""
    for i, (a, b) in enumerate(zip(path, path[1:]), start=1):
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        nx, ny = -(b[1] - a[1]) / L * side, (b[0] - a[0]) / L * side
        o = 2.4
        slab(f"{name}_{i}_Railing", F, (a[0] + nx * o, a[1] + ny * o, a[2] + 1.1),
             (b[0] + nx * o, b[1] + ny * o, b[2] + 1.1), 0.25, 1.1)
        if i % 1 == 0:
            box(f"{name}_{i}_Post", F, a[0] + nx * o, a[1] + ny * o, 0.9, 0.9, a[2], a[2] + 1.6)


# Pinch ledge: from the T8 promenade up a stair onto the slot's south wall (10), west under the
# falls lip, over the causeway to the tower rock. Railing on the gorge (right, going west).
slab("PinchStair", F, PINCH_LEDGE[0], PINCH_LEDGE[1], 4.5, 0.8, always=True)
railing("PinchLedge", PINCH_LEDGE[1:7], -1)
railing("PinchCauseway", PINCH_LEDGE[6:], -1)
railing("PinchCausewayW", PINCH_LEDGE[6:], 1)
box("Pinch_Lantern", F, PINCH["c"][0], PINCH["c"][1] - 1.5, 1, 1, PINCH["z"], PINCH["z"] + 4)
# Watchtower on the rock pinnacle, the arched bridge east over the cleft to the north ledge.
tx, ty = TOWER_ROCK["c"]
tz = TOWER_ROCK["z"]
# a gate passage runs through the tower from the ledge (west) to the bridge (east), 4 m wide, 4 m high
box("Watchtower_S", F, tx, ty - 3.5, 12, 5, tz - 4, tz + 26, always=True)
box("Watchtower_N", F, tx, ty + 4.5, 12, 3, tz - 4, tz + 26, always=True)
box("Watchtower_Lintel", F, tx, ty + 1, 12, 4, tz + 4, tz + 26, always=True)
box("Watchtower_Crown", F, tx, ty, 14, 14, tz + 26, tz + 29, always=True)
for i, (dx, dy) in enumerate(((-5.5, -5.5), (5.5, -5.5), (-5.5, 5.5), (5.5, 5.5), (0, -5.5), (0, 5.5)), start=1):
    box(f"Watchtower_Merlon_{i}", F, tx + dx, ty + dy, 2.2, 2.2, tz + 29, tz + 31.5, always=True)
TOWER_BRIDGE = ((tx + 6, ty + 2, tz), NORTH_LEDGE[0])
slab("TowerBridge_Deck", F, *TOWER_BRIDGE, 4.5, 2.0, always=True)
parapets("TowerBridge", F, *TOWER_BRIDGE, 4.5, always=True)
bx_, by_ = (TOWER_BRIDGE[0][0] + TOWER_BRIDGE[1][0]) / 2, (TOWER_BRIDGE[0][1] + TOWER_BRIDGE[1][1]) / 2
yaw_b = math.degrees(math.atan2(TOWER_BRIDGE[1][1] - TOWER_BRIDGE[0][1], TOWER_BRIDGE[1][0] - TOWER_BRIDGE[0][0]))
# small gatehouse at the bridge's north-ledge end, with a 3.4 m passage on the bridge line
# (set along the ledge, so the passage runs straight on east)
yaw_g = math.degrees(math.atan2(NORTH_LEDGE[1][1] - NORTH_LEDGE[0][1], NORTH_LEDGE[1][0] - NORTH_LEDGE[0][0]))
gcx, gcy = NORTH_LEDGE[0][0] + 4, NORTH_LEDGE[0][1] - 0.2
ux, uy = -math.sin(math.radians(yaw_g)), math.cos(math.radians(yaw_g))     # across the ledge
for nm, o in (("L", 2.6), ("R", -2.6)):
    box(f"TowerBridge_Gatehouse_{nm}", F, gcx + ux * o, gcy + uy * o, 7, 1.8, tz - 1, tz + 12, yaw=yaw_g, always=True)
box("TowerBridge_Gatehouse_Top", F, gcx, gcy, 7, 7, tz + 4, tz + 12, yaw=yaw_g, always=True)
# arch spandrels under the deck (a single arch): two half walls, open in the middle
for nm, f0, f1 in (("W", 0.0, 0.22), ("E", 0.78, 1.0)):
    (x0, y0, z0), (x1, y1, z1) = TOWER_BRIDGE
    ax, ay = x0 + (x1 - x0) * (f0 + f1) / 2, y0 + (y1 - y0) * (f0 + f1) / 2
    box(f"TowerBridge_Spandrel_{nm}", F, ax, ay, math.hypot(x1 - x0, y1 - y0) * (f1 - f0), 4.2,
        tz - 16, tz - 2, yaw=yaw_b, always=True)
box("TowerBridge_ArchCrown", F, bx_, by_, math.hypot(TOWER_BRIDGE[1][0] - TOWER_BRIDGE[0][0],
    TOWER_BRIDGE[1][1] - TOWER_BRIDGE[0][1]) * 0.6, 4.2, tz - 5, tz - 2, yaw=yaw_b, always=True)
railing("NorthLedge", NORTH_LEDGE, -1)
# The Chasm Ascent (12): one straight steep stair up the crag's snowy shoulder, chain rails both sides.
slab("ChasmAscent", F, ASCENT[0], ASCENT[1], 4.5, 0.8, always=True)
for nm, side in (("L", 1), ("R", -1)):
    (x0, y0, z0), (x1, y1, z1) = ASCENT
    L = math.hypot(x1 - x0, y1 - y0)
    nx, ny = -(y1 - y0) / L * side * 2.6, (x1 - x0) / L * side * 2.6
    for i in range(0, 9):
        f = i / 8
        box(f"ChasmAscent_Post{nm}{i}", F, x0 + (x1 - x0) * f + nx, y0 + (y1 - y0) * f + ny, 0.4, 0.4,
            z0 + (z1 - z0) * f, z0 + (z1 - z0) * f + 1.2, always=True)
# Chasm head landing and the iron truss bridge over the West Chasm to the main gate (13)
hx, hy = CHASM_HEAD["c"]
box("ChasmHead_Parapet_N", F, hx, hy + CHASM_HEAD["size"][1] / 2, CHASM_HEAD["size"][0], 0.6, CHASM_HEAD["z"], CHASM_HEAD["z"] + 1.1, always=True)
for nm, f in (("A", 0.0), ("B", 0.33), ("C", 0.66), ("D", 1.0)):
    (x0, y0, z0), (x1, y1, z1) = CHASM_BRIDGE
    box(f"ChasmBridge_Lamp{nm}", F, x0 + (x1 - x0) * f, y0 + (y1 - y0) * f, 0.4, 0.4, z0, z0 + 4.5, always=True)
slab("ChasmBridge_Deck", F, CHASM_BRIDGE[0], CHASM_BRIDGE[1], 6, 1.2, always=True)
parapets("ChasmBridge", F, CHASM_BRIDGE[0], CHASM_BRIDGE[1], 6, 1.3, always=True)
(x0, y0, z0), (x1, y1, z1) = CHASM_BRIDGE
yaw_c = math.degrees(math.atan2(y1 - y0, x1 - x0))
Lc = math.hypot(x1 - x0, y1 - y0)
box("ChasmBridge_Truss", F, (x0 + x1) / 2, (y0 + y1) / 2, Lc, 5, z0 - 9, z0 - 1.2, yaw=yaw_c, always=True)
for nm, f in (("W", 0.12), ("E", 0.88)):
    box(f"ChasmBridge_Pier{nm}", F, x0 + (x1 - x0) * f, y0 + (y1 - y0) * f, 4, 6, "ground", z0 - 9, yaw=yaw_c, always=True)
# the main gate stair and gatehouse at the Citadel's west end (13): a broad flight up to an arched
# gate between two turrets, an arcaded terrace to its right
slab("MainGate_Stair", F, GATE_STAIR[0], GATE_STAIR[1], 9, 1.0, always=True)
(sx0, sy0, sz0), (sx1, sy1, sz1) = GATE_STAIR
yaw_s = math.degrees(math.atan2(sy1 - sy0, sx1 - sx0))
ux, uy = -math.sin(math.radians(yaw_s)), math.cos(math.radians(yaw_s))
gx_, gy_ = sx1 + 4 * math.cos(math.radians(yaw_s)), sy1 + 4 * math.sin(math.radians(yaw_s))
for nm, o in (("L", 7.0), ("R", -7.0)):
    box(f"MainGate_Turret{nm}", F, gx_ + ux * o, gy_ + uy * o, 5, 5, sz1 - 1, sz1 + 26, yaw=yaw_s, always=True)
    box(f"MainGate_Turret{nm}_Spire", F, gx_ + ux * o, gy_ + uy * o, 2.5, 2.5, sz1 + 26, sz1 + 34, yaw=yaw_s, always=True)
box("MainGate_Arch", F, gx_, gy_, 6, 9, sz1 + 9, sz1 + 22, yaw=yaw_s, always=True)
box("MainGate_Gable", F, gx_, gy_, 6, 9, sz1 + 22, sz1 + 28, yaw=yaw_s, always=True)

# Ledge houses at the start of the Pinch ledge (10)
for i, (hx_, hy_, w_, st_) in enumerate(LEDGE_HOUSES, start=1):
    house(f"LedgeHouse{i}", "Concept/CanyonPinch", hx_, hy_, w_, 8, LEDGE_HOUSE_Z, st_, always=True)

# Crag Ward houses on the two ledges under the Citadel's south-west rim (00b)
for k, L in enumerate(CRAG_WARD, start=1):
    x = L["x"][0] + 1
    i = 0
    while x < L["x"][1] - 7:
        w = 8 + (i * 5 + k * 3) % 4
        if not (k == 2 and 1028 < x + w / 2 < 1054):   # leave the rock under the balcony bare
            house(f"CragWard{k}_House{i + 1:02d}", "Concept/Citadel", x + w / 2, (L["y"][0] + L["y"][1]) / 2, w,
                  L["y"][1] - L["y"][0] - 1, L["z"], 2 if k == 2 else 3 + i % 2, always=True)
        x += w + 1.0
        i += 1

# ---------------------------------------------------------------- the Citadel (concept 00b, 14)
F = "Concept/Citadel"
cx, cy = CITADEL["c"]
nave_x = cx - 10
fy = cy - 30          # facade line, facing the village (south). Landmark scale, as in concept 01.
box("Cathedral_Nave", F, nave_x, cy + 14, 40, 84, cz - 2, cz + 66, always=True)
box("Cathedral_NaveRoof", F, nave_x, cy + 14, 20, 84, cz + 66, cz + 86, always=True)
box("Cathedral_Facade", F, nave_x, fy + 2, 40, 6, cz - 2, cz + 76, always=True)
box("Cathedral_FacadeGable", F, nave_x, fy + 2, 20, 6, cz + 76, cz + 94, always=True)
for nm, dx in (("W", -28), ("E", 28)):
    box(f"Cathedral_Tower_{nm}", F, nave_x + dx, fy + 5, 17, 17, cz - 2, cz + 100, always=True)
    box(f"Cathedral_Tower_{nm}_Belfry", F, nave_x + dx, fy + 5, 12, 12, cz + 100, cz + 112, always=True)
    box(f"Cathedral_Tower_{nm}_Spire", F, nave_x + dx, fy + 5, 6, 6, cz + 112, cz + 132, always=True)
box("Cathedral_Crossing", F, nave_x, cy + 36, 18, 18, cz + 70, cz + 112, always=True)
box("Cathedral_Fleche", F, nave_x, cy + 36, 6, 6, cz + 112, cz + 150, always=True)
box("Cathedral_Transept", F, nave_x, cy + 36, 72, 20, cz - 2, cz + 64, always=True)
for i, dy in enumerate((-6, 10, 26, 42, 54), start=1):
    for side, sx in (("W", -23), ("E", 23)):
        box(f"Cathedral_Buttress_{side}{i}", F, nave_x + sx, cy + dy, 5, 3.5, cz - 2, cz + 52, always=True)
        box(f"Cathedral_Pinnacle_{side}{i}", F, nave_x + sx, cy + dy, 2, 2, cz + 52, cz + 68, always=True)
box("BellTower_East", F, cx + 100, cy + 6, 13, 13, "ground", cz + 108, always=True)
box("BellTower_East_Cap", F, cx + 100, cy + 6, 8, 8, cz + 108, cz + 126, always=True)
box("BellTower_East_Bridge", F, cx + 80, cy + 6, 30, 5, cz + 40, cz + 46, always=True)
box("Keep", F, cx + 46, cy + 22, 26, 30, cz - 2, cz + 46, always=True)
box("Keep_Roof", F, cx + 46, cy + 22, 14, 30, cz + 46, cz + 58, always=True)
box("Hall_West", F, cx - 52, cy - 14, 18, 24, cz - 2, cz + 30, always=True)
box("Hall_West_Roof", F, cx - 52, cy - 14, 10, 24, cz + 30, cz + 40, always=True)
box("Hall_West_Tower", F, cx - 68, cy - 8, 10, 10, cz - 2, cz + 62, always=True)
box("Hall_West_Tower_Spire", F, cx - 68, cy - 8, 5, 5, cz + 62, cz + 82, always=True)
# Terrace parapet along the south rim, balcony at the SW corner (concept 14).
box("Terrace_Parapet_S", F, cx, cy - 41.5, 148, 0.6, cz, cz + 1.1, always=True)
# Throne Hall at the terrace's east end, its doors facing west down a cloister walk along the south
# rim: a wall on the left, an arcade open to the valley on the right (concept 15). Below the Keep's
# eaves, so the Citadel's silhouette (00b) is unchanged.
box("ThroneHall", F, cx + 67, cy - 18, 24, 45, cz - 2, cz + 28, always=True)
box("ThroneHall_Roof", F, cx + 67, cy - 18, 12, 45, cz + 28, cz + 38, always=True)
box("ThroneHall_Portal", F, cx + 54.4, cy - 36, 1.2, 9, cz, cz + 13, always=True)
box("ThroneHall_Doors", F, cx + 53.6, cy - 36, 0.4, 5.6, cz, cz + 9, always=True)
# the walk stands on a built platform where a notch of the crag cuts into the terrace (x 1138-1150)
box("Cloister_Floor", F, cx + 41, cy - 35.8, 30, 11.6, "ground", cz, always=True)
box("Cloister_WallN", F, cx + 41, cy - 30.5, 28, 1.2, cz - 1, cz + 10, always=True)
box("Cloister_Vault", F, cx + 41, cy - 35.5, 28, 10, cz + 9, cz + 10.5, always=True)
for i in range(5):
    box(f"Cloister_Pier{i + 1}", F, cx + 29 + 6 * i, cy - 40.2, 1.6, 1.6, cz, cz + 9, always=True)
box("Balcony_Deck", F, cx - 64, cy - 46, 14, 10, cz - 1, cz, always=True)
box("Balcony_Parapet_S", F, cx - 64, cy - 50.8, 14, 0.4, cz, cz + 1.1, always=True)

# ---------------------------------------------------------------- markers (design points)
MARKERS = [
    ("Arrival from hub (Outer Highlands Trail)", 1660, 770, "arrival"),
    ("Fast travel: Bonfire Outpost", OUT_C[0], OUT_C[1], "travel"),
    ("Checkpoint: Canyon Pinch lantern", PINCH["c"][0], PINCH["c"][1], "travel"),
    ("Fast travel: Citadel forecourt", cx - 12, cy - 38, "travel"),
]
