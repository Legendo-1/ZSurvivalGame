"""Downward-trace probe of a plot (lesson 15; a reusable tool since house #27).

Run in the open editor through ue_house.py with PROBE_BOX=[x0, x1, y0, y1] (world cm) and optional PROBE_STEP (cm,
default 50). Traces straight down on a grid and logs, per hit actor label, how many points hit it, their x / y range
and their z range, so one sees whether the plot is flat, empty, or what stands in it.
"""
import unreal

x0, x1, y0, y1 = PROBE_BOX  # noqa: F821 (set by ue_house.py)
step = globals().get("PROBE_STEP", 50)
world = unreal.EditorLevelLibrary.get_editor_world()
found = {}
x = x0
while x <= x1:
    y = y0
    while y <= y1:
        hit = unreal.SystemLibrary.line_trace_single(world, unreal.Vector(x, y, 8000), unreal.Vector(x, y, -3000),
                                                     unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [],
                                                     unreal.DrawDebugTrace.NONE, True)
        t = hit.to_tuple() if hit else None
        if t and t[0]:
            act = t[9] if len(t) > 9 else None
            lab = act.get_actor_label() if act else "?"
            z = t[4].z
            f = found.setdefault(lab, [0, x, x, y, y, z, z])
            f[0] += 1
            f[1], f[2], f[3], f[4] = min(f[1], x), max(f[2], x), min(f[3], y), max(f[4], y)
            f[5], f[6] = min(f[5], z), max(f[6], z)
        else:
            found.setdefault("(no hit)", [0, x, x, y, y, 0, 0])[0] += 1
        y += step
    x += step
for lab, (n, ax, bx, ay, by, az, bz) in sorted(found.items(), key=lambda kv: -kv[1][0]):
    unreal.log(f"[Probe] {lab}: {n} points, x {ax:.0f}..{bx:.0f}, y {ay:.0f}..{by:.0f}, z {az:.0f}..{bz:.0f}")
unreal.log("[Probe] DONE")
