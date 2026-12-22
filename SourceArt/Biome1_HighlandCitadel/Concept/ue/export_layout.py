"""Export the greybox, markers, concept cameras and walk routes to Saved/HighlandConcept/ue/layout.json
(Unreal's Python has no numpy, so concept_editor.py reads this instead of the modules).

"C:/Program Files/Blender Foundation/Blender 5.2/5.2/python/bin/python.exe" ue/export_layout.py
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import concept_world as W  # noqa: E402
import concept_layout as L  # noqa: E402

OUT = HERE.parents[3] / "Saved/HighlandConcept/ue"
OUT.mkdir(parents=True, exist_ok=True)


def grand_route():
    """Up the Grand Stair: each flight is a straight slab (x fixed); the terraces between are walked flat;
    the Bonfire Outpost on T4 is crossed through its south and north gates."""
    ox, oy = L.OUT_C
    flights = sorted((s for s in L.STAIRS if s[0] >= 2 and abs(s[1] - L.axis_x(L.VILLAGE_TIERS[s[0] + 1][0])) < 1.5),
                     key=lambda s: s[2][1])
    pts = []
    for t, sx, p0, p1 in flights:
        pts += [(sx, p0[1] - 1.5), (sx, p0[1] + 2), (sx, p1[1] - 1), (sx, p1[1] + 3)]
        if t == 2:   # through the outpost: in at the south gate, round the brazier, out at the north gate
            pts += [(ox + 1, oy + 2), (ox + 1, oy + 9), (ox + 1, oy + 15)]
    return pts


def flight(t, x):
    """(foot, top) of the flight from tier t at x."""
    s = next(s for s in L.STAIRS if s[0] == t and s[1] == x)
    return [(x, s[2][1] - 1.5), (x, s[2][1] + 2), (x, s[3][1] - 1), (x, s[3][1] + 3)]


def lower_village():
    """Town bridge landing on T1, east along T1's front street, up to T2 and T3 by the east flights,
    west along T3's front street to the foot of the Grand Stair."""
    f1, f2 = flight(0, 1100), flight(1, 1088)
    g = grand_route()[0]
    return ([(1012, 850), (1012, 856), (1094, 856), (1100, f1[0][1] + 6)] + f1[1:]
            + [(1088, f2[0][1])] + f2[1:] + [(1088, f2[-1][1] + 4), (g[0], f2[-1][1] + 4), g])


def upper_village():
    """From the top of the Grand Stair on T8 east along its front street to the rim promenade and
    north to the Pinch stair."""
    top = grand_route()[-1]
    return [top, (top[0], top[1] + 1), (1128, top[1] + 1), (1128, 1436), W.PINCH_LEDGE[0][:2]]


walks = {
    "Arrival road to the gate and T1": [p[:2] for p in W.APPROACH[:-1]]
    + [(1012, 560), (1012, 690), (1012, 715), (1012, 760), (1012, 835), (1012, 850)],
    "T1 to the Grand Stair foot on T3": lower_village(),
    "T8 to the Pinch stair": upper_village(),
    "Grand Stair T3 to T8": grand_route(),
    "Pinch ledge, tower bridge, Citadel stair": [p[:2] for p in W.PINCH_LEDGE]
    + [(W.PINCH_LEDGE[-1][0], 1511), (W.TOWER_ROCK["c"][0], 1511), (912, 1512.3)]
    + [p[:2] for p in W.NORTH_LEDGE] + [p[:2] for p in W.ASCENT[1:]] + [W.CHASM_HEAD["c"]]
    + [p[:2] for p in W.CHASM_BRIDGE] + [p[:2] for p in W.GATE_STAIR[1:]],
}
data = dict(boxes=L.BOXES, markers=L.MARKERS, views=W.VIEWS, player_start=[1012, 858],
            walks={k: [[float(a), float(b)] for a, b in v] for k, v in walks.items()})
(OUT / "layout.json").write_text(json.dumps(data, indent=0, default=float))
print("layout.json:", len(L.BOXES), "boxes,", len(L.MARKERS), "markers,", len(W.VIEWS), "views,",
      {k: len(v) for k, v in walks.items()})
