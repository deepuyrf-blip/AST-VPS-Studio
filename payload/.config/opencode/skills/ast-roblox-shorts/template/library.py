"""Search locally: python3 library.py [text]. Use --check for all linked data."""
from pathlib import Path
import json
import sys
from direct import load, require
from appearance import EXPRESSIONS,ALIASES,COMPLEMENTS,HAIR_ALIASES,SAFE_HAIR,garments

ROOT=Path(__file__).resolve().parent


def catalog():
    outfits=load(ROOT/"outfits/catalog.json")
    hair=load(ROOT/"hair/index.json")
    faces=EXPRESSIONS
    sets=load(ROOT/"kits/index.json")
    rows=[]
    for x in outfits:
        folder=ROOT/"outfits"/x["id"]
        layers=load(folder/"outfit.json")["files"]
        coverage=" + ".join(sorted(layers))
        if x['id'] in COMPLEMENTS:coverage+="; paired with "+COMPLEMENTS[x['id']]
        rows.append(("wardrobe",x["id"],x["name"]+" · "+coverage+" · "+x.get("tags",""),[folder/y for y in layers.values()]))
    rows.extend(("hair_id",k,h["name"]+(" · mesh alias "+HAIR_ALIASES[k] if k in HAIR_ALIASES else
                 "" if k in SAFE_HAIR else " · manual eye clearance check"),[ROOT/"hair"/h["file"]]) for k,h in hair.items())
    rows.extend(("face",k,"expression",[ROOT/"faces"/i for i in items if i]) for k,items in faces.items())
    rows.extend(("face_alias",k,"same as "+v,[ROOT/"faces"/i for i in faces[v] if i]) for k,v in ALIASES.items())
    rows.extend(('layer',p.name,p.stem.split('-')[0],[p]) for p in sorted((ROOT/'faces').glob('*.png')))
    rows.extend(("asset",item["file"],item["title"],[ROOT/item["file"]]) for item in sets.values())
    rows.extend(("vehicle",f.relative_to(ROOT).as_posix(),f.stem,[f]) for f in sorted((ROOT/"vehicles").rglob("*.glb")))
    rows.extend(("surface",f.stem,"base + normal",[f,f.with_name(f.stem+"_n.jpg")])
                for f in sorted((ROOT/"textures").glob("*.jpg")) if not f.stem.endswith("_n"))
    return rows


def check():
    from collections import Counter
    from PIL import Image
    rows=catalog()
    for typ,k,name,paths in rows:
        require(paths and all(p.is_file() for p in paths),f"Missing {typ} {k}: {paths}")
        if typ=='wardrobe':require(all((ROOT/p).is_file() for p in garments(k).values()),k)
        for p in paths:
            if p.suffix==".glb":
                raw=p.read_bytes()
                require(raw[:4]==b"glTF" and int.from_bytes(raw[8:12],"little")==len(raw),f"Bad container: {p}")
                require(json.loads(raw[20:20+int.from_bytes(raw[12:16],"little")])["meshes"],str(p))
            if p.suffix==".gltf":
                obj=load(p)
                for item in obj.get("buffers",[])+obj.get("images",[]):
                    uri=item.get("uri","")
                    if uri and not uri.startswith("data:"):
                        require((p.parent/uri).is_file(),str(p)+" missing "+uri)
    for folder in ["outfits","textures","faces"]:
        for p in (ROOT/folder).rglob("*"):
            if p.suffix in (".webp",".png",".jpg"):
                with Image.open(p) as image:
                    image.load()
                    if p.suffix==".webp":
                        require(image.size==(585,559),str(p))
    print(dict(Counter(r[0] for r in rows)))


if __name__=="__main__":
    query=" ".join(sys.argv[1:]).lower()
    if query=="--check":
        check()
    else:
        for typ,k,name,files in catalog():
            if query in f"{typ} {k} {name}".lower():
                print(typ,k,name)
