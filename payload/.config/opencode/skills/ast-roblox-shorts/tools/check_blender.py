"""Offline compatibility audit: construct shader maps, parse glTFs, test controls. No render."""
from pathlib import Path
import sys, os
root=Path(__file__).resolve().parents[1]/"template"
sys.path.insert(0,str(root))
os.chdir(root)
import bpy
from direct import load,require
from stage import obj,material,SURFACES
from wardrobe import HAIRS, FACES, attach_hair,printed,patch

bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
for k in sorted(SURFACES):
    material("ddaa66",k)
for i,style in enumerate(load("outfits/catalog.json")):
    for part in ("torso","leg","arm"):
        printed(style["id"],part,"336677","ffb67a")
for name,layers in FACES.items():
    for j,layer in enumerate(layers):
        if layer:
            patch(layer,j)
for path in sorted(Path('faces').glob('*.png')):
    patch(path.name,('eyes','mouth','decal').index(path.stem.split('-')[0]))
for i,(key,meta) in enumerate(HAIRS.items()):
    head=obj(None,"Test "+key,(i*3,0,0))
    hair=attach_hair(head,key)
    bpy.context.view_layer.update()
    require(any(o.type=="MESH" for o in hair.children_recursive),key)
for image in bpy.data.images:
    if image.source=="FILE":
        require(image.size[0]>0 and image.size[1]>0,image.name)
print("PASS: Blender constructed all wardrobe materials, face layers, surfaces and",len(HAIRS),"hair attachments.")
