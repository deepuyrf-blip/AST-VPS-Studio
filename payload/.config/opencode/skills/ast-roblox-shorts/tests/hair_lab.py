"""Measure how much of the normal eyes and brows the imported hair hides.

blender -b --factory-startup --python-exit-code 1 -P tests/hair_lab.py -- /tmp/hair.json
Uses straight lines to opaque decal samples; does not test lighting, expression or focus.
"""
import math,sys,os
from pathlib import Path
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector

dest=Path(sys.argv[sys.argv.index('--')+1]).resolve()
root=Path(__file__).resolve().parents[1]/'template'
sys.path.insert(0,str(root));os.chdir(root)
from appearance import HAIR,HAIR_OFFSET,SAFE_HAIR
from wardrobe import patch,attach_hair
from stage import obj
from direct import write

def sample_face(layer):
    mesh=patch(layer,0)
    im=next(n.image for n in mesh.materials[0].node_tree.nodes if n.type=='TEX_IMAGE')
    w,h=im.size
    values=np.empty(w*h*4,dtype='float32')
    im.pixels.foreach_get(values)
    samples=[]
    for row,col in np.argwhere(values.reshape(h,w,4)[2::5,2::5,3]>.5):
        s=(5*col+2.5)*48/w
        v=(5*row+2.5)/h
        i=math.floor(s)
        vs=mesh.vertices
        left=vs[2*i].co.lerp(vs[2*i+1].co,v)
        right=vs[2*i+2].co.lerp(vs[2*i+3].co,v)
        samples.append(left.lerp(right,s-i))
    assert samples
    return samples

def measure(group,samples,offset):
    trees=[]
    for mesh in group.children_recursive:
        if mesh.type!='MESH':continue
        trees.append(BVHTree.FromPolygons([mesh.matrix_world@v.co+offset for v in mesh.data.vertices],
                                          [list(p.vertices) for p in mesh.data.polygons]))
    assert trees
    cover=[]
    for angle in (-36,0,36):
        yaw=math.radians(angle)
        eye=Vector((4*math.sin(yaw),-4*math.cos(yaw),.23))
        hit=0
        for sample in samples:
            delta=eye-sample
            if any(tree.ray_cast(sample,delta.normalized(),delta.length)[0] is not None for tree in trees):
                hit+=1
        cover.append(round(hit*100/len(samples),2))
    return cover

bpy.ops.wm.read_factory_settings(use_empty=True)
eyes=sample_face('eyes-Normal.png')
brows=sample_face('eyes-concerned.png')
results={}
for key in HAIR:
    anchor=obj(None,'Anchor')
    hair=attach_hair(anchor,key,HAIR_OFFSET.get(key,(0,0,0)))
    bpy.context.view_layer.update()
    coverage=measure(hair,eyes,Vector())
    result={'name':HAIR[key]['name'],'auto':key in SAFE_HAIR,'eyes':coverage,
            'concerned':measure(hair,brows,Vector())}
    if max(coverage)>10 or max(result['concerned'])>23:
        for dy,dz in ((.01,.031),(.02,.053),(.024,.084),(.04,.102),(.068,.12)):
            extra=Vector((0,dy,dz))
            rate=measure(hair,eyes,extra)
            other=measure(hair,brows,extra)
            result.update(extra=[0,dy,dz],adjusted=rate,adjusted_concerned=other)
            if max(rate)<8 and max(other)<17:break
    results[key]=result
    print('HAIR',key,result,flush=True)
write(dest,dict(blender=bpy.app.version_string,angles=[-36,0,36],samples=[len(eyes),len(brows)],results=results))
assert len(results)==len(HAIR)
assert all(max(r['eyes'])<=10 and max(r['concerned'])<=23 for r in results.values() if r['auto'])
