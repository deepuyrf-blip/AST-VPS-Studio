"""Blender entry point. Invoked by studio.py in a fresh factory session."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import time

import bpy
from mathutils import Vector, Quaternion

ROOT = Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
os.chdir(ROOT)
from direct import FPS, frames, load, require, write
from performance import acting, cue_keys
from stage import build_set, obj
from cast import Player, crowd
from objects import Objects
from framing import Framing,rotation


def configure(scene,story,args):
    require(bpy.app.version >= (4,3,0),"Use Blender 4.3+")
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
    bpy.context.preferences.filepaths.save_version = 0
    r = scene.render
    r.engine = {"cycles":"CYCLES","eevee":"BLENDER_EEVEE"}[story.get("engine","cycles")]
    r.resolution_x,r.resolution_y,r.resolution_percentage = 1080,1920,100
    r.fps,r.fps_base = FPS,1
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGB"
    r.image_settings.color_depth = "8"
    r.image_settings.compression = 20
    r.film_transparent = False
    r.use_motion_blur = True
    r.motion_blur_shutter = story.get("shutter",.32)
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = story.get("exposure",-.62)
    scene.cycles.samples = story.get("samples",48)
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.max_bounces=5
    scene.cycles.diffuse_bounces=2
    scene.cycles.glossy_bounces=2
    scene.cycles.sample_clamp_indirect=5
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = .025
    if r.engine=="BLENDER_EEVEE":
        scene.eevee.taa_render_samples = story.get("samples",48)
        return "EEVEE"
    if args.device=="cpu":
        scene.cycles.device="CPU"
        return "CPU"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for backend in ("OPTIX","CUDA","HIP","METAL","ONEAPI"):
        try:
            prefs.compute_device_type = backend
            prefs.refresh_devices()
            names=[]
            for d in prefs.devices:
                d.use = d.type==backend
                if d.use:
                    names.append(d.name)
            if names:
                scene.cycles.device = "GPU"
                return f"{backend}: {', '.join(names)}"
        except (TypeError,RuntimeError):
            continue
    raise RuntimeError("No Cycles GPU found. Check the requested runtime; CPU requires --device cpu.")


def sky(scene):
    world = bpy.data.worlds.new("Daylight")
    scene.world = world
    world.use_nodes=True
    tree=world.node_tree
    fill = tree.nodes.get("Background")
    background = tree.nodes.new("ShaderNodeBackground")
    env=tree.nodes.new("ShaderNodeTexEnvironment")
    env.image=bpy.data.images.load(str(ROOT/"textures/sky/day.hdr"),check_existing=True)
    # Skylight reflections and fill use the same environment, with keyed time of day.
    tint=tree.nodes.new("ShaderNodeMixRGB")
    tint.blend_type="MULTIPLY"
    tint.inputs[0].default_value=.65
    tree.links.new(env.outputs[0],tint.inputs[2])
    tree.links.new(tint.outputs[0],fill.inputs[0])
    fill.inputs[1].default_value=.58
    mix=tree.nodes.new("ShaderNodeMixShader")
    path=tree.nodes.new("ShaderNodeLightPath")
    tree.links.new(path.outputs["Is Camera Ray"],mix.inputs[0])
    tree.links.new(fill.outputs[0],mix.inputs[1])
    tree.links.new(background.outputs[0],mix.inputs[2])
    tree.links.new(mix.outputs[0],tree.nodes.get("World Output").inputs[0])
    return tint.inputs[1],background.inputs[0]


def set_sky(colors,when,f):
    fill,sky_color = {"day":((.24,.32,.45),(.19,.59,1.24)),
                      "night":((.042,.058,.136),(.012,.031,.132)),
                      "golden":((.49,.38,.32),(1.75,.62,.27))}[when]
    for slot,col in zip(colors,(fill,sky_color)):
        slot.default_value = (*col,1)
        slot.keyframe_insert("default_value", frame=f)


def key_camera(cam,pose,offset,f):
    eye,aim=Vector(pose["at"]),Vector(pose["aim"])
    cam.location=eye+Vector((offset,0,0))
    direction=aim-eye
    cam.rotation_mode="QUATERNION"
    rot=rotation(pose)
    if cam.rotation_quaternion.dot(rot)<0:
        rot.negate()
    cam.rotation_quaternion=rot
    cam.data.lens=pose["lens"]
    cam.data.dof.focus_distance=pose["focus"]
    cam.data.dof.aperture_fstop=pose["fstop"]
    cam.keyframe_insert("location",frame=f)
    cam.keyframe_insert("rotation_quaternion",frame=f)
    cam.data.keyframe_insert("lens",frame=f)
    cam.data.dof.keyframe_insert("focus_distance",frame=f)
    return rot


def build(scene,story,plan,dest):
    colors = sky(scene)
    scene.frame_start,scene.frame_end=1,plan["frames"]
    stages,actors,cams = {},{},{}
    props,guards={},{}
    cues=cue_keys(plan)
    for i,(place,p) in enumerate(story["places"].items()):
        seed=story.get("seed",24)
        if p['set']=='street' and 'driving_lane' not in p and any(
                s['place']==place and s['action']=='drive' for s in plan['shots']):
            p=dict(p,driving_lane=True)
        root=build_set(place,p,i,seed,plan['frames'])
        stages[place]=root.location.x
        actors[place]={n:Player(root,n,story["cast"][n]) for n in p.get("actors",story["cast"])}
        props[place]=Objects(root,actors[place],story,plan,place)
        guards[place]=Framing(root,actors[place],props[place],p)
        crowd(root,p,plan,place,seed+83*i)
    for s in plan["shots"]:
        name=f'{s["id"]:03d} · {s["camera"]} / {s["move"]}'
        data=bpy.data.cameras.new(name)
        data.sensor_fit="VERTICAL"
        data.sensor_height=36
        data.clip_start=.035
        data.clip_end=68
        data.dof.use_dof=True
        data.dof.aperture_blades=7
        cam=obj(None,name,data=data)
        cams[s["id"]]=cam
        marker=scene.timeline_markers.new(name,frame=s["f"])
        marker.camera=cam
        when=story["places"][s["place"]].get("time","day")
        for f in (s["f"],s["stop"]-1):
            set_sky(colors,when,f)
    scene.camera=cams[1]
    for w in plan["words"]:
        scene.timeline_markers.new(f'W{w["id"]:03d} · {w["word"]}',frame=w["f"])
    mileage={}
    for s in plan['shots']:
        if s['action']=='drive':
            k=s['place'],s['who']
            s['odometer']=mileage.get(k,0)
            mileage[k]=s['odometer']+s['distance']
    paths = dest/"performance.jsonl"
    with paths.open("w",encoding="utf-8") as fp:
        for row in frames(story,plan):
            f,n,place=row["frame"],row["shot"],row["place"]
            s=plan["shots"][n-1]
            all_poses={}
            for name,actor in actors[place].items():
                q=acting(name,row,plan,story,cues)
                actor.key(row["points"][name],q,f,s if s.get('held') and s['who']==name else None)
                all_poses[name]=q
            report=props[place].key(row,s,all_poses)
            guards[place].take(s,row,report)
            fp.write(json.dumps(dict(frame=f,actors=all_poses,**report),separators=(",",":"))+"\n")
    framing=[guards[s['place']].apply(s,cams[s['id']],stages[s['place']],key_camera) for s in plan['shots']]
    write(dest/'framing.json',framing)
    scene.frame_set(1)
    for s in plan["shots"]:
        scene.frame_set(s["hit"])
        require(scene.camera==cams[s["id"]],f"Camera cut failed on {s['id']}")
    scene.frame_set(1)
    return cams


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def render(scene,plan,dest,args,cams,backend):
    preview=args.mode=="preview"
    out=dest/("preview" if preview else "frames")
    out.mkdir(exist_ok=True)
    if preview:
        scene.render.resolution_x=args.width
        scene.render.resolution_y=args.width*16//9
        scene.cycles.samples=args.samples
        if scene.render.engine=="BLENDER_EEVEE":
            scene.eevee.taa_render_samples=args.samples
        requested=sorted(set(map(int,args.select.split(","))))
    else:
        requested=range(1,plan["frames"]+1)
    print("RENDER",backend,scene.render.resolution_x,scene.render.resolution_y,flush=True)
    status=out/"checkpoint.json"
    saved=load(status) if status.exists() and not preview else {}
    done=saved.get("hashes",{})
    conf=[plan["revision"],bpy.app.version_string,scene.render.engine]
    require(not saved or saved["config"]==conf,"Resume mismatch; start a separate revision")
    elapsed,drawn=0,0
    shot=0
    for f in requested:
        require(1 <= f <= plan["frames"],"Frame out of bounds")
        path=out/f"{f:06d}.png"
        if not preview and path.is_file() and done.get(str(f))==digest(path):
            continue
        while plan["shots"][shot]["stop"]<=f:
            shot+=1
        s=plan["shots"][shot]
        scene.frame_set(f)
        require(scene.camera==cams[s["id"]],f"Frame {f}: inactive camera")
        scene.render.use_motion_blur=f not in (s["f"],s["stop"]-1) and scene.render.motion_blur_shutter>0
        temp=out/f".tmp-{f:06d}.png"
        scene.render.filepath=str(temp)
        tick=time.monotonic()
        bpy.ops.render.render(write_still=True)
        require(temp.exists() and temp.stat().st_size>128,f"Failed to write frame {f}")
        temp.replace(path)
        done[str(f)]=digest(path)
        elapsed+=time.monotonic()-tick
        drawn+=1
        if not preview:
            tmp=out/".checkpoint"
            write(tmp,dict(config=conf,device=backend,hashes=done))
            tmp.replace(status)
            if f==math.ceil(plan["frames"]/2):
                write(dest/"halfway.json",dict(config=conf,last=f,hashes=done))
                print("HALFWAY: persist frames and project to durable storage",flush=True)
            if drawn==1 or drawn%15==0 or f==plan["frames"]:
                print(f"FRAME {f}/{plan['frames']} ETA {(plan['frames']-f)*elapsed/drawn/60:.1f} min",flush=True)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("mode",choices=["check","bake","preview","frames"])
    parser.add_argument("out",type=Path)
    parser.add_argument("--device",choices=["cpu","gpu"],default="cpu")
    parser.add_argument("--select",default="1")
    parser.add_argument("--width",type=int,default=360)
    parser.add_argument("--samples",type=int,default=8)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    dest=args.out.resolve()
    plan=load(dest/"plan.json")
    story=load("story.json")
    if args.mode=="frames":
        require(plan["master_ready"] and not story.get("demo"),"Use studio.py with a locked voice for master")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    backend=configure(scene,story,args)
    cams=build(scene,story,plan,dest)
    print(f"CHECK: {len(cams)} cameras · {plan['frames']} frames · {len(bpy.data.objects)} objects",flush=True)
    if args.mode=="bake":
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=str(dest/"scene.blend"),compress=True)
    if args.mode in ("preview","frames"):
        render(scene,plan,dest,args,cams,backend)


if __name__=="__main__":
    main()
