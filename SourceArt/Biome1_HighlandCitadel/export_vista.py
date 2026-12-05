"""Run through Blender in background mode. Export and re-import both FBXs."""
from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from generate_terrain import mix, noise, smooth
from verify_terrain import TERRAIN, read_png


def perimeter(n):
    """CCW square beginning at the SW corner, excluding the repeated end."""
    t = np.arange(n)*2/n-1
    one = np.ones(n)
    return np.concatenate((t,one,-t,-one)), np.concatenate((-one,t,one,-t))


def ring(n, radius, heights):
    u,v = perimeter(n)
    cx,cy = np.rint((u+1)*1008).astype(int),np.rint((1-v)*1008).astype(int)
    edge = heights[cy,cx]
    x,y = u*radius,v*radius
    distance = radius-1000
    warp = 190*noise(x,y,690,21)
    ridge = (1-abs(noise(x+warp,y,810,22)))**2
    far = 150+620*ridge+200*noise(x,y,1050,23)+50*noise(x,y,130,24)+160*v
    crest = 220*np.sin(distance/490+2*noise(x,y,1300,25))
    z = mix(edge, np.maximum(5,far+crest), smooth(distance/810))
    return np.column_stack((x,y,z))


def stitch(inner, outer, a, b):
    """Join equal-density rings or halve the vertex count on the outer ring."""
    faces = []
    stride = len(inner)//len(outer)
    assert stride in (1,2) and len(inner)==stride*len(outer)
    for i in range(len(outer)):
        k = i*stride
        left,right = b+i,b+(i+1)%len(outer)
        faces.append((a+k,left,right))
        if stride==2:
            faces.append((a+k,right,a+k+1))
        faces.append((a+k+stride-1,right,a+(k+stride)%len(inner)))
    return faces


def export_checked(name, verts, faces):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts.tolist(),[],faces)
    mesh.update()
    obj = bpy.data.objects.new(name,mesh)
    scene.collection.objects.link(obj)
    for face in mesh.polygons:
        face.use_smooth = True
    file = str(TERRAIN/f"{name}.fbx")
    result = bpy.ops.export_scene.fbx(filepath=file,object_types={'MESH'},
                                      axis_forward='-Y',axis_up='Z',use_triangles=True,
                                      bake_anim=False, use_custom_props=False,
                                      apply_scale_options='FBX_SCALE_UNITS')
    assert result == {'FINISHED'}
    bpy.ops.wm.read_factory_settings(use_empty=True)
    assert bpy.ops.import_scene.fbx(filepath=file) == {'FINISHED'}
    obj, = [o for o in bpy.context.scene.objects if o.type=='MESH']
    assert len(obj.data.polygons)==len(faces)
    # Measure world-space coordinates (FBX may encode an axis/unit transform).
    raw = np.empty(len(obj.data.vertices)*3,dtype=np.float32)
    obj.data.vertices.foreach_get("co",raw)
    transform = np.array(obj.matrix_world)
    imported = raw.reshape(-1,3) @ transform[:3,:3].T + transform[:3,3]
    error = np.max(abs(imported-verts))
    assert error<0.002,(name,error)
    print(f"{name}: {len(verts)} vertices, {len(faces)} triangles,"
          f" FBX round-trip max error {error:.6f} m")


height = read_png(TERRAIN/"T_HC_Heightmap.png",16).astype(float)*(1100/65536)
spec = [(1000,2016),(1003,1008),(1009,504),(1021,252),(1045,126)]
spec += [(r,63) for r in np.linspace(1080,4000,65)]
rings = [ring(count,radius,height) for radius,count in spec]
faces, offset = [],0
for inside,outside in zip(rings,rings[1:]):
    faces.extend(stitch(inside,outside,offset,offset+len(inside)))
    offset += len(inside)
export_checked("SM_HC_VistaSkirt",np.vstack(rings),faces)

# Four distant silhouette strips for a later HLOD swap. Approximate the highest
# outer ridge along each radial ray as viewed from the playable area's centre.
far_rings = np.stack(rings[-30:])
outline = far_rings[-1].copy()
radius = np.array([r for r,_ in spec[-30:]])[:,None]
outline[:,2] = 300 + 4000*np.max((far_rings[:,:,2]-300)/radius,axis=0)
foot = outline.copy()
foot[:,2] = -100
cards = []
for i in range(len(foot)):
    j = (i+1)%len(foot)
    cards.extend([(i,i+len(foot),j),(j,i+len(foot),j+len(foot))])
export_checked("SM_HC_VistaHorizonCards",np.vstack((foot,outline)),cards)
