"""Classic rounded head, six-panel UV garments and hinged limb controls."""
import math
from functools import lru_cache
from pathlib import Path
import bpy
from mathutils import Vector, Euler
from direct import load
from stage import box, obj, geometry, material, import_asset, rgb
from speech import mouth_art

from appearance import EXPRESSIONS,ALIASES,HAIR as HAIRS,garments,HAIR_OFFSET
FACES={**EXPRESSIONS,**{k:EXPRESSIONS[v] for k,v in ALIASES.items()}}
PANELS={
    # Front, back, -X, +X, top, bottom origins in the supplied atlas
    "chest":((231,74),(427,74),(165,74),(361,74),(231,8),(231,204)),
    "R":((217,355),(85,355),(19,355),(151,355),(217,289),(217,485)),
    "L":((308,355),(440,355),(374,355),(506,355),(308,289),(308,485))
}


def texture(tree,path):
    tex=tree.nodes.new("ShaderNodeTexImage")
    tex.image=bpy.data.images.load(str(Path(path).resolve(strict=True)),check_existing=True)
    tex.extension="CLIP"
    return tex


@lru_cache(None)
def printed(ref,part,base,skin,shirt_id=None,pants_id=None):
    files=garments(ref,shirt_id,pants_id)
    layers={"torso":["pants","shirt"],"arm":["shirt"],"leg":["pants"]}[part]
    mat=material(base,"cloth").copy()
    mat.name=f"{ref} · {part}"
    tree=mat.node_tree
    shader=tree.nodes.get("Principled BSDF")
    target=shader.inputs["Base Color"]
    valid=[files[v] for v in layers if v in files]
    if not valid:
        return mat
    source=None
    for f in valid:
        tex=texture(tree,f)
        mix=tree.nodes.new("ShaderNodeMixRGB")
        mix.inputs[1].default_value=(*rgb(skin),1)
        if source is not None:
            tree.links.new(source,mix.inputs[1])
        tree.links.new(tex.outputs["Alpha"],mix.inputs[0])
        tree.links.new(tex.outputs["Color"],mix.inputs[2])
        source=mix.outputs[0]
    tree.links.new(source,target)
    return mat


@lru_cache(None)
def panel_mesh(layout,dims,mat,lo,hi):
    mesh=geometry("box",dims,.025,mat).copy()
    uv=mesh.uv_layers.new(name="Wardrobe")
    for poly in mesh.polygons:
        nx,ny,nz=poly.normal
        axis=max(range(3),key=lambda i:abs(poly.normal[i]))
        face=(2+(nx>0),int(ny>0),4+(nz<0))[axis]
        px,py=PANELS[layout][face]
        w=128 if layout=="chest" and axis!=0 else 64
        h=64 if axis==2 else 128
        for loop in poly.loop_indices:
            co=mesh.vertices[mesh.loops[loop].vertex_index].co
            x,y,z=[co[i]/dims[i]+.5 for i in range(3)]
            u,v=((x,1-z),(1-x,1-z),(1-y,1-z),(y,1-z),(x,1-y),(x,y))[face]
            if axis!=2:
                v=lo+(hi-lo)*v
            uv.data[loop].uv=((px+1+u*(w-2))/585,1-(py+1+v*(h-2))/559)
    return mesh


def attach_hair(parent,ident,adjust=(0,0,0)):
    h=HAIRS[str(ident)]
    anchor={"LegacyHat":.5,"HairAttachment":.6,"FaceCenterAttachment":0,"HatAttachment":.6}[h["attachName"]]
    offsets=h.get("offset",[0]*3)
    nudge=h.get("nudge",[0]*3)
    p=[a-b+c+d for a,b,c,d in zip((0,anchor+.09,0),h["attach"],offsets,nudge)]
    factors=h["scale"]
    if h["meshClass"]=="MeshPart":
        mn,mx=h["bbox"]
        factors=[s/(b-a) for a,b,s in zip(mn,mx,h["size"])]
        p=[x-(a+b)*k/2 for x,a,b,k in zip(p,mn,mx,factors)]
    pivot=obj(parent,"Hair attachment",adjust,rot=(0,0,180+h.get("turn",0)))
    unit=.49
    root,items=import_asset(pivot,{"file":"hair/"+h["file"],"at":(p[0]*unit,-p[2]*unit,p[1]*unit)})
    root.scale=tuple(factors[i]*unit for i in (0,2,1))
    if h.get("flip"):
        root.rotation_euler.x=math.pi
    for part in items:
        if part.type!="MESH":
            continue
        if not part.data.materials:
            part.data.materials.append(material("503327","felt"))
        for mat in part.data.materials:
            if not mat or not mat.node_tree:
                continue
            for bsdf in mat.node_tree.nodes:
                if bsdf.type=="BSDF_PRINCIPLED":
                    for channel,value in (("Roughness",.78),("Metallic",0),("Specular IOR Level",.17)):
                        socket=bsdf.inputs[channel]
                        for link in list(socket.links):
                            mat.node_tree.links.remove(link)
                        socket.default_value=value
    return root


