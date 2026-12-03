"""Builds one house from its spec: SM_House_<Folder>_Ext (outside, with UCX_ collision) and SM_House_<Folder>_Int
(floors, ceilings, inner wall faces, stair, guards), then bakes, exports and checks them.

Run (Blender 5.2, no UI), from the project folder:
  blender -b --factory-startup --python SourceArt/Houses/build_house.py -- --spec SourceArt/Houses/specs/<Folder>.json
      [--out SourceArt/Houses/build/<Folder>] [--audit] [--renders <folder>] [--no-bake]
Writes <out>/<Folder>.blend, <out>/SM_House_<Folder>_Ext.fbx and <out>/SM_House_<Folder>_Int.fbx.
  --audit    the see-through check (gothic_kit.audit_plane) from street and room eye points; must print 0
  --renders  clay renders (Workbench, cavity, back faces culled so a flipped face shows as a hole) and, when the spec
             names the Meshy measuring picture, compare_front.png: the Meshy front | the new front, same scale

The spec's "type" picks the builder. "townhouse_flat": a flat-roofed terraced house, walls in horizontal zones
(coursed blocks or flat brick), string courses, a crowning cornice and parapet, windows and doors per facade, wall
features (clock), chimneys, floors and a dog-leg stair against the back wall. Other types get added by later houses.
"""
import argparse
import json
import math
import os
import sys

import bpy
import numpy as np

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import house_kit as hk  # noqa: E402
import gothic_kit as gk  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--spec", required=True)
ap.add_argument("--out")
ap.add_argument("--audit", action="store_true")
ap.add_argument("--renders")
ap.add_argument("--no-bake", action="store_true")
args = ap.parse_args(argv)
spec = json.load(open(args.spec, encoding="utf-8"))
FOLDER = spec["folder"]
OUT = args.out or os.path.join(HERE, "build", FOLDER)


def xf(B, pts):
    """Points from the Builder's current frame (e.g. wall coordinates) to house space."""
    m = B.stack[-1]
    p = np.asarray(pts, dtype=np.float64)
    return (p @ m[:3, :3].T + m[:3, 3]).tolist()


# ---------------------------------------------------------------------------------------------
# townhouse_flat
# ---------------------------------------------------------------------------------------------
def zone_at(zones, z):
    for zn in zones:
        if zn["z0"] <= z < zn["z1"]:
            return zn
    return zones[-1]


DOORS = []      # separate door leaves ("leaf": {"separate": true}), filled by opening(), written out by main()


def opening(E, I, op, t, zones, floor0, hulls):
    """One window or door in wall coordinates. Returns the hole to leave in the wall faces."""
    x0, x1, z0, z1 = op["x0"], op["x1"], op["z0"], op["z1"]
    rec = op.get("recess", 0.12)
    depth = 0.08
    zone_mat = zone_at(zones, (z0 + z1) / 2)["mat"]
    if op["kind"] == "window":
        c, r = op.get("panes", [2, 3])
        hk.sash_window(E, x0, x1, z0, z1, "Metal", "Glass", c, r, y=rec, depth=depth, meeting=op.get("sash", True))
        hk.reveal(E, (x0, x1, z0, z1), 0.0, rec, zone_mat, sides="lrt" + ("" if op.get("sill") else "b"))
        hk.reveal(I, (x0, x1, z0, z1), rec, t, "Plaster")         # from the frame's front: no gap behind the frame
        if op.get("sill"):
            s = op["sill"]
            hk.sill(E, x0 - s.get("ext", 0.08), x1 + s.get("ext", 0.08), z0, "Trim", h=s.get("h", 0.17), proud=s.get("proud", 0.07), back=rec)
        head = op.get("head")
        if head:
            hx0, hx1 = x0 - head.get("ext", 0.0), x1 + head.get("ext", 0.0)
            if head["kind"] == "lintel":
                hk.lintel(E, hx0, hx1, head["z0"], head["z1"], "Trim", proud=head.get("proud", 0.035))
            elif head["kind"] == "arch":
                hk.gauged_arch(E, hx0, hx1, head["z0"], head["z1"], "Gauged", n=head.get("n", 9), splay=head.get("splay", 0.1))
        return (x0, x1, z0, z1)
    # door: opening from the street up, threshold step, transom light, open leaf, stone surround
    tr = op.get("transom", 0.0)
    ztr = z1 - tr
    hk.reveal(E, (x0, x1, 0.0, z1), 0.0, rec, "Trim", sides="lrt")
    hk.reveal(I, (x0, x1, 0.0, z1), rec, t, "Plaster", sides="lrt")
    hk.block(E, x0, x1, -op.get("step_proud", 0.3), t, 0.0, floor0, "Trim", faces="xXyZ")
    if tr > 0:
        hk.sash_window(E, x0, x1, ztr, z1, "Metal", "Glass", op.get("transom_panes", 3), 1, y=rec, depth=depth, meeting=False)
    sr = op.get("surround")
    if sr:
        w, p = sr["w"], sr.get("proud", 0.05)
        hk.block(E, x0 - w, x0, -p, 0.0, 0.0, sr["cap"][0], "Trim", faces="xXyZ")
        hk.block(E, x1, x1 + w, -p, 0.0, 0.0, sr["cap"][0], "Trim", faces="xXyZ")
        if sr["cap"][0] > z1 + 1e-3:
            hk.block(E, x0, x1, -p, 0.0, z1, sr["cap"][0], "Trim", faces="yz")
        cp = sr.get("cap_proud", 0.09)
        hk.block(E, x0 - w - 0.03, x1 + w + 0.03, -cp, 0.0, sr["cap"][0], sr["cap"][1], "Trim", faces="xXyzZ")
    lf = op.get("leaf")
    if lf and lf.get("separate"):
        # Closed leaf as its own mesh SM_House_<Folder>_Door, in hinge space: origin on the hinge axis at the foot of
        # the leaf, the leaf along +x (left hinge) or -x (right hinge), its 6 cm thickness on -y, so it fills the frame
        # at y rec..rec+0.06 when closed and swings into the doorway (not into the reveal) when it opens later.
        w = x1 - x0 - 0.01
        h = ztr - floor0 - 0.01 if tr > 0 else z1 - floor0 - 0.01
        left = lf.get("hinge", "left") == "left"
        hinge = (x0 if left else x1, rec + 0.06, floor0)
        shift = gk.translate(0.0 if left else -w, -0.06, 0.0)
        D, P = hk.Builder(hk.MATERIALS, seed=31 + len(DOORS)), hk.Builder(hk.MATERIALS, seed=31 + len(DOORS))
        P.stack = [E.stack[-1] @ gk.translate(*hinge)]           # the same leaf in house space, for the audit and renders
        for B in (D, P):
            B.push(shift)
            hk.panel_leaf(B, w, h, "Door", t=0.06, cols=lf.get("cols", 2), rows=lf.get("rows", 3))
            B.pop()
        m = E.stack[-1]
        DOORS.append({"builder": D, "preview": P, "hull": hk.box_pts(0.0 if left else -w, w if left else 0.0, -0.06, 0.0, 0.0, h),
                      "hinge": xf(E, [hinge])[0], "facade_yaw": math.degrees(math.atan2(m[1, 0], m[0, 0])), "left": left})
        return (x0, x1, 0.0, z1)
    if lf:
        w = x1 - x0
        h = ztr - floor0 - 0.01 if tr > 0 else z1 - floor0 - 0.01
        a = lf.get("open_deg", 95.0)
        if lf.get("hinge", "left") == "left":
            m = gk.translate(x0, t, floor0) @ gk.rot_z(a)
        else:
            m = gk.translate(x1, t, floor0) @ gk.rot_z(180.0 - a) @ np.diag([1.0, -1.0, 1.0, 1.0])
        E.push(m)
        hk.panel_leaf(E, w - 0.01, h, "Door", t=0.06, cols=lf.get("cols", 2), rows=lf.get("rows", 3))
        hulls.append(xf(E, hk.box_pts(0.0, w - 0.01, 0.0, 0.06, 0.0, h)))
        E.pop()
    return (x0, x1, 0.0, z1)


def build_townhouse_flat(spec):
    W, D, t = spec["width"], spec["depth"], spec["wall"]
    floors, T = spec["floors"], spec["slab"]
    ceil, deck = spec["ceiling"], spec["roof"]["deck"]
    zones = spec["zones"]
    zc = spec["cornice"]["z"]
    E, I = hk.Builder(hk.MATERIALS, seed=11), hk.Builder(hk.MATERIALS, seed=12)
    hulls = []
    for side in ("front", "right", "back", "left"):
        fac = spec["facades"].get(side, {})
        m, L = hk.facade_frame(side, W, D)
        E.push(m)
        I.push(m)
        holes, doors = [], []
        for op in fac.get("openings", []):
            h = opening(E, I, op, t, zones, floors[0], hulls)
            holes.append(h)
            if op["kind"] == "door":
                doors.append((op["x0"], op["x1"], op["z1"] - op.get("transom", 0.0)))
        for ft in fac.get("features", []):
            if ft["kind"] == "clock":
                hk.clock_dial(E, ft["cx"], ft["cz"], ft["half"], ft["r"], ft.get("plate", "Bronze"), "Brass", "Dial", "Metal", brass="Brass")
        for k, zn in enumerate(zones):
            zh = [hh for hh in holes if hh[2] < zn["z1"] and hh[3] > zn["z0"]]
            if zn["kind"] == "blocks":
                hk.rubble_face(E, 0.0, L, zn["z0"], zn["z1"], zn["mat"], holes=zh, course=zn.get("course", 0.39),
                               length=tuple(zn.get("length", (0.45, 1.0))), chamfer=zn.get("chamfer", 0.03),
                               jitter=zn.get("jitter", 0.012), seed=7 + 13 * k + 101 * ("front", "right", "back", "left").index(side))
            else:
                hk.flat_face(E, 0.0, L, zn["z0"], zn["z1"], zn["mat"], holes=zh, cell=zn.get("cell", 0.6))
        hk.flat_face(I, t, L - t, floors[0], ceil, "Plaster", holes=holes, y=t, inward=True)
        hk.wall_core(E, L, 0.0, zc + gk.ENTABLATURE_H, t, holes=holes)
        hk.flat_face(E, t, L - t, deck, zc + gk.ENTABLATURE_H, "Trim", y=t, inward=True)          # parapet, inside
        # collision: the wall as boxes, open at the doors (up to the transom), windows closed
        top = zc + gk.ENTABLATURE_H
        cuts = sorted(doors)
        xa = 0.0
        for dx0, dx1, dz in cuts:
            hulls.append(xf(E, hk.box_pts(xa, dx0, 0.0, t, 0.0, top)))
            hulls.append(xf(E, hk.box_pts(dx0, dx1, 0.0, t, dz, top)))
            hulls.append(xf(E, hk.box_pts(dx0, dx1, -0.3, t, -0.2, floors[0])))           # threshold step
            xa = dx1
        hulls.append(xf(E, hk.box_pts(xa, L, 0.0, t, 0.0, top)))
        E.pop()
        I.pop()
    for b in spec.get("bands", []):
        hk.band_loop(E, W, D, b["z0"], b["z1"], b["proud"], b.get("mat", "Trim"), sides=b.get("sides"))
    hk.cornice_loop(E, W, D, zc, spec["cornice"].get("mat", "Trim"), wall=t, dentils=spec["cornice"].get("dentils", True))
    hk.rect(E, (t, t, deck), (W - t, t, deck), (W - t, D - t, deck), (t, D - t, deck), spec["roof"].get("mat", "Roof"), (0, 0, 1))
    hk.rect(I, (t, t, ceil), (W - t, t, ceil), (W - t, D - t, ceil), (t, D - t, ceil), "Plaster", (0, 0, -1))
    hulls.append(hk.box_pts(t, W - t, t, D - t, ceil, deck))
    for c in spec.get("chimneys", []):
        hulls += hk.chimney(E, c["x0"], c["x1"], c["y0"], c["y1"], deck, c["z1"], c.get("mat", "Brick"), c.get("cap_mat", "Gauged"), "Clay",
                            pots=c.get("pots", 2), cap_h=c.get("cap_h", 0.26), pot_h=c.get("pot_h", 0.73))
    # floors and the stair
    st = spec["stair"]
    well, sh = hk.dogleg_stair(I, None, floors, st["risers"], t, st["x_half"], st["x_land"], W - t, D - t, fw=st.get("flight_width", 1.2),
                               spine=st.get("spine", 0.12), thick=T, ceiling=ceil, guard=st.get("guard", 1.0))
    hulls += sh
    wx0, wx1, wy0, wy1 = well
    hk.rect(I, (t, t, floors[0]), (W - t, t, floors[0]), (W - t, D - t, floors[0]), (t, D - t, floors[0]), "Timber", (0, 0, 1))
    hulls.append(hk.box_pts(t, W - t, t, D - t, -0.3, floors[0]))
    for k, F in enumerate(floors[1:], start=1):
        rects = [(t, W - t, t, wy0), (wx1, W - t, wy0, D - t)]
        hk.slab_rects(I, rects, F, T, "Timber", "Plaster")
        hk.rect(I, (wx0, wy0, F - T), (wx1, wy0, F - T), (wx1, wy0, F), (wx0, wy0, F), "Plaster", (0, 1, 0))
        if k == len(floors) - 1:              # top floor: the slab edge over the back row, where no flight starts
            ysp = wy1 - st.get("flight_width", 1.2)
            hk.rect(I, (wx1, ysp, F - T), (wx1, wy1, F - T), (wx1, wy1, F), (wx1, ysp, F), "Plaster", (-1, 0, 0))
        for x0, x1, y0, y1 in rects:
            hulls.append(hk.box_pts(x0, x1, y0, y1, F - T, F))
    return E, I, hulls


# ---------------------------------------------------------------------------------------------
# townhouse_gable (house #2 on): a terraced house with a gable roof between two coped gable walls, a facade of
# zones at their own depths (a recessed rusticated ground floor), swept mouldings, architrave windows with sills,
# brackets and hoods, a grand double door, wall lanterns and an empty shell inside (spec "interior": "shell")
# ---------------------------------------------------------------------------------------------
def separate_leaf(E, hinge_x, left, w, h, y_front, z0, t, make, seed, slide=None):
    """One closed door leaf as its own mesh (DOORS), in hinge space: origin on the hinge axis at the foot, the leaf
    along +x (left hinge) or -x (right hinge), its thickness t on -y, so that it fills y_front..y_front + t when
    closed. make(B) builds the leaf in leaf space (x 0..w, y 0..t, z 0..h). slide (house #26): a sliding leaf; the
    distance (m, signed along the wall's x) it moves to open, written to doors.json instead of a yaw."""
    hinge = (hinge_x, y_front + t, z0)
    shift = gk.translate(0.0 if left else -w, -t, 0.0)
    D, P = hk.Builder(hk.MATERIALS, seed=seed), hk.Builder(hk.MATERIALS, seed=seed)
    P.stack = [E.stack[-1] @ gk.translate(*hinge)]
    for B in (D, P):
        B.push(shift)
        make(B)
        B.pop()
    m = E.stack[-1]
    DOORS.append({"builder": D, "preview": P, "hull": hk.box_pts(0.0 if left else -w, w if left else 0.0, -t, 0.0, 0.0, h),
                  "hinge": xf(E, [hinge])[0], "facade_yaw": math.degrees(math.atan2(m[1, 0], m[0, 0])), "left": left})
    if slide is not None:
        DOORS[-1]["slide"] = slide


def gable_outline(spec):
    """The roof outline over the side walls, [(y, z), ...] front to back: cornice top, gutter, front slope, the
    upright step to the ridge, back slope down to the back eave."""
    D, rf = spec["depth"], spec["roof"]
    top = spec["front"]["top"]
    yt, zt = rf["front_top"]
    eave = rf["ridge"] - rf["back_pitch"] * (D - yt)
    return [(0.0, top), (rf["gutter_y"], top), (yt, zt), (yt, rf["ridge"]), (D, eave)], eave


def build_townhouse_gable(spec):
    W, D, t = spec["width"], spec["depth"], spec["wall"]
    F0, CEIL = spec["floor"], spec["ceiling"]
    fr, rf = spec["front"], spec["roof"]
    TOP = fr["top"]
    outline, eave = gable_outline(spec)
    E, I = hk.Builder(hk.MATERIALS, seed=11), hk.Builder(hk.MATERIALS, seed=12)
    hulls = []
    dr = fr["door"]
    door_hole = (dr["x0"], dr["x1"], 0.0, dr["z_top"])
    ws = fr["window_style"]
    win_holes = [(w["x0"], w["x1"], w["z0"], w["z1"]) for w in fr["windows"]]

    # --- front (wall coordinates = house coordinates) -----------------------------------------
    for k, zn in enumerate(fr["zones"]):
        holes = [h for h in [door_hole] + win_holes if h[2] < zn["z1"] and h[3] > zn["z0"]]
        if zn["kind"] == "blocks":
            E.push(gk.translate(0.0, zn["y"], 0.0))
            hk.rubble_face(E, 0.0, W, zn["z0"], zn["z1"], zn["mat"], holes=holes, course=zn["course"], length=tuple(zn["length"]),
                           chamfer=zn["chamfer"], jitter=zn["jitter"], seed=7 + 13 * k)
            E.pop()
        else:
            hk.flat_face(E, 0.0, W, zn["z0"], zn["z1"], zn["mat"], holes=holes, y=zn["y"], cell=0.6)
        q = zn.get("quoins")
        if q:                                   # corner blocks standing proud of a recessed zone, alternating length
            n = max(1, round((zn["z1"] - zn["z0"]) / zn["course"]))
            hc = (zn["z1"] - zn["z0"]) / n
            for i in range(n):
                za, zb = zn["z0"] + i * hc + 0.006, zn["z0"] + (i + 1) * hc - 0.006
                ln = q["length"][i % 2]
                hk.block(E, 0.0, ln, q["y"], zn["y"] + 0.02, za, zb, zn["mat"], faces="yXzZ")
                hk.block(E, W - ln, W, q["y"], zn["y"] + 0.02, za, zb, zn["mat"], faces="yxzZ")
    for mo in fr["mouldings"]:
        pieces = [(0.0, W, 0.0, 1.0)]
        for bx0, bx1 in mo.get("breaks", []):          # e.g. a plinth cap stopping at the door's pedestals
            pieces = hk._minus(pieces, (bx0, bx1, -1.0, 2.0))
        for px0, px1, _a, _b in pieces:
            hk.moulding_run(E, px0, px1, mo["z"], mo["profile"], mo["mat"], y=mo["y"], hub_v=mo.get("hub_v"))
    # windows: frame and glass, reveals, architrave, sill on brackets, hood
    for w in fr["windows"]:
        x0, x1, z0, z1 = w["x0"], w["x1"], w["z0"], w["z1"]
        rec = ws["rec"]
        c, r = ws["panes"]
        hk.sash_window(E, x0, x1, z0, z1, ws["frame"], ws["glass"], c, r, y=rec, depth=ws["depth"])
        hk.reveal(E, (x0, x1, z0, z1), 0.0, rec, ws["reveal_mat"], sides="lrt")
        hk.reveal(I, (x0, x1, z0, z1), rec, t, "Plaster")
        ar = ws["architrave"]
        hk.frame_run(E, x0, x1, z0, z1, ar["profile"], ar["mat"])
        aw = max(p[0] for p in ar["profile"])
        s = ws["sill"]
        zs = z0 - s["drop"]
        hk.sill(E, x0 - s["ext"], x1 + s["ext"], zs, s["mat"], h=s["h"], proud=s["proud"], back=rec)
        b = ws["brackets"]
        zb1 = zs - s["h"] - b["gap"]
        for bx0 in (x0 - aw, x1 + aw - b["w"]):
            hk.block(E, bx0, bx0 + b["w"], -b["proud"], 0.0, zb1 - b["h"], zb1, b["mat"], faces="xXyzZ")
        hd = ws["hood"]
        hk.moulding_run(E, x0 - hd["ext"], x1 + hd["ext"], z1 + aw + hd["gap"] - 0.02, hd["profile"], hd["mat"])
    # door: steps, pedestals, pilasters with sunk panels, consoles, architrave, hood, reveals, transom, two leaves
    for st in dr["steps"]:
        hk.block(E, st["x0"], st["x1"], st["y0"], t, st["z0"], st["z1"], st["mat"], faces="xXyZ")
        hulls.append(hk.box_pts(st["x0"], st["x1"], st["y0"], t, st["z0"], st["z1"]))
    pd = dr["pedestals"]
    yg = fr["zones"][1]["y"]                  # the plane of the recessed ground floor
    for px0, px1 in pd["x"]:
        hk.block(E, px0, px1, pd["front"], yg, 0.0, pd["z1"], pd["mat"], faces="xXyZ")
        hk.block(E, px0, px1, pd["cap_front"], yg, pd["z1"], pd["cap"], pd["mat"], faces="xXyZ")
        hulls.append(hk.box_pts(px0, px1, pd["front"], yg, 0.0, pd["cap"]))
    pl = dr["pilasters"]
    for px0, px1 in pl["x"]:
        m, pz = pl["panel_margin"], pl["panel_z"]
        panel = (px0 + m, px1 - m, pz[0], pz[1])
        hk.flat_face(E, px0, px1, pl["z0"], pl["z1"], pl["mat"], holes=[panel], y=pl["front"])
        hk.flat_face(E, *panel, pl["mat"], y=pl["panel_front"])
        hk.reveal(E, panel, pl["front"], pl["panel_front"], pl["mat"])
        hk.block(E, px0, px1, pl["front"], yg, pl["z0"], pl["z1"], pl["mat"], faces="xX")
        hulls.append(hk.box_pts(px0, px1, pl["front"], yg, pl["z0"], pl["z1"]))
    cs = dr["consoles"]
    for cx in cs["x"]:
        hk.console(E, cx, cs["y_wall"], cs["z_top"], cs["mat"], out=cs["out"], height=cs["height"], width=cs["width"])
    ar = dr["architrave"]
    hk.frame_run(E, dr["x0"], dr["x1"], ar["z0"], dr["z_top"], ar["profile"], ar["mat"], y=ar["y"])
    hd = dr["hood"]
    hk.moulding_run(E, hd["x0"], hd["x1"], hd["z"], hd["profile"], hd["mat"], y=hd["y"], hub_v=hd.get("hub_v"))
    x0, x1, zf, ztop = dr["x0"], dr["x1"], dr["z_floor"], dr["z_top"]
    ly, lt, ltop = dr["leaf_y"], dr["leaf_t"], dr["leaf_top"]
    tr = dr["transom"]
    hk.reveal(E, (x0, x1, zf, ztop), yg, ly, dr["reveal_mat"], sides="lrt")
    hk.reveal(E, (x0, x1, ltop, ztop), ly, tr["back_y"], dr["reveal_mat"], sides="lrt")
    hk.reveal(I, (x0, x1, zf, ltop), ly + lt, t, "Plaster", sides="lr")
    hk.reveal(I, (x0, x1, zf, ztop), tr["back_y"], t, "Plaster", sides="t")
    hk.reveal(I, (x0, x1, ltop, ztop), tr["back_y"], t, "Plaster", sides="lr")
    # transom: a studded rail, then two lattice lights either side of a mullion, in an iron frame
    fm = dr["frame_mat"]
    xm = (x0 + x1) / 2
    lights = [(x0 + tr["side"], xm - tr["mullion"] / 2, tr["rail_top"], tr["grille_top"]),
              (xm + tr["mullion"] / 2, x1 - tr["side"], tr["rail_top"], tr["grille_top"])]
    hk.flat_face(E, x0, x1, ltop, ztop, fm, holes=lights, y=ly)
    hk.flat_face(E, x0, x1, ltop, ztop, fm, holes=lights, y=tr["back_y"], inward=True)
    hk.rect(E, (x0, ly, ltop), (x1, ly, ltop), (x1, tr["back_y"], ltop), (x0, tr["back_y"], ltop), fm, (0, 0, -1))
    for lx0, lx1, lz0, lz1 in lights:
        hk.reveal(E, (lx0, lx1, lz0, lz1), ly, tr["back_y"], fm)
        for yy, want in ((tr["glass_y"] - 0.001, (0, -1, 0)), (tr["glass_y"] + 0.001, (0, 1, 0))):
            hk.rect(E, (lx0, yy, lz0), (lx1, yy, lz0), (lx1, yy, lz1), (lx0, yy, lz1), "Glass", want)
        hk.lattice_bars(E, lx0, lx1, lz0, lz1, tr["lattice"], 0.025, tr["glass_y"] - 0.003, tr["glass_y"] - 0.025, fm)
    zr = (ltop + tr["rail_top"]) / 2
    n = int((x1 - x0 - 0.2) / 0.12)
    for j in range(n + 1):
        sx = x0 + 0.1 + (x1 - x0 - 0.2) * j / n
        hk.block(E, sx - 0.0175, sx + 0.0175, ly - 0.0175, ly, zr - 0.0175, zr + 0.0175, fm, faces="xXyzZ")
    # the two leaves, each its own mesh hinged at the jamb
    wl = (x1 - x0 - 0.01) / 2
    hl = ltop - zf - 0.005
    rows = [tuple(r) for r in dr["panel_rows"]]
    sh, sm = dr["stile"]["hinge"], dr["stile"]["meeting"]
    rg = dr["ring"]
    for k, left in enumerate((True, False)):
        stile = (sh, sm) if left else (sm, sh)
        rx = rg["from_hinge"] if left else wl - rg["from_hinge"]

        def make(B, stile=stile, rx=rx):
            hk.studded_leaf(B, wl, hl, fm, dr["panel_mat"], rows, t=lt, stile=stile, ring=(rx, rg["z"], rg["r"]))
        separate_leaf(E, (x0 + 0.005) if left else (x1 - 0.005), left, wl, hl, ly, zf, lt, make, seed=31 + k)
    # lanterns
    for ln in fr["lanterns"]:
        hk.wall_lantern(E, ln["x"], fr["lantern_wall_y"], ln["z"], ln["out"], fm, "Lamp")
    holes = [door_hole] + win_holes
    hk.wall_core(E, W, 0.0, TOP, t, holes=holes)
    hk.flat_face(I, t, W - t, F0, CEIL, "Plaster", holes=[(x0, x1, zf, ztop)] + win_holes, y=t, inward=True)
    hulls += [hk.box_pts(0.0, x0, 0.0, t, 0.0, TOP), hk.box_pts(x1, W, 0.0, t, 0.0, TOP), hk.box_pts(x0, x1, 0.0, t, ztop, TOP)]

    # --- sides: zones from the front zones' heights, each starting behind the front at its own depth; the gable above
    sd = spec["sides"]
    bands = sorted([(z["z0"], z["z1"], z["side_y"], z) for z in fr["zones"]] + [(g["z0"], g["z1"], g["side_y"], None) for g in fr["gaps"]])
    for side in ("right", "left"):
        m, L = hk.facade_frame(side, W, D)
        E.push(m)
        I.push(m)
        for k, (za, zb, sy, zn) in enumerate(bands):
            xa, xb = (sy, L) if side == "right" else (0.0, L - sy)
            if zn is not None and zn["kind"] == "blocks":
                hk.rubble_face(E, xa, xb, za, zb, sd["mat"], course=zn["course"], length=tuple(sd["length"]), chamfer=sd["chamfer"],
                               jitter=sd["jitter"], seed=101 + 7 * k + (0 if side == "right" else 50))
            else:
                hk.flat_face(E, xa, xb, za, zb, zn["mat"] if zn is not None else sd["mat"], cell=0.6)
        hk.wall_core(E, L, 0.0, TOP, t)
        hk.flat_face(I, t, L - t, F0, CEIL, "Plaster", y=t, inward=True)
        E.pop()
        I.pop()
    for X, nx in ((0.0, -1.0), (W, 1.0)):
        for (ya, za), (yb, zb) in zip(outline, outline[1:]):
            if yb - ya > 1e-6:
                hk.rect(E, (X, ya, TOP), (X, yb, TOP), (X, yb, zb + rf["coping"]["h"]), (X, ya, za + rf["coping"]["h"]), sd["gable_mat"], (nx, 0, 0))
        hulls.append(hk.box_pts(min(X, X - nx * t), max(X, X - nx * t), 0.0, D, 0.0, TOP))
    cp = rf["coping"]
    hk.gable_coping(E, 0.0, cp["w"], outline, cp["h"], cp["mat"], (1, 0, 0))
    hk.gable_coping(E, W - cp["w"], W, outline, cp["h"], cp["mat"], (-1, 0, 0))

    # --- back ------------------------------------------------------------------------------
    bk = spec["back"]
    m, L = hk.facade_frame("back", W, D)
    E.push(m)
    I.push(m)
    hk.rubble_face(E, 0.0, L, 0.0, eave, bk["mat"], course=bk["course"], length=tuple(bk["length"]), chamfer=bk["chamfer"],
                   jitter=bk["jitter"], seed=301)
    hk.wall_core(E, L, 0.0, eave, t)
    hk.flat_face(I, t, L - t, F0, CEIL, "Plaster", y=t, inward=True)
    E.pop()
    I.pop()
    fa = bk["fascia"]
    hk.block(E, 0.0, W, D, D + fa["proud"], eave - fa["drop"], eave + fa["rise"], fa["mat"], faces="xXYzZ")
    hulls.append(hk.box_pts(0.0, W, D - t, D, 0.0, eave))

    # --- roof between the copings ----------------------------------------------------------
    c = cp["w"]
    gy = rf["gutter_y"]
    yt, zt = rf["front_top"]
    hk.rect(E, (c, 0.0, TOP), (W - c, 0.0, TOP), (W - c, gy, TOP), (c, gy, TOP), rf["mat"], (0, 0, 1))
    hk.rect(E, (c, gy, TOP), (W - c, gy, TOP), (W - c, yt, zt), (c, yt, zt), rf["mat"], (0, -(zt - TOP), yt - gy))
    hk.rect(E, (c, yt, zt), (W - c, yt, zt), (W - c, yt, rf["ridge"]), (c, yt, rf["ridge"]), rf["step_mat"], (0, -1, 0))
    hk.rect(E, (c, yt, rf["ridge"]), (W - c, yt, rf["ridge"]), (W - c, D, eave), (c, D, eave), rf["mat"], (0, rf["ridge"] - eave, D - yt))
    lp = rf["lip"]
    hk.block(E, c, W - c, yt - lp["proud"], yt, lp["z0"], rf["ridge"], rf["step_mat"], faces="xXyzZ")
    fl = rf["flashing"]
    hk.block(E, c, W - c, fl["y0"], fl["y1"], TOP, TOP + fl["h"], fl["mat"], faces="yYZ")
    rb = rf["ribs"]
    for xc in rb["x"]:
        hk.slope_rib(E, xc, rb["w"], (gy, TOP), (yt, zt), rb["h"], rb["mat"])
    hulls.append([(x, y, z) for x in (0.0, W) for y, z in ((0.0, CEIL), (0.0, TOP), (gy, TOP), (yt, zt), (yt, CEIL))])
    hulls.append([(x, y, z) for x in (0.0, W) for y, z in ((yt, CEIL), (yt, rf["ridge"]), (D, eave), (D, CEIL))])
    for ch in spec.get("chimneys", []):
        hulls += hk.chimney(E, ch["x0"], ch["x1"], ch["y0"], ch["y1"], ch["z0"], ch["z1"], ch["mat"], ch["cap_mat"], "Clay",
                            pots=ch["pots"], cap_h=ch["cap_h"], pot_h=ch["pot_h"], pot_r=ch["pot_r"])

    # --- inside: one empty room (floor at the threshold, ceiling under the roof) ----------------
    hk.rect(I, (t, t, F0), (W - t, t, F0), (W - t, D - t, F0), (t, D - t, F0), "Timber", (0, 0, 1))
    hk.rect(I, (t, t, CEIL), (W - t, t, CEIL), (W - t, D - t, CEIL), (t, D - t, CEIL), "Plaster", (0, 0, -1))
    hulls.append(hk.box_pts(t, W - t, t, D - t, -0.3, F0))
    return E, I, hulls


# ---------------------------------------------------------------------------------------------
# townhouse_terrace (house #3 on): a flat-roofed house behind a cornice, a roof railing round the terrace and an
# optional clock cupola on it; a rusticated ground floor (plinth, shop windows, recessed door, fascia, corbels)
# standing a little proud of ashlar upper floors with corner pilasters, bands, windows with architraves, sills and
# hoods on every side; an optional two-storey cast-iron balcony across the front. Inside: one empty shell.
# ---------------------------------------------------------------------------------------------
def terrace_ground(E, I, fac, spec, L, main, hulls):
    """Plinth, plinth cap, rusticated blocks and frieze of one side's ground floor, with its shop windows and door
    (main sides). Returns the holes to leave in the wall core and the inner face, and the door cut for collision."""
    t, F0 = spec["wall"], spec["floor"]
    pl, gr = spec["plinth"], spec["ground"]
    gp = gr["proud"] if main else 0.0
    pp = pl["proud"] if main else pl["side_proud"]
    pext = pl["side_proud"] if main else pl["proud"]            # past the corner, to the neighbouring side's faces
    gext = 0.0 if main else gr["proud"]
    holes_ext, holes_core, cut = [], [], None
    plinth_holes, cap_breaks = [], []
    sh = fac.get("shop")
    for x0, x1 in (sh["windows"] if sh else []):
        zs, zg, z1, ztr = sh["z_sill"], sh["z_glass"], sh["z1"], sh["transom"]
        yr, fr = sh["frame_y"], sh["frame_depth"]
        plinth_holes.append((x0, x1, 0.0, pl["z1"]))
        cap_breaks.append((x0 - 0.04, x1 + 0.04))
        holes_ext.append((x0, x1, 0.0, z1))
        holes_core.append((x0, x1, zg, z1))
        hk.flat_face(E, x0, x1, 0.0, zs, pl["mat"], y=sh["riser_y"])                          # stallriser
        hk.reveal(E, (x0, x1, 0.0, zs), -pp, sh["riser_y"], pl["mat"], sides="lr")
        hk.block(E, x0 - 0.04, x1 + 0.04, -pp - 0.02, yr, zs, zg, sh["sill_mat"], faces="xXyzZ")
        hk.sash_window(E, x0, x1, zg, ztr, "Metal", "Glass", sh["panes"][0], sh["panes"][1], y=yr, depth=fr, fw=sh["fw"], meeting=False)
        hk.sash_window(E, x0, x1, ztr, z1, "Metal", "Glass", sh["transom_panes"], 1, y=yr, depth=fr, fw=sh["fw"], meeting=False)
        hk.reveal(E, (x0, x1, zg, z1), -gp, yr, gr["mat"], sides="lrt")
        hk.reveal(I, (x0, x1, zg, z1), yr + fr, t, "Plaster")
    dr = fac.get("door")
    if dr:
        x0, x1, z1 = dr["x0"], dr["x1"], dr["z1"]
        fw, ly, lt, ltop = dr["frame"], dr["leaf_y"], dr["leaf_t"], dr["leaf_top"]
        pi = dr["pilasters"]
        px0, px1 = x0 - pi["w"], x1 + pi["w"]
        plinth_holes.append((px0, px1, 0.0, pl["z1"]))
        cap_breaks.append((px0, px1))
        holes_ext.append((x0, x1, 0.0, z1))
        holes_core.append((x0, x1, 0.0, z1))
        cut = (x0, x1, z1)
        hk.block(E, px0, x0, -pp, -gp, 0.0, pi["z1"], pi["mat"], faces="xyZ")
        hk.block(E, x1, px1, -pp, -gp, 0.0, pi["z1"], pi["mat"], faces="XyZ")
        hk.reveal(E, (x0, x1, 0.0, z1), -pp, ly - 0.04, dr["reveal_mat"], sides="lr")
        hk.reveal(E, (x0, x1, 0.0, z1), -gp, ly - 0.04, dr["reveal_mat"], sides="t")
        hk.reveal(I, (x0, x1, F0, z1), ly + lt, t, "Plaster", sides="lrt")
        for st in dr["steps"]:
            hk.block(E, x0, x1, st["y0"], ly + lt, st["z0"], st["z1"], st["mat"], faces=("xXyZ" if st["y0"] < -pp else "yZ"))
            hulls.append(hk.box_pts(x0, x1, st["y0"], ly + lt, st["z0"] - 0.1, st["z1"]))
        for a, b in ((x0, x0 + fw), (x1 - fw, x1)):                                              # jambs
            hk.block(E, a, b, ly - 0.04, ly + lt, F0, ltop, dr["frame_mat"], faces="xXy")
        hk.sash_window(E, x0, x1, ltop, z1, "Metal", "Glass", dr["transom_panes"], 1, y=ly - 0.04, depth=lt + 0.04, fw=fw, meeting=False)
        w, h = x1 - x0 - 2 * fw - 0.01, ltop - F0 - 0.005
        left = dr.get("hinge", "left") == "left"

        def make(B, w=w, h=h):
            hk.panel_leaf(B, w, h, "Door", t=lt, cols=dr["cols"], rows=dr["rows"])
        separate_leaf(E, (x0 + fw + 0.005) if left else (x1 - fw - 0.005), left, w, h, ly, F0, lt, make, seed=31 + len(DOORS))
    fa = fac.get("fascia")
    if fa:
        hk.block(E, fa["x0"], fa["x1"], -gp - fa["proud"], -gp, fa["z0"], fa["z1"], fa["mat"], faces="xXyzZ")
    co = fac.get("corbels")
    if co:
        for cx in co["x"]:
            hk.console(E, cx, -gp, co["z_top"], co["mat"], out=co["out"], height=co["height"], width=co["width"])
    # plinth, its cap, the rusticated blocks and the frieze
    hk.flat_face(E, -pext, L + pext, 0.0, pl["z1"], pl["mat"], holes=plinth_holes, y=-pp, cell=0.6)
    pieces = [(-pext, L + pext, 0.0, 1.0)]
    for bx0, bx1 in cap_breaks:
        pieces = hk._minus(pieces, (bx0, bx1, -1.0, 2.0))
    for a, b, _c, _d in pieces:
        hk.moulding_run(E, a, b, pl["z1"], [[0, 0], [pp - gp, 0], [0, pl["cap_h"]]], pl["mat"], y=-gp, hub_v=0.02)
    E.push(gk.translate(0.0, -gp, 0.0))
    hk.rubble_face(E, -gext, L + gext, gr["z0"], gr["z1"], gr["mat"], holes=holes_ext, course=gr["course"], length=tuple(gr["length"]),
                   chamfer=gr["chamfer"], jitter=gr["jitter"], seed=7 + int(L * 10) + (0 if main else 3))
    E.pop()
    fz = gr["frieze"]
    hk.flat_face(E, -gext, L + gext, gr["z1"], fz["z1"], fz["mat"], holes=holes_ext, y=-gp, cell=0.6)
    return holes_core, cut


def terrace_windows(E, I, fac, spec):
    """The upper windows of one side: frame and glass, reveals, architrave, sill, hood. Returns their holes."""
    ws, t = spec["window_style"], spec["wall"]
    holes = []
    for z0, z1 in spec["storeys"]:
        for x0, x1 in fac.get("windows", []):
            holes.append((x0, x1, z0, z1))
            rec = ws["rec"]
            c, r = ws["panes"]
            hk.sash_window(E, x0, x1, z0, z1, ws["frame"], ws["glass"], c, r, y=rec, depth=ws["depth"])
            hk.reveal(E, (x0, x1, z0, z1), 0.0, rec, ws["reveal_mat"], sides="lrt")
            hk.reveal(I, (x0, x1, z0, z1), rec, t, "Plaster")
            ar = ws["architrave"]
            hk.frame_run(E, x0, x1, z0, z1, ar["profile"], ar["mat"])
            aw = max(p[0] for p in ar["profile"])
            s = ws["sill"]
            hk.sill(E, x0 - s["ext"], x1 + s["ext"], z0, s["mat"], h=s["h"], proud=s["proud"], back=rec)
            hd = ws["hood"]
            hk.moulding_run(E, x0 - hd["ext"], x1 + hd["ext"], z1 + aw, hd["profile"], hd["mat"])
    return holes


def terrace_pilasters(E, spec, L, main):
    """Corner pilasters of one side, with a sunk panel per storey; on the front and back they wrap the corners."""
    pi = spec["pilasters"]
    pr, w = pi["proud"], pi["w"]
    e = pr if main else 0.0
    for px0, px1, (p0, p1) in ((-e, w, pi["panel"]), (L - w, L + e, (L - pi["panel"][1], L - pi["panel"][0]))):
        panels = [(p0, p1, za, zb) for za, zb in pi["panels_z"]]
        hk.flat_face(E, px0, px1, pi["z0"], pi["z1"], pi["mat"], holes=panels, y=-pr)
        for pn in panels:
            hk.flat_face(E, *pn, pi["mat"], y=-pr + pi["sunk"])
            hk.reveal(E, pn, -pr, -pr + pi["sunk"], pi["mat"])
        hk.block(E, px0, px1, -pr, 0.0, pi["z0"], pi["z1"], pi["mat"], faces="xXz")


def terrace_balcony(E, spec, hulls):
    """Two-storey cast-iron balcony across the front (house coordinates = front wall coordinates)."""
    bc = spec["balcony"]
    mat, smat = bc["mat"], bc["slab_mat"]
    bx0, bx1, yf, yr = bc["x0"], bc["x1"], bc["front"], bc["rail_y"]
    posts, nh = bc["posts"], bc["nosing"]
    for lv in bc["levels"]:
        za, zb = lv["slab"]
        hk.block(E, bx0, bx1, yf, 0.0, za + nh, zb, smat, faces="xXyzZ")
        hk.block(E, bx0 + 0.06, bx1 - 0.06, yf + 0.06, 0.0, za, za + nh, smat, faces="xXyz")
        hulls.append(hk.box_pts(bx0, bx1, yf, 0.0, za, zb))
    (la, lb), (ua, ub) = bc["levels"][0]["slab"], bc["levels"][1]["slab"]
    for k, lv in enumerate(bc["levels"]):
        zs, zt = lv["slab"][1], lv["rail_top"]
        pw = 0.13 if k == 0 else 0.10
        for pa, pb in zip(posts, posts[1:]):                                                  # front run
            hk.lace_panel(E, pa + pw / 2, pb - pw / 2, zs + 0.04, zt, yr, mat, pitch=bc["lace_pitch"])
        for px, rz in ((posts[0], -90.0), (posts[-1], 90.0)):                                 # returns to the wall
            E.push(gk.translate(px, 0.0, 0.0) @ gk.rot_z(rz))
            a, b = (0.03, -yr - pw / 2) if rz < 0 else (yr + pw / 2, -0.03)
            hk.lace_panel(E, a, b, zs + 0.04, zt, 0.0, mat, pitch=bc["lace_pitch"])
            E.pop()
    for px in posts:
        hk.cast_column(E, px, yr, lb, ua, mat, r=bc["column_r"])
        hk.newel(E, px, yr, ub, bc["newel_top"], mat)
    for pa, pb in zip(posts, posts[1:]):
        hk.spandrel(E, pa + 0.07, pb - 0.07, bc["spring"], bc["crown"], ua, yr, mat)
    for px, rz in ((posts[0], -90.0), (posts[-1], 90.0)):
        E.push(gk.translate(px, 0.0, 0.0) @ gk.rot_z(rz))
        a, b = (0.03, -yr - 0.07) if rz < 0 else (yr + 0.07, -0.03)
        hk.spandrel(E, a, b, bc["spring"] + 0.3, bc["crown"], ua, 0.0, mat)
        E.pop()


def terrace_cupola(E, spec, hulls):
    """Square clock cupola on the roof: base, walls with corner piers, a band, the clock on the front and plain
    dials on the other faces, a cornice, a tiled pyramid with an arched dormer, iron pinnacles and a finial."""
    cu = spec["cupola"]
    cx, cy, F, z0, z1 = cu["cx"], cu["cy"], cu["face"], cu["z0"], cu["z1"]
    mat, trim = cu["mat"], cu["trim"]
    P, pw = cu["pier"]["half"], cu["pier"]["w"]
    corners = {"front": ((cx - F, cy - F), (cx + F, cy - F)), "right": ((cx + F, cy - F), (cx + F, cy + F)),
               "back": ((cx + F, cy + F), (cx - F, cy + F)), "left": ((cx - F, cy + F), (cx - F, cy - F))}
    cl = cu["clock"]
    for side, (p0, p1) in corners.items():
        m, L = gk.wall_frame(p0, p1)
        E.push(m)
        hk.flat_face(E, 0.0, L, z0, z1, mat, cell=0.6)
        if side == "front":
            hk.clock_dial(E, L / 2, cl["cz"], cl["half"], cl["r"], trim, cl["ring"], "Dial", cl["marks"], brass=cl["marks"], rosette=trim, centre="Dial")
        else:
            hk.blank_dial(E, L / 2, cl["cz"], cl["half"], cl["r"], trim, trim, "Dial")
        E.pop()
    for sx in (-1, 1):
        for sy in (-1, 1):
            xa, xb = sorted((cx + sx * (P - pw), cx + sx * P))
            ya, yb = sorted((cy + sy * (P - pw), cy + sy * P))
            hk.block(E, xa, xb, ya, yb, z0, z1, mat, faces="xXyYZ")
    for (za, zb), out in ((cu["base"]["z"], cu["base"]["out"]), (cu["band"]["z"], cu["band"]["out"])):
        h = P + out                                   # round the piers
        hk.block(E, cx - h, cx + h, cy - h, cy + h, za, zb, trim, faces="xXyYzZ")
    E.sweep([(cx - F, cy - F, z1), (cx + F, cy - F, z1), (cx + F, cy + F, z1), (cx - F, cy + F, z1)], [cu["cornice"]], trim, closed=True)
    ztop = z1 + max(v for _u, v in cu["cornice"])
    rf = cu["roof"]
    hk.pyramid_roof(E, cx, cy, rf["half"], ztop, rf["apex"], rf["mat"], pitch=rf["pitch"])
    dm = cu["dormer"]
    hk.arched_block(E, cx, dm["w"], ztop, dm["z_spring"], cy - dm["front"], cy - dm["back"], trim)
    E.push(gk.translate(cx, cy - dm["front"], dm["rosette_z"]) @ gk.FACE_OUT)
    gk.rosette(E, trim, dm["w"] * 0.26, 0.05, petals=8, layers=2)
    E.pop()
    pn = cu["pinnacles"]
    for sx in (-1, 1):
        for sy in (-1, 1):
            E.push(gk.translate(cx + sx * pn["at"], cy + sy * pn["at"], ztop))
            gk.obelisk(E, pn["mat"], pn["h"], half=pn["half"])
            E.pop()
    fn = cu["finial"]
    hk.iron_finial(E, cx, cy, rf["apex"] - 0.12, fn["top"], fn["mat"])
    hulls.append(hk.box_pts(cx - P, cx + P, cy - P, cy + P, z0, ztop))
    hulls.append([(cx + sx * rf["half"], cy + sy * rf["half"], ztop) for sx in (-1, 1) for sy in (-1, 1)] + [(cx, cy, rf["apex"])])


def build_townhouse_terrace(spec):
    W, D, t = spec["width"], spec["depth"], spec["wall"]
    F0, CEIL, TOP = spec["floor"], spec["ceiling"], spec["top"]
    up = spec["upper"]
    E, I = hk.Builder(hk.MATERIALS, seed=11), hk.Builder(hk.MATERIALS, seed=12)
    hulls = []
    for k, side in enumerate(("front", "right", "back", "left")):
        fac = spec["facades"].get(side, {})
        main = side in ("front", "back")
        m, L = hk.facade_frame(side, W, D)
        E.push(m)
        I.push(m)
        ground_holes, cut = terrace_ground(E, I, fac, spec, L, main, hulls)
        win = terrace_windows(E, I, fac, spec)
        hk.rubble_face(E, 0.0, L, up["z0"], up["z1"], up["mat"], holes=win, course=up["course"], length=tuple(up["length"]),
                       chamfer=up["chamfer"], jitter=up["jitter"], seed=41 + 17 * k)
        terrace_pilasters(E, spec, L, main)
        holes = ground_holes + win
        hk.wall_core(E, L, 0.0, TOP, t, holes=holes)
        hk.flat_face(I, t, L - t, F0, CEIL, "Plaster", holes=holes, y=t, inward=True)
        if cut:
            dx0, dx1, dz = cut
            hulls += [xf(E, hk.box_pts(0.0, dx0, 0.0, t, 0.0, TOP)), xf(E, hk.box_pts(dx1, L, 0.0, t, 0.0, TOP)),
                      xf(E, hk.box_pts(dx0, dx1, 0.0, t, dz, TOP))]
        else:
            hulls.append(xf(E, hk.box_pts(0.0, L, 0.0, t, 0.0, TOP)))
        # cornice dentils
        cn = spec["cornice"]
        dt = cn["dentils"]
        n = max(1, int(L / dt["pitch"]))
        for j in range(n):
            xc = (j + 0.5) * L / n
            hk.block(E, xc - dt["w"] / 2, xc + dt["w"] / 2, -dt["u1"], -dt["u0"], cn["z"] + dt["v0"], cn["z"] + dt["v1"], cn["mat"], faces="xXyz")
        # roof railing, set in from the cornice's inner edge
        rr = spec["roof"]["railing"]
        hk.iron_railing(E, rr["inset"], L - rr["inset"], rr["inset"], TOP, rr["h"], rr["mat"], pitch=rr["pitch"])
        hulls.append(xf(E, hk.box_pts(rr["inset"], L - rr["inset"], rr["inset"] - 0.03, rr["inset"] + 0.03, TOP, TOP + rr["h"])))
        E.pop()
        I.pop()
    for b in spec["bands"]:
        hk.band_loop(E, W, D, b["z0"], b["z1"], b["proud"], b["mat"])
    cn = spec["cornice"]
    E.sweep([(x, y, cn["z"]) for x, y in hk.plan_loop(W, D)], [cn["profile"]], cn["mat"], closed=True)
    rf = spec["roof"]
    hk.rect(E, (0.0, 0.0, TOP), (W, 0.0, TOP), (W, D, TOP), (0.0, D, TOP), rf["mat"], (0, 0, 1))
    hulls.append(hk.box_pts(t, W - t, t, D - t, CEIL, TOP))
    rr = rf["railing"]
    po = rr["post"]
    for x in (rr["inset"], W - rr["inset"]):
        for y in (rr["inset"], D - rr["inset"]):
            hw = po["w"] / 2
            hk.block(E, x - hw, x + hw, y - hw, y + hw, TOP, TOP + po["h"], rr["mat"], faces="xXyYZ")
            hk.block(E, x - hw - 0.03, x + hw + 0.03, y - hw - 0.03, y + hw + 0.03, TOP + po["h"], TOP + po["h"] + 0.06, rr["mat"])
            E.push(gk.translate(x, y, TOP + po["h"] + 0.06))
            gk.obelisk(E, rr["mat"], po["spire"], half=hw * 0.8)
            E.pop()
    if spec.get("balcony"):
        terrace_balcony(E, spec, hulls)
    if spec.get("cupola"):
        terrace_cupola(E, spec, hulls)
    # inside: one empty room
    hk.rect(I, (t, t, F0), (W - t, t, F0), (W - t, D - t, F0), (t, D - t, F0), "Timber", (0, 0, 1))
    hk.rect(I, (t, t, CEIL), (W - t, t, CEIL), (W - t, D - t, CEIL), (t, D - t, CEIL), "Plaster", (0, 0, -1))
    hulls.append(hk.box_pts(t, W - t, t, D - t, -0.3, F0))
    return E, I, hulls


# ---------------------------------------------------------------------------------------------
# townhouse_mansard (house #4 on): rubble walls with quoins and bands under a gambrel (mansard) roof between two
# stone gables, gable windows, gabled dormers on the front slope, a timber shopfront (pilasters, shop windows with
# stallrisers, a glazed shop door, fascia, consoles, cornice) and casement windows with sills and lintels. One
# empty shell inside.
# ---------------------------------------------------------------------------------------------
def mansard_profile(spec):
    """The roof's top line [(y, z), ...] from the front eave over the ridge to the back eave: the spec's front points,
    the ridge at D/2 and the front points mirrored to the back."""
    D, rf = spec["depth"], spec["roof"]
    front = [tuple(p) for p in rf["profile"]]
    return front + [(D / 2, rf["ridge"])] + [(D - y, z) for y, z in reversed(front)]


def roof_z(prof, y):
    ys, zs = zip(*prof)
    return float(np.interp(y, ys, zs))


def mansard_windows(E, I, fac, spec, t):
    """Casement windows on the upper storeys of one side: frame and glass, reveals, flat architrave, sill, lintel."""
    ws = spec["window_style"]
    holes = []
    for z0, z1, panes in spec["storeys"]:
        for x0, x1 in fac.get("windows", []):
            holes.append((x0, x1, z0, z1))
            rec = ws["rec"]
            hk.sash_window(E, x0, x1, z0, z1, ws["frame"], ws["glass"], panes[0], panes[1], y=rec, depth=ws["depth"], fw=ws["fw"], meeting=False)
            hk.reveal(E, (x0, x1, z0, z1), 0.0, rec, ws["reveal_mat"], sides="lrt")
            hk.reveal(I, (x0, x1, z0, z1), rec, t, "Plaster")
            ar = ws["architrave"]
            hk.frame_run(E, x0, x1, z0, z1, ar["profile"], ar["mat"])
            s = ws["sill"]
            hk.sill(E, x0 - s["ext"], x1 + s["ext"], z0 - s["drop"], s["mat"], h=s["h"], proud=s["proud"], back=rec)
            hk.block(E, x0, x1, 0.0, rec, z0 - s["drop"], z0, s["mat"], faces="Z")                  # the sill's top under the frame
            ln = ws["lintel"]
            hk.lintel(E, x0 - ln["ext"], x1 + ln["ext"], z1 + ln["gap"], z1 + ln["gap"] + ln["h"], ln["mat"], proud=ln["proud"])
    return holes


def mansard_shop(E, I, spec, t, F0):
    """The timber shopfront across the front ground floor (wall coordinates = house coordinates). Returns the holes it
    leaves in the wall core and inner face, and the door cut (x0, x1, z) for collision."""
    sp = spec["shop"]
    mat = sp["mat"]
    pf, fy, fd = sp["pilasters"]["front"], sp["frame_y"], sp["frame_depth"]
    holes = []
    for px0, px1 in sp["pilasters"]["x"]:
        hk.block(E, px0, px1, pf, fy, 0.0, sp["pilasters"]["z1"], mat, faces="xXy")
    for win in sp["windows"]:
        x0, x1 = win["x"]
        holes.append((x0, x1, sp["z_glass"], sp["z1"]))
        hk.sash_window(E, x0, x1, sp["z_glass"], sp["z1"], "Metal", "Glass", win["panes"][0], win["panes"][1], y=fy, depth=fd, fw=sp["fw"],
                       meeting=False)
        hk.reveal(I, (x0, x1, sp["z_glass"], sp["z1"]), fy + fd, t, "Plaster")
        hk.block(E, x0, x1, sp["sill_front"], fy, sp["z_sill"], sp["z_glass"], mat, faces="yzZ")            # sill
        rs = sp["riser"]
        m = rs["margin"]
        panel = (x0 + m, x1 - m, m, sp["z_sill"] - m)
        hk.flat_face(E, x0, x1, 0.0, sp["z_sill"], mat, holes=[panel], y=rs["y"])
        hk.flat_face(E, *panel, mat, y=rs["y"] + rs["sunk"])
        hk.reveal(E, panel, rs["y"], rs["y"] + rs["sunk"], mat)
    # the door: the whole bay between two pilasters, a flush head panel, thin jambs, threshold and a glazed leaf
    dr = sp["door"]
    x0, x1, zh, hy = dr["x0"], dr["x1"], dr["head"], dr["head_y"]
    jw, ly, lt = dr["jamb"], dr["leaf_y"], dr["leaf_t"]
    hk.flat_face(E, x0, x1, zh, sp["z1"], mat, y=hy)
    hk.reveal(E, (x0, x1, 0.0, zh), fy, ly, mat, sides="lr")
    hk.reveal(E, (x0, x1, 0.0, zh), hy, ly, mat, sides="t")
    hk.reveal(I, (x0, x1, F0, zh), ly + lt, t, "Plaster", sides="lrt")
    for a, b in ((x0, x0 + jw), (x1 - jw, x1)):
        hk.block(E, a, b, ly - 0.06, ly + lt, F0, zh, mat, faces="xXy")
    hk.block(E, x0, x1, pf, t, 0.0, F0, dr["threshold"], faces="xXyZ")
    w, h = x1 - x0 - 2 * jw - 0.01, zh - F0 - 0.005
    left = dr.get("hinge", "left") == "left"

    def make(B, w=w, h=h):
        hk.glazed_leaf(B, w, h, "Door", "Glass", "Door", t=lt, light=tuple(dr["light"]), grid=tuple(dr["grid"]), panel_z=tuple(dr["panels"]))
    separate_leaf(E, (x0 + jw + 0.005) if left else (x1 - jw - 0.005), left, w, h, ly, F0, lt, make, seed=31 + len(DOORS))
    holes.append((x0, x1, 0.0, zh))
    # fascia, consoles, cornice
    fa = sp["fascia"]
    hk.block(E, fa["x0"], fa["x1"], fa["front"], fy, fa["z0"], fa["z1"], mat, faces="xXyz")
    co = sp["consoles"]
    for cx in co["x"]:
        hk.console(E, cx, fa["front"], fa["z1"], mat, out=co["out"], height=co["height"], width=co["width"])
    cn = sp["cornice"]
    hk.moulding_run(E, cn["x0"], cn["x1"], cn["z"], cn["profile"], mat, hub_v=0.16)
    pc = sp["pier_caps"]
    W = spec["width"]
    for a, b in ((-pc["out"], cn["x0"]), (cn["x1"], W + pc["out"])):
        hk.block(E, a, b, pc["front"], 0.0, pc["z0"], pc["z1"], pc["mat"], faces="xXyzZ")
    return holes, (x0, x1, zh)


def mansard_roof(E, spec, prof, hulls):
    """Gambrel roof over the whole house, `overhang` past both gables: slate courses on top, the slab's underside
    where it can be seen (eaves, verges), its verge and eave edges; gutters on the front and back."""
    W, D = spec["width"], spec["depth"]
    rf = spec["roof"]
    X0, X1, th = -rf["overhang"], W + rf["overhang"], rf["thick"]
    X0, X1 = -rf.get("over_lo", -X0), W + rf.get("over_hi", X1 - W)     # house #27: an overhang per end (optional)
    mat = rf["mat"]
    pts = list(prof)
    for yc in (0.0, D):                                         # split the line at the walls
        for k in range(len(pts) - 1):
            if pts[k][0] < yc < pts[k + 1][0]:
                pts.insert(k + 1, (yc, roof_z(prof, yc)))
                break
    ridge_k = max(range(len(pts)), key=lambda k: pts[k][1])
    for k, ((ya, za), (yb, zb)) in enumerate(zip(pts, pts[1:])):
        lo, hi = ((ya, za), (yb, zb)) if k < ridge_k else ((yb, zb), (ya, za))
        if rf.get("cover") == "seam":         # standing-seam metal (house #5): ribs on the steep slopes only
            hk.seam_facet(E, mat, (X0, lo[0], lo[1]), (X1, lo[0], lo[1]), (X1, hi[0], hi[1]), (X0, hi[0], hi[1]), pitch=rf["seam_pitch"],
                          w=rf.get("seam_w", 0.04), h=rf.get("seam_h", 0.035), ribs=abs(zb - za) > abs(yb - ya))
        else:
            gk.tile_facet(E, mat, (X0, lo[0], lo[1]), (X1, lo[0], lo[1]), (X1, hi[0], hi[1]), (X0, hi[0], hi[1]), pitch=rf["pitch"],
                          step=rf["step"], seed=60 + k)
        dn = (0.0, -(zb - za), yb - ya)
        dn = dn if dn[2] < 0 else tuple(-c for c in dn)          # the underside faces down
        spans = [(X0, 0.0), (W, X1)] if 0.0 <= ya and yb <= D else [(X0, X1)]
        for xa, xb in spans:
            hk.rect(E, (xa, ya, za - th), (xb, ya, za - th), (xb, yb, zb - th), (xa, yb, zb - th), mat, dn)
        for X, nx in ((X0, -1.0), (X1, 1.0)):                    # verge edges, up past the courses' steps
            s = rf["step"] + 0.005
            hk.rect(E, (X, ya, za - th), (X, yb, zb - th), (X, yb, zb + s), (X, ya, za + s), mat, (nx, 0, 0))
    for (y, z), ny in ((pts[0], -1.0), (pts[-1], 1.0)):          # eave edges
        hk.rect(E, (X0, y, z - th), (X1, y, z - th), (X1, y, z + rf["step"]), (X0, y, z + rf["step"]), mat, (0, ny, 0))
    gu = spec.get("gutter")                                       # house #6 has none
    if gu:
        hk.block(E, X0 + 0.03, X1 - 0.03, gu["y0"], 0.0, gu["z0"], gu["z1"], gu["mat"], faces="xXyzZ")
        hk.block(E, X0 + 0.03, X1 - 0.03, D, D - gu["y0"], gu["z0"], gu["z1"], gu["mat"], faces="xXYzZ")
    hulls.append([(x, y, z) for x in (X0, X1) for y, z in prof] + [(x, y, spec["ceiling"]) for x in (X0, X1) for y in (0.0, D)])


def mansard_dormer(E, spec, prof, xc, hulls):
    """One gabled dormer on the front slope: front face with a casement window, cheeks down to the roof, a head band, a
    slate gable roof running back into the main roof, its soffits and edges."""
    dm = spec["dormers"]
    mat, trim = dm["mat"], dm["trim"]
    hw, ww, yf, z0 = dm["half"], dm["win_half"], dm["front"], dm["z0"]
    wz0, wz1 = dm["win"]
    eh, ez, rz, th = dm["eave_half"], dm["eave_z"], dm["ridge_z"], dm["roof_thick"]
    s = (rz - ez) / eh                                            # roof slope (rise per run)
    yfr, ybk = dm["roof_front"], dm["roof_back"]

    def under(x):                                                 # the dormer roof's underside at x
        return rz - th - abs(x - xc) * s
    # front face (wall coordinates: the plane y = yf) up to the roof's underside, with the window
    top = [(xc - hw, under(xc - hw)), (xc, under(xc)), (xc + hw, under(xc + hw))]
    hole = (xc - ww, xc + ww, wz0, wz1)
    E.push(gk.translate(0.0, yf, 0.0))
    hk.outline_face(E, top, z0, mat, holes=[hole])
    E.pop()
    hk.sash_window(E, xc - ww, xc + ww, wz0, wz1, "Metal", "Glass", dm["panes"][0], dm["panes"][1], y=yf + dm["rec"], depth=dm["depth"], fw=0.06,
                   meeting=False)
    hk.reveal(E, hole, yf, yf + dm["rec"], trim, sides="lrt")
    hk.sill(E, xc - ww - 0.06, xc + ww + 0.06, wz0, trim, h=0.10, proud=0.05 - yf, back=yf + dm["rec"])
    hd = dm["head"]
    hx = abs(rz - th - hd["z1"]) / s                              # where the head band meets the roof underside
    hk.block(E, xc - min(hw, hx), xc + min(hw, hx), yf - hd["proud"], yf, hd["z0"], hd["z1"], trim, faces="xXyzZ")
    # cheeks: from the front back to where the main roof reaches their top, the foot 5 cm under the roof
    ztop = under(xc + hw)
    yb = float(np.interp(ztop, [p[1] for p in prof[:8]], [p[0] for p in prof[:8]]))
    foot = [(y, z - 0.05) for y, z in prof[:8] if yf < y < yb]
    poly_yz = [(yf, z0), *foot, (yb, ztop)]                      # a convex polygon, fanned from its top front corner
    for X, nx in ((xc - hw, -1.0), (xc + hw, 1.0)):
        E.fan([(X, y, z) for y, z in poly_yz], mat, (nx, 0, 0), hub=(X, yf, ztop))
    # the gable roof: slate on both slopes, the front edge, soffits in front of the face and outside the cheeks
    for sx in (-1.0, 1.0):
        xe = xc + sx * eh
        a, b = (xe, yfr, ez), (xe, ybk, ez)
        c, d = (xc, ybk, rz), (xc, yfr, rz)
        gk.tile_facet(E, "Roof", a, b, c, d, pitch=0.22, step=0.015, seed=90 + int(xc * 10) + int(sx))
        hk.rect(E, (xe, yfr, ez - th), (xe, ybk, ez - th), (xe, ybk, ez + 0.02), (xe, yfr, ez + 0.02), "Roof", (sx, 0, 0))   # eave edge
        hk.rect(E, (xe, yfr, ez - th), (xc, yfr, rz - th), (xc, yfr, rz + 0.02), (xe, yfr, ez + 0.02), "Roof", (0, -1, 0))   # front edge
        dn = (-sx * s, 0.0, -1.0)
        hk.rect(E, (xe, yfr, ez - th), (xc, yfr, rz - th), (xc, yf, rz - th), (xe, yf, ez - th), "Roof", dn)                # front soffit
        xw = xc + sx * hw
        hk.rect(E, (xe, yf, ez - th), (xw, yf, under(xw)), (xw, ybk, under(xw)), (xe, ybk, ez - th), "Roof", dn)          # side soffit
    hulls.append(hk.box_pts(xc - eh, xc + eh, yfr, ybk, z0, rz))


def build_townhouse_mansard(spec):
    W, D, t = spec["width"], spec["depth"], spec["wall"]
    F0, CEIL, TOP = spec["floor"], spec["ceiling"], spec["top"]
    prof = mansard_profile(spec)
    q = spec["quoins"]
    E, I = hk.Builder(hk.MATERIALS, seed=11), hk.Builder(hk.MATERIALS, seed=12)
    hulls = []
    gw = spec["gable_window"]
    ws = spec["window_style"]
    for k, side in enumerate(("front", "right", "back", "left")):
        fac = spec["facades"].get(side, {})
        m, L = hk.facade_frame(side, W, D)
        E.push(m)
        I.push(m)
        holes, cut = mansard_windows(E, I, fac, spec, t), None
        if side == "front":
            shop_holes, cut = mansard_shop(E, I, spec, t, F0)
            sp = spec["shop"]
            z_up = sp["cornice"]["z"] + max(v for _u, v in sp["cornice"]["profile"])
            pl = sp["pilasters"]["x"]
            hk.flat_face(E, 0.0, pl[0][0], 0.0, sp["pier_caps"]["z0"], "Stone", cell=0.6)            # the stone piers
            hk.flat_face(E, pl[-1][1], L, 0.0, sp["pier_caps"]["z0"], "Stone", cell=0.6)
            hk.flat_face(E, 0.0, L, z_up, TOP, "Stone", holes=holes, cell=0.6)
            holes = holes + shop_holes
        else:
            hk.flat_face(E, 0.0, L, 0.0, TOP, "Stone", holes=holes, cell=0.6)
        hk.quoin_corner(E, 0.0, TOP, q["course"], q["long"], q["short"], q["proud"], q["mat"], start_long=(k % 2 == 0))
        hk.wall_core(E, L, 0.0, TOP, t, holes=holes)
        hk.flat_face(I, t, L - t, F0, CEIL, "Plaster", holes=holes, y=t, inward=True)
        if side in ("front", "back"):
            # the wall carried up behind the gutter to the roof's underside (closes the slot over the wall head)
            hk.flat_face(E, 0.0, L, TOP, roof_z(prof, 0.0) - spec["roof"]["thick"] + 0.02, "Stone", cell=0.6)
        else:
            # the gable: stone up to the roof's underside, its window, a verge band under the roof, a core inside
            th = spec["roof"]["thick"]
            yy = [p[0] for p in prof if 0.0 < p[0] < D]
            outline = [(0.0, roof_z(prof, 0.0) - th)] + [(y, roof_z(prof, y) - th) for y in yy] + [(D, roof_z(prof, D) - th)]
            ghole = (gw["x0"], gw["x1"], gw["z0"], gw["z1"])
            hk.outline_face(E, outline, TOP, "Stone", holes=[ghole])
            for yc, inward in ((t / 2 - 0.001, False), (t / 2 + 0.001, True)):
                hk.outline_face(E, outline, TOP, "Plaster", holes=[ghole], y=yc, inward=inward, var=0.2)
            vg = spec["verge"]
            hk.verge_band(E, outline, vg["h"], vg["proud"], vg["mat"])
            rec = ws["rec"]
            hk.sash_window(E, *ghole, ws["frame"], ws["glass"], gw["panes"][0], gw["panes"][1], y=rec, depth=ws["depth"], fw=ws["fw"], meeting=False)
            hk.reveal(E, ghole, 0.0, rec, ws["reveal_mat"], sides="lrt")
            hk.reveal(E, ghole, rec + ws["depth"], t / 2, "Plaster")
            ar = ws["architrave"]
            hk.frame_run(E, *ghole, ar["profile"], ar["mat"])
            s, ln = ws["sill"], ws["lintel"]
            hk.sill(E, gw["x0"] - s["ext"], gw["x1"] + s["ext"], gw["z0"] - s["drop"], s["mat"], h=s["h"], proud=s["proud"], back=rec)
            hk.block(E, gw["x0"], gw["x1"], 0.0, rec, gw["z0"] - s["drop"], gw["z0"], s["mat"], faces="Z")
            hk.lintel(E, gw["x0"] - ln["ext"], gw["x1"] + ln["ext"], gw["z1"] + ln["gap"], gw["z1"] + ln["gap"] + ln["h"], ln["mat"], proud=ln["proud"])
            hulls.append(xf(E, [(x, y, z) for x, z in outline for y in (0.0, t)] + [(0.0, 0.0, TOP), (L, 0.0, TOP), (0.0, t, TOP), (L, t, TOP)]))
        if cut:
            dx0, dx1, dz = cut
            hulls += [xf(E, hk.box_pts(0.0, dx0, 0.0, t, 0.0, TOP)), xf(E, hk.box_pts(dx1, L, 0.0, t, 0.0, TOP)),
                      xf(E, hk.box_pts(dx0, dx1, 0.0, t, dz, TOP))]
        else:
            hulls.append(xf(E, hk.box_pts(0.0, L, 0.0, t, 0.0, TOP)))
        E.pop()
        I.pop()
    for b in spec["bands"]:
        hk.band_loop(E, W, D, b["z0"], b["z1"], b["proud"], b["mat"], sides=b.get("sides"))
    mansard_roof(E, spec, prof, hulls)
    for xc in spec["dormers"]["x"]:
        mansard_dormer(E, spec, prof, xc, hulls)
    # inside: one empty room
    hk.rect(I, (t, t, F0), (W - t, t, F0), (W - t, D - t, F0), (t, D - t, F0), "Timber", (0, 0, 1))
    hk.rect(I, (t, t, CEIL), (W - t, t, CEIL), (W - t, D - t, CEIL), (t, D - t, CEIL), "Plaster", (0, 0, -1))
    hulls.append(hk.box_pts(t, W - t, t, D - t, -0.3, F0))
    return E, I, hulls


# ---------------------------------------------------------------------------------------------
# townhouse_zinc (house #5 on): a Paris-style ashlar house: a plinth with basement vent grilles, rusticated corner
# pilasters, a band and a crowning cornice right round; windows with architraves, sills on brackets and hoods; an
# arched front door (archivolt on pedestals, keystone, sunburst fanlight, two leaves, steps) and square doors; a
# mansard of standing-seam metal with a flat top between two stone gables (mansard_roof with "cover": "seam"), an
# iron railing with corner finials round the flat top, pedimented dormers on the front and back slopes. One empty
# shell inside.
# ---------------------------------------------------------------------------------------------
def zinc_windows(E, I, wins, ws, t):
    """Windows of one side (wall coordinates): [(x0, x1, z0, z1, (cols, rows)), ...] in the style ws: frame and glass,
    reveals, and when given an architrave, a sill (on brackets) and a hood. Returns their holes."""
    holes = []
    for x0, x1, z0, z1, panes in wins:
        holes.append((x0, x1, z0, z1))
        rec = ws["rec"]
        hk.sash_window(E, x0, x1, z0, z1, ws["frame"], ws["glass"], panes[0], panes[1], y=rec, depth=ws["depth"], fw=ws["fw"], meeting=False)
        hk.reveal(E, (x0, x1, z0, z1), 0.0, rec, ws["reveal_mat"], sides="lrt")
        hk.reveal(I, (x0, x1, z0, z1), rec, t, "Plaster")
        aw = 0.0
        if ws.get("architrave"):
            ar = ws["architrave"]
            hk.frame_run(E, x0, x1, z0, z1, ar["profile"], ar["mat"])
            aw = max(p[0] for p in ar["profile"])
        s = ws["sill"]
        zs = z0 - s["drop"]
        hk.sill(E, x0 - s["ext"], x1 + s["ext"], zs, s["mat"], h=s["h"], proud=s["proud"], back=rec)
        if s["drop"] > 0:
            hk.block(E, x0, x1, 0.0, rec, zs, z0, s["mat"], faces="Z")              # the sill's top under the frame
        if ws.get("brackets"):
            b = ws["brackets"]
            zb1 = zs - s["h"]
            for bx in (x0 - aw + b["inset"], x1 + aw - b["inset"] - b["w"]):
                hk.block(E, bx, bx + b["w"], -b["proud"], 0.0, zb1 - b["h"], zb1, b["mat"], faces="xXyzZ")
        if ws.get("hood"):
            hd = ws["hood"]
            hk.moulding_run(E, x0 - hd["ext"], x1 + hd["ext"], z1 + aw + hd["gap"], hd["profile"], hd["mat"])
    return holes


def zinc_plinth(E, L, pl, holes, grilles):
    """The plinth along one side (wall coordinates): its face `proud` in front of the wall from the street to z1, with
    holes, the top strip back to the wall (it covers the side's right-hand corner), and the vent grilles."""
    p, z1, mat = pl["proud"], pl["z1"], pl["mat"]
    gh = [(g[0], g[1], *pl["grille_z"]) for g in grilles]
    hk.flat_face(E, -p, L + p, 0.0, z1, mat, holes=holes + gh, y=-p, cell=0.6)
    spans = [(0.0, L + p)]
    for hx0, hx1, _hz0, hz1 in holes:                             # no top strip over a doorway through the plinth
        if hz1 >= z1 - 1e-6:
            spans = [s for a, b in spans for s in ((a, min(b, hx0)), (max(a, hx1), b)) if s[1] - s[0] > 1e-6]
    for a, b in spans:
        hk.rect(E, (a, -p, z1), (b, -p, z1), (b, 0.0, z1), (a, 0.0, z1), mat, (0, 0, 1))
    for x0, x1, z0, zt in gh:
        hk.vent_grille(E, x0, x1, z0, zt, -p, p + pl["grille_depth"], mat, pl["iron"], pl["iron"])
    return gh


def zinc_arch_door(E, I, spec, dr, t, F0):
    """The arched front door (wall coordinates): steps, pedestals, archivolt with keystone, spandrels, reveals and
    soffit back to the leaves, a transom rail, the sunburst fanlight and two closed leaves (separate meshes).
    Returns (the hole in the wall face, the hole in the core and inner face)."""
    x0, x1, zs = dr["x0"], dr["x1"], dr["spring"]
    xc, r = (x0 + x1) / 2, (x1 - x0) / 2
    crown = zs + r
    sr = dr["surround"]
    sw, sp, sz0, smat = sr["w"], sr["proud"], sr["z0"], sr["mat"]
    ly, lt = dr["leaf_y"], dr["leaf_t"]
    ped = dr["pedestals"]
    # steps (the lowest wider, in front of the pedestals), threshold at the floor
    for k, st in enumerate(dr["steps"]):
        sx0, sx1 = (st["x"] if "x" in st else (x0, x1))
        hk.block(E, sx0, sx1, st["y"], ly + lt, 0.0, st["z"], st["mat"], faces=("xXyZ" if "x" in st else "yZ"))
    # pedestals under the archivolt, then its jambs, ring and keystone
    pp = ped["proud"]
    hk.block(E, x0 - ped["w"], x0, -pp, 0.0, 0.0, sz0, ped["mat"], faces="xyZ")
    hk.block(E, x1, x1 + ped["w"], -pp, 0.0, 0.0, sz0, ped["mat"], faces="XyZ")
    hk.block(E, x0 - sw, x0, -sp, 0.0, sz0, zs, smat, faces="xy")
    hk.block(E, x1, x1 + sw, -sp, 0.0, sz0, zs, smat, faces="Xy")
    hk.arch_ring(E, xc, zs, r, r + sw, -sp, smat)
    ks = dr["keystone"]
    hk.block(E, xc - ks["w"] / 2, xc + ks["w"] / 2, -ks["proud"], 0.0, crown, ks["z1"], smat, faces="xXyzZ")
    # the wall face round the archivolt: its hole is the archivolt's bounding box; spandrels fill the corners
    z_top = ks["z1"]
    hk.arch_spandrels(E, xc, zs, r + sw, x0 - sw, x1 + sw, z_top, 0.0, spec["stone"])
    # jambs and soffit from the front of the stone back to the leaves: stone to the lining depth, then timber lining
    yl = dr["lining_y"]
    for (za, zb, ya) in ((0.0, sz0, -pp), (sz0, zs, -sp)):
        hk.reveal(E, (x0, x1, za, zb), ya, yl, smat, sides="lr")
    hk.reveal(E, (x0, x1, 0.0, zs), yl, ly, "Door", sides="lr")
    hk.arch_intrados(E, xc, zs, r, -sp, yl, smat)
    hk.arch_intrados(E, xc, zs, r, yl, ly + lt, "Door")
    # transom rail and fanlight
    tz0 = dr["transom"]
    hk.block(E, x0, x1, ly - 0.02, ly + lt + 0.02, tz0, zs, "Door", faces="yzZ")
    hk.fanlight(E, xc, zs, r, ly + lt / 2, "Glass", dr["iron"], spokes=dr.get("spokes", 10))
    # two leaves, each its own mesh hinged at its jamb
    w, h = (x1 - x0 - 0.01) / 2, tz0 - F0 - 0.005
    for left in (True, False):
        def make(B, w=w, h=h):
            hk.panel_leaf(B, w, h, "Door", t=lt, cols=1, weights=dr["panel_weights"], frame=dr.get("frame", 0.13))
        separate_leaf(E, (x0 + 0.005) if left else (x1 - 0.005), left, w, h, ly, F0, lt, make, seed=31 + len(DOORS))
    return (x0 - sw, x1 + sw, sz0, z_top), (x0, x1, 0.0, crown)


def zinc_square_door(E, I, dr, t):
    """A square-headed door (wall coordinates): a sill, reveals back to the leaves, a transom rail and light, and two
    closed leaves (separate meshes). Returns its hole."""
    x0, x1, z0, z1 = dr["x0"], dr["x1"], dr["z0"], dr["z1"]
    ly, lt = dr["leaf_y"], dr["leaf_t"]
    tz0, tz1 = dr["transom"]
    hk.block(E, x0, x1, -dr["sill_proud"], ly + lt, z0 - 0.12, z0, dr["sill_mat"], faces="xXyzZ")
    hk.reveal(E, (x0, x1, z0, z1), 0.0, ly, dr["reveal_mat"], sides="lrt")
    hk.reveal(I, (x0, x1, z0, z1), ly + lt, t, "Plaster", sides="lrt")
    hk.block(E, x0, x1, ly - 0.02, ly + lt + 0.02, tz0, tz1, "Door", faces="yzZ")
    hk.sash_window(E, x0, x1, tz1, z1, "Metal", "Glass", dr["lights"], 1, y=ly, depth=lt, fw=0.05, meeting=False)
    w, h = (x1 - x0 - 0.01) / 2, tz0 - z0 - 0.005
    for left in (True, False):
        def make(B, w=w, h=h):
            hk.panel_leaf(B, w, h, "Door", t=lt, cols=1, weights=dr["panel_weights"], frame=dr.get("frame", 0.11))
        separate_leaf(E, (x0 + 0.005) if left else (x1 - 0.005), left, w, h, ly, z0, lt, make, seed=31 + len(DOORS))
    return (x0, x1, z0 - 0.12, z1)


def zinc_dormer(E, spec, front, xc, hulls):
    """One pedimented dormer on a roof slope (wall coordinates of that side; front = the roof's front points
    [(y, z), ...] from the eave up to the break): a stone front with a window in an architrave, a sill, an entablature
    under a pediment, stone cheeks down to the roof, and a metal gable roof whose front edge is the raking cornice."""
    dm = spec["dormers"]
    mat, rmat = dm["mat"], dm["roof"]
    trim = dm.get("trim", mat)          # house #6: timber architrave, sill, head beam and bargeboards on a plaster face
    hw, ww, yf, z0 = dm["half"], dm["win_half"], dm["front"], dm["z0"]
    wz0, wz1 = dm["win"]
    pd = dm["pediment"]
    eh, ez, rz, th = pd["half"], pd["z0"], pd["apex"], pd["thick"]
    s = (rz - ez) / eh                                            # roof slope (rise per run)
    yfr, ybk = yf - pd["proud"], dm["roof_back"]

    def under(x):                                                 # the dormer roof's underside at x
        return rz - th - abs(x - xc) * s
    top = [(xc - hw, under(xc - hw)), (xc, under(xc)), (xc + hw, under(xc + hw))]
    hole = (xc - ww, xc + ww, wz0, wz1)
    E.push(gk.translate(0.0, yf, 0.0))
    hk.outline_face(E, top, z0, mat, holes=[hole])
    ar = dm["architrave"]
    hk.frame_run(E, *hole, ar["profile"], trim)
    E.pop()
    hk.sash_window(E, xc - ww, xc + ww, wz0, wz1, "Metal", "Glass", dm["panes"][0], dm["panes"][1], y=yf + dm["rec"], depth=dm["depth"], fw=0.05,
                   meeting=False)
    hk.reveal(E, hole, yf, yf + dm["rec"], trim, sides="lrt")
    sl = dm["sill"]
    hk.block(E, xc - sl["half"], xc + sl["half"], yf - sl["proud"], yf + dm["rec"], sl["z0"], wz0, trim, faces="xXyzZ")
    en = dm["entablature"]
    hk.block(E, xc - en["half"], xc + en["half"], yf - en["proud"], yf, en["z0"], ez, trim, faces="xXyzZ")
    for px0, px1 in dm.get("posts", []):                          # house #6: timber posts either side of the window
        hk.block(E, px0, px1, yf - en["proud"], yf, z0, en["z0"], trim, faces="xXyz")
    # cheeks: from the front back to where the main roof reaches their top, the foot 5 cm under the roof
    ztop = under(xc + hw)
    ys, zs = [p[0] for p in front], [p[1] for p in front]
    yb = float(np.interp(ztop, zs, ys))
    foot = [(y, z - 0.05) for y, z in front if yf < y < yb]
    poly_yz = [(yf, z0), *foot, (yb, ztop)]
    for X, nx in ((xc - hw, -1.0), (xc + hw, 1.0)):
        E.fan([(X, y, z) for y, z in poly_yz], mat, (nx, 0, 0), hub=(X, yf, ztop))
    # the gable roof: metal on both slopes, its eave edges, the raking cornice at the front, soffits
    for sx in (-1.0, 1.0):
        xe = xc + sx * eh
        hk.rect(E, (xe, yfr, ez), (xe, ybk, ez), (xc, ybk, rz), (xc, yfr, rz), rmat, (sx * s, 0.0, 1.0))
        hk.rect(E, (xe, yfr, ez - th), (xe, ybk, ez - th), (xe, ybk, ez), (xe, yfr, ez), rmat, (sx, 0, 0))                # eave edge
        hk.rect(E, (xe, yfr, ez - th), (xc, yfr, rz - th), (xc, yfr, rz), (xe, yfr, ez), trim, (0, -1, 0))                 # raking cornice
        dn = (-sx * s, 0.0, -1.0)
        hk.rect(E, (xe, yfr, ez - th), (xc, yfr, rz - th), (xc, yf, rz - th), (xe, yf, ez - th), trim, dn)                 # front soffit
        xw = xc + sx * hw
        hk.rect(E, (xe, yf, ez - th), (xw, yf, under(xw)), (xw, ybk, under(xw)), (xe, ybk, ez - th), rmat, dn)            # side soffit
    hulls.append(xf(E, hk.box_pts(xc - eh, xc + eh, yfr, ybk, z0, rz)))


def build_townhouse_zinc(spec):
    W, D, t = spec["width"], spec["depth"], spec["wall"]
    F0, CEIL, TOP = spec["floor"], spec["ceiling"], spec["top"]
    prof = mansard_profile(spec)
    front_pts = [tuple(p) for p in spec["roof"]["profile"]]
    th = spec["roof"]["thick"]
    stone = spec["stone"]
    pl, pi = spec["plinth"], spec["pilasters"]
    E, I = hk.Builder(hk.MATERIALS, seed=11), hk.Builder(hk.MATERIALS, seed=12)
    hulls = []
    for k, side in enumerate(("front", "right", "back", "left")):
        fac = spec["facades"].get(side, {})
        m, L = hk.facade_frame(side, W, D)
        E.push(m)
        I.push(m)
        wins = [(*w["x"], *w["z"], tuple(w["panes"])) for w in fac.get("ground", [])]
        holes = zinc_windows(E, I, wins, spec["ground_style"], t)
        wins = [(*w["x"], *w["z"], tuple(w["panes"])) for w in fac.get("upper", [])]
        holes += zinc_windows(E, I, wins, spec["window_style"], t)
        face_holes, core_holes, plinth_holes, cut = list(holes), list(holes), [], None
        if fac.get("arch_door"):
            dr = fac["arch_door"]
            fh, ch = zinc_arch_door(E, I, spec, dr, t, F0)
            face_holes.append(fh)
            core_holes.append(ch)
            plinth_holes.append((dr["x0"] - dr["pedestals"]["w"], dr["x1"] + dr["pedestals"]["w"], 0.0, pl["z1"]))
            cut = (ch[0], ch[1], ch[3])
        if fac.get("square_door"):
            dr = fac["square_door"]
            h = zinc_square_door(E, I, dr, t)
            face_holes.append(h)
            core_holes.append(h)
            cut = (h[0], h[1], h[3], h[2])
        gh = zinc_plinth(E, L, pl, plinth_holes, fac.get("grilles", []))
        hk.flat_face(E, 0.0, L, pl["z1"], TOP, stone, holes=face_holes, cell=0.6)
        for z0, z1 in pi["z"]:
            hk.quoin_corner(E, z0, z1, pi["course"], pi["long"], pi["short"], pi["proud"], pi["mat"], start_long=True)
        hk.wall_core(E, L, 0.0, TOP, t, holes=core_holes)
        inner = [(a, b, max(c, F0), d) for a, b, c, d in core_holes if d > F0]
        hk.flat_face(I, t, L - t, F0, CEIL, "Plaster", holes=inner, y=t, inward=True)
        if side in ("front", "back"):
            # the wall carried up behind the gutter to the roof's underside
            hk.flat_face(E, 0.0, L, TOP, roof_z(prof, 0.0) - th + 0.02, stone, cell=0.6)
            for xc in spec["dormers"]["x"]:
                zinc_dormer(E, spec, front_pts, xc, hulls)
        else:
            # the gable: stone up to the roof's underside, a core inside
            yy = [p[0] for p in prof if 0.0 < p[0] < D]
            outline = [(0.0, roof_z(prof, 0.0) - th)] + [(y, roof_z(prof, y) - th) for y in yy] + [(D, roof_z(prof, D) - th)]
            hk.outline_face(E, outline, TOP, stone)
            for yc, inward in ((t / 2 - 0.001, False), (t / 2 + 0.001, True)):
                hk.outline_face(E, outline, TOP, "Plaster", y=yc, inward=inward, var=0.2)
            hulls.append(xf(E, [(x, y, z) for x, z in outline for y in (0.0, t)] + [(0.0, 0.0, TOP), (L, 0.0, TOP), (0.0, t, TOP), (L, t, TOP)]))
        if cut and len(cut) == 3:                                 # a door from the street: walls either side and over it
            dx0, dx1, dz = cut
            hulls += [xf(E, hk.box_pts(0.0, dx0, 0.0, t, 0.0, TOP)), xf(E, hk.box_pts(dx1, L, 0.0, t, 0.0, TOP)),
                      xf(E, hk.box_pts(dx0, dx1, 0.0, t, dz, TOP))]
        elif cut:                                                 # a raised door: also the wall under it
            dx0, dx1, dz, dz0 = cut
            hulls += [xf(E, hk.box_pts(0.0, dx0, 0.0, t, 0.0, TOP)), xf(E, hk.box_pts(dx1, L, 0.0, t, 0.0, TOP)),
                      xf(E, hk.box_pts(dx0, dx1, 0.0, t, dz, TOP)), xf(E, hk.box_pts(dx0, dx1, 0.0, t, 0.0, dz0))]
        else:
            hulls.append(xf(E, hk.box_pts(0.0, L, 0.0, t, 0.0, TOP)))
        E.pop()
        I.pop()
    for b in spec["bands"]:
        hk.band_loop(E, W, D, b["z0"], b["z1"], b["proud"], b["mat"], sides=b.get("sides"))
    cn = spec["cornice"]
    E.sweep([(x, y, cn["z"]) for x, y in hk.plan_loop(W, D)], [[tuple(p) for p in cn["profile"]]], cn["mat"], closed=True)
    mansard_roof(E, spec, prof, hulls)
    # the iron railing round the flat top, with a finial post at each corner
    rl = spec["railing"]
    ri = rl["inset"]
    loop = [(rl["x0"], ri), (rl["x1"], ri), (rl["x1"], D - ri), (rl["x0"], D - ri)]
    for k in range(4):
        m, L = gk.wall_frame(loop[k], loop[(k + 1) % 4])
        E.push(m)
        hk.iron_railing(E, 0.0, L, 0.0, rl["z0"], rl["h"], rl["mat"], pitch=rl["pitch"], spear=rl["spear"])
        E.pop()
    for x, y in loop:
        hk.iron_finial(E, x, y, rl["z0"], rl["post_top"], rl["mat"])
    # inside: one empty room
    hk.rect(I, (t, t, F0), (W - t, t, F0), (W - t, D - t, F0), (t, D - t, F0), "Timber", (0, 0, 1))
    hk.rect(I, (t, t, CEIL), (W - t, t, CEIL), (W - t, D - t, CEIL), (t, D - t, CEIL), "Plaster", (0, 0, -1))
    hulls.append(hk.box_pts(t, W - t, t, D - t, -0.3, F0))
    return E, I, hulls


# ---------------------------------------------------------------------------------------------
# townhouse_jetty (house #6 on): a half-timbered house over a stone ground floor. The ground floor (house space:
# x 0..W, y 0..D) is ashlar on a plinth, its front opened by a deep round-arched porch (archivolt on imposts, a stone
# soffit back to a tympanum with a barred window and a painted fascia) in front of a timber shopfront with a glazed
# door; narrow arched passages run through the piers from both sides into the porch. Above it, timber-framed storeys
# (spec "storeys"), each a box of its own that may jetty out over the one below, with plaster infill, posts, rails,
# braces, plates and bressummers, casement windows with open plank shutters, jetty soffits and corbels. A gable roof
# from the spec's profile (eave, optional kick points, ridge, back eave: the ridge need not be in the middle) over gable walls framed up to
# its underside, a timber-and-plaster dormer, and a wrought-iron hanging sign. One empty shell inside.
# ---------------------------------------------------------------------------------------------
def jetty_mirror(wl, L):
    """A wall spec mirrored end for end (the left side as the mirror image of the right)."""
    out = {k: v for k, v in wl.items() if k not in ("posts", "rails", "plates", "braces", "windows", "mirror")}
    out["posts"] = [[L - b, L - a] for a, b in wl.get("posts", [])]
    out["rails"] = [[L - b, L - a, c, d] for a, b, c, d in wl.get("rails", [])]
    out["plates"] = [[L - b, L - a, c, d, p] for a, b, c, d, p in wl.get("plates", [])]
    out["braces"] = [[L - xa, za, L - xb, zb] for xa, za, xb, zb in wl.get("braces", [])]
    out["windows"] = [[L - b, L - a, c, d, n, m] for a, b, c, d, n, m in wl.get("windows", [])]
    if "arched" in wl:                                            # house #17
        out["arched"] = [[L - b, L - a, c, d, n, m] for a, b, c, d, n, m in wl["arched"]]
    return out


def jetty_wall(E, I, wl, L, z0, top, t, ws, hulls):
    """One timber-framed wall in wall coordinates (infill plane y = 0) from z0 up to `top` (a height, or a top outline
    [(x, z), ...] such as a gable under the roof): plaster infill with window holes, the hidden core, the inner face,
    the framing (house_kit.timber_members), casement windows with reveals and open shutters. Adds its hull."""
    flat = not isinstance(top, list)
    outline = [(0.0, top), (L, top)] if flat else top
    wins = [tuple(w[:4]) for w in wl.get("windows", [])]
    # house #7 (all optional): "holes" are openings through the whole wall that the caller fills (loft doors),
    # "louvres" are louvre boards in the outer face (closed at their back, so core and inner face stay whole),
    # "infill" is the outer face's material (a timber-clad wall)
    wins += [tuple(h[:4]) for h in wl.get("holes", [])]
    # house #17: "arched" [[x0, x1, z0, zs, cols, rows], ...] round-headed casements (radius (x1 - x0) / 2, spring zs)
    arched = wl.get("arched", [])
    wins += [(a[0], a[1], a[2], a[3] + (a[1] - a[0]) / 2) for a in arched]
    louv = [tuple(h[:4]) for h in wl.get("louvres", [])]
    infill = wl.get("infill", "Plaster")
    # house #14: "panels" [[x0, x1, z0, z1, mat], ...] are parts of the outer face in another material (a brick bay
    # in a plank-clad wall), flush with it; core and inner face stay whole
    panels = wl.get("panels", [])
    louv_p = louv + [tuple(p[:4]) for p in panels]
    for x0, x1, pz0, pz1, pmat in panels:
        hk.flat_face(E, x0, x1, pz0, pz1, pmat)
    if flat:
        hk.flat_face(E, 0.0, L, z0, top, infill, holes=wins + louv_p, cell=0.6)
        hk.wall_core(E, L, z0, top, t, holes=wins)
        hk.flat_face(I, 0.0, L, z0, top, "Plaster", holes=wins, y=t, inward=True)
    else:
        hk.outline_face(E, outline, z0, infill, holes=wins + louv_p)
        for yc, inward in ((t / 2 - 0.001, False), (t / 2 + 0.001, True)):
            hk.outline_face(E, outline, z0, "Plaster", holes=wins, y=yc, inward=inward, var=0.2)
        hk.outline_face(I, [(x, z - 0.03) for x, z in outline], z0, "Plaster", holes=wins, y=t, inward=True)
        hk.rect(E, (0.0, 0.0, z0 - 0.01), (L, 0.0, z0 - 0.01), (L, t, z0 - 0.01), (0.0, t, z0 - 0.01), "Plaster", (0, 0, 1), 0.2)
    for lv in louv:
        hk.louvres(E, *lv, wl.get("louvre_mat", "Timber"))          # "louvre_mat" (house #8): a dark iron vent slit
    hk.timber_members(E, wl, z0, top if flat else outline)
    sh = ws.get("shutter")
    for x0, x1, wz0, wz1, c, r in wl.get("windows", []):
        hole = (x0, x1, wz0, wz1)
        hk.sash_window(E, x0, x1, wz0, wz1, ws["frame"], "Glass", c, r, y=ws["rec"], depth=ws["depth"], fw=ws["fw"], meeting=False)
        hk.reveal(E, hole, 0.0, ws["rec"], ws.get("reveal", "Timber"))  # "reveal" (house #8): stone reveals
        hk.reveal(I, hole, ws["rec"], t, "Plaster")
        if wl.get("shutters"):
            g, w = sh["gap"], sh["w"]
            hk.plank_shutter(E, x0 - g - w, x0 - g, wz0, wz1, -0.08, sh["mat"], sh["iron"], hinge="r")
            hk.plank_shutter(E, x1 + g, x1 + g + w, wz0, wz1, -0.08, sh["mat"], sh["iron"], hinge="l")
    for x0, x1, wz0, zs, c, r in arched:
        rr, xc = (x1 - x0) / 2, (x0 + x1) / 2
        hk.arched_opening(E, I, xc, wz0, zs, rr, t, ws["rec"], ws.get("reveal", "Timber"), inner_from=ws["rec"], spandrel=infill)
        hk.arched_sash(E, xc, wz0, zs, rr, ws["rec"], ws["frame"], "Glass", c, r, depth=ws["depth"], fw=ws.get("arch_fw", ws["fw"]))
    hulls.append(xf(E, [(x, y, z) for x, z in outline for y in (0.0, t)] + [(x, y, z0) for x in (0.0, L) for y in (0.0, t)]))


def jetty_storey(E, I, spec, st, prof, hulls):
    """One timber-framed storey: four walls round the box st["x"] x (st["front"]..st["back"]) from st["z"][0] to
    st["z"][1], or with "top": "roof" up to the roof's underside (gables on the sides)."""
    th = spec["roof"]["thick"]
    xl, xr = st["x"]
    yf, yb = st["front"], st["back"]
    z0, z1 = st["z"]

    def under(y):
        return roof_z(prof, y) - th
    inner_ys = [p[0] for p in prof if yf < p[0] < yb]
    frames = {"front": ((xl, yf), (xr, yf)), "right": ((xr, yf), (xr, yb)), "back": ((xr, yb), (xl, yb)), "left": ((xl, yb), (xl, yf))}
    for side in ("front", "right", "back", "left"):
        m, L = gk.wall_frame(*frames[side])
        wl = st["walls"].get(side, {})
        if "mirror" in wl:
            wl = jetty_mirror(st["walls"][wl["mirror"]], L)
        if st.get("top") != "roof":
            top = z1
        elif side == "front":
            top = under(yf)
        elif side == "back":
            top = under(yb)
        else:
            ys = [yf] + inner_ys + [yb]
            pts = [((y - yf) if side == "right" else (yb - y), under(y)) for y in ys]
            top = sorted(pts)
        E.push(m)
        I.push(m)
        jetty_wall(E, I, wl, L, z0, top, st["t"], spec["window_style"], hulls)
        E.pop()
        I.pop()


def jetty_ground(E, I, spec, hulls):
    """The stone ground floor (house coordinates): plinth, ashlar faces, the arched porch with its archivolt, imposts,
    soffit, tympanum (barred window, fascia) and porch ceiling, the side passages through the piers, the timber
    shopfront with its glazed door (a separate leaf), the inner faces and the collision."""
    W, D, F0 = spec["width"], spec["depth"], spec["floor"]
    g = spec["ground"]
    t, Z1, stone = g["t"], g["z1"], g["stone"]
    pl, ar, tn, sp = g["plinth"], g["arch"], g["tunnel"], g["shop"]
    xc, zs, r, ro = ar["xc"], ar["spring"], ar["r"], ar["ring"]
    xa, xb = xc - r, xc + r
    ty, tz, tt = ar["tympanum_y"], ar["tympanum_z"], ar["tympanum_t"]
    ys, s_t = sp["y"], sp["t"]
    tr, tsp = tn["r"], tn["spring"]

    def tunnel(c):
        return (c - tr, c + tr, 0.0, tsp + tr)
    # front: plinth, the face round the archivolt, spandrels, archivolt, imposts, the arch soffit back to the tympanum
    zinc_plinth(E, W, pl, [(xa, xb, 0.0, pl["z1"])], [])
    hk.reveal(E, (xa, xb, 0.0, pl["z1"]), -pl["proud"], 0.0, pl["mat"], sides="lr")
    hk.flat_face(E, 0.0, W, pl["z1"], Z1, stone, holes=[(xc - ro, xc + ro, zs, ar["top"]), (xa, xb, 0.0, zs)], cell=0.6)
    hk.arch_spandrels(E, xc, zs, ro, xc - ro, xc + ro, ar["top"], 0.0, stone)
    hk.arch_ring(E, xc, zs, r, ro, -ar["ring_proud"], ar["ring_mat"])
    hk.arch_intrados(E, xc, zs, r, -ar["ring_proud"], ty, stone)
    im = ar["impost"]
    for a, b in ((-im["out"], xa + im["in"]), (xb - im["in"], W + im["out"])):
        hk.block(E, a, b, -im["proud"], 0.0, im["z0"], im["z1"], im["mat"], faces="xXyYzZ")
    # the porch's side faces (facing into the porch), with the passages' arched mouths
    for left in (True, False):
        m, L = gk.wall_frame((xa, 0.0), (xa, ys)) if left else gk.wall_frame((xb, ys), (xb, 0.0))
        c = tn["y"] if left else ys - tn["y"]
        step = (ty, L, tz, zs) if left else (0.0, L - ty, tz, zs)
        E.push(m)
        hk.flat_face(E, 0.0, L, 0.0, zs, stone, holes=[tunnel(c), step], cell=0.6)
        hk.arch_spandrels(E, c, tsp, tr, c - tr, c + tr, tsp + tr, 0.0, stone)
        E.pop()
    # tympanum with the barred window, its fascia, lintel and cap; the porch ceiling behind it
    arc = hk.arc_pts(xc, zs, r, 180.0, 0.0, n=24)
    gr = g["grille"]
    gh = (gr["x"][0], gr["x"][1], gr["z"][0], gr["z"][1])
    E.push(gk.translate(0.0, ty, 0.0))
    hk.outline_face(E, arc, tz, stone, holes=[gh])
    hk.barred_window(E, *gh, gr["depth"], stone, gr["frame"], "Glass", "Bronze", cols=gr["cols"], rows=gr["rows"])
    E.pop()
    hk.outline_face(I, [(x, z - 0.02) for x, z in arc], tz, "Plaster", holes=[gh], y=ty + tt, inward=True)
    hk.reveal(I, gh, ty + gr["depth"], ty + tt, "Plaster")
    fa = g["fascia"]
    l0, l1, lp = fa["lintel"]
    hk.block(E, xa, xb, ty - lp, ty, l0, l1, fa["mat"], faces="yzZ")
    for z0_, z1_, p in ((fa["z"][0], fa["z"][1], fa["proud"]), tuple(fa["cap"])):
        hw = math.sqrt(r * r - (z1_ - zs) ** 2) - 0.02
        hk.block(E, xc - hw, xc + hw, ty - p, ty, z0_, z1_, fa["mat"], faces="xXyzZ")
    hk.rect(E, (xa, ty, tz), (xb, ty, tz), (xb, ys, tz), (xa, ys, tz), stone, (0, 0, -1))
    # the shopfront on the plane ys: head, stiles, shop windows on stallrisers, door posts, the door and its transom
    smat = sp["mat"]
    h0, h1, hp = sp["head"]
    hk.block(E, xa, xb, ys - hp, ys, h0, h1, smat, faces="yz")
    st_ = sp["stile"]
    hk.block(E, xa, xa + st_, ys - 0.06, ys, 0.0, h0, smat, faces="Xy")
    hk.block(E, xb - st_, xb, ys - 0.06, ys, 0.0, h0, smat, faces="xy")
    gz0, gz1 = sp["glass_z"]
    s0, s1, sp_ = sp["sill"]
    rs = sp["riser"]
    inner = []
    for w in sp["windows"]:
        x0, x1 = w["x"]
        hk.sash_window(E, x0, x1, gz0, gz1, smat, "Glass", w["panes"][0], w["panes"][1], y=ys, depth=0.06, fw=0.06, meeting=False)
        hk.reveal(I, (x0, x1, gz0, gz1), ys + 0.06, ys + s_t, "Plaster")
        hk.block(E, x0, x1, ys - sp_, ys + 0.06, s0, s1, smat, faces="yzZ")
        mg = rs["margin"]
        panel = (x0 + mg, x1 - mg, mg, s0 - mg)
        hk.flat_face(E, x0, x1, 0.0, s0, smat, holes=[panel], y=ys)
        hk.flat_face(E, *panel, smat, y=ys + rs["sunk"])
        hk.reveal(E, panel, ys, ys + rs["sunk"], smat)
        inner.append((x0, x1, gz0, gz1))
    for px0, px1 in sp["posts"]:
        hk.block(E, px0, px1, ys - sp["post_proud"], ys, 0.0, h0, smat, faces="xXy")
    dr = sp["door"]
    dx0, dx1 = dr["x"]
    r0, r1 = dr["rail"]
    ly, lt = dr["leaf_y"], dr["leaf_t"]
    hk.block(E, dx0, dx1, ys - 0.02, ys + 0.08, r0, r1, smat, faces="yzZ")
    hk.sash_window(E, dx0, dx1, r1, h0, smat, "Glass", dr["transom_lights"], 1, y=ys, depth=0.06, fw=0.05, meeting=False)
    hk.reveal(E, (dx0, dx1, 0.0, r0), ys, ys + ly, smat, sides="lr")
    hk.reveal(I, (dx0, dx1, F0, r0), ys + ly + lt, ys + s_t, "Plaster", sides="lrt")
    hk.block(E, dx0, dx1, ys - 0.05, ys + s_t, 0.0, F0, stone, faces="yZ")
    w, h = dx1 - dx0 - 0.01, r0 - F0 - 0.005
    left = dr.get("hinge", "left") == "left"

    def make(B, w=w, h=h):
        hk.glazed_leaf(B, w, h, smat, "Glass", smat, t=lt, light=tuple(dr["light"]), grid=tuple(dr["grid"]), panel_z=tuple(dr["panels"]))
    separate_leaf(E, (dx0 + 0.005) if left else (dx1 - 0.005), left, w, h, ys + ly, F0, lt, make, seed=31 + len(DOORS))
    inner += [(dx0, dx1, 0.0, r0), (dx0, dx1, r1, h0)]
    hk.flat_face(I, xa, xb, F0, tz, "Plaster", holes=inner, y=ys + s_t, inward=True)
    for a, b in ((t, xa), (xb, W - t)):                       # the piers' backs, inside
        hk.flat_face(I, a, b, F0, Z1, "Plaster", y=ys + s_t, inward=True)
    # the sides: plinth, face, the passage through the pier (mouth, soffit, jambs), core, inner face
    for side in ("right", "left"):
        m, L = hk.facade_frame(side, W, D)
        E.push(m)
        I.push(m)
        c = tn["y"] if side == "right" else D - tn["y"]
        hole = tunnel(c)
        zinc_plinth(E, L, pl, [hole], [])
        hk.reveal(E, (hole[0], hole[1], 0.0, pl["z1"]), -pl["proud"], 0.0, pl["mat"], sides="lr")
        hk.flat_face(E, 0.0, L, pl["z1"], Z1, stone, holes=[hole], cell=0.6)
        hk.arch_spandrels(E, c, tsp, tr, hole[0], hole[1], hole[3], 0.0, stone)
        depth = xa if side == "left" else W - xb
        hk.arch_intrados(E, c, tsp, tr, 0.0, depth, stone)
        hk.reveal(E, (hole[0], hole[1], 0.0, tsp), 0.0, depth, stone, sides="lr")
        hk.wall_core(E, L, 0.0, Z1, t, holes=[hole])
        a, b = (ys + s_t, D - t) if side == "right" else (t, D - ys - s_t)
        hk.flat_face(I, a, b, F0, Z1, "Plaster", y=t, inward=True)
        E.pop()
        I.pop()
    m, L = hk.facade_frame("back", W, D)
    E.push(m)
    I.push(m)
    zinc_plinth(E, L, pl, [], [])
    hk.flat_face(E, 0.0, L, pl["z1"], Z1, stone, cell=0.6)
    hk.wall_core(E, L, 0.0, Z1, t)
    hk.flat_face(I, t, L - t, F0, Z1, "Plaster", y=t, inward=True)
    E.pop()
    I.pop()
    # collision: the piers round the passages, the wall over the arch in strips, tympanum, shopfront round the door,
    # side and back walls, the floor
    ty0, ty1 = tn["y"] - tr, tn["y"] + tr
    for x0, x1 in ((0.0, xa), (xb, W)):
        hulls += [hk.box_pts(x0, x1, 0.0, ty0, 0.0, Z1), hk.box_pts(x0, x1, ty1, ys, 0.0, Z1), hk.box_pts(x0, x1, ty0, ty1, tsp + tr, Z1)]
    n = 8
    for k in range(n):
        u0, u1 = xa + (xb - xa) * k / n, xa + (xb - xa) * (k + 1) / n
        dmin = min(abs(u0 - xc), abs(u1 - xc)) if not (u0 < xc < u1) else 0.0
        zl = zs + math.sqrt(max(r * r - dmin * dmin, 0.0))
        hulls.append(hk.box_pts(u0, u1, 0.0, ty, zl, Z1))
    hulls.append(hk.box_pts(xa, xb, ty, ys, tz, Z1))
    hulls += [hk.box_pts(xa, dx0, ys, ys + s_t, 0.0, tz), hk.box_pts(dx1, xb, ys, ys + s_t, 0.0, tz), hk.box_pts(dx0, dx1, ys, ys + s_t, r0, tz)]
    hulls += [hk.box_pts(0.0, t, ys, D, 0.0, Z1), hk.box_pts(W - t, W, ys, D, 0.0, Z1), hk.box_pts(t, W - t, D - t, D, 0.0, Z1)]
    hulls.append(hk.box_pts(t, W - t, ys + s_t, D - t, -0.3, F0))


def build_townhouse_jetty(spec):
    W, D, F0, CEIL = spec["width"], spec["depth"], spec["floor"], spec["ceiling"]
    prof = [tuple(p) for p in spec["roof"]["profile"]]
    E, I = hk.Builder(hk.MATERIALS, seed=11), hk.Builder(hk.MATERIALS, seed=12)
    hulls = []
    jetty_ground(E, I, spec, hulls)
    for st in spec["storeys"]:
        jetty_storey(E, I, spec, st, prof, hulls)
    for so in spec["soffits"]:
        z = so["z"]
        for x0, x1, y0, y1 in so["rects"]:
            hk.rect(E, (x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), so.get("mat", "Timber"), (0, 0, -1))
    for co in spec["corbels"]:
        (y0, y1), (z0, z1), hw = co["y"], co["z"], co["w"] / 2
        for x in co["x"]:
            hk.block(E, x - hw, x + hw, y0, y1, z0, z1, "Timber", faces="xXyz")
    mansard_roof(E, spec, prof, hulls)
    for xc in spec["dormers"]["x"]:
        zinc_dormer(E, spec, prof[:max(range(len(prof)), key=lambda k: prof[k][1]) + 1], xc, hulls)
    sg = spec.get("sign")
    if sg:
        hk.hanging_sign(E, sg["x"], sg["y_wall"], sg["z_arm"], sg["reach"], tuple(sg["board"]), sg["mat"])
    # inside: one empty room from the shop floor up to a ceiling under the roof
    ig = spec["inside"]
    x0, x1, y0, y1 = ig["floor"]
    hk.rect(I, (x0, y0, F0), (x1, y0, F0), (x1, y1, F0), (x0, y1, F0), "Timber", (0, 0, 1))
    x0, x1, y0, y1 = ig["ceiling"]
    hk.rect(I, (x0, y0, CEIL), (x1, y0, CEIL), (x1, y1, CEIL), (x0, y1, CEIL), "Plaster", (0, 0, -1))
    return E, I, hulls


# ---------------------------------------------------------------------------------------------
# townhouse_loft (house #7 on): a drying loft. A rubble-stone ground floor (house space x 0..W, y 0..D) with a ledged
# plank door in a dressed-stone surround (jambs, lintel); timber storeys set back from the stone by spec "frame"
# "inset", each wall a jetty_wall (posts, rails, fixed louvres or plaster panels, "infill" Timber for a clad face);
# timber bands round the house at the storey joints with ledges back to the timber; a gable roof whose ridge runs
# front to back (mansard_roof turned a quarter, so the gables are the front and the back), the gables framed with
# plaster infill under principal rafters; a loft opening in the front gable closed by two plank leaves under an iron
# hoist; a window in the back gable. One empty shell inside.
# ---------------------------------------------------------------------------------------------
def loft_box(spec):
    """The timber storeys' box (xl, xr, yf, yb) in house space: spec "frame" "box" when given (house #13: jettied out
    over the stone at the front and back, set back on the sides), else the stone box inset by "inset" on every side."""
    fr = spec["frame"]
    if "box" in fr:
        return tuple(fr["box"])
    W, D, i = spec["width"], spec["depth"], fr["inset"]
    return i, W - i, i, D - i


def loft_soffit(E, spec, z, mat):
    """The underside of a jetty (house #13): flat strips at z, facing down, wherever the timber box stands out past
    the stone (front and back strips across the box's width; side strips between the stone's front and back)."""
    W, D = spec["width"], spec["depth"]
    xl, xr, yf, yb = loft_box(spec)
    y0, y1 = max(yf, 0.0), min(yb, D)
    strips = ([(xl, xr, yf, 0.0)] if yf < 0.0 else []) + ([(xl, xr, D, yb)] if yb > D else []) + \
             ([(xl, 0.0, y0, y1)] if xl < 0.0 else []) + ([(W, xr, y0, y1)] if xr > W else [])
    for x0, x1, s0, s1 in strips:
        hk.rect(E, (x0, s0, z), (x1, s0, z), (x1, s1, z), (x0, s1, z), mat, (0, 0, -1))


def loft_roof_frame(spec):
    """The frame mansard_roof runs in (its ridge along local x): local x along house +y from the front timber wall,
    local y across from the right-hand timber wall (house x = W - inset) to the left one."""
    xl, xr, yf, yb = loft_box(spec)
    return gk.translate(xr, yf, 0.0) @ gk.rot_z(90.0)


def loft_arched_leaf(B, w, h, hs, dr, left):
    """A plank leaf with an elliptical head (house #17) in leaf space (x 0..w, face on y = 0): plank_leaf up to the
    spring hs, then a half-ellipse board (half width w / 2, rise h - hs) on top."""
    lt = dr["leaf_t"]
    hk.plank_leaf(B, w, hs, dr["mat"], dr["iron"], t=lt, planks=dr["planks"], straps=tuple(dr["straps"]),
                  hinge="l" if left else "r", ring=dr.get("ring", 0.45))
    arc = hk.arc_pts(w / 2, hs, w / 2, n=24, rz=h - hs)
    for y, want in ((0.0, (0, -1, 0)), (lt, (0, 1, 0))):
        B.fan([(x, y, z) for x, z in arc], dr["mat"], want, hub=(w / 2, y, hs))
    for (xa, za), (xb, zb) in zip(arc, arc[1:]):
        hk.rect(B, (xa, 0.0, za), (xb, 0.0, zb), (xb, lt, zb), (xa, lt, za), dr["mat"], ((xa + xb) / 2 - w / 2, 0.0, (za + zb) / 2 - hs))
    for k in range(1, dr["planks"]):                              # the plank joints carried up into the head
        x = w * k / dr["planks"]
        zt = hs + (h - hs) * math.sqrt(max(1.0 - ((x - w / 2) / (w / 2)) ** 2, 0.0)) - 0.02
        if zt > hs + 0.02:
            hk.block(B, x - 0.006, x + 0.006, -0.003, 0.0, hs, zt, dr["mat"], faces="xXy")


def loft_ground(E, I, spec, hulls):
    """The rubble ground floor: four rubble faces, the door (jambs, lintel, reveals, threshold, a separate plank
    leaf), cores and inner faces up to the timber, collision."""
    W, D, F0 = spec["width"], spec["depth"], spec["floor"]
    g = spec["ground"]
    t, Z1, ZT, stone, rb, dr = g["t"], g["z1"], g["top"], g["stone"], g["rubble"], g["door"]
    for k, side in enumerate(("front", "right", "back", "left")):
        m, L = hk.facade_frame(side, W, D)
        E.push(m)
        I.push(m)
        face_holes, core_holes, inner_holes, cut = [], [], [], None
        if side == dr["side"]:
            x0, x1 = dr["x"]
            jw, jp, jm = dr["jamb"]["w"], dr["jamb"]["proud"], dr["jamb"]["mat"]
            ly, lt = dr["leaf_y"], dr["leaf_t"]
            left = dr.get("hinge", "left") == "left"
            ar = dr.get("arch")
            if ar:      # house #17: a round-headed (elliptical) doorway: jambs to the spring, an arch ring, an arched leaf
                zs, rz, rw = ar["spring"], ar["rz"], ar["ring"]
                rr, xc = (x1 - x0) / 2, (x0 + x1) / 2
                zh = zs + rz
                ztop = zh + rw
                for a, b in ((x0 - jw, x0), (x1, x1 + jw)):
                    hk.block(E, a, b, -jp, 0.0, 0.0, zs, jm, faces="xXy")
                # the rubble is cut in steps round the ring; the notches are closed at the joint plane behind the
                # blocks, and the ring's extrados runs back to that plane
                yj = rb["chamfer"] + 0.002
                E.push(gk.translate(0.0, yj, 0.0))
                hk.arch_ring(E, xc, zs, rr, rr + rw, -jp - yj, jm, rz0=rz, rz1=rz + rw)
                E.pop()
                hk.arch_spandrels(E, xc, zs, rr + rw, x0 - jw, x1 + jw, ztop, yj, stone, rz=rz + rw)
                steps = []
                n = 8
                for k in range(n):
                    za, zb = zs + (ztop - zs) * k / n, zs + (ztop - zs) * (k + 1) / n
                    hw = (rr + rw) * math.sqrt(max(1.0 - ((za - zs) / (rz + rw)) ** 2, 0.0))
                    steps.append((xc - hw, xc + hw, za - 0.001, zb))
                hk.reveal(E, (x0, x1, 0.0, zs), -jp, ly, jm, sides="lr")
                hk.arch_intrados(E, xc, zs, rr, -jp, ly, jm, rz=rz)
                w, h = x1 - x0 - 0.01, zh - F0 - 0.005

                def make(B, w=w, h=h, left=left):
                    loft_arched_leaf(B, w, h, zs - F0, dr, left)
                face_holes = [(x0 - jw, x1 + jw, 0.0, zs)] + steps
            else:
                zh = dr["z1"]
                ln = dr["lintel"]
                lx0, lx1 = ln["x"]
                for a, b in ((x0 - jw, x0), (x1, x1 + jw)):
                    hk.block(E, a, b, -jp, 0.0, 0.0, zh, jm, faces="xXy")
                hk.block(E, lx0, lx1, -ln["proud"], 0.0, zh, ln["z1"], jm, faces="xXyzZ")
                hk.reveal(E, (x0, x1, 0.0, zh), 0.0, ly, jm, sides="lrt")
                w, h = x1 - x0 - 0.01, zh - F0 - 0.005

                def make(B, w=w, h=h, left=left):
                    hk.plank_leaf(B, w, h, dr["mat"], dr["iron"], t=lt, planks=dr["planks"], straps=tuple(dr["straps"]),
                                  hinge="l" if left else "r", ring=dr.get("ring", 0.45))
                face_holes = [(x0 - jw, x1 + jw, 0.0, zh), (lx0, lx1, zh, ln["z1"])]
            hk.reveal(I, (x0, x1, F0, zh), ly + lt, t, "Plaster", sides="lrt")
            hk.block(E, x0, x1, -jp, t, 0.0, F0, jm, faces="yZ")                     # threshold
            separate_leaf(E, (x0 + 0.005) if left else (x1 - 0.005), left, w, h, ly, F0, lt, make, seed=31 + len(DOORS))
            core_holes = [(x0, x1, 0.0, zh)]
            inner_holes = [(x0, x1, F0, zh)]
            cut = (x0, x1, zh)
        for wn in g.get("windows", []):     # house #13: small barred windows in the rubble (frame, reveals, glass, bars)
            if wn["side"] != side:
                continue
            for wx0, wx1, wz0, wz1 in wn["holes"]:
                hk.barred_window(E, wx0, wx1, wz0, wz1, wn["depth"], wn.get("reveal", stone), wn["frame"], "Glass", wn["iron"],
                                 cols=wn["cols"], rows=wn["rows"], fw=wn["fw"])
                hk.reveal(I, (wx0, wx1, wz0, wz1), wn["depth"], t, "Plaster")
                face_holes = face_holes + [(wx0, wx1, wz0, wz1)]
                core_holes = core_holes + [(wx0, wx1, wz0, wz1)]
                inner_holes = inner_holes + [(wx0, wx1, wz0, wz1)]
        # house #21: "clad" {side: [[u0, u1, mat], ...]} parts of a side faced with flat boards (planks) instead of
        # rubble, flush with the rubble's joint plane; the rubble is cut out there, core and inner face stay whole
        for cu0, cu1, cmat in g.get("clad", {}).get(side, []):
            hk.flat_face(E, cu0, cu1, 0.0, Z1, cmat, holes=list(face_holes), cell=0.6)
            face_holes = face_holes + [(cu0, cu1, 0.0, Z1)]
        hk.rubble_face(E, 0.0, L, 0.0, Z1, stone, holes=face_holes, course=rb["course"], length=tuple(rb["length"]),
                       chamfer=rb["chamfer"], jitter=rb["jitter"], seed=7 + 101 * k)
        for bt in g.get("buttresses", []):  # house #17: battered buttresses, "y" [y0, y1] in house y on the "sides"
            if side in bt["sides"]:
                y0, y1 = bt["y"]
                u0, u1 = (y0, y1) if side == "right" else (L - y1, L - y0)
                hulls.append(xf(E, hk.wall_buttress(E, u0, u1, [tuple(p) for p in bt["prof"]], bt.get("mat", stone))))
        hk.wall_core(E, L, 0.0, ZT, t, holes=core_holes)
        hk.flat_face(I, t, L - t, F0, ZT, "Plaster", holes=inner_holes, y=t, inward=True)
        if cut:
            dx0, dx1, dz = cut
            hulls += [xf(E, hk.box_pts(0.0, dx0, 0.0, t, 0.0, ZT)), xf(E, hk.box_pts(dx1, L, 0.0, t, 0.0, ZT)),
                      xf(E, hk.box_pts(dx0, dx1, 0.0, t, dz, ZT))]
        else:
            hulls.append(xf(E, hk.box_pts(0.0, L, 0.0, t, 0.0, ZT)))
        E.pop()
        I.pop()


def build_townhouse_loft(spec):
    W, D, F0, CEIL = spec["width"], spec["depth"], spec["floor"], spec["ceiling"]
    i, tt = spec["frame"].get("inset", 0.0), spec["frame"]["t"]
    rf = spec["roof"]
    th = rf["thick"]
    prof = sorted(tuple(p) for p in rf["profile"])                # [(house x, top of the slates)], eave to eave

    def under(x):
        return roof_z(prof, x) - th
    E, I = hk.Builder(hk.MATERIALS, seed=11), hk.Builder(hk.MATERIALS, seed=12)
    hulls = []
    loft_ground(E, I, spec, hulls)
    # the timber storeys round the box inset from the stone (or the "box" of house #13)
    xl, xr, yf, yb = loft_box(spec)
    frames = {"front": ((xl, yf), (xr, yf)), "right": ((xr, yf), (xr, yb)), "back": ((xr, yb), (xl, yb)), "left": ((xl, yb), (xl, yf))}
    ws = spec["window_style"]
    for st in spec["storeys"]:
        z0, z1 = st["z"]
        for side in ("front", "right", "back", "left"):
            m, L = gk.wall_frame(*frames[side])
            wl = st["walls"].get(side, {})
            if "mirror" in wl:
                wl = jetty_mirror(st["walls"][wl["mirror"]], L)
            top = z1 if side in ("front", "back") else st.get("side_top", z1)
            E.push(m)
            I.push(m)
            jetty_wall(E, I, wl, L, z0, top, tt, ws, hulls)
            E.pop()
            I.pop()
    # the gables, framed up to the roof's underside, with principal rafters under it; loft doors or a window
    gb = spec["gables"]
    for side in ("front", "back"):
        m, L = gk.wall_frame(*frames[side])
        wl = gb[side]

        def hx(u, side=side):
            return xl + u if side == "front" else xr - u
        us = sorted({0.0, L} | {(p[0] - xl) if side == "front" else (xr - p[0]) for p in prof if xl < p[0] < xr})
        outline = [(u, under(hx(u))) for u in us]
        E.push(m)
        I.push(m)
        jetty_wall(E, I, wl, L, gb["z0"], outline, tt, ws, hulls)
        hk.verge_band(E, outline, gb["rafter"][0], gb["rafter"][1], "Timber")
        lf = wl.get("leaves")
        for x0, x1, hz0, hz1 in (wl.get("holes", []) if lf else []):
            ly, lt = lf["y"], lf["t"]
            hk.reveal(E, (x0, x1, hz0, hz1), 0.0, ly, "Timber")
            hk.reveal(I, (x0, x1, hz0, hz1), ly + lt, tt, "Plaster")
            w, h = (x1 - x0) / 2 - 0.0025, hz1 - hz0 - 0.01
            for left in (True, False):
                def make(B, w=w, h=h, left=left):
                    hk.plank_leaf(B, w, h, lf["mat"], lf["iron"], t=lt, planks=lf["planks"], straps=tuple(lf["straps"]),
                                  hinge="l" if left else "r", ring=0.0)
                separate_leaf(E, (x0 + 0.0025) if left else (x1 - 0.0025), left, w, h, ly, hz0 + 0.005, lt, make, seed=31 + len(DOORS))
        E.pop()
        I.pop()
    # bands round the house at the storey joints, and their ledges back to the timber walls
    outer, inner = hk.plan_loop(W, D), hk.plan_loop(W, D, inset=i)
    for b in spec["bands"]:
        if "box" in spec["frame"]:      # house #13: the bands run round the timber box; "bottom" closes the jetty's underside
            E.push(gk.translate(xl, yf, 0.0))
            hk.band_loop(E, xr - xl, yb - yf, b["z0"], b["z1"], b["proud"], b["mat"])
            E.pop()
            if "bottom" in b.get("ledges", []):
                loft_soffit(E, spec, b["z0"], b["mat"])
            continue
        hk.band_loop(E, W, D, b["z0"], b["z1"], b["proud"], b["mat"])
        for which in b.get("ledges", []):
            z, nz = (b["z1"], 1.0) if which == "top" else (b["z0"], -1.0)
            for k in range(4):
                o0, o1, n0, n1 = outer[k], outer[(k + 1) % 4], inner[k], inner[(k + 1) % 4]
                hk.rect(E, (*o0, z), (*o1, z), (*n1, z), (*n0, z), b["mat"], (0, 0, nz))
    loft_roof(E, spec, prof, hulls)
    ho = spec.get("hoist")
    if ho:
        hk.hoist_crane(E, ho["x"], ho["y_wall"], ho["y_tip"], ho["z_beam"], ho["beam_h"], tuple(ho["foot"]), ho["wheel_r"],
                       tuple(ho["block"]), ho["block_r"], ho["hook_z"], ho["iron"], ho["rope"])
    for bl in spec.get("blocks", []):   # house #13: free blocks (joist ends under the jetty); house #17: optional faces
        hk.block(E, *bl[:7], faces=bl[7] if len(bl) > 7 else "xXyz")
    for cb in spec["ground"].get("corners", []):   # house #17: battered clasping blocks round stone corners
        hulls.append(hk.corner_block(E, cb["at"][0], cb["at"][1], cb["s"][0], cb["s"][1], [tuple(p) for p in cb["prof"]], cb["a"],
                                     cb.get("mat", spec["ground"]["stone"])))
    # inside: one empty room from the floor up to a ceiling under the roof
    t = spec["ground"]["t"]
    hk.rect(I, (t, t, F0), (W - t, t, F0), (W - t, D - t, F0), (t, D - t, F0), "Timber", (0, 0, 1))
    c0, c1, c2, c3 = xl + tt, xr - tt, yf + tt, yb - tt
    hk.rect(I, (c0, c2, CEIL), (c1, c2, CEIL), (c1, c3, CEIL), (c0, c3, CEIL), "Plaster", (0, 0, -1))
    hulls.append(hk.box_pts(t, W - t, t, D - t, -0.3, F0))
    return E, I, hulls


def loft_roof(E, spec, prof, hulls):
    """The gable roof whose ridge runs front to back (house #7, split out by house #8): mansard_roof in its
    quarter-turned frame, an optional ridge cap and bargeboards over both verges."""
    W, D, CEIL = spec["width"], spec["depth"], spec["ceiling"]
    i = spec["frame"].get("inset", 0.0)
    bl, br, bf, bk = loft_box(spec)
    rf = spec["roof"]
    th = rf["thick"]
    ov = rf["overhang"]
    # the roof: mansard_roof in its quarter-turned frame; its hull comes back in that frame's coordinates.
    # The overhang is measured from the stone (or, with a "box" (house #13), from the timber box's front and back).
    if "box" in spec["frame"]:
        sub = {"width": bk - bf, "depth": br - bl, "ceiling": CEIL, "roof": rf}
        y_lo, y_hi = bf - ov, bk + ov
    else:
        sub = {"width": D - 2 * i, "depth": W - 2 * i, "ceiling": CEIL, "roof": dict(rf, overhang=ov + i)}
        y_lo, y_hi = -ov, D + ov
    E.push(loft_roof_frame(spec))
    n = len(hulls)
    mansard_roof(E, sub, [(br - x, z) for x, z in reversed(prof)], hulls)
    hulls[n:] = [xf(E, h) for h in hulls[n:]]
    E.pop()
    rc = rf.get("ridge_cap")                                      # [half width, height over the ridge]: closes the seam
    if rc:
        xr, zr = max(prof, key=lambda p: p[1])
        hk.block(E, xr - rc[0], xr + rc[0], y_lo - 0.01, y_hi + 0.01, zr - rc[0] * 1.2, zr + rc[1], rf["mat"], faces="xXyYZ")
    bb = rf.get("barge")             # bargeboards on both verges: [proud, top over the slates, foot under the underside]
    if bb:
        top = [(x, z + bb[1]) for x, z in prof]
        for yv, front in ((y_lo, True), (y_hi, False)):
            m, _ = gk.wall_frame((0.0, yv), (W, yv)) if front else gk.wall_frame((W, yv), (0.0, yv))
            outl = top if front else [(W - x, z) for x, z in reversed(top)]
            E.push(m)
            hk.verge_band(E, outl, bb[1] + th + bb[2], bb[0], rf["mat"])
            for (xa, za), (xb, zb) in zip(outl, outl[1:]):
                hk.rect(E, (xa, -bb[0], za), (xb, -bb[0], zb), (xb, 0.0, zb), (xa, 0.0, za), rf["mat"], (-(zb - za), 0.0, xb - xa))
            E.pop()


# ---------------------------------------------------------------------------------------------
# townhouse_stack (house #8, GlassblowersHighDraftFurnace): a narrow ashlar house with its gable to the front (the
# ridge runs front to back, roof as townhouse_loft's); four plain stone walls (jetty_wall with a "Stone" infill:
# windows, vent slits as louvres, the door hole), proud stone trim blocks per wall (door surround, sills, heads), a
# plank door in a timber frame (separate leaf); an octagonal brick chimney stack against one side wall: a stone pier
# (with a small window), a brick taper from the pier to the octagon, the tapering shaft with iron bands, a corbelled
# cap and a sooty flue; iron tie rods along the side wall and round the corners to anchor plates. One empty shell.
# ---------------------------------------------------------------------------------------------
def stack_chimney(E, spec, hulls):
    """The chimney stack (house coordinates): pier, taper, shaft, bands, cap, flue, tie rods and anchor plates."""
    ch = spec["stack"]
    cx, cy = ch["cx"], ch["cy"]
    pr = ch["pier"]
    (px0, px1), (py0, py1), pz = pr["x"], pr["y"], pr["z1"]
    pcx, pcy, hx, hy = (px0 + px1) / 2, (py0 + py1) / 2, (px1 - px0) / 2, (py1 - py0) / 2
    hk.block(E, px0, px1, py0, py1, 0.0, pz, pr["mat"], faces="yYZ")
    m, L = gk.wall_frame((px0, py1), (px0, py0))                 # the pier's outer face, seen from outside (-x)
    E.push(m)
    holes = []
    pw = pr.get("window")
    if pw:
        u0, u1 = py1 - pw["y"][1], py1 - pw["y"][0]
        hole = (u0, u1, pw["z"][0], pw["z"][1])
        holes.append(hole)
        hk.sash_window(E, *hole, pw["frame"], "Glass", pw["cols"], pw["rows"], y=pw["rec"], depth=pw["depth"], fw=pw["fw"], meeting=False)
        hk.reveal(E, hole, 0.0, pw["rec"], pr["mat"])
        hk.block(E, u0 - 0.06, u1 + 0.06, -0.05, 0.0, hole[2] - 0.12, hole[2], pr.get("trim", pr["mat"]), faces="xXyzZ")   # a sill
    hk.flat_face(E, 0.0, L, 0.0, pz, pr["mat"], holes=holes, cell=0.6)
    E.pop()
    sh = ch["shaft"]
    (z0, r0), (z1, r1) = sh["z0"], sh["z1"]

    def r_at(z):
        return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
    tp = ch["taper"]
    lo = hk.rect_ring(pcx, pcy, hx, hy, tp["chamfer"], pz)
    hi = hk.oct_ring(cx, cy, r0, z0)
    hk.ring_skin(E, lo, hi, sh["mat"])
    hk.octagon_profile(E, cx, cy, [(z0, r0), (z1, r1)] + [tuple(p) for p in ch["cap"]], sh["mat"])
    top_z, top_r = ch["cap"][-1]
    fl = ch["flue"]                                               # [apothem, depth, material]: the sooty opening
    hk.octagon_profile(E, cx, cy, [(top_z, top_r), (top_z, fl[0]), (top_z - fl[1], fl[0]), (top_z - fl[1], 0.0)], fl[2])
    for bz0, bz1 in ch["bands"]:
        hk.octagon_band(E, cx, cy, bz0, bz1, r_at(bz0), r_at(bz1), ch["band_proud"], ch["iron"])
    hulls.append(hk.box_pts(px0, px1, py0, py1, 0.0, pz))
    hulls.append([p for p in lo] + [p for p in hi])
    capr = max(r for _, r in ch["cap"])
    hulls.append(hk.oct_ring(cx, cy, r0, z0) + hk.oct_ring(cx, cy, r1, z1))
    hulls.append(hk.oct_ring(cx, cy, capr, z1) + hk.oct_ring(cx, cy, capr, top_z))
    # tie rods: along the side wall at x = rx, round the corners and along the front and back to anchor plates
    W, D = spec["width"], spec["depth"]
    for tr in ch["ties"]:
        z, rx = tr["z"], tr["x"]
        if tr.get("corners"):
            xp = tr["corners"]                                    # the anchor plates' x on the front and back faces
            hk.tie_rod(E, [(xp, rx, z), (rx, rx, z), (rx, D - rx, z), (xp, D - rx, z)], ch["iron"])
            hk.anchor_plate(E, (xp, 0.0, z), (0, -1, 0), ch["iron"])
            hk.anchor_plate(E, (xp, D, z), (0, 1, 0), ch["iron"])
        else:
            ys = tr["plates"]
            hk.tie_rod(E, [(rx, ys[0], z), (rx, ys[-1], z)], ch["iron"])
        for y in tr["plates"]:
            hk.anchor_plate(E, (0.0, y, z), (-1, 0, 0), ch["iron"])


def build_townhouse_stack(spec):
    W, D, F0, CEIL, t = spec["width"], spec["depth"], spec["floor"], spec["ceiling"], spec["wall"]
    rf = spec["roof"]
    th = rf["thick"]
    prof = sorted(tuple(p) for p in rf["profile"])                # [(house x, top of the slates)], eave to eave

    def under(x):
        return roof_z(prof, x) - th
    E, I = hk.Builder(hk.MATERIALS, seed=11), hk.Builder(hk.MATERIALS, seed=12)
    hulls = []
    ws = spec["window_style"]
    frames = {"front": ((0.0, 0.0), (W, 0.0)), "right": ((W, 0.0), (W, D)), "back": ((W, D), (0.0, D)), "left": ((0.0, D), (0.0, 0.0))}
    dr = spec["door"]
    for side in ("front", "right", "back", "left"):
        m, L = gk.wall_frame(*frames[side])
        wl = dict(spec["walls"].get(side, {}))
        wl.setdefault("infill", "Stone")
        if side in ("front", "back"):                             # the gables, up to the roof's underside
            def hx(u, side=side):
                return u if side == "front" else W - u
            us = sorted({0.0, L} | {(p[0] if side == "front" else W - p[0]) for p in prof if 0.0 < p[0] < W})
            top = [(u, under(hx(u))) for u in us]
        else:
            top = under(0.0 if side == "left" else W)
        if side == dr["side"]:
            wl["holes"] = wl.get("holes", []) + [[dr["x"][0], dr["x"][1], 0.0, dr["z1"]]]
        E.push(m)
        I.push(m)
        jetty_wall(E, I, wl, L, 0.0, top, t, ws, hulls)
        for x0, x1, y0, y1, bz0, bz1, mat in wl.get("blocks", []):    # proud stone trim: surrounds, sills, heads
            hk.block(E, x0, x1, y0, y1, bz0, bz1, mat, faces="xXyzZ")
        if side == dr["side"]:
            x0, x1 = dr["x"]
            zh, ly, lt = dr["z1"], dr["leaf_y"], dr["leaf_t"]
            fr = dr["frame"]
            fw, fy, head = fr["w"], fr["y"], fr["head"]
            hk.reveal(E, (x0, x1, 0.0, zh), 0.0, fy, dr["reveal"], sides="lrt")
            hk.block(E, x0, x0 + fw, fy, ly + lt, 0.0, head, fr["mat"], faces="Xyz")      # the timber frame
            hk.block(E, x1 - fw, x1, fy, ly + lt, 0.0, head, fr["mat"], faces="xyz")
            hk.block(E, x0, x1, fy, ly + lt, head, zh, fr["mat"], faces="yz")
            hk.reveal(I, (x0, x1, F0, zh), ly + lt, t, "Plaster", sides="lrt")
            hk.block(E, x0, x1, -0.02, t, 0.0, F0, dr["reveal"], faces="yZ")                # threshold
            lx0, lx1 = x0 + fw, x1 - fw
            w, h = lx1 - lx0 - 0.01, head - F0 - 0.005
            left = dr.get("hinge", "left") == "left"

            def make(B, w=w, h=h, left=left):
                hk.plank_leaf(B, w, h, dr["mat"], dr["iron"], t=lt, planks=dr["planks"], straps=tuple(dr["straps"]),
                              hinge="l" if left else "r", ring=dr.get("ring", 0.45))
            separate_leaf(E, (lx0 + 0.005) if left else (lx1 - 0.005), left, w, h, ly, F0, lt, make, seed=31 + len(DOORS))
        E.pop()
        I.pop()
    loft_roof(E, dict(spec, frame={"inset": 0.0}), prof, hulls)
    stack_chimney(E, spec, hulls)
    # inside: one empty room from the floor up to a ceiling under the roof
    hk.rect(I, (t, t, F0), (W - t, t, F0), (W - t, D - t, F0), (t, D - t, F0), "Timber", (0, 0, 1))
    hk.rect(I, (t, t, CEIL), (W - t, t, CEIL), (W - t, D - t, CEIL), (t, D - t, CEIL), "Plaster", (0, 0, -1))
    hulls.append(hk.box_pts(t, W - t, t, D - t, -0.3, F0))
    return E, I, hulls


# ---------------------------------------------------------------------------------------------
# townhouse_tavern (house #9, HighSpireTavern): a half-timbered shop house with its gable to the street and a stone
# tower at its back-left corner. A dark timber shopfront round the front and both sides of the front block
# (pilasters, shop windows on stallrisers, a glazed door under a transom, fascia, frieze, consoles, a bressummer);
# a jettied timber first floor (jetty_wall) with a canted oriel bay on corbels; the front gable jettied again over a
# bressummer, framed, with a verge rafter and bargeboards; a gable roof whose ridge runs front to back, its left slope
# cut back to the tower; a stone back block (jetty_wall, Stone) up to the eaves and the back gable; the square stone
# tower with quoins, round-headed windows high up, a round-headed door on its left face reached by a stone stair
# (front steps and a sloping side wall), a hipped bell-cast spire with a gabled dormer on every face, a short ridge
# and two spike finials. One empty shell inside.
# ---------------------------------------------------------------------------------------------
def shop_wall(E, I, wl, L, t, F0, sp, hulls):
    """One side of the shopfront in wall coordinates (pilaster faces on y = 0): pilasters, plaster spans, the recessed
    face (y = sp["face"]) with shop windows on sunk-panel stallrisers and (front) the door with its transom and a
    separate glazed leaf, the core, inner face, inner reveals and collision. Fascia, frieze and beam are separate."""
    fy, mat, head = sp["face"], sp["mat"], sp["head"]
    g0, g1 = sp["glass"]
    pz, pp = sp["plinth"]
    u0, u1 = wl.get("span", [0.0, L])
    solid = [tuple(p) for p in wl.get("pilasters", [])] + [tuple(p) for p in wl.get("plaster", [])]
    holes, inner = [], []
    for x0, x1 in wl.get("pilasters", []):
        hk.block(E, x0, x1, 0.0, fy, pz, head, mat, faces="xXy")
        hk.block(E, x0 - 0.02, x1 + 0.02, -pp, fy, 0.0, pz, mat, faces="xXyZ")
    for x0, x1 in wl.get("plaster", []):
        hk.flat_face(E, x0, x1, pz, head, "Plaster", cell=0.6)
        hk.block(E, x0, x1, -pp, 0.0, 0.0, pz, mat, faces="yZ")
    rs = sp["riser"]
    s0, s1, sproud = sp["sill"]
    for x0, x1, cols, rows in wl.get("windows", []):
        hk.sash_window(E, x0, x1, g0, g1, mat, "Glass", cols, rows, y=fy, depth=0.10, fw=0.07, meeting=False)
        hk.block(E, x0, x1, fy - sproud, fy + 0.10, s0, s1, mat, faces="xXyzZ")
        panel = (x0 + rs["margin"], x1 - rs["margin"], pz + rs["margin"], s0 - rs["margin"])
        holes.append(panel)
        hk.flat_face(E, *panel, mat, y=fy + rs["sunk"])
        hk.reveal(E, panel, fy, fy + rs["sunk"], mat)
        hk.block(E, x0, x1, fy - pp, fy, 0.0, pz, mat, faces="yZ")
        hk.reveal(I, (x0, x1, g0, g1), fy + 0.10, t, "Plaster")
        holes.append((x0, x1, g0, g1))
        inner.append((x0, x1, g0, g1))
    dr = wl.get("door")
    if dr:
        d = sp["door"]
        x0, x1 = dr
        r0, r1 = d["rail"]
        ly, lt = d["leaf_y"], d["leaf_t"]
        hk.block(E, x0, x1, fy - 0.03, fy + 0.10, r0, r1, mat, faces="yzZ")
        hk.sash_window(E, x0, x1, r1, g1, mat, "Glass", d["transom"], 1, y=fy, depth=0.08, fw=0.05, meeting=False)
        hk.reveal(E, (x0, x1, 0.0, r0), fy, ly, mat, sides="lr")
        hk.reveal(I, (x0, x1, F0, g1), ly + lt, t, "Plaster", sides="lrt")
        sw, smat = d["step"]
        hk.block(E, x0 - 0.05, x1 + 0.05, -sw, t, 0.0, F0, smat, faces="xXyZ")
        w, h = x1 - x0 - 0.01, r0 - F0 - 0.005
        left = d.get("hinge", "left") == "left"

        def make(B, w=w, h=h):
            hk.glazed_leaf(B, w, h, mat, "Glass", mat, t=lt, light=tuple(d["light"]), grid=tuple(d["grid"]), panel_z=tuple(d["panels"]))
        separate_leaf(E, (x0 + 0.005) if left else (x1 - 0.005), left, w, h, ly, F0, lt, make, seed=31 + len(DOORS))
        holes.append((x0, x1, 0.0, g1))
        inner.append((x0, x1, F0, g1))
    # the recessed face between the pilasters and plaster spans, up to the fascia
    spans = [(u0, u1)]
    for a, b in solid:
        spans = [s for sa, sb in spans for s in ((sa, min(sb, a)), (max(sa, b), sb)) if s[1] - s[0] > 1e-6]
    for a, b in spans:
        hk.flat_face(E, a, b, 0.0, head, mat, holes=[h for h in holes if a - 1e-6 <= h[0] and h[1] <= b + 1e-6], y=fy)
    top = sp["beam"][1]
    hk.wall_core(E, L, 0.0, top, t, holes=inner)
    hk.flat_face(I, u0, u1, F0, top, "Plaster", holes=inner, y=t, inward=True)
    if dr:
        x0, x1 = dr
        hulls += [xf(E, hk.box_pts(u0, x0, 0.0, t, 0.0, top)), xf(E, hk.box_pts(x1, u1, 0.0, t, 0.0, top)),
                  xf(E, hk.box_pts(x0, x1, 0.0, t, g1, top))]
    else:
        hulls.append(xf(E, hk.box_pts(u0, u1, 0.0, t, 0.0, top)))


def tavern_shop(E, I, spec, hulls):
    """The shopfront on the front and both sides of the front block, the corner pilasters, and (house coordinates) the
    fascia, frieze and beam round it, and the consoles over the pilasters."""
    W, F0 = spec["width"], spec["floor"]
    sp = spec["shop"]
    t, fy, mat = sp["t"], sp["face"], sp["mat"]
    Y = sp["y1"]                                                  # the front block's sides end at the tower / back block
    frames = {"front": ((0.0, 0.0), (W, 0.0)), "right": ((W, 0.0), (W, Y)), "left": ((0.0, Y), (0.0, 0.0))}
    for side, (p0, p1) in frames.items():
        m, L = gk.wall_frame(p0, p1)
        E.push(m)
        I.push(m)
        shop_wall(E, I, sp["walls"][side], L, t, F0, sp, hulls)
        cn = sp["console"]
        for x0, x1 in sp["walls"][side].get("pilasters", []) + sp["walls"][side].get("consoles", []):
            hk.console(E, (x0 + x1) / 2, 0.0, sp["frieze"][1], mat, out=cn["out"], height=cn["height"], width=cn["width"])
        E.pop()
        I.pop()
    pz, pp = sp["plinth"]
    head = sp["head"]
    for x0, x1, y0, y1 in sp["corners"]:                          # the corner pilasters, one block each
        hk.block(E, x0, x1, y0, y1, pz, head, mat, faces="xXyY")
        hk.block(E, x0 - (pp if x0 < 0.1 else 0.0), x1 + (pp if x1 > W - 0.1 else 0.0), y0 - pp, y1, 0.0, pz, mat, faces="xXyYZ")
    # fascia, frieze and beam round the front block: [z0, z1, proud], each back to the recessed face
    for (z0, z1, p), m_ in ((sp["fascia"], mat), (sp["frieze"], mat), (sp["beam"][:3], sp["beam"][3])):
        pr = sp.get("beam_right", W + p) if m_ == sp["beam"][3] else W + p
        hk.block(E, -p, pr, -p, fy, z0, z1, m_, faces="xXyzZ")
        hk.block(E, -p, fy, fy, Y, z0, z1, m_, faces="xzZY")
        hk.block(E, W - fy, pr, fy, Y, z0, z1, m_, faces="XzZY")


def tavern_oriel(E, I, spec, hulls):
    """The canted oriel bay on the first floor (house coordinates): its three glazed faces (timber frames, mullions,
    casements), the sill shelf and top block, the floor and roof plates, corbels under it, the inside faces."""
    o = spec["oriel"]
    P = [tuple(p) for p in o["plan"]]                            # back-left, front-left, front-right, back-right
    z0, z1 = o["glass"]
    b0, b1 = o["shelf"]
    c0, c1 = o["top"]
    ov = o["outset"]
    for k in range(3):
        m, L = gk.wall_frame(P[k], P[k + 1])
        n, mw, ew = o["lights"][k], o["mullion"], o["end"]
        lw = (L - 2 * ew - (n - 1) * mw) / n
        holes = [(ew + j * (lw + mw), ew + j * (lw + mw) + lw, z0 + 0.06, z1 - 0.06) for j in range(n)]
        E.push(m)
        I.push(m)
        hk.flat_face(E, 0.0, L, z0, z1, "Timber", holes=holes)
        for h in holes:
            hk.sash_window(E, *h, "Metal", "Glass", o["panes"][k][0], o["panes"][k][1], y=0.03, depth=0.05, fw=0.05, meeting=False)
            hk.reveal(E, h, 0.0, 0.03, "Timber")
            hk.reveal(E, h, 0.08, 0.10, "Timber")
        hk.flat_face(I, 0.0, L, z0, z1, "Timber", holes=holes, y=0.10, inward=True)
        ext = 0.0 if k == 1 else ov
        hk.block(E, -ext, L + ext, -ov, 0.10, b0, b1, "Timber", faces="xXyzZ")
        hk.block(E, -ext, L + ext, -ov, 0.10, c0, c1, "Timber", faces="xXyzZ")
        E.pop()
        I.pop()
    E.fan([(x, y, b0) for x, y in P], "Timber", (0, 0, -1))
    E.fan([(x, y, c1) for x, y in P], "Timber", (0, 0, 1))
    I.fan([(x, y, b1) for x, y in P], "Timber", (0, 0, 1))
    I.fan([(x, y, c0) for x, y in P], "Plaster", (0, 0, -1))
    for x0, x1 in o["corbels"]["x"]:
        y0, y1 = o["corbels"]["y"]
        hk.block(E, x0, x1, y0, y1, o["corbels"]["z"][0], b0, "Timber", faces="xXyz")
    hulls.append([(x, y, z) for x, y in P for z in (b0, c1)])


def tavern_roof(E, spec, prof, hulls):
    """The main gable roof, its ridge front to back: slates on the left slope in front of the tower, on the left slope
    behind it from the tower's right face up, and on the right slope; undersides, verge and eave edges, a ridge cap,
    bargeboards on the front verge and the back one, a spike finial at the front of the ridge."""
    rf = spec["roof"]
    th, mat, st = rf["thick"], rf["mat"], rf["step"]
    (xl, zl), (xm, zm), (xe, ze) = prof
    y0, y1 = rf["front"], rf["back"]
    cx, cy = rf["cut"]
    zc = roof_z(prof, cx)
    s = (zm - zl) / (xm - xl)
    parts = [((xl, zl), y0, cy, 70), ((cx, zc), cy, y1, 74), ((xe, ze), y0, y1, 78)]
    for (xa, za), ya, yb, seed in parts:
        gk.tile_facet(E, mat, (xa, ya, za), (xa, yb, za), (xm, yb, zm), (xm, ya, zm), pitch=rf["pitch"], step=st, seed=seed)
        dn = (s, 0.0, -1.0) if xa < xm else (-s, 0.0, -1.0)
        hk.rect(E, (xa, ya, za - th), (xa, yb, za - th), (xm, yb, zm - th), (xm, ya, zm - th), mat, dn)
        for yv, ny in ((ya, -1.0), (yb, 1.0)):                    # verge edges (the cut one sits against the tower)
            if (ny < 0 and abs(yv - y0) < 1e-6) or (ny > 0 and abs(yv - y1) < 1e-6):
                hk.rect(E, (xa, yv, za - th), (xm, yv, zm - th), (xm, yv, zm + st), (xa, yv, za + st), mat, (0, ny, 0))
        hulls.append([(x, y, z) for x, z0 in ((xa, za), (xm, zm)) for y in (ya, yb) for z in (z0 - th, z0)])
    for (x, z), ya, yb, nx in (((xl, zl), y0, cy, -1.0), ((xe, ze), y0, y1, 1.0)):     # eave edges
        hk.rect(E, (x, ya, z - th), (x, yb, z - th), (x, yb, z + st), (x, ya, z + st), mat, (nx, 0, 0))
    rc = rf["ridge_cap"]
    hk.block(E, xm - rc[0], xm + rc[0], y0 - 0.01, y1 + 0.01, zm - rc[0] * 1.2, zm + rc[1], mat, faces="xXyYZ")
    bb = rf["barge"]                                              # [proud, top over the slates, foot under the underside]
    for yv, front, pts in ((y0, True, prof), (y1, False, [(cx, zc), (xm, zm), (xe, ze)])):
        top = [(x, z + bb[1]) for x, z in pts]
        m, _ = gk.wall_frame((0.0, yv), (10.0, yv)) if front else gk.wall_frame((10.0, yv), (0.0, yv))
        outl = top if front else [(10.0 - x, z) for x, z in reversed(top)]
        E.push(m)
        hk.verge_band(E, outl, bb[1] + th + bb[2], bb[0], mat)
        for (xa, za), (xb, zb) in zip(outl, outl[1:]):
            hk.rect(E, (xa, -bb[0], za), (xb, -bb[0], zb), (xb, 0.0, zb), (xa, 0.0, za), mat, (-(zb - za), 0.0, xb - xa))
        E.pop()
    fn = rf["finial"]
    hk.spike_finial(E, xm, y0 - bb[0] / 2, zm + rc[1] - 0.02, fn["top"], fn["mat"], r=fn["r"])


def tavern_tower(E, I, spec, hulls):
    """The stone tower: four walls (jetty_wall, Stone) with quoins, round-headed windows, slits and the round-headed
    door on one face (a separate plank leaf under a fixed timber tympanum), the inside floor and ceiling."""
    tw = spec["tower"]
    X0, X1, Y0, Y1 = tw["box"]
    t, Z1, F0 = tw["t"], tw["z1"], spec["floor"]
    ws = spec["stone_window_style"]
    frames = {"front": ((X0, Y0), (X1, Y0)), "right": ((X1, Y0), (X1, Y1)), "back": ((X1, Y1), (X0, Y1)), "left": ((X0, Y1), (X0, Y0))}
    qn = tw["quoins"]
    for k, side in enumerate(("front", "right", "back", "left")):
        m, L = gk.wall_frame(*frames[side])
        fc = tw["faces"].get(side, {})
        wl = {"infill": "Stone", "louvres": fc.get("slits", []), "louvre_mat": "Metal"}
        arches = fc.get("windows", []) + ([fc["door"]] if "door" in fc else [])
        wl["holes"] = [[a["xc"] - a["r"], a["xc"] + a["r"], a["z0"], a["zs"] + a["r"]] for a in arches]
        E.push(m)
        I.push(m)
        jetty_wall(E, I, wl, L, 0.0, Z1, t, ws, hulls)
        hk.quoin_corner(E, 0.0, Z1, qn["course"], qn["long"], qn["short"], qn["proud"], qn["mat"], start_long=(k % 2 == 0))
        for a in fc.get("windows", []):
            xc, z0, zs, r = a["xc"], a["z0"], a["zs"], a["r"]
            hk.arched_opening(E, I, xc, z0, zs, r, t, a["rec"], "Stone", trim=a["trim"], ring_w=a["ring"], proud=a["proud"])
            hk.sash_window(E, xc - r, xc + r, z0, zs, a["frame"], "Glass", a["cols"], a["rows"], y=a["rec"], depth=0.06, fw=0.05, meeting=False)
            hk.fanlight(E, xc, zs, r, a["rec"] + 0.03, "Glass", a["frame"], spokes=a["spokes"])
        dr = fc.get("door")
        if dr:
            xc, z0, zs, r = dr["xc"], dr["z0"], dr["zs"], dr["r"]
            ly, lt = dr["leaf_y"], dr["leaf_t"]
            hk.arched_opening(E, I, xc, z0, zs, r, t, ly, "Stone", trim=dr["trim"], ring_w=dr["ring"], proud=dr["proud"], sill_h=0.0,
                              inner_from=ly + lt)
            arc = hk.arc_pts(xc, zs, r - 0.005, n=24)
            E.fan([(x, ly, z) for x, z in arc], dr["mat"], (0, -1, 0))               # the fixed tympanum over the leaf
            E.fan([(x, ly + lt, z) for x, z in arc], dr["mat"], (0, 1, 0))
            hk.reveal(E, (xc - r, xc + r, z0, zs), -dr["proud"], ly, "Stone", sides="b")
            hk.block(E, xc - r, xc + r, ly, ly + lt, zs - 0.06, zs, dr["mat"], faces="yYz")
            w, h = 2 * r - 0.01, zs - 0.06 - z0 - 0.005

            def make(B, w=w, h=h):
                hk.plank_leaf(B, w, h, dr["mat"], dr["iron"], t=lt, planks=dr["planks"], straps=tuple(dr["straps"]), hinge="l", ring=0.45)
            separate_leaf(E, xc - r + 0.005, True, w, h, ly, z0, lt, make, seed=31 + len(DOORS))
            hulls.pop()                                           # the wall's hull, replaced by three round the doorway
            hulls += [xf(E, hk.box_pts(0.0, xc - r, 0.0, t, 0.0, Z1)), xf(E, hk.box_pts(xc + r, L, 0.0, t, 0.0, Z1)),
                      xf(E, hk.box_pts(xc - r, xc + r, 0.0, t, zs + r, Z1)), xf(E, hk.box_pts(xc - r, xc + r, 0.0, t, 0.0, z0))]
        E.pop()
        I.pop()
    hk.rect(I, (X0 + t, Y0 + t, F0), (X1 - t, Y0 + t, F0), (X1 - t, Y1 - t, F0), (X0 + t, Y1 - t, F0), "Timber", (0, 0, 1))
    zc = tw["ceiling"]
    hk.rect(I, (X0 + t, Y0 + t, zc), (X1 - t, Y0 + t, zc), (X1 - t, Y1 - t, zc), (X0 + t, Y1 - t, zc), "Plaster", (0, 0, -1))
    hulls.append(hk.box_pts(X0 + t, X1 - t, Y0 + t, Y1 - t, -0.3, F0))


def tavern_spire(E, spec, hulls):
    """The hipped bell-cast spire on the tower (house_kit.spire_rings), a gabled dormer on every face
    (mansard_dormer in that face's frame), a ridge cap and a spike finial at each end of the ridge."""
    tw, sp = spec["tower"], spec["spire"]
    X0, X1, Y0, Y1 = tw["box"]
    rings = [tuple(r) for r in sp["rings"]]
    cs = hk.spire_rings(E, X0, X1, Y0, Y1, rings, "Roof", tw["z1"], pitch=sp["pitch"], step=sp["step"])
    hulls.append([p for c in (cs[0], cs[-1]) for p in c] + [(p[0], p[1], tw["z1"]) for p in cs[0]])
    frames = {"front": ((X0, Y0), (X1, Y0)), "right": ((X1, Y0), (X1, Y1)), "back": ((X1, Y1), (X0, Y1)), "left": ((X0, Y1), (X0, Y0))}
    dm = sp["dormer"]
    for side in ("front", "right", "back", "left"):
        m, L = gk.wall_frame(*frames[side])
        k = 1 if side in ("front", "back") else 2
        prof = [(rg[k], rg[0]) for rg in rings]
        sub = {"dormers": dict(dm, roof_back=dm["roof_back"][side in ("right", "left")])}
        E.push(m)
        n = len(hulls)
        mansard_dormer(E, sub, prof, L / 2, hulls)
        del hulls[n:]                                             # inside the spire's hull
        E.pop()
    z, iy, ix = rings[-1]
    rc = sp["ridge_cap"]
    yc = (Y0 + Y1) / 2
    hk.block(E, X0 + ix - 0.02, X1 - ix + 0.02, yc - rc[0], yc + rc[0], z - 0.02, z + rc[1], "Roof", faces="xXyYZ")
    fn = sp["finials"]
    for x in fn["x"]:
        hk.spike_finial(E, x, yc, z + rc[1] - 0.02, fn["top"], fn["mat"], r=fn["r"])


def tavern_stair(E, spec, hulls):
    """The stone stair to the tower door: a flight of steps in front of the tower between its side wall and the shop,
    with a landing at the tower, and the sloping side wall along the tower's face up to the door."""
    st = spec["stair"]
    x0, x1 = st["x"]
    ys, ye, yl = st["y"]                                          # first riser, top of the flight, the tower's face
    n, zt = st["risers"], st["top"]
    for k in range(n):
        ya = ys + (ye - ys) * k / n
        hk.block(E, x0, x1, ya, yl, 0.0, zt * (k + 1) / n, st["mat"], faces="yZ")
    hulls.append([(x, y, z) for x in (x0, x1) for y, z in ((ys, 0.0), (ye, zt), (yl, zt), (yl, 0.0))])
    sw = st["wall"]
    a, b = sw["x"]
    poly = [tuple(p) for p in sw["profile"]]                      # (y, z), the foot first, round to the back
    for x, nx in ((a, -1.0), (b, 1.0)):
        E.fan([(x, y, z) for y, z in poly], st["mat"], (nx, 0, 0))
    for (ya, za), (yb, zb) in zip(poly, poly[1:] + poly[:1]):
        if za < 1e-6 and zb < 1e-6:
            continue                                              # the foot on the ground
        hk.rect(E, (a, ya, za), (b, ya, za), (b, yb, zb), (a, yb, zb), st["mat"], (0.0, -(zb - za), yb - ya))
    hulls.append([(x, y, z) for x in (a, b) for y, z in poly])


def build_townhouse_tavern(spec):
    W, D, F0, CEIL = spec["width"], spec["depth"], spec["floor"], spec["ceiling"]
    rf = spec["roof"]
    th = rf["thick"]
    prof = sorted(tuple(p) for p in rf["profile"])                # [(house x, top of the slates)], eave, ridge, eave

    def under(x):
        return roof_z(prof, x) - th
    E, I = hk.Builder(hk.MATERIALS, seed=11), hk.Builder(hk.MATERIALS, seed=12)
    hulls = []
    ws = spec["window_style"]
    tavern_shop(E, I, spec, hulls)
    # the jettied first floor: front and both sides (they end against the tower and the back block)
    ff = spec["first"]
    (xa, xb), yf, Y = ff["x"], ff["front"], spec["shop"]["y1"]
    z0, z1 = ff["z"]
    frames = {"front": ((xa, yf), (xb, yf)), "right": ((xb, yf), (xb, Y)), "left": ((xa, Y), (xa, yf))}
    for side, (p0, p1) in frames.items():
        m, L = gk.wall_frame(p0, p1)
        wl = ff["walls"][side]
        if "mirror" in wl:
            wl = jetty_mirror(ff["walls"][wl["mirror"]], L)
        top = z1 if side == "front" else under(p0[0])
        E.push(m)
        I.push(m)
        jetty_wall(E, I, wl, L, z0, top, ff["t"], ws, hulls)
        E.pop()
        I.pop()
    tavern_oriel(E, I, spec, hulls)
    for c in ff.get("consoles", []):                              # brackets under the gable's jetty at the corners
        hk.console(E, c["x"], c["y"], c["z_top"], "Timber", out=c["out"], height=c["height"], width=c["width"])
    # the front gable over its bressummer, framed up to the roof's underside under a verge rafter
    gb = spec["gable"]
    ga, gbx = gb["x"]
    bx0, bx1, by0, by1, bz0, bz1 = gb["bressummer"]
    hk.block(E, bx0, bx1, by0, by1, bz0, bz1, "Timber", faces="xXyzZ")
    m, L = gk.wall_frame((ga, gb["y"]), (gbx, gb["y"]))
    us = sorted({0.0, L} | {p[0] - ga for p in prof if ga < p[0] < gbx})
    outline = [(u, under(u + ga)) for u in us]
    E.push(m)
    I.push(m)
    jetty_wall(E, I, gb["wall"], L, bz1, outline, gb["t"], ws, hulls)
    hk.verge_band(E, outline, gb["rafter"][0], gb["rafter"][1], "Timber")
    E.pop()
    I.pop()
    # the stone back block: its right side under the eave, the back gable, the return at the shop's side
    bk = spec["back_block"]
    x0b, y0b = bk["x0"], bk["y0"]
    xr = bk["x1"]
    sws = spec["stone_window_style"]
    for side in ("right", "back"):
        if side == "right":
            m, L = gk.wall_frame((xr, y0b), (xr, D))
            top = under(xr)
        else:
            m, L = gk.wall_frame((xr, D), (x0b, D))
            us = sorted({0.0, L} | {xr - p[0] for p in prof if x0b < p[0] < xr})
            top = [(u, under(xr - u)) for u in us]
        wl = dict(bk["walls"].get(side, {}), infill="Stone")
        E.push(m)
        I.push(m)
        jetty_wall(E, I, wl, L, 0.0, top, bk["t"], sws, hulls)
        E.pop()
        I.pop()
    rx0 = bk["return_x0"]
    hk.flat_face(E, rx0, xr, 0.0, under(xr), "Stone", y=y0b)
    dp = bk.get("downpipe")
    if dp:
        hk.block(E, *dp, "Metal", faces="xXyYZ")
    tavern_roof(E, spec, prof, hulls)
    tavern_tower(E, I, spec, hulls)
    tavern_spire(E, spec, hulls)
    tavern_stair(E, spec, hulls)
    # inside: the floor of the shop and back block, and one ceiling under the attic
    for x0, x1, y0, y1 in spec["inside"]["floor"]:
        hk.rect(I, (x0, y0, F0), (x1, y0, F0), (x1, y1, F0), (x0, y1, F0), "Timber", (0, 0, 1))
        hulls.append(hk.box_pts(x0, x1, y0, y1, -0.3, F0))
    for x0, x1, y0, y1 in spec["inside"]["ceiling"]:
        hk.rect(I, (x0, y0, CEIL), (x1, y0, CEIL), (x1, y1, CEIL), (x0, y1, CEIL), "Plaster", (0, 0, -1))
    return E, I, hulls


# ---------------------------------------------------------------------------------------------
# townhouse_gate (house #10, WaterWardensGatehouse): a stone gate block on battered corner and central buttresses,
# two flattened (elliptical) round arches running through it from the front to the back under barrel vaults,
# arch rings, impost bands round the piers, blind round-arched niches on the sides (the Meshy cross passages), a
# string course, a crenellated parapet (merlons with caps) round a slate-covered walk, an iron railing across the back
# arches (the plot ends at a drop); on the walk a timber watch room: plank walls (jetty_wall with a plank infill,
# dark posts, rails and top plates), round-headed glazed windows, scroll brackets under the eaves, a hipped slate
# roof (spire_rings), a ridge cap and two spike finials. The watch room is the one empty space inside.
# ---------------------------------------------------------------------------------------------
def arched_glass(B, xc, z0, zs, r, y, mat="Glass"):
    """Two-sided glass (2 mm apart) filling a round-headed opening in the plane y (wall coordinates)."""
    arc = hk.arc_pts(xc, zs, r, n=24)
    for yy, want in ((y - 0.001, (0, -1, 0)), (y + 0.001, (0, 1, 0))):
        hk.rect(B, (xc - r, yy, z0), (xc + r, yy, z0), (xc + r, yy, zs), (xc - r, yy, zs), mat, want)
        B.fan([(x, yy, z) for x, z in arc], mat, want)


def gate_block(E, spec, hulls):
    """The stone gate block (house coordinates): buttresses, faces with the arch and niche holes, the through
    passages (pier walls, elliptical vaults), arch rings, impost bands, string course, parapet, merlons, walk."""
    g = spec["gate"]
    W, D = spec["width"], spec["depth"]
    bx0, bx1, by0, by1 = g["body"]
    dep = by1 - by0
    st, tr = g["stone"], g["trim"]
    im = g["impost"]
    iz0, iz1, ip = im["z"][0], im["z"][1], im["proud"]
    rg = g["ring"]
    pp = g["parapet"]
    t, sill, walk = pp["t"], pp["sill"], pp["walk"]
    frames = {"front": ((bx0, by0), (bx1, by0)), "right": ((bx1, by0), (bx1, by1)),
              "back": ((bx1, by1), (bx0, by1)), "left": ((bx0, by1), (bx0, by0))}
    # --- buttresses: corner ones battered on both outer faces, central ones on the front / back face only
    bt = g["buttress"]
    cw, cd, zb = bt["corner"][0], bt["corner"][1], iz0
    for sx in (1, -1):
        for sy in (1, -1):
            def P(x, y, z, sx=sx, sy=sy):                  # corner-local (x, y from the corner outwards = negative)
                return (x if sx > 0 else W - x, y if sy > 0 else D - y, z)
            xo0, yo0 = 0.0, 0.0                            # the foot's outer corner
            xo1, yo1 = bx0 - ip, by0 - ip                  # the top's outer line (flush with the impost band)
            xi, yi = cw, cd
            pts = [P(xo0, yo0, 0.0), P(xi, yo0, 0.0), P(xi, yi, 0.0), P(xo0, yi, 0.0),
                   P(xo1, yo1, zb), P(xi, yo1, zb), P(xi, yi, zb), P(xo1, yi, zb)]
            a0, b0, c0, d0, a1, b1, c1, d1 = pts
            hk.rect(E, a0, b0, b1, a1, mat=st, want=(0, -sy, 0.4))                         # front slope
            hk.rect(E, a0, d0, d1, a1, mat=st, want=(-sx, 0, 0.4))                         # side slope
            hk.rect(E, b0, P(xi, by0, 0.0), P(xi, by0, zb), b1, mat=st, want=(sx, 0, 0))   # inner face across x
            hk.rect(E, d0, P(bx0, yi, 0.0), P(bx0, yi, zb), d1, mat=st, want=(0, sy, 0))   # inner face across y
            hulls.append([p for p in pts])
    for xc in bt["central"]:
        x0, x1 = xc - bt["central_half"], xc + bt["central_half"]
        for sy in (1, -1):
            yf = 0.0 if sy > 0 else D
            yt = (by0 - ip) if sy > 0 else (by1 + ip)
            yw = by0 if sy > 0 else by1
            hk.rect(E, (x0, yf, 0.0), (x1, yf, 0.0), (x1, yt, zb), (x0, yt, zb), st, (0, -sy, 0.4))
            for x, nx in ((x0, -1), (x1, 1)):
                hk.rect(E, (x, yf, 0.0), (x, yw, 0.0), (x, yw, zb), (x, yt, zb), st, (nx, 0, 0))
            hulls.append([(x, y, z) for x in (x0, x1) for y, z in ((yf, 0.0), (yw, 0.0), (yt, zb), (yw, zb))])
    # --- the four faces up to the parapet's sill, with the arch (front, back) and niche (sides) holes
    arches = g["arches"]                                   # [{"xc", "r", "rz"}] in house x; spring at the impost top
    zs = iz1
    nc = g["niche"]
    for side, (p0, p1) in frames.items():
        m, L = gk.wall_frame(p0, p1)
        E.push(m)
        if side in ("front", "back"):
            loc = [(a["xc"] - bx0) if side == "front" else (bx1 - a["xc"]) for a in arches]
            holes = [(xc - a["r"], xc + a["r"], 0.0, zs + a["rz"]) for xc, a in zip(loc, arches)]
            hk.flat_face(E, 0.0, L, 0.0, sill, st, holes=holes, cell=0.6)
            for xc, a in zip(loc, arches):
                r, rz = a["r"], a["rz"]
                hk.arch_spandrels(E, xc, zs, r, xc - r, xc + r, zs + rz, 0.0, st, rz=rz)
                hk.arch_ring(E, xc, zs, r, r + rg["w"], -rg["proud"], tr, rz0=rz, rz1=rz + rg["crown"])
                if side == "front":                        # the passage: pier walls and the vault, front to back
                    hk.reveal(E, (xc - r, xc + r, 0.0, zs), 0.0, dep, st, sides="lr")
                    hk.arch_intrados(E, xc, zs, r, -rg["proud"], dep + rg["proud"], st, rz=rz)
            # impost bands over the piers, wrapping the corners
            edges = sorted([0.0 - ip, L + ip] + [v for xc, a in zip(loc, arches) for v in (xc - a["r"], xc + a["r"])])
            for k in range(0, len(edges), 2):
                hk.block(E, edges[k], edges[k + 1], -ip, 0.0, iz0, iz1, tr, faces="xXyzZ")
        else:
            xc, r = L / 2, nc["r"]
            hole = (xc - r, xc + r, 0.0, zs + r)
            hk.flat_face(E, 0.0, L, 0.0, sill, st, holes=[hole], cell=0.6)
            hk.arch_spandrels(E, xc, zs, r, xc - r, xc + r, zs + r, 0.0, st)
            hk.arch_ring(E, xc, zs, r, r + nc["ring"], -rg["proud"], tr)
            hk.reveal(E, hole, 0.0, nc["depth"], st, sides="lr")
            hk.arch_intrados(E, xc, zs, r, -rg["proud"], nc["depth"], st)
            hk.rect(E, (xc - r, nc["depth"], 0.0), (xc + r, nc["depth"], 0.0), (xc + r, nc["depth"], zs), (xc - r, nc["depth"], zs), st, (0, -1, 0))
            E.fan([(x, nc["depth"], z) for x, z in hk.arc_pts(xc, zs, r, n=24)], st, (0, -1, 0))
            hk.block(E, 0.0, xc - r, -ip, 0.0, iz0, iz1, tr, faces="XyzZ")
            hk.block(E, xc + r, L, -ip, 0.0, iz0, iz1, tr, faces="xyzZ")
        E.pop()
    # --- string course right round the body
    sc = g["string"]
    E.push(gk.translate(bx0, by0, 0.0))
    hk.band_loop(E, bx1 - bx0, dep, sc["z"][0], sc["z"][1], sc["proud"], tr)
    E.pop()
    # --- parapet: inner faces, the sill's top, the walk, merlons with caps
    ix0, ix1, iy0, iy1 = bx0 + t, bx1 - t, by0 + t, by1 - t
    outer = [(bx0, by0), (bx1, by0), (bx1, by1), (bx0, by1)]
    inner = [(ix0, iy0), (ix1, iy0), (ix1, iy1), (ix0, iy1)]
    ins = [(0, 1, 0), (-1, 0, 0), (0, -1, 0), (1, 0, 0)]
    for k in range(4):
        a, b = inner[k], inner[(k + 1) % 4]
        hk.rect(E, (*a, walk), (*b, walk), (*b, sill), (*a, sill), st, ins[k])
        o0, o1 = outer[k], outer[(k + 1) % 4]
        hk.rect(E, (*o0, sill), (*o1, sill), (*b, sill), (*a, sill), st, (0, 0, 1))
    wr = spec["watch"]
    rx0, rx1, ry0, ry1 = wr["planks"]                       # the plank planes: the walk runs up to them
    for x0, x1, y0, y1 in ((ix0, ix1, iy0, ry0), (ix0, ix1, ry1, iy1), (ix0, rx0, ry0, ry1), (rx1, ix1, ry0, ry1)):
        hk.rect(E, (x0, y0, walk), (x1, y0, walk), (x1, y1, walk), (x0, y1, walk), g["walk_mat"], (0, 0, 1))
    mz1, (cz, cp) = pp["merlon_top"], pp["cap"]
    blocks = []
    fc, sc_ = pp["corner"]                                  # corner merlons: length along the front / along the side
    for x0, x1 in ((bx0, bx0 + fc), (bx1 - fc, bx1)):
        for y0, y1 in ((by0, by0 + sc_), (by1 - sc_, by1)):
            blocks.append((x0, x1, y0, y1))
    for x0, x1 in pp["front"]:                              # the others, in house x (front and back alike)
        blocks += [(x0, x1, by0, iy0), (x0, x1, iy1, by1)]
    for y0, y1 in pp["side"]:
        blocks += [(bx0, ix0, y0, y1), (ix1, bx1, y0, y1)]
    for x0, x1, y0, y1 in blocks:
        hk.block(E, x0, x1, y0, y1, sill, mz1, st, faces="xXyY")
        hk.block(E, x0 - cp, x1 + cp, y0 - cp, y1 + cp, mz1, mz1 + cz, tr, faces="xXyYzZ")
    # --- an iron railing across each back arch, over the drop behind the plot
    rl = g.get("railing")
    if rl:
        for a in arches:
            x0, x1 = a["xc"] - a["r"], a["xc"] + a["r"]
            hk.iron_railing(E, x0, x1, by1 - rl["in"], 0.0, rl["h"], rl["mat"], pitch=rl["pitch"], ends=False)
            hulls.append(hk.box_pts(x0, x1, by1 - rl["in"] - 0.05, by1 - rl["in"] + 0.05, 0.0, rl["h"]))
    # --- collision: piers, the masonry over the vaults, the parapet
    xs = sorted([bx0, bx1] + [v for a in arches for v in (a["xc"] - a["r"], a["xc"] + a["r"])])
    for k in range(0, len(xs), 2):
        hulls.append(hk.box_pts(xs[k], xs[k + 1], by0, by1, 0.0, walk))
    for a in arches:
        hulls.append(hk.box_pts(a["xc"] - a["r"], a["xc"] + a["r"], by0, by1, zs + 0.5 * a["rz"], walk))
    top = mz1 + cz
    hulls += [hk.box_pts(bx0, bx1, by0, iy0, walk, top), hk.box_pts(bx0, bx1, iy1, by1, walk, top),
              hk.box_pts(bx0, ix0, iy0, iy1, walk, top), hk.box_pts(ix1, bx1, iy0, iy1, walk, top)]


def gate_watch(E, I, spec, hulls):
    """The timber watch room on the walk: four plank walls (jetty_wall, plank infill in the Door slot, posts, rails
    and top plates as plates in the Timber slot), corner posts, round-headed glazed windows, scroll brackets under
    the eaves, the hipped roof (spire_rings) with a ridge cap and two spike finials; the empty room inside."""
    wr = spec["watch"]
    walk = spec["gate"]["parapet"]["walk"]
    rx0, rx1, ry0, ry1 = wr["planks"]
    px0, px1, py0, py1 = wr["posts"]                        # the posts' outer faces: the walls' rectangle for the roof
    zt, t = wr["top"], wr["t"]
    frames = {"front": ((rx0, ry0), (rx1, ry0)), "right": ((rx1, ry0), (rx1, ry1)),
              "back": ((rx1, ry1), (rx0, ry1)), "left": ((rx0, ry1), (rx0, ry0))}
    ws = {"frame": "Timber", "rec": wr["rec"], "depth": 0.04, "fw": 0.04}
    for side, (p0, p1) in frames.items():
        m, L = gk.wall_frame(p0, p1)
        wl = dict(wr["walls"]["front" if side in ("front", "back") else "side"])
        wins = wl.pop("windows", [])
        wl["holes"] = [[w["xc"] - w["r"], w["xc"] + w["r"], w["z0"], w["zs"] + w["r"]] for w in wins]
        wl["infill"] = wr["infill"]
        E.push(m)
        I.push(m)
        jetty_wall(E, I, wl, L, walk, zt, t, ws, hulls)
        hulls.pop()                                         # one box for the whole room instead
        for w in wins:
            hk.arched_opening(E, I, w["xc"], w["z0"], w["zs"], w["r"], t, wr["rec"], wr["infill"], trim=None)
            arched_glass(E, w["xc"], w["z0"], w["zs"], w["r"], wr["rec"])
        bk = wr["brackets"]
        for x in wl.get("bracket_x", []):
            hk.console(E, x, -bk["wall"], bk["z_top"], "Timber", out=bk["out"], height=bk["height"], width=bk["width"])
        E.pop()
        I.pop()
    for x0, x1 in ((px0, rx0 + (rx0 - px0) * 1.25), (rx1 - (px1 - rx1) * 1.25, px1)):
        for y0, y1 in ((py0, ry0 + (ry0 - py0) * 1.25), (ry1 - (py1 - ry1) * 1.25, py1)):
            hk.block(E, x0, x1, y0, y1, walk, zt, "Timber", faces="xXyY")
    hulls.append(hk.box_pts(px0, px1, py0, py1, walk, zt))
    # the room inside: floor on the walk, a ceiling under the roof
    fx0, fx1, fy0, fy1 = rx0 + t, rx1 - t, ry0 + t, ry1 - t
    hk.rect(I, (fx0, fy0, walk + 0.005), (fx1, fy0, walk + 0.005), (fx1, fy1, walk + 0.005), (fx0, fy1, walk + 0.005), "Timber", (0, 0, 1))
    c = wr["ceiling"]
    hk.rect(I, (fx0, fy0, c), (fx1, fy0, c), (fx1, fy1, c), (fx0, fy1, c), "Plaster", (0, 0, -1))
    # the hipped roof, its ridge cap and the finials
    rf = wr["roof"]
    rings = [tuple(r) for r in rf["rings"]]
    cs = hk.spire_rings(E, px0, px1, py0, py1, rings, "Roof", zt, pitch=rf["pitch"], step=rf["step"])
    hulls.append([p for cc in (cs[0], cs[-1]) for p in cc] + [(p[0], p[1], zt) for p in cs[0]])
    z, iy, ix = rings[-1]
    rc = rf["ridge_cap"]
    yc = (py0 + py1) / 2
    hk.block(E, px0 + ix - 0.02, px1 - ix + 0.02, yc - rc[0], yc + rc[0], z - 0.02, z + rc[1], "Roof", faces="xXyYZ")
    fn = rf["finials"]
    for x in (px0 + ix, px1 - ix):
        hk.spike_finial(E, x, yc, z + rc[1] - 0.02, fn["top"], fn["mat"], r=fn["r"])


def build_townhouse_gate(spec):
    E, I = hk.Builder(hk.MATERIALS, seed=11), hk.Builder(hk.MATERIALS, seed=12)
    hulls = []
    gate_block(E, spec, hulls)
    gate_watch(E, I, spec, hulls)
    return E, I, hulls


# ---------------------------------------------------------------------------------------------
# townhouse_clocktower (house #11, ClockworkEngineersClockTower): a square stone clock tower. A shaft (four plain
# ashlar walls) on clasping corner buttresses with set-offs, a round-headed plank door on the front, a slit window and
# a big round-headed gear opening on every face (brass spur gears in a dark recess); over a corbel strip the wider clock
# stage (a recessed brass plate with a clock dial front and back, open works of gears on the sides), a band and a
# cornice; round corner turrets on moulded corbels with slits, brass bands, slate cones, brass balls and spikes; a
# hipped slate roof with an arched dormer on each face; an open lantern (a round arch through each face in stone and
# brass rings, pilasters and corner piers with pinnacles, gablets) under a square slate spire with brass ribs, two
# brass balls and a spike. The shaft and stage are one empty space inside.
# ---------------------------------------------------------------------------------------------
def tower_frames(C, h):
    """Wall frames of a square of half size h about (C, C), as townhouse sides: front, right, back, left."""
    a, b = C - h, C + h
    return {"front": ((a, a), (b, a)), "right": ((b, a), (b, b)), "back": ((b, b), (a, b)), "left": ((a, b), (a, a))}


def clock_shaft(E, I, spec, hulls):
    """The shaft walls (wall coordinates per side): faces, core, door, slit, gear opening with its gears, corbel strip."""
    C, sh = spec["centre"], spec["shaft"]
    H, t, Z1 = sh["half"], sh["t"], sh["z1"]
    sl, op, dr = sh["slit"], sh["opening"], sh["door"]
    stage_out = spec["stage"]["half"] - H
    junk = hk.Builder(hk.MATERIALS, seed=99)                       # inner reveals of openings closed inside the wall
    for side, (p0, p1) in tower_frames(C, H).items():
        m, L = gk.wall_frame(p0, p1)
        xc = L / 2
        E.push(m)
        I.push(m)
        holes = [(xc - sl["r"], xc + sl["r"], sl["z0"], sl["zs"] + sl["r"]), (xc - op["r"], xc + op["r"], op["z0"], op["zs"] + op["r"])]
        inner_holes = []
        if side == "front":
            dh = (xc - dr["r"], xc + dr["r"], dr["z0"], dr["zs"] + dr["r"])
            holes.append(dh)
            inner_holes.append(dh)
        hk.flat_face(E, 0.0, L, 0.0, Z1, "Stone", holes=holes, cell=0.6)
        hk.wall_core(E, L, 0.0, Z1, t, holes=holes)
        hk.flat_face(I, 0.0, L, spec["floor"], spec["ceiling"], "Plaster", holes=inner_holes, y=t, inward=True)
        # the slit window: a stone surround, dark two-sided glass
        hk.arched_opening(E, junk, xc, sl["z0"], sl["zs"], sl["r"], t, sl["rec"], "Stone", trim="Trim", ring_w=sl["ring"], proud=sl["proud"],
                          sill_h=sl["sill"], inner_from=sl["rec"])
        arched_glass(E, xc, sl["z0"], sl["zs"], sl["r"], sl["rec"])
        # the gear opening: a surround, the recess closed by a dark back, gears standing in it
        r, z0, zs, rec = op["r"], op["z0"], op["zs"], op["rec"]
        hk.arched_opening(E, junk, xc, z0, zs, r, t, rec, "Stone", trim="Trim", ring_w=op["ring"], proud=op["proud"], sill_h=op["sill"],
                          inner_from=rec)
        hk.rect(E, (xc - r, rec, z0), (xc + r, rec, z0), (xc + r, rec, zs), (xc - r, rec, zs), op["back"], (0, -1, 0))
        E.fan([(x, rec, z) for x, z in hk.arc_pts(xc, zs, r, n=24)], op["back"], (0, -1, 0))
        for g in spec["gears"][side]:
            hk.spur_gear(E, xc + g["dx"], g["z"], g["y"], g["r"], g["teeth"], "Brass", spokes=g["spokes"], phase=g["phase"], axle="Metal")
        # the corbel strip from the shaft face out to the clock stage's face (its ends run into the turret corbels)
        c0, c1 = sh["corbel"]
        hk.rect(E, (0.0, 0.0, c0), (L, 0.0, c0), (L, -stage_out, c1), (0.0, -stage_out, c1), "Trim", (0, -1, -0.5))
        if side == "front":                                       # the round-headed plank door, as on the tavern tower
            r, z0, zs = dr["r"], dr["z0"], dr["zs"]
            ly, lt = dr["leaf_y"], dr["leaf_t"]
            hk.arched_opening(E, I, xc, z0, zs, r, t, ly, "Stone", trim="Trim", ring_w=dr["ring"], proud=dr["proud"], sill_h=0.0,
                              inner_from=ly + lt)
            arc = hk.arc_pts(xc, zs, r - 0.005, n=24)
            E.fan([(x, ly, z) for x, z in arc], dr["mat"], (0, -1, 0))               # the fixed tympanum over the leaf
            E.fan([(x, ly + lt, z) for x, z in arc], dr["mat"], (0, 1, 0))
            hk.reveal(E, (xc - r, xc + r, z0, zs), -dr["proud"], ly, "Stone", sides="b")       # the threshold
            hk.block(E, xc - r, xc + r, ly, ly + lt, zs - 0.06, zs, dr["mat"], faces="yYz")
            w, h = 2 * r - 0.01, zs - 0.06 - z0 - 0.005

            def make(B, w=w, h=h):
                hk.plank_leaf(B, w, h, dr["mat"], dr["iron"], t=lt, planks=dr["planks"], straps=tuple(dr["straps"]), hinge="l", ring=0.45)
            separate_leaf(E, xc - r + 0.005, True, w, h, ly, z0, lt, make, seed=31 + len(DOORS))
            hulls += [xf(E, hk.box_pts(0.0, xc - r, 0.0, t, 0.0, Z1)), xf(E, hk.box_pts(xc + r, L, 0.0, t, 0.0, Z1)),
                      xf(E, hk.box_pts(xc - r, xc + r, 0.0, t, zs + r, Z1))]
        else:
            hulls.append(xf(E, hk.box_pts(0.0, L, 0.0, t, 0.0, Z1)))
        E.pop()
        I.pop()
    # clasping buttresses at the four corners
    bt = spec["buttress"]
    prof = [tuple(p) for p in bt["profile"]]
    for sx in (-1, 1):
        for sy in (-1, 1):
            hulls.append(hk.corner_block(E, C + sx * H, C + sy * H, sx, sy, prof, bt["a"], "Stone"))


def clock_stage(E, spec, hulls):
    """The clock stage: walls on the wider square, plate recesses with the clocks (front, back) or open works (sides),
    the band at its foot and the cornice; the corner turrets on their corbels."""
    C, sg, sh = spec["centre"], spec["stage"], spec["shaft"]
    S, z0, z1 = sg["half"], sg["z0"], sg["z1"]
    ts = S - (sh["half"] - sh["t"])                               # down to the shaft's inner plane
    pl = sg["plate"]
    for side, (p0, p1) in tower_frames(C, S).items():
        m, L = gk.wall_frame(p0, p1)
        xc, ph, cz, rc = L / 2, pl["half"], pl["cz"], pl["recess"]
        hole = (xc - ph, xc + ph, cz - ph + 0.06, cz + ph - 0.06)
        E.push(m)
        hk.flat_face(E, 0.0, L, z0, z1, "Trim", holes=[hole], cell=0.6)
        hk.wall_core(E, L, z0, z1, ts)
        hk.reveal(E, hole, 0.0, rc, "Trim")
        E.push(gk.translate(0.0, rc + pl["proud"], 0.0))         # the plate's front face closes the recess at y = rc
        hz = ph - 0.06                                           # the plate is a little lower than wide, as on the Meshy
        if side in sg["clock"]:
            E.push(gk.translate(xc, 0.0, cz) @ np.diag([1.0, 1.0, hz / ph, 1.0]) @ gk.translate(-xc, 0.0, -cz))
            hk.clock_dial(E, xc, cz, ph, pl["r"], "Brass", "Brass", "Dial", "Metal", brass="Metal", plate_proud=pl["proud"], rosette="Brass", centre="Brass")
            E.pop()
        else:
            E.push(gk.translate(xc, 0.0, cz) @ np.diag([1.0, 1.0, hz / ph, 1.0]) @ gk.translate(-xc, 0.0, -cz))
            hk.blank_dial(E, xc, cz, ph, pl["r"], "Brass", "Brass", "Bronze", plate_proud=pl["proud"])
            E.pop()
            for g in sg["works"]:
                hk.spur_gear(E, xc + g["dx"], cz + g["dz"], -pl["proud"] - 0.11, g["r"], g["teeth"], "Brass", t=0.06,
                             spokes=g["spokes"], phase=g["phase"], axle="Metal")
        E.pop()
        E.pop()
    E.push(gk.translate(C - S, C - S, 0.0))
    b0, b1, bp = sg["band"]
    hk.band_loop(E, 2 * S, 2 * S, b0, b1, bp, "Trim")
    c0, c1, cp = sg["cornice"]
    hk.band_loop(E, 2 * S, 2 * S, c0, c1, cp, "Trim")
    E.pop()
    hulls.append(hk.box_pts(C - S, C + S, C - S, C + S, z0, sg["cornice"][1]))
    # the corner turrets
    tu = spec["turret"]
    r = tu["r"]
    for sx in (-1, 1):
        for sy in (-1, 1):
            cx, cy = C + sx * tu["at"], C + sy * tu["at"]
            E.lathe([[tuple(p) for p in tu["corbel"]]], "Trim", segs=24, center=(cx, cy, 0.0), smooth=False)
            E.lathe([[(r, tu["corbel"][-1][1]), (r, tu["top"])]], "Trim", segs=24, center=(cx, cy, 0.0), smooth=True)
            ba0, ba1, br = tu["band"]
            E.lathe([[(r, ba0), (br, ba0), (br, ba1)]], "Brass", segs=24, center=(cx, cy, 0.0), smooth=False)
            cr, apex = tu["cone"]
            E.lathe([[(br, ba1), (cr, ba1), (cr, ba1 + 0.04), (0.001, apex)]], "Roof", segs=16, center=(cx, cy, 0.0), smooth=False)
            E.push(gk.translate(cx, cy, apex - 0.04))
            gk.ball(E, "Brass", tu["ball"])
            E.pop()
            s0, s1, sr = tu["spike"]
            hk.spike_finial(E, cx, cy, s0 - 0.04, s1, "Metal", r=sr)
            for ang in ((0.0 if sx > 0 else 180.0), (90.0 if sy > 0 else 270.0)):   # slits on the two outer faces
                E.push(gk.translate(cx, cy, 0.0) @ gk.rot_z(ang))
                for za, zb in tu["slits"]:
                    hk.block(E, r - 0.012, r + 0.012, -0.045, 0.045, za, zb, "Metal", faces="XyYzZ")
                E.pop()
            ring = [(cx + r * math.cos(a), cy + r * math.sin(a)) for a in np.radians(np.arange(0, 360, 45))]
            hulls.append([(x, y, z) for x, y in ring for z in (tu["corbel"][2][1], tu["top"])] + [(cx, cy, tu["corbel"][0][1])])
            hulls.append([(cx + cr * math.cos(a), cy + cr * math.sin(a), ba1) for a in np.radians(np.arange(0, 360, 45))] + [(cx, cy, apex)])


def clock_roof(E, spec, hulls):
    """The hipped roof over the stage with an arched dormer on each face, and the lantern's base on its flat top."""
    C, S = spec["centre"], spec["stage"]["half"]
    rf = spec["roof"]
    rings = [tuple(r) for r in rf["rings"]]
    cs = hk.spire_rings(E, C - S, C + S, C - S, C + S, rings, "Roof", rf["soffit"], pitch=rf["pitch"], step=rf["step"])
    hulls.append([p for c in (cs[0], cs[-1]) for p in c])
    dm = rf["dormer"]
    w = dm["win"]
    for side, (p0, p1) in tower_frames(C, S).items():
        m, L = gk.wall_frame(p0, p1)
        xc = L / 2
        E.push(m)
        hk.arched_block(E, xc, dm["w"], dm["z0"], dm["spring"], dm["front"], dm["back"], "Trim")
        E.push(gk.translate(0.0, dm["front"], 0.0))
        arched_glass(E, xc, w["z0"], w["zs"], w["r"], -0.006)
        rr = w["r"] + dm["ring"]
        hk.arch_ring(E, xc, w["zs"], w["r"], rr, -0.03, "Brass")
        hk.block(E, xc - rr, xc - w["r"], -0.03, 0.0, w["z0"], w["zs"], "Brass", faces="xXyz")
        hk.block(E, xc + w["r"], xc + rr, -0.03, 0.0, w["z0"], w["zs"], "Brass", faces="xXyz")
        hk.block(E, xc - rr - 0.02, xc + rr + 0.02, -0.05, 0.0, w["z0"] - 0.05, w["z0"], "Brass", faces="xXyzZ")
        E.pop()
        E.pop()
    ln = spec["lantern"]
    for (za, zb, h), mat in ((ln["band"], "Brass"), (ln["ledge"], "Trim")):
        hk.block(E, C - h, C + h, C - h, C + h, za, zb, mat, faces="xXyYzZ")
    hulls.append(hk.box_pts(C - ln["ledge"][2], C + ln["ledge"][2], C - ln["ledge"][2], C + ln["ledge"][2], ln["band"][0], ln["ledge"][1]))


def clock_lantern(E, spec, hulls):
    """The open lantern: four thin walls with a round arch through each (stone and brass rings), pilasters and corner
    piers with pinnacles, a gablet over each arch, a ceiling under the spire; the spire, its ribs, balls and spike."""
    C, ln = spec["centre"], spec["lantern"]
    h, t, z0, z1 = ln["half"], ln["t"], ln["ledge"][1], ln["z1"]
    ar, pi, pa, gb = ln["arch"], ln["pier"], ln["pilaster"], ln["gablet"]
    r, zs = ar["r"], ar["zs"]
    for side, (p0, p1) in tower_frames(C, h).items():
        m, L = gk.wall_frame(p0, p1)
        xc = L / 2
        hole = (xc - r, xc + r, z0, zs + r)
        E.push(m)

        def faces():
            hk.flat_face(E, 0.0, L, z0, z1, "Trim", holes=[hole])
            hk.arch_spandrels(E, xc, zs, r, xc - r, xc + r, zs + r, 0.0, "Trim")
        hk.both_faces(E, t / 2, faces)
        hk.reveal(E, hole[:2] + (z0, zs), 0.0, t, "Trim", sides="lr")
        hk.arch_intrados(E, xc, zs, r, 0.0, t, "Trim")
        r1, r2 = r + ar["ring"], r + ar["ring"] + ar["gold"]
        hk.arch_ring(E, xc, zs, r, r1, -0.04, "Trim")
        hk.arch_ring(E, xc, zs, r1, r2, -0.06, "Brass")
        hk.arch_intrados(E, xc, zs, r1, -0.06, -0.04, "Brass")       # the brass ring's inner edge in front of the stone one
        for xa, xb, pr, mat in ((xc - r1, xc - r, 0.04, "Trim"), (xc + r, xc + r1, 0.04, "Trim"), (xc - r2, xc - r1, 0.06, "Brass"), (xc + r1, xc + r2, 0.06, "Brass")):
            hk.block(E, xa, xb, -pr, 0.0, z0, zs, mat, faces="xXyZ")
        for sgn in (-1, 1):                                        # pilasters with pinnacles
            x = xc + sgn * pa["dx"]
            hk.block(E, x - pa["w"] / 2, x + pa["w"] / 2, -pa["proud"], 0.0, z0, pa["top"], "Trim", faces="xXyZ")
            hk.spike_finial(E, x, -pa["proud"] / 2, pa["top"] - 0.01, pa["pinnacle"], "Trim", r=pa["pr"])
        # the gablet over the arch, running back into the spire, with brass rakes
        g0, g1, gp, gf, gk_ = xc - gb["half"], xc + gb["half"], gb["peak"], -gb["front"], gb["back"]
        tri = [(g0, gb["z0"]), (g1, gb["z0"]), (xc, gp)]
        E.fan([(x, gf, z) for x, z in tri], "Trim", (0, -1, 0))
        for (xa, za), (xb, zb), nx in (((g0, gb["z0"]), (xc, gp), -1.0), ((xc, gp), (g1, gb["z0"]), 1.0)):
            hk.rect(E, (xa, gf, za), (xb, gf, zb), (xb, gk_, zb), (xa, gk_, za), "Trim", (nx * (gp - gb["z0"]), 0.0, gb["half"]))
            gk.bar(E, "Brass", (xa, za), (xb, zb), 0.06, gf - 0.001, gf - 0.03)
        hk.rect(E, (g0, gf, gb["z0"]), (g1, gf, gb["z0"]), (g1, 0.0, gb["z0"]), (g0, 0.0, gb["z0"]), "Trim", (0, 0, -1))
        E.pop()
    for sx in (-1, 1):                                             # corner piers with pinnacles
        for sy in (-1, 1):
            px, py = C + sx * h, C + sy * h
            hk.block(E, px - pi["half"], px + pi["half"], py - pi["half"], py + pi["half"], z0, pi["top"], "Trim", faces="xXyYZ")
            hk.spike_finial(E, px, py, pi["top"] - 0.01, pi["pinnacle"], "Trim", r=pi["pr"])
    hk.rect(E, (C - h, C - h, z1 - 0.001), (C + h, C - h, z1 - 0.001), (C + h, C + h, z1 - 0.001), (C - h, C + h, z1 - 0.001), "Trim", (0, 0, -1))
    for k in range(4):                                             # wall hulls round the arches
        q = gk.translate(C, C, 0.0) @ gk.rot_z(90.0 * k)
        for xa, xb, za, zb in ((-h, -r, z0, z1), (r, h, z0, z1), (-r, r, zs + r, z1)):
            pts = np.array([(x, y, z, 1.0) for x in (xa, xb) for y in (-h, -h + t) for z in (za, zb)])
            hulls.append((pts @ q.T)[:, :3].tolist())
    # the spire, brass ribs up the middle of each face, the balls and the spike
    sp = spec["spire"]
    rings = [tuple(rg) for rg in sp["rings"]]
    cs = hk.spire_rings(E, C - h, C + h, C - h, C + h, rings, "Roof", sp["soffit"], pitch=sp["pitch"], step=sp["step"])
    hulls.append([p for c in (cs[0], cs[-1]) for p in c])
    (za, ia, _), (zb, ib, _) = rings[0], rings[-1]
    rw, rh = sp["rib"]
    for k in range(4):
        E.push(gk.translate(C, C, 0.0) @ gk.rot_z(90.0 * k) @ gk.translate(-C, -C, 0.0))
        hk.slope_rib(E, C, rw, (C - h + ia, za + 0.03), (C - h + ib, zb), rh, "Brass")
        E.pop()
    E.lathe([[tuple(p) for p in sp["balls"]]], "Brass", segs=24, center=(C, C, 0.0), smooth=True)
    s0, s1, sr = sp["spike"]
    hk.spike_finial(E, C, C, s0, s1, "Metal", r=sr)


def build_townhouse_clocktower(spec):
    E, I = hk.Builder(hk.MATERIALS, seed=11), hk.Builder(hk.MATERIALS, seed=12)
    hulls = []
    clock_shaft(E, I, spec, hulls)
    clock_stage(E, spec, hulls)
    clock_roof(E, spec, hulls)
    clock_lantern(E, spec, hulls)
    C, i = spec["centre"], spec["shaft"]["half"] - spec["shaft"]["t"]
    F0, CEIL = spec["floor"], spec["ceiling"]
    hk.rect(I, (C - i, C - i, F0), (C + i, C - i, F0), (C + i, C + i, F0), (C - i, C + i, F0), "Timber", (0, 0, 1))
    hk.rect(I, (C - i, C - i, CEIL), (C + i, C - i, CEIL), (C + i, C + i, CEIL), (C - i, C + i, CEIL), "Plaster", (0, 0, -1))
    hulls.append(hk.box_pts(C - i, C + i, C - i, C + i, F0 - 0.3, F0))
    return E, I, hulls


# ---------------------------------------------------------------------------------------------
# townhouse_keep (house #12, MagistratesOfficialTenement): a plain coursed-stone block of three storeys. Battered
# clasping buttresses at the four corners of the ground storey (a plinth, then sloping back to the wall under the first
# string course); quoins on the corners above; two string courses, a deep frieze course and a projecting coping slab
# round a flat paved roof deck sunk inside it. Barred windows on the middle storey and narrow shuttered ones on the top
# storey (sills and head blocks) on every side; on the front an elliptical-arched doorway in a stone surround (jambs,
# imposts, a voussoir ring) closed by two iron-gated leaves under a fixed tympanum, and an iron wall lantern. One empty
# room inside.
# ---------------------------------------------------------------------------------------------
def keep_door(E, I, spec, L, t, hulls):
    """The front doorway (front wall coordinates): spandrels, jamb reveals and soffit, surround, ring, threshold, the
    fixed tympanum with its bars, and the two leaves (DOORS). Returns the hole cut in the wall."""
    dr = spec["door"]
    xc, r, zs, rz = dr.get("xc", L / 2), dr["r"], dr["spring"], dr["rz"]
    x0, x1 = xc - r, xc + r
    sp, jw, F0 = dr["proud"], dr["jamb"], spec["floor"]
    ly, lt = dr["leaf_y"], dr["leaf_t"]
    sm = dr["mat"]
    hk.arch_spandrels(E, xc, zs, r, x0, x1, zs + rz, 0.0, "Stone", rz=rz)
    hk.reveal(E, (x0, x1, 0.0, zs), -sp, t, sm, sides="lr")
    hk.reveal(E, (x0, x1, F0, zs), -sp, t, sm, sides="b")                     # the threshold
    hk.block(E, x0, x1, -sp, 0.0, 0.0, F0, sm, faces="y")
    hk.arch_intrados(E, xc, zs, r, -sp, t, sm, rz=rz)
    iz0, ip = dr["impost"]["z0"], dr["impost"]["proud"]
    for a, b, f in ((x0 - jw, x0, "xy"), (x1, x1 + jw, "Xy")):
        hk.block(E, a, b, -sp, 0.0, 0.0, zs, sm, faces=f)                      # jamb blocks
    ie = dr["impost"]["ext"]
    for a, b in ((x0 - jw - ie, x0), (x1, x1 + jw + ie)):
        hk.block(E, a, b, -ip, -sp, iz0, zs, sm, faces="xXyYzZ")              # imposts, in front of the jambs
    rw = dr["ring"]
    hk.arch_ring(E, xc, zs, r, r + rw[0], -sp, sm, rz0=rz, rz1=rz + rw[1])
    # the fixed tympanum: boards both sides, a head rail over the leaves, iron uprights on its face
    arc = hk.arc_pts(xc, zs, r - 0.005, n=24, rz=rz - 0.005)
    E.fan([(x, ly, z) for x, z in arc], "Door", (0, -1, 0))
    E.fan([(x, ly + lt, z) for x, z in arc], "Door", (0, 1, 0))
    hk.block(E, x0, x1, ly - 0.025, ly + lt, zs - 0.06, zs, "Metal", faces="yYz")
    n = int(round(2 * r / dr["pitch"]))
    for k in range(n):
        x = x0 + 2 * r * (k + 0.5) / n
        top = zs + rz * math.sqrt(max(0.0, 1 - ((x - xc) / r) ** 2)) - 0.03
        if top > zs + 0.08:
            hk.block(E, x - 0.015, x + 0.015, ly - 0.025, ly, zs, top, "Metal", faces="xXyZ")
    # two iron-gated leaves, hinged at the jambs, meeting in the middle
    w, h = r - 0.005, zs - 0.06 - F0 - 0.005
    for left in (True, False):
        def make(B, w=w, h=h, left=left):
            hk.grille_leaf(B, w, h, "Door", "Metal", t=lt, pitch=dr["pitch"], rails=tuple(dr["rails"]), hinge="l" if left else "r",
                           ring=dr["ring_pull"])
        separate_leaf(E, x0 + 0.005 if left else x1 - 0.005, left, w, h, ly, F0, lt, make, seed=31 + len(DOORS))
    Z1 = keep_wall_top(spec)
    hulls += [xf(E, hk.box_pts(-sp, x0, 0.0, t, 0.0, Z1)),
              xf(E, hk.box_pts(x1, L + sp, 0.0, t, 0.0, Z1)),
              xf(E, hk.box_pts(x0, x1, 0.0, t, zs + 0.5 * rz, Z1))]
    return (x0, x1, 0.0, zs + rz)


def keep_wall_top(spec):
    """Top of the walls' faces: the frieze foot (house #12), the battlement's cornice foot (house #18) or the
    crowning cornice's foot (house #19, "top")."""
    if "top" in spec:
        return spec["top"]["z"]
    return spec["frieze"]["z"][0] if "frieze" in spec else spec["battlement"]["cornice"]["z"][0]


def keep_height(spec):
    """Top of the house: the coping (house #12), the merlon caps (house #18) or the railing posts (house #19)."""
    if "top" in spec:
        rl = spec["top"]["railing"]
        return spec["deck"] + rl["post"]["h"] + rl["post"]["finial"]
    if "coping" in spec:
        return spec["coping"]["z"][1]
    m = spec["battlement"]["merlons"]
    return m["top"] + m["cap"][0]


def keep_gate(E, spec, L, t, hulls):
    """House #18's front gate (front wall coordinates, door "kind": "square"): a rectangular doorway w x h in a flat
    surround (jambs and a head `jamb` wide, `proud` out), reveals back through the wall, a threshold, and two
    iron-gated leaves (grille_leaf, DOORS) at leaf_y. Returns the hole cut in the wall."""
    dr = spec["door"]
    xc, w, H = dr.get("xc", L / 2), dr["w"], dr["h"]
    x0, x1 = xc - w / 2, xc + w / 2
    sp, jw, sm = dr["proud"], dr["jamb"], dr["mat"]
    F0, ly, lt = spec["floor"], dr["leaf_y"], dr["leaf_t"]
    hk.block(E, x0 - jw, x0, -sp, 0.0, 0.0, H, sm, faces="xXy")
    hk.block(E, x1, x1 + jw, -sp, 0.0, 0.0, H, sm, faces="xXy")
    hk.block(E, x0 - jw, x1 + jw, -sp, 0.0, H, H + jw, sm, faces="xXyzZ")
    hk.reveal(E, (x0, x1, 0.0, H), 0.0, t, sm, sides="lrt")
    hk.reveal(E, (x0, x1, F0, H), -sp, t, sm, sides="b")                      # the threshold
    hk.block(E, x0, x1, -sp, 0.0, 0.0, F0, sm, faces="y")
    lw, lh = w / 2 - 0.005, H - F0 - 0.005
    for left in (True, False):
        def make(B, left=left):
            hk.grille_leaf(B, lw, lh, "Door", "Metal", t=lt, pitch=dr["pitch"], rails=tuple(dr["rails"]), frame=dr.get("frame", 0.05),
                           hinge="l" if left else "r", ring=dr["ring_pull"])
        separate_leaf(E, x0 + 0.005 if left else x1 - 0.005, left, lw, lh, ly, F0, lt, make, seed=31 + len(DOORS))
    Z1 = keep_wall_top(spec)
    hulls += [xf(E, hk.box_pts(0.0, x0, 0.0, t, 0.0, Z1)), xf(E, hk.box_pts(x1, L, 0.0, t, 0.0, Z1)),
              xf(E, hk.box_pts(x0, x1, 0.0, t, H, Z1))]
    return (x0, x1, 0.0, H)


def keep_framed_window(E, I, ws, x0, x1, z0, z1, t):
    """House #18's window (kind "framed"): a barred window (grate_window) in a flat surround `frame` wide and `proud`
    out, with rivet studs every `rivet` along the middle of the surround."""
    b, p, fm = ws["frame"], ws["proud"], ws.get("mat", "Trim")
    rec = ws["rec"]
    hk.block(E, x0 - b, x0, -p, 0.0, z0 - b, z1 + b, fm, faces="xXyzZ")
    hk.block(E, x1, x1 + b, -p, 0.0, z0 - b, z1 + b, fm, faces="xXyzZ")
    hk.block(E, x0, x1, -p, 0.0, z1, z1 + b, fm, faces="yzZ")
    hk.block(E, x0, x1, -p, 0.0, z0 - b, z0, fm, faces="yzZ")
    hk.grate_window(E, x0, x1, z0, z1, rec, fm, "Glass", "Metal", bars=ws["bars"], rails=tuple(ws["rails"]), ext=0.0,
                    bar=ws.get("bar", 0.032))
    hk.reveal(E, (x0, x1, z0, z1), 0.0, rec, fm, sides="b")
    hk.reveal(I, (x0, x1, z0, z1), rec, t, "Plaster")
    s, rm, h = ws["rivet"], ws.get("rivet_mat", "Brass"), 0.016
    ax, bx, az, bz = x0 - b / 2, x1 + b / 2, z0 - b / 2, z1 + b / 2
    pts = []
    for (pa, pb) in (((ax, az), (bx, az)), ((bx, az), (bx, bz)), ((bx, bz), (ax, bz)), ((ax, bz), (ax, az))):
        n = max(2, int(round(math.dist(pa, pb) / s)))
        pts += [(pa[0] + (pb[0] - pa[0]) * k / n, pa[1] + (pb[1] - pa[1]) * k / n) for k in range(n)]
    for x, z in pts:
        hk.block(E, x - h, x + h, -p - 0.02, -p, z - h, z + h, rm, faces="xXyzZ")


def keep_corbels(E, spec, L):
    """House #18: small corbels under the battlement's cornice along one wall (wall coordinates)."""
    cb = spec["battlement"]["corbels"]
    za, zb = cb["z"]
    n = max(1, int(round((L - 2 * cb["end"]) / cb["pitch"])))
    hw, pr = cb["w"] / 2, cb["proud"]
    for c in np.linspace(cb["end"], L - cb["end"], n + 1):
        hk.block(E, c - hw, c + hw, -pr, 0.0, za + 0.1, zb, "Trim", faces="xXyz")
        hk.block(E, c - hw + 0.03, c + hw - 0.03, -pr * 0.55, 0.0, za, za + 0.1, "Trim", faces="xXyz")


def keep_battlement(E, spec, hulls):
    """House #18's top: a cornice round the house, a parapet over it (`proud` out of the walls, its inner face `in`
    inside them) up to the embrasure sill, merlons with caps on every side (`n` per side, `w` wide per side, the
    corner merlons flush with the corners; the side ones stop inside the front and back parapet), the paved deck."""
    W, D, t = spec["width"], spec["depth"], spec["wall"]
    bt = spec["battlement"]
    cz0, cz1 = bt["cornice"]["z"]
    cp = bt["cornice"]["proud"]
    pa = bt["parapet"]
    pp, pin, sill = pa["proud"], pa["in"], pa["sill"]
    deck = spec["deck"]
    loop = hk.plan_loop(W, D)
    E.sweep([(x, y, cz0) for x, y in loop], [[(0.0, 0.0), (cp, 0.0), (cp, cz1 - cz0), (pp, cz1 - cz0)]], "Trim", closed=True)
    E.sweep([(x, y, cz0) for x, y in loop], [[(pp, cz1 - cz0), (pp, sill - cz0), (-pin, sill - cz0), (-pin, deck - cz0)]], "Stone",
            closed=True)
    mr = bt["merlons"]
    top, (ch, co), n = mr["top"], mr["cap"], mr["n"]
    for side in ("front", "right", "back", "left"):
        m, L = hk.facade_frame(side, W, D)
        mw = mr["w"][side]
        g = (L + 2 * pp - n * mw) / (n - 1)
        clip = side in ("right", "left")
        E.push(m)
        for k in range(n):
            a = -pp + k * (mw + g)
            b = a + mw
            ca, cb = a - co, b + co
            fa, fb = "x", "X"
            if clip and k == 0:
                a, ca, fa = pin, pin + co, ""
            if clip and k == n - 1:
                b, cb, fb = L - pin, L - pin - co, ""
            hk.block(E, a, b, -pp, pin, sill, top, "Stone", faces=fa + fb + "yY")
            hk.block(E, ca, cb, -pp - co, pin + co, top, top + ch, "Trim", faces=fa + fb + "yYzZ")
        E.pop()
    n_, k_ = max(1, int(round((W - 2 * pin) / 1.0))), max(1, int(round((D - 2 * pin) / 1.0)))
    xs, ys = np.linspace(pin, W - pin, n_ + 1), np.linspace(pin, D - pin, k_ + 1)
    for i in range(n_):
        for j in range(k_):
            hk.rect(E, (xs[i], ys[j], deck), (xs[i + 1], ys[j], deck), (xs[i + 1], ys[j + 1], deck), (xs[i], ys[j + 1], deck), "Roof", (0, 0, 1))
    hulls.append(hk.box_pts(t, W - t, t, D - t, deck - 0.3, deck))
    for x0, x1, y0, y1 in ((-cp, W + cp, -cp, pin), (-cp, W + cp, D - pin, D + cp), (-cp, pin, pin, D - pin), (W - pin, W + cp, pin, D - pin)):
        hulls.append(hk.box_pts(x0, x1, y0, y1, cz0, top))


def keep_plinth(E, spec, hulls):
    """House #18: a plinth round the house (`h` high, `proud` out, a sloping top back to the wall at `top`), broken at
    the front door's surround."""
    W, D = spec["width"], spec["depth"]
    pl = spec["plinth"]
    h, top, pp, mat = pl["h"], pl["top"], pl["proud"], pl.get("mat", "Gauged")
    prof = [[(0.0, 0.0), (pp, 0.0), (pp, h), (0.0, top)]]
    dr = spec["door"]
    xc, half = dr.get("xc", W / 2), dr["w"] / 2 + dr["jamb"]
    bx0, bx1 = xc - half, xc + half
    E.sweep([(bx1, 0.0, 0.0), (W, 0.0, 0.0), (W, D, 0.0), (0.0, D, 0.0), (0.0, 0.0, 0.0), (bx0, 0.0, 0.0)], prof, mat,
            ghost=((bx1 - 1.0, 0.0, 0.0), (bx0 + 1.0, 0.0, 0.0)))
    for x, want in ((bx1, (-1, 0, 0)), (bx0, (1, 0, 0))):
        E.fan([(x, 0.0, 0.0), (x, -pp, 0.0), (x, -pp, h), (x, 0.0, top)], mat, want)
    for x0, x1, y0, y1 in ((-pp, bx0, -pp, 0.0), (bx1, W + pp, -pp, 0.0), (-pp, W + pp, D, D + pp), (-pp, 0.0, 0.0, D), (W, W + pp, 0.0, D)):
        hulls.append(hk.box_pts(x0, x1, y0, y1, 0.0, top))


def keep_walls(E, I, spec, hulls):
    """The four walls (wall coordinates per side): faces, core, inner faces, windows, the door and lantern, quoins."""
    W, D, t = spec["width"], spec["depth"], spec["wall"]
    Z1 = keep_wall_top(spec)
    F0, CEIL = spec["floor"], spec["ceiling"]
    wins = spec["windows"]
    for side in ("front", "right", "back", "left"):
        m, L = hk.facade_frame(side, W, D)
        E.push(m)
        I.push(m)
        holes = []
        for key, ws in wins.items():
            for xc in spec["sides"][side][key]:
                holes.append((xc - ws["w"] / 2, xc + ws["w"] / 2, ws["z"][0], ws["z"][1], key))
        cut = [h[:4] for h in holes]
        if side == "front":
            kind = spec["door"].get("kind")
            if kind == "transom":                                   # house #19
                cut.append(keep_transom_door(E, spec, L, t, hulls))
            else:
                cut.append(keep_gate(E, spec, L, t, hulls) if kind == "square" else keep_door(E, I, spec, L, t, hulls))
        else:
            hulls.append(xf(E, hk.box_pts(0.0, L, 0.0, t, 0.0, Z1)))
        hk.flat_face(E, 0.0, L, 0.0, Z1, "Stone", holes=cut, cell=0.6)
        hk.wall_core(E, L, 0.0, Z1, t, holes=cut)
        hk.flat_face(I, 0.0, L, F0, CEIL, "Plaster", holes=cut, y=t, inward=True)
        for x0, x1, z0, z1, key in holes:
            ws = wins[key]
            rec = ws["rec"]
            if ws["kind"] == "framed":                              # house #18
                keep_framed_window(E, I, ws, x0, x1, z0, z1, t)
                continue
            if ws["kind"] == "architrave":                          # house #19
                keep_arch_window(E, I, ws, x0, x1, z0, z1, t)
                continue
            sl, hd = ws["sill"], ws["head"]
            hk.sill(E, x0 - sl["ext"], x1 + sl["ext"], z0, "Trim", h=sl["h"], proud=sl["proud"], back=rec)
            hk.lintel(E, x0 - hd["ext"], x1 + hd["ext"], z1, z1 + hd["h"], "Trim", proud=hd["proud"])
            if ws["kind"] == "bars":
                hk.grate_window(E, x0, x1, z0, z1, rec, "Stone", "Glass", "Metal", bars=ws["bars"], rails=tuple(ws["rails"]), ext=ws["ext"])
                hk.reveal(I, (x0, x1, z0, z1), rec, t, "Plaster")
            else:                                                   # closed plank shutters in the reveal
                hk.reveal(E, (x0, x1, z0, z1), 0.0, rec, "Stone", sides="lrt")
                E.push(gk.translate(x0, rec, z0))
                hk.plank_leaf(E, x1 - x0, z1 - z0, "Timber", "Metal", t=ws["t"], planks=ws["planks"], straps=tuple(ws["straps"]),
                              strap_h=0.04, ring=0.0)
                E.pop()
                hk.reveal(I, (x0, x1, z0, z1), rec + ws["t"], t, "Plaster")
        # quoins up this face's left corner (the next face's right corner gets the other half)
        q = spec.get("quoins")                                     # house #18 has none
        for k, (za, zb) in enumerate(q["zones"] if q else []):
            hk.quoin_corner(E, za, zb, q["course"], q["long"], q["short"], q["proud"], "Stone", start_long=(k % 2 == 0))
        if "battlement" in spec:
            keep_corbels(E, spec, L)
        for dp in spec.get("downpipes", []):
            if dp["side"] == side:
                hk.downpipe(E, dp["u"], 0.0, dp["z1"], dp["off"], dp["r"], "Metal", collars=dp.get("collars", ()),
                            low=dp.get("low"), shoe=dp.get("shoe", 0.22))
        if side == "front" and spec.get("lantern"):
            ln = spec["lantern"]
            hk.wall_lantern(E, ln["x"], 0.0, ln["z"], ln["out"], "Metal", "Lamp")
        E.pop()
        I.pop()


def keep_top(E, spec, hulls):
    """Buttresses, string courses, the frieze course, the coping round the roof deck, the deck."""
    W, D, t = spec["width"], spec["depth"], spec["wall"]
    bt = spec.get("buttress")                                      # house #18: none, a plinth instead
    if bt:
        prof = [tuple(p) for p in bt["profile"]]
        for cx, cy, sx, sy in ((0.0, 0.0, -1, -1), (W, 0.0, 1, -1), (W, D, 1, 1), (0.0, D, -1, 1)):
            hulls.append(hk.corner_block(E, cx, cy, sx, sy, prof, bt["a"], bt["mat"]))
    if spec.get("plinth"):
        keep_plinth(E, spec, hulls)
    for b in spec.get("bands", []):
        hk.band_loop(E, W, D, b["z"][0], b["z"][1], b["proud"], "Trim")
    if "battlement" in spec:
        keep_battlement(E, spec, hulls)
        return
    if "top" in spec:                                              # house #19
        keep_cornice_top(E, spec, hulls)
        return
    loop = [(x, y, 0.0) for x, y in hk.plan_loop(W, D)]
    fz0, fz1 = spec["frieze"]["z"]
    fp = spec["frieze"]["proud"]
    E.sweep([(x, y, fz0) for x, y, _ in loop], [[(0.0, 0.0), (fp, 0.0), (fp, fz1 - fz0), (0.0, fz1 - fz0)]], "Trim", closed=True)
    cp = spec["coping"]
    cz0, cz1, cpr, cin = cp["z"][0], cp["z"][1], cp["proud"], cp["in"]
    deck = spec["deck"]
    E.sweep([(x, y, cz0) for x, y, _ in loop], [[(0.0, 0.0), (cpr, 0.0), (cpr, cz1 - cz0), (-cin, cz1 - cz0), (-cin, deck - cz0)]],
            "Trim", closed=True)
    # the paved deck, in cells so the dirt bake varies over it
    n, k = max(1, int(round((W - 2 * cin) / 1.0))), max(1, int(round((D - 2 * cin) / 1.0)))
    xs, ys = np.linspace(cin, W - cin, n + 1), np.linspace(cin, D - cin, k + 1)
    for i in range(n):
        for j in range(k):
            hk.rect(E, (xs[i], ys[j], deck), (xs[i + 1], ys[j], deck), (xs[i + 1], ys[j + 1], deck), (xs[i], ys[j + 1], deck), "Roof", (0, 0, 1))
    hulls.append(hk.box_pts(t, W - t, t, D - t, deck - 0.3, deck))
    for x0, x1, y0, y1 in ((-cpr, W + cpr, -cpr, t), (-cpr, W + cpr, D - t, D + cpr), (-cpr, t, t, D - t), (W - t, W + cpr, t, D - t)):
        hulls.append(hk.box_pts(x0, x1, y0, y1, fz0, cz1))


def keep_arch_window(E, I, ws, x0, x1, z0, z1, t):
    """House #19's window (kind "architrave"): a casement (sash_window, no meeting rail) at `rec`, reveals, an
    architrave round it (frame_run, `arch` = [width, proud]), a sill under it, and with `cap` a frieze block over the
    architrave and a moulded cornice cap (cap: z = [foot, top] above z1, out, ext past the architrave)."""
    rec, fm = ws["rec"], ws.get("mat", "Trim")
    aw, ap = ws["arch"]
    prof = [(aw, 0.0), (aw, ap), (aw - 0.04, ap), (aw - 0.05, ap * 0.75), (0.05, ap * 0.75), (0.04, ap), (0.0, ap), (0.0, 0.0)]
    hk.reveal(E, (x0, x1, z0, z1), 0.0, rec, fm, sides="lrt")
    hk.sash_window(E, x0, x1, z0, z1, "Metal", "Glass", ws["panes"][0], ws["panes"][1], y=rec, depth=0.06, fw=0.065, meeting=False)
    hk.reveal(I, (x0, x1, z0, z1), rec + 0.06, t, "Plaster")
    hk.frame_run(E, x0, x1, z0, z1, prof, fm)
    sl = ws["sill"]
    hk.sill(E, x0 - aw - sl["ext"], x1 + aw + sl["ext"], z0, fm, h=sl["h"], proud=sl["proud"], back=rec)
    cp = ws.get("cap")
    if cp:
        a, b = z1 + aw, z1 + cp["z"][0]
        if b > a:
            hk.block(E, x0 - aw, x1 + aw, -ap * 0.75, 0.0, a, b, fm, faces="xXyZ")
        h, o = cp["z"][1] - cp["z"][0], cp["out"]
        prof = [(0.0, 0.0), (o * 0.35, 0.0), (o * 0.35, h * 0.25), (o * 0.5, h * 0.4), (o * 0.75, h * 0.6), (o, h * 0.75), (o, h), (0.0, h)]
        hk.moulding_run(E, x0 - aw - cp["ext"], x1 + aw + cp["ext"], b, prof, fm)


def keep_transom_door(E, spec, L, t, hulls):
    """House #19's front door (front wall coordinates, door "kind": "transom"): a rectangular doorway w x h in a flat
    surround (jambs `jamb` wide from the top step, a head block up to `head`, a moulded cap), reveals back through the
    wall, two steps in front, a threshold, a glazed transom with a diamond lattice over a transom bar, and two panelled
    leaves (panel_leaf, DOORS) at leaf_y, the left one with a ring knocker. Returns the hole cut in the wall."""
    dr = spec["door"]
    xc, w, H = dr.get("xc", L / 2), dr["w"], dr["h"]
    x0, x1 = xc - w / 2, xc + w / 2
    sp, jw, sm = dr["proud"], dr["jamb"], dr["mat"]
    F0, ly, lt, lz = spec["floor"], dr["leaf_y"], dr["leaf_t"], dr["leaf_top"]
    for s in dr["steps"]:
        hk.block(E, xc - s["half"], xc + s["half"], -s["out"], 0.0, s["z"][0], s["z"][1], s.get("mat", "Gauged"), faces="xXyZ")
    hd = dr["head"]
    hk.block(E, x0 - jw, x0, -sp, 0.0, F0, H, sm, faces="xXy")
    hk.block(E, x1, x1 + jw, -sp, 0.0, F0, H, sm, faces="xXy")
    hk.block(E, x0 - jw, x1 + jw, -sp, 0.0, H, hd, sm, faces="xXyZ")
    cp = dr["cap"]
    h, o = cp["h"], cp["out"]
    prof = [(0.0, 0.0), (sp + o * 0.3, 0.0), (sp + o * 0.5, h * 0.35), (sp + o, h * 0.7), (sp + o, h), (0.0, h)]
    hk.moulding_run(E, x0 - jw - cp["ext"], x1 + jw + cp["ext"], hd, prof, sm)
    hk.reveal(E, (x0, x1, 0.0, H), 0.0, t, sm, sides="lrt")
    hk.reveal(E, (x0, x1, F0, H), -sp, t, sm, sides="b")                      # the threshold
    hk.block(E, x0, x1, -sp, 0.0, 0.0, F0, sm, faces="y")
    hk.block(E, x0 - jw, x1 + jw, -sp, 0.0, 0.0, F0, sm, faces="xXy")         # the surround's foot on the top step
    # the transom: a bar over the leaves, two-sided glass, a diamond lattice in front of it
    hk.block(E, x0, x1, ly - 0.02, ly + lt, lz, lz + 0.07, "Door", faces="yYz")
    g0 = lz + 0.07
    hk.rect(E, (x0, ly + 0.03, g0), (x1, ly + 0.03, g0), (x1, ly + 0.03, H), (x0, ly + 0.03, H), "Glass", (0, -1, 0))
    hk.rect(E, (x0, ly + 0.032, g0), (x1, ly + 0.032, g0), (x1, ly + 0.032, H), (x0, ly + 0.032, H), "Glass", (0, 1, 0))
    hk.lattice_bars(E, x0, x1, g0, H, dr["lattice"], 0.022, ly + 0.025, ly, "Metal")
    lw, lh = w / 2 - 0.005, lz - F0 - 0.005
    for left in (True, False):
        def make(B, left=left):
            hk.panel_leaf(B, lw, lh, "Door", t=lt, cols=1, rows=len(dr["weights"]), frame=dr.get("frame", 0.11), weights=dr["weights"])
            if left and dr.get("knocker"):
                kz, kr = dr["knocker"]
                cx = lw - 0.12
                a = np.radians(np.linspace(0.0, 360.0, 17)[:-1])
                B.tube([(cx + kr * math.cos(q), -0.03, kz + kr * math.sin(q)) for q in a], 0.012, "Metal", sides=6, closed=True)
                hk.block(B, cx - 0.03, cx + 0.03, -0.02, 0.0, kz + kr - 0.02, kz + kr + 0.05, "Metal", faces="xXyzZ")
        separate_leaf(E, x0 + 0.005 if left else x1 - 0.005, left, lw, lh, ly, F0, lt, make, seed=31 + len(DOORS))
    Z1 = keep_wall_top(spec)
    hulls += [xf(E, hk.box_pts(0.0, x0, 0.0, t, 0.0, Z1)), xf(E, hk.box_pts(x1, L, 0.0, t, 0.0, Z1)),
              xf(E, hk.box_pts(x0, x1, 0.0, t, H, Z1))]
    for s in dr["steps"]:
        hulls.append(xf(E, hk.box_pts(xc - s["half"], xc + s["half"], -s["out"], 0.0, s["z"][0], s["z"][1])))
    return (x0, x1, 0.0, H)


def keep_cornice_top(E, spec, hulls):
    """House #19's top: a moulded cornice swept round the house from the walls' top (`z`, `profile` [(out, up), ...]
    from the wall at the foot round to the wall at the top), the flat deck over the whole house at `deck`, and an iron
    railing round the cornice (`out` past the wall faces) with square posts (`n` bays per side) under acorn finials."""
    W, D, t = spec["width"], spec["depth"], spec["wall"]
    tp = spec["top"]
    z0, deck = tp["z"], spec["deck"]
    E.sweep([(x, y, z0) for x, y in hk.plan_loop(W, D)], [[tuple(p) for p in tp["profile"]]], tp.get("mat", "Trim"), closed=True)
    n_, k_ = max(1, int(round(W / 1.0))), max(1, int(round(D / 1.0)))
    xs, ys = np.linspace(0.0, W, n_ + 1), np.linspace(0.0, D, k_ + 1)
    for i in range(n_):
        for j in range(k_):
            hk.rect(E, (xs[i], ys[j], deck), (xs[i + 1], ys[j], deck), (xs[i + 1], ys[j + 1], deck), (xs[i], ys[j + 1], deck), "Roof", (0, 0, 1))
    hulls.append(hk.box_pts(t, W - t, t, D - t, deck - 0.3, deck))
    co = max(p[0] for p in tp["profile"])
    for x0, x1, y0, y1 in ((-co, W + co, -co, t), (-co, W + co, D - t, D + co), (-co, t, t, D - t), (W - t, W + co, t, D - t)):
        hulls.append(hk.box_pts(x0, x1, y0, y1, z0, deck))
    rl = tp["railing"]
    ro, mat, po = rl["out"], rl.get("mat", "Metal"), rl["post"]
    loop = [(-ro, -ro), (W + ro, -ro), (W + ro, D + ro), (-ro, D + ro)]
    hw = po["w"] / 2
    for k in range(4):
        m, L = gk.wall_frame(loop[k], loop[(k + 1) % 4])
        n = rl["n"][k % 2]
        E.push(m)
        for j in range(n):
            a, b = L * j / n + hw, L * (j + 1) / n - hw
            hk.iron_railing(E, a, b, 0.0, deck, rl["h"], mat, pitch=rl["pitch"], spear=rl.get("spear", 0.08))
        for j in range(n):                                          # the posts (each corner once, from its side's start)
            x = L * j / n
            hk.block(E, x - hw, x + hw, -hw, hw, deck, deck + po["h"], mat, faces="xXyYZ")
            hk.block(E, x - hw - 0.025, x + hw + 0.025, -hw - 0.025, hw + 0.025, deck + po["h"] - 0.06, deck + po["h"], mat)
            f = po["finial"]
            E.lathe([[(0.03, 0.0), (0.03, 0.05 * f / 0.3), (0.055, 0.12 * f / 0.3), (0.06, 0.18 * f / 0.3), (0.035, 0.25 * f / 0.3),
                      (0.001, f)]], mat, segs=12, center=(x, 0.0, deck + po["h"]))
        hulls.append(xf(E, hk.box_pts(0.0, L, -0.04, 0.04, deck, deck + rl["h"])))
        E.pop()


def keep_oriel(E, spec, hulls):
    """House #19's iron-and-glass oriel (house coordinates): a bay on the `plan` polyline from the wall out and back
    to it (outside on the right of the direction of travel), each face from `z` [foot, top]: a base moulding, a panel
    zone with framed diamond-lattice panels, a rail, round-headed casements (`lights` per face, `panes` [cols, rows]),
    a frieze between rails, a cornice, colonettes at the face joints, an iron backing inside the faces; a hipped metal
    roof from the cornice's eaves up to a flat top on the wall; console brackets under it."""
    o = spec["oriel"]
    P = [tuple(p) for p in o["plan"]]
    mat = o.get("mat", "Bronze")
    zb, zt = o["z"]
    p0, p1 = o["panels"]
    g0, g1 = o["glass"]
    f0, f1 = o["frieze"]
    c0, c1, co = o["cornice"]
    bo = o["base_out"]
    for k in range(len(P) - 1):
        m, L = gk.wall_frame(P[k], P[k + 1])
        E.push(m)
        n = o["lights"][k]
        holes = []
        if n:
            ew, mw = o["end"], o["mullion"]
            lw = (L - 2 * ew - (n - 1) * mw) / n
            holes = [(ew + j * (lw + mw), ew + j * (lw + mw) + lw, g0, g1) for j in range(n)]
        hk.flat_face(E, 0.0, L, zb, zt, mat, holes=holes)
        hk.flat_face(E, 0.0, L, zb, c1, mat, y=0.10, inward=True)    # the dark backing behind the glass
        if o.get("square"):                      # house #28: square-headed lights, panes per face [cols, rows]
            for a, b, _, _ in holes:
                hk.reveal(E, (a, b, g0, g1), 0.0, 0.03, mat)
                pc, pr = o["panes_face"][k]
                hk.sash_window(E, a, b, g0, g1, "Metal", "Glass", pc, pr, y=0.03, depth=0.05, fw=0.05, bar=0.022, meeting=False)
            holes = []
        for a, b, _, _ in holes:
            r = (b - a) / 2
            zs = g1 - r
            hk.arch_spandrels(E, a + r, zs, r, a, b, g1, 0.0, mat)
            hk.reveal(E, (a, b, g0, zs), 0.0, 0.03, mat, sides="lrb")
            hk.arch_intrados(E, a + r, zs, r, 0.0, 0.03, mat)
            hk.arched_sash(E, a + r, g0, zs, r, 0.03, "Metal", "Glass", o["panes"][0] if n > 1 else 1, o["panes"][1], depth=0.05,
                           fw=0.05, bar=0.022)
        ext = co if k not in (0, len(P) - 2) else 0.0
        e0 = ext if k > 0 else 0.0
        e1 = ext if k < len(P) - 2 else 0.0
        hk.block(E, -e0 * 0.5, L + e1 * 0.5, -bo, 0.0, zb - 0.08, zb + 0.06, mat, faces="xXyzZ")      # base moulding
        hk.block(E, -e0, L + e1, -co, 0.0, c0, c1, mat, faces="xXyzZ")                                    # cornice
        for za, zc in ((p1, g0), (f0, f0 + 0.05), (f1 - 0.05, f1)):
            hk.block(E, 0.0, L, -0.03, 0.0, za, zc, mat, faces="xXyzZ")                                    # rails
        if o["panel_faces"][k]:
            a, b = 0.1, L - 0.1
            for x_a, x_b, z_a, z_b in ((a, b, p0 + 0.08, p0 + 0.13), (a, b, p1 - 0.13, p1 - 0.08), (a, a + 0.05, p0 + 0.08, p1 - 0.08),
                                       (b - 0.05, b, p0 + 0.08, p1 - 0.08)):
                hk.block(E, x_a, x_b, -0.035, 0.0, z_a, z_b, mat, faces="xXyzZ")
            if o["lattice"]:                     # house #28: 0 = plain framed plates, no lattice
                hk.lattice_bars(E, a + 0.05, b - 0.05, p0 + 0.13, p1 - 0.13, o["lattice"], 0.02, 0.0, -0.02, mat)
        for x in ((0.0,) if k > 0 else ()) + ((L,) if k < len(P) - 2 else ()):
            hk.block(E, x - 0.05, x + 0.05, -0.05, 0.02, zb + 0.06, c0, mat, faces="xXyzZ")              # colonettes
        E.pop()
    # floor plate under the bay and the soffit under the cornice's eave
    E.fan([(x, y, zb - 0.08) for x, y in P], mat, (0, 0, -1))
    tp = o.get("taper")                          # house #28: a tapered iron underside {z, k [along, out]} down to a
    if tp:                                       # smaller copy of the plan instead of brackets
        xm = (P[0][0] + P[-1][0]) / 2
        Q = [(xm + (x - xm) * tp["k"][0], y * tp["k"][1]) for x, y in P]
        for k in range(len(P) - 1):
            (xa, ya), (xb, yb) = P[k], P[k + 1]
            hk.rect(E, (xa, ya, zb - 0.08), (xb, yb, zb - 0.08), (Q[k + 1][0], Q[k + 1][1], tp["z"]), (Q[k][0], Q[k][1], tp["z"]), mat,
                    (yb - ya, -(xb - xa), -0.4))
        E.fan([(x, y, tp["z"]) for x, y in Q], mat, (0, 0, -1))
        hulls.append([(x, y, zb - 0.08) for x, y in P] + [(x, y, tp["z"]) for x, y in Q])
    eave = [tuple(p) for p in obs_offset(P, co, closed=False)]
    eave[0] = (eave[0][0], 0.0)
    eave[-1] = (eave[-1][0], 0.0)
    E.fan([(x, y, c0) for x, y in eave], mat, (0, 0, -1))
    # the hipped roof: facets from the eave (at the cornice top) up to a flat top against the wall
    rf = o["roof"]
    xc = (P[0][0] + P[-1][0]) / 2
    hx, ty, top, rm = rf["half"], rf["y"], rf["top"], rf.get("mat", "Roof")
    T = [(xc - hx, 0.0, top), (xc - hx, ty, top), (xc + hx, ty, top), (xc + hx, 0.0, top)]
    Ez = [(x, y, c1) for x, y in eave]
    hk.seam_facet(E, rm, Ez[1], Ez[0], T[0], T[1], pitch=rf["pitch"])
    E.fan([Ez[1], Ez[2], T[1]], rm, (-0.5, -0.5, 1.0))
    hk.seam_facet(E, rm, Ez[2], Ez[3], T[2], T[1], pitch=rf["pitch"])
    E.fan([Ez[3], Ez[4], T[2]], rm, (0.5, -0.5, 1.0))
    hk.seam_facet(E, rm, Ez[4], Ez[5], T[3], T[2], pitch=rf["pitch"])
    E.fan(T, rm, (0, 0, 1))
    hk.block(E, xc - hx - 0.02, xc + hx + 0.02, ty - 0.04, 0.0, top - 0.03, top + 0.04, rm, faces="xXyZ")    # ridge flashing
    br = o["brackets"]
    for x in br["x"]:
        hk.console(E, x, 0.0, zb - 0.08, mat, out=br["out"], height=br["h"], width=br["w"])
    hulls.append([(x, y, z) for x, y in eave for z in (zb - 0.08, c1)] + [(x, y, top) for x, y, _ in T])


def build_townhouse_keep(spec):
    E, I = hk.Builder(hk.MATERIALS, seed=11), hk.Builder(hk.MATERIALS, seed=12)
    hulls = []
    keep_walls(E, I, spec, hulls)
    keep_top(E, spec, hulls)
    if spec.get("oriel"):                                          # house #19
        keep_oriel(E, spec, hulls)
    W, D, t = spec["width"], spec["depth"], spec["wall"]
    F0, CEIL = spec["floor"], spec["ceiling"]
    hk.rect(I, (t, t, F0), (W - t, t, F0), (W - t, D - t, F0), (t, D - t, F0), "Timber", (0, 0, 1))
    hk.rect(I, (t, t, CEIL), (W - t, t, CEIL), (W - t, D - t, CEIL), (t, D - t, CEIL), "Plaster", (0, 0, -1))
    hulls.append(hk.box_pts(t, W - t, t, D - t, F0 - 0.3, F0))
    return E, I, hulls


# ---------------------------------------------------------------------------------------------
# townhouse_kiln (house #14, PottersKilnHouse): a potter's workshop round a brick bottle kiln. A coursed-rubble ground
# floor (loft_ground: four rubble faces, a plank door on one side) under one timber storey round the frame "box"
# (jetty_wall per side: plank infill, posts, plates, braces, casements with head and sill blocks, a brick bay as a
# "panel"), timber-framed gables on the sides (another infill) under a slate gable roof whose ridge runs along x
# (mansard_roof in the box's frame, a ridge cap); a brick bottle kiln turned from the spec's profile runs (stone bands,
# a sooty flue) rising through the front slope, with a round-headed window in a brick surround; a rubble porch in front
# of the kiln with an elliptical-arched niche (pot shelves, a log stack) under a slate pent roof; an open lean-to shed
# on the right (rubble side and back walls, a plank door, a corner post and beam, boarded gable ends, a slate pent
# roof, a work bench); barrels and pots in the lane. One empty shell inside.
# ---------------------------------------------------------------------------------------------
AXIS_Y = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1.0]])   # local z -> +y: a lathe turned about y
POT = [(0.001, 0.0), (0.55, 0.0), (0.85, 0.15), (1.0, 0.45), (0.85, 0.75), (0.55, 0.88), (0.62, 1.0), (0.001, 0.97)]
BARREL = [(0.001, 0.0), (0.84, 0.0), (0.93, 0.2), (1.0, 0.5), (0.93, 0.8), (0.84, 1.0), (0.001, 0.98)]
HOOPS = [(0.08, 0.12), (0.28, 0.32), (0.68, 0.72), (0.88, 0.92)]


def pent_z(p, k, s):
    """Top of a pent roof's slates at the coordinate s along its slope (k = 0: x, 1: y); p = [a, b, c, d] as pent_roof."""
    a, d = p[0], p[3]
    return a[2] + (s - a[k]) / (d[k] - a[k]) * (d[2] - a[2])


def pent_roof(E, p, rf, seed, hulls):
    """A mono-pitch slate roof (house coordinates) from p = [a, b, c, d]: courses on the facet from the level eave a-b
    up to the top edge d-c (d over a; it runs into a wall), the underside rf["thick"] lower, the eave edge and both
    verge edges. Adds its hull."""
    th, step, mat = rf["thick"], rf["step"], rf["mat"]
    A, B_, C, D_ = (np.array(q, dtype=np.float64) for q in p)
    gk.tile_facet(E, mat, tuple(A), tuple(B_), tuple(C), tuple(D_), pitch=rf["pitch"], step=step, seed=seed)
    dz, up = np.array([0.0, 0.0, th]), np.array([0.0, 0.0, step + 0.005])
    n = np.cross(B_ - A, (D_ + C) / 2 - A)
    hk.rect(E, tuple(A - dz), tuple(B_ - dz), tuple(C - dz), tuple(D_ - dz), mat, tuple(-n))
    out = A - D_
    out[2] = 0.0
    hk.rect(E, tuple(A - dz), tuple(B_ - dz), tuple(B_ + up), tuple(A + up), mat, tuple(out))
    side = A - B_
    hk.rect(E, tuple(A - dz), tuple(D_ - dz), tuple(D_ + up), tuple(A + up), mat, tuple(side))
    hk.rect(E, tuple(B_ - dz), tuple(C - dz), tuple(C + up), tuple(B_ + up), mat, tuple(-side))
    hulls.append([tuple(q) for q in (A, B_, C, D_, A - dz, B_ - dz, C - dz, D_ - dz)])


def kiln_bottle(E, spec, hulls):
    """The bottle kiln: lathe runs [mat, smooth, [[r, z], ...]] about the axis, stacked 16-sided hulls, and a
    round-headed window in a brick surround block standing out of the front (glass, a bar, a stone sill)."""
    k = spec["kiln"]
    cx, cy = k["axis"]
    for mat, smooth, prof in k["runs"]:
        E.lathe([[tuple(p) for p in prof]], mat, segs=k["segs"], center=(cx, cy, 0.0), smooth=smooth)

    def ring(r, z):
        rc = r / math.cos(math.pi / 16)
        return [(cx + rc * math.cos(q), cy + rc * math.sin(q), z) for q in np.linspace(0.0, 2 * math.pi, 16, endpoint=False)]
    for z0, r0, z1, r1 in k["hulls"]:
        hulls.append(ring(r0, z0) + ring(r1, z1))
    wn = k["window"]
    xc, r, zw0, zs, rec, mat = wn["xc"], wn["r"], wn["z0"], wn["spring"], wn["rec"], wn["mat"]
    bx0, bx1, by0, by1, bz0, bz1 = wn["box"]
    hk.block(E, bx0, bx1, by0, by1, bz0, bz1, mat, faces="xXzZ")
    E.push(gk.translate(0.0, by0, 0.0))
    hole = (xc - r, xc + r, zw0, zs)
    hk.flat_face(E, bx0, bx1, bz0, bz1, mat, holes=[hole, (xc - r, xc + r, zs, zs + r)])
    hk.arch_spandrels(E, xc, zs, r, xc - r, xc + r, zs + r, 0.0, mat)
    hk.arch_intrados(E, xc, zs, r, 0.0, rec, mat)
    hk.reveal(E, hole, 0.0, rec, mat, sides="lr")
    arched_glass(E, xc, zw0, zs, r, rec)
    fr = wn["frame"]
    hk.block(E, xc - 0.015, xc + 0.015, rec - 0.03, rec - 0.002, zw0, zs + r - 0.005, fr, faces="xXy")
    for zb in wn["bars"]:
        hw = r if zb <= zs else math.sqrt(max(r * r - (zb - zs) ** 2, 0.0))
        hk.block(E, xc - hw, xc + hw, rec - 0.03, rec - 0.002, zb - 0.015, zb + 0.015, fr, faces="yzZ")
    s0, s1, sp, se, smat = wn["sill"]
    hk.block(E, xc - r - se, xc + r + se, -sp, rec, s0, s1, smat, faces="xXyzZ")
    E.pop()


def kiln_porch(E, spec, hulls):
    """The rubble porch in front of the kiln (house x po["x"], front face on y = po["y"], back on the wall y = 0) with an
    elliptical-arched niche (ring, soffit, jambs, back plate, floor) under its pent roof."""
    po = spec["porch"]
    g = spec["ground"]
    stone, rb = g["stone"], g["rubble"]
    x0, x1, yf = po["x"][0], po["x"][1], po["y"]
    pent = [tuple(p) for p in po["pent"]]
    pth = po["thick"]

    def under(y):
        return pent_z(pent, 1, y) - pth

    def rubble(a, b, z0, z1, holes, seed):
        hk.rubble_face(E, a, b, z0, z1, stone, holes=holes, course=rb["course"], length=tuple(rb["length"]), chamfer=rb["chamfer"],
                       jitter=rb["jitter"], seed=seed)
    nc = po["niche"]
    xc, r, rz, zs = nc["xc"], nc["r"], nc["rz"], nc["spring"]
    ro, rzo, rp = nc["ring"]
    nm = nc["mat"]
    back = nc["back"] - yf
    zf = under(yf)
    E.push(gk.translate(0.0, yf, 0.0))
    rubble(x0, x1, 0.0, zf, [(xc - ro, xc + ro, zs, zs + rzo), (xc - r, xc + r, 0.0, zs)], 211)
    hk.arch_spandrels(E, xc, zs, ro, xc - ro, xc + ro, zs + rzo, 0.0, stone, rz=rzo)
    hk.arch_ring(E, xc, zs, r, ro, -rp, nc["ring_mat"], rz0=rz, rz1=rzo)
    for a, b in ((xc - ro, xc - r), (xc + r, xc + ro)):          # the ring's feet
        hk.rect(E, (a, -rp, zs), (b, -rp, zs), (b, 0.0, zs), (a, 0.0, zs), nc["ring_mat"], (0, 0, -1))
    hk.arch_intrados(E, xc, zs, r, -rp, back, nm, rz=rz)
    hk.reveal(E, (xc - r, xc + r, 0.0, zs), 0.0, back, nm, sides="lr")
    hk.flat_face(E, xc - r, xc + r, 0.0, zs, nm, y=back)
    E.fan([(x, back, z) for x, z in hk.arc_pts(xc, zs, r, n=24, rz=rz)], nm, (0, -1, 0))
    hk.rect(E, (xc - r, 0.0, 0.01), (xc + r, 0.0, 0.01), (xc + r, back, 0.01), (xc - r, back, 0.01), nm, (0, 0, 1))
    E.pop()
    # the sides: rubble up to the front's top, a plain strip above it under the sloping roof
    for left in (True, False):
        xs = x0 if left else x1
        m, L = gk.wall_frame((xs, 0.0), (xs, yf)) if left else gk.wall_frame((xs, yf), (xs, 0.0))
        outline = sorted([(0.0, under(0.0 if left else yf)), (L, under(yf if left else 0.0))])
        zr = min(z for _, z in outline)
        E.push(m)
        rubble(0.0, L, 0.0, zr, [], 223 if left else 227)
        hk.outline_face(E, outline, zr, stone)
        E.pop()
    hulls += [hk.box_pts(x0, xc - r, yf, 0.0, 0.0, zf), hk.box_pts(xc + r, x1, yf, 0.0, 0.0, zf),
              hk.box_pts(xc - r, xc + r, yf, 0.0, zs + rz, zf)]
    pent_roof(E, pent, dict(spec["roof"], thick=pth), 81, hulls)


def kiln_shed(E, spec, hulls):
    """The open lean-to shed against the main block's right wall (house coordinates): a rubble side wall with a plank
    door (separate leaf) in a timber frame, a rubble back wall under a beam and boards, the corner post, the front beam
    and boards, and the slate pent roof sloping down to x."""
    sd = spec["shed"]
    g = spec["ground"]
    stone, rb = g["stone"], g["rubble"]
    xw, xo = sd["x"]
    yf, yb, t = sd["front"], sd["back"], sd["t"]
    pent = [tuple(p) for p in sd["pent"]]
    pth = sd["thick"]
    xbox, zbox, boards = sd["box_x"], sd["box_z"], sd["boards"]

    def under(x):
        return pent_z(pent, 0, x) - pth

    def rubble(a, b, z0, z1, holes, seed):
        hk.rubble_face(E, a, b, z0, z1, stone, holes=holes, course=rb["course"], length=tuple(rb["length"]), chamfer=rb["chamfer"],
                       jitter=rb["jitter"], seed=seed)
    # the side wall, seen from +x (u = y - yf); the corner post covers u 0..pu
    m, L = gk.wall_frame((xo, yf), (xo, yb))
    dr = sd["door"]
    u0, u1, zh = dr["u"][0], dr["u"][1], dr["z1"]
    fw, fh, fp = dr["frame"]
    pu = sd["post"]["u"]
    ly, lt = dr["leaf_y"], dr["leaf_t"]
    zo, zi = under(xo), under(xo - t)
    door = (u0, u1, 0.0, zh)
    E.push(m)
    rubble(pu, L, 0.0, zo, [(u0, u1 + fw, 0.0, zh + fh)], 301)
    hk.block(E, u1, u1 + fw, -fp, ly + lt, 0.0, zh, dr["frame_mat"], faces="xy")
    hk.block(E, u0, u1 + fw, -fp, ly + lt, zh, zh + fh, dr["frame_mat"], faces="yz")
    hk.reveal(E, door, ly + lt, t, stone, sides="lrt")
    hk.wall_core(E, L, 0.0, zo, t, holes=[door])
    hk.flat_face(E, pu, L - t, 0.0, zi, stone, holes=[door], y=t, inward=True)
    w, h = u1 - u0 - 0.01, zh - 0.005
    left = dr.get("hinge", "left") == "left"

    def make(B, w=w, h=h, left=left):
        hk.plank_leaf(B, w, h, dr["mat"], dr["iron"], t=lt, planks=dr["planks"], straps=tuple(dr["straps"]),
                      hinge="l" if left else "r", ring=dr.get("ring", 0.0))
    separate_leaf(E, (u0 + 0.005) if left else (u1 - 0.005), left, w, h, ly, 0.0, lt, make, seed=31 + len(DOORS))
    hulls += [xf(E, hk.box_pts(pu, u0, 0.0, t, 0.0, zo)), xf(E, hk.box_pts(u1, L, 0.0, t, 0.0, zo)),
              xf(E, hk.box_pts(u0, u1, 0.0, t, zh, zo))]
    E.pop()
    # the back wall, seen from +y (u = xo - x): rubble, a beam, boards up to the roof (and up to the box's underside
    # where the main block's timber box stands over it)
    m, L = gk.wall_frame((xo, yb), (xw, yb))
    bz = sd["back_stone"]
    b0, b1, bp = sd["back_beam"]
    ub = xo - xbox
    outline = [(0.0, under(xo)), (ub, under(xbox))]
    E.push(m)
    rubble(0.0, L, 0.0, bz, [], 307)
    hk.block(E, 0.0, L, -bp, 0.0, b0, b1, "Timber", faces="xXyzZ")
    hk.outline_face(E, outline, b1, boards)
    hk.flat_face(E, ub, L, b1, zbox, boards)
    hk.wall_core(E, L, 0.0, bz, t)
    hk.flat_face(E, t, L, 0.0, bz, stone, y=t, inward=True)
    hk.rect(E, (t, 0.03, bz), (L, 0.03, bz), (L, t, bz), (t, t, bz), stone, (0, 0, 1))
    hk.outline_face(E, outline, bz, boards, y=0.03, inward=True)
    hk.flat_face(E, ub, L, bz, zbox, boards, y=0.03, inward=True)
    hulls.append(xf(E, [(u, y, z) for u, z in outline for y in (0.0, t)] + [(u, y, 0.0) for u in (0.0, ub) for y in (0.0, t)]))
    E.pop()
    # the front: corner post, beam, boards over the beam (both faces)
    px0, px1, py0, py1 = sd["post"]["box"]
    hk.block(E, px0, px1, py0, py1, 0.0, under(px0), "Timber", faces="xXyYz")
    hulls.append(hk.box_pts(px0, px1, py0, py1, 0.0, under(px1)))
    fb = sd["front_beam"]
    hk.block(E, *fb, "Timber", faces="xXyYzZ")
    m, L = gk.wall_frame((xw, yf), (xo, yf))
    outline = [(xbox - xw, under(xbox)), (L, under(xo))]
    E.push(m)
    for y, inward in ((0.0, False), (0.03, True)):
        hk.outline_face(E, outline, fb[5], boards, y=y, inward=inward)
        hk.flat_face(E, 0.0, xbox - xw, fb[5], zbox, boards, y=y, inward=inward)
    E.pop()
    pent_roof(E, pent, dict(spec["roof"], thick=pth), 82, hulls)


def kiln_props(E, spec, hulls):
    """Loose things (house coordinates): blocks (shelves, a bench, a board), wedges (a sloping slab rising from (y0, z0)
    to (y1, z1)), turned clay pots [x, y, z, r, h], barrels [x, y, r, h] with iron hoops, and a stack of logs."""
    pr = spec["props"]
    for x0, x1, y0, y1, z0, z1, mat in pr.get("blocks", []):
        hk.block(E, x0, x1, y0, y1, z0, z1, mat)
    for x0, x1, y0, y1, z0, z1, mat in pr.get("wedges", []):
        hk.rect(E, (x0, y0, z0), (x1, y0, z0), (x1, y1, z1), (x0, y1, z1), mat, (0, -(z1 - z0), y1 - y0))
        hk.rect(E, (x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1), mat, (0, 1, 0))
        for x, nx in ((x0, -1), (x1, 1)):
            E.fan([(x, y0, z0), (x, y1, z0), (x, y1, z1)], mat, (nx, 0, 0))
    for x, y, z, r, h in pr.get("pots", []):
        E.lathe([[(max(r * a, 0.001), z + h * b) for a, b in POT]], pr["pot_mat"], segs=16, center=(x, y, 0.0), smooth=True)
    bz, br = [b for _, b in BARREL[1:-1]], [a for a, _ in BARREL[1:-1]]
    for x, y, r, h in pr.get("barrels", []):
        E.lathe([[(max(r * a, 0.001), h * b) for a, b in BARREL]], pr["barrel_mat"], segs=20, center=(x, y, 0.0), smooth=True)
        for f0, f1 in HOOPS:
            rr = r * max(np.interp(f0, bz, br), np.interp(f1, bz, br)) + 0.008
            E.lathe([[(rr, h * f0), (rr, h * f1)]], pr["hoop_mat"], segs=20, center=(x, y, 0.0), smooth=True)
        hulls.append(hk.box_pts(x - r, x + r, y - r, y + r, 0.0, h))
    lg = pr.get("logs")
    if lg:
        (lx0, lx1), (ly0, ly1), r = lg["x"], lg["y"], lg["r"]
        n0 = int((lx1 - lx0) // (2 * r))
        ln = ly1 - ly0
        for row in range(lg["rows"]):
            z = lg["z0"] + r + row * r * math.sqrt(3.0)
            for i in range(n0 - row):
                E.push(gk.translate(lx0 + r * (1 + row) + 2 * r * i, ly0, z) @ AXIS_Y)
                E.lathe([[(0.001, 0.0), (r, 0.0)], [(r, ln), (0.001, ln)]], lg["end"], segs=10, smooth=False)
                E.lathe([[(r, 0.0), (r, ln)]], lg["mat"], segs=10, smooth=True)
                E.pop()
    for box in pr.get("hulls", []):
        hulls.append(hk.box_pts(*box))


def build_townhouse_kiln(spec):
    W, D, F0, CEIL = spec["width"], spec["depth"], spec["floor"], spec["ceiling"]
    rf = spec["roof"]
    th = rf["thick"]
    prof = sorted(tuple(p) for p in rf["profile"])                # [(house y, top of the slates)], eave to eave

    def under(y):
        return roof_z(prof, y) - th
    E, I = hk.Builder(hk.MATERIALS, seed=11), hk.Builder(hk.MATERIALS, seed=12)
    hulls = []
    loft_ground(E, I, spec, hulls)
    # the timber storey round the box: front and back up to the roof's underside, the sides to the gables' foot
    xl, xr, yf, yb = loft_box(spec)
    tt = spec["frame"]["t"]
    frames = {"front": ((xl, yf), (xr, yf)), "right": ((xr, yf), (xr, yb)), "back": ((xr, yb), (xl, yb)), "left": ((xl, yb), (xl, yf))}
    ws = spec["window_style"]
    st = spec["storey"]
    z0, z1 = st["z"]
    for side in ("front", "right", "back", "left"):
        m, L = gk.wall_frame(*frames[side])
        wl = st["walls"].get(side, {})
        if "mirror" in wl:
            wl = jetty_mirror(st["walls"][wl["mirror"]], L)
        top = under(yf) if side == "front" else under(yb) if side == "back" else z1
        E.push(m)
        I.push(m)
        jetty_wall(E, I, wl, L, z0, top, tt, ws, hulls)
        for bx0, bx1, by0, by1, bz0, bz1, mat in wl.get("blocks", []):     # window heads and sills
            hk.block(E, bx0, bx1, by0, by1, bz0, bz1, mat, faces="xXyzZ")
        E.pop()
        I.pop()
    # the gables on the sides, framed up to the roof's underside, with principal rafters under it
    gb = spec["gables"]
    for side in ("right", "left"):
        m, L = gk.wall_frame(*frames[side])
        wl = gb[side]
        if "mirror" in wl:
            wl = jetty_mirror(gb[wl["mirror"]], L)

        def hy(u, side=side):
            return yf + u if side == "right" else yb - u
        us = sorted({0.0, L} | {(p[0] - yf) if side == "right" else (yb - p[0]) for p in prof if yf < p[0] < yb})
        outline = [(u, under(hy(u))) for u in us]
        E.push(m)
        I.push(m)
        jetty_wall(E, I, wl, L, gb["z0"], outline, tt, ws, hulls)
        hk.verge_band(E, outline, gb["rafter"][0], gb["rafter"][1], "Timber")
        E.pop()
        I.pop()
    loft_soffit(E, spec, z0, "Timber")                            # under the box where it stands out past the stone
    # the roof: mansard_roof in the box's frame (its x from the box's left wall, y from its front wall), a ridge cap
    E.push(gk.translate(xl, yf, 0.0))
    n = len(hulls)
    mansard_roof(E, {"width": xr - xl, "depth": yb - yf, "ceiling": CEIL, "roof": rf}, [(y - yf, z) for y, z in prof], hulls)
    hulls[n:] = [xf(E, h) for h in hulls[n:]]
    E.pop()
    rc = rf.get("ridge_cap")
    if rc:
        yr, zr = max(prof, key=lambda p: p[1])
        ov = rf["overhang"]
        hk.block(E, xl - ov - 0.01, xr + ov + 0.01, yr - rc[0], yr + rc[0], zr - rc[0] * 1.2, zr + rc[1], rf["mat"], faces="xXyYZ")
    kiln_bottle(E, spec, hulls)
    kiln_porch(E, spec, hulls)
    kiln_shed(E, spec, hulls)
    kiln_props(E, spec, hulls)
    # inside: one empty room from the floor up to a ceiling under the roof
    t = spec["ground"]["t"]
    hk.rect(I, (t, t, F0), (W - t, t, F0), (W - t, D - t, F0), (t, D - t, F0), "Timber", (0, 0, 1))
    c0, c1, c2, c3 = xl + tt, xr - tt, yf + tt, yb - tt
    hk.rect(I, (c0, c2, CEIL), (c1, c2, CEIL), (c1, c3, CEIL), (c0, c3, CEIL), "Plaster", (0, 0, -1))
    hulls.append(hk.box_pts(t, W - t, t, D - t, -0.3, F0))
    return E, I, hulls


# ---------------------------------------------------------------------------------------------
# townhouse_observatory (house #15, MapmakersSkyObservatory): a crenellated stone base in plan (a front block with
# two battered corner turrets, a round drum bastion, a low annex behind under a hipped slate roof with a flat deck),
# its walls built facet by facet from wall loops (straight runs and arcs; round-headed barred windows on facets of their
# own; a double door with arched-top plank leaves), an arcaded machicolation band and a crenellated parapet round a
# paved terrace; a round tower (pilasters, small windows) carrying a gallery on corbels with a timber railing; an
# outside spiral stair from the terrace up to the gallery; an upper drum (pilasters, four windows), a cornice and a
# ribbed metal observatory dome with a slot on its +x side, a brass telescope reaching out through the slot. One empty
# room in the base; the tower is closed.
# ---------------------------------------------------------------------------------------------
def obs_e(a):
    """Unit plan vector at angle a (degrees from +x, anticlockwise)."""
    r = math.radians(a)
    return np.array([math.cos(r), math.sin(r)])


def obs_arc_angles(a0, a1, step, facets=()):
    """Angles from a0 to a1 (both included) about `step` apart; each facet (centre, half width, degrees) lies between
    two angles of its own."""
    out, cur = [a0], a0
    for c, h in sorted(facets):
        f0, f1 = c - h, c + h
        if f0 <= cur + 1e-6 or f1 >= a1 - 1e-6:
            continue
        n = max(1, int(math.ceil((f0 - cur) / step - 1e-9)))
        out += [cur + (f0 - cur) * k / n for k in range(1, n + 1)]
        out.append(f1)
        cur = f1
    n = max(1, int(math.ceil((a1 - cur) / step - 1e-9)))
    out += [cur + (a1 - cur) * k / n for k in range(1, n + 1)]
    return out


def obs_loop(entries, wins=()):
    """Plan points of a wall loop, outside on the right of the direction of travel (anticlockwise seen from above), from
    spec entries: {"p": [x, y], "top": z} corners and {"arc": [cx, cy, r, a0, a1], "step": deg, "top": z, "end_top": z,
    "full": bool} arcs from a0 to a1 anticlockwise (both ends included; "full" drops the end, for a whole circle).
    Windows on an arc ("deg") get a facet of their own (half width r + "facet", default 0.3 m). Returns (points, tops,
    arcs): tops[i] is the top of the segment from point i to point i + 1; arcs [(cx, cy, r)]."""
    pts, tops, arcs = [], [], []
    for en in entries:
        if "p" in en:
            pts.append(np.array(en["p"], dtype=np.float64))
            tops.append(en["top"])
            continue
        cx, cy, r, a0, a1 = en["arc"]
        fac = [(w["deg"], math.degrees((w["r"] + w.get("facet", 0.3)) / r)) for w in wins if "deg" in w and a0 < w["deg"] < a1]
        angs = obs_arc_angles(a0, a1, en["step"], fac)
        if en.get("full"):
            angs = angs[:-1]
        for a in angs:
            pts.append(np.array([cx, cy]) + r * obs_e(a))
            tops.append(en["top"])
        if "end_top" in en:
            tops[-1] = en["end_top"]
        arcs.append((cx, cy, r))
    return pts, tops, arcs


def obs_offset(pts, d, closed=True):
    """Mitred offset of a plan polyline by d (positive: outwards, to the right of the direction of travel)."""
    P = [np.asarray(p, dtype=np.float64) for p in pts]
    n = len(P)
    nseg = n if closed else n - 1
    nr = []
    for i in range(nseg):
        v = P[(i + 1) % n] - P[i]
        v = v / np.linalg.norm(v)
        nr.append(np.array([v[1], -v[0]]))
    out = []
    for i in range(n):
        if closed:
            a, b = nr[(i - 1) % nseg], nr[i % nseg]
        else:
            a = nr[i - 1] if i > 0 else nr[0]
            b = nr[i] if i < nseg else nr[-1]
        out.append(P[i] + d * (a + b) / (1.0 + float(np.dot(a, b))))
    return out


def obs_place(pts, arcs, w, closed=True):
    """(segment index, distance along it) of a window or door: "deg" on the loop's arc, or "at" a plan point."""
    if "deg" in w:
        cx, cy, r = arcs[0]
        q = np.array([cx, cy]) + r * obs_e(w["deg"])
    else:
        q = np.array(w["at"], dtype=np.float64)
    n = len(pts)
    best = None
    for i in range(n if closed else n - 1):
        p0, p1 = pts[i], pts[(i + 1) % n]
        d = p1 - p0
        L = float(np.linalg.norm(d))
        d = d / L
        v = q - p0
        u = float(np.dot(v, d))
        if -1e-6 <= u <= L + 1e-6:
            dist = abs(d[0] * v[1] - d[1] * v[0])
            if best is None or dist < best[0]:
                best = (dist, i, u)
    return best[1], best[2]


def obs_poly(B, pts, z, mat, up=True):
    """A flat (possibly concave) plan polygon at height z, triangulated, facing up or down."""
    from mathutils import Vector
    from mathutils.geometry import tessellate_polygon
    tris = tessellate_polygon([[Vector((float(p[0]), float(p[1]), 0.0)) for p in pts]])
    V = [(float(p[0]), float(p[1]), z) for p in pts]
    F = []
    for tr in tris:
        a, b, c = (V[i] for i in tr)
        nz = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        F.append(tuple(tr) if (nz > 0) == up else tuple(tr)[::-1])
    B.add(V, F, mat)


def obs_chunks(outer, inner, z0, tops, lim, closed=True, skip=()):
    """Collision hulls along a wall band: consecutive segments with the same top, about `lim` metres long each."""
    n = len(outer)
    nseg = n if closed else n - 1
    seg = [float(np.linalg.norm(outer[(i + 1) % n] - outer[i])) for i in range(nseg)]
    out, k = [], 0
    while k < nseg:
        if k in skip:
            k += 1
            continue
        j, acc = k, 0.0
        while j < nseg and j not in skip and tops[j] == tops[k] and (j == k or acc + seg[j] <= lim):
            acc += seg[j]
            j += 1
        ids = [i % n for i in range(k, j + 1)]
        out.append([(float(p[0]), float(p[1]), z) for i in ids for p in (outer[i], inner[i]) for z in (z0, tops[k])])
        k = j
    return out


def obs_window(E, junk, u, w, t, ws):
    """A small round-headed window (wall coordinates) centred at u: stone surround and sill, dark two-sided glass at
    ws["rec"] with an iron upright and cross bars (fractions ws["bars"] of its height)."""
    r, z0, zs, rec = w["r"], w["z0"], w["zs"], ws["rec"]
    hk.arched_opening(E, junk, u, z0, zs, r, t, rec, "Stone", trim="Trim", ring_w=ws["ring"], proud=ws["proud"], sill_h=ws["sill"],
                      inner_from=rec)
    arched_glass(E, u, z0, zs, r, rec)
    hk.block(E, u - 0.012, u + 0.012, rec - 0.025, rec - 0.002, z0, zs + r - 0.005, "Metal", faces="xXy")
    for f in ws["bars"]:
        zb = z0 + f * (zs + r - z0)
        hw = r if zb <= zs else math.sqrt(max(r * r - (zb - zs) ** 2, 0.0))
        hk.block(E, u - hw, u + hw, rec - 0.025, rec - 0.002, zb - 0.012, zb + 0.012, "Metal", faces="yzZ")


def obs_leaf(B, w, hs, r, left, dr):
    """One leaf of the arched double door in leaf space (x 0..w, face on y = 0): a strapped plank leaf up to the spring
    hs with a brass ring, and a quarter-round top following the arch (its centre on the meeting edge at hs)."""
    lt = dr["leaf_t"]
    hk.plank_leaf(B, w, hs, "Door", "Metal", t=lt, planks=dr["planks"], straps=tuple(dr["straps"]), hinge="l" if left else "r",
                  ring=dr["ring_at"], ring_mat="Brass")
    xc = w if left else 0.0
    arc = hk.arc_pts(xc, hs, r, a0=90.0, a1=180.0, n=12) if left else hk.arc_pts(xc, hs, r, a0=0.0, a1=90.0, n=12)
    for y, want in ((0.0, (0, -1, 0)), (lt, (0, 1, 0))):
        B.fan([(x, y, z) for x, z in arc], "Door", want, hub=(xc, y, hs))
    for (xa, za), (xb, zb) in zip(arc, arc[1:]):
        hk.rect(B, (xa, 0.0, za), (xb, 0.0, zb), (xb, lt, zb), (xa, lt, za), "Door", ((xa + xb) / 2 - xc, 0.0, (za + zb) / 2 - hs))
    f = (r - 0.06) / r                                               # an iron band round the arched head
    for (xa, za), (xb, zb) in zip(arc, arc[1:]):
        hk.rect(B, (xc + (xa - xc) * f, -0.012, hs + (za - hs) * f), (xa, -0.012, za), (xb, -0.012, zb),
                (xc + (xb - xc) * f, -0.012, hs + (zb - hs) * f), "Metal", (0, -1, 0))


def obs_door(E, I, u, dr, t):
    """The round-headed double doorway (wall coordinates) centred at u: stone surround, reveals and soffit to the
    leaves, two arched-top leaves meeting in the middle (DOORS)."""
    r, zs, ly, lt = dr["r"], dr["zs"], dr["leaf_y"], dr["leaf_t"]
    hk.arched_opening(E, I, u, 0.0, zs, r, t, ly, "Stone", trim="Trim", ring_w=dr["ring"], proud=dr["proud"], sill_h=0.0,
                      inner_from=ly + lt)
    w = r - 0.005
    for left in (True, False):
        def make(B, left=left):
            obs_leaf(B, w, zs, w, left, dr)
        separate_leaf(E, u - r + 0.005 if left else u + r - 0.005, left, w, zs + w, ly, 0.0, lt, make, seed=31 + len(DOORS))


def obs_walls(E, I, spec, lp, hulls, junk):
    """One wall loop (spec entry: "loop", "t", "z0", "windows", "door", "inner" [F0, CEIL] for the room's inner
    faces, "open" for an open run, "hull": a chunk length, "solid" (one hull) or "none"): per segment its outer face,
    core, top, inner face; windows and the door in the segments they sit on."""
    wins = lp.get("windows", [])
    closed = not lp.get("open", False)
    pts, tops, arcs = obs_loop(lp["loop"], wins)
    n = len(pts)
    nseg = n if closed else n - 1
    t, zb = lp["t"], lp.get("z0", 0.0)
    inner = obs_offset(pts, -t, closed)
    holes = {i: [] for i in range(nseg)}
    for w in wins:
        i, u = obs_place(pts, arcs, w, closed)
        holes[i].append(("win", u, w))
    dr = lp.get("door")
    door_seg = None
    if dr:
        door_seg, u = obs_place(pts, arcs, dr, closed)
        holes[door_seg].append(("door", u, dr))
    ws = spec["window_style"]
    for i in range(nseg):
        p0, p1 = pts[i], pts[(i + 1) % n]
        m, L = gk.wall_frame(p0, p1)
        d = (p1 - p0) / L
        top = tops[i]
        cut, icut = [], []
        for kind, u, w in holes[i]:
            h = (u - w["r"], u + w["r"], w["z0"] if kind == "win" else 0.0, w["zs"] + w["r"])
            cut.append(h)
            if kind == "door":
                icut.append(h)
        E.push(m)
        I.push(m)
        hk.flat_face(E, 0.0, L, zb, top, "Stone", holes=cut, cell=0.6)
        hk.wall_core(E, L, zb, top, t, holes=cut)
        xa, xb = (float(np.dot(q - p0, d)) for q in (inner[i], inner[(i + 1) % n]))
        hk.rect(E, (0.0, 0.0, top), (L, 0.0, top), (xb, t, top), (xa, t, top), "Stone", (0, 0, 1))
        if "inner" in lp:
            hk.flat_face(I, xa, xb, lp["inner"][0], lp["inner"][1], "Plaster", holes=icut, y=t, inward=True)
        for kind, u, w in holes[i]:
            if kind == "win":
                obs_window(E, junk, u, w, t, ws)
            else:
                obs_door(E, I, u, w, t)
                hulls += [xf(E, hk.box_pts(0.0, u - w["r"], 0.0, t, zb, top)), xf(E, hk.box_pts(u + w["r"], L, 0.0, t, zb, top)),
                          xf(E, hk.box_pts(u - w["r"], u + w["r"], 0.0, t, w["zs"] + w["r"], top))]
        E.pop()
        I.pop()
    mode = lp.get("hull", 3.0)
    if mode == "solid":
        hulls.append([(float(p[0]), float(p[1]), z) for p in pts for z in (zb, max(tops))])
    elif mode != "none":
        hulls += obs_chunks(pts, inner, zb, tops, mode, closed, skip=() if door_seg is None else (door_seg,))
    return pts, inner, closed


def obs_parapet(E, spec, hulls):
    """The machicolation band (corbels with small round arches between them, the parapet carried out in front of the
    wall; over the annex roof a plain band down to the deck) and the crenellated parapet round the terrace, along the
    parapet loop offset by "out"; merlons by distance along the loop ("phase", "pitch", "merlon")."""
    pp = spec["parapet"]
    pts, _, _ = obs_loop(pp["loop"])
    n = len(pts)
    out, th = pp["out"], pp["t"]
    O, N = obs_offset(pts, out), obs_offset(pts, out - th)
    z0, z1 = pp["machi"]
    zs, zm, zt = pp["sill"], pp["merlon_top"], spec["terrace"]["z"]
    zx0, zx1, zy0, zy1 = pp["annex_zone"]
    zd = spec["annex"]["deck"] - 0.05
    pitch, mlen, s0 = pp["pitch"], pp["merlon"], pp["phase"]
    cw, bay, dep = pp["corbel_w"], pp["bay"], out + 0.03

    def P(p, z):
        return (float(p[0]), float(p[1]), z)
    s = 0.0
    for i in range(n):
        a, b = O[i], O[(i + 1) % n]
        ai, bi = N[i], N[(i + 1) % n]
        L = float(np.linalg.norm(b - a))
        d = (b - a) / L
        nrm = (float(d[1]), float(-d[0]), 0.0)
        mid = (a + b) / 2
        zone = zx0 <= mid[0] <= zx1 and zy0 <= mid[1] <= zy1
        zbase = zd if zone else z1
        cuts = {0.0, 1.0}
        k0 = int(math.floor((s - s0) / pitch)) - 1
        for k in range(k0, k0 + int(L / pitch) + 4):
            for e in (s0 + k * pitch, s0 + k * pitch + mlen):
                f = (e - s) / L
                if 1e-6 < f < 1.0 - 1e-6:
                    cuts.add(f)
        cs = sorted(cuts)
        for fa, fb in zip(cs, cs[1:]):
            merlon = ((s + (fa + fb) / 2 * L - s0) % pitch) < mlen
            top = zm if merlon else zs
            oa, ob = a + fa * (b - a), a + fb * (b - a)
            na, nb = ai + fa * (bi - ai), ai + fb * (bi - ai)
            hk.rect(E, P(oa, zbase), P(ob, zbase), P(ob, top), P(oa, top), "Stone", nrm)
            hk.rect(E, P(na, zt), P(nb, zt), P(nb, top), P(na, top), "Stone", (-nrm[0], -nrm[1], 0.0))
            hk.rect(E, P(oa, top), P(ob, top), P(nb, top), P(na, top), "Stone", (0, 0, 1))
            if merlon:
                for f, p, q, sg in ((fa, oa, na, -1.0), (fb, ob, nb, 1.0)):
                    rm = (s + f * L - s0) % pitch
                    if min(rm, pitch - rm) < 1e-5 or abs(rm - mlen) < 1e-5:          # a merlon's end, not a facet joint
                        hk.rect(E, P(p, zs), P(q, zs), P(q, zm), P(p, zm), "Stone", (sg * float(d[0]), sg * float(d[1]), 0.0))
        nb_ = max(1, int(round(L / bay)))
        for k in range(nb_):
            A, B_ = a + (b - a) * k / nb_, a + (b - a) * (k + 1) / nb_
            m, Lb = gk.wall_frame(A, B_)
            E.push(m)
            if zone:                                             # the parapet's face runs down to zd here: close its underside
                hk.rect(E, (0.0, 0.0, zd), (Lb, 0.0, zd), (Lb, dep, zd), (0.0, dep, zd), "Trim", (0, 0, -1))
            else:
                h = cw / 2
                hk.block(E, 0.0, h, 0.0, dep, z0, z1, "Trim", faces="Xyz")
                hk.block(E, Lb - h, Lb, 0.0, dep, z0, z1, "Trim", faces="xyz")
                r = (Lb - cw) / 2
                zsp = min(z0 + pp["spring"], z1 - r - 0.04)
                hk.arch_spandrels(E, Lb / 2, zsp, r, h, Lb - h, z1, 0.0, "Trim", n=12)
                hk.arch_intrados(E, Lb / 2, zsp, r, 0.0, dep, "Trim", n=12)
            E.pop()
        s += L
    hulls += obs_chunks(O, N, min(z0, zd), [zm] * n, 3.2)
    return N


def obs_turrets(E, spec, hulls):
    """The two battered corner turrets of the front block (corner_block) with a small crenellation on their caps."""
    tu = spec["turrets"]
    prof = [tuple(p) for p in tu["profile"]]
    a = tu["a"]
    z0, z1, th, gap = tu["merlon"]
    for cx, cy, sx, sy in tu["corners"]:
        hulls.append(hk.corner_block(E, cx, cy, sx, sy, prof, a, "Stone"))
        o = prof[-1][1]
        xs = sorted((cx - sx * a, cx + sx * o))
        ys = sorted((cy - sy * a, cy + sy * o))
        for x0, x1, y0, y1, along in ((xs[0], xs[1], ys[0], ys[0] + th, "x"), (xs[0], xs[1], ys[1] - th, ys[1], "x"),
                                      (xs[0], xs[0] + th, ys[0] + th, ys[1] - th, "y"), (xs[1] - th, xs[1], ys[0] + th, ys[1] - th, "y")):
            if along == "x":
                c = (x0 + x1) / 2
                for p, q in ((x0, c - gap / 2), (c + gap / 2, x1)):
                    hk.block(E, p, q, y0, y1, z0, z1, "Stone", faces="xXyYZ")
            else:
                c = (y0 + y1) / 2
                for p, q in ((y0, c - gap / 2), (c + gap / 2, y1)):
                    hk.block(E, x0, x1, p, q, z0, z1, "Stone", faces="xXyYZ")


def obs_pent(E, a, b, c, d, rf, seed, hulls):
    """pent_roof with the eave a-b ordered so that the facet's normal points up."""
    A, B_, C, D_ = (np.array(q, dtype=np.float64) for q in (a, b, c, d))
    if np.cross(B_ - A, (D_ + C) / 2 - A)[2] < 0:
        a, b, c, d = b, a, d, c
    pent_roof(E, [a, b, c, d], rf, seed, hulls)


def obs_annex_roof(E, spec, hulls):
    """The annex's slate roof: hipped facets on the left, back and right (eaves overhanging the walls), up to a flat
    deck that runs into the drum and against the front block."""
    an = spec["annex"]
    (x0, x1), (y0, y1) = an["x"], an["y"]
    ov, ze, zd, k = an["over"], an["eave"], an["deck"], an["slope"]
    xl, xr, yb, yfr = x0 - ov, x1 + ov, y1 + ov, an["front_right"]
    run = (zd - ze) / k
    rf = spec["roof"]
    obs_pent(E, (xl, yb, ze), (xr, yb, ze), (xr - run, yb - run, zd), (xl + run, yb - run, zd), rf, 91, hulls)
    obs_pent(E, (xl, y0, ze), (xl, yb, ze), (xl + run, yb - run, zd), (xl + run, y0, zd), rf, 92, hulls)
    obs_pent(E, (xr, yb, ze), (xr, yfr, ze), (xr - run, yfr, zd), (xr - run, yb - run, zd), rf, 93, hulls)
    hk.rect(E, (xl + run, y0, zd), (xr - run, y0, zd), (xr - run, yb - run, zd), (xl + run, yb - run, zd), an["deck_mat"], (0, 0, 1))
    hulls.append(hk.box_pts(xl + run, xr - run, y0, yb - run, zd - 0.3, zd))


def obs_radial(c, a, r, w):
    """Wall frame of a short tangent run of width w on a circle (centre c, radius r) at angle a: x along the
    tangent (anticlockwise), y inwards."""
    e = obs_e(a)
    tg = np.array([-e[1], e[0]])
    p = np.asarray(c, dtype=np.float64) + r * e
    return gk.wall_frame(p - tg * w / 2, p + tg * w / 2)


def obs_ring(E, c, r0, r1, z0, z1, mat, a0=0.0, a1=360.0, segs=72, faces="oitb"):
    """A ring of rectangular section (r0..r1, z0..z1) turned about c from a0 to a1 degrees."""
    runs = []
    if "o" in faces:
        runs.append([(r1, z0), (r1, z1)])
    if "t" in faces:
        runs.append([(r1, z1), (r0, z1)])
    if "i" in faces:
        runs.append([(r0, z1), (r0, z0)])
    if "b" in faces:
        runs.append([(r0, z0), (r1, z0)])
    E.lathe(runs, mat, segs=segs, center=(c[0], c[1], 0.0), a0=a0, a1=a1, smooth=True)


def obs_section(E, c, a, prof, mat, sign, hub=None):
    """A flat cross-section [(r, z), ...] at angle a about c, facing sign * the anticlockwise tangent: convex (a fan
    round its centroid), or with hub (r, z) a fan from that point over the open polyline."""
    e = obs_e(a)
    tg = (-e[1] * sign, e[0] * sign, 0.0)
    h = None if hub is None else (c[0] + hub[0] * e[0], c[1] + hub[0] * e[1], hub[1])
    E.fan([(c[0] + r * e[0], c[1] + r * e[1], z) for r, z in prof], mat, tg, hub=h)


def obs_circle(c, r, z0, z1, n=16):
    """Hull points of an upright n-gon prism round a circle (centre c, radius r) from z0 to z1."""
    rc = r / math.cos(math.pi / n)
    return [(c[0] + rc * math.cos(q), c[1] + rc * math.sin(q), z) for q in np.linspace(0.0, 2 * math.pi, n, endpoint=False) for z in (z0, z1)]


def obs_tower(E, spec, hulls, junk):
    """The tower: lower shaft and upper drum (wall loops with windows), pilasters, the coved corbel ring, brackets and
    gallery slab (cut where the stair comes up), the gallery railing, cornice."""
    tw = spec["tower"]
    c = tw["c"]
    for key in ("lower", "upper"):
        obs_walls(E, junk, spec, tw[key], hulls, junk)
    for r, w, proud, z0, z1 in tw["pilasters"]:
        for k in range(8):
            m, L = obs_radial(c, 22.5 + 45.0 * k, r, w)
            E.push(m)
            hk.block(E, 0.0, L, -proud, 0.05, z0, z1, "Trim", faces="xXyzZ")
            E.pop()
    g = tw["gallery"]
    ga, gb = g["z"]
    gr0, gr1 = g["r"]
    h0, h1 = g["hole"]
    rh = g["hole_r"]
    cove = [tuple(p) for p in tw["cove"]]
    rc = cove[-1][0]
    keep = (h1, h0 + 360.0)                                      # where the slab's inner part and the cove run
    obs_ring(E, c, rh, gr1, ga, gb, "Trim", faces="otb")
    E.lathe([[(rh, gb), (gr0, gb)], [(rc, ga), (rh, ga)], cove], "Trim", segs=64, center=(c[0], c[1], 0.0), a0=keep[0], a1=keep[1], smooth=True)
    E.lathe([[(rh, gb), (rh, ga)]], "Trim", segs=8, center=(c[0], c[1], 0.0), a0=h0, a1=h1, smooth=True)
    for a, sg in ((h0, 1.0), (h1, -1.0)):                       # the cut ends of the slab and the cove
        obs_section(E, c, a, [(cove[0][0], gb), (rh, gb), (rh, ga), (cove[0][0], ga)], "Trim", sg)
        obs_section(E, c, a, cove[::-1], "Trim", sg, hub=(cove[0][0], ga))
    bw = g["bracket_w"]
    bp = [tuple(p) for p in g["bracket"]]
    for k in range(g["brackets"]):
        a = 11.25 + 360.0 * k / g["brackets"]
        if h0 - 3.0 <= a <= h1 + 3.0:
            continue
        m, _ = obs_radial(c, a, 0.0, bw)                         # x along the tangent, y = -radial
        E.push(m)
        sides = [(-r, z) for r, z in bp]
        for x, want in ((0.0, (-1, 0, 0)), (bw, (1, 0, 0))):
            E.fan([(x, y, z) for y, z in sides], "Trim", want)
        cen = (bw / 2, float(np.mean([y for y, _ in sides])), float(np.mean([z for _, z in sides])))
        for (ya, za), (yb, zb) in zip(sides, sides[1:] + sides[:1]):
            hk.rect(E, (0.0, ya, za), (bw, ya, za), (bw, yb, zb), (0.0, yb, zb), "Trim", ("from", cen))
        E.pop()
    for k in range(16):
        a0 = 360.0 * k / 16
        hulls.append([(c[0] + r * obs_e(a)[0], c[1] + r * obs_e(a)[1], z) for a in (a0, a0 + 22.5) for r in (rh if h0 <= a0 + 11.25 <= h1 else 3.0, gr1)
                      for z in (ga, gb)])
    rl = g["rail"]
    rr = rl["r"]
    for k in range(rl["posts"]):
        m, L = obs_radial(c, 360.0 * k / rl["posts"], rr + rl["post"] / 2, rl["post"])
        E.push(m)
        hk.block(E, 0.0, L, 0.0, rl["post"], gb, rl["top"][0], "Timber", faces="xXyY")
        E.pop()
    for z0, z1, w in (rl["top"], rl["bottom"]):
        obs_ring(E, c, rr - w / 2, rr + w / 2, z0, z1, "Timber", segs=96)
    for k in range(18):                                          # the railing: thin pieces, the gallery stays walkable
        a0 = 20.0 * k
        hulls.append([(c[0] + r * obs_e(a)[0], c[1] + r * obs_e(a)[1], z) for a in (a0, a0 + 20.0) for r in (rr - 0.05, rr + 0.05)
                      for z in (gb, rl["top"][1])])
    E.lathe([[tuple(p) for p in tw["cornice"]]], "Trim", segs=72, center=(c[0], c[1], 0.0), smooth=True)
    hulls.append(obs_circle(c, 3.85, 15.8, 16.5))


def obs_stair(E, spec, hulls):
    """The outside spiral stair round the tower from the terrace up to the gallery: stone steps (sector prisms) on a
    helical soffit, a timber handrail on posts along the outer edge."""
    tw = spec["tower"]
    c = np.array(tw["c"], dtype=np.float64)
    st = tw["stair"]
    a0, a1 = st["a"]
    z0, z1 = st["z"]
    n = st["risers"]
    ri, ro = st["r"]
    dep = st["soffit"]
    rise, da = (z1 - z0) / n, (a1 - a0) / n

    def P(r, a, z):
        e = obs_e(a)
        return (c[0] + r * e[0], c[1] + r * e[1], z)

    def line(a):
        return z0 + (a - a0) / da * rise
    for k in range(1, n + 1):
        a, b = a0 + (k - 1) * da, a0 + k * da
        za, zb = z0 + (k - 1) * rise, z0 + k * rise
        angs = np.linspace(a, b, 3)
        E.grid(np.array([[P(ri, q, zb), P(ro, q, zb)] for q in angs]), "Gauged", want=(0, 0, 1))
        E.grid(np.array([[P(ro, q, za), P(ro, q, zb)] for q in angs]), "Gauged", want=("from", tuple(c) + (zb,)))
        e = obs_e(a)
        hk.rect(E, P(ri, a, za), P(ro, a, za), P(ro, a, zb), P(ri, a, zb), "Gauged", (e[1], -e[0], 0.0))
    angs = np.linspace(a0, a1, int(round((a1 - a0) / 2.5)) + 1)
    E.grid(np.array([[P(ro, q, line(q) - dep), P(ro, q, line(q))] for q in angs]), "Gauged", want=("from", tuple(c) + (z0,)))
    E.grid(np.array([[P(ri, q, line(q) - dep), P(ro, q, line(q) - dep)] for q in angs]), "Gauged", want=(0, 0, -1))
    # timber handrail on posts along the outer edge
    rr, rh = st["rail_r"], st["rail_h"]
    for k in range(1, n + 1, st["post_every"]):
        am = a0 + (k - 0.5) * da
        m, L = obs_radial(c, am, rr + 0.03, 0.06)
        E.push(m)
        hk.block(E, 0.0, L, 0.0, 0.06, z0 + k * rise, line(am) + rh, "Timber", faces="xXyY")
        E.pop()
    E.tube([P(rr, q, line(q) + rh) for q in angs], 0.045, "Timber", sides=6)
    # collision: chunks of a few steps (the tread tops and the soffit under them)
    per = 5
    for k0 in range(0, n, per):
        qa, qb = a0 + k0 * da, a0 + min(n, k0 + per) * da
        pts = []
        for q in (qa, (qa + qb) / 2, qb):
            for r in (ri, ro):
                pts += [P(r, q, min(z1, line(q) + rise)), P(r, q, line(q) - dep)]
        hulls.append(pts)


def obs_dome(E, spec, hulls):
    """The observatory dome: a ribbed metal shell (outer and inner skins) on a base ring, with a slot on its +x side
    from the base up over the top (|y| < slot half width, until s_cut on the far side), flanges along the slot, the
    floor inside; and the brass telescope on its mount, reaching out through the slot."""
    tw = spec["tower"]
    cx, cy = tw["c"]
    dm = tw["dome"]
    zb, R, H, sh = dm["z"], dm["R"], dm["H"], dm["shell"]
    ws, scut = dm["slot"]
    rb, rz0, rz1 = dm["base_ring"]
    obs_ring(E, (cx, cy), R - sh - 0.08, rb, rz0, rz1, "Clay", faces="ot")
    E.lathe([[(R - sh + 0.01, zb + 0.001), (0.001, zb + 0.001)]], "Gauged", segs=48, center=(cx, cy, 0.0), smooth=False)   # the floor

    def shell(Rr, Hh, phis, ss, want_out, mat):
        G = np.empty((len(phis), len(ss), 3))
        for i, f in enumerate(phis):
            k = math.cos(f)
            for j, s in enumerate(ss):
                G[i, j] = (cx + Rr * k * math.cos(s), cy + Rr * math.sin(f), zb + Hh * k * math.sin(s))
        E.grid(G, mat, want=("from", (cx, cy, zb)) if want_out else ("to", (cx, cy, zb)), smooth=True)
        return G
    fs = math.asin(ws / R)
    fe = math.radians(88.0)
    side = np.linspace(fs, fe, 14)
    mid = np.linspace(-fs, fs, 5)
    full = np.linspace(0.0, math.pi, 37)
    part = np.linspace(math.radians(scut), math.pi, 13)
    Ri, Hi = R - sh, H - sh
    edges = {}
    for tag, Rr, Hh, out_ in (("o", R, H, True), ("i", Ri, Hi, False)):
        mat = dm["mat"]
        edges[tag, "l"] = shell(Rr, Hh, -side[::-1], full, out_, mat)
        edges[tag, "r"] = shell(Rr, Hh, side, full, out_, mat)
        edges[tag, "m"] = shell(Rr, Hh, mid, part, out_, mat)
        for f in (-fe, fe):                                      # the tiny caps at the ends of the y range
            k = math.cos(f)
            E.fan([(cx + Rr * k * math.cos(s), cy + Rr * math.sin(f), zb + Hh * k * math.sin(s)) for s in full], mat,
                  (0.0, math.copysign(1.0, f) * (1 if out_ else -1), 0.0))
    # the slot's sides (y = +-ws, s 0..scut) and its end (s = scut), outer skin to inner skin
    ns = int(np.searchsorted(full, math.radians(scut))) + 1
    for key, sgn in (("l", -1.0), ("r", 1.0)):
        row = -1 if key == "l" else 0
        Go, Gi = edges["o", key][row, :ns], edges["i", key][row, :ns]
        E.grid(np.stack([Go, Gi]), dm["mat"], want=(0.0, -sgn, 0.0))
    Go, Gi = edges["o", "m"][:, 0], edges["i", "m"][:, 0]
    E.grid(np.stack([Go, Gi]), dm["mat"], want=(1.0, 0.0, 0.3))
    # flanges along the slot and the meridian ribs (stopping at the slot)
    fl = dm["flange"]
    for sgn in (-1.0, 1.0):
        y = sgn * (ws + fl[0])
        k = math.sqrt(1.0 - (y / R) ** 2)
        sc = 1.0 + fl[1] / R
        pts = [(cx + R * sc * k * math.cos(s), cy + y, zb + H * sc * k * math.sin(s)) for s in np.linspace(0.0, math.radians(scut) + 0.06, 30)]
        E.tube(pts, fl[0], dm["rib_mat"], sides=8, flat=0.5)
    for kk in range(dm["ribs"]):
        ph = math.radians(360.0 * kk / dm["ribs"])
        run = []
        for e in np.linspace(0.0, math.radians(86.0), 30):
            xl, yl = R * math.cos(e) * math.cos(ph), R * math.cos(e) * math.sin(ph)
            if abs(yl) < ws + 2 * fl[0] and xl > R * math.cos(math.radians(scut)) - 0.25:
                break
            sc = 1.0 + 0.03 / R
            run.append((cx + xl * sc, cy + yl * sc, zb + H * sc * math.sin(e)))
        if len(run) >= 2:
            E.tube(run, dm["rib_r"], dm["rib_mat"], sides=6)
    hulls.append([(cx + R * math.cos(e) * math.cos(a), cy + R * math.cos(e) * math.sin(a), zb + H * math.sin(e))
                  for e in np.radians([0.0, 30.0, 60.0, 85.0]) for a in np.radians(np.arange(0.0, 360.0, 30.0))])
    # the telescope: a lathe about its own axis, on a turned mount standing on the floor
    ts = tw["telescope"]
    px, py, pz = ts["pivot"]
    el = math.radians(ts["elev"])
    n_ = (math.cos(el), 0.0, math.sin(el))
    mr, mz0, mz1 = ts["mount"]
    E.lathe([[(mr * 1.6, mz0), (mr * 1.6, mz0 + 0.12), (mr, mz0 + 0.2), (mr, mz1)], [(mr, mz1), (0.001, mz1)]], "Bronze", segs=16,
            center=(px, py, 0.0), smooth=True)
    hk.block(E, px - 0.12, px + 0.12, py - 0.36, py + 0.36, mz1, pz - 0.05, "Bronze", faces="xXyYz")
    E.push(hk.axis_frame((px, py, pz), n_))
    for mat, runs in ts["runs"]:
        E.lathe([[tuple(p) for p in r] for r in runs], mat, segs=20, smooth=True)
    E.pop()


def build_townhouse_observatory(spec):
    E, I = hk.Builder(hk.MATERIALS, seed=11), hk.Builder(hk.MATERIALS, seed=12)
    junk = hk.Builder(hk.MATERIALS, seed=99)                    # inner reveals of windows closed inside the wall
    hulls = []
    base = spec["base"]
    pts, inner, _ = obs_walls(E, I, spec, base, hulls, junk)
    obs_walls(E, I, spec, spec["partition"], hulls, junk)
    # a plinth course round the base, broken at the doorway
    pl = spec["plinth"]
    path = [(float(p[0]), float(p[1]), 0.0) for p in pts[1:]] + [(float(pts[0][0]), float(pts[0][1]), 0.0)]
    path = [(pl["door_x"][1], 0.0, 0.0)] + path + [(pl["door_x"][0], 0.0, 0.0)]
    E.sweep(path, [[(pl["proud"], 0.0), (pl["proud"], pl["h"][0]), (0.0, pl["h"][1])]], "Trim", side=1, closed=False)
    obs_turrets(E, spec, hulls)
    N = obs_parapet(E, spec, hulls)
    tz = spec["terrace"]["z"]
    obs_poly(E, N, tz, "Gauged", up=True)
    fb, dr_ = spec["hull_boxes"]["front_block"], spec["hull_boxes"]["drum"]
    hulls += [hk.box_pts(*fb, tz - 0.3, tz), obs_circle(dr_[:2], dr_[2], tz - 0.3, tz)]
    obs_annex_roof(E, spec, hulls)
    obs_tower(E, spec, hulls, junk)
    obs_stair(E, spec, hulls)
    obs_dome(E, spec, hulls)
    # inside: one empty room in the base
    F0, CEIL = spec["floor"], spec["ceiling"]
    obs_poly(I, inner, F0, "Timber", up=True)
    obs_poly(I, inner, CEIL, "Plaster", up=False)
    ab = spec["hull_boxes"]["annex"]
    hulls += [hk.box_pts(*fb, F0 - 0.3, F0), obs_circle(dr_[:2], dr_[2], F0 - 0.3, F0), hk.box_pts(*ab, F0 - 0.3, F0)]
    return E, I, hulls


# ---------------------------------------------------------------------------------------------
# townhouse_temple (house #16, GuildsMeetingHall): a classical hall with a temple front. A plain ashlar block (plinth,
# string course) under a deep entablature swept right round it, stepping forward over a row of free-standing giant
# columns on the front (moulded pedestals, attic bases, fluted shafts, Corinthian capitals); pediments with raking
# cornices on the front (its tympanum over the columns) and the back (in the wall plane), a slate gable roof between
# them, ridge front to back. On the front: a round-arched doorway (jamb pilasters, imposts, archivolt, keystone) into
# a deep vaulted passage closed at its end by two panelled leaves under a fixed sunburst lunette; blind round-headed
# niches in surrounds; upper windows with architraves, sills and cornice caps; a sunk panel with a coat of arms over
# the door. One empty shell inside.
# ---------------------------------------------------------------------------------------------
def temple_profile(k):
    """gothic_kit's entablature profile squashed to k times its height."""
    return [[(u, v * k) for u, v in run] for run in gk.entablature_profile()]


def temple_pediment(spec):
    """(bottom line of the raking cornice [(x, z), ...], slope angle, top of the slates as a function of x)."""
    W = spec["width"]
    en, pd, rf = spec["entablature"], spec["pediment"], spec["roof"]
    zt = en["z"] + en["h"]
    ce = gk.CORNICE_OUT + en["out"]["side"]                  # the cornice's outer edge past the side walls
    line = [(-ce, zt), (W / 2, pd["apex"]), (W + ce, zt)]
    th = math.atan2(pd["apex"] - zt, W / 2 + ce)
    lift = (0.30 * pd["s"] + rf["above"]) / math.cos(th)     # raking cornice top + a little: where the slates lie

    def top(x):
        return zt + (min(x, W - x) + ce) * math.tan(th) + lift
    return line, th, top


def temple_columns(E, spec, hulls):
    cl = spec["columns"]
    yc, ped = cl["y"], cl["pedestal"]
    zt = spec["entablature"]["z"]
    sb, sc = cl["r0"] / 0.18, cl["r1"] / 0.153                # attic base and capital scaled up from the kit's sizes
    for xc in cl["x"]:
        E.push(gk.translate(xc, 0.0, 0.0))
        gk.pedestal(E, "Gauged", ped["w"], ped["d"], ped["h"])
        E.pop()
        E.push(gk.translate(xc, yc, ped["h"]) @ np.diag([sb, sb, sb, 1.0]))
        hb = gk.attic_base(E, "Gauged", r=0.18, plinth=cl["plinth"] / sb) * sb
        E.pop()
        z_cap = zt - cl["cap_h"]
        hk.fluted_shaft(E, xc, yc, ped["h"] + hb, z_cap, cl["r0"], cl["r1"], "Gauged", flutes=cl["flutes"], depth=cl["flute"])
        E.push(gk.translate(xc, yc, z_cap) @ np.diag([sc, sc, sc, 1.0]))
        hc = gk.corinthian_capital(E, "Gauged", r=0.153, height=cl["cap_h"] / sc, abacus=cl["abacus"] / sc)
        print(f"TEMPLE column {xc}: base {hb:.3f}, shaft {ped['h'] + hb:.3f}..{z_cap:.3f}, capital to {z_cap + (hc or 0) * sc:.3f}")
        E.pop()
        hulls.append(hk.box_pts(xc - ped["w"] / 2, xc + ped["w"] / 2, -ped["d"], 0.0, 0.0, ped["h"]))
        hulls.append(hk.box_pts(xc - cl["r0"], xc + cl["r0"], yc - cl["r0"], 0.0, ped["h"], zt))


def temple_entablature(E, spec, hulls):
    """The entablature round the house (deep over the columns), its soffits and top; the string course and plinth."""
    W, D = spec["width"], spec["depth"]
    en = spec["entablature"]
    z, h, o = en["z"], en["h"], en["out"]
    k = h / gk.ENTABLATURE_H
    x0, x1, y0, y1 = -o["side"], W + o["side"], -o["front"], D + o["back"]
    loop = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    E.sweep([(x, y, z) for x, y in loop], temple_profile(k), "Trim", closed=True)
    for a, b, c, d in (((x0, y0), (x1, y0), (x1, 0.0), (x0, 0.0)), ((x0, 0.0), (0.0, 0.0), (0.0, D), (x0, D)),
                       ((W, 0.0), (x1, 0.0), (x1, D), (W, D)), ((x0, D), (x1, D), (x1, y1), (x0, y1))):
        hk.rect(E, (*a, z), (*b, z), (*c, z), (*d, z), "Trim", (0, 0, -1))           # soffits
    zt = z + h
    ce = gk.CORNICE_OUT
    xs = np.linspace(x0 - ce, x1 + ce, max(2, int((x1 - x0) / 1.0)) + 1)
    ys = np.linspace(y0 - ce, y1 + ce, max(2, int((y1 - y0) / 1.0)) + 1)
    P = np.stack(np.meshgrid(xs, ys, [zt], indexing="ij"), axis=-1)[:, :, 0]
    E.grid(P, "Trim", want=(0, 0, 1))
    # dentils along every side, under the corona
    for (ax, ay), (bx, by) in zip(loop, loop[1:] + loop[:1]):
        L = math.hypot(bx - ax, by - ay)
        ux, uy = (bx - ax) / L, (by - ay) / L
        nx, ny = uy, -ux                                                              # outwards
        n = int(L / 0.12)
        for i in range(n):
            s = (i + 0.5) * L / n
            if s < 0.1 or s > L - 0.1:
                continue
            cx, cy = ax + ux * s + nx * 0.075 * 1.0, ay + uy * s + ny * 0.075
            pts = [(cx + ux * dx + nx * dn, cy + uy * dx + ny * dn) for dx, dn in ((-0.03, -0.025), (0.03, -0.025), (0.03, 0.03), (-0.03, 0.03))]
            hk.rect(E, (*pts[3], z + 0.605 * k), (*pts[2], z + 0.605 * k), (*pts[2], z + 0.685 * k), (*pts[3], z + 0.685 * k), "Trim", (nx, ny, 0))
            hk.rect(E, (*pts[0], z + 0.605 * k), (*pts[1], z + 0.605 * k), (*pts[2], z + 0.605 * k), (*pts[3], z + 0.605 * k), "Trim", (0, 0, -1))
            for p, q in ((pts[0], pts[3]), (pts[1], pts[2])):
                e = (p[0] - cx, p[1] - cy)
                hk.rect(E, (*p, z + 0.605 * k), (*q, z + 0.605 * k), (*q, z + 0.685 * k), (*p, z + 0.685 * k), "Trim", (*e, 0))
    hulls.append(hk.box_pts(x0 - ce, x1 + ce, y0 - ce, y1 + ce, z, zt))
    sc = spec["string"]
    hk.band_loop(E, W, D, sc["z"][0], sc["z"][1], sc["proud"], "Trim")
    pl = spec["plinth"]
    dr = spec["door"]
    xa, xb = dr["xc"] - dr["r"] - dr["jamb"] + 0.2, dr["xc"] + dr["r"] + dr["jamb"] - 0.2     # ends inside the jamb bases
    path = [(xb, 0.0), (W, 0.0), (W, D), (0.0, D), (0.0, 0.0), (xa, 0.0)]
    E.sweep([(x, y, 0.0) for x, y in path], hk.band_profile(pl["z"], pl["proud"]), "Trim")


def temple_pediments(E, spec, hulls):
    """Front pediment (tympanum ahead of the wall, over the columns) and back pediment (in the back wall plane)."""
    W, D = spec["width"], spec["depth"]
    en, pd = spec["entablature"], spec["pediment"]
    zt = en["z"] + en["h"]
    line, th, top = temple_pediment(spec)
    m_back, _ = hk.facade_frame("back", W, D)
    for m, y in ((np.eye(4), pd["front_y"]), (m_back, 0.0)):
        E.push(m @ gk.translate(0.0, y, 0.0))
        # from just under the entablature's top: outline_face skips a strip whose top touches its foot, and both of
        # the pediment's strips end at the foot; finer strips keep the dirt bake varied across the tympanum
        fine = [(x, hk.outline_at(line, x)) for x in np.linspace(line[0][0], line[-1][0], 25)]
        hk.outline_face(E, fine, zt - 0.04, "Stone")
        gk.course(E, "Trim", line, s=pd["s"])
        E.pop()


def temple_roof(E, spec, hulls):
    W, D = spec["width"], spec["depth"]
    en, pd, rf = spec["entablature"], spec["pediment"], spec["roof"]
    zt = en["z"] + en["h"]
    line, th, top = temple_pediment(spec)
    xe = -(gk.CORNICE_OUT + en["out"]["side"] + rf["eave"])
    yf, yb = pd["front_y"] - rf["front"], D + rf["back"]
    ze, zr, t = top(xe), top(W / 2), rf["thick"]
    mat = rf["mat"]
    for a, b, c, d, seed in (((xe, yf, ze), (xe, yb, ze), (W / 2, yb, zr), (W / 2, yf, zr), 61),
                             ((W - xe, yb, ze), (W - xe, yf, ze), (W / 2, yf, zr), (W / 2, yb, zr), 62)):
        gk.tile_facet(E, mat, a, b, c, d, pitch=rf["pitch"], step=rf["step"], seed=seed)
    for xa in (xe, W - xe):
        nx = -1.0 if xa < W / 2 else 1.0
        hk.rect(E, (xa, yf, ze - t), (W / 2, yf, zr - t), (W / 2, yb, zr - t), (xa, yb, ze - t), mat, (0.3 * nx, 0, -1))   # underside
        hk.rect(E, (xa, yf, ze - t), (xa, yb, ze - t), (xa, yb, ze + rf["step"]), (xa, yf, ze + rf["step"]), mat, (nx, 0, 0))   # eave edge
        for y, ny in ((yf, -1.0), (yb, 1.0)):                                                 # verge edges
            hk.rect(E, (xa, y, ze - t), (W / 2, y, zr - t), (W / 2, y, zr + rf["step"]), (xa, y, ze + rf["step"]), mat, (0, ny, 0))
        # a plain frieze (blocking) on the side, from the cornice top up under the slates
        xf_ = (gk.CORNICE_OUT + en["out"]["side"] - rf["fascia_in"]) * nx + (0.0 if nx < 0 else W)
        hk.rect(E, (xf_, pd["front_y"], zt), (xf_, D, zt), (xf_, D, top(xf_) - 0.02), (xf_, pd["front_y"], top(xf_) - 0.02), "Trim", (nx, 0, 0))
    rc = rf["ridge_cap"]
    hk.block(E, W / 2 - rc[0], W / 2 + rc[0], yf - 0.01, yb + 0.01, zr - rc[0], zr + rc[1], mat, faces="xXyYZ")
    hulls.append([(x, y, z) for y in (yf, yb) for x, z in ((xe, ze), (W / 2, zr + rc[1]), (W - xe, ze), (xe, zt), (W - xe, zt))])


def temple_niche(E, xc, ns):
    """A blind round-headed niche (front wall coordinates; the wall face is cut with its rectangle)."""
    r, z0, zs, dp = ns["r"], ns["z0"], ns["spring"], ns["depth"]
    x0, x1 = xc - r, xc + r
    fw, fp = ns["frame"], ns["proud"]
    hk.arch_spandrels(E, xc, zs, r, x0, x1, zs + r, 0.0, "Stone")
    hk.reveal(E, (x0, x1, z0, zs), -fp, dp, "Trim", sides="lr")
    hk.reveal(E, (x0, x1, z0, zs), 0.0, dp, "Trim", sides="b")
    hk.arch_intrados(E, xc, zs, r, -fp, dp, "Trim")
    hk.rect(E, (x0, dp, z0), (x1, dp, z0), (x1, dp, zs), (x0, dp, zs), "Trim", (0, -1, 0))
    E.fan([(x, dp, z) for x, z in hk.arc_pts(xc, zs, r, n=24)], "Trim", (0, -1, 0))
    hk.block(E, x0 - fw, x0, -fp, 0.0, z0, zs, "Trim", faces="xyZ")
    hk.block(E, x1, x1 + fw, -fp, 0.0, z0, zs, "Trim", faces="XyZ")
    hk.arch_ring(E, xc, zs, r, r + fw, -fp, "Trim")
    sl = ns["sill"]
    hk.block(E, x0 - fw - sl["ext"], x1 + fw + sl["ext"], -sl["proud"], 0.0, sl["z0"], z0, "Trim", faces="xXyzZ")


def temple_window(E, I, xc, ws, t):
    """An upper window (front wall coordinates): sash in the reveal, architrave, sill, frieze and cornice cap."""
    x0, x1 = xc - ws["w"] / 2, xc + ws["w"] / 2
    z0, z1 = ws["z"]
    rec = ws["rec"]
    hk.sash_window(E, x0, x1, z0, z1, "Metal", "Glass", ws["cols"], ws["rows"], y=rec, depth=0.08, meeting=False)
    hk.reveal(E, (x0, x1, z0, z1), 0.0, rec, "Stone", sides="lrt")
    hk.reveal(I, (x0, x1, z0, z1), rec, t, "Plaster")
    sl = ws["sill"]
    fw, fp = ws["frame"], ws["proud"]
    hk.sill(E, x0 - fw - sl["ext"], x1 + fw + sl["ext"], z0, "Trim", h=sl["h"], proud=sl["proud"], back=rec)
    chain = [q for run in gk.frame_profile(fw, fp) for q in run]
    hk.frame_run(E, x0, x1, z0, z1, [q for k, q in enumerate(chain) if k == 0 or q != chain[k - 1]], "Trim")
    cp = ws["cap"]
    za = z1 + fw
    hk.block(E, x0 - fw, x1 + fw, -fp * 0.8, 0.0, za, za + cp["frieze"], "Trim", faces="xXyZ")
    zc = za + cp["frieze"]
    h = cp["z1"] - zc
    p = cp["proud"]
    prof = [(0.0, 0.0), (p * 0.45, 0.0), (p * 0.45, h * 0.2), (p * 0.75, h * 0.45), (p, h * 0.6), (p, h), (0.0, h)]
    hk.moulding_run(E, x0 - fw - cp["ext"], x1 + fw + cp["ext"], zc, prof, "Trim")


def temple_panel(E, ps):
    """The sunk panel over the door with a coat of arms in low relief (front wall coordinates; face cut with it)."""
    x0, x1, z0, z1 = ps["x"][0], ps["x"][1], ps["z"][0], ps["z"][1]
    sk = ps["sunk"]
    hk.reveal(E, (x0, x1, z0, z1), 0.0, sk, "Trim")
    hk.flat_face(E, x0, x1, z0, z1, "Trim", y=sk, cell=0.6)
    fw, fp = ps["frame"], ps["proud"]
    E.sweep([(x0, 0.0, z0), (x0, 0.0, z1), (x1, 0.0, z1), (x1, 0.0, z0)], gk.frame_profile(fw, fp), "Trim", b=(0, -1, 0), side=-1, closed=True)
    cx, cz = ps["arms"]
    y = sk
    # oval wreath behind the shield
    n = 40
    outer = [(cx + 0.66 * math.cos(a), cz + 0.70 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)]
    inner = [(cx + 0.55 * math.cos(a), cz + 0.59 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)]
    hk.ring_plate(E, outer, inner, y - 0.05, y, "Trim")
    # mantling: a scrolled leaf either side, out from the wreath
    for sx in (-1.0, 1.0):
        pts = []
        for a in np.linspace(0.0, math.pi, 14):
            rr = 0.32 + 0.06 * math.sin(4 * a)
            pts.append((cx + sx * (0.95 + rr * math.sin(a) * 1.2), cz - 0.05 + rr * math.cos(a) * 1.1))
        pts += [(cx + sx * 0.62, cz - 0.30), (cx + sx * 0.66, cz + 0.05), (cx + sx * 0.62, cz + 0.35)]
        if sx > 0:
            pts = pts[::-1]
        c0 = (cx + sx * 0.95, cz - 0.05)
        out = sorted(pts, key=lambda p: math.atan2(p[1] - c0[1], p[0] - c0[0]))
        hk.ring_plate(E, out, None, y - 0.06, y, "Trim")
    # the shield, quartered by a raised cross
    sw, st, sm, sb = 0.40, cz + 0.45, cz - 0.1, cz - 0.52
    shield = [(cx, sb)]
    for a in np.linspace(-math.pi / 2, 0.0, 7)[1:]:
        shield.append((cx + sw * math.cos(a), sm + (sm - sb) * math.sin(a)))
    shield += [(cx + sw, st), (cx - sw, st)]
    for a in np.linspace(math.pi, 1.5 * math.pi, 7)[:-1]:
        shield.append((cx + sw * math.cos(a), sm + (sm - sb) * math.sin(a)))
    hk.ring_plate(E, shield, None, y - 0.10, y, "Dial")
    hk.block(E, cx - 0.025, cx + 0.025, y - 0.13, y - 0.10, sb + 0.08, st - 0.04, "Trim", faces="xXyzZ")
    hk.block(E, cx - sw + 0.04, cx + sw - 0.04, y - 0.13, y - 0.10, cz + 0.06, cz + 0.11, "Trim", faces="xXyzZ")
    # a crown over the shield: a band, five points with balls
    hk.block(E, cx - 0.30, cx + 0.30, y - 0.12, y, st + 0.02, st + 0.12, "Trim", faces="xXyzZ")
    for i in range(5):
        px = cx - 0.26 + 0.13 * i
        hz = 0.16 if i in (0, 4) else (0.26 if i == 2 else 0.2)
        hk.block(E, px - 0.03, px + 0.03, y - 0.10, y, st + 0.12, st + 0.12 + hz, "Trim", faces="xXyZ")
        E.push(gk.translate(px, y - 0.05, st + 0.12 + hz + 0.035))
        gk.ball(E, "Trim", 0.04)
        E.pop()


def temple_door(E, I, spec, t, hulls):
    """The arched doorway and its vaulted passage (front wall coordinates). Returns the hole cut through the wall."""
    dr = spec["door"]
    xc, r, zs, dp = dr["xc"], dr["r"], dr["spring"], dr["depth"]
    x0, x1 = xc - r, xc + r
    F0 = spec["floor"]
    lt = dr["leaf_t"]
    ye = dp + lt                                                        # the passage ends behind the leaves
    jw, jp = dr["jamb"], dr["jamb_proud"]
    ip = dr["impost"]
    rw, rp = dr["ring"], dr["ring_proud"]
    hk.arch_spandrels(E, xc, zs, r, x0, x1, zs + r, 0.0, "Stone")
    hk.reveal(E, (x0, x1, 0.0, zs), -jp, ye, "Stone", sides="lr")
    hk.reveal(E, (x0, x1, 0.0, spec["plinth"]["z"]), -jp - 0.09, -jp, "Trim", sides="lr")          # the jamb bases' inner sides
    hk.reveal(E, (x0, x1, dr["impost"]["z"][0], dr["impost"]["z"][1]), -dr["impost"]["proud"], -jp, "Trim", sides="lr")
    hk.arch_intrados(E, xc, zs, r, -rp, ye, "Stone")
    hk.rect(E, (x0, -jp - 0.09, 0.0), (x1, -jp - 0.09, 0.0), (x1, ye, 0.0), (x0, ye, 0.0), "Gauged", (0, 0, 1))      # passage floor
    pz = spec["plinth"]["z"]
    for a, b, f in ((x0 - jw, x0, "xy"), (x1, x1 + jw, "Xy")):
        hk.block(E, a, b, -jp, 0.0, pz, ip["z"][0], "Trim", faces=f)                                    # jamb pilasters
        ext = 0.09
        hk.block(E, a - ext if f == "xy" else a, b if f == "xy" else b + ext, -jp - ext, 0.0, 0.0, pz, "Trim", faces=f + "Z")   # bases
        e2 = ip["ext"]
        hk.block(E, a - e2 if f == "xy" else a, b if f == "xy" else b + e2, -ip["proud"], 0.0, ip["z"][0], ip["z"][1], "Trim",
                 faces="xyzZ" if f == "xy" else "XyzZ")                                              # imposts
    hk.arch_ring(E, xc, zs, r, r + rw, -rp, "Trim")
    ks = dr["key"]
    hk.block(E, xc - ks["w"] / 2, xc + ks["w"] / 2, -ks["proud"], 0.0, zs + r - 0.12, ks["z1"], "Trim", faces="xXyzZ")
    # the passage's sides and lid seen from the room, its end round the lunette
    pw = dr["wall"]
    lid = zs + r + 0.3
    hk.rect(I, (x0 - pw, t, F0), (x0 - pw, ye, F0), (x0 - pw, ye, lid), (x0 - pw, t, lid), "Plaster", (-1, 0, 0))
    hk.rect(I, (x1 + pw, t, F0), (x1 + pw, ye, F0), (x1 + pw, ye, lid), (x1 + pw, t, lid), "Plaster", (1, 0, 0))
    hk.rect(I, (x0 - pw, t, lid), (x1 + pw, t, lid), (x1 + pw, ye, lid), (x0 - pw, ye, lid), "Plaster", (0, 0, 1))
    hk.rect(I, (x0 - pw, ye, F0), (x0, ye, F0), (x0, ye, zs), (x0 - pw, ye, zs), "Plaster", (0, 1, 0))
    hk.rect(I, (x1, ye, F0), (x1 + pw, ye, F0), (x1 + pw, ye, zs), (x1, ye, zs), "Plaster", (0, 1, 0))
    q = hk.arc_pts(xc, zs, r, n=24)
    E.fan([(x1 + pw, ye, zs)] + [(x, ye, z) for x, z in q[:13]] + [(xc, ye, lid)], "Plaster", (0, 1, 0), hub=(x1 + pw, ye, lid))
    E.fan([(xc, ye, lid)] + [(x, ye, z) for x, z in q[12:]] + [(x0 - pw, ye, zs)], "Plaster", (0, 1, 0), hub=(x0 - pw, ye, lid))
    # the fixed lunette: boards both sides, a transom rail, a sunburst of ribs round a half hub
    arc = hk.arc_pts(xc, zs, r - 0.005, n=24)
    E.fan([(x, dp, z) for x, z in arc], "Door", (0, -1, 0))
    E.fan([(x, ye, z) for x, z in arc], "Door", (0, 1, 0))
    hk.block(E, x0, x1, dp - 0.04, ye, zs - 0.08, zs + 0.04, "Door", faces="yYzZ")
    E.fan([(x, dp - 0.04, z) for x, z in hk.arc_pts(xc, zs + 0.04, 0.26, n=12)], "Door", (0, -1, 0))
    for k in range(dr["spokes"]):
        a = math.pi * (k + 0.5) / dr["spokes"]
        p0 = (xc + 0.26 * math.cos(a), zs + 0.04 + 0.26 * math.sin(a))
        p1 = (xc + (r - 0.08) * math.cos(a), zs + (r - 0.08) * math.sin(a))
        gk.bar(E, "Door", p0, p1, 0.05, dp, dp - 0.035)
    for k in range(25):
        a0, a1 = math.pi * k / 25, math.pi * (k + 1) / 25
        gk.bar(E, "Door", (xc + (r - 0.06) * math.cos(a0), zs + (r - 0.06) * math.sin(a0)),
               (xc + (r - 0.06) * math.cos(a1), zs + (r - 0.06) * math.sin(a1)), 0.1, dp, dp - 0.035)
    # two panelled leaves, hinged at the jambs, meeting in the middle
    w, h = r - 0.005, zs - 0.08 - F0 - 0.005
    for left in (True, False):
        def make(B, w=w, h=h):
            hk.panel_leaf(B, w, h, "Door", t=lt, cols=dr["cols"], rows=dr["rows"])
        separate_leaf(E, x0 + 0.005 if left else x1 - 0.005, left, w, h, dp, F0, lt, make, seed=31 + len(DOORS))
    Z1 = spec["entablature"]["z"]
    hulls += [xf(E, h) for h in (hk.box_pts(-0.2, x0, -0.2, t, 0.0, Z1), hk.box_pts(x1, spec["width"] + 0.2, -0.2, t, 0.0, Z1),
                                 hk.box_pts(x0, x1, -0.2, t, zs + r, Z1),
                                 hk.box_pts(x0 - pw, x0, t, ye, 0.0, lid), hk.box_pts(x1, x1 + pw, t, ye, 0.0, lid),
                                 hk.box_pts(x0, x1, t, ye, zs + r, lid))]
    return (x0, x1, 0.0, zs + r)


def temple_walls(E, I, spec, hulls):
    W, D, t = spec["width"], spec["depth"], spec["wall"]
    Z1 = spec["entablature"]["z"]
    F0, CEIL = spec["floor"], spec["ceiling"]
    for side in ("front", "right", "back", "left"):
        m, L = hk.facade_frame(side, W, D)
        E.push(m)
        I.push(m)
        face_holes, through = [], []
        if side == "front":
            ns = spec["niches"]
            for xc in ns["x"]:
                face_holes.append((xc - ns["r"], xc + ns["r"], ns["z0"], ns["spring"] + ns["r"]))
                temple_niche(E, xc, ns)
            ws = spec["windows"]
            for xc in ws["x"]:
                through.append((xc - ws["w"] / 2, xc + ws["w"] / 2, ws["z"][0], ws["z"][1]))
                temple_window(E, I, xc, ws, t)
            ps = spec["panel"]
            face_holes.append((ps["x"][0], ps["x"][1], ps["z"][0], ps["z"][1]))
            temple_panel(E, ps)
            through.append(temple_door(E, I, spec, t, hulls))
        else:
            hulls.append(xf(E, hk.box_pts(-0.2, L + 0.2, -0.2, t, 0.0, Z1)))
        hk.flat_face(E, 0.0, L, 0.0, Z1, "Stone", holes=face_holes + through, cell=0.6)
        hk.wall_core(E, L, 0.0, Z1, t, holes=through)
        hk.flat_face(I, 0.0, L, F0, CEIL, "Plaster", holes=through, y=t, inward=True)
        E.pop()
        I.pop()


def build_townhouse_temple(spec):
    E, I = hk.Builder(hk.MATERIALS, seed=11), hk.Builder(hk.MATERIALS, seed=12)
    hulls = []
    temple_walls(E, I, spec, hulls)
    temple_columns(E, spec, hulls)
    temple_entablature(E, spec, hulls)
    temple_pediments(E, spec, hulls)
    temple_roof(E, spec, hulls)
    W, D, t = spec["width"], spec["depth"], spec["wall"]
    F0, CEIL = spec["floor"], spec["ceiling"]
    hk.rect(I, (t, t, F0), (W - t, t, F0), (W - t, D - t, F0), (t, D - t, F0), "Timber", (0, 0, 1))
    hk.rect(I, (t, t, CEIL), (W - t, t, CEIL), (W - t, D - t, CEIL), (t, D - t, CEIL), "Plaster", (0, 0, -1))
    hulls.append(hk.box_pts(t, W - t, t, D - t, F0 - 0.3, F0))
    return E, I, hulls


def audit_setup_temple(spec):
    """Outside eyes only: the square (into the door passage, the windows, between the columns), both sides, the back,
    high up and above. Planes inside the room (clear of the open door passage), in the attic, in the side wall cores."""
    W, D, t = spec["width"], spec["depth"], spec["wall"]
    F0, CEIL = spec["floor"], spec["ceiling"]
    dr = spec["door"]
    zt = spec["entablature"]["z"] + spec["entablature"]["h"]
    xc, r = dr["xc"], dr["r"]
    ye = dr["depth"] + dr["leaf_t"]
    street = [("square door", (xc, -8.0, 1.7)), ("square door low", (xc + 0.5, -3.0, 0.4)), ("passage", (xc - 0.6, 1.2, 1.7)),
              ("passage mouth", (xc + 0.8, -0.5, 2.5)), ("porch left", (2.3, -0.9, 1.7)), ("porch right", (W - 2.3, -0.9, 1.7)),
              ("square left", (1.0, -7.0, 1.7)), ("square right", (W - 1.0, -7.0, 1.7)), ("square low left", (-2.0, -3.0, 0.6)),
              ("square low right", (W + 2.0, -3.0, 0.6)), ("square mid", (xc - 2.0, -9.0, 7.5)), ("square top", (xc + 1.5, -10.0, 12.0)),
              ("square high", (xc, -16.0, 18.0)), ("window", (2.3, -2.0, 8.0))]
    sides = [("left", (-6.0, D / 2, 1.7)), ("left mid", (-6.0, D / 2 - 1.0, 7.0)), ("left top", (-8.0, D / 2 + 1.0, 12.0)),
             ("right", (W + 6.0, D / 2, 1.7)), ("right mid", (W + 6.0, D / 2 + 1.0, 7.0)), ("right top", (W + 8.0, D / 2 - 1.0, 12.0))]
    back = [("back", (W / 2, D + 6.0, 1.7)), ("back mid", (W / 2 - 1.0, D + 6.0, 7.0)), ("back top", (W / 2 + 1.0, D + 8.0, 13.0))]
    above = [("above", (W / 2 + 0.5, D / 2 - 0.5, 24.0)), ("above front", (W / 2, -8.0, 20.0)), ("above left", (-7.0, D / 2, 19.0)),
             ("above back", (W / 2, D + 7.0, 19.0)), ("eave left", (-2.0, D / 2, zt + 0.4)), ("eave right", (W + 2.0, D / 2, zt + 0.4))]
    outside = street + sides + back + above
    a, b = t + 0.05, W - t - 0.05
    return [("room left", (2.6, 0.0, 0.0), (0, 1, 0), (t + 0.05, D - t - 0.05, F0 + 0.05, CEIL - 0.05), 0.07, outside),
            ("room right", (W - 2.6, 0.0, 0.0), (0, 1, 0), (t + 0.05, D - t - 0.05, F0 + 0.05, CEIL - 0.05), 0.07, outside),
            ("room behind door", (0.0, ye + 0.4, 0.0), (1, 0, 0), (a, b, F0 + 0.05, CEIL - 0.05), 0.07, outside),
            ("room back", (0.0, D - t - 0.3, 0.0), (1, 0, 0), (a, b, F0 + 0.05, CEIL - 0.05), 0.07, outside),
            ("room front left", (0.0, t + 0.3, 0.0), (1, 0, 0), (a, xc - r - dr["wall"] - 0.05, F0 + 0.05, CEIL - 0.05), 0.07, outside),
            ("room front right", (0.0, t + 0.3, 0.0), (1, 0, 0), (xc + r + dr["wall"] + 0.05, b, F0 + 0.05, CEIL - 0.05), 0.07, outside),
            ("room front top", (0.0, t + 0.3, 0.0), (1, 0, 0), (a, b, dr["spring"] + r + 0.35, CEIL - 0.05), 0.07, outside),
            ("attic", (0.0, D / 2, 0.0), (1, 0, 0), (1.0, W - 1.0, zt + 0.05, zt + 0.9), 0.06, outside),
            ("attic front", (0.0, spec["pediment"]["front_y"] + 0.3, 0.0), (1, 0, 0), (1.0, W - 1.0, zt + 0.05, zt + 0.9), 0.06, outside),
            ("left core", (t / 2, 0.0, 0.0), (0, 1, 0), (0.05, D - 0.05, 0.05, spec["entablature"]["z"] - 0.05), 0.07, outside),
            ("back core", (0.0, D - t / 2, 0.0), (1, 0, 0), (0.05, W - 0.05, 0.05, spec["entablature"]["z"] - 0.05), 0.07, outside)]


def shots_temple(spec):
    W, D = spec["width"], spec["depth"]
    H = spec["pediment"]["apex"]
    xc = spec["door"]["xc"]
    return [("iso", (W + 16.0, -22.0, 16.0), (W / 2, D / 2, H / 2), 30, 1400, 1400),
            ("iso_left", (-16.0, -20.0, 14.0), (W / 2, D / 2, H / 2), 30, 1400, 1400),
            ("front_eye", (xc - 2.0, -16.0, 1.7), (xc, 0.0, 7.0), 18, 1400, 1400),
            ("door_close", (xc + 0.8, -6.0, 1.6), (xc, 1.5, 2.6), 24, 1200, 1200),
            ("column_close", (2.2, -3.5, 9.0), (0.7, -0.5, 10.2), 24, 1200, 1200),
            ("panel_close", (xc, -5.0, 8.0), (xc, 0.0, 8.1), 24, 1200, 1200),
            ("roof", (W + 6.0, -7.0, H + 7.0), (W / 2, D / 2, H - 2.0), 28, 1400, 1000),
            ("back", (W / 2 - 5.0, D + 22.0, 7.0), (W / 2, D / 2, H / 2), 32, 1300, 1400)]


# ---------------------------------------------------------------------------------------------
# townhouse_library (house #20, ScholarsCornerLibrary): a two-storey stone block whose every side is mostly glass:
# big shopfront bays (dark timber frames, stallriser panels, multi-pane casements, posts, a fascia board over each
# bay) between stone piers, a stone string course with consoles on the piers, the upper storey a little proud of the
# ground storey, a cornice and a hipped slate roof with a flat top. A round turret replaces the front-right corner: its
# wall runs on round past the roof (bands, small windows, an arched slit), up to a cornice and a ribbed metal onion
# dome with a spike finial. Walls are plan loops (obs_loop: corners and the turret arc); roof, string course and
# cornice are built straight through the turret and cut away inside it (hk.clip_cylinder). One empty shell inside.
# ---------------------------------------------------------------------------------------------
def lib_segments(lp):
    """obs_loop for a wall loop, plus per segment its side name (the straight walls named in the spec: a corner's
    "side" names the segment starting at it, an arc's "side" the straight segment after its last point) and whether it
    lies on the arc."""
    wins = lp.get("windows", [])
    pts, tops, arcs = obs_loop(lp["loop"], wins)
    n = len(pts)
    side, on_arc = [None] * n, [False] * n
    cnt = 0
    for k, en in enumerate(lp["loop"]):
        c = len(obs_loop(lp["loop"][:k + 1], wins)[0])
        if "p" in en:
            side[cnt] = en.get("side")
        else:
            for i in range(cnt, c):
                on_arc[i] = True
            if not en.get("full"):
                on_arc[c - 1] = False
                side[c - 1] = en.get("side")
        cnt = c
    return pts, tops, arcs, side, on_arc


def lib_u(p0, d, a):
    """Distance along a straight segment (start p0, unit direction d) of the point of its line at house coordinate a
    (x for a segment along x, y for one along y)."""
    q = np.array([a, p0[1]]) if abs(d[0]) > abs(d[1]) else np.array([p0[0], a])
    return float(np.dot(q - p0, d))


def lib_door(E, ua, ub, st, dr):
    """The shop door in a bay item (wall coordinates): reveals from the frame plane back to the leaf, a transom bar,
    a glazed transom light and a glazed leaf (glazed_leaf, DOORS) at leaf_y."""
    rec, dep, z0, zf = st["rec"], st["depth"], st["z0"], st["zf"]
    H, bar, ly, lt = dr["h"], dr["bar"], dr["leaf_y"], dr["leaf_t"]
    hk.reveal(E, (ua, ub, z0, H), rec, ly, "Door", sides="lr")
    hk.block(E, ua, ub, rec, ly + lt, H, H + bar, "Door", faces="yz")
    hk.sash_window(E, ua, ub, H + bar, zf, "Metal", "Glass", dr["transom"][0], dr["transom"][1], y=rec, depth=dep, fw=0.05, meeting=False)
    hk.block(E, ua, ub, rec, ly, z0 - 0.04, z0, "Trim", faces="Z")              # the threshold in the recess
    w, h = ub - ua - 0.01, H - z0 - 0.005
    left = dr.get("hinge", "left") == "left"

    def make(B):
        hk.glazed_leaf(B, w, h, "Door", "Glass", "Metal", t=lt, frame=dr["frame"], light=tuple(dr["light"]), grid=tuple(dr["grid"]),
                       panel_z=tuple(dr["panel_z"]))
        kx = w - 0.1 if left else 0.1                                            # a knob on the latch side
        hk.block(B, kx - 0.03, kx + 0.03, -0.05, 0.0, dr["knob"] - 0.03, dr["knob"] + 0.03, "Brass", faces="xXyzZ")
    separate_leaf(E, ua + 0.005 if left else ub - 0.005, left, w, h, ly, z0, lt, make, seed=31 + len(DOORS))


def lib_bay(E, I, st, items, holes, u0, u1, t, wall_mat, door):
    """One shopfront bay (wall coordinates) from u0 to u1: reveals round its holes (the bay minus its stone piers),
    the fascia board over the whole bay, and its items: "win" (a casement, `c` columns, with a stallriser panel under
    it on the ground storey), "pair" (two casements side by side), "post" (a dark timber post), "door", "pier"."""
    rec, dep, z0, zf, f1, fp, pz = st["rec"], st["depth"], st["z0"], st["zf"], st["fascia"], st["fproud"], st["panel"]
    for ha, hb, hz0, hz1 in holes:
        hk.reveal(E, (ha, hb, hz0, hz1), 0.0, rec, wall_mat, sides="lr")
        hk.reveal(E, (ha, hb, hz0, hz1), 0.0, rec, "Door", sides="t")
        if hz0 > 0.01:
            hk.reveal(E, (ha, hb, hz0, hz1), 0.0, rec, "Trim", sides="b")
        hk.reveal(I, (ha, hb, hz0, hz1), rec + dep, t, "Plaster")
    hk.block(E, u0, u1, -fp, 0.0, zf, f1, "Door", faces="xXyzZ")
    for ua, ub, it in items:
        k = it["k"]
        if k == "pier":
            continue
        if k == "post":
            hk.block(E, ua, ub, rec - st["post"], rec + dep, z0, zf, "Door", faces="xXyY")
            continue
        if k == "door":
            lib_door(E, ua, ub, st, door)
            continue
        zw = z0 + pz
        if pz > 0.0:                                                             # stallriser with a raised frame
            hk.block(E, ua, ub, rec, rec + dep, z0, zw, "Door", faces="yYZ")
            m, s = 0.09, 0.035
            for a, b, c, d in ((ua + m, ub - m, z0 + m, z0 + m + s), (ua + m, ub - m, zw - m - s, zw - m),
                               (ua + m, ua + m + s, z0 + m + s, zw - m - s), (ub - m - s, ub - m, z0 + m + s, zw - m - s)):
                hk.block(E, a, b, rec - 0.018, rec, c, d, "Door", faces="xXyzZ")
        rows = it.get("r", st["rows"])
        if k == "win":
            hk.sash_window(E, ua, ub, zw, zf, "Metal", "Glass", it["c"], rows, y=rec, depth=dep, fw=st["fw"], meeting=False)
        else:
            um = (ua + ub) / 2
            for a, b in ((ua, um), (um, ub)):
                hk.sash_window(E, a, b, zw, zf, "Metal", "Glass", it["c"] // 2, rows, y=rec, depth=dep, fw=st["fw"], meeting=False)


def lib_window(E, J, u, w, t):
    """A small turret window (wall coordinates) centred at u: rectangular (z [z0, z1], half width r, a casement of
    cols x rows panes at rec, stone reveals) or round-headed ("arch": r, z0, zs; a stone surround, two-sided glass)."""
    rec = w["rec"]
    if w.get("arch"):
        r, z0, zs = w["r"], w["z0"], w["zs"]
        hk.arched_opening(E, J, u, z0, zs, r, t, rec, w.get("mat", "Brick"), trim="Trim", ring_w=w["ring"], proud=w["proud"],
                          sill_h=w["sill"], inner_from=rec)
        arched_glass(E, u, z0, zs, r, rec)
        return
    x0, x1, (z0, z1) = u - w["r"], u + w["r"], w["z"]
    hk.reveal(E, (x0, x1, z0, z1), 0.0, rec, "Trim")
    hk.sash_window(E, x0, x1, z0, z1, "Metal", "Glass", w["cols"], w["rows"], y=rec, depth=0.05, fw=0.05, meeting=False)
    hk.reveal(J, (x0, x1, z0, z1), rec + 0.05, t, "Plaster")


def lib_walls(E, I, spec, key, hulls, junk):
    """One wall loop (spec["loops"][key]: loop, t, z0, mat, arc_mat, optional storey, inner [z0, z1], windows, hull):
    per segment its outer face, core, top and inner face, with the storey's bays on the named straight walls (from
    spec["bays"][storey][side]: openings {"a": [a0, a1] in house coordinates, "items": [{"a", "k", "c"}]}) and the
    windows on the arc. Returns (points, inner points)."""
    lp = spec["loops"][key]
    pts, tops, arcs, side, on_arc = lib_segments(lp)
    wins = lp.get("windows", [])
    n = len(pts)
    t, zb = lp["t"], lp["z0"]
    inner = obs_offset(pts, -t)
    holes = {i: [] for i in range(n)}
    for w in wins:
        i, u = obs_place(pts, arcs, w)
        holes[i].append((u, w))
    st = spec["storeys"].get(lp.get("storey")) if lp.get("storey") else None
    bays = spec["bays"].get(lp.get("storey"), {}) if st else {}
    door_seg = None
    J = I if "inner" in lp else junk
    for i in range(n):
        p0, p1 = pts[i], pts[(i + 1) % n]
        m, L = gk.wall_frame(p0, p1)
        d = (p1 - p0) / L
        top = tops[i]
        mat = lp["arc_mat"] if on_arc[i] else lp["mat"]
        cut, icut, ops = [], [], []
        for op in bays.get(side[i], []) if side[i] else []:
            u0, u1 = sorted(lib_u(p0, d, a) for a in op["a"])
            items = sorted([tuple(sorted(lib_u(p0, d, a) for a in it["a"])) + (it,) for it in op["items"]], key=lambda q: q[0])
            hs, cur = [], u0
            for ua, ub, it in items:                                            # the bay minus its stone piers
                if it["k"] == "pier":
                    if ua > cur + 1e-6:
                        hs.append((cur, ua, st["z0"], st["zf"]))
                    cur = ub
            if u1 > cur + 1e-6:
                hs.append((cur, u1, st["z0"], st["zf"]))
            cut += hs
            icut += hs
            ops.append((u0, u1, items, hs))
            if any(it["k"] == "door" for _, _, it in items):
                door_seg = i
                dz = spec["door"]["h"]
                dts = [(ua, ub) for ua, ub, it in items if it["k"] == "door"]
                hulls += [xf(E, hk.box_pts(0.0, dts[0][0], 0.0, t, zb, top)), xf(E, hk.box_pts(dts[0][1], L, 0.0, t, zb, top)),
                          xf(E, hk.box_pts(dts[0][0], dts[0][1], 0.0, t, dz, top))]
        for u, w in holes[i]:
            h = (u - w["r"], u + w["r"], w["z0"], w["zs"] + w["r"]) if w.get("arch") else (u - w["r"], u + w["r"], *w["z"])
            cut.append(h)
            icut.append(h)
        E.push(m)
        I.push(m)
        junk.push(m)
        hk.flat_face(E, 0.0, L, zb, top, mat, holes=cut, cell=0.6)
        hk.wall_core(E, L, zb, top, t, holes=cut)
        xa, xb = (float(np.dot(q - p0, d)) for q in (inner[i], inner[(i + 1) % n]))
        hk.rect(E, (0.0, 0.0, top), (L, 0.0, top), (xb, t, top), (xa, t, top), mat, (0, 0, 1))
        if "inner" in lp:
            hk.flat_face(I, xa, xb, lp["inner"][0], lp["inner"][1], "Plaster", holes=icut, y=t, inward=True)
        for u0, u1, items, hs in ops:
            lib_bay(E, J, st, items, hs, u0, u1, t, mat, spec.get("door"))
        for u, w in holes[i]:
            lib_window(E, J, u, w, t)
        E.pop()
        I.pop()
        junk.pop()
    mode = lp.get("hull", 3.0)
    if mode == "solid":
        hulls.append([(float(p[0]), float(p[1]), z) for p in pts for z in (zb, max(tops))])
    elif mode != "none":
        hulls += obs_chunks(pts, inner, zb, tops, mode, True, skip=() if door_seg is None else (door_seg,))
    return pts, inner


def lib_consoles(E, spec):
    """Stone consoles under the string course: clasping blocks round the block's corners (corner_block) and corbels on
    the stone piers between the bays (spec "consoles": {"profile" [(z, out), ...], "a", "corners" [[x, y, sx, sy]],
    "piers" [[side, a0, a1]] in house coordinates of the ground loop's straight walls})."""
    cs = spec["consoles"]
    prof = [tuple(p) for p in cs["profile"]]
    for cx, cy, sx, sy in cs["corners"]:
        hk.corner_block(E, cx, cy, sx, sy, prof, cs["a"], "Trim")
    pts, _, _, side, _ = lib_segments(spec["loops"]["ground"])
    n = len(pts)
    z0 = prof[0][0]
    mp = [(0.0, 0.0)] + [(o, z - z0) for z, o in prof] + [(0.0, prof[-1][0] - z0)]
    for sd, a0, a1 in cs["piers"]:
        i = side.index(sd)
        p0, p1 = pts[i], pts[(i + 1) % n]
        m, L = gk.wall_frame(p0, p1)
        d = (p1 - p0) / L
        u0, u1 = sorted((lib_u(p0, d, a0), lib_u(p0, d, a1)))
        E.push(m)
        hk.moulding_run(E, u0, u1, z0, mp, "Trim")
        E.pop()


def lib_bands(S, spec):
    """String course and cornice (S, cut round the turret afterwards): swept along each loop's straight walls from the
    turret round to the turret, carried `run_in` on into the turret at both ends. spec "sweeps": [{"loop", "z",
    "profile" [(out, up), ...] from the wall at the foot round to the wall at the top, "mat"}]."""
    for sw in spec["sweeps"]:
        pts, _, _, side, on_arc = lib_segments(spec["loops"][sw["loop"]])
        n = len(pts)
        k0 = max(i for i in range(n) if on_arc[i]) + 1                       # the first straight point after the arc
        k1 = min(i for i in range(n) if on_arc[i])                            # the arc's first point
        idx = [(k0 + j) % n for j in range((k1 - k0) % n + 1)]
        path = [np.array(pts[i], dtype=np.float64) for i in idx]
        ri = sw.get("run_in", 0.5)
        a = path[0] - (path[1] - path[0]) / np.linalg.norm(path[1] - path[0]) * ri
        b = path[-1] + (path[-1] - path[-2]) / np.linalg.norm(path[-1] - path[-2]) * ri
        path = [a] + path + [b]
        S.sweep([(float(p[0]), float(p[1]), sw["z"]) for p in path], [[tuple(q) for q in sw["profile"]]], sw["mat"], side=1, closed=False)


def lib_roof(R, spec, hulls):
    """The hipped slate roof with a flat top (spire_rings over the upper storey's wall rectangle), a metal curb round
    the flat top and rolls along the hips (R, cut round the turret afterwards); one hull."""
    rf = spec["roof"]
    x0, x1, y0, y1 = rf["walls"]
    rings = [tuple(q) for q in rf["rings"]]
    cs = hk.spire_rings(R, x0, x1, y0, y1, rings, "Roof", rf["soffit_z"], pitch=rf["pitch"], step=rf["step"], seed=60)
    cw, ch = rf["curb"]
    top = cs[-1]
    zt = top[0][2]
    for k in range(4):
        a, b = np.array(top[k]), np.array(top[(k + 1) % 4])
        R.sweep([tuple(a), tuple(b)], [[(-0.02, 0.0), (cw - 0.02, 0.0), (cw - 0.02, ch), (-0.02, ch)]], rf["trim_mat"], side=1, closed=False,
                ghost=(tuple(np.array(top[(k - 1) % 4])), tuple(np.array(top[(k + 2) % 4]))))
    for k in range(4):
        e, tp = np.array(cs[0][k]), np.array(cs[-1][k])
        R.tube([tuple(e + (0, 0, rf["step"] + 0.02)), tuple(tp + (0, 0, 0.02))], rf["hip_r"], rf["trim_mat"], sides=8, flat=0.6)
    hulls.append([tuple(p) for p in cs[0]] + [tuple(p) for p in cs[-1]] + [(p[0], p[1], rf["soffit_z"]) for p in cs[0]])
    return zt


def lib_turret(E, spec, hulls):
    """The turret's bands (on its outer arcs, ends closed), the cornice, the ribbed onion dome and the finial."""
    tu = spec["turret"]
    c = tu["c"]
    for b in tu["bands"]:
        a0, a1 = b["a"]
        r0, r1 = tu["r"] - 0.05, tu["r"] + b["proud"]
        z0, z1 = b["z"]
        obs_ring(E, c, r0, r1, z0, z1, "Trim", a0=a0, a1=a1, segs=max(8, int((a1 - a0) / 3)), faces="otb")
        sec = [(r0, z0), (r1, z0), (r1, z1), (r0, z1)]
        obs_section(E, c, a0, sec, "Trim", -1.0)
        obs_section(E, c, a1, sec, "Trim", 1.0)
    E.lathe([[tuple(p) for p in tu["cornice"]]], "Trim", segs=72, center=(c[0], c[1], 0.0), smooth=True)
    E.lathe([[tuple(p) for p in tu["flashing"]]], tu["trim_mat"], segs=72, center=(c[0], c[1], 0.0), smooth=True)
    prof = [tuple(p) for p in tu["dome"]]
    E.lathe([prof], tu["dome_mat"], segs=64, center=(c[0], c[1], 0.0), smooth=True)
    zb = prof[0][1]
    E.lathe([[(prof[0][0], zb), (0.001, zb)]], tu["dome_mat"], segs=32, center=(c[0], c[1], 0.0), smooth=False)   # closed underneath
    E.lathe([[tuple(p) for p in tu["cap"]]], tu["trim_mat"], segs=24, center=(c[0], c[1], 0.0), smooth=True)
    zf, top, fr = tu["finial"]
    hk.spike_finial(E, c[0], c[1], zf, top, tu["trim_mat"], r=fr)
    # meridian ribs standing just proud of the dome
    rr, out = tu["rib"]
    zs = np.linspace(prof[0][1] + 0.02, prof[-1][1], 28)
    rz = np.interp(zs, [p[1] for p in prof], [p[0] for p in prof])
    for k in range(tu["ribs"]):
        e = obs_e(360.0 * k / tu["ribs"] + tu.get("rib_phase", 0.0))
        E.tube([(c[0] + (r + out) * e[0], c[1] + (r + out) * e[1], z) for r, z in zip(rz, zs)], rr, tu["trim_mat"], sides=6)
    hulls.append(obs_circle(c, tu["r"], 0.0, prof[0][1]))
    hulls.append([(c[0] + r * math.cos(a), c[1] + r * math.sin(a), z) for r, z in prof[::3] + [prof[-1]]
                  for a in np.radians(np.arange(0.0, 360.0, 30.0))])


def build_townhouse_library(spec):
    E, I = hk.Builder(hk.MATERIALS, seed=11), hk.Builder(hk.MATERIALS, seed=12)
    junk = hk.Builder(hk.MATERIALS, seed=99)
    hulls = []
    g_pts, g_in = lib_walls(E, I, spec, "ground", hulls, junk)
    u_pts, u_in = lib_walls(E, I, spec, "upper", hulls, junk)
    lib_walls(E, I, spec, "turret", hulls, junk)
    lib_consoles(E, spec)
    lib_turret(E, spec, hulls)
    tu = spec["turret"]
    cx, cy = tu["c"]
    S = hk.Builder(hk.MATERIALS, seed=13)                                     # bands and roof, cut round the turret
    lib_bands(S, spec)
    lib_roof(S, spec, hulls)
    n = hk.clip_cylinder(S, cx, cy, tu["clip"])
    # the roof's corner in front of the turret (the quadrant x > nx, y < ny, "notch", default the turret's axis) goes
    # too: only the two slopes run into the turret, as on the Meshy model; the two cuts at the eaves are closed down to
    # the soffit
    L = 6.0
    nx, ny = tu.get("notch", (cx, cy))
    n += hk.clip_convex(S, [(nx, ny - L), (nx + L, ny - L), (nx + L, ny), (nx, ny)])
    print(f"LIBRARY clip: {n} faces split round the turret")
    E.chunks += S.chunks
    rf = spec["roof"]
    (ze, ie, _), (zt, it, _) = rf["rings"][0], rf["rings"][-1]
    k = (zt - ze) / (it - ie)
    zs, st_ = rf["soffit_z"], rf["step"]
    ye, xe = rf["walls"][2] + ie, rf["walls"][1] - ie
    r_ = tu["r"]
    yc = cy - math.sqrt(max(r_ * r_ - (nx - cx) ** 2, 0.0)) + 0.05
    xc = cx + math.sqrt(max(r_ * r_ - (ny - cy) ** 2, 0.0)) - 0.05
    hk.rect(E, (nx, ye, zs), (nx, yc, zs), (nx, yc, ze + st_ + (yc - ye) * k + 0.04), (nx, ye, ze + st_ + 0.04), "Roof", (1, 0, 0))
    hk.rect(E, (xe, ny, zs), (xc, ny, zs), (xc, ny, ze + st_ + (xe - xc) * k + 0.04), (xe, ny, ze + st_ + 0.04), "Roof", (0, -1, 0))
    F0, CEIL = spec["floor"], spec["ceiling"]
    obs_poly(I, g_in, F0, "Timber", up=True)
    obs_poly(I, u_in, CEIL, "Plaster", up=False)
    hulls.append([(float(p[0]), float(p[1]), z) for p in g_in for z in (F0 - 0.3, F0)])
    return E, I, hulls


def audit_setup_library(spec):
    """Outside eyes only: the street in front (into the door and the bays), both sides, the back, the turret's corner,
    high up and above. Planes in the room both ways (behind the walls' inner faces), in the attic and in the turret's
    top storey."""
    W, D = spec["width"], spec["depth"]
    cx, cy = spec["turret"]["c"]
    F0, CEIL = spec["floor"], spec["ceiling"]
    zt = spec["roof"]["soffit_z"]
    ztt = spec["loops"]["turret"]["loop"][0]["top"]
    street = [("street door", (3.7, -5.0, 1.7)), ("street door low", (3.4, -1.5, 0.3)), ("street left", (1.2, -4.0, 1.7)),
              ("street right", (6.0, -4.0, 1.7)), ("street low left", (-2.0, -2.0, 0.5)), ("street mid", (3.0, -7.0, 5.5)),
              ("street top", (4.0, -9.0, 9.5)), ("street high", (5.0, -16.0, 16.0))]
    corner = [("corner", (cx + 4.0, cy - 4.0, 1.7)), ("corner mid", (cx + 4.0, cy - 4.0, 6.5)), ("corner top", (cx + 5.0, cy - 5.0, 11.0))]
    sides = [("left", (-5.0, D / 2, 1.7)), ("left mid", (-5.0, D / 2 + 1.0, 6.0)), ("left top", (-8.0, D / 2, 12.0)),
             ("right", (W + 5.0, D / 2 + 1.0, 1.7)), ("right mid", (W + 5.0, D / 2, 6.0)), ("right top", (W + 8.0, D / 2, 12.0))]
    back = [("back", (W / 2, D + 5.0, 1.7)), ("back mid", (W / 2 + 1.0, D + 5.0, 6.0)), ("back top", (W / 2, D + 8.0, 12.0))]
    above = [("above", (W / 2, D / 2, 22.0)), ("above front", (W / 2, -6.0, 16.0)), ("above corner", (cx + 6.0, cy - 6.0, 16.0)),
             ("eave front", (2.0, -2.0, zt + 0.3)), ("eave right", (W + 2.0, 6.0, zt + 0.3)), ("eave back", (5.0, D + 2.0, zt + 0.3))]
    outside = street + corner + sides + back + above
    t = spec["loops"]["ground"]["t"]
    return [("room x", (3.0, 0.0, 0.0), (0, 1, 0), (t + 0.2, D - t - 0.2, F0 + 0.05, CEIL - 0.05), 0.08, outside),
            ("room x2", (6.5, 0.0, 0.0), (0, 1, 0), (t + 0.2, D - t - 0.2, F0 + 0.05, CEIL - 0.05), 0.08, outside),
            ("room y", (0.0, 5.0, 0.0), (1, 0, 0), (t + 0.2, W - t - 0.2, F0 + 0.05, CEIL - 0.05), 0.08, outside),
            ("room front", (0.0, t + 0.5, 0.0), (1, 0, 0), (t + 0.2, cx - 0.5, F0 + 0.05, CEIL - 0.05), 0.08, outside),
            ("attic", (0.0, D / 2, 0.0), (1, 0, 0), (1.0, W - 1.0, CEIL + 0.1, zt + 0.5), 0.07, outside),
            ("turret top", (0.0, cy, 0.0), (1, 0, 0), (cx - 1.3, cx + 1.3, zt + 0.2, ztt - 0.1), 0.07, outside)]


def shots_library(spec):
    W, D = spec["width"], spec["depth"]
    cx, cy = spec["turret"]["c"]
    return [("iso", (W + 14.0, -16.0, 13.0), (W / 2, D / 2, 6.0), 32, 1300, 1400),
            ("iso_left", (-14.0, -16.0, 13.0), (W / 2, D / 2, 6.0), 32, 1300, 1400),
            ("front", (W / 2, -30.0, 7.0), (W / 2, 0.0, 7.0), 26, 1200, 1500),
            ("right", (W + 30.0, D / 2, 7.0), (W, D / 2, 7.0), 26, 1200, 1500),
            ("door_close", (3.7, -4.5, 1.8), (3.7, 0.0, 2.0), 30, 1200, 1200),
            ("dome", (cx + 6.0, cy - 7.0, 12.0), (cx, cy, 10.5), 30, 1200, 1200),
            ("back", (W / 2 - 4.0, D + 22.0, 8.0), (W / 2, D / 2, 6.0), 32, 1300, 1400)]


# ---------------------------------------------------------------------------------------------
# townhouse_canal (house #21, CanalSideMerchantHouse): a merchant house standing on a stone podium (undercroft) by
# the water. The podium: plain ashlar faces, round arches on the front and at the front end of both sides opening
# into a passage that runs right through it behind the front wall (flat ceiling, back face), proud arch rings, an
# impost band, a coping slab whose top is the terrace's paving, ring-band iron railings round the terrace. On it,
# at the back, the house: a coursed rubble ground storey (planked sides with a stone strip at the front, timber
# posts at the back corners, a plank door and barred casements), a timber storey jettied out on all four sides
# over joist ends (plank infill, posts, plates, braces, casements in frames), a front balcony on struts with a
# glazed double door, framed gables on the sides under a slate gable roof whose ridge runs along x.
# House space: z 0 = the terrace (the podium's top) in front of the main door; the podium runs down to its "z0".
# ---------------------------------------------------------------------------------------------
def canal_segments(L, cuts):
    """The parts of 0..L left outside the cut intervals."""
    segs, a = [], 0.0
    for c0, c1 in sorted(cuts):
        if c0 > a:
            segs.append((a, c0))
        a = max(a, c1)
    if a < L:
        segs.append((a, L))
    return segs


def canal_arch_wall(E, L, z0, z1, d, zi, arches, mat, pd, ext):
    """One podium wall in wall coordinates (face on y = 0 facing -y, z0..z1) with round arches [(xc, r, spring), ...]
    through it to the plane y = d, where the passage's face (z0 up to its ceiling zi) looks the other way: both faces
    with the arch holes and spandrels, jamb reveals, soffits, a proud arch ring and an impost band between the arches
    (ext: the band runs on past both ends, round the corner). d None: a plain wall with nothing behind it."""
    rg, bd = pd["ring"], pd["band"]
    holes = []
    for xc, r, zs in arches:
        holes += [(xc - r, xc + r, z0, zs), (xc - r, xc + r, zs, zs + r)]
    hk.flat_face(E, 0.0, L, z0, z1, mat, holes=holes, cell=0.8)
    for xc, r, zs in arches:
        hk.arch_spandrels(E, xc, zs, r, xc - r, xc + r, zs + r, 0.0, mat)
    if d is not None:
        E.push(gk.translate(0.0, d, 0.0) @ hk.MIRROR_Y)
        hk.flat_face(E, 0.0, L, z0, zi, mat, holes=holes, cell=0.8)
        for xc, r, zs in arches:
            hk.arch_spandrels(E, xc, zs, r, xc - r, xc + r, zs + r, 0.0, mat)
        E.pop()
    rp, rw = rg["proud"], rg["w"]
    for xc, r, zs in arches:
        hk.reveal(E, (xc - r, xc + r, z0, zs), 0.0, d, mat, sides="lr")
        hk.arch_intrados(E, xc, zs, r, 0.0, d, mat)
        hk.arch_intrados(E, xc, zs, r, -rp, 0.0, rg["mat"])
        hk.arch_ring(E, xc, zs, r, r + rw, -rp, rg["mat"])
    bz0, bz1 = bd["z"]
    bp = bd["proud"]
    for a, b in canal_segments(L, [(xc - r, xc + r) for xc, r, _ in arches]):
        a2 = a - bp if (ext and a <= 0.0) else a
        b2 = b + bp if (ext and b >= L) else b
        hk.block(E, a2, b2, -bp, 0.0, bz0, bz1, bd["mat"], faces="xXyzZ")


def canal_podium(E, spec, hulls):
    """The podium: four faces (arches on the front and at the front end of both sides), the passage behind the front
    wall (floor, ceiling, back face), the coping slab with the terrace paving on top, collision."""
    pd = spec["podium"]
    x0, x1 = pd["x"]
    y0, y1 = pd["y"]
    z0, zt = pd["z0"], pd["top"]
    PW, PD = x1 - x0, y1 - y0
    mat = pd["mat"]
    pa0, pa1 = pd["passage"]["y"]
    zi = pd["passage"]["ceiling"]
    tf, ts = pa0 - y0, pd["sides"]["t"]
    fa = [(a["xc"] - x0, a["r"], a["spring"]) for a in pd["front"]["arches"]]
    sa = pd["sides"]["arch"]
    E.push(gk.translate(x0, y0, 0.0))
    for side in ("front", "right", "back", "left"):
        m, L = hk.facade_frame(side, PW, PD)
        if side == "front":
            arches, d = fa, tf
        elif side == "right":
            arches, d = [(sa["yc"] - y0, sa["r"], sa["spring"])], ts
        elif side == "left":
            arches, d = [(PD - (sa["yc"] - y0), sa["r"], sa["spring"])], ts
        else:
            arches, d = [], None
        E.push(m)
        canal_arch_wall(E, L, z0, zt, d, zi, arches, mat, pd, ext=side in ("front", "back"))
        E.pop()
    E.pop()
    # the passage: floor (just over the street), flat ceiling, back face
    pp = pd["passage"]
    px0, px1 = x0 + ts, x1 - ts
    pm = pp.get("mat", mat)
    zf = z0 + 0.01
    hk.rect(E, (px0, pa0, zf), (px1, pa0, zf), (px1, pa1, zf), (px0, pa1, zf), pp["floor"], (0, 0, 1))
    hk.rect(E, (px0, pa0, zi), (px1, pa0, zi), (px1, pa1, zi), (px0, pa1, zi), pm, (0, 0, -1))
    m, L = gk.wall_frame((px0, pa1), (px1, pa1))
    E.push(m)
    hk.flat_face(E, 0.0, L, z0, zi, pm, cell=0.8)
    E.pop()
    # the coping slab, its top the terrace paving
    cp = pd["coping"]
    ov = cp["over"]
    hk.block(E, x0 - ov, x1 + ov, y0 - ov, y1 + ov, zt, 0.0, cp["mat"], faces="xXyYz")
    E.push(np.array([[1.0, 0.0, 0.0, x0 - ov], [0.0, 0.0, 1.0, y0 - ov], [0.0, -1.0, 0.0, 0.0], [0.0, 0.0, 0.0, 1.0]]))
    hk.flat_face(E, 0.0, PW + 2 * ov, 0.0, PD + 2 * ov, pd["paving"], cell=1.0)
    E.pop()
    # collision: the solid mass behind the passage, the slab over it, the front piers and the wall over each arch,
    # the side walls round their arches
    hulls.append(hk.box_pts(x0 - ov, x1 + ov, pa1, y1 + ov, z0, 0.0))
    hulls.append(hk.box_pts(x0 - ov, x1 + ov, y0 - ov, pa1, zi, 0.0))
    for a, b in canal_segments(PW, [(xc - r, xc + r) for xc, r, _ in fa]):
        hulls.append(hk.box_pts(x0 + a, x0 + b, y0, pa0, z0, zi))
    for xc, r, zs in fa:
        if zs + r < zi - 0.02:
            hulls.append(hk.box_pts(x0 + xc - r, x0 + xc + r, y0, pa0, zs + r, zi))
    yc, r, zs = sa["yc"], sa["r"], sa["spring"]
    for xa, xb in ((x0, x0 + ts), (x1 - ts, x1)):
        hulls.append(hk.box_pts(xa, xb, pa0, yc - r, z0, zi))
        hulls.append(hk.box_pts(xa, xb, yc + r, pa1, z0, zi))
        if zs + r < zi - 0.02:
            hulls.append(hk.box_pts(xa, xb, yc - r, yc + r, zs + r, zi))


def canal_railings(E, spec, hulls):
    """Ring-band iron railings along plan runs (terrace and balcony), square newel posts with balls, a thin hull per run."""
    rl = spec["railing"]
    for run in rl["runs"]:
        m, L = gk.wall_frame(tuple(run["from"]), tuple(run["to"]))
        z0, h = run.get("z0", 0.0), run.get("h", rl["h"])
        E.push(m)
        hk.ring_railing(E, 0.0, L, 0.0, z0, h, rl["mat"], pitch=rl["pitch"], band=rl["band"])
        hulls.append(xf(E, hk.box_pts(0.0, L, -0.04, 0.04, z0, z0 + h)))
        E.pop()
    po = rl["post"]
    for px, py, z0, top in rl["posts"]:
        hk.newel(E, px, py, z0, top, rl["mat"], w=po["w"], ball_r=po["ball"])


def canal_balcony(E, spec, hulls):
    """The front balcony: a timber slab on beams out of the jetty (each beam with an optional diagonal "strut" down to the wall)."""
    bc = spec["balcony"]
    x0, x1, y0, y1, z0, z1 = bc["slab"]
    mat = bc["mat"]
    hk.block(E, x0, x1, y0, y1, z0, z1, mat, faces="xXyzZ")
    bw, bh, yw = bc["beam"]["w"], bc["beam"]["h"], bc["beam"]["wall_y"]
    for xb in bc["beam"]["x"]:
        hk.block(E, xb - bw / 2, xb + bw / 2, y0 + 0.04, yw, z0 - bh, z0, mat, faces="xXyz")
        if "strut" not in bc:
            continue
        ya, za, yb, zb = bc["strut"]
        E.push(gk.translate(xb, 0.0, 0.0) @ gk.rot_z(90.0))
        hk.both_faces(E, 0.0, lambda: gk.bar(E, mat, (ya, za), (yb, zb), bc["strut_w"], 0.0, -bw / 2))
        E.pop()
    hulls.append(hk.box_pts(x0, x1, y0, y1, z0, z1))


def canal_glazed_doors(E, I, wl, tt):
    """Glazed double doors in a timber wall's holes (wall coordinates): reveals, a sill, two glazed leaves closed as
    separate meshes meeting in the middle."""
    for dd in wl.get("doors", []):
        u0, u1 = dd["x"]
        dz0, dz1 = dd["z"]
        ly, lt = dd["y"], dd["t"]
        hk.reveal(E, (u0, u1, dz0, dz1), 0.0, ly, dd.get("reveal", "Timber"), sides="lrt")
        hk.reveal(I, (u0, u1, dz0, dz1), ly + lt, tt, "Plaster", sides="lrt")
        hk.block(E, u0, u1, -0.03, tt, dz0 - 0.04, dz0, dd.get("reveal", "Timber"), faces="yZ")
        w, h = (u1 - u0) / 2 - 0.0025, dz1 - dz0 - 0.01
        for left in (True, False):
            def make(B, w=w, h=h):
                hk.glazed_leaf(B, w, h, dd["mat"], "Glass", dd["bar"], t=lt, frame=dd["frame"], light=tuple(dd["light"]),
                               grid=tuple(dd["grid"]), panel_z=tuple(dd["panel_z"]))
            separate_leaf(E, (u0 + 0.0025) if left else (u1 - 0.0025), left, w, h, ly, dz0 + 0.005, lt, make, seed=31 + len(DOORS))


def build_townhouse_canal(spec):
    W, D, F0, CEIL = spec["width"], spec["depth"], spec["floor"], spec["ceiling"]
    rf = spec["roof"]
    th = rf["thick"]
    prof = sorted(tuple(p) for p in rf["profile"])                # [(house y, top of the slates)], eave to eave

    def under(y):
        return roof_z(prof, y) - th
    E, I = hk.Builder(hk.MATERIALS, seed=11), hk.Builder(hk.MATERIALS, seed=12)
    hulls = []
    canal_podium(E, spec, hulls)
    loft_ground(E, I, spec, hulls)
    # the timber storey round the box: front and back up to the roof's underside, the sides to the gables' foot
    xl, xr, yf, yb = loft_box(spec)
    tt = spec["frame"]["t"]
    frames = {"front": ((xl, yf), (xr, yf)), "right": ((xr, yf), (xr, yb)), "back": ((xr, yb), (xl, yb)), "left": ((xl, yb), (xl, yf))}
    ws = spec["window_style"]
    st = spec["storey"]
    z0, z1 = st["z"]
    for side in ("front", "right", "back", "left"):
        m, L = gk.wall_frame(*frames[side])
        wl = st["walls"].get(side, {})
        if "mirror" in wl:
            wl = jetty_mirror(st["walls"][wl["mirror"]], L)
        if wl.get("doors"):
            wl = dict(wl, holes=wl.get("holes", []) + [list(dd["x"]) + list(dd["z"]) for dd in wl["doors"]])
        top = under(yf) if side == "front" else under(yb) if side == "back" else z1
        E.push(m)
        I.push(m)
        jetty_wall(E, I, wl, L, z0, top, tt, ws, hulls)
        for bx0, bx1, by0, by1, bz0, bz1, mat in wl.get("blocks", []):     # window surrounds, heads and sills
            hk.block(E, bx0, bx1, by0, by1, bz0, bz1, mat, faces="xXyzZ")
        canal_glazed_doors(E, I, wl, tt)
        E.pop()
        I.pop()
    # the gables on the sides, framed up to the roof's underside, with principal rafters under it
    gb = spec["gables"]
    for side in ("right", "left"):
        m, L = gk.wall_frame(*frames[side])
        wl = gb[side]
        if "mirror" in wl:
            wl = jetty_mirror(gb[wl["mirror"]], L)

        def hy(u, side=side):
            return yf + u if side == "right" else yb - u
        us = sorted({0.0, L} | {(p[0] - yf) if side == "right" else (yb - p[0]) for p in prof if yf < p[0] < yb})
        outline = [(u, under(hy(u))) for u in us]
        E.push(m)
        I.push(m)
        jetty_wall(E, I, wl, L, gb["z0"], outline, tt, ws, hulls)
        hk.verge_band(E, outline, gb["rafter"][0], gb["rafter"][1], "Timber")
        for bx0, bx1, by0, by1, bz0, bz1, mat in wl.get("blocks", []):
            hk.block(E, bx0, bx1, by0, by1, bz0, bz1, mat, faces="xXyzZ")
        E.pop()
        I.pop()
    loft_soffit(E, spec, z0, "Timber")                            # under the box where it stands out past the stone
    # the roof: mansard_roof in the box's frame (its x from the box's left wall, y from its front wall), a ridge cap
    E.push(gk.translate(xl, yf, 0.0))
    n = len(hulls)
    mansard_roof(E, {"width": xr - xl, "depth": yb - yf, "ceiling": CEIL, "roof": rf}, [(y - yf, z) for y, z in prof], hulls)
    hulls[n:] = [xf(E, h) for h in hulls[n:]]
    E.pop()
    rc = rf.get("ridge_cap")
    if rc:
        yr, zr = max(prof, key=lambda p: p[1])
        ov = rf["overhang"]
        hk.block(E, xl - ov - 0.01, xr + ov + 0.01, yr - rc[0], yr + rc[0], zr - rc[0] * 1.2, zr + rc[1], rf["mat"], faces="xXyYZ")
    canal_balcony(E, spec, hulls)
    canal_railings(E, spec, hulls)
    for bl in spec.get("blocks", []):     # joist ends under the jetty, the back corner posts
        hk.block(E, *bl[:7], faces=bl[7] if len(bl) > 7 else "xXyYzZ")
    # inside: one empty room from the floor up to a ceiling under the roof
    t = spec["ground"]["t"]
    hk.rect(I, (t, t, F0), (W - t, t, F0), (W - t, D - t, F0), (t, D - t, F0), "Timber", (0, 0, 1))
    c0, c1, c2, c3 = xl + tt, xr - tt, yf + tt, yb - tt
    hk.rect(I, (c0, c2, CEIL), (c1, c2, CEIL), (c1, c3, CEIL), (c0, c3, CEIL), "Plaster", (0, 0, -1))
    hulls.append(hk.box_pts(t, W - t, t, D - t, -0.3, F0))
    return E, I, hulls


def audit_setup_canal(spec):
    """Outside eyes only: the street in front of the podium (low, high, into the arches), in the passage, on the
    terrace, both sides, the back, high up, above. Planes in the room (inside the stone's inner faces, up to the
    ceiling), in the upper storey's corners, in the attic, in the podium's solid mass and over the passage."""
    W, D, F0, CEIL = spec["width"], spec["depth"], spec["floor"], spec["ceiling"]
    t, th = spec["ground"]["t"], spec["roof"]["thick"]
    xl, xr, yf, yb = loft_box(spec)
    prof = sorted(tuple(p) for p in spec["roof"]["profile"])
    yr, zr = max(prof, key=lambda p: p[1])
    pd = spec["podium"]
    x0, x1 = pd["x"]
    y0, y1 = pd["y"]
    zb = pd["z0"]
    pa0, pa1 = pd["passage"]["y"]
    zi = pd["passage"]["ceiling"]
    ze = zb + 1.7                                                  # eye height on the street
    street = [("street left", (x0 + 1.0, y0 - 7.0, ze)), ("street mid", (W / 2, y0 - 8.0, ze)), ("street right", (x1 - 1.0, y0 - 7.0, ze)),
              ("street arch", (1.3, y0 - 4.0, zb + 1.0)), ("street arch 2", (5.7, y0 - 4.0, zb + 1.0)), ("street far", (W / 2, y0 - 14.0, 3.0)),
              ("street high", (W / 2, y0 - 16.0, 12.0)), ("street window", (6.0, y0 - 5.0, 5.0))]
    passage = [("passage left", (x0 + 1.0, (pa0 + pa1) / 2, zb + 1.7)), ("passage mid", (W / 2, (pa0 + pa1) / 2, zb + 1.2)),
               ("passage right", (x1 - 1.0, (pa0 + pa1) / 2, zb + 1.7))]
    terrace = [("terrace left", (x0 + 0.6, y0 + 0.6, 1.7)), ("terrace door", (4.4, -1.5, 1.6)), ("terrace right", (x1 - 0.4, -2.0, 1.7)),
               ("walk left", (x0 + 0.9, 3.0, 1.7)), ("walk back", (x0 + 0.9, y1 - 0.3, 1.7)), ("balcony", (4.4, -1.4, 5.1))]
    sides = [("left", (x0 - 8.0, D / 2, ze)), ("left mid", (x0 - 8.0, 1.0, 3.0)), ("left top", (x0 - 10.0, yr, 10.0)),
             ("right", (x1 + 8.0, D / 2, ze)), ("right mid", (x1 + 8.0, 1.0, 3.5)), ("right top", (x1 + 10.0, yr, 11.0)),
             ("right arch", (x1 + 4.0, (pa0 + pa1) / 2, zb + 1.2)), ("left arch", (x0 - 4.0, (pa0 + pa1) / 2, zb + 1.2))]
    back = [("back", (W / 2, y1 + 8.0, ze)), ("back mid", (W / 2 + 1.0, y1 + 8.0, 4.0)), ("back top", (W / 2 - 1.0, y1 + 10.0, 11.0))]
    above = [("above", (W / 2, D / 2, 18.0)), ("above front", (W / 2, y0 - 6.0, 15.0)), ("above back", (W / 2, y1 + 6.0, 15.0)),
             ("above left", (x0 - 6.0, D / 2, 14.0)), ("above right", (x1 + 6.0, D / 2, 14.0))]
    outside = street + passage + terrace + sides + back + above
    zt = CEIL - 0.05
    u0, u1, v0, v1 = xl + tt_(spec) + 0.05, xr - tt_(spec) - 0.05, yf + tt_(spec) + 0.05, yb - tt_(spec) - 0.05
    zs = spec["storey"]["z"][0] + 0.05
    return [("room front", (0.0, t + 0.05, 0.0), (1, 0, 0), (t + 0.05, W - t - 0.05, F0 + 0.05, zt), 0.06, outside),
            ("room back", (0.0, D - t - 0.05, 0.0), (1, 0, 0), (t + 0.05, W - t - 0.05, F0 + 0.05, zt), 0.06, outside),
            ("room left", (t + 0.05, 0.0, 0.0), (0, 1, 0), (t + 0.05, D - t - 0.05, F0 + 0.05, zt), 0.06, outside),
            ("room right", (W - t - 0.05, 0.0, 0.0), (0, 1, 0), (t + 0.05, D - t - 0.05, F0 + 0.05, zt), 0.06, outside),
            ("upper front", (0.0, v0, 0.0), (1, 0, 0), (u0, u1, zs, zt), 0.06, outside),
            ("upper back", (0.0, v1, 0.0), (1, 0, 0), (u0, u1, zs, zt), 0.06, outside),
            ("upper left", (u0, 0.0, 0.0), (0, 1, 0), (v0, v1, zs, zt), 0.06, outside),
            ("upper right", (u1, 0.0, 0.0), (0, 1, 0), (v0, v1, zs, zt), 0.06, outside),
            ("attic", (0.0, yr, 0.0), (1, 0, 0), (xl + 0.3, xr - 0.3, CEIL + 0.05, zr - th - 0.1), 0.06, outside),
            ("attic front", (0.0, yf + 0.8, 0.0), (1, 0, 0), (xl + 0.3, xr - 0.3, CEIL + 0.05, roof_z(prof, yf + 0.8) - th - 0.1), 0.06, outside),
            ("podium mass", (0.0, (pa1 + y1) / 2, 0.0), (1, 0, 0), (x0 + 0.1, x1 - 0.1, zb + 0.05, pd["top"] - 0.05), 0.08, outside),
            ("podium side", (x0 + 0.1, 0.0, 0.0), (0, 1, 0), (pa1 + 0.05, y1 - 0.1, zb + 0.05, pd["top"] - 0.05), 0.08, outside),
            ("over passage", (0.0, (pa0 + pa1) / 2, 0.0), (1, 0, 0), (x0 + 0.1, x1 - 0.1, zi + 0.05, pd["top"] - 0.05), 0.08, outside)]


def tt_(spec):
    return spec["frame"]["t"]


def shots_canal(spec):
    W, D = spec["width"], spec["depth"]
    pd = spec["podium"]
    y0, zb = pd["y"][0], pd["z0"]
    return [("iso", (W + 16.0, y0 - 18.0, 10.0), (W / 2, D / 2 - 1.0, 3.0), 32, 1300, 1400),
            ("iso_left", (-16.0, y0 - 16.0, 10.0), (W / 2, D / 2 - 1.0, 3.0), 32, 1300, 1400),
            ("front", (W / 2, y0 - 34.0, 2.5), (W / 2, 0.0, 2.5), 28, 1200, 1500),
            ("right", (pd["x"][1] + 34.0, D / 2 - 1.0, 2.5), (W, D / 2 - 1.0, 2.5), 28, 1200, 1500),
            ("arches", (3.0, y0 - 7.0, zb + 1.7), (3.0, y0, zb + 2.0), 34, 1300, 1000),
            ("door_close", (4.4, -2.6, 1.6), (4.4, 0.0, 1.5), 40, 1200, 1200),
            ("balcony", (4.4, y0 - 5.0, 5.5), (4.4, -0.6, 4.5), 34, 1200, 1100),
            ("back", (W / 2 - 4.0, pd["y"][1] + 22.0, 6.0), (W / 2, D / 2, 3.0), 32, 1300, 1400)]


# ---------------------------------------------------------------------------------------------
# townhouse_forge (house #22, BlacksmithsSteamWorkshop): a hollow stone podium (battered corner blocks, a deep vaulted
# forge bay behind a flattened arch on the front, a round-headed plank door on one side into an empty room, vent
# grilles), a string course, a crenellated parapet round a paved deck (keep_battlement); on the deck a brick storey in
# an iron frame (jetty_wall with a "Brick" infill: corner posts, posts, plates, braces; sash windows under gauged brick
# arches, sills), framed gables front and back under a slate roof whose ridge runs front to back (loft_roof); brick
# chimneys on the roof: a box base, a cap slab, a lathe-turned flared shaft. One empty room in each part.
# ---------------------------------------------------------------------------------------------
def forge_sub(spec):
    """The spec loft_roof and keep_battlement read, built from the forge spec."""
    up = spec["upper"]
    return {"width": spec["width"], "depth": spec["depth"], "wall": spec["podium"]["t"], "ceiling": spec["ceiling"],
            "frame": {"box": up["box"], "t": up["t"]}, "roof": spec["roof"], "battlement": spec["battlement"], "deck": spec["deck"]}


def forge_podium(E, I, spec, hulls):
    """The podium: four ashlar faces up to the string course (bay arch on the front, the door and vents on their sides),
    cores, battered corner blocks, the forge bay (jambs, ring, soffit, side and back faces, floor, a post), the empty
    room beside the bay (inner faces, floor, ceiling, the bay wall's room face), collision."""
    W, D = spec["width"], spec["depth"]
    pd = spec["podium"]
    t, Z1, mat = pd["t"], pd["z1"], pd["mat"]
    by, dr = pd["bay"], pd["door"]
    rm = pd["room"]
    xc, r, zs, rz = by["xc"], by["r"], by["spring"], by["rz"]
    bx0, bx1, yb, tb = xc - r, xc + r, by["back"], by["wall"]
    rx1, zc = bx0 - tb, rm["ceiling"]                             # the room: x t..rx1, y t..D - t, z floor..zc
    dxc, dr_r, dzs = (dr["u"][0] + dr["u"][1]) / 2, (dr["u"][1] - dr["u"][0]) / 2, dr["spring"]
    for k, side in enumerate(("front", "right", "back", "left")):
        m, L = hk.facade_frame(side, W, D)
        E.push(m)
        I.push(m)
        face, core = [], []
        if side == "front":
            face = [(bx0, bx1, 0.0, zs), (bx0, bx1, zs, zs + rz)]
            core = [(bx0, bx1, 0.0, zs + rz)]
        if side == dr["side"]:
            u0, u1 = dr["u"]
            face += [(u0, u1, 0.0, dzs), (u0, u1, dzs, dzs + dr_r)]
            core += [(u0, u1, 0.0, dzs + dr_r)]
        for vt in pd.get("vents", []):
            if vt["side"] == side:
                hole = (vt["u"][0], vt["u"][1], vt["z"][0], vt["z"][1])
                face.append(hole)
                hk.vent_grille(E, *hole, 0.0, vt["depth"], mat, vt.get("iron", "Bronze"), vt.get("back", "Metal"))
        hk.flat_face(E, 0.0, L, 0.0, Z1, mat, holes=face, cell=0.8)
        hk.wall_core(E, L, 0.0, zc, t, holes=core)
        if side == "front":
            hk.arch_spandrels(E, xc, zs, r, bx0, bx1, zs + rz, 0.0, mat, rz=rz)
            # the bay: jamb blocks and an elliptical ring proud of the face, the soffit and side faces back to the back face
            rg = by["ring"]
            rp, rw, rmat = rg["proud"], rg["w"], rg["mat"]
            hk.block(E, bx0 - rw, bx0, -rp, 0.0, 0.0, zs, rmat, faces="xyZ")
            hk.block(E, bx1, bx1 + rw, -rp, 0.0, 0.0, zs, rmat, faces="XyZ")
            hk.arch_ring(E, xc, zs, r, r + rw, -rp, rmat, rz0=rz, rz1=rz + rw)
            hk.reveal(E, (bx0, bx1, 0.0, zs), -rp, 0.0, rmat, sides="lr")
            hk.arch_intrados(E, xc, zs, r, -rp, 0.0, rmat, rz=rz)
            hk.reveal(E, (bx0, bx1, 0.0, zs), 0.0, yb, by["mat"], sides="lr")
            hk.arch_intrados(E, xc, zs, r, 0.0, yb, by["mat"], rz=rz)
            E.push(gk.translate(0.0, yb, 0.0))
            hk.flat_face(E, bx0, bx1, 0.0, zs, by["mat"], cell=0.8)
            E.fan([(x, 0.0, z) for x, z in hk.arc_pts(xc, zs, r, rz=rz)], by["mat"], (0, -1, 0), hub=(xc, 0.0, zs))
            E.pop()
            hk.rect(E, (bx0, -rp, 0.005), (bx1, -rp, 0.005), (bx1, yb, 0.005), (bx0, yb, 0.005), by["floor"], (0, 0, 1))
            hk.flat_face(I, t, rx1, rm["floor"], zc, "Plaster", y=t, inward=True)
        elif side == "back":
            hk.flat_face(I, W - rx1, W - t, rm["floor"], zc, "Plaster", y=t, inward=True)
        elif side == "left":
            hk.flat_face(I, t, L - t, rm["floor"], zc, "Plaster", y=t, inward=True,
                         holes=[(dr["u"][0], dr["u"][1], 0.0, dzs + dr_r)] if dr["side"] == "left" else [])
        if side == dr["side"]:
            u0, u1 = dr["u"]
            rec, lt = dr["rec"], dr["leaf_t"]
            hk.arched_opening(E, I, dxc, 0.0, dzs, dr_r, t, rec, mat, inner_from=rec + lt)
            left = dr.get("hinge", "left") == "left"
            w, h = u1 - u0 - 0.01, dzs + dr_r - 0.01
            sub = {"leaf_t": lt, "mat": dr["mat"], "iron": dr["iron"], "planks": dr["planks"], "straps": dr["straps"],
                   "ring": dr.get("ring", 0.45)}

            def make(B, w=w, h=h, left=left, sub=sub):
                loft_arched_leaf(B, w, h, dzs - 0.005, sub, left)
            separate_leaf(E, (u0 + 0.005) if left else (u1 - 0.005), left, w, h, rec, 0.005, lt, make, seed=31 + len(DOORS))
        E.pop()
        I.pop()
    # battered corner blocks
    bt = pd["batter"]
    prof = [tuple(p) for p in bt["prof"]]
    for cx, cy, sx, sy in ((0.0, 0.0, -1, -1), (W, 0.0, 1, -1), (W, D, 1, 1), (0.0, D, -1, 1)):
        hulls.append(hk.corner_block(E, cx, cy, sx, sy, prof, bt["a"], mat))
    # the room: floor, ceiling, the bay wall's face towards it
    F0 = rm["floor"]
    hk.rect(I, (t, t, F0), (rx1, t, F0), (rx1, D - t, F0), (t, D - t, F0), "Timber", (0, 0, 1))
    hk.rect(I, (t, t, zc), (rx1, t, zc), (rx1, D - t, zc), (t, D - t, zc), "Plaster", (0, 0, -1))
    hk.rect(I, (rx1, t, F0), (rx1, D - t, F0), (rx1, D - t, zc), (rx1, t, zc), "Plaster", (-1, 0, 0))
    if "post" in by:                                              # a post standing in the bay, up to the soffit
        px, py, pw, pmat = by["post"]
        ztop = zs + rz * math.sqrt(max(1.0 - ((px - xc) / r) ** 2, 0.0)) - 0.03
        hk.block(E, px - pw / 2, px + pw / 2, py - pw / 2, py + pw / 2, 0.0, ztop, pmat, faces="xXyYZ")
        hulls.append(hk.box_pts(px - pw / 2, px + pw / 2, py - pw / 2, py + pw / 2, 0.0, ztop))
    # collision: the walls round the room and the bay, the solid part right of the bay, the mass over the vault
    ztop = Z1
    hulls += [hk.box_pts(0.0, bx0, 0.0, t, 0.0, ztop), hk.box_pts(rx1, bx0, t, D, 0.0, ztop),
              hk.box_pts(bx1, W, 0.0, D, 0.0, ztop), hk.box_pts(0.0, bx1, max(yb, D - t), D, 0.0, ztop),
              hk.box_pts(bx0, bx1, 0.0, yb, zs + rz, ztop), hk.box_pts(t, rx1, t, D - t, -0.3, F0)]
    if dr["side"] == "left":
        y0, y1 = D - dr["u"][1], D - dr["u"][0]
        hulls += [hk.box_pts(0.0, t, t, y0, 0.0, ztop), hk.box_pts(0.0, t, y1, D - t, 0.0, ztop),
                  hk.box_pts(0.0, t, y0, y1, dzs + dr_r, ztop)]


def forge_upper(E, I, spec, hulls):
    """The brick storey on the deck: four walls (jetty_wall, "Brick" infill, iron members in the "Timber" slot), the
    front and back up to the roof's underside, verge rafters, gauged arches over the windows, sills and other blocks,
    corner posts round the box's corners."""
    up = spec["upper"]
    xl, xr, yf, yb = up["box"]
    t, z0 = up["t"], spec["deck"]
    rf = spec["roof"]
    th = rf["thick"]
    prof = sorted(tuple(p) for p in rf["profile"])

    def under(x):
        return roof_z(prof, x) - th
    frames = {"front": ((xl, yf), (xr, yf)), "right": ((xr, yf), (xr, yb)), "back": ((xr, yb), (xl, yb)), "left": ((xl, yb), (xl, yf))}
    ws = spec["window_style"]
    for side in ("front", "right", "back", "left"):
        m, L = gk.wall_frame(*frames[side])
        wl = up["walls"][side]
        if "mirror" in wl:
            src = up["walls"][wl["mirror"]]
            wl = dict(jetty_mirror(src, L), blocks=[[L - b[1], L - b[0]] + list(b[2:]) for b in src.get("blocks", [])],
                      arches=[[L - a[1], L - a[0], a[2], a[3]] for a in src.get("arches", [])])
        if side in ("front", "back"):
            us = sorted({0.0, L} | {(p[0] - xl) if side == "front" else (xr - p[0]) for p in prof if xl < p[0] < xr})
            top = [(u, under(xl + u if side == "front" else xr - u)) for u in us]
        else:
            top = under(xl)
        E.push(m)
        I.push(m)
        jetty_wall(E, I, wl, L, z0, top, t, ws, hulls)
        if isinstance(top, list):
            hk.verge_band(E, top, up["verge"][0], up["verge"][1], "Timber")
        for ax0, ax1, az0, az1 in wl.get("arches", []):
            hk.gauged_arch(E, ax0, ax1, az0, az1, up.get("arch_mat", "Gauged"), n=up.get("arch_n", 11), splay=0.08)
        for bx0, bx1, by0, by1, bz0, bz1, mat in wl.get("blocks", []):
            hk.block(E, bx0, bx1, by0, by1, bz0, bz1, mat, faces="xXyzZ")
        E.pop()
        I.pop()
    cs, cp = up["corner"]                                         # corner posts: cs on each face, cp proud of both
    ct = up["corner_top"]
    for cx, cy, sx, sy in ((xl, yf, -1, -1), (xr, yf, 1, -1), (xr, yb, 1, 1), (xl, yb, -1, 1)):
        xa, xb = sorted((cx + sx * cp, cx - sx * (cs - cp)))
        ya, yb2 = sorted((cy + sy * cp, cy - sy * (cs - cp)))
        hk.block(E, xa, xb, ya, yb2, z0, ct, "Timber", faces="xXyYZ")
    # inside: the floor on the deck, a ceiling under the plates
    F1, C = z0 + 0.02, spec["ceiling"]
    c0, c1, c2, c3 = xl + t, xr - t, yf + t, yb - t
    hk.rect(I, (c0, c2, F1), (c1, c2, F1), (c1, c3, F1), (c0, c3, F1), "Timber", (0, 0, 1))
    hk.rect(I, (c0, c2, C), (c1, c2, C), (c1, c3, C), (c0, c3, C), "Plaster", (0, 0, -1))


def forge_chimneys(E, spec, hulls):
    """Brick chimneys: a box base from inside the roof, a cap slab, a lathe-turned shaft (profile [[r, z], ...] bottom
    up, closed by a flat top) and a dark flue disc on the top."""
    for ch in spec["chimneys"]:
        x0, x1 = ch["x"]
        y0, y1 = ch["y"]
        mat = ch["mat"]
        hk.block(E, x0, x1, y0, y1, ch["z0"], ch["top"], mat, faces="xXyYZ")
        ch_h, co = ch["cap"]
        zc = ch["top"] + ch_h
        hk.block(E, x0 - co, x1 + co, y0 - co, y1 + co, ch["top"], zc, ch.get("cap_mat", mat), faces="xXyYzZ")
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        run = [tuple(p) for p in ch["shaft"]]
        E.lathe([run + [(0.0, run[-1][1])]], mat, segs=ch.get("segs", 24), center=(cx, cy, 0.0), smooth=True)
        fr = ch["flue_r"]
        zf = run[-1][1] + 0.004
        E.fan([(cx + fr * math.cos(q), cy + fr * math.sin(q), zf) for q in np.linspace(0.0, 2 * math.pi, 24, endpoint=False)],
              ch.get("flue", "Metal"), (0, 0, 1), hub=(cx, cy, zf))
        rmax = max(p[0] for p in run)
        hulls.append(hk.box_pts(x0 - co, x1 + co, y0 - co, y1 + co, ch["z0"], zc))
        hulls.append(hk.box_pts(cx - rmax, cx + rmax, cy - rmax, cy + rmax, zc, run[-1][1]))


def build_townhouse_forge(spec):
    E, I = hk.Builder(hk.MATERIALS, seed=11), hk.Builder(hk.MATERIALS, seed=12)
    hulls = []
    forge_podium(E, I, spec, hulls)
    sub = forge_sub(spec)
    keep_battlement(E, sub, hulls)
    forge_upper(E, I, spec, hulls)
    prof = sorted(tuple(p) for p in spec["roof"]["profile"])
    loft_roof(E, sub, prof, hulls)
    forge_chimneys(E, spec, hulls)
    for bl in spec.get("blocks", []):
        hk.block(E, *bl[:7], faces=bl[7] if len(bl) > 7 else "xXyYzZ")
    return E, I, hulls


def audit_setup_forge(spec):
    """Outside eyes only: the street in front (into the bay), in the bay, both sides (at the door), the back, the
    walk on the deck, above. Planes in the podium room, in the bay walls' mass, in the upper room, in the attic."""
    W, D = spec["width"], spec["depth"]
    pd = spec["podium"]
    t, by, rm = pd["t"], pd["bay"], pd["room"]
    xc, r, yb = by["xc"], by["r"], by["back"]
    bx0, rx1 = xc - r, xc - r - by["wall"]
    up = spec["upper"]
    xl, xr, yf, yb2 = up["box"]
    tt, dk, C = up["t"], spec["deck"], spec["ceiling"]
    prof = sorted(tuple(p) for p in spec["roof"]["profile"])
    xr_, zr = max(prof, key=lambda p: p[1])
    th = spec["roof"]["thick"]
    street = [("street left", (1.0, -8.0, 1.7)), ("street mid", (W / 2, -9.0, 1.7)), ("street right", (W - 1.0, -8.0, 1.7)),
              ("street bay", (xc, -4.0, 1.2)), ("street far", (W / 2, -16.0, 3.0)), ("street high", (W / 2, -18.0, 12.0))]
    bay = [("bay mouth", (xc, 1.0, 1.7)), ("bay mid", (xc - 1.5, D / 2, 1.7)), ("bay back", (xc + 1.0, yb - 1.0, 2.5)),
           ("bay right", (xc + r - 0.4, 3.0, 1.0))]
    sides = [("left", (-8.0, D / 2, 1.7)), ("left door", (-3.0, D - 3.2, 1.6)), ("left high", (-10.0, D / 2, 9.0)),
             ("right", (W + 8.0, D / 2, 1.7)), ("right high", (W + 10.0, D / 2, 10.0))]
    back = [("back", (W / 2, D + 8.0, 1.7)), ("back high", (W / 2, D + 10.0, 10.0))]
    walk = [("walk front", (xl + 1.0, 0.0, dk + 1.6)), ("walk left", (1.0, D / 2, dk + 1.6)), ("walk back", (W / 2, D - 0.1, dk + 1.6)),
            ("walk right", (W - 0.1, D / 2, dk + 1.6))]
    above = [("above", (W / 2, D / 2, 20.0)), ("above front", (W / 2, -6.0, 16.0)), ("above back", (W / 2, D + 6.0, 16.0)),
             ("above left", (-6.0, D / 2, 15.0)), ("above right", (W + 6.0, D / 2, 15.0))]
    outside = street + bay + sides + back + walk + above
    zc = rm["ceiling"] - 0.05
    return [("room front", (0.0, t + 0.05, 0.0), (1, 0, 0), (t + 0.05, rx1 - 0.05, 0.05, zc), 0.06, outside),
            ("room back", (0.0, D - t - 0.05, 0.0), (1, 0, 0), (t + 0.05, rx1 - 0.05, 0.05, zc), 0.06, outside),
            ("room left", (t + 0.05, 0.0, 0.0), (0, 1, 0), (t + 0.05, D - t - 0.05, 0.05, zc), 0.06, outside),
            ("room right", (rx1 - 0.05, 0.0, 0.0), (0, 1, 0), (t + 0.05, D - t - 0.05, 0.05, zc), 0.06, outside),
            ("bay wall", (bx0 - 0.2, 0.0, 0.0), (0, 1, 0), (t + 0.05, yb - 0.05, 0.05, zc), 0.08, outside),
            ("upper front", (0.0, yf + tt + 0.05, 0.0), (1, 0, 0), (xl + tt + 0.05, xr - tt - 0.05, dk + 0.1, C - 0.05), 0.06, outside),
            ("upper back", (0.0, yb2 - tt - 0.05, 0.0), (1, 0, 0), (xl + tt + 0.05, xr - tt - 0.05, dk + 0.1, C - 0.05), 0.06, outside),
            ("upper left", (xl + tt + 0.05, 0.0, 0.0), (0, 1, 0), (yf + tt + 0.05, yb2 - tt - 0.05, dk + 0.1, C - 0.05), 0.06, outside),
            ("upper right", (xr - tt - 0.05, 0.0, 0.0), (0, 1, 0), (yf + tt + 0.05, yb2 - tt - 0.05, dk + 0.1, C - 0.05), 0.06, outside),
            ("attic", (0.0, D / 2, 0.0), (1, 0, 0), (xl + tt + 0.3, xr - tt - 0.3, C + 0.05, roof_z(prof, xl + tt + 0.3) - th - 0.1), 0.08, outside),
            ("attic top", (0.0, D / 2, 0.0), (1, 0, 0), (xr_ - 1.0, xr_ + 1.0, C + 0.05, roof_z(prof, xr_ + 1.0) - th - 0.1), 0.08, outside),
            ("attic side", (xr_, 0.0, 0.0), (0, 1, 0), (yf + tt + 0.05, yb2 - tt - 0.05, C + 0.05, zr - th - 0.15), 0.08, outside)]


def shots_forge(spec):
    W, D = spec["width"], spec["depth"]
    xc = spec["podium"]["bay"]["xc"]
    return [("iso", (W + 16.0, -18.0, 14.0), (W / 2, D / 2, 6.0), 34, 1300, 1400),
            ("iso_left", (-16.0, -14.0, 12.0), (W / 2, D / 2, 6.0), 34, 1300, 1400),
            ("front", (W / 2, -40.0, 7.5), (W / 2, 0.0, 7.5), 25, 1200, 1300),
            ("left", (-40.0, D / 2, 7.5), (0.0, D / 2, 7.5), 25, 1200, 1300),
            ("bay", (xc, -9.0, 1.8), (xc, 3.0, 2.2), 40, 1300, 1000),
            ("back", (W / 2 - 6.0, D + 22.0, 9.0), (W / 2, D / 2, 6.0), 32, 1300, 1400)]


# ---------------------------------------------------------------------------------------------
# townhouse_foundry (house #23, BellFoundersCastingHouse): an ashlar hall (house space x 0..W, y 0..D) up to
# ground.z1, a plinth round it broken at the openings, big round arches through one face (pier strips, rings, soffits)
# into one open hall (dark stone inner faces, a timber ceiling), battered buttresses on any face; framed gables front
# and back from gables.z0 up to the roof's underside (jetty_wall: stone infill, posts, rails, braces, a sill plate;
# loft doors from "holes" + "leaves"), low timber side walls up to the eaves, joist ends; a gable roof whose ridge runs
# front to back (loft_roof); an iron hoist out of the front gable (hoist_crane); free blocks.
# ---------------------------------------------------------------------------------------------
def foundry_hall(E, I, spec, hulls):
    """The stone hall: per face the plinth, the ashlar face (arch openings cut), the core, the buttresses; on the arched
    face pier strips, arch rings, spandrels and soffits through the wall; the hall's inner faces (spandrels mirrored to
    the inner plane), floor and ceiling; collision."""
    W, D, F0, CEIL = spec["width"], spec["depth"], spec["floor"], spec["ceiling"]
    g = spec["ground"]
    t, Z1, mat = g["t"], g["z1"], g["mat"]
    inner = g.get("inner", "Plaster")
    pl, ar = g["plinth"], g["arches"]
    zs, r = ar["spring"], ar["r"]
    rg, pr = ar["ring"], ar["piers"]
    rp, rw = rg["proud"], rg["w"]
    for side in ("front", "right", "back", "left"):
        m, L = hk.facade_frame(side, W, D)
        E.push(m)
        I.push(m)
        arches = [(xc if side in ("front", "right") else L - xc) for xc in ar["xc"]] if side == ar["side"] else []
        rects = [(xc - r, xc + r, 0.0, zs + r) for xc in arches]
        # plinth: blocks between the openings (front and back carried round the corners)
        pp, ph = pl["proud"], pl["h"]
        a0, a1 = (-pp, L + pp) if side in ("front", "back") else (0.0, L)
        cuts = sorted((x0, x1) for x0, x1, _, _ in rects)
        u = a0
        for x0, x1 in cuts + [(a1, a1)]:
            if x0 - u > 1e-3:
                hk.block(E, u, x0, -pp, 0.0, 0.0, ph, pl["mat"], faces="xXyZ")
            u = x1
        hk.flat_face(E, 0.0, L, ph, Z1, mat, holes=[(x0, x1, ph - 0.01, z1) for x0, x1, _, z1 in rects], cell=0.8)
        hk.wall_core(E, L, 0.0, Z1, t, holes=rects)
        for xc in arches:
            hk.arch_spandrels(E, xc, zs, r, xc - r, xc + r, zs + r, 0.0, mat)
            hk.arch_ring(E, xc, zs, r, r + rw, -rp, rg["mat"])
            hk.arch_intrados(E, xc, zs, r, -rp, t, rg["mat"])
            hk.reveal(E, (xc - r, xc + r, 0.0, zs), -pr["proud"], t, rg["mat"], sides="lr")
            hk.rect(E, (xc - r, -pr["proud"], 0.004), (xc + r, -pr["proud"], 0.004), (xc + r, t, 0.004), (xc - r, t, 0.004),
                    g.get("floor_mat", inner), (0, 0, 1))
            I.push(gk.translate(0.0, t, 0.0) @ hk.MIRROR_Y)        # the same spandrels on the inner plane, facing in
            hk.arch_spandrels(I, xc, zs, r, xc - r, xc + r, zs + r, 0.0, inner)
            I.pop()
        if arches:
            for px0, px1 in pr["x"]:
                hk.block(E, px0, px1, -pr["proud"], 0.0, 0.0, zs, pr["mat"], faces="xXyZ")
        hk.flat_face(I, t, L - t, F0, CEIL, inner, holes=rects, y=t, inward=True, cell=0.8)
        for bt in g.get("buttresses", []):
            if bt["side"] != side:
                continue
            for b0, b1 in bt["at"]:          # house x on the front / back, house y on the sides
                u0, u1 = (b0, b1) if side in ("front", "right") else (L - b1, L - b0)
                hulls.append(xf(E, hk.wall_buttress(E, u0, u1, [tuple(p) for p in bt["prof"]], bt.get("mat", mat))))
        # collision: the wall in pieces round the arches (strips over each arch), else one box
        if arches:
            u = 0.0
            for x0, x1, _, _ in sorted(rects):
                hulls.append(xf(E, hk.box_pts(u, x0, 0.0, t, 0.0, Z1)))
                u = x1
            hulls.append(xf(E, hk.box_pts(u, L, 0.0, t, 0.0, Z1)))
            for xc in arches:
                n = 8
                for k in range(n):
                    u0, u1 = xc - r + 2 * r * k / n, xc - r + 2 * r * (k + 1) / n
                    dmin = 0.0 if u0 < xc < u1 else min(abs(u0 - xc), abs(u1 - xc))
                    hulls.append(xf(E, hk.box_pts(u0, u1, 0.0, t, zs + math.sqrt(max(r * r - dmin * dmin, 0.0)), Z1)))
        else:
            hulls.append(xf(E, hk.box_pts(0.0, L, 0.0, t, 0.0, Z1)))
        E.pop()
        I.pop()
    # the hall's floor and ceiling
    hk.rect(I, (t, t, F0), (W - t, t, F0), (W - t, D - t, F0), (t, D - t, F0), g.get("floor_mat", inner), (0, 0, 1))
    hk.rect(I, (t, t, CEIL), (W - t, t, CEIL), (W - t, D - t, CEIL), (t, D - t, CEIL), g.get("ceiling_mat", "Timber"), (0, 0, -1))
    hulls.append(hk.box_pts(t, W - t, t, D - t, -0.3, F0))


def build_townhouse_foundry(spec):
    W, D = spec["width"], spec["depth"]
    tt = spec["frame"]["t"]
    rf = spec["roof"]
    th = rf["thick"]
    prof = sorted(tuple(p) for p in rf["profile"])

    def under(x):
        return roof_z(prof, x) - th
    E, I = hk.Builder(hk.MATERIALS, seed=11), hk.Builder(hk.MATERIALS, seed=12)
    hulls = []
    foundry_hall(E, I, spec, hulls)
    ws = spec["window_style"]
    frames = {"front": ((0.0, 0.0), (W, 0.0)), "right": ((W, 0.0), (W, D)), "back": ((W, D), (0.0, D)), "left": ((0.0, D), (0.0, 0.0))}
    gb = spec["gables"]
    for side in ("front", "back"):
        m, L = gk.wall_frame(*frames[side])
        wl = gb[side]
        if "mirror" in wl:
            wl = jetty_mirror(gb[wl["mirror"]], L)

        def hx(u, side=side):
            return u if side == "front" else W - u
        us = sorted({0.0, L} | {hx(p[0]) for p in prof if 0.0 < p[0] < W})
        outline = [(u, under(hx(u))) for u in us]
        E.push(m)
        I.push(m)
        jetty_wall(E, I, wl, L, gb["z0"], outline, tt, ws, hulls)
        hk.verge_band(E, outline, gb["rafter"][0], gb["rafter"][1], "Timber")
        lf = wl.get("leaves")
        for x0, x1, hz0, hz1 in (wl.get("holes", []) if lf else []):
            ly, lt = lf["y"], lf["t"]
            hk.reveal(E, (x0, x1, hz0, hz1), 0.0, ly, "Timber")
            hk.reveal(I, (x0, x1, hz0, hz1), ly + lt, tt, "Plaster")
            w, h = (x1 - x0) / 2 - 0.0025, hz1 - hz0 - 0.01
            for left in (True, False):
                def make(B, w=w, h=h, left=left):
                    hk.plank_leaf(B, w, h, lf["mat"], lf["iron"], t=lt, planks=lf["planks"], straps=tuple(lf["straps"]),
                                  hinge="l" if left else "r", ring=0.0)
                separate_leaf(E, (x0 + 0.0025) if left else (x1 - 0.0025), left, w, h, ly, hz0 + 0.005, lt, make, seed=31 + len(DOORS))
        E.pop()
        I.pop()
    # the low side walls from the gables' foot up to the roof's underside at the wall line
    sw = spec["side_walls"]
    for side in ("right", "left"):
        m, L = gk.wall_frame(*frames[side])
        E.push(m)
        I.push(m)
        jetty_wall(E, I, sw, L, gb["z0"], under(0.0), tt, ws, hulls)
        E.pop()
        I.pop()
    loft_roof(E, spec, prof, hulls)
    ho = spec.get("hoist")
    if ho:
        hk.hoist_crane(E, ho["x"], ho["y_wall"], ho["y_tip"], ho["z_beam"], ho["beam_h"], tuple(ho["foot"]), ho["wheel_r"],
                       tuple(ho["block"]), ho["block_r"], ho["hook_z"], ho["iron"], ho["rope"])
    for bl in spec.get("blocks", []):
        hk.block(E, *bl[:7], faces=bl[7] if len(bl) > 7 else "xXyYzZ")
    return E, I, hulls


def audit_setup_foundry(spec):
    """Outside eyes, the open hall counting as outside (street, in the hall, sides, back, above); planes in the attic
    between the hall's ceiling and the roof."""
    W, D, CEIL = spec["width"], spec["depth"], spec["ceiling"]
    th = spec["roof"]["thick"]
    prof = sorted(tuple(p) for p in spec["roof"]["profile"])
    xr = max(prof, key=lambda p: p[1])[0]
    xcs = spec["ground"]["arches"]["xc"]
    street = [("street left", (1.0, -8.0, 1.7)), ("street mid", (W / 2, -9.0, 1.7)), ("street right", (W - 1.0, -8.0, 1.7)),
              ("street far", (W / 2, -16.0, 3.0)), ("street high", (W / 2, -14.0, 12.0)), ("street very high", (W / 2, -10.0, 18.0))]
    hall = [("arch " + str(k), (xc, -3.0, 1.2)) for k, xc in enumerate(xcs)] + \
           [("hall front", (W / 2, 1.5, 1.7)), ("hall back", (W / 2, D - 1.5, 3.0)), ("hall high", (xcs[0], D / 2, 4.5)),
            ("hall corner", (1.0, D - 1.0, 4.6))]
    sides = [("left", (-8.0, D / 2, 1.7)), ("left high", (-10.0, D / 2, 9.0)), ("left eave", (-3.0, D / 2, 5.4)),
             ("right", (W + 8.0, D / 2, 1.7)), ("right high", (W + 10.0, D / 2, 10.0)), ("right eave", (W + 3.0, D / 2, 5.4))]
    back = [("back", (W / 2, D + 8.0, 1.7)), ("back high", (W / 2, D + 10.0, 10.0))]
    above = [("above", (W / 2, D / 2, 20.0)), ("above front", (W / 2, -6.0, 16.0)), ("above back", (W / 2, D + 6.0, 16.0)),
             ("above left", (-6.0, D / 2, 15.0)), ("above right", (W + 6.0, D / 2, 15.0))]
    outside = street + hall + sides + back + above
    return [("attic ridge", (xr, 0.0, 0.0), (0, 1, 0), (0.5, D - 0.5, CEIL + 0.1, roof_z(prof, xr) - th - 0.1), 0.06, outside),
            ("attic left", (1.0, 0.0, 0.0), (0, 1, 0), (0.5, D - 0.5, CEIL + 0.1, roof_z(prof, 1.0) - th - 0.1), 0.06, outside),
            ("attic right", (W - 1.0, 0.0, 0.0), (0, 1, 0), (0.5, D - 0.5, CEIL + 0.1, roof_z(prof, W - 1.0) - th - 0.1), 0.06, outside),
            ("attic across", (0.0, D / 2, 0.0), (1, 0, 0), (0.7, W - 0.7, CEIL + 0.1, roof_z(prof, 0.7) - th - 0.1), 0.06, outside)]


def shots_foundry(spec):
    W, D = spec["width"], spec["depth"]
    H = max(p[1] for p in spec["roof"]["profile"])
    return [("iso", (W + 14.0, -18.0, 12.0), (W / 2, D / 2, H / 2), 35, 1300, 1400),
            ("iso_left", (-14.0, -16.0, 11.0), (W / 2, D / 2, H / 2), 35, 1300, 1400),
            ("front", (W / 2, -40.0, H / 2), (W / 2, 0.0, H / 2), 25, 1200, 1300),
            ("left", (-40.0, D / 2, H / 2), (0.0, D / 2, H / 2), 25, 1200, 1300),
            ("arches", (W / 2, -9.0, 1.8), (W / 2, 3.0, 2.2), 45, 1300, 1000),
            ("back", (W / 2 - 6.0, D + 22.0, 9.0), (W / 2, D / 2, 6.0), 32, 1300, 1400)]


# ---------------------------------------------------------------------------------------------
# townhouse_bakery (house #24, BakersGabledBakery): an ashlar ground floor with round arches on every side (blind
# recesses with a dark back; one holds the plank door), one half-timbered storey in a box jettied out over the stone
# (plaster infill, casements, flower boxes), framed gables on the sides under a steep slate roof whose ridge runs along
# x, gabled dormers on the front and back slopes; an oven house against the front (stone walls, an arched oven mouth
# and a log niche in its side, a slate pent roof carried on two posts, log piles), a tall brick oven flue in front of
# the eave and a four-flue brick stack on the front slope. One empty room inside.
# ---------------------------------------------------------------------------------------------
def bakery_logs(E, pile):
    """A pile of logs in the box x [x0, x1] by y [y0, y1] from z0: rows of round logs (radius r) lying along `axis`
    ("y": ends facing -y/+y, "x": ends facing -x/+x), each row one log shorter, bark `mat`, sawn ends `end`."""
    (x0, x1), (y0, y1), r = pile["x"], pile["y"], pile["r"]
    along_y = pile.get("axis", "y") == "y"
    across0, ln = (x0, y1 - y0) if along_y else (y0, x1 - x0)
    n0 = int(((x1 - x0) if along_y else (y1 - y0)) // (2 * r))
    box = pile.get("box", False)          # a square stack (logs straight above each other) instead of a pyramid
    for row in range(pile["rows"]):
        z = pile["z0"] + r + row * (2 * r if box else r * math.sqrt(3.0))
        for i in range(n0 if box else n0 - row):
            c = across0 + r * (1 if box else 1 + row) + 2 * r * i
            E.push(gk.translate(c, y0, z) @ AXIS_Y if along_y else gk.translate(x0, c, z) @ hk.AXIS_X)
            E.lathe([[(0.001, 0.0), (r, 0.0)], [(r, ln), (0.001, ln)]], pile["end"], segs=10, smooth=False)
            E.lathe([[(r, 0.0), (r, ln)]], pile["mat"], segs=10, smooth=True)
            E.pop()


def bakery_ground(E, I, spec, hulls):
    """The ashlar ground floor: per side the face with round-arched recesses (`arches` {side: [centres in wall x]}):
    spandrels, a proud arch ring, the soffit and jambs back to the recess, its dark back and floor; in the door's arch
    the back is cut for a doorway (timber frame, reveals, threshold, a separate plank leaf); cores, inner faces and
    collision."""
    W, D, F0 = spec["width"], spec["depth"], spec["floor"]
    g = spec["ground"]
    t, Z1, mat = g["t"], g["z1"], g["mat"]
    ar = g["arches"]
    r, zs, rec, back = ar["r"], ar["spring"], ar["rec"], ar["back"]
    rg = ar["ring"]
    rp, rw, rmat = rg["proud"], rg["w"], rg["mat"]
    dr = g["door"]
    for side in ("front", "right", "back", "left"):
        m, L = hk.facade_frame(side, W, D)
        E.push(m)
        I.push(m)
        xcs = ar["sides"].get(side, [])
        holes = [(xc - r, xc + r, 0.0, zs + r) for xc in xcs]
        hk.flat_face(E, 0.0, L, 0.0, Z1, mat, holes=holes, cell=0.8)
        core_holes, inner_holes, cut = [], [], None
        for xc in xcs:
            hk.arch_spandrels(E, xc, zs, r, xc - r, xc + r, zs + r, 0.0, mat)
            hk.arch_ring(E, xc, zs, r, r + rw, -rp, rmat)
            for a, b in ((xc - r - rw, xc - r), (xc + r, xc + r + rw)):         # the ring's feet
                hk.rect(E, (a, -rp, zs), (b, -rp, zs), (b, 0.0, zs), (a, 0.0, zs), rmat, (0, 0, -1))
            hk.arch_intrados(E, xc, zs, r, -rp, rec, rmat)
            hk.reveal(E, (xc - r, xc + r, 0.0, zs), 0.0, rec, rmat, sides="lr")
            hk.rect(E, (xc - r, 0.0, 0.004), (xc + r, 0.0, 0.004), (xc + r, rec, 0.004), (xc - r, rec, 0.004), mat, (0, 0, 1))
            E.fan([(x, rec, z) for x, z in hk.arc_pts(xc, zs, r, n=24)], back, (0, -1, 0))
            if side == dr["side"] and abs(dr["xc"] - xc) < 1e-6:
                hw, zh = dr["w"] / 2, dr["h"]
                x0, x1 = xc - hw, xc + hw
                fw, fp = dr["frame"]
                ly, lt = dr["leaf_y"], dr["leaf_t"]
                hk.flat_face(E, xc - r, xc + r, 0.0, zs, back, holes=[(x0 - fw, x1 + fw, 0.0, zh + fw)], y=rec)
                for a, b in ((x0 - fw, x0), (x1, x1 + fw)):
                    hk.block(E, a, b, rec - fp, ly + lt, 0.0, zh, dr["frame_mat"], faces="xXy")
                hk.block(E, x0 - fw, x1 + fw, rec - fp, ly + lt, zh, zh + fw, dr["frame_mat"], faces="xXyzZ")
                hk.reveal(E, (x0, x1, 0.0, zh), rec - fp, ly, dr["frame_mat"], sides="lrt")
                hk.reveal(I, (x0, x1, F0, zh), ly + lt, t, "Plaster", sides="lrt")
                hk.block(E, x0, x1, rec - fp, t, 0.0, F0, mat, faces="yZ")       # threshold
                w, h = x1 - x0 - 0.01, zh - F0 - 0.005
                left = dr.get("hinge", "left") == "left"

                def make(B, w=w, h=h, left=left):
                    hk.plank_leaf(B, w, h, dr["mat"], dr["iron"], t=lt, planks=dr["planks"], straps=tuple(dr["straps"]),
                                  hinge="l" if left else "r", ring=dr.get("ring", 0.45))
                separate_leaf(E, (x0 + 0.005) if left else (x1 - 0.005), left, w, h, ly, F0, lt, make, seed=31 + len(DOORS))
                core_holes, inner_holes, cut = [(x0, x1, 0.0, zh)], [(x0, x1, F0, zh)], (x0, x1, zh)
            else:
                hk.flat_face(E, xc - r, xc + r, 0.0, zs, back, y=rec)
        hk.wall_core(E, L, 0.0, Z1, t, holes=core_holes)
        hk.flat_face(I, t, L - t, F0, Z1, "Plaster", holes=inner_holes, y=t, inward=True)
        if cut:
            dx0, dx1, dz = cut
            hulls += [xf(E, hk.box_pts(0.0, dx0, 0.0, t, 0.0, Z1)), xf(E, hk.box_pts(dx1, L, 0.0, t, 0.0, Z1)),
                      xf(E, hk.box_pts(dx0, dx1, 0.0, t, dz, Z1))]
        else:
            hulls.append(xf(E, hk.box_pts(0.0, L, 0.0, t, 0.0, Z1)))
        E.pop()
        I.pop()


def bakery_oven(E, spec, hulls):
    """The oven house against the front wall (house coordinates): ashlar front and side walls up to the pent roof's
    underside, an elliptical-arched oven mouth (ring, hearth ledge, dark recess) and a log niche in its right side,
    the slate pent roof, two posts at the eave with a beam, side beams and knee braces, log piles."""
    ov = spec["oven"]
    mat, back, rmat = ov["mat"], ov["back"], ov["ring_mat"]
    x0, x1 = ov["x"]
    yf = ov["front"]
    pent = [tuple(p) for p in ov["pent"]]
    pth = ov["thick"]

    def under(y):
        return pent_z(pent, 1, y) - pth
    # front face
    E.push(gk.translate(0.0, yf, 0.0))
    hk.flat_face(E, x0, x1, 0.0, under(yf), mat, cell=0.8)
    E.pop()
    # side faces: the plain left side; the right side with the oven mouth and the log niche
    mo, ni = ov["mouth"], ov["niche"]
    for left in (True, False):
        xs = x0 if left else x1
        m, L = gk.wall_frame((xs, 0.0), (xs, yf)) if left else gk.wall_frame((xs, yf), (xs, 0.0))
        outline = sorted([(0.0, under(0.0 if left else yf)), (L, under(yf if left else 0.0))])
        zr = min(z for _, z in outline)
        E.push(m)
        holes = []
        if not left:
            xc, rr, rz, zs, z0m = mo["xc"], mo["r"], mo["rz"], mo["spring"], mo["z0"]
            ro, rzo, rp = mo["ring"]
            dep = mo["depth"]
            holes += [(xc - ro, xc + ro, zs, zs + rzo), (xc - rr, xc + rr, z0m, zs)]
            hk.arch_spandrels(E, xc, zs, ro, xc - ro, xc + ro, zs + rzo, 0.0, mat, rz=rzo)
            hk.arch_ring(E, xc, zs, rr, ro, -rp, rmat, rz0=rz, rz1=rzo)
            for a, b in ((xc - ro, xc - rr), (xc + rr, xc + ro)):
                hk.rect(E, (a, -rp, zs), (b, -rp, zs), (b, 0.0, zs), (a, 0.0, zs), rmat, (0, 0, -1))
            hk.arch_intrados(E, xc, zs, rr, -rp, dep, back, rz=rz)
            hk.reveal(E, (xc - rr, xc + rr, z0m, zs), 0.0, dep, back, sides="lrb")
            hk.flat_face(E, xc - rr, xc + rr, z0m, zs, back, y=dep)
            E.fan([(x, dep, z) for x, z in hk.arc_pts(xc, zs, rr, n=24, rz=rz)], back, (0, -1, 0))
            hl = mo["ledge"]                                      # [proud, h, extra each side]
            hk.block(E, xc - rr - hl[2], xc + rr + hl[2], -hl[0], 0.0, z0m - hl[1], z0m, rmat, faces="xXyzZ")
            a, b, nz = ni["u"][0], ni["u"][1], ni["z1"]
            nd = ni["depth"]
            holes.append((a, b, 0.0, nz))
            hk.reveal(E, (a, b, 0.0, nz), 0.0, nd, back, sides="lrt")
            hk.flat_face(E, a, b, 0.0, nz, back, y=nd)
            hk.block(E, a - 0.06, b + 0.06, -0.06, 0.0, nz, nz + 0.14, rmat, faces="xXyzZ")      # the niche's lintel
        hk.flat_face(E, 0.0, L, 0.0, zr, mat, holes=holes, cell=0.8)
        hk.outline_face(E, outline, zr, mat)
        E.pop()
    hulls.append(hk.box_pts(x0, x1, yf, 0.0, 0.0, under(yf)))
    hulls.append(hk.box_pts(x0, x1, yf / 2, 0.0, 0.0, under(yf / 2)))
    pent_roof(E, pent, dict(spec["roof"], thick=pth), 83, hulls)
    # posts at the eave, the eave beam, beams back to the front wall, knee braces
    pz = under(ov["posts"]["y"][0])
    py0, py1 = ov["posts"]["y"]
    bh = ov["posts"]["beam"]
    for px0, px1 in ov["posts"]["x"]:
        hk.block(E, px0, px1, py0, py1, 0.0, pz - bh, "Timber", faces="xXyYZ")
        hulls.append(hk.box_pts(px0, px1, py0, py1, 0.0, pz - bh))
        hk.block(E, px0, px1, py0, yf, pz - bh, under(yf), "Timber", faces="xXyzZ")
    xs = [p for pr in ov["posts"]["x"] for p in pr]
    hk.block(E, min(xs) - 0.1, max(xs) + 0.1, py0, py1, pz - bh, pz, "Timber", faces="xXyYzZ")
    kb = ov["posts"]["knee"]
    E.push(gk.translate(0.0, py0, 0.0))
    for (px0, px1), s in zip(ov["posts"]["x"], (1.0, -1.0)):
        xp = px1 if s > 0 else px0
        gk.bar(E, "Timber", (xp, pz - bh - kb), (xp + s * kb, pz - bh), 0.12, py1 - py0, 0.0)
    E.pop()
    for pile in ov.get("logs", []):
        bakery_logs(E, pile)
        hulls.append(hk.box_pts(pile["x"][0], pile["x"][1], pile["y"][0], pile["y"][1], pile["z0"], pile["z0"] + pile["rows"] * pile["r"] * 2.0))


def build_townhouse_bakery(spec):
    W, D, F0, CEIL = spec["width"], spec["depth"], spec["floor"], spec["ceiling"]
    rf = spec["roof"]
    th = rf["thick"]
    prof = sorted(tuple(p) for p in rf["profile"])                # [(house y, top of the slates)], eave to eave

    def under(y):
        return roof_z(prof, y) - th
    E, I = hk.Builder(hk.MATERIALS, seed=11), hk.Builder(hk.MATERIALS, seed=12)
    hulls = []
    bakery_ground(E, I, spec, hulls)
    # the timber storey round the box (as townhouse_kiln): front and back up to the roof's underside, the sides to z1
    xl, xr, yf, yb = loft_box(spec)
    tt = spec["frame"]["t"]
    frames = {"front": ((xl, yf), (xr, yf)), "right": ((xr, yf), (xr, yb)), "back": ((xr, yb), (xl, yb)), "left": ((xl, yb), (xl, yf))}
    ws = spec["window_style"]
    st = spec["storey"]
    z0, z1 = st["z"]
    walls = {}
    for side in ("front", "right", "back", "left"):
        m, L = gk.wall_frame(*frames[side])
        wl = st["walls"].get(side, {})
        if "mirror" in wl:
            wl = dict(jetty_mirror(st["walls"][wl["mirror"]], L), blocks=[])
        walls[side] = wl
        top = under(yf) if side == "front" else under(yb) if side == "back" else z1
        E.push(m)
        I.push(m)
        jetty_wall(E, I, wl, L, z0, top, tt, ws, hulls)
        for bx0, bx1, by0, by1, bz0, bz1, mat in wl.get("blocks", []):
            hk.block(E, bx0, bx1, by0, by1, bz0, bz1, mat, faces="xXyzZ")
        E.pop()
        I.pop()
    gb = spec["gables"]
    for side in ("right", "left"):
        m, L = gk.wall_frame(*frames[side])
        wl = gb[side]
        if "mirror" in wl:
            wl = jetty_mirror(gb[wl["mirror"]], L)

        def hy(u, side=side):
            return yf + u if side == "right" else yb - u
        us = sorted({0.0, L} | {(p[0] - yf) if side == "right" else (yb - p[0]) for p in prof if yf < p[0] < yb})
        outline = [(u, under(hy(u))) for u in us]
        E.push(m)
        I.push(m)
        jetty_wall(E, I, wl, L, gb["z0"], outline, tt, ws, hulls)
        hk.verge_band(E, outline, gb["rafter"][0], gb["rafter"][1], "Timber")
        E.pop()
        I.pop()
    loft_soffit(E, spec, z0, "Timber")
    E.push(gk.translate(xl, yf, 0.0))
    n = len(hulls)
    mansard_roof(E, {"width": xr - xl, "depth": yb - yf, "ceiling": CEIL, "roof": rf}, [(y - yf, z) for y, z in prof], hulls)
    hulls[n:] = [xf(E, h) for h in hulls[n:]]
    E.pop()
    rc = rf.get("ridge_cap")
    if rc:
        yr, zr = max(prof, key=lambda p: p[1])
        ov = rf["overhang"]
        hk.block(E, xl - ov - 0.01, xr + ov + 0.01, yr - rc[0], yr + rc[0], zr - rc[0] * 1.2, zr + rc[1], rf["mat"], faces="xXyYZ")
    # dormers: mansard_dormer in the front wall's frame and in the back wall's (its slope as seen from the back);
    # "front", "roof_front", "roof_back" are given as distances from the eave line, "x" in house x
    yr = max(prof, key=lambda p: p[1])[0]
    for dm in spec.get("dormers", []):
        front = dm["side"] == "front"
        m = gk.wall_frame(*frames["front"])[0] if front else gk.wall_frame(*frames["back"])[0]
        slope = [((y - yf) if front else (yb - y), z) for y, z in prof if (y <= yr if front else y >= yr)]
        slope.sort()
        ye = slope[0][0]
        sub = dict(dm, front=ye + dm["front"], roof_front=ye + dm["roof_front"], roof_back=ye + dm["roof_back"])
        xc = (dm["x"] - xl) if front else (xr - dm["x"])
        E.push(m)
        n = len(hulls)
        mansard_dormer(E, {"dormers": sub}, slope, xc, hulls)
        hulls[n:] = [xf(E, h) for h in hulls[n:]]
        E.pop()
    # flower boxes under the windows, on the box's walls
    fb = spec.get("flowers")
    if fb:
        for k, (side, u0, u1, bz) in enumerate(fb["items"]):
            m, L = gk.wall_frame(*frames[side])
            E.push(m)
            hk.flower_box(E, u0, u1, bz, fb["out"], fb["h"], fb["box"], fb["leaf"], fb["flower"], y=fb["y"], seed=300 + k)
            E.pop()
    bakery_oven(E, spec, hulls)
    for bl in spec.get("blocks", []):
        hk.block(E, *bl[:7], faces=bl[7] if len(bl) > 7 else "xXyYzZ")
    for box in spec.get("hull_boxes", []):
        hulls.append(hk.box_pts(*box))
    # inside: one empty room from the floor up to a ceiling under the roof
    t = spec["ground"]["t"]
    hk.rect(I, (t, t, F0), (W - t, t, F0), (W - t, D - t, F0), (t, D - t, F0), "Timber", (0, 0, 1))
    c0, c1, c2, c3 = xl + tt, xr - tt, yf + tt, yb - tt
    hk.rect(I, (c0, c2, CEIL), (c1, c2, CEIL), (c1, c3, CEIL), (c0, c3, CEIL), "Plaster", (0, 0, -1))
    hulls.append(hk.box_pts(t, W - t, t, D - t, -0.3, F0))
    return E, I, hulls


def audit_setup_bakery(spec):
    """Outside eyes only (the street, into the arches and the oven house's porch, the sides, the door, the back, high
    up, above); planes in the room, in the attic, inside the oven house and its flue."""
    W, D, F0, CEIL = spec["width"], spec["depth"], spec["floor"], spec["ceiling"]
    t, th = spec["ground"]["t"], spec["roof"]["thick"]
    xl, xr, yf, yb = loft_box(spec)
    prof = sorted(tuple(p) for p in spec["roof"]["profile"])
    yr, zr = max(prof, key=lambda p: p[1])
    ov = spec["oven"]
    ox0, ox1 = ov["x"]
    oy = ov["front"]
    street = [("street left", (1.5, -9.0, 1.7)), ("street arch", (1.6, -5.0, 1.2)), ("street mid", (W / 2, -10.0, 1.7)),
              ("street right", (W - 1.5, -9.0, 1.7)), ("porch", ((ox0 + ox1) / 2, oy - 1.0, 1.6)), ("porch low", (ox0 + 0.5, oy - 0.8, 0.4)),
              ("street high", (W / 2, -14.0, 12.0)), ("street very high", (W / 2, -12.0, 18.0)), ("street window", (2.0, -5.0, 5.5))]
    sides = [("left", (-8.0, D / 2, 1.7)), ("left arch", (-3.0, 2.0, 1.2)), ("left high", (-10.0, D / 2, 9.0)), ("left eave", (-3.0, D / 2, 6.0)),
             ("right", (W + 8.0, D / 2, 1.7)), ("right door", (W + 3.0, 4.9, 1.6)), ("right high", (W + 10.0, D / 2, 10.0)),
             ("right eave", (W + 3.0, D / 2, 6.0)), ("oven side", (ox1 + 3.0, oy / 2, 1.5)), ("oven left", (ox0 - 3.0, oy / 2, 1.5))]
    back = [("back", (W / 2, D + 8.0, 1.7)), ("back arch", (W - 1.7, D + 4.0, 1.2)), ("back high", (W / 2, D + 10.0, 10.0))]
    above = [("above", (W / 2, D / 2, 22.0)), ("above front", (W / 2, -6.0, 17.0)), ("above back", (W / 2, D + 6.0, 17.0)),
             ("above left", (-6.0, D / 2, 15.0)), ("above right", (W + 6.0, D / 2, 15.0))]
    outside = street + sides + back + above
    zt = CEIL - 0.05
    return [("room front", (0.0, t + 0.05, 0.0), (1, 0, 0), (t + 0.05, W - t - 0.05, F0 + 0.05, zt), 0.08, outside),
            ("room back", (0.0, D - t - 0.05, 0.0), (1, 0, 0), (t + 0.05, W - t - 0.05, F0 + 0.05, zt), 0.08, outside),
            ("room left", (t + 0.05, 0.0, 0.0), (0, 1, 0), (t + 0.05, D - t - 0.05, F0 + 0.05, zt), 0.08, outside),
            ("room right", (W - t - 0.05, 0.0, 0.0), (0, 1, 0), (t + 0.05, D - t - 0.05, F0 + 0.05, zt), 0.08, outside),
            ("attic", (0.0, yr, 0.0), (1, 0, 0), (xl + 0.3, xr - 0.3, CEIL + 0.05, zr - th - 0.1), 0.08, outside),
            ("attic front", (0.0, 0.6, 0.0), (1, 0, 0), (xl + 0.3, xr - 0.3, CEIL + 0.05, roof_z(prof, 0.6) - th - 0.1), 0.08, outside),
            ("attic back", (0.0, D - 0.6, 0.0), (1, 0, 0), (xl + 0.3, xr - 0.3, CEIL + 0.05, roof_z(prof, D - 0.6) - th - 0.1), 0.08, outside),
            ("oven house", (0.0, oy / 2, 0.0), (1, 0, 0), (ox0 + 0.05, ox1 - 0.05, 0.05, pent_z(ov["pent"], 1, oy / 2) - ov["thick"] - 0.05), 0.08,
             outside)]


def shots_bakery(spec):
    W, D = spec["width"], spec["depth"]
    H = max(p[1] for p in spec["roof"]["profile"])
    return [("iso", (W + 14.0, -18.0, 13.0), (W / 2, D / 2 - 1.0, H / 2), 35, 1300, 1400),
            ("iso_left", (-14.0, -16.0, 11.0), (W / 2, D / 2 - 1.0, H / 2), 35, 1300, 1400),
            ("front", (W / 2, -45.0, H / 2), (W / 2, 0.0, H / 2), 25, 1300, 1300),
            ("right", (W + 45.0, D / 2 - 1.5, H / 2), (W, D / 2 - 1.5, H / 2), 25, 1100, 1300),
            ("oven", (W / 2 + 6.0, -9.0, 2.0), (W / 2 - 1.0, -1.5, 2.0), 30, 1300, 1000),
            ("door", (W + 5.0, 4.9, 1.7), (W, 4.9, 1.6), 30, 1000, 1000),
            ("back", (W / 2 - 6.0, D + 24.0, 9.0), (W / 2, D / 2, 7.0), 32, 1300, 1400)]


# ---------------------------------------------------------------------------------------------
# townhouse_sawtooth (house #25, RopeMakersIndustrialShed): a long shed. A plain ashlar ground storey (house space
# x 0..W, y 0..D) up to ground.z1 with a plank door in a timber frame; one brick storey round the box `upper`
# (brick planes) framed with dark posts, braces and a beam all round; above the beam a sawtooth roof: `teeth` whose
# ridges run front to back, each a slate pent roof falling towards +x from a tall brick face (facing -x) to the foot
# of the next tooth's face, the last one out over the right wall as an eave; the brick tooth walls front and back
# follow the slopes under dark bargeboards, a dark cap closes each peak. Props: rope wheels, a crate with a rope
# hank, rope coils. One empty room inside under a flat ceiling.
# ---------------------------------------------------------------------------------------------
def saw_top(spec, k, x):
    """Top of the slates of tooth k at house x."""
    tt = spec["teeth"]
    xa = tt["x"][k]
    return tt["peak"] - tt["slope"][k] * (x - xa)


def saw_ground(E, I, spec, hulls):
    """The ashlar ground storey: faces, cores, the top lid out to the brick, inner faces; the plank door in the front
    (timber frame, reveals, threshold, a separate leaf); collision."""
    W, D, F0 = spec["width"], spec["depth"], spec["floor"]
    g = spec["ground"]
    t, Z1, mat = g["t"], g["z1"], g["mat"]
    dr = g["door"]
    for side in ("front", "right", "back", "left"):
        m, L = hk.facade_frame(side, W, D)
        E.push(m)
        I.push(m)
        hole = None
        if side == dr["side"]:
            x0, x1, zh = dr["x"][0], dr["x"][1], dr["h"]
            hole = (x0, x1, 0.0, zh)
            fw, fp, fmat = dr["frame"][0], dr["frame"][1], dr["frame_mat"]
            ly, lt = dr["leaf_y"], dr["leaf_t"]
            for a, b in ((x0 - fw, x0), (x1, x1 + fw)):
                hk.block(E, a, b, -fp, 0.0, 0.0, zh, fmat, faces="xXyZ")
            hk.block(E, x0 - fw, x1 + fw, -fp, 0.0, zh, zh + fw, fmat, faces="xXyzZ")
            hk.reveal(E, (x0, x1, 0.0, zh), -fp, ly, fmat, sides="lrt")
            hk.reveal(I, (x0, x1, F0, zh), ly + lt, t, "Plaster", sides="lrt")
            hk.block(E, x0, x1, -fp, t, 0.0, F0, mat, faces="yZ")              # threshold
            w, h = x1 - x0 - 0.01, zh - F0 - 0.005
            left = dr.get("hinge", "left") == "left"

            def make(B, w=w, h=h, left=left):
                hk.plank_leaf(B, w, h, dr["mat"], dr["iron"], t=lt, planks=dr["planks"], straps=tuple(dr["straps"]),
                              hinge="l" if left else "r", ring=dr.get("ring", 0.45))
            separate_leaf(E, (x0 + 0.005) if left else (x1 - 0.005), left, w, h, ly, F0, lt, make, seed=31 + len(DOORS))
        holes = [hole] if hole else []
        hk.flat_face(E, 0.0, L, 0.0, Z1, mat, holes=holes, cell=0.8)
        hk.wall_core(E, L, 0.0, Z1, t, holes=holes)
        hk.rect(E, (0.0, 0.0, Z1), (L, 0.0, Z1), (L, t, Z1), (0.0, t, Z1), g.get("top_mat", mat), (0, 0, 1))
        hk.flat_face(I, t, L - t, F0, Z1, "Plaster", holes=[(h[0], h[1], F0, h[3]) for h in holes], y=t, inward=True)
        if hole:
            x0, x1, _, zh = hole
            hulls += [xf(E, hk.box_pts(0.0, x0, 0.0, t, 0.0, Z1)), xf(E, hk.box_pts(x1, L, 0.0, t, 0.0, Z1)),
                      xf(E, hk.box_pts(x0, x1, 0.0, t, zh, Z1))]
        else:
            hulls.append(xf(E, hk.box_pts(0.0, L, 0.0, t, 0.0, Z1)))
        E.pop()
        I.pop()
    hulls.append(hk.box_pts(t, W - t, t, D - t, -0.3, F0))


def saw_wheel(E, wh, hulls):
    """A rope wheel standing in the plane y (house coordinates), axis along y: "disc" (planked, iron rim band, two
    iron straps, a hub, an axle back to the wall, a small iron winder on top) or "spoked" (a rim, spokes, a hub, an
    A-frame of splayed legs either side)."""
    cx, cy, cz, r, w = wh["c"][0], wh["c"][1], wh["c"][2], wh["r"], wh["w"]
    mat, iron = wh["mat"], wh["iron"]
    y0 = cy - w / 2
    E.push(gk.translate(cx, y0, cz) @ AXIS_Y)
    if wh["kind"] == "disc":
        E.lathe([[(0.001, 0.0), (r, 0.0)], [(r, w), (0.001, w)]], mat, segs=32, smooth=False)
        E.lathe([[(r + 0.02, -0.01), (r + 0.02, w + 0.01)], [(r, -0.01), (r + 0.02, -0.01)], [(r + 0.02, w + 0.01), (r, w + 0.01)]],
                iron, segs=32, smooth=True)
        E.lathe([[(0.001, -0.08), (0.16, -0.08), (0.16, 0.0)]], iron, segs=16, smooth=False)
    else:
        ri = r - wh["rim"]
        E.lathe([[(ri, 0.0), (r, 0.0), (r, w), (ri, w), (ri, 0.0)]], mat, segs=40, smooth=False)
        hr = wh["hub"]
        E.lathe([[(0.001, -0.10), (hr, -0.10), (hr, w + 0.10), (0.001, w + 0.10)]], mat, segs=16, smooth=False)
        E.lathe([[(0.001, -0.12), (hr * 0.5, -0.12), (hr * 0.5, -0.10)]], iron, segs=12, smooth=False)
    E.pop()
    if wh["kind"] == "disc":
        E.push(gk.translate(0.0, y0, 0.0))
        for a in (35.0, -35.0):                                    # iron straps across the planks
            d = (math.sin(math.radians(a)) * (r - 0.05), math.cos(math.radians(a)) * (r - 0.05))
            gk.bar(E, iron, (cx - d[0], cz - d[1]), (cx + d[0], cz + d[1]), 0.07, 0.0, -0.012)
        for k in (-2, -1, 1, 2):                                   # plank joints
            x = cx + k * r * 0.33
            hz = math.sqrt(max(r * r - (x - cx) ** 2, 0.0)) - 0.03
            hk.block(E, x - 0.008, x + 0.008, -0.004, 0.0, cz - hz, cz + hz, mat, faces="xXy")
        E.pop()
        ax = wh["axle"]                                            # axle from the wheel back to the wall
        hk.block(E, cx - 0.09, cx + 0.09, cy + w / 2, ax, cz - 0.09, cz + 0.09, "Timber", faces="xXzZ")
        wn = wh.get("winder")
        if wn:                                                     # a small iron winder on the rim's top
            zt = cz + r
            hk.block(E, cx - 0.03, cx + 0.03, cy - 0.03, cy + 0.03, zt, zt + wn, iron, faces="xXyYZ")
            hk.block(E, cx - 0.30, cx + 0.30, cy - 0.03, cy + 0.03, zt + wn - 0.08, zt + wn - 0.02, iron, faces="xXyYzZ")
            for s in (-1.0, 1.0):
                hk.block(E, cx + s * 0.30 - 0.03, cx + s * 0.30 + 0.03, cy - 0.03, cy + 0.03, zt + wn - 0.30, zt + wn + 0.08, iron,
                         faces="xXyYzZ")
        hulls.append(hk.box_pts(cx - r, cx + r, y0, cy + w / 2, cz - r, cz + r))
    else:
        E.push(gk.translate(0.0, cy, 0.0))
        n = wh["spokes"]
        for k in range(n):
            a = 2 * math.pi * k / n + 0.25
            gk.bar(E, mat, (cx, cz), (cx + math.cos(a) * (r - wh["rim"] + 0.02), cz + math.sin(a) * (r - wh["rim"] + 0.02)),
                   0.09, w * 0.25, -w * 0.25)
        E.pop()
        lg = wh["legs"]                                            # splayed legs either side of the wheel to the ground
        for yl in (y0 - lg["gap"] - lg["t"], cy + w / 2 + lg["gap"]):
            E.push(gk.translate(0.0, yl, 0.0))
            for s in (-1.0, 1.0):
                gk.bar(E, "Timber", (cx, cz + 0.12), (cx + s * lg["spread"], 0.0), lg["w"], lg["t"], 0.0)
            gk.bar(E, "Timber", (cx - lg["spread"] * 0.55, cz * 0.42), (cx + lg["spread"] * 0.55, cz * 0.42), lg["w"] * 0.8, lg["t"], 0.0)
            E.pop()
        hk.block(E, cx - 0.05, cx + 0.05, y0 - lg["gap"] - lg["t"], cy + w / 2 + lg["gap"] + lg["t"], cz - 0.05, cz + 0.05, iron,
                 faces="xXyYzZ")
        hulls.append(hk.box_pts(cx - r, cx + r, y0 - lg["gap"] - lg["t"], cy + w / 2 + lg["gap"] + lg["t"], 0.0, cz + r))


def build_townhouse_sawtooth(spec):
    W, D, F0, CEIL = spec["width"], spec["depth"], spec["floor"], spec["ceiling"]
    E, I = hk.Builder(hk.MATERIALS, seed=11), hk.Builder(hk.MATERIALS, seed=12)
    hulls = []
    saw_ground(E, I, spec, hulls)
    up = spec["upper"]
    xl, xr, yf, yb = up["box"]
    tt, z0 = up["t"], spec["ground"]["z1"]
    ws = spec.get("window_style", {})
    tth = spec["teeth"]
    xs, xe, th = tth["x"], tth["eave"], spec["roof"]["thick"]
    n = len(xs)
    ends = xs[1:] + [xr]

    def under(k, x):
        return saw_top(spec, k, x) - th
    # the brick storey: front and back to the beam's top, the left side to the beam, the right side up to the last
    # tooth's underside (its eave runs out over it)
    frames = {"front": ((xl, yf), (xr, yf)), "right": ((xr, yf), (xr, yb)), "back": ((xr, yb), (xl, yb)), "left": ((xl, yb), (xl, yf))}
    for side in ("front", "right", "back", "left"):
        m, L = gk.wall_frame(*frames[side])
        wl = up["walls"][side]
        if "mirror" in wl:
            wl = jetty_mirror(up["walls"][wl["mirror"]], L)
        top = under(n - 1, xr) + 0.01 if side == "right" else up["beam_top"]
        E.push(m)
        I.push(m)
        jetty_wall(E, I, wl, L, z0, top, tt, ws, hulls)
        E.pop()
        I.pop()
    # the teeth: tall brick faces (facing -x) at each tooth's foot x, from the beam (first) or from under the slope
    # before it, up to the peak's underside; the tooth walls front and back under the slopes; bargeboards; caps
    yt0, yt1 = tth["wall_y"]
    tw = tth["t"]
    bb = tth["barge"]
    for k in range(n):
        xa, xb = xs[k], ends[k]
        zf = up["beam_top"] - 0.04 if k == 0 else under(k - 1, xa) - 0.06
        m, L = gk.wall_frame((xa, yt1), (xa, yt0))
        E.push(m)
        I.push(m)
        jetty_wall(E, I, {"infill": tth["mat"]}, L, zf, under(k, xa), tw, ws, hulls)
        E.pop()
        I.pop()
        for front in (True, False):
            m, L = gk.wall_frame((xa, yt0), (xb, yt0)) if front else gk.wall_frame((xb, yt1), (xa, yt1))
            w = xb - xa
            outline = [(0.0, under(k, xa)), (w, under(k, xb))] if front else [(0.0, under(k, xb)), (w, under(k, xa))]
            z_foot = up["beam_top"]
            E.push(m)
            I.push(m)
            jetty_wall(E, I, {"infill": tth["mat"]}, w, z_foot, outline, tw, ws, hulls)
            E.pop()
            I.pop()
        # the slates: a pent roof from the eave (at the next tooth's face, or out over the right wall) up to the peak,
        # a little past the tall face
        rf = spec["roof"]
        y0r, y1r = rf["y"]
        xlo = xe if k == n - 1 else xb + 0.05
        xhi = xa - tth["lip"]
        zlo, zhi = saw_top(spec, k, xlo), saw_top(spec, k, xhi)
        pent_roof(E, [(xlo, y0r, zlo), (xlo, y1r, zlo), (xhi, y1r, zhi), (xhi, y0r, zhi)], rf, 91 + k, hulls)
        # bargeboards along the slope at both ends, under the slates' edge: barge [depth, out past the edge, in under
        # the slates, material]
        xend = xlo if k == n - 1 else xb
        ztop_a, ztop_b = saw_top(spec, k, xhi) - th, saw_top(spec, k, xend) - th
        for yb_, s in ((y0r, 1.0), (y1r, -1.0)):
            E.push(gk.translate(0.0, yb_ - s * bb[1], 0.0) @ (np.eye(4) if s > 0 else hk.MIRROR_Y))
            gk.bar(E, bb[3], (xhi, ztop_a - bb[0] / 2 + 0.02), (xend, ztop_b - bb[0] / 2 + 0.02), bb[0], bb[1] + bb[2], 0.0)
            E.pop()
        # the cap over the peak: closes the slates' top edge and the face's head
        cp = tth["cap"]
        hk.block(E, xhi - cp[0], xa + cp[1], y0r - bb[1], y1r + bb[1], zhi - th - 0.02, zhi + cp[2], cp[3], faces="xXyYzZ")
        hulls.append(hk.box_pts(xhi - cp[0], xa + cp[1], y0r, y1r, zhi - th - 0.02, zhi + cp[2]))
    for bl in spec.get("blocks", []):
        hk.block(E, *bl[:7], faces=bl[7] if len(bl) > 7 else "xXyYzZ")
    # props
    for wh in spec.get("wheels", []):
        saw_wheel(E, wh, hulls)
    for pile in spec.get("coils", []):
        bakery_logs(E, pile)
        hulls.append(hk.box_pts(pile["x"][0], pile["x"][1], pile["y"][0], pile["y"][1], pile["z0"], pile["z0"] + pile["rows"] * pile["r"] * 2.0))
    for box in spec.get("hull_boxes", []):
        hulls.append(hk.box_pts(*box))
    # inside: one empty room under a flat ceiling
    t = spec["ground"]["t"]
    hk.rect(I, (t, t, F0), (W - t, t, F0), (W - t, D - t, F0), (t, D - t, F0), "Timber", (0, 0, 1))
    c0, c1, c2, c3 = xl + tt, xr - tt, yf + tt, yb - tt
    hk.rect(I, (c0, c2, CEIL), (c1, c2, CEIL), (c1, c3, CEIL), (c0, c3, CEIL), "Plaster", (0, 0, -1))
    return E, I, hulls


def audit_setup_sawtooth(spec):
    """Outside eyes only (street, the door, the sides, the back, high up, above, between the teeth); planes in the
    room and in the attic under each tooth."""
    W, D, F0, CEIL = spec["width"], spec["depth"], spec["floor"], spec["ceiling"]
    t = spec["ground"]["t"]
    xl, xr, yf, yb = spec["upper"]["box"]
    tt = spec["upper"]["t"]
    tth = spec["teeth"]
    xs = tth["x"]
    ends = xs[1:] + [xr]
    th = spec["roof"]["thick"]
    dx = sum(spec["ground"]["door"]["x"]) / 2
    street = [("street left", (1.5, -9.0, 1.7)), ("street door", (dx, -3.0, 1.6)), ("street mid", (W / 2, -10.0, 1.7)),
              ("street right", (W - 1.5, -9.0, 1.7)), ("street high", (W / 2, -14.0, 12.0)), ("street very high", (W / 2, -12.0, 18.0)),
              ("street low teeth", (W / 2, -4.0, 6.5))]
    sides = [("left", (-8.0, D / 2, 1.7)), ("left high", (-10.0, D / 2, 9.0)), ("left beam", (-3.0, D / 2, 5.4)),
             ("right", (W + 8.0, D / 2, 1.7)), ("right high", (W + 10.0, D / 2, 10.0)), ("right eave", (W + 2.0, D / 2, 5.6))]
    back = [("back", (W / 2, D + 8.0, 1.7)), ("back high", (W / 2, D + 10.0, 10.0)), ("back low teeth", (W / 2, D + 4.0, 6.5))]
    above = [("above", (W / 2, D / 2, 22.0)), ("above front", (W / 2, -6.0, 16.0)), ("above back", (W / 2, D + 6.0, 16.0)),
             ("above left", (-6.0, D / 2, 15.0)), ("above right", (W + 6.0, D / 2, 15.0))]
    valleys = [(f"valley {k}", (xs[k] - 0.6, D / 2, saw_top(spec, k - 1, xs[k] - 0.6) + 0.8)) for k in range(1, len(xs))] + \
              [(f"valley front {k}", (xs[k] - 0.4, -1.0, saw_top(spec, k - 1, xs[k] - 0.4) + 0.3)) for k in range(1, len(xs))]
    outside = street + sides + back + above + valleys
    zt = CEIL - 0.05
    out = [("room front", (0.0, t + 0.05, 0.0), (1, 0, 0), (t + 0.05, W - t - 0.05, F0 + 0.05, zt), 0.08, outside),
           ("room back", (0.0, D - t - 0.05, 0.0), (1, 0, 0), (t + 0.05, W - t - 0.05, F0 + 0.05, zt), 0.08, outside),
           ("room left", (t + 0.05, 0.0, 0.0), (0, 1, 0), (t + 0.05, D - t - 0.05, F0 + 0.05, zt), 0.08, outside),
           ("room right", (W - t - 0.05, 0.0, 0.0), (0, 1, 0), (t + 0.05, D - t - 0.05, F0 + 0.05, zt), 0.08, outside)]
    for k, (xa, xb) in enumerate(zip(xs, ends)):
        xm = (xa + xb) / 2
        out.append((f"attic {k}", (xm, 0.0, 0.0), (0, 1, 0), (yf + tt + 0.05, yb - tt - 0.05, CEIL + 0.05, saw_top(spec, k, xm) - th - 0.08),
                    0.08, outside))
    zlow = min(saw_top(spec, k, b) for k, b in enumerate(ends)) - th - 0.1
    out.append(("attic across", (0.0, D / 2, 0.0), (1, 0, 0), (xl + tt + 0.05, xr - tt - 0.05, CEIL + 0.05, zlow), 0.08, outside))
    return out


def shots_sawtooth(spec):
    W, D = spec["width"], spec["depth"]
    H = spec["teeth"]["peak"]
    dx = sum(spec["ground"]["door"]["x"]) / 2
    return [("iso", (W + 14.0, -18.0, 13.0), (W / 2, D / 2, H / 2), 40, 1400, 1300),
            ("iso_left", (-14.0, -16.0, 11.0), (W / 2, D / 2, H / 2), 40, 1400, 1300),
            ("front", (W / 2, -50.0, H / 2), (W / 2, 0.0, H / 2), 25, 1400, 1000),
            ("right", (W + 45.0, D / 2, H / 2), (W, D / 2, H / 2), 25, 1100, 1000),
            ("left", (-45.0, D / 2, H / 2), (0.0, D / 2, H / 2), 25, 1100, 1000),
            ("door", (dx, -6.0, 1.7), (dx, 0.0, 1.5), 30, 1000, 1000),
            ("back", (W / 2 - 6.0, D + 24.0, 9.0), (W / 2, D / 2, 5.0), 40, 1300, 1300)]


# ---------------------------------------------------------------------------------------------
# townhouse_barn (house #26, CooperageBarrelStorehouse): a plain ashlar barn (house space x 0..W, y 0..D) under one
# slate gable roof whose ridge runs along x, the gables on the sides. A riveted iron frame: L-shaped corner posts
# (one plate on each face) with triangular gussets at their feet, bands round the walls; small windows in plain stone
# surrounds, barred vents; two plank leaves on a track over a wide doorway (sliding, separate leaves, built closed);
# a raised clerestory (monitor) along the ridge with louvre panels front and back, plank-clad gable ends and its own
# slate roof. One empty room inside under a flat ceiling.
# ---------------------------------------------------------------------------------------------
def barn_verge(E, X, prof, th, side, bg):
    """Bargeboards along a roof's verge at house x = X: a board on the verge edge face under each slope (barge = {w, t,
    mat}); side "left" faces -x, "right" faces +x."""
    m = gk.wall_frame((X, 100.0), (X, -100.0))[0] if side == "left" else gk.wall_frame((X, -100.0), (X, 100.0))[0]
    E.push(m)
    for (ya, za), (yb, zb) in zip(prof, prof[1:]):
        ua, ub = (100.0 - ya, 100.0 - yb) if side == "left" else (ya + 100.0, yb + 100.0)
        off = bg["w"] / 2 - 0.02
        gk.bar(E, bg["mat"], (ua, za - off), (ub, zb - off), bg["w"], 0.0, -bg["t"])
    E.pop()


def barn_rivets(E, x0, x1, z0, z1, y, mat, pitch, along):
    """A row of square rivet heads on an iron plate's face at the plane y (wall coordinates): along "x" at the middle
    height of z0..z1, or along "z" up the middle of x0..x1."""
    s = 0.025
    if along == "x":
        n = max(1, int((x1 - x0) // pitch))
        zc = (z0 + z1) / 2
        for k in range(n):
            xc = x0 + (x1 - x0) * (k + 0.5) / n
            hk.block(E, xc - s, xc + s, y - 0.02, y, zc - s, zc + s, mat, faces="xXyzZ")
    else:
        n = max(1, int((z1 - z0) // pitch))
        xc = (x0 + x1) / 2
        for k in range(n):
            zc = z0 + (z1 - z0) * (k + 0.5) / n
            hk.block(E, xc - s, xc + s, y - 0.02, y, zc - s, zc + s, mat, faces="xXyzZ")


def barn_window(E, I, w, t, kind, st):
    """A small window or a barred vent in a wall face (wall coordinates): a flat stone surround `fw` wide standing
    `proud`, reveals; a window gets two-sided dark glass at `rec` (the core and inner face are cut), a vent a dark back
    plate at `rec` and flat iron bars in front of it (the wall stays whole behind)."""
    x0, x1, z0, z1 = w
    fw, pr, rec, mat = st["fw"], st["proud"], st["rec"], st["mat"]
    for a, b, c, d in ((x0 - fw, x1 + fw, z0 - fw, z0), (x0 - fw, x1 + fw, z1, z1 + fw), (x0 - fw, x0, z0, z1), (x1, x1 + fw, z0, z1)):
        hk.block(E, a, b, -pr, 0.0, c, d, mat, faces="xXyzZ")
    hk.reveal(E, w, 0.0, rec, mat)
    if kind == "window":
        for yy, want in ((rec - 0.001, (0, -1, 0)), (rec + 0.001, (0, 1, 0))):
            hk.rect(E, (x0, yy, z0), (x1, yy, z0), (x1, yy, z1), (x0, yy, z1), "Glass", want)
        hk.reveal(I, w, rec, t, "Plaster")
    else:
        hk.rect(E, (x0, rec, z0), (x1, rec, z0), (x1, rec, z1), (x0, rec, z1), st["back"], (0, -1, 0))
        n, bw = st["bars"], st["bar"]
        for k in range(n):
            xc = x0 + (x1 - x0) * (k + 0.5) / n
            hk.block(E, xc - bw / 2, xc + bw / 2, 0.02, 0.05, z0, z1, st["iron"], faces="xXy")


def barn_monitor(E, spec, hulls):
    """The clerestory along the ridge: louvred long faces front and back (posts = the face, louvre panels with a
    middle stile, a sill), plank-clad gable ends with battens from the main roof up, its own slate gable roof with a
    ridge cap and bargeboards."""
    mo = spec["monitor"]
    rf = spec["roof"]
    prof = sorted(tuple(p) for p in rf["profile"])
    xl, xr = mo["x"]
    yf, yb = mo["y"]
    t, z0 = mo["t"], mo["z0"]
    mr = mo["roof"]
    mprof = sorted(tuple(p) for p in mr["profile"])
    mth = mr["thick"]

    def under(y):
        return roof_z(mprof, y) - mth
    lv = mo["louvre"]
    for front in (True, False):
        m, L = gk.wall_frame((xl, yf), (xr, yf)) if front else gk.wall_frame((xr, yb), (xl, yb))
        ztop = under(yf if front else yb)
        posts = [[a - xl, b - xl] for a, b in mo["posts"]] if front else [[L - (b - xl), L - (a - xl)] for a, b in mo["posts"]]
        posts.sort()
        panels = [(b, c, lv["z"][0], lv["z"][1]) for (_, b), (c, _) in zip(posts, posts[1:])]
        E.push(m)
        hk.flat_face(E, 0.0, L, z0, ztop, mo["mat"], holes=panels, cell=0.8)
        hk.flat_face(E, 0.0, L, z0, ztop, mo["inner"], y=t, inward=True)
        hk.rect(E, (0.0, 0.0, ztop), (L, 0.0, ztop), (L, t, ztop), (0.0, t, ztop), mo["mat"], (0, 0, 1))
        for p0, p1, pz0, pz1 in panels:
            hk.louvres(E, p0, p1, pz0, pz1, lv["mat"], lv["mat"], depth=lv["rec"], pitch=lv["pitch"])
            xc = (p0 + p1) / 2
            hk.block(E, xc - lv["stile"] / 2, xc + lv["stile"] / 2, -0.01, lv["rec"], pz0, pz1, mo["mat"], faces="xXy")
        sl = mo["sill"]
        hk.block(E, -0.03, L + 0.03, -sl["proud"], 0.0, sl["z"][0], sl["z"][1], mo["mat"], faces="xXyzZ")
        E.pop()
    # gable ends: plank cladding from z0 up under the monitor roof, battens from the main roof's slates up
    D = yb - yf
    for left in (True, False):
        m, L = gk.wall_frame((xl, yb), (xl, yf)) if left else gk.wall_frame((xr, yf), (xr, yb))

        def hy(u, left=left):
            return yb - u if left else yf + u
        us = sorted({0.0, L} | {(yb - p[0]) if left else (p[0] - yf) for p in mprof if yf < p[0] < yb})
        outline = [(u, under(hy(u))) for u in us]
        E.push(m)
        hk.outline_face(E, outline, z0, mo["planks"]["mat"])
        hk.outline_face(E, [(u, z - 0.01) for u, z in outline], z0, mo["inner"], y=t, inward=True)
        pb = mo["planks"]
        n = int(L // pb["pitch"])
        for k in range(1, n + 1):
            u = L * k / (n + 1)
            zb = roof_z(prof, hy(u)) - 0.02
            zt = hk.outline_at(outline, u) - 0.01
            if zt > zb:
                hk.block(E, u - pb["w"] / 2, u + pb["w"] / 2, -pb["proud"], 0.0, zb, zt, pb["mat"], faces="xXyZ")
        E.pop()
    # the monitor's roof
    E.push(gk.translate(xl, yf, 0.0))
    n = len(hulls)
    mansard_roof(E, {"width": xr - xl, "depth": D, "ceiling": z0 + 0.3, "roof": mr}, [(y - yf, z) for y, z in mprof], hulls)
    hulls[n:] = [xf(E, h) for h in hulls[n:]]
    E.pop()
    rc = mr.get("ridge_cap")
    yr, zr = max(mprof, key=lambda p: p[1])
    if rc:
        hk.block(E, xl - mr["overhang"] - 0.01, xr + mr["overhang"] + 0.01, yr - rc[0], yr + rc[0], zr - rc[0] * 1.2, zr + rc[1], mr["mat"],
                 faces="xXyYZ")
    if mr.get("barge"):
        barn_verge(E, xl - mr["overhang"], mprof, mth, "left", mr["barge"])
        barn_verge(E, xr + mr["overhang"], mprof, mth, "right", mr["barge"])


def build_townhouse_barn(spec):
    W, D, F0, CEIL = spec["width"], spec["depth"], spec["floor"], spec["ceiling"]
    wl = spec["wall"]
    t, mat = wl["t"], wl["mat"]
    rf = spec["roof"]
    th = rf["thick"]
    prof = sorted(tuple(p) for p in rf["profile"])

    def under(y):
        return roof_z(prof, y) - th
    E, I = hk.Builder(hk.MATERIALS, seed=11), hk.Builder(hk.MATERIALS, seed=12)
    hulls = []
    fr = spec["frame"]
    imat = fr["mat"]
    ws = spec["window_style"]
    dr = spec["door"]
    for side in ("front", "right", "back", "left"):
        m, L = hk.facade_frame(side, W, D)
        sd = spec["sides"].get(side, {})
        gable = side in ("right", "left")
        ztop = under(0.0)                                         # the eave line (front and back alike)
        outline = [(0.0, ztop), (L / 2, under(D / 2)), (L, ztop)] if gable else None
        wins = [tuple(w) for w in sd.get("windows", [])]
        vents = [tuple(w) for w in sd.get("vents", [])]
        door = dr if dr["side"] == side else None
        cut = [(*door["x"], 0.0, door["h"])] if door else []
        E.push(m)
        I.push(m)
        # outer face, core, inner face; a gable's sloping part starts 0.30 below the eave line (outline_face drops a
        # strip whose top meets its foot at one end, as it would at the eave corners)
        zf = ztop - 0.30 if gable else ztop
        lo_holes = [h for h in wins + vents + cut if h[2] < zf]
        hk.flat_face(E, 0.0, L, 0.0, zf, mat, holes=lo_holes, cell=0.8)
        hk.wall_core(E, L, 0.0, zf, t, holes=[h for h in wins + cut if h[2] < zf])
        hk.flat_face(I, t, L - t, F0, zf, "Plaster", holes=[(h[0], h[1], max(h[2], F0), h[3]) for h in wins + cut if h[2] < zf],
                     y=t, inward=True)
        if gable:
            hi = [h for h in wins + vents if h[2] >= zf]
            hk.outline_face(E, outline, zf, mat, holes=hi)
            for yc, inward in ((t / 2 - 0.001, False), (t / 2 + 0.001, True)):
                hk.outline_face(E, outline, zf, "Plaster", holes=[h for h in wins if h[2] >= zf], y=yc, inward=inward, var=0.2)
            hk.outline_face(I, [(x, z - 0.03) for x, z in outline], zf, "Plaster", holes=[h for h in wins if h[2] >= zf], y=t,
                            inward=True)
        for w in wins:
            barn_window(E, I, w, t, "window", ws)
        for w in vents:
            barn_window(E, I, w, t, "vent", ws)
        # the iron frame: corner plates, gussets, bands, rivets
        cw, pr = (fr["side_w"], fr["side_proud"]) if gable else (fr["post_w"], fr["post_proud"])
        x_ext = 0.0 if gable else fr["side_proud"]                 # the front/back plates cover the corner's end
        pz1 = fr["side_top"] if gable else fr["post_top"]
        for a, b in ((-x_ext, cw), (L - cw, L + x_ext)):
            hk.block(E, a, b, -pr, 0.0, 0.0, pz1, imat, faces="xXyzZ")
            barn_rivets(E, max(a, 0.0), min(b, L), 0.25, pz1 - 0.1, -pr, imat, fr["rivet_pitch"][0], "z")
        gu, gh = fr["gusset"]
        gp = pr - 0.02
        hk.ring_plate(E, [(cw, 0.0), (cw + gu, 0.0), (cw, gh)], None, -gp, 0.0, imat)
        hk.ring_plate(E, [(L - cw - gu, 0.0), (L - cw, 0.0), (L - cw, gh)], None, -gp, 0.0, imat)
        for bd in fr["bands"]:
            if side in bd["sides"]:
                bz0, bz1 = bd["z"]
                hk.block(E, cw, L - cw, -bd["proud"], 0.0, bz0, bz1, imat, faces="yzZ")
                barn_rivets(E, cw, L - cw, bz0, bz1, -bd["proud"], imat, fr["rivet_pitch"][1], "x")
        # the doorway: reveals, threshold, the track, two sliding leaves (built closed, meeting at `meet`)
        if door:
            x0, x1 = door["x"]
            zh = door["h"]
            hk.reveal(E, (x0, x1, 0.0, zh), 0.0, t, mat, sides="lrt")
            lf = door["leaf"]
            ly, lt = lf["y"], lf["t"]
            hk.block(E, x0, x1, ly, t, 0.0, F0, mat, faces="xXyZ")
            tr = door["track"]
            hk.block(E, tr["x"][0], tr["x"][1], tr["y"][0], tr["y"][1], tr["z"][0], tr["z"][1], tr["mat"], faces="xXyYzZ")
            for bx in tr["brackets"]:
                hk.block(E, bx - 0.04, bx + 0.04, tr["y"][1], -door.get("band_proud", 0.08), tr["z"][0] + 0.02, tr["z"][1] - 0.02, imat,
                         faces="xXzZ")
            mt, w, h = lf["meet"], lf["w"], lf["h"]
            for left in (True, False):
                hx = mt - w if left else mt + w

                def make(B, w=w, h=h, left=left):
                    hk.braced_leaf(B, w, h, lf["mat"], lf["iron"], t=lt, planks=lf["planks"], frame=lf["frame"], brace=lf["brace"],
                                   diag="\\" if left else "/", handle="r" if left else "l", hang_h=lf["hang_h"])
                separate_leaf(E, hx, left, w, h, ly, F0, lt, make, seed=31 + len(DOORS), slide=-lf["slide"] if left else lf["slide"])
            hulls += [xf(E, hk.box_pts(0.0, x0, 0.0, t, 0.0, ztop)), xf(E, hk.box_pts(x1, L, 0.0, t, 0.0, ztop)),
                      xf(E, hk.box_pts(x0, x1, 0.0, t, zh, ztop))]
        else:
            hulls.append(xf(E, hk.box_pts(0.0, L, 0.0, t, 0.0, ztop)))
        if gable:
            hulls.append(xf(E, [(x, y, z) for x, z in outline for y in (0.0, t)]))
        E.pop()
        I.pop()
    # the main roof, its ridge cap and bargeboards
    n = len(hulls)
    mansard_roof(E, {"width": W, "depth": D, "ceiling": CEIL, "roof": rf}, prof, hulls)
    rc = rf.get("ridge_cap")
    yr, zr = max(prof, key=lambda p: p[1])
    ov = rf["overhang"]
    if rc:
        hk.block(E, -ov - 0.01, W + ov + 0.01, yr - rc[0], yr + rc[0], zr - rc[0] * 1.2, zr + rc[1], rf["mat"], faces="xXyYZ")
    if rf.get("barge"):
        barn_verge(E, -ov, prof, th, "left", rf["barge"])
        barn_verge(E, W + ov, prof, th, "right", rf["barge"])
    barn_monitor(E, spec, hulls)
    for bl in spec.get("blocks", []):
        hk.block(E, *bl[:7], faces=bl[7] if len(bl) > 7 else "xXyYzZ")
    # inside: one empty room under a flat ceiling
    hk.rect(I, (t, t, F0), (W - t, t, F0), (W - t, D - t, F0), (t, D - t, F0), "Timber", (0, 0, 1))
    hk.rect(I, (t, t, CEIL), (W - t, t, CEIL), (W - t, D - t, CEIL), (t, D - t, CEIL), "Plaster", (0, 0, -1))
    hulls.append(hk.box_pts(t, W - t, t, D - t, -0.3, F0))
    return E, I, hulls


def audit_setup_barn(spec):
    """Outside eyes only (street, low at the doors, the sides, the back, high up, above, level with the louvres);
    planes in the room four ways, in the attic along the ridge and across, in the monitor."""
    W, D, F0, CEIL = spec["width"], spec["depth"], spec["floor"], spec["ceiling"]
    t = spec["wall"]["t"]
    th = spec["roof"]["thick"]
    prof = sorted(tuple(p) for p in spec["roof"]["profile"])
    yr, zr = max(prof, key=lambda p: p[1])
    mo = spec["monitor"]
    mx0, mx1 = mo["x"]
    my0, my1 = mo["y"]
    mprof = sorted(tuple(p) for p in mo["roof"]["profile"])
    mzr = max(z for _, z in mprof)
    dx0, dx1 = spec["door"]["x"]
    dc = (dx0 + dx1) / 2
    lz = sum(mo["louvre"]["z"]) / 2
    street = [("street left", (1.5, -9.0, 1.7)), ("street mid", (W / 2, -10.0, 1.7)), ("street right", (W - 1.5, -9.0, 1.7)),
              ("door low", (dc, -2.0, 0.2)), ("door edge left", (dx0 - 1.5, -0.6, 1.6)), ("door edge right", (dx1 + 1.5, -0.6, 1.6)),
              ("door top", (dc, -1.0, 4.6)), ("street high", (W / 2, -14.0, 12.0)), ("street very high", (W / 2, -12.0, 18.0)),
              ("street window", (2.5, -4.0, 5.3)), ("street vent", (7.0, -3.0, 5.3))]
    sides = [("left", (-8.0, D / 2, 1.7)), ("left high", (-10.0, D / 2, 9.0)), ("left vent", (-3.0, D / 2, 8.0)),
             ("right", (W + 8.0, D / 2, 1.7)), ("right high", (W + 10.0, D / 2, 10.0)), ("right vent", (W + 3.0, D / 2, 8.0))]
    back = [("back", (W / 2, D + 8.0, 1.7)), ("back high", (W / 2, D + 10.0, 10.0)), ("back window", (3.0, D + 4.0, 5.3))]
    above = [("above", (W / 2, D / 2, 20.0)), ("above front", (W / 2, -6.0, 16.0)), ("above back", (W / 2, D + 6.0, 16.0)),
             ("above left", (-6.0, D / 2, 15.0)), ("above right", (W + 6.0, D / 2, 15.0))]
    louv = [("louvres front", (W / 2, -10.0, lz)), ("louvres front near", (4.0, my0 - 1.2, lz + 0.3)),
            ("louvres back", (W / 2, D + 10.0, lz)), ("monitor end left", (mx0 - 1.5, D / 2, 11.0)), ("monitor end right", (mx1 + 1.5, D / 2, 11.0))]
    outside = street + sides + back + above + louv
    zt = CEIL - 0.05
    return [("room front", (0.0, t + 0.05, 0.0), (1, 0, 0), (t + 0.05, W - t - 0.05, F0 + 0.05, zt), 0.08, outside),
            ("room back", (0.0, D - t - 0.05, 0.0), (1, 0, 0), (t + 0.05, W - t - 0.05, F0 + 0.05, zt), 0.08, outside),
            ("room left", (t + 0.05, 0.0, 0.0), (0, 1, 0), (t + 0.05, D - t - 0.05, F0 + 0.05, zt), 0.08, outside),
            ("room right", (W - t - 0.05, 0.0, 0.0), (0, 1, 0), (t + 0.05, D - t - 0.05, F0 + 0.05, zt), 0.08, outside),
            ("attic", (0.0, yr, 0.0), (1, 0, 0), (0.3, W - 0.3, CEIL + 0.05, zr - th - 0.1), 0.08, outside),
            ("attic front", (0.0, 1.0, 0.0), (1, 0, 0), (0.3, W - 0.3, CEIL + 0.05, roof_z(prof, 1.0) - th - 0.1), 0.08, outside),
            ("attic across", (W / 2, 0.0, 0.0), (0, 1, 0), (t + 0.05, D - t - 0.05, CEIL + 0.05, roof_z(prof, t + 0.05) - th - 0.05), 0.08, outside),
            ("attic ridge across", (W / 2, 0.0, 0.0), (0, 1, 0), (yr - 1.2, yr + 1.2, CEIL + 0.05, roof_z(prof, yr - 1.2) - th - 0.05), 0.08, outside),
            ("monitor", (0.0, (my0 + my1) / 2, 0.0), (1, 0, 0), (mx0 + 0.2, mx1 - 0.2, zr + 0.05, mzr - mo["roof"]["thick"] - 0.1), 0.08, outside),
            ("monitor across", (W / 2 + 0.37, 0.0, 0.0), (0, 1, 0), (my0 + mo["t"] + 0.05, my1 - mo["t"] - 0.05, roof_z(prof, my0 + 0.3) + 0.1,
                                                               roof_z(mprof, my0 + mo["t"] + 0.05) - mo["roof"]["thick"] - 0.05), 0.08, outside)]


def shots_barn(spec):
    W, D = spec["width"], spec["depth"]
    H = max(p[1] for p in spec["monitor"]["roof"]["profile"])
    dc = sum(spec["door"]["x"]) / 2
    return [("iso", (W + 14.0, -18.0, 13.0), (W / 2, D / 2, H / 2), 35, 1400, 1300),
            ("iso_left", (-14.0, -16.0, 11.0), (W / 2, D / 2, H / 2), 35, 1400, 1300),
            ("front", (W / 2, -50.0, H / 2), (W / 2, 0.0, H / 2), 25, 1400, 1100),
            ("right", (W + 45.0, D / 2, H / 2), (W, D / 2, H / 2), 25, 1000, 1100),
            ("door", (dc, -7.0, 2.0), (dc, 0.0, 2.0), 30, 1200, 1000),
            ("monitor", (W / 2 + 3.0, -5.0, 12.0), (W / 2, D / 2 - 1.0, 9.8), 30, 1300, 1000),
            ("back", (W / 2 - 6.0, D + 24.0, 9.0), (W / 2, D / 2, 5.0), 35, 1300, 1300)]


# ---------------------------------------------------------------------------------------------
# townhouse_cluster (house #27, TannersTiledTenement): joined blocks of different heights, built from free lists in
# house space. `walls`: each one a jetty_wall (stone or framed, windows, `holes`, `panels`, posts, rails, plates,
# braces) standing on the plan line a -> b (outside on the right of a -> b), from z0 up to a height `top` or under
# the highest of the named `roofs`; optional plank `doors` in stone surrounds (separate leaves), window `dress` (sill
# and head stones), wall `blocks`, a `lid` on its top. `roofs`: gable roofs (mansard_roof) with the ridge along house
# x or y, a free profile across, an overhang per end, ridge caps, bargeboards. Jetty `soffits`, `joists` (rows of
# joist ends), `braces3d` (jetty brackets), `chimneys` (house_kit.chimney), free `blocks`, the inside floors and
# ceilings, `hull_boxes`; audit eyes and planes and the clay-render shots come from the spec too.
# ---------------------------------------------------------------------------------------------
def cluster_roof_under(rf, x, y):
    """Underside of the roof rf at house (x, y), or None outside it (along the ridge with its overhangs, across its
    profile)."""
    along, across = (x, y) if rf["axis"] == "x" else (y, x)
    a0, a1 = rf["walls"]
    ol, oh = rf["overhang"]
    if along < a0 - ol - 1e-9 or along > a1 + oh + 1e-9:
        return None
    prof = sorted(tuple(p) for p in rf["profile"])
    if across < prof[0][0] - 1e-9 or across > prof[-1][0] + 1e-9:
        return None
    return roof_z(prof, across) - rf["thick"]


def cluster_top(spec, wl, L, a, b):
    """A wall's top: its height `top`, or (with "roofs": [names]) an outline [(u, z), ...] under the highest of those
    roofs, with points at every profile point, extent end and crossing of two roofs along the wall."""
    if "roofs" not in wl:
        return wl["top"]
    rfs = [spec["roofs"][n] for n in wl["roofs"]]
    d = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)

    def at(u):
        return a[0] + d[0] * u, a[1] + d[1] * u

    def vals(u):
        return [(v, i) for i, v in enumerate(cluster_roof_under(rf, *at(u)) for rf in rfs) if v is not None]
    us = {0.0, L}
    for rf in rfs:
        k = 0 if rf["axis"] == "y" else 1                  # the coordinate across the ridge: x for axis y, y for axis x
        for c, _ in rf["profile"]:
            if abs(d[k]) > 1e-9 and 0.0 < (c - a[k]) / d[k] < L:
                us.add((c - a[k]) / d[k])
        if abs(d[1 - k]) > 1e-9:
            for e in (rf["walls"][0] - rf["overhang"][0], rf["walls"][1] + rf["overhang"][1]):
                if 0.0 < (e - a[1 - k]) / d[1 - k] < L:
                    us.add((e - a[1 - k]) / d[1 - k])
    us = sorted(us)
    extra = []
    for ua, ub in zip(us, us[1:]):
        va, vb = vals(ua + 1e-6), vals(ub - 1e-6)
        if va and vb and max(va)[1] != max(vb)[1]:          # another roof is highest at the far end: find the crossing
            lo, hi, ia = ua + 1e-6, ub - 1e-6, max(va)[1]
            for _ in range(50):
                mid = (lo + hi) / 2
                lo, hi = (mid, hi) if max(vals(mid))[1] == ia else (lo, mid)
            extra.append((lo + hi) / 2)
    out = []
    for u in sorted(set(us) | set(extra)):
        v = vals(min(max(u, 1e-6), L - 1e-6))
        out.append((u, max(v)[0] if v else wl.get("top", 0.0)))
    return out


def cluster_span_hull(E, outline, u0, u1, zb, t):
    """Collision hull of a wall's part u0..u1 from zb up to its top outline (wall coordinates, house space out)."""
    pts = [(u0, hk.outline_at(outline, u0)), (u1, hk.outline_at(outline, u1))] + [(u, z) for u, z in outline if u0 < u < u1]
    return xf(E, [(u, y, z) for u, z in pts for y in (0.0, t)] + [(u, y, zb) for u in (u0, u1) for y in (0.0, t)])


def cluster_walls(E, I, spec, hulls):
    ws0, F0 = spec["window_style"], spec["floor"]
    for wl in spec["walls"]:
        a, b = tuple(wl["a"]), tuple(wl["b"])
        m, L = gk.wall_frame(a, b)
        top = cluster_top(spec, wl, L, a, b)
        outline = top if isinstance(top, list) else [(0.0, top), (L, top)]
        ws = dict(ws0, **wl.get("ws", {}))
        z0, t = wl["z0"], wl["t"]
        drs = wl.get("doors", [])
        bars = wl.get("barred", [])              # house #29: barred windows [[x0, x1, z0, z1, cols, rows], ...]
        w2 = dict(wl, holes=wl.get("holes", []) + [[d["x"][0], d["x"][1], z0, d["h"]] for d in drs] + [b[:4] for b in bars])
        E.push(m)
        I.push(m)
        n = len(hulls)
        jetty_wall(E, I, w2, L, z0, top, t, ws, hulls)
        if drs:                                  # the doorways stay open in the collision: the wall beside and over them
            del hulls[n:]
            cuts = sorted((d["x"][0], d["x"][1], d["h"]) for d in drs)
            u = 0.0
            for x0, x1, zh in cuts:
                hulls.append(cluster_span_hull(E, outline, u, x0, z0, t))
                hulls.append(cluster_span_hull(E, outline, x0, x1, zh, t))
                u = x1
            hulls.append(cluster_span_hull(E, outline, u, L, z0, t))
            for d in drs:                        # house #28: a raised doorway's threshold blocks below its sill
                if d.get("sill", F0) > z0 + 0.05:
                    hulls.append(xf(E, hk.box_pts(d["x"][0], d["x"][1], 0.0, t, z0, d["sill"])))
        for d in drs:                            # a plank door in a stone surround (as saw_ground's), its leaf separate
            x0, x1, zh = d["x"][0], d["x"][1], d["h"]
            fw, fp, fmat = d["frame"][0], d["frame"][1], d["frame_mat"]
            ly, lt = d["leaf_y"], d["leaf_t"]
            ds = d.get("sill", F0)               # house #28: the leaf's foot and the threshold's top (a raised door)
            if d.get("arch"):                    # house #29: a round-headed doorway (radius half the width, its top at h):
                r = (x1 - x0) / 2                # jambs and an arch ring `frame` [w, proud] round it, spandrels in the
                zs, xc = zh - r, (x0 + x1) / 2   # wall's infill, reveals and soffit back past the leaf, an arched leaf
                hk.arched_opening(E, I, xc, z0, zs, r, t, ly, fmat, trim=fmat, ring_w=fw, proud=fp, sill_h=0.0,
                                  inner_from=ly + lt, spandrel=wl.get("infill", "Plaster"))
                hk.block(E, x0, x1, -fp, t, z0, ds, fmat, faces="yZ")            # threshold
                w, h = x1 - x0 - 0.01, zh - ds - 0.005
                left = d.get("hinge", "left") == "left"

                def make(B, w=w, h=h, left=left, d=d, hs=zs - ds):
                    loft_arched_leaf(B, w, h, hs, d, left)
                separate_leaf(E, (x0 + 0.005) if left else (x1 - 0.005), left, w, h, ly, ds, lt, make, seed=31 + len(DOORS))
                continue
            for ua, ub in ((x0 - fw, x0), (x1, x1 + fw)):
                hk.block(E, ua, ub, -fp, 0.0, z0, zh, fmat, faces="xXyZ")
            hk.block(E, x0 - fw, x1 + fw, -fp, 0.0, zh, zh + fw, fmat, faces="xXyzZ")
            hk.reveal(E, (x0, x1, z0, zh), -fp, ly, fmat, sides="lrt")
            hk.reveal(I, (x0, x1, ds, zh), ly + lt, t, "Plaster", sides="lrt")
            hk.block(E, x0, x1, -fp, t, z0, ds, fmat, faces="yZ")                # threshold
            h = zh - ds - 0.005
            # house #28: "pair" = two leaves meeting in the middle, hinged at both jambs
            leaves = [(x0, x1, d.get("hinge", "left") == "left")] if not d.get("pair") else \
                [(x0, (x0 + x1) / 2, True), ((x0 + x1) / 2, x1, False)]
            for la, lb, left in leaves:
                w = lb - la - (0.01 if not d.get("pair") else 0.005)

                def make(B, w=w, h=h, left=left, d=d):
                    hk.plank_leaf(B, w, h, d["mat"], d["iron"], t=d["leaf_t"], planks=d["planks"], straps=tuple(d["straps"]),
                                  hinge="l" if left else "r", ring=d.get("ring", 0.45))
                separate_leaf(E, (la + 0.005) if left else (lb - 0.005), left, w, h, ly, ds, lt, make, seed=31 + len(DOORS))
        dr = wl.get("dress")                     # sill and head stones round the windows: [h, proud, ext] each
        if dr:
            for x0, x1, wz0, wz1, _, _ in wl.get("windows", []):
                sh, sp, se = dr["sill"]
                hk.block(E, x0 - se, x1 + se, -sp, 0.0, wz0 - sh, wz0, dr["mat"], faces="xXyzZ")
                hh, hp, he = dr["head"]
                hk.block(E, x0 - he, x1 + he, -hp, 0.0, wz1, wz1 + hh, dr["mat"], faces="xXyzZ")
                if dr.get("jamb"):               # house #28: jamb stones [w, proud] between sill and head
                    jw, jp = dr["jamb"]
                    for ja, jb in ((x0 - jw, x0), (x1, x1 + jw)):
                        hk.block(E, ja, jb, -jp, 0.0, wz0, wz1, dr["mat"], faces="xXy")
        for bx0, bx1, wz0, wz1, c, r in bars:     # house #29: a flat frame round the hole, glass and iron bars at `depth`
            hk.barred_window(E, bx0, bx1, wz0, wz1, wl.get("bar_depth", 0.14), ws.get("reveal", "Trim"), wl.get("bar_frame", "Trim"),
                             "Glass", ws["frame"], cols=c, rows=r, fw=wl.get("bar_fw", 0.09))
            hk.reveal(I, (bx0, bx1, wz0, wz1), wl.get("bar_depth", 0.14), t, "Plaster")
        for bx0, bx1, by0, by1, bz0, bz1, bmat in wl.get("blocks", []):
            hk.block(E, bx0, bx1, by0, by1, bz0, bz1, bmat, faces="xXyzZ")
        if wl.get("lid"):                        # the top of a ground storey where the storey above stands back
            zt = top
            hk.rect(E, (0.0, 0.0, zt), (L, 0.0, zt), (L, t, zt), (0.0, t, zt), wl["lid"], (0, 0, 1))
        if wl.get("closed"):                     # house #28: the wall's top along its outline closed across its
            for (ua, za), (ub, zb) in zip(outline, outline[1:]):     # thickness (a crow-stepped gable's treads and risers)
                if ub - ua < 1e-9 and abs(zb - za) < 1e-9:
                    continue
                hk.rect(E, (ua, 0.0, za), (ub, 0.0, zb), (ub, t, zb), (ua, t, za), wl["closed"], (-(zb - za), 0.0, ub - ua))
        E.pop()
        I.pop()


def cluster_roofs(E, spec, hulls):
    """Every roof: mansard_roof in a frame whose local x runs along the ridge from the first wall and local y across
    from the first wall line (axis x: house x, from the front wall; axis y: house y, from the right-hand wall)."""
    for rf in spec.get("roofs", {}).values():
        prof = sorted(tuple(p) for p in rf["profile"])
        a0, a1 = rf["walls"]
        c0, c1 = rf["across"]
        ol, oh = rf["overhang"]
        if rf["axis"] == "x":
            m, lp = gk.translate(a0, c0, 0.0), [(c - c0, z) for c, z in prof]
        else:
            m, lp = gk.translate(c1, a0, 0.0) @ gk.rot_z(90.0), sorted((c1 - c, z) for c, z in prof)
        W, D = a1 - a0, c1 - c0
        E.push(m)
        n = len(hulls)
        mansard_roof(E, {"width": W, "depth": D, "ceiling": rf["ceiling"], "roof": dict(rf, overhang=max(ol, oh), over_lo=ol, over_hi=oh)},
                     lp, hulls)
        hulls[n:] = [xf(E, h) for h in hulls[n:]]
        rc = rf.get("ridge_cap")
        if rc:
            yr, zr = max(lp, key=lambda p: p[1])
            hk.block(E, -ol - 0.01, W + oh + 0.01, yr - rc[0], yr + rc[0], zr - rc[0] * 1.2, zr + rc[1], rf.get("cap_mat", rf["mat"]),
                     faces="xXyYZ")
        bg = rf.get("barge")
        if bg:
            for end in bg.get("ends", ["lo", "hi"]):
                barn_verge(E, -ol if end == "lo" else W + oh, lp, rf["thick"], "left" if end == "lo" else "right", bg)
        E.pop()


def build_townhouse_cluster(spec):
    E, I = hk.Builder(hk.MATERIALS, seed=11), hk.Builder(hk.MATERIALS, seed=12)
    hulls = []
    cluster_walls(E, I, spec, hulls)
    cluster_roofs(E, spec, hulls)
    for x0, x1, y0, y1, z, mat in spec.get("soffits", []):
        hk.rect(E, (x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), mat, (0, 0, -1))
    for j in spec.get("joists", []):             # a row of joist ends along x or y, `pitch` apart, `w` wide
        (x0, x1), (y0, y1), (z0, z1) = j["x"], j["y"], j["z"]
        along_x = j["along"] == "x"
        a, b = (x0, x1) if along_x else (y0, y1)
        n = max(1, int((b - a) // j["pitch"]))
        for k in range(n):
            c = a + (b - a) * (k + 0.5) / n
            bx = (c - j["w"] / 2, c + j["w"] / 2) if along_x else (x0, x1)
            by = (y0, y1) if along_x else (c - j["w"] / 2, c + j["w"] / 2)
            hk.block(E, *bx, *by, z0, z1, j["mat"], faces="xXyYz")
    for br in spec.get("braces3d", []):          # a straight timber bracket between two house points
        (ax, ay, az), (bx, by, bz) = br["a"], br["b"]
        m, L = gk.wall_frame((ax, ay), (bx, by))
        E.push(m)
        gk.bar(E, br["mat"], (0.0, az), (L, bz), br["w"], -br["t"] / 2, br["t"] / 2)
        E.pop()
    for ch in spec.get("chimneys", []):
        hulls += hk.chimney(E, *ch["x"], *ch["y"], ch["z0"], ch["z1"], ch["mat"], ch["cap_mat"], "Clay", pots=ch["pots"],
                            cap_h=ch.get("cap_h", 0.26), pot_h=ch.get("pot_h", 0.73), pot_r=ch.get("pot_r", 0.13))
    for bl in spec.get("blocks", []):
        hk.block(E, *bl[:7], faces=bl[7] if len(bl) > 7 else "xXyYzZ")
    for o in spec.get("oriels", []):             # house #28: keep_oriel bays on a wall line "wall" [a, b] (its plan in
        m, _ = gk.wall_frame(tuple(o["wall"][0]), tuple(o["wall"][1]))       # that wall's coordinates, out = -y)
        E.push(m)
        n = len(hulls)
        keep_oriel(E, {"oriel": o}, hulls)
        hulls[n:] = [xf(E, h) for h in hulls[n:]]
        E.pop()
    for lt in spec.get("lathes", []):            # house #28: turned pieces about an upright axis at "c" [x, y]: "runs"
        E.lathe([[tuple(p) for p in lt["runs"]]], lt["mat"], segs=lt.get("segs", 24), center=(lt["c"][0], lt["c"][1], 0.0),
                smooth=lt.get("smooth", True))   # [[r, z], ...] bottom to top; optional "hull" [r, z0, z1] as a box
        if lt.get("hull"):
            r, hz0, hz1 = lt["hull"]
            hulls.append(hk.box_pts(lt["c"][0] - r, lt["c"][0] + r, lt["c"][1] - r, lt["c"][1] + r, hz0, hz1))
    if spec.get("props"):                        # house #28: kiln_props (barrels, pots, blocks, wedges, logs)
        kiln_props(E, spec, hulls)
    for tb in spec.get("tubes", []):             # house #30: round pipes along a polyline {pts, r, mat, sides}: one straight
        P = [np.asarray(p, dtype=np.float64) for p in tb["pts"]]      # tube per leg, its ends run on by r at every bend
        r = tb["r"]                              # so the joints close (a single bent tube can turn its normals inwards)
        for k, (pa, pb) in enumerate(zip(P, P[1:])):
            dv = (pb - pa) / max(np.linalg.norm(pb - pa), 1e-9)
            qa = pa - dv * r * (1 if k > 0 else 0)
            qb = pb + dv * r * (1 if k < len(P) - 2 else 0)
            E.tube([tuple(qa), tuple(qb)], r, tb["mat"], sides=tb.get("sides", 12))
    # house #29: bands round plan polygons (plinths, string courses, cornices), roofs of plane facets (a polygonal
    # cone, a hipped roof) with ribs, fascia and soffit, lanterns hanging from wall brackets, polygon floors and ceilings
    for bd in spec.get("bands", []):
        hk.poly_band(E, bd["plan"], bd["z"][0], bd["z"][1], bd["mat"], bd["out"], top_in=bd.get("top_in"), bot_in=bd.get("bot_in"),
                     breaks=[tuple(b) for b in bd.get("breaks", [])])
        if bd.get("hull"):
            hulls.append([(x, y, z) for x, y in hk.poly_offset(bd["plan"], bd["out"]) for z in bd["z"]])
    for fr in spec.get("facet_roofs", []):
        h = hk.facet_roof(E, fr["eave"], fr["top"], fr["z"], fr["zt"], fr["mat"], rib_mat=fr.get("rib_mat"), ribs=fr.get("ribs", 0),
                          rib=tuple(fr.get("rib", (0.08, 0.05))), wall=fr.get("wall"), soffit_z=fr.get("soffit_z"),
                          fascia=fr.get("fascia"), skip=tuple(fr.get("skip", ())))
        if fr.get("hull", True):
            hulls.append(h)
    for ln in spec.get("lanterns", []):          # {wall [a, b], u, out, z (the arm), iron, glass}
        m, _ = gk.wall_frame(tuple(ln["wall"][0]), tuple(ln["wall"][1]))
        E.push(m)
        hk.hanging_lantern(E, ln["u"], 0.0, ln["z"], ln["out"], ln.get("iron", "Metal"), ln.get("glass", "Lamp"))
        E.pop()
    for plan, z in spec.get("poly_floors", []):
        I.fan([(x, y, z) for x, y in plan], "Timber", (0, 0, 1))
    for plan, z in spec.get("poly_ceilings", []):
        I.fan([(x, y, z) for x, y in plan], "Plaster", (0, 0, -1))
    for x0, x1, y0, y1, z in spec.get("floors", []):
        hk.rect(I, (x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), "Timber", (0, 0, 1))
    for x0, x1, y0, y1, z in spec.get("ceilings", []):
        hk.rect(I, (x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), "Plaster", (0, 0, -1))
    for box in spec.get("hull_boxes", []):
        hulls.append(hk.box_pts(*box))
    return E, I, hulls


def audit_setup_cluster(spec):
    """Eyes and planes straight from the spec's "audit": {"eyes": [[name, [x, y, z]]], "planes": [[name, origin, u
    direction, [u0, u1, z0, z1], step]]}; every plane is checked against every eye."""
    au = spec["audit"]
    eyes = [(n, tuple(p)) for n, p in au["eyes"]]
    return [(n, tuple(o), tuple(u), tuple(r), s, eyes) for n, o, u, r, s in au["planes"]]


def shots_cluster(spec):
    return [(n, tuple(p), tuple(a), f, w, h) for n, p, a, f, w, h in spec["shots"]]


BUILDERS = {"townhouse_flat": build_townhouse_flat, "townhouse_gable": build_townhouse_gable, "townhouse_terrace": build_townhouse_terrace,
            "townhouse_mansard": build_townhouse_mansard, "townhouse_zinc": build_townhouse_zinc, "townhouse_jetty": build_townhouse_jetty,
            "townhouse_loft": build_townhouse_loft, "townhouse_stack": build_townhouse_stack, "townhouse_tavern": build_townhouse_tavern,
            "townhouse_gate": build_townhouse_gate, "townhouse_clocktower": build_townhouse_clocktower, "townhouse_keep": build_townhouse_keep,
            "townhouse_kiln": build_townhouse_kiln, "townhouse_observatory": build_townhouse_observatory,
            "townhouse_temple": build_townhouse_temple, "townhouse_library": build_townhouse_library,
            "townhouse_canal": build_townhouse_canal, "townhouse_forge": build_townhouse_forge,
            "townhouse_foundry": build_townhouse_foundry, "townhouse_bakery": build_townhouse_bakery,
            "townhouse_sawtooth": build_townhouse_sawtooth, "townhouse_barn": build_townhouse_barn,
            "townhouse_cluster": build_townhouse_cluster}


# ---------------------------------------------------------------------------------------------
# audit eyes and planes, renders
# ---------------------------------------------------------------------------------------------
def audit_setup_gable(spec):
    """Outside eyes only (the door is closed, nobody stands inside): street, both sides, the lower town, above."""
    W, D, t = spec["width"], spec["depth"], spec["wall"]
    top = spec["front"]["top"] - 0.05
    outline, eave = gable_outline(spec)
    street = [("lane left", (1.0, -4.5, 1.7)), ("lane door", (4.0, -4.5, 1.7)), ("lane right", (7.0, -4.5, 1.7)),
              ("lane high", (4.0, -6.0, 9.0)), ("lane low left", (-1.5, -2.5, 1.0))]
    return [("front", (0.0, t / 2, 0.0), (1, 0, 0), (0.03, W - 0.03, 0.02, top), 0.03, street),
            ("right", (W - t / 2, 0.0, 0.0), (0, 1, 0), (0.03, D - 0.03, 0.02, top), 0.04,
             [("plaza", (W + 6.0, D / 2, 1.7)), ("plaza front", (W + 4.0, -3.0, 6.0))]),
            ("left", (t / 2, 0.0, 0.0), (0, 1, 0), (0.03, D - 0.03, 0.02, top), 0.04,
             [("left side", (-6.0, D / 2, 4.0)), ("left high", (-5.0, -2.0, 18.0))]),
            ("back", (0.0, D - t / 2, 0.0), (1, 0, 0), (0.03, W - 0.03, 0.02, eave - 0.05), 0.04,
             [("lower town", (4.0, D + 9.0, 6.0)), ("lower town left", (-2.0, D + 7.0, 12.0))]),
            ("roof front", (0.0, 1.2, 0.0), (1, 0, 0), (0.05, W - 0.05, 14.0, 15.7), 0.04,
             [("above front", (W / 2, -4.0, 22.0)), ("above", (W / 2, D / 2, 26.0))]),
            ("roof back", (0.0, D / 2 + 0.6, 0.0), (1, 0, 0), (0.05, W - 0.05, 14.0, 15.9), 0.04,
             [("above back", (W / 2, D + 5.0, 22.0)), ("above", (W / 2, D / 2, 26.0))])]


def shots_gable(spec):
    W, D = spec["width"], spec["depth"]
    H = spec["roof"]["ridge"]
    return [("iso", (W + 9.0, -14.0, 12.0), (W / 2, D / 2, H / 2), 35, 1200, 1600),
            ("front_eye", (W / 2 - 1.0, -5.0, 1.7), (W / 2, 0.0, 6.0), 18, 1200, 1500),
            ("door_close", (4.0, -3.2, 2.2), (4.0, 0.0, 3.0), 24, 1200, 1200),
            ("roof", (W + 3.0, -4.0, H + 6.0), (W / 2, D / 2, H - 1.0), 28, 1400, 1000),
            ("back", (W / 2 - 4.0, D + 16.0, 6.0), (W / 2, D / 2, H / 2), 35, 1000, 1500)]


def audit_setup_terrace(spec):
    """Outside eyes only: street (through the balcony iron), both sides, the lower town, above the roof."""
    W, D, t = spec["width"], spec["depth"], spec["wall"]
    top = spec["top"] - 0.05
    street = [("lane left", (1.0, -4.5, 1.7)), ("lane door", (4.0, -4.5, 1.7)), ("lane right", (7.0, -4.5, 1.7)),
              ("lane high", (4.0, -6.0, 9.0)), ("lane low left", (-1.5, -2.5, 1.0))]
    return [("front", (0.0, t / 2, 0.0), (1, 0, 0), (0.03, W - 0.03, 0.02, top), 0.03, street),
            ("right", (W - t / 2, 0.0, 0.0), (0, 1, 0), (0.03, D - 0.03, 0.02, top), 0.04,
             [("plaza", (W + 6.0, D / 2, 1.7)), ("plaza front", (W + 4.0, -3.0, 6.0))]),
            ("left", (t / 2, 0.0, 0.0), (0, 1, 0), (0.03, D - 0.03, 0.02, top), 0.04,
             [("left side", (-6.0, D / 2, 4.0)), ("left high", (-5.0, -2.0, 18.0))]),
            ("back", (0.0, D - t / 2, 0.0), (1, 0, 0), (0.03, W - 0.03, 0.02, top), 0.04,
             [("lower town", (4.0, D + 9.0, 6.0)), ("lower town left", (-2.0, D + 7.0, 12.0))]),
            ("roof", (0.0, D / 2, 0.0), (1, 0, 0), (0.05, W - 0.05, 0.05, top), 0.05,
             [("above", (W / 2 + 2.5, D / 2 + 2.0, top + 12.0)), ("above front", (W / 2, -4.0, top + 6.0))])]


def shots_terrace(spec):
    W, D = spec["width"], spec["depth"]
    H = spec["cupola"]["finial"]["top"] if spec.get("cupola") else spec["top"] + 1.5
    door = spec["facades"]["front"]["door"]
    dx = (door["x0"] + door["x1"]) / 2
    return [("iso", (W + 11.0, -17.0, 14.0), (W / 2, D / 2, H / 2), 35, 1200, 1600),
            ("front_eye", (W / 2 - 1.0, -6.0, 1.7), (W / 2, 0.0, 7.0), 16, 1200, 1500),
            ("door_close", (dx, -3.6, 2.0), (dx, 0.0, 2.2), 24, 1200, 1200),
            ("roof", (W + 4.0, -5.0, H + 2.0), (W / 2, D / 2, spec["top"] + 3.0), 28, 1400, 1100),
            ("back", (W / 2 - 4.0, D + 18.0, 7.0), (W / 2, D / 2, H / 2), 35, 1000, 1500)]


def audit_setup_mansard(spec):
    """Outside eyes only: street, both sides, the lower town; the gables and the attic under the roof from above."""
    W, D, t = spec["width"], spec["depth"], spec["wall"]
    top = spec["top"] - 0.05
    prof = mansard_profile(spec)
    th = spec["roof"]["thick"]
    street = [("lane left", (1.0, -4.5, 1.7)), ("lane door", (5.3, -4.5, 1.7)), ("lane right", (9.6, -4.5, 1.7)),
              ("lane high", (5.0, -6.0, 9.0)), ("lane low left", (-1.5, -2.5, 1.0))]
    above = [("above front", (W / 2, -4.0, 22.0)), ("above", (W / 2, D / 2, 26.0)), ("above back", (W / 2, D + 5.0, 22.0)),
             ("left high", (-5.0, -2.0, 18.0)), ("lane high", (5.0, -6.0, 9.0)), ("plaza high", (W + 6.0, -3.0, 14.0))]
    y_in = 1.6
    gz1 = roof_z(prof, y_in) - th - 0.1
    sides = [("plaza", (W + 6.0, D / 2, 1.7)), ("plaza front", (W + 4.0, -3.0, 6.0)), ("plaza high", (W + 6.0, -3.0, 14.0))]
    lefts = [("left side", (-6.0, D / 2, 4.0)), ("left high", (-5.0, -2.0, 18.0))]
    return [("front", (0.0, t / 2, 0.0), (1, 0, 0), (0.03, W - 0.03, 0.02, top), 0.03, street),
            ("right", (W - t / 2, 0.0, 0.0), (0, 1, 0), (0.03, D - 0.03, 0.02, top), 0.04, sides),
            ("left", (t / 2, 0.0, 0.0), (0, 1, 0), (0.03, D - 0.03, 0.02, top), 0.04, lefts),
            ("back", (0.0, D - t / 2, 0.0), (1, 0, 0), (0.03, W - 0.03, 0.02, top), 0.04,
             [("lower town", (5.0, D + 9.0, 6.0)), ("lower town left", (-2.0, D + 7.0, 12.0))]),
            ("gable right", (W - t / 2, 0.0, 0.0), (0, 1, 0), (y_in, D - y_in, top + 0.1, gz1), 0.05, sides),
            ("gable left", (t / 2, 0.0, 0.0), (0, 1, 0), (y_in, D - y_in, top + 0.1, gz1), 0.05, lefts),
            ("roof front", (0.0, 1.0, 0.0), (1, 0, 0), (0.05, W - 0.05, top + 0.1, roof_z(prof, 1.0) - th - 0.1), 0.06, above),
            ("roof mid", (0.0, D / 2, 0.0), (1, 0, 0), (0.05, W - 0.05, top + 0.1, spec["roof"]["ridge"] - th - 0.1), 0.06, above),
            ("roof back", (0.0, D - 1.0, 0.0), (1, 0, 0), (0.05, W - 0.05, top + 0.1, roof_z(prof, 1.0) - th - 0.1), 0.06,
             above + [("lower town", (5.0, D + 9.0, 6.0))])]


def shots_mansard(spec):
    W, D = spec["width"], spec["depth"]
    H = spec["roof"]["ridge"]
    dr = spec["shop"]["door"]
    dx = (dr["x0"] + dr["x1"]) / 2
    return [("iso", (W + 11.0, -17.0, 13.0), (W / 2, D / 2, H / 2), 35, 1200, 1600),
            ("front_eye", (W / 2 - 1.0, -6.0, 1.7), (W / 2, 0.0, 7.0), 16, 1200, 1500),
            ("door_close", (dx, -3.6, 1.8), (dx, 0.0, 1.6), 24, 1200, 1200),
            ("roof", (W + 4.0, -5.0, H + 3.0), (W / 2, D / 2, H - 2.5), 28, 1400, 1100),
            ("side", (W + 16.0, D / 2, 8.0), (W, D / 2, 8.5), 30, 1000, 1500),
            ("back", (W / 2 - 4.0, D + 18.0, 7.0), (W / 2, D / 2, H / 2), 35, 1000, 1500)]


def shots_zinc(spec):
    W, D = spec["width"], spec["depth"]
    H = spec["railing"]["post_top"]
    dr = spec["facades"]["front"]["arch_door"]
    dx = (dr["x0"] + dr["x1"]) / 2
    return [("iso", (W + 10.0, -15.0, 11.0), (W / 2, D / 2, H / 2), 35, 1200, 1600),
            ("front_eye", (W / 2 - 1.0, -6.0, 1.7), (W / 2, 0.0, 6.5), 16, 1200, 1500),
            ("door_close", (dx, -3.6, 1.8), (dx, 0.0, 2.2), 24, 1200, 1200),
            ("roof", (W + 4.0, -5.0, H + 3.0), (W / 2, D / 2, H - 2.5), 28, 1400, 1100),
            ("side", (W + 16.0, D / 2, 7.0), (W, D / 2, 7.5), 30, 1000, 1500),
            ("back", (W / 2 - 4.0, D + 18.0, 6.0), (W / 2, D / 2, H / 2), 35, 1000, 1500)]


def audit_setup_jetty(spec):
    """Outside eyes only: street (into the porch and up the jetties), both sides (through the passages), the lower
    town, above the roof. Planes run just inside the shell."""
    W, D = spec["width"], spec["depth"]
    prof = [tuple(p) for p in spec["roof"]["profile"]]
    th = spec["roof"]["thick"]
    CEIL = spec["ceiling"]
    ys = spec["ground"]["shop"]["y"] + spec["ground"]["shop"]["t"]
    street = [("lane left", (1.0, -4.5, 1.7)), ("lane door", (3.3, -4.5, 1.7)), ("lane right", (6.2, -4.5, 1.7)),
              ("lane high", (3.6, -6.0, 9.0)), ("lane low left", (-1.5, -2.5, 1.0)), ("lane low right", (W + 1.5, -2.5, 1.0))]
    rights = [("plaza", (W + 6.0, D / 2, 1.7)), ("plaza front", (W + 4.0, -3.0, 1.7)), ("plaza high", (W + 6.0, -3.0, 14.0)),
              ("passage right", (W + 3.0, 1.38, 1.5))]
    lefts = [("left side", (-6.0, D / 2, 4.0)), ("left high", (-5.0, -2.0, 18.0)), ("passage left", (-3.0, 1.38, 1.5))]
    above = [("above front", (W / 2, -5.0, 24.0)), ("above", (W / 2, D / 2, 28.0)), ("above back", (W / 2, D + 5.0, 24.0))]
    lower = [("lower town", (4.0, D + 9.0, 6.0)), ("lower town left", (-2.0, D + 7.0, 12.0))]
    return [("ground", (0.0, ys + 0.3, 0.0), (1, 0, 0), (0.5, W - 0.5, 0.05, 6.3), 0.04, street + rights[1:2] + rights[3:] + lefts[2:]),
            ("upper front", (0.0, 0.25, 0.0), (1, 0, 0), (0.1, W - 0.1, 6.45, CEIL - 0.05), 0.04, street),
            ("right", (W - 0.3, 0.0, 0.0), (0, 1, 0), (ys + 0.1, D - 0.3, 0.05, CEIL - 0.05), 0.04, rights),
            ("left", (0.3, 0.0, 0.0), (0, 1, 0), (ys + 0.1, D - 0.3, 0.05, CEIL - 0.05), 0.04, lefts),
            ("back", (0.0, D - 0.3, 0.0), (1, 0, 0), (0.1, W - 0.1, 0.05, roof_z(prof, D) - th - 0.1), 0.04, lower),
            ("attic front", (0.0, 1.5, 0.0), (1, 0, 0), (0.1, W - 0.1, CEIL + 0.1, roof_z(prof, 1.5) - th - 0.1), 0.05, above + street[3:4]),
            ("attic back", (0.0, 5.0, 0.0), (1, 0, 0), (0.1, W - 0.1, CEIL + 0.1, roof_z(prof, 5.0) - th - 0.1), 0.05, above + lower)]


def shots_jetty(spec):
    W, D = spec["width"], spec["depth"]
    H = max(p[1] for p in spec["roof"]["profile"])
    dx = sum(spec["ground"]["shop"]["door"]["x"]) / 2
    return [("iso", (W + 11.0, -16.0, 12.0), (W / 2, D / 2, H / 2), 35, 1200, 1600),
            ("front_eye", (W / 2 - 1.0, -6.0, 1.7), (W / 2, 0.0, 7.5), 16, 1200, 1500),
            ("door_close", (dx, -4.0, 1.8), (dx, 1.8, 2.0), 24, 1200, 1200),
            ("roof", (W + 4.0, -6.0, H + 3.0), (W / 2, D / 2, H - 3.0), 28, 1400, 1100),
            ("side", (W + 16.0, D / 2, 8.0), (W, D / 2, 8.5), 30, 1000, 1500),
            ("back", (W / 2 - 4.0, D + 18.0, 7.0), (W / 2, D / 2, H / 2), 35, 1000, 1500)]


def audit_setup_loft(spec):
    """Outside eyes only: street (the door, the louvres, the loft doors), both sides, the lower town, above the roof.
    Planes run 0.5 m inside the outer faces, below the ceiling; the attic planes run front to back under the roof."""
    W, D, CEIL = spec["width"], spec["depth"], spec["ceiling"]
    th = spec["roof"]["thick"]
    prof = sorted(tuple(p) for p in spec["roof"]["profile"])
    xr = max(prof, key=lambda p: p[1])[0]
    street = [("lane left", (1.0, -4.5, 1.7)), ("lane door", (3.1, -4.5, 1.7)), ("lane right", (5.3, -4.5, 1.7)),
              ("lane high", (3.1, -6.0, 9.0)), ("lane low left", (-1.5, -2.5, 1.0)), ("lane low right", (W + 1.5, -2.5, 1.0)),
              ("lane very high", (3.1, -8.0, 16.0))]
    rights = [("plaza", (W + 6.0, D / 2, 1.7)), ("plaza front", (W + 4.0, -3.0, 6.0)), ("plaza high", (W + 6.0, -3.0, 14.0))]
    lefts = [("left side", (-6.0, D / 2, 4.0)), ("left high", (-5.0, -2.0, 16.0))]
    lower = [("lower town", (3.0, D + 9.0, 6.0)), ("lower town left", (-2.0, D + 7.0, 12.0)), ("lower town high", (3.0, D + 8.0, 16.0))]
    above = [("above front", (W / 2, -5.0, 22.0)), ("above", (W / 2, D / 2, 24.0)), ("above back", (W / 2, D + 5.0, 22.0)),
             ("above left", (-5.0, D / 2, 20.0)), ("above right", (W + 5.0, D / 2, 20.0))]
    zt = CEIL - 0.05
    return [("front", (0.0, 0.5, 0.0), (1, 0, 0), (0.5, W - 0.5, 0.05, zt), 0.04, street),
            ("right", (W - 0.5, 0.0, 0.0), (0, 1, 0), (0.5, D - 0.5, 0.05, zt), 0.04, rights),
            ("left", (0.5, 0.0, 0.0), (0, 1, 0), (0.5, D - 0.5, 0.05, zt), 0.04, lefts),
            ("back", (0.0, D - 0.5, 0.0), (1, 0, 0), (0.5, W - 0.5, 0.05, zt), 0.04, lower),
            ("attic ridge", (xr, 0.0, 0.0), (0, 1, 0), (0.5, D - 0.5, CEIL + 0.1, roof_z(prof, xr) - th - 0.1), 0.05, above + street[3:] + lower),
            ("attic left", (1.2, 0.0, 0.0), (0, 1, 0), (0.5, D - 0.5, CEIL + 0.1, roof_z(prof, 1.2) - th - 0.1), 0.05, above + lefts + street[3:]),
            ("attic right", (W - 1.2, 0.0, 0.0), (0, 1, 0), (0.5, D - 0.5, CEIL + 0.1, roof_z(prof, W - 1.2) - th - 0.1), 0.05,
             above + rights + lower)]


def shots_loft(spec):
    W, D = spec["width"], spec["depth"]
    H = max(p[1] for p in spec["roof"]["profile"])
    dx = sum(spec["ground"]["door"]["x"]) / 2
    return [("iso", (W + 11.0, -16.0, 12.0), (W / 2, D / 2, H / 2), 35, 1200, 1600),
            ("front_eye", (W / 2 - 1.0, -6.0, 1.7), (W / 2, 0.0, 7.0), 16, 1200, 1500),
            ("door_close", (dx, -3.6, 1.6), (dx, 0.0, 1.4), 24, 1200, 1200),
            ("gable", (W / 2 + 2.5, -6.0, 12.0), (W / 2, -0.5, 13.2), 22, 1200, 1200),
            ("roof", (W + 4.0, -6.0, H + 3.0), (W / 2, D / 2, H - 3.0), 28, 1400, 1100),
            ("side", (W + 16.0, D / 2, 8.0), (W, D / 2, 8.0), 30, 1000, 1500),
            ("back", (W / 2 - 4.0, D + 18.0, 7.0), (W / 2, D / 2, H / 2), 35, 1000, 1500)]


def audit_setup_tavern(spec):
    """Outside eyes only: street (shopfront, oriel, gable), both sides, the lower town, above; planes just inside the
    front block, the back block, the attic, the tower and the spire."""
    W, D, CEIL = spec["width"], spec["depth"], spec["ceiling"]
    X0, X1, Y0, Y1 = spec["tower"]["box"]
    th = spec["roof"]["thick"]
    prof = sorted(tuple(p) for p in spec["roof"]["profile"])
    xm, zm = max(prof, key=lambda p: p[1])
    tc = spec["tower"]["ceiling"]
    xc, yc = (X0 + X1) / 2, (Y0 + Y1) / 2
    street = [("lane left", (0.8, -4.5, 1.7)), ("lane door", (2.5, -4.5, 1.7)), ("lane right", (5.0, -4.5, 1.7)),
              ("lane high", (3.1, -6.0, 9.0)), ("lane low left", (-2.5, -2.5, 1.0)), ("lane low right", (W + 1.5, -2.5, 1.0)),
              ("lane very high", (3.1, -8.0, 16.0)), ("lane tower", (-1.0, -6.0, 12.0))]
    rights = [("side right", (W + 6.0, D / 2, 1.7)), ("side right front", (W + 4.0, -3.0, 6.0)), ("side right high", (W + 6.0, -3.0, 14.0))]
    lefts = [("side left", (-7.0, 1.5, 4.0)), ("side left high", (-6.0, -2.0, 16.0)), ("side left low", (-4.0, 0.5, 1.5))]
    lower = [("lower town", (3.0, D + 9.0, 6.0)), ("lower town left", (-3.0, D + 7.0, 12.0)), ("lower town high", (3.0, D + 8.0, 18.0))]
    above = [("above front", (3.0, -5.0, 22.0)), ("above", (3.0, 3.0, 25.0)), ("above back", (3.0, D + 5.0, 22.0)),
             ("above left", (-5.0, 1.5, 20.0)), ("above right", (W + 5.0, D / 2, 20.0))]
    tower_eyes = [("tower left", (-8.0, yc, 6.0)), ("tower left high", (-8.0, yc, 12.5)), ("tower front", (xc, -8.0, 12.5)),
                  ("tower back", (xc, D + 9.0, 12.5)), ("tower right", (W + 6.0, yc, 13.0)), ("tower door", (-4.0, yc, 4.6))]
    spire_eyes = [("spire front", (xc, -8.0, 16.0)), ("spire left", (-8.0, yc, 16.0)), ("spire right", (W + 6.0, yc, 16.5)),
                  ("spire back", (xc, D + 9.0, 16.0)), ("spire above", (xc + 0.5, yc - 0.5, 26.0))]
    return [("front", (0.0, 0.6, 0.0), (1, 0, 0), (0.5, W - 0.5, 0.2, CEIL - 0.1), 0.04, street),
            ("oriel", (0.0, -0.45, 0.0), (1, 0, 0), (2.0, 4.2, 4.75, 6.6), 0.04, street),
            ("right", (W - 0.5, 0.0, 0.0), (0, 1, 0), (0.5, D - 0.5, 0.2, CEIL - 0.1), 0.04, rights + lower[:1]),
            ("left", (0.5, 0.0, 0.0), (0, 1, 0), (0.5, Y0 - 0.2, 0.2, CEIL - 0.1), 0.04, lefts + street[4:5]),
            ("back", (0.0, D - 0.6, 0.0), (1, 0, 0), (X1 + 0.6, W - 0.5, 0.2, CEIL - 0.1), 0.04, lower),
            ("attic ridge", (xm, 0.0, 0.0), (0, 1, 0), (-0.2, D - 0.6, CEIL + 0.1, zm - th - 0.15), 0.05, above + street[3:] + lower),
            ("attic right", (W - 1.0, 0.0, 0.0), (0, 1, 0), (0.0, D - 0.6, CEIL + 0.1, roof_z(prof, W - 1.0) - th - 0.1), 0.05, above + rights + lower),
            ("attic left", (0.9, 0.0, 0.0), (0, 1, 0), (-0.1, Y0 - 0.2, CEIL + 0.1, roof_z(prof, 0.9) - th - 0.1), 0.05, above + lefts + street[3:]),
            ("tower", (xc, 0.0, 0.0), (0, 1, 0), (Y0 + 0.6, Y1 - 0.6, 0.3, tc - 0.1), 0.05, tower_eyes + lower + lefts),
            ("spire", (0.0, yc, 0.0), (1, 0, 0), (X0 + 0.9, X1 - 0.9, spec["tower"]["z1"] + 0.1, 17.4), 0.05, spire_eyes)]


def shots_tavern(spec):
    W, D = spec["width"], spec["depth"]
    X0, X1, Y0, Y1 = spec["tower"]["box"]
    H = spec["spire"]["finials"]["top"]
    dx = sum(spec["shop"]["walls"]["front"]["door"]) / 2
    return [("iso", (W + 12.0, -17.0, 13.0), (W / 2 - 1.0, D / 2, H / 2), 32, 1200, 1600),
            ("iso_left", (-15.0, -13.0, 12.0), (0.5, D / 2, H / 2), 32, 1200, 1600),
            ("front_eye", (W / 2 - 1.5, -7.0, 1.7), (W / 2 - 1.0, 0.0, 8.0), 14, 1200, 1500),
            ("door_close", (dx, -3.6, 1.6), (dx, 0.0, 1.8), 24, 1200, 1200),
            ("oriel", (3.1, -5.0, 6.0), (3.1, -0.5, 6.4), 22, 1200, 1200),
            ("spire", (-6.0, -7.0, H - 1.0), ((X0 + X1) / 2, (Y0 + Y1) / 2, 16.0), 24, 1200, 1200),
            ("stair", (-6.0, -2.0, 3.0), (-1.0, 3.5, 2.5), 26, 1200, 1200),
            ("back", (W / 2 - 4.0, D + 20.0, 8.0), (W / 2 - 1.0, D / 2, H / 2), 35, 1000, 1500)]


def audit_setup_gate(spec):
    """Outside eyes only: the lane (and through the arches), inside both passages, both sides (into the niches), the
    lower town, the walk, above. Planes inside the piers, in the masonry over the vaults, in the watch room and under
    its roof."""
    W, D = spec["width"], spec["depth"]
    g, wr = spec["gate"], spec["watch"]
    bx0, bx1, by0, by1 = g["body"]
    walk = g["parapet"]["walk"]
    zs = g["impost"]["z"][1]
    arches = g["arches"]
    nd = g["niche"]["depth"]
    px0, px1, py0, py1 = wr["posts"]
    rx0, rx1, ry0, ry1 = wr["planks"]
    ym = (by0 + by1) / 2
    zr = wr["roof"]["rings"][-1][0]
    street = [("lane left", (1.0, -4.5, 1.7)), ("lane mid", (W / 2, -4.5, 1.7)), ("lane right", (W - 1.0, -4.5, 1.7)),
              ("lane arch L", (arches[0]["xc"] + 0.8, -3.0, 1.2)), ("lane arch R", (arches[1]["xc"] - 0.8, -3.0, 1.2)),
              ("lane high", (W / 2, -8.0, 9.5)), ("lane very high", (W / 2, -10.0, 16.0)),
              ("lane low left", (-1.5, -2.5, 1.0)), ("lane low right", (W + 1.5, -2.5, 1.0))]
    passages = [(f"passage {k}", (a["xc"] + dx, ym + dy, 1.7)) for k, a in enumerate(arches) for dx, dy in ((-0.9, -1.5), (0.9, 1.5))]
    sides = [("side left", (-6.0, ym, 3.0)), ("side left high", (-6.0, ym, 9.5)), ("side left low", (-3.0, ym - 1.0, 1.0)),
             ("side right", (W + 6.0, ym, 3.0)), ("side right high", (W + 6.0, ym, 9.5)), ("side right low", (W + 3.0, ym + 1.0, 1.0))]
    lower = [("lower town", (W / 2, D + 9.0, 1.0)), ("lower town left", (2.0, D + 7.0, 2.0)), ("lower town high", (W - 2.0, D + 9.0, 8.0))]
    above = [("above", (W / 2, ym, 22.0)), ("above front", (W / 2, -5.0, 18.0)), ("above back", (W / 2, D + 5.0, 18.0)),
             ("above left", (-5.0, ym, 16.0)), ("above right", (W + 5.0, ym, 16.0))]
    walkers = [("walk front", (W / 2 - 1.2, (by0 + py0) / 2 + 0.2, walk + 1.7)), ("walk left", ((bx0 + px0) / 2 + 0.2, ym, walk + 1.7)),
               ("walk back", (W / 2 + 1.2, (by1 + py1) / 2 - 0.2, walk + 1.7))]
    outside = street + passages + sides + lower + above + walkers
    out = []
    piers = [(bx0, arches[0]["xc"] - arches[0]["r"]), (arches[0]["xc"] + arches[0]["r"], arches[1]["xc"] - arches[1]["r"]),
             (arches[1]["xc"] + arches[1]["r"], bx1)]
    for y in (by0 + 0.3, ym, by1 - 0.3):
        for k, (a, b) in enumerate(piers):
            a2 = a + (nd + 0.08 if k == 0 else 0.05)
            b2 = b - (nd + 0.08 if k == 2 else 0.05)
            out.append((f"pier {k} y{y:.2f}", (0.0, y, 0.0), (1, 0, 0), (a2, b2, 0.05, walk - 0.05), 0.05, outside))
        for k, a in enumerate(arches):
            out.append((f"over vault {k} y{y:.2f}", (0.0, y, 0.0), (1, 0, 0), (a["xc"] - a["r"] + 0.02, a["xc"] + a["r"] - 0.02,
                        zs + a["rz"] + 0.05, walk - 0.05), 0.05, outside))
    for x in (bx0 + nd + 0.1, bx1 - nd - 0.1):
        out.append((f"pier side x{x:.2f}", (x, 0.0, 0.0), (0, 1, 0), (by0 + 0.05, by1 - 0.05, 0.05, walk - 0.05), 0.05, outside))
    out.append(("watch room", (0.0, (py0 + py1) / 2, 0.0), (1, 0, 0), (rx0 + 0.25, rx1 - 0.25, walk + 0.05, wr["ceiling"] - 0.05), 0.04, outside))
    out.append(("watch room x", ((px0 + px1) / 2, 0.0, 0.0), (0, 1, 0), (ry0 + 0.25, ry1 - 0.25, walk + 0.05, wr["ceiling"] - 0.05), 0.04, outside))
    out.append(("roof", (0.0, (py0 + py1) / 2, 0.0), (1, 0, 0), (px0 + 1.0, px1 - 1.0, wr["top"] + 0.05, zr - 0.15), 0.05, outside))
    return out


def shots_gate(spec):
    W, D = spec["width"], spec["depth"]
    H = spec["watch"]["roof"]["finials"]["top"]
    a0 = spec["gate"]["arches"][0]
    return [("iso", (W + 13.0, -18.0, 14.0), (W / 2, D / 2, H / 2), 32, 1400, 1400),
            ("iso_left", (-12.0, -16.0, 12.0), (W / 2, D / 2, H / 2), 32, 1400, 1400),
            ("front_eye", (W / 2 - 1.5, -9.0, 1.7), (W / 2, 0.0, 6.0), 18, 1500, 1200),
            ("passage", (a0["xc"] - 0.5, -4.0, 1.6), (a0["xc"], D, 2.0), 22, 1200, 1200),
            ("walk", (W / 2 + 4.0, -5.0, 11.0), (W / 2, D / 2, 8.0), 24, 1400, 1100),
            ("side", (W + 16.0, D / 2, 6.0), (W, D / 2, 6.5), 30, 1000, 1500),
            ("back", (W / 2 - 4.0, D + 22.0, 2.0), (W / 2, D / 2, H / 2 - 1.0), 32, 1400, 1400)]


def audit_setup_clocktower(spec):
    """Outside eyes only: the lane (into the door, slit, gear opening), both sides, the back above the drop, high up
    round the stage, the roof and the lantern (through its arches), above. Planes inside the shaft and stage, the
    roof, the spire, the turrets and the turret corbels."""
    W, D, C = spec["width"], spec["depth"], spec["centre"]
    i = spec["shaft"]["half"] - spec["shaft"]["t"]
    CEIL = spec["ceiling"]
    tu = spec["turret"]
    street = [("lane door", (C, -4.5, 1.7)), ("lane left", (0.5, -4.0, 1.7)), ("lane right", (W - 0.5, -4.0, 1.7)),
              ("lane low left", (-1.5, -2.0, 0.6)), ("lane low right", (W + 1.5, -2.0, 0.6)),
              ("lane gears", (C + 0.6, -6.0, 9.0)), ("lane gears low", (C - 0.8, -3.0, 6.0)), ("lane high", (C, -10.0, 14.0)),
              ("lane very high", (C - 2.0, -12.0, 22.0)), ("lane lantern", (C + 0.3, -8.0, 19.3))]
    sides = [("left", (-6.0, C, 1.7)), ("left gears", (-6.0, C - 0.5, 9.0)), ("left high", (-8.0, C + 1.0, 15.0)), ("left lantern", (-6.0, C, 19.3)),
             ("right", (W + 6.0, C, 1.7)), ("right gears", (W + 6.0, C + 0.5, 9.5)), ("right high", (W + 8.0, C - 1.0, 17.0)),
             ("right lantern", (W + 6.0, C + 0.2, 19.6))]
    back = [("back", (C, D + 6.0, 1.7)), ("back gears", (C - 0.4, D + 8.0, 9.0)), ("back high", (C + 1.0, D + 10.0, 16.0)),
            ("back lantern", (C, D + 7.0, 19.3))]
    above = [("above", (C + 0.5, C - 0.5, 30.0)), ("above front", (C, -6.0, 26.0)), ("above left", (-6.0, C, 24.0)), ("above back", (C, D + 6.0, 25.0))]
    outside = street + sides + back + above
    out = [("shaft x", (C, 0.0, 0.0), (0, 1, 0), (C - i + 0.05, C + i - 0.05, 0.05, CEIL - 0.05), 0.06, outside),
           ("shaft y", (0.0, C, 0.0), (1, 0, 0), (C - i + 0.05, C + i - 0.05, 0.05, CEIL - 0.05), 0.06, outside),
           ("roof", (0.0, C, 0.0), (1, 0, 0), (C - 1.2, C + 1.2, spec["stage"]["cornice"][1] + 0.1, 18.15), 0.05, outside),
           ("spire", (0.0, C, 0.0), (1, 0, 0), (C - 0.42, C + 0.42, spec["spire"]["soffit"] + 0.08, 22.0), 0.04, outside)]
    for sx in (-1, 1):
        cx = C + sx * tu["at"]
        out.append((f"turret {sx}", (cx, 0.0, 0.0), (0, 1, 0), (C - tu["at"] - 0.2, C - tu["at"] + 0.2, 11.9, tu["top"] - 0.05), 0.04, outside))
    return out


def shots_clocktower(spec):
    W, D, C = spec["width"], spec["depth"], spec["centre"]
    H = spec["spire"]["spike"][1]
    return [("iso", (W + 16.0, -22.0, 16.0), (C, C, H / 2), 30, 1000, 1700),
            ("iso_left", (-16.0, -20.0, 14.0), (C, C, H / 2), 30, 1000, 1700),
            ("front_eye", (C, -12.0, 1.7), (C, 0.0, 11.0), 16, 900, 1600),
            ("door_close", (C, -4.5, 1.6), (C, 0.0, 1.6), 24, 1200, 1200),
            ("stage", (C - 3.0, -9.0, 14.0), (C, C, 14.0), 26, 1200, 1200),
            ("top", (C - 6.0, -8.0, 22.0), (C, C, 19.5), 24, 1200, 1200),
            ("side", (W + 22.0, C, 10.0), (W, C, 12.0), 30, 1000, 1700)]


def audit_setup_keep(spec):
    """Outside eyes only: the lane (into the door and windows), both sides, the back, high up, the roof deck, above.
    Planes inside the room both ways, under the deck, and in the walls' cores."""
    W, D, t = spec["width"], spec["depth"], spec["wall"]
    F0, CEIL, deck = spec["floor"], spec["ceiling"], spec["deck"]
    street = [("lane door", (W / 2, -4.5, 1.7)), ("lane door low", (W / 2 + 0.4, -2.0, 0.4)), ("lane left", (0.5, -4.0, 1.7)),
              ("lane right", (W - 0.5, -4.0, 1.7)), ("lane low left", (-1.5, -2.0, 0.6)), ("lane low right", (W + 1.5, -2.0, 0.6)),
              ("lane mid", (W / 2 - 1.5, -6.0, 5.5)), ("lane top", (W / 2 + 1.0, -7.0, 10.0)), ("lane high", (W / 2, -12.0, 16.0))]
    sides = [("left", (-6.0, D / 2, 1.7)), ("left mid", (-6.0, D / 2 - 1.0, 5.5)), ("left top", (-8.0, D / 2 + 1.0, 10.0)),
             ("right", (W + 6.0, D / 2, 1.7)), ("right mid", (W + 6.0, D / 2 + 1.0, 5.5)), ("right top", (W + 8.0, D / 2 - 1.0, 10.0))]
    back = [("back", (W / 2, D + 6.0, 1.7)), ("back mid", (W / 2 - 1.0, D + 6.0, 5.5)), ("back top", (W / 2 + 1.0, D + 8.0, 10.0))]
    above = [("above", (W / 2 + 0.5, D / 2 - 0.5, 22.0)), ("deck", (W / 2, D / 2, deck + 1.7)), ("deck corner", (0.8, 0.8, deck + 1.0)),
             ("above front", (W / 2, -6.0, 18.0)), ("above left", (-6.0, D / 2, 17.0)), ("above back", (W / 2, D + 6.0, 17.0))]
    outside = street + sides + back + above
    return [("room x", (W / 2, 0.0, 0.0), (0, 1, 0), (t + 0.05, D - t - 0.05, F0 + 0.05, CEIL - 0.05), 0.06, outside),
            ("room y", (0.0, D / 2, 0.0), (1, 0, 0), (t + 0.05, W - t - 0.05, F0 + 0.05, CEIL - 0.05), 0.06, outside),
            ("room front", (0.0, t + 0.3, 0.0), (1, 0, 0), (t + 0.05, W - t - 0.05, F0 + 0.05, CEIL - 0.05), 0.06, outside),
            ("under deck", (0.0, D / 2, 0.0), (1, 0, 0), (t + 0.05, W - t - 0.05, CEIL + 0.05, deck - 0.05), 0.05, outside),
            ("front core", (0.0, t / 2, 0.0), (1, 0, 0), (0.05, W - 0.05, 0.05, keep_wall_top(spec) - 0.05), 0.06, outside),
            ("left core", (t / 2, 0.0, 0.0), (0, 1, 0), (0.05, D - 0.05, 0.05, keep_wall_top(spec) - 0.05), 0.06, outside)]


def audit_setup_kiln(spec):
    """Outside eyes only: the lane (into the niche, the windows, the shed), in the niche and the open shed, both sides,
    the back, high up, above. Planes in the room (0.05 inside the stone's inner faces), in the attic, inside the kiln."""
    W, D, F0, CEIL = spec["width"], spec["depth"], spec["floor"], spec["ceiling"]
    t, th = spec["ground"]["t"], spec["roof"]["thick"]
    xl, xr, yf, yb = loft_box(spec)
    prof = sorted(tuple(p) for p in spec["roof"]["profile"])
    yr, zr = max(prof, key=lambda p: p[1])
    xo = spec["shed"]["x"][1]
    kx, ky = spec["kiln"]["axis"]
    street = [("lane left", (0.8, -6.0, 1.7)), ("lane niche", (3.6, -5.0, 1.2)), ("lane right", (7.2, -6.0, 1.7)),
              ("lane shed", (10.2, -5.0, 1.7)), ("lane low", (5.0, -3.0, 0.5)), ("lane mid", (4.0, -8.0, 6.0)),
              ("lane window", (6.8, -4.0, 5.0)), ("lane high", (4.2, -12.0, 14.0))]
    inside_out = [("in niche", (3.6, -1.3, 1.0)), ("in shed", (10.2, 2.8, 1.7)), ("shed low", (9.5, 3.5, 0.6)), ("shed high", (11.0, 1.0, 3.0))]
    sides = [("left", (-6.0, D / 2, 1.7)), ("left mid", (-6.0, 1.0, 5.0)), ("left top", (-8.0, 2.8, 9.0)),
             ("right", (xo + 6.0, D / 2, 1.7)), ("right mid", (xo + 6.0, 1.0, 5.5)), ("right top", (xo + 8.0, 2.8, 10.0))]
    back = [("back", (W / 2, D + 6.0, 1.7)), ("back mid", (W / 2 + 1.0, D + 6.0, 5.0)), ("back top", (W / 2 - 1.0, D + 8.0, 10.0))]
    above = [("above", (W / 2, D / 2, 20.0)), ("above front", (W / 2, -6.0, 16.0)), ("above back", (W / 2, D + 6.0, 16.0)),
             ("above left", (-6.0, D / 2, 14.0)), ("flue", (kx + 0.3, ky - 0.2, 17.0))]
    outside = street + inside_out + sides + back + above
    zt = CEIL - 0.05
    return [("room front", (0.0, t + 0.05, 0.0), (1, 0, 0), (t + 0.05, W - t - 0.05, F0 + 0.05, zt), 0.06, outside),
            ("room back", (0.0, D - t - 0.05, 0.0), (1, 0, 0), (t + 0.05, W - t - 0.05, F0 + 0.05, zt), 0.06, outside),
            ("room left", (t + 0.05, 0.0, 0.0), (0, 1, 0), (t + 0.05, D - t - 0.05, F0 + 0.05, zt), 0.06, outside),
            ("room right", (W - t - 0.05, 0.0, 0.0), (0, 1, 0), (t + 0.05, D - t - 0.05, F0 + 0.05, zt), 0.06, outside),
            ("attic", (0.0, yr, 0.0), (1, 0, 0), (xl + 0.3, xr - 0.3, CEIL + 0.05, zr - th - 0.1), 0.06, outside),
            ("attic front", (0.0, 0.8, 0.0), (1, 0, 0), (xl + 0.3, xr - 0.3, CEIL + 0.05, roof_z(prof, 0.8) - th - 0.1), 0.06, outside),
            ("kiln", (0.0, ky, 0.0), (1, 0, 0), (kx - 0.85, kx + 0.85, 3.1, 14.4), 0.06, outside)]


def shots_kiln(spec):
    W, D = spec["width"], spec["depth"]
    kx, ky = spec["kiln"]["axis"]
    return [("iso", (W + 14.0, -18.0, 12.0), (W / 2 + 1.5, D / 2, 7.0), 30, 1300, 1500),
            ("iso_left", (-14.0, -14.0, 10.0), (W / 2, D / 2, 7.0), 30, 1300, 1500),
            ("front_eye", (5.5, -14.0, 1.7), (5.5, 0.0, 6.5), 22, 1400, 1300),
            ("niche", (3.6, -6.0, 1.6), (3.6, -1.0, 1.4), 26, 1200, 1000),
            ("door_close", (-4.5, 3.0, 1.6), (0.0, 3.4, 1.4), 26, 1000, 1200),
            ("shed", (13.5, -5.0, 2.0), (10.2, 2.0, 2.0), 30, 1200, 1000),
            ("shed_door", (16.0, 1.0, 1.6), (12.0, 1.0, 1.5), 26, 1000, 1200),
            ("kiln_top", (kx - 6.0, -9.0, 17.0), (kx, ky, 12.0), 26, 1200, 1300),
            ("back", (W / 2 - 3.0, D + 18.0, 7.0), (W / 2 + 1.0, D / 2, 6.0), 32, 1300, 1400)]


def shots_keep(spec):
    W, D = spec["width"], spec["depth"]
    H = keep_height(spec)
    return [("iso", (W + 14.0, -18.0, 14.0), (W / 2, D / 2, H / 2), 30, 1300, 1400),
            ("iso_left", (-14.0, -16.0, 12.0), (W / 2, D / 2, H / 2), 30, 1300, 1400),
            ("front_eye", (W / 2 - 1.5, -11.0, 1.7), (W / 2, 0.0, 6.0), 18, 1200, 1500),
            ("door_close", (W / 2 + 0.6, -4.5, 1.6), (W / 2, 0.0, 1.8), 26, 1200, 1200),
            ("window_close", (2.1, -3.5, 5.8), (2.1, 0.0, 5.6), 26, 1200, 1200),
            ("roof", (W + 5.0, -5.0, H + 7.0), (W / 2, D / 2, H), 28, 1400, 1000),
            ("back", (W / 2 - 4.0, D + 18.0, 6.0), (W / 2, D / 2, H / 2), 32, 1300, 1400)]


def audit_setup_observatory(spec):
    """Outside eyes only: the lane (into the door and windows), both sides (the plaza below on the left), the back, on
    the terrace, on the stair and the gallery, high up and above (into the dome's slot). Planes in the base room both
    ways, in the annex attic, in the lower shaft and in the upper drum (under the dome floor)."""
    cx, cy = spec["tower"]["c"]
    F0, CEIL = spec["floor"], spec["ceiling"]
    tz = spec["terrace"]["z"]
    gz = spec["tower"]["gallery"]["z"][1]
    street = [("lane door", (4.6, -4.5, 1.7)), ("lane door low", (4.9, -2.0, 0.4)), ("lane left", (1.5, -4.0, 1.7)),
              ("lane right", (8.0, -4.0, 1.7)), ("lane low left", (-1.5, -2.0, 0.6)), ("lane low right", (10.0, -2.0, 0.6)),
              ("lane mid", (3.0, -6.0, 3.5)), ("lane top", (6.0, -8.0, 9.0)), ("lane high", (7.0, -14.0, 18.0))]
    sides = [("plaza", (-8.0, 4.0, -8.0)), ("plaza high", (-8.0, 9.0, 3.5)), ("left", (-5.0, 10.0, 1.7)),
             ("right", (15.0, 6.0, 1.7)), ("right mid", (15.0, 11.0, 3.0)), ("right top", (16.0, 4.0, 10.0))]
    back = [("back", (6.0, 18.0, 1.7)), ("back mid", (4.0, 18.0, 3.0)), ("back top", (9.0, 20.0, 9.0))]
    up = [("terrace", (2.0, 2.0, tz + 1.7)), ("terrace right", (9.5, 3.0, tz + 1.7)), ("terrace back", (4.0, 6.5, tz + 1.7)),
          ("stair", (cx + 3.5, cy - 0.5, 10.4 + 1.7)), ("gallery front", (cx, cy - 4.0, gz + 1.7)), ("gallery back", (cx - 1.5, cy + 3.7, gz + 1.7)),
          ("above", (cx + 2.0, cy, 30.0)), ("above slot", (cx + 9.0, cy, 24.0)), ("above back", (cx, cy + 12.0, 20.0)),
          ("above left", (cx - 10.0, cy, 18.0))]
    outside = street + sides + back + up
    return [("room x", (4.0, 0.0, 0.0), (0, 1, 0), (0.65, 11.6, F0 + 0.03, CEIL - 0.05), 0.06, outside),
            ("room front", (0.0, 3.0, 0.0), (1, 0, 0), (1.18, 7.85, F0 + 0.03, CEIL - 0.05), 0.06, outside),
            ("room drum", (0.0, 7.0, 0.0), (1, 0, 0), (1.18, 10.9, F0 + 0.03, CEIL - 0.05), 0.06, outside),
            ("room annex", (0.0, 10.6, 0.0), (1, 0, 0), (3.7, 9.45, F0 + 0.03, CEIL - 0.05), 0.06, outside),
            ("attic", (0.0, 11.3, 0.0), (1, 0, 0), (3.75, 9.3, CEIL + 0.1, 4.3), 0.06, outside),
            ("shaft", (cx, 0.0, 0.0), (0, 1, 0), (cy - 2.5, cy + 2.5, tz + 0.1, 11.8), 0.06, outside),
            ("drum", (0.0, cy, 0.0), (1, 0, 0), (cx - 2.65, cx + 2.65, 12.2, spec["tower"]["dome"]["z"] - 0.1), 0.06, outside)]


def shots_observatory(spec):
    cx, cy = spec["tower"]["c"]
    return [("iso", (24.0, -20.0, 16.0), (cx - 1.0, cy, 10.0), 30, 1100, 1600),
            ("iso_left", (-14.0, -18.0, 14.0), (cx - 1.0, cy, 10.0), 30, 1100, 1600),
            ("front_eye", (5.8, -16.0, 1.7), (5.8, 0.0, 9.5), 20, 1100, 1600),
            ("door_close", (4.6, -4.5, 1.6), (4.6, 0.0, 1.8), 26, 1200, 1200),
            ("top", (cx + 9.0, cy - 9.0, 22.0), (cx, cy, 16.5), 26, 1300, 1200),
            ("stair", (cx + 9.0, cy - 7.0, 9.0), (cx, cy, 9.0), 28, 1200, 1200),
            ("back", (cx - 8.0, cy + 22.0, 8.0), (cx, cy, 9.0), 30, 1100, 1600)]


def audit_setup(spec):
    if spec["type"] == "townhouse_cluster":
        return audit_setup_cluster(spec)
    if spec["type"] == "townhouse_barn":
        return audit_setup_barn(spec)
    if spec["type"] == "townhouse_sawtooth":
        return audit_setup_sawtooth(spec)
    if spec["type"] == "townhouse_bakery":
        return audit_setup_bakery(spec)
    if spec["type"] == "townhouse_foundry":
        return audit_setup_foundry(spec)
    if spec["type"] == "townhouse_forge":
        return audit_setup_forge(spec)
    if spec["type"] == "townhouse_canal":
        return audit_setup_canal(spec)
    if spec["type"] == "townhouse_library":
        return audit_setup_library(spec)
    if spec["type"] == "townhouse_temple":
        return audit_setup_temple(spec)
    if spec["type"] == "townhouse_observatory":
        return audit_setup_observatory(spec)
    if spec["type"] == "townhouse_kiln":
        return audit_setup_kiln(spec)
    if spec["type"] == "townhouse_keep":
        return audit_setup_keep(spec)
    if spec["type"] == "townhouse_clocktower":
        return audit_setup_clocktower(spec)
    if spec["type"] == "townhouse_gate":
        return audit_setup_gate(spec)
    if spec["type"] == "townhouse_tavern":
        return audit_setup_tavern(spec)
    if spec["type"] in ("townhouse_loft", "townhouse_stack"):     # house #8 uses the loft's eyes and planes
        return audit_setup_loft(spec)
    if spec["type"] == "townhouse_jetty":
        return audit_setup_jetty(spec)
    if spec["type"] == "townhouse_gable":
        return audit_setup_gable(spec)
    if spec["type"] == "townhouse_terrace":
        return audit_setup_terrace(spec)
    if spec["type"] in ("townhouse_mansard", "townhouse_zinc"):      # house #5 uses the mansard's eyes and planes
        return audit_setup_mansard(spec)
    W, D, t = spec["width"], spec["depth"], spec["wall"]
    floors, top = spec["floors"], spec["cornice"]["z"] + gk.ENTABLATURE_H - 0.05
    st = spec["stair"]
    out = [("front", (0.0, t / 2, 0.0), (1, 0, 0), (0.03, W - 0.03, 0.02, top), 0.03,
            [("lane left", (0.6, -4.5, 1.7)), ("lane door", (3.4, -4.5, 1.7)), ("lane right", (5.6, -4.5, 1.7)), ("lane high", (3.0, -4.8, 9.0))]),
           ("right", (W - t / 2, 0.0, 0.0), (0, 1, 0), (0.03, D - 0.03, 0.02, top), 0.03,
            [("plaza", (W + 6.0, D / 2, 1.7)), ("plaza front", (W + 4.0, -3.0, 1.7))]),
           ("back", (0.0, D - t / 2, 0.0), (1, 0, 0), (0.03, W - 0.03, 0.02, top), 0.03,
            [("lower town", (3.0, D + 9.0, 6.0)), ("lower town left", (-2.0, D + 7.0, 12.0))]),
           ("left", (t / 2, 0.0, 0.0), (0, 1, 0), (0.03, D - 0.03, 0.02, top), 0.03, [("left side", (-6.0, D / 2, 4.0))]),
           ("roof", (0.0, D / 2, 0.0), (1, 0, 0), (0.05, W - 0.05, 0.05, top), 0.05,
            [("above", (W / 2, D / 2, top + 9.0)), ("above front", (W / 2, -4.0, top + 6.0))])]
    eyes = []
    for k, F in enumerate(floors):
        eyes.append((f"room {k}", (W / 2, 1.8, F + 1.7)))
        eyes.append((f"landing {k}", (st["x_land"] + 0.6, D - t - 0.6, F + 1.7)))
        if k + 1 < len(floors):
            eyes.append((f"half landing {k}", ((t + st["x_half"]) / 2, D - t - 1.2, (F + floors[k + 1]) / 2 + 1.7)))
    for name, origin, udir, (u0, u1) in (("front", (0.0, t / 2, 0.0), (1, 0, 0), (0.02, W - 0.02)),
                                         ("back", (0.0, D - t / 2, 0.0), (1, 0, 0), (0.02, W - 0.02)),
                                         ("right", (W - t / 2, 0.0, 0.0), (0, 1, 0), (0.02, D - 0.02)),
                                         ("left", (t / 2, 0.0, 0.0), (0, 1, 0), (0.02, D - 0.02))):
        z0, z1 = floors[0] + 0.01, spec["ceiling"] - 0.01
        rects = [(u0, u1, z0, z1)]
        for op in spec["facades"].get(name, {}).get("openings", []):
            if op["kind"] == "door":           # an open door: from inside one sees the street through it, as one should
                rects = hk._minus(rects, (op["x0"] - 0.02, op["x1"] + 0.02, 0.0, op["z1"] - op.get("transom", 0.0)))
        for k, (a, b, c, d) in enumerate(rects):
            out.append((f"inside {name} {k}", origin, udir, (a, b, c, d), 0.06, eyes))
    return out


def shots_stack(spec):
    W, D = spec["width"], spec["depth"]
    H = spec["stack"]["cap"][-1][0]
    dx = sum(spec["door"]["x"]) / 2
    return [("iso", (W + 11.0, -17.0, 13.0), (W / 2 - 1.0, D / 2, H / 2), 32, 1200, 1600),
            ("iso_left", (-14.0, -12.0, 11.0), (-0.5, D / 2, H / 2), 32, 1200, 1600),
            ("front_eye", (W / 2 - 1.5, -7.0, 1.7), (W / 2 - 1.0, 0.0, 8.0), 14, 1200, 1500),
            ("door_close", (dx, -3.6, 1.6), (dx, 0.0, 1.8), 24, 1200, 1200),
            ("stack_foot", (-5.0, -3.0, 2.0), (-1.0, D / 2 - 1.0, 4.5), 26, 1200, 1200),
            ("stack_top", (-7.0, -6.0, H + 2.0), (-1.0, D / 2, H - 1.5), 24, 1200, 1200),
            ("back", (W / 2 - 4.0, D + 18.0, 7.0), (W / 2 - 1.0, D / 2, H / 2), 35, 1000, 1500)]


def shots(spec):
    if spec["type"] == "townhouse_cluster":
        return shots_cluster(spec)
    if spec["type"] == "townhouse_barn":
        return shots_barn(spec)
    if spec["type"] == "townhouse_sawtooth":
        return shots_sawtooth(spec)
    if spec["type"] == "townhouse_bakery":
        return shots_bakery(spec)
    if spec["type"] == "townhouse_foundry":
        return shots_foundry(spec)
    if spec["type"] == "townhouse_forge":
        return shots_forge(spec)
    if spec["type"] == "townhouse_canal":
        return shots_canal(spec)
    if spec["type"] == "townhouse_library":
        return shots_library(spec)
    if spec["type"] == "townhouse_temple":
        return shots_temple(spec)
    if spec["type"] == "townhouse_observatory":
        return shots_observatory(spec)
    if spec["type"] == "townhouse_kiln":
        return shots_kiln(spec)
    if spec["type"] == "townhouse_keep":
        return shots_keep(spec)
    if spec["type"] == "townhouse_clocktower":
        return shots_clocktower(spec)
    if spec["type"] == "townhouse_gate":
        return shots_gate(spec)
    if spec["type"] == "townhouse_tavern":
        return shots_tavern(spec)
    if spec["type"] == "townhouse_stack":
        return shots_stack(spec)
    if spec["type"] == "townhouse_gable":
        return shots_gable(spec)
    if spec["type"] == "townhouse_terrace":
        return shots_terrace(spec)
    if spec["type"] == "townhouse_mansard":
        return shots_mansard(spec)
    if spec["type"] == "townhouse_zinc":
        return shots_zinc(spec)
    if spec["type"] == "townhouse_jetty":
        return shots_jetty(spec)
    if spec["type"] == "townhouse_loft":
        return shots_loft(spec)
    W, D = spec["width"], spec["depth"]
    H = spec["cornice"]["z"] + gk.ENTABLATURE_H
    F = spec["floors"]
    st = spec["stair"]
    s = [("iso", (W + 9.0, -14.0, 12.0), (W / 2, D / 2, H / 2), 35, 1200, 1600),
         ("front_eye", (W / 2 - 1.0, -4.6, 1.7), (W / 2, 0.0, 6.0), 18, 1200, 1500),
         ("back", (W / 2 - 4.0, D + 16.0, 6.0), (W / 2, D / 2, H / 2), 35, 1000, 1500),
         ("door_close", (3.4, -1.8, 1.6), (3.4, 0.0, 1.8), 24, 1200, 1200),
         ("clock_close", (3.0, -2.0, 13.0), (3.0, 0.0, 13.3), 22, 1200, 1200),
         ("roof", (W + 3.0, -4.0, H + 6.0), (W / 2, D / 2, H), 28, 1400, 1000)]
    for k, f in enumerate(F):
        s.append((f"inside_{k}", (0.7, 0.7, f + 1.65), (st["x_land"], D - 1.2, f + 1.2), 14, 1400, 1000))
    return s


def render(objs, out_dir):
    from mathutils import Vector
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_WORKBENCH'
    sh = scene.display.shading
    sh.light, sh.color_type = 'STUDIO', 'MATERIAL'
    sh.show_cavity, sh.cavity_type = True, 'BOTH'
    sh.cavity_ridge_factor, sh.cavity_valley_factor = 1.2, 1.4
    sh.show_shadows, sh.show_backface_culling, sh.show_object_outline = False, True, False
    scene.world = bpy.data.worlds.new("w")
    cd = bpy.data.cameras.new("cam")
    cam = bpy.data.objects.new("cam", cd)
    scene.collection.objects.link(cam)
    scene.camera = cam
    cd.clip_start, cd.clip_end = 0.05, 600
    os.makedirs(out_dir, exist_ok=True)
    for tag, pos, at, lens, rx, ry in shots(spec):
        cd.type = 'PERSP'
        cam.location = Vector(pos)
        cam.rotation_euler = (Vector(at) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
        cd.lens = lens
        scene.render.resolution_x, scene.render.resolution_y = rx, ry
        scene.render.filepath = os.path.join(out_dir, f"{FOLDER}_{tag}.png")
        bpy.ops.render.render(write_still=True)
    mf = spec.get("meshy_front")
    if mf and os.path.exists(mf["file"]):
        import OpenImageIO as oiio
        ref = oiio.ImageBuf(mf["file"])
        w, h = ref.spec().width, ref.spec().height
        ppm = mf["ppm"]
        cd.type = 'ORTHO'
        cd.sensor_fit = 'VERTICAL' if h >= w else 'HORIZONTAL'
        cd.ortho_scale = max(w, h) / ppm
        cx = (w / 2 - mf["col0"]) / ppm
        cz = (mf["row0"] - h / 2) / ppm
        cam.location = Vector((cx, -60.0, cz))
        cam.rotation_euler = Vector((0, 1, 0)).to_track_quat('-Z', 'Y').to_euler()
        sh.light = 'FLAT'
        scene.render.resolution_x, scene.render.resolution_y = w, h
        path = os.path.join(out_dir, f"{FOLDER}_front_ortho.png")
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        sh.light = 'STUDIO'
        new = oiio.ImageBuf(path)
        both = oiio.ImageBuf(oiio.ImageSpec(w * 2 + 10, h, 3, oiio.UINT8))
        oiio.ImageBufAlgo.fill(both, (0.1, 0.1, 0.1))
        oiio.ImageBufAlgo.paste(both, 0, 0, 0, 0, oiio.ImageBufAlgo.channels(ref, (0, 1, 2)))
        oiio.ImageBufAlgo.paste(both, w + 10, 0, 0, 0, oiio.ImageBufAlgo.channels(new, (0, 1, 2)))
        both.write(os.path.join(out_dir, f"{FOLDER}_compare_front.png"))
    print("RENDERED", out_dir)


def clear_dirt(obj):
    col = obj.data.color_attributes["Col"]
    c = np.empty(len(obj.data.loops) * 4, dtype=np.float32)
    col.data.foreach_get("color_srgb", c)
    c = c.reshape(-1, 4)
    c[:, 1] = 0.0
    col.data.foreach_set("color_srgb", c.ravel())


def to_object_named(B, name):
    obj = B.to_object(name, hk.COLORS)
    return obj


def hull_object(points, name):
    import bmesh
    bm = bmesh.new()
    for p in points:
        bm.verts.new(p)
    bmesh.ops.convex_hull(bm, input=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def export(objs, path):
    bpy.ops.object.select_all(action='DESELECT')
    for ob in objs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.fbx(
        filepath=path, use_selection=True, object_types={'MESH'},
        apply_unit_scale=True, apply_scale_options='FBX_SCALE_NONE', axis_forward='-Z', axis_up='Y',
        mesh_smooth_type='FACE', colors_type='SRGB', use_mesh_modifiers=False, add_leaf_bones=False, bake_anim=False)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    E, I, hulls = BUILDERS[spec["type"]](spec)
    ext = to_object_named(E, f"SM_House_{FOLDER}_Ext")
    inn = to_object_named(I, f"SM_House_{FOLDER}_Int")
    if not args.no_bake:
        print(f"CAVITY ext {gk.bake_cavity(ext):.3f}")
        clear_dirt(inn)                 # inside: big plain quads whose corners all sit in corners; keep them clean
        print(f"WEATHER {gk.bake_weather(ext, stone=('Stone', 'Trim', 'Brick', 'Gauged'))}")
    shell = spec.get("interior") == "shell"
    if shell:                           # one empty room: its faces go into the Ext mesh (no Int mesh)
        bpy.ops.object.select_all(action='DESELECT')
        ext.select_set(True)
        inn.select_set(True)
        bpy.context.view_layer.objects.active = ext
        bpy.ops.object.join()
        inn = None
    ucx = [hull_object(h, f"UCX_SM_House_{FOLDER}_Ext_{i:02d}") for i, h in enumerate(hulls)]
    for ob in ucx:
        ob.display_type = 'WIRE'
        ob.hide_render = True
    for ob in [o for o in (ext, inn) if o is not None]:
        co = np.empty(len(ob.data.vertices) * 3, dtype=np.float32)
        ob.data.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        print(f"BUILT {ob.name}: {len(ob.data.polygons)} faces, bounds {co.min(0).round(3)} .. {co.max(0).round(3)}")
    print(f"BUILT {len(ucx)} collision hulls")
    os.makedirs(OUT, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f"{FOLDER}.blend"))
    export([ext] + ucx, os.path.join(OUT, f"SM_House_{FOLDER}_Ext.fbx"))
    if inn is not None:
        export([inn], os.path.join(OUT, f"SM_House_{FOLDER}_Int.fbx"))
    # separate door leaves: one FBX each (hinge space, with its own UCX box) and doors.json for import_house_ue.py
    doors, previews = [], []
    for k, d in enumerate(DOORS):
        name = f"SM_House_{FOLDER}_Door" + ("" if k == 0 else f"_{k}")
        ob = to_object_named(d["builder"], name)
        if not args.no_bake:
            gk.bake_cavity(ob)
        hull = hull_object(d["hull"], f"UCX_{name}_00")
        hull.display_type, hull.hide_render = 'WIRE', True
        export([ob, hull], os.path.join(OUT, name + ".fbx"))
        ob.hide_render = True             # it sits at the origin in hinge space; the renders use the house-space preview
        hx, hy, hz = d["hinge"]
        # Unreal: mesh y = -Blender y, so the component's yaw is minus the facade's turn; opening inwards is a further
        # -90 (left hinge) or +90 (right hinge) degrees of yaw on the Door component
        doors.append({"mesh": name, "component": name.replace(f"SM_House_{FOLDER}_", ""), "location_cm": [100 * hx, -100 * hy, 100 * hz],
                      "yaw": -d["facade_yaw"], "open_yaw_delta": -90.0 if d["left"] else 90.0})
        if "slide" in d:                  # a sliding leaf (house #26): it opens by moving along the component's local X
            doors[-1]["open_yaw_delta"] = 0.0
            doors[-1]["open_slide_cm"] = [100 * d["slide"], 0.0, 0.0]
        previews.append(d["preview"].to_object(name + "_preview", hk.COLORS))
    with open(os.path.join(OUT, "doors.json"), "w", encoding="utf-8") as f:
        json.dump(doors, f, indent=1)
    if doors:
        print("DOORS", doors)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f"{FOLDER}.blend"))
    print("EXPORTED", OUT)
    if args.audit:
        total = 0
        for name, origin, udir, (u0, u1, z0, z1), step, eyes in audit_setup(spec):
            print(f"AUDIT plane '{name}'")
            # the grid is moved off round numbers by under 2 mm: a sight line aimed exactly at the edge of an opening
            # grazes coincident edges (a ray tracer's artefact, not a gap); a real gap still shows on its neighbours
            total += gk.audit_plane([o for o in (ext, inn) if o is not None] + previews, origin, udir, u0 + 0.0013, u1, z0 + 0.0017, z1, eyes, step=step)
        print(f"AUDIT total see-through rays: {total}")
    if args.renders:
        render([o for o in (ext, inn) if o is not None] + previews, args.renders)


main()
