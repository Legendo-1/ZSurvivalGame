# Builds a simple Mixamo-named T-pose humanoid (faces -Y) with one box per bone, rigid-skinned.
import bpy, bmesh, sys
from mathutils import Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

B = {  # name: (head, tail, parent)
    "mixamorig:Hips": ((0, 0, 1.0), (0, 0, 1.1), None),
    "mixamorig:Spine": ((0, 0, 1.1), (0, 0, 1.3), "mixamorig:Hips"),
    "mixamorig:Spine1": ((0, 0, 1.3), (0, 0, 1.45), "mixamorig:Spine"),
    "mixamorig:Neck": ((0, 0, 1.45), (0, 0, 1.55), "mixamorig:Spine1"),
    "mixamorig:Head": ((0, 0, 1.55), (0, 0, 1.75), "mixamorig:Neck"),
}
for s, sx in (("Left", 1), ("Right", -1)):
    B.update({
        f"mixamorig:{s}Shoulder": ((0.05 * sx, 0, 1.42), (0.18 * sx, 0, 1.42), "mixamorig:Spine1"),
        f"mixamorig:{s}Arm": ((0.18 * sx, 0, 1.42), (0.45 * sx, 0, 1.42), f"mixamorig:{s}Shoulder"),
        f"mixamorig:{s}ForeArm": ((0.45 * sx, 0, 1.42), (0.70 * sx, 0, 1.42), f"mixamorig:{s}Arm"),
        f"mixamorig:{s}Hand": ((0.70 * sx, 0, 1.42), (0.80 * sx, 0, 1.42), f"mixamorig:{s}ForeArm"),
        f"mixamorig:{s}HandIndex1": ((0.80 * sx, -0.02, 1.42), (0.85 * sx, -0.02, 1.42), f"mixamorig:{s}Hand"),
        f"mixamorig:{s}UpLeg": ((0.1 * sx, 0, 1.0), (0.1 * sx, 0, 0.55), "mixamorig:Hips"),
        f"mixamorig:{s}Leg": ((0.1 * sx, 0, 0.55), (0.1 * sx, 0, 0.1), f"mixamorig:{s}UpLeg"),
        f"mixamorig:{s}Foot": ((0.1 * sx, 0, 0.1), (0.1 * sx, -0.15, 0.02), f"mixamorig:{s}Leg"),
        f"mixamorig:{s}ToeBase": ((0.1 * sx, -0.15, 0.02), (0.1 * sx, -0.22, 0.02), f"mixamorig:{s}Foot"),
    })

arm_data = bpy.data.armatures.new("Rig")
arm = bpy.data.objects.new("Rig", arm_data)
scene.collection.objects.link(arm)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode='EDIT')
for n, (h, t, p) in B.items():
    eb = arm_data.edit_bones.new(n)
    eb.head, eb.tail = h, t
for n, (h, t, p) in B.items():
    if p:
        arm_data.edit_bones[n].parent = arm_data.edit_bones[p]
        arm_data.edit_bones[n].use_connect = (Vector(arm_data.edit_bones[p].tail) - Vector(h)).length < 1e-6
bpy.ops.object.mode_set(mode='OBJECT')

me = bpy.data.meshes.new("Body")
body = bpy.data.objects.new("Body", me)
scene.collection.objects.link(body)
bm = bmesh.new()
groups = {}
for n, (h, t, p) in B.items():
    h, t = Vector(h), Vector(t)
    d = t - h
    L = d.length
    r = 0.045 if "Index" not in n else 0.012
    q = d.to_track_quat('Y', 'Z')
    res = bmesh.ops.create_cube(bm, size=1.0)
    verts = res["verts"]
    for v in verts:
        local = Vector((v.co.x * 2 * r, (v.co.y + 0.5) * L, v.co.z * 2 * r))
        v.co = h + q @ local
    groups[n] = [v for v in verts]
bm.verts.index_update()
idx = {n: [v.index for v in vs] for n, vs in groups.items()}
bm.to_mesh(me)
bm.free()
for n, ids in idx.items():
    vg = body.vertex_groups.new(name=n)
    vg.add(ids, 1.0, 'REPLACE')
mod = body.modifiers.new("Armature", 'ARMATURE')
mod.object = arm
body.parent = arm
mat = bpy.data.materials.new("Skin")
mat.diffuse_color = (0.8, 0.6, 0.5, 1)
me.materials.append(mat)

bpy.ops.wm.save_as_mainfile(filepath=sys.argv[sys.argv.index("--") + 1])
print("saved test char")