@lru_cache(None)
def decal(name):
    m=bpy.data.materials.new("Expression · "+name)
    m.use_nodes=True
    tree=m.node_tree
    im=texture(tree,Path("faces")/name)
    shader=tree.nodes.get("Principled BSDF")
    shader.inputs["Specular IOR Level"].default_value=.04
    shader.inputs["Roughness"].default_value=.88
    # The monochrome normal layers in the supplied pack are white alpha masks.
    if name in ("eyes-Normal.png","eyes-Happy.png","eyes-HardBlink.png","eyes-Tired.png",
                "mouth-HappyOpened.png","mouth-Normal.png","mouth-Oooh.png","mouth-AngryOpened.png","mouth-Happy.png"):
        shader.inputs["Base Color"].default_value=(.009,.004,.003,1)
    else:
        tree.links.new(im.outputs["Color"],shader.inputs["Base Color"])
    tree.links.new(im.outputs["Alpha"],shader.inputs["Alpha"])
    return m


@lru_cache(None)
def patch(name,index):
    mesh=bpy.data.meshes.new("Curved ink · "+name)
    verts=[]; faces=[]; coords=[]
    for i in range(49):
        a=(i/48-.5)*2.56
        for j in range(2):
            radius=.3108+index*.00055
            verts.append((radius*math.sin(a),-radius*math.cos(a),.51*(j-.5)-.022))
            coords.append((i/48,j))
        if i:
            n=i*2
            faces.append((n-2,n,n+1,n-1))
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    uv=mesh.uv_layers.new()
    for loop in mesh.loops:
        uv.data[loop.index].uv=coords[loop.vertex_index]
    for p in mesh.polygons:
        p.use_smooth=True
    mesh.materials.append(decal(name))
    return mesh


class Expression:
    def __init__(self,head):
        self.head=head
        self.pool={}
        self.active=set()
        self.glasses=None

    def key(self,q,f):
        eyes,mouth,mark=FACES[q["face"]]
        mouth=mouth_art(q,mouth)
        layers=q.get("layers",{})
        eyes,mouth,mark=(layers.get("eyes",eyes),layers.get("mouth",mouth),layers.get("decal",mark))
        if q["blink"]<.42:
            eyes="eyes-ClosedEyes.png"
        visible=set()
        if q['face']=='glasses' and self.glasses is None:
            self.glasses=[]
            for sign in (-1,1):
                for z in (-.078,.086):
                    self.glasses.append(box(self.head,'Spectacles',(sign*.134,-.323,z),(.248,.022,.022),'282238',.01))
                for x in (.022,.247):
                    self.glasses.append(box(self.head,'Spectacles',(sign*x,-.323,.005),(.022,.022,.166),'282238',.01))
            self.glasses.append(box(self.head,'Bridge',(0,-.323,.016),(.062,.025,.026),'282238',.01))
            if f>1:
                for o in self.glasses:self.switch(o,False,f-1)
        for o in self.glasses or ():self.switch(o,q['face']=='glasses',f)
        for i,name in enumerate([eyes,mouth,mark]):
            if not name:
                continue
            if name not in self.pool:
                o=obj(self.head,name,data=patch(name,i))
                o.visible_shadow=False
                self.pool[name]=o
                if f>1:
                    self.switch(o,False,f-1)
            o=self.pool[name]
            if i==0:
                o.rotation_euler.z=q["gaze"]*.085
                o.keyframe_insert("rotation_euler",frame=f)
                o.location.z=.012*q.get("brow",0)
                o.scale.z=max(.25,min(1.,q["blink"]*1.3)) if q["blink"]>=.42 else 1.
                o.keyframe_insert("scale",frame=f)
                o.keyframe_insert("location",frame=f)
            visible.add(name)
        for name in visible^self.active:
            self.switch(self.pool[name],name in visible,f)
        self.active=visible

    @staticmethod
    def switch(o,state,f):
        o.hide_render=o.hide_viewport=not state
        for key in ("hide_render","hide_viewport"):
            o.keyframe_insert(key,frame=f)


