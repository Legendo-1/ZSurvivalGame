"""Contact sheet of prepared meshes: blender -b --factory-startup --python preview_fab.py -- <prep> <out.jpg> <mesh> [<mesh> ...]"""
import bpy, sys, math
from pathlib import Path
a = sys.argv[sys.argv.index('--') + 1:]; prep = Path(a[0]).resolve(); out = str(Path(a[1]).resolve())
bpy.ops.wm.read_factory_settings(use_empty=True); x = 0.; H = 0.
import json; rec = json.loads((Path(__file__).resolve().parents[1] / 'Meshes/fab_meshes.json').read_text())
for n in a[2:]:
    before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=str(prep / (n + '.fbx'))); new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        if o.name.startswith('UCX'): o.hide_render = True
    o = next(o for o in new if o.name.startswith(n)); w = max(o.dimensions.x, o.dimensions.y); x += w / 2 + .5
    for q in new: q.location.x += x
    x += w / 2; H = max(H, o.dimensions.z)
    for i, slot in enumerate(o.material_slots):
        sid = slot.material.name.split('.')[0]; m = bpy.data.materials.new(n + str(i)); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; f = prep / ('T_FAB_%s_D.png' % sid)
        if f.exists():
            im = t.nodes.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(str(f)); t.links.new(im.outputs['Color'], b.inputs['Base Color'])
            if rec.get('leaf_' + sid) or rec.get('plant_' + sid): t.links.new(im.outputs['Alpha'], b.inputs['Alpha'])
        slot.material = m
s = bpy.context.scene; c = bpy.data.objects.new('c', bpy.data.cameras.new('c')); s.collection.objects.link(c); s.camera = c; c.data.type = 'ORTHO'; c.data.ortho_scale = max(x + 1, H * 1.9)
c.location = (x / 2, -60, H / 2 + 6); c.rotation_euler = (math.radians(84), 0, 0)
l = bpy.data.objects.new('l', bpy.data.lights.new('l', 'SUN')); l.data.energy = 4; l.rotation_euler = (.8, .3, .5); s.collection.objects.link(l)
w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.5, .55, .6, 1)
s.render.engine = 'BLENDER_EEVEE'; s.render.resolution_x, s.render.resolution_y = 1700, 900; s.render.image_settings.file_format = 'JPEG'; s.render.filepath = out; bpy.ops.render.render(write_still=True); print('SAVED', out)