def classic(actor,c):
    skin=c.get("skin","f6b776")
    ref=c["wardrobe"]
    shirt=c.get("shirt","168ead")
    pants=c.get("pants","253461")
    def piece(parent,name,at,dims,part,layout,lo=0,hi=1):
        mat=printed(ref,part,pants if part=="leg" else shirt,skin,c.get('shirt_id'),c.get('pants_id'))
        return obj(parent,name,at,panel_mesh(layout,dims,mat,lo,hi))
    actor.head.location.z=1.095
    actor.jacket=piece(actor.body,"Jacket",(0,0,.41),(.805,.414,.82),"torso","chest")
    box(actor.body,"Neck",(0,0,.827),(.275,.275,.15),skin,.035,"skin",shape="cyl")
    head=box(actor.head,"Classic head",(0,0,0),(.618,.618,.548),skin,.062,"skin",shape="cyl")
    for poly in head.data.polygons:
        poly.use_smooth=abs(poly.normal.z)<.999
    actor.ink=Expression(actor.head)
    if c.get("hair_id"):
        actor.hair=attach_hair(actor.head,c["hair_id"],c.get("hair_offset",HAIR_OFFSET.get(str(c['hair_id']),[0,0,0]))).parent
        actor.hair_rest=actor.hair.rotation_euler.copy()
    actor.elbows=[]
    actor.knees=[]
    actor.wrists=[]
    actor.ankles=[]
    actor.pieces=[]
    for i,(arm,leg,layout) in enumerate(((actor.right,actor.legR,"R"),(actor.left,actor.legL,"L"))):
        side=2*i-1
        arm.location=(side*.617,0,.738)
        arm.rotation_mode="QUATERNION"
        elbow=obj(arm,layout+" · elbow",(0,0,-.33))
        elbow.rotation_mode="QUATERNION"
        actor.elbows.append(elbow)
        piece(arm,"Upper arm",(0,0,-.126),(.398,.406,.412),"arm",layout,0,.5)
        piece(elbow,"Forearm",(0,0,-.108),(.395,.402,.236),"arm",layout,.5,.78)
        grip=obj(elbow,layout+" · wrist",(0,0,-.316))
        actor.wrists.append(grip)
        box(grip,"Hand",(0,0,0),(.392,.399,.188),skin,.026,"skin")
        leg.location.x=side*.205
        leg.rotation_mode='YXZ'
        knee=obj(leg,layout+" · knee",(0,0,-.334))
        actor.knees.append(knee)
        thigh=piece(leg,"Thigh",(0,0,-.167),(.4,.409,.338),"leg",layout,0,.415)
        shin=piece(knee,"Shin",(0,0,-.138),(.399,.41,.281),"leg",layout,.415,.755)
        actor.pieces.append((thigh,shin))
        ankle=obj(knee,layout+" · ankle",(0,0,-.276))
        ankle.rotation_mode='QUATERNION'
        actor.ankles.append(ankle)
        piece(ankle,"Foot",(0,-.012,-.1),(.399,.435,.20),"leg",layout,.755,1)


def solve_arm(actor,i,q,f):
    arm=(actor.right,actor.left)[i]
    sign=2*i-1
    label=('right','left')[i]
    key=('R','L')[i]
    fore=actor.elbows[i]
    grip=actor.wrists[i]
    upper=Euler((math.radians(-q[label]),math.radians(-sign*(q["spread"]+q["spread"+key])),0),"YXZ").to_quaternion()
    lower=Euler((math.radians(-q["elbow"+key]),0,0)).to_quaternion()
    target=q.get('targets',{}).get(label)
    clap=q.get('clapping')
    if clap:
        local=Vector((sign*clap['width'],-.404,.61))
        target=dict(target=(actor.base.matrix_basis@actor.body.matrix_basis)@local,weight=clap['reach'])
    if target:
        body=actor.base.matrix_basis@actor.body.matrix_basis
        dst=body.inverted()@Vector(target['target'])-arm.location
        d=dst.length
        if d>=.647 and target['weight']<.999:
            dst*=.645/d;d=.645
        if not .025<d<.647:
            raise ValueError(f"{actor.base.name}, {label} F{f}: contact {d:.3f}m outside reach; move hand target or actor (max .646m)")
        axis=dst.normalized()
        pole=Vector((sign*.24,.22,-1))
        cross=(pole-axis*axis.dot(pole)).normalized()
        step=(.33**2-.316**2+d*d)/(2*d)
        joint=axis*step+cross*math.sqrt(max(0,.33**2-step**2))
        down=Vector((0,0,-1))
        goal=down.rotation_difference(joint.normalized())
        end=goal.inverted()@down.rotation_difference((dst-joint).normalized())
        upper=upper.slerp(goal,target['weight'])
        lower=lower.slerp(end,target['weight'])
    for item,angle in ((arm,upper),(fore,lower)):
        if item.rotation_quaternion.dot(angle)<0:angle.negate()
        item.rotation_quaternion=angle
        item.keyframe_insert("rotation_quaternion",frame=f)
    grip.rotation_mode='QUATERNION'
    hand=Euler((0,math.radians(q["wrist"+key]),0)).to_quaternion()
    if clap:hand=hand.slerp((upper@lower).inverted(),clap['reach'])
    if grip.rotation_quaternion.dot(hand)<0:hand.negate()
    grip.rotation_quaternion=hand
    grip.keyframe_insert("rotation_quaternion",frame=f)


def articulate(actor,q,f):
    """Solve both links to the ankle and counter-rotate the entire shoe."""
    actor.ink.key(q,f)
    if hasattr(actor,'hair'):
        actor.hair.rotation_euler.x=actor.hair_rest.x+math.radians(q["hair_swing"])
        actor.hair.keyframe_insert("rotation_euler",frame=f)
    actor.jacket.rotation_euler.y=math.radians(q["cloth_swing"])
    actor.jacket.keyframe_insert("rotation_euler",frame=f)
    for i,(leg,knee,ankle) in enumerate(zip((actor.legR,actor.legL),actor.knees,actor.ankles)):
        solve_arm(actor,i,q,f)
        y,rise=q["feet"][i]
        x,y,turn=q['shoes'][i] if 'shoes' in q else (0,y,0)
        seat=q["seated"]
        height=.61-q["bend"]-rise
        leg.rotation_euler.y=-math.atan2(x,height) if x else 0
        if x:height=math.hypot(x,height)
        y-=q["hips"]
        length=math.hypot(y,height)
        upper=.334+.026*seat
        lower=.276+(max(.20,height)-.276)*seat
        stretch=max(1,length/(upper+lower))
        upper*=stretch;lower*=stretch
        if length<abs(upper-lower)+.001:upper=lower=(upper+lower)/2
        clamp_acos=lambda x:math.acos(max(-1,min(1,x)))
        angle=clamp_acos((length**2+upper**2-lower**2)/(2*max(.00001,length)*upper))
        flex=clamp_acos((length**2-upper**2-lower**2)/(2*upper*lower))
        leg.rotation_euler.x=math.atan2(y,height)-angle
        leg.location.y=q['hips']
        leg.location.z=.81-q['bend']
        knee.location.z=-upper
        knee.rotation_euler.x=flex
        ankle.location.z=-lower
        ankle.rotation_quaternion=(leg.rotation_euler.to_quaternion()@knee.rotation_euler.to_quaternion()).inverted()@Euler((0,0,math.radians(turn))).to_quaternion()
        for segment,h,rest in zip(actor.pieces[i],(upper,lower),(.334,.276)):
            segment.scale.z=h/rest
            segment.location.z=-h/2
            segment.keyframe_insert("location",frame=f)
            segment.keyframe_insert("scale",frame=f)
        for part in (leg,knee,ankle):
            part.keyframe_insert('rotation_quaternion' if part==ankle else 'rotation_euler',frame=f)
            part.keyframe_insert("location",frame=f)
