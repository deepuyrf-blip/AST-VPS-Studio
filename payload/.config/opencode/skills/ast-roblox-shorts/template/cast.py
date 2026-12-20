"""An articulated block ensemble with local shoulder, head, leg and expression controls."""
from math import radians, sin, cos, pi, atan2, hypot
from random import Random
import re
from mathutils import Vector

from direct import ease
from stage import box, obj, oval, import_asset
from wardrobe import classic, articulate, printed, panel_mesh
from space import lanes, INDOOR, terrain
from roles import ROLES,locals_for

INK = "211728"
SKINS = ("ffc393","ea9b69","9c5339","78432e","fcba85","b96c49")
SHIRTS = ("ff4843","00aacc","ffc12a","ac4dde","158d68","ee6e20","395dcc","f33983")
HAIR = ("38202a","25172a","713522","f2ac3e","442520")


def imported(actor, spec):
    """Map an artist's separate rigid meshes, keeping each supplied rest transform."""
    import bpy
    root, items = import_asset(actor.base, dict(file=spec["model"],scale=spec.get("model_scale",1)))
    bpy.context.view_layer.update()
    mapping = spec["parts"]
    for key in ("body","head","left","right","legL","legR"):
        if key not in mapping:
            raise ValueError(f"{spec['model']}: missing part {key}")
    for key, value in mapping.items():
        for name in value if isinstance(value,list) else [value]:
            matches = [o for o in items if re.sub(r"\.\d{3}$","",o.name)==name or o.name==name]
            if len(matches)!=1:
                raise ValueError(f"{spec['model']}: identify one {name}, found {len(matches)}")
            part = matches[0]
            matrix = part.matrix_world.copy()
            part.parent = getattr(actor,key)
            part.matrix_world = matrix
    if "mouth" not in mapping and spec.get("speaking",True):
        raise ValueError("Map a separate mouth mesh/pivot or set speaking:false for a silent character")
    return root


class Player:
    def __init__(self,root,name,spec):
        self.base = obj(root,"ACTOR · "+name)
        self.base.scale = (spec.get("size",1),)*3
        self.body = obj(self.base,name+" · pelvis",(0,0,.80))
        self.head = obj(self.body,name+" · head",(0,0,1.16))
        self.right = obj(self.body,name+" · R shoulder",(-.525,0,.66))
        self.left = obj(self.body,name+" · L shoulder",(.525,0,.66))
        self.legR = obj(self.base,name+" · R hip",(-.197,0,.81))
        self.legL = obj(self.base,name+" · L hip",(.197,0,.81))
        self.mouth = obj(self.head,name+" · mouth",(0,-.362,-.125))
        self.eyes, self.brows, self.shoes = [], [], []
        if spec.get("model"):
            if spec.get('bones'):
                from skeleton import Rig
                self.rig=Rig(self,spec)
            else:imported(self,spec)
        elif spec.get("wardrobe"):
            classic(self,spec)
        else:
            self.build(spec)
        for prop in spec.get("props",[]):
            hand = {"left":self.left,"right":self.right,"head":self.head,"body":self.body}[prop["parent"]]
            if hasattr(self,"elbows") and prop["parent"] in ("left","right"):
                hand=self.wrists[int(prop["parent"]=="left")]
                prop=dict(prop,at=prop.get("grip_at",tuple(Vector(prop.get("at",(0,0,-.59)))+Vector((0,0,.59)))))
            import_asset(hand,prop)

    def build(self,c):
        skin,top = c.get("skin",SKINS[0]),c.get("shirt",SHIRTS[1])
        pants,hair = c.get("pants","233558"),c.get("hair","45212a")
        trim = c.get("trim","ffe5b8")
        box(self.body,"Sweatshirt",(0,0,.39),(.79,.48,.81),top,.069,"cloth")
        box(self.body,"Rib knit",(0,0,.045),(.78,.484,.108),top,.038,"cloth")
        box(self.body,"Neck",(0,0,.795),(.37,.34,.22),skin,.063,"skin")
        varsity = c.get("outfit")=="varsity"
        if varsity:
            box(self.body,"Ribbed collar",(0,-.018,.751),(.485,.49,.12),trim,.051,"cloth")
            for j in range(4):
                oval(self.body,"Snap",(0,-.252,.18+j*.144),(.036,.023,.036),"ffdd90","metal")
            for d in (-1,1):
                box(self.body,"Chevron",(.181+d*.047,-.251,.549),(.133,.016,.047),"fff4de",.007,"cloth",(0,-d*36,0))
        else:
            box(self.body,"Hood",(0,.18,.68),(.745,.31,.36),top,.11,"cloth")
            box(self.body,"Zipper",(0,-.247,.391),(.024,.015,.674),trim,.006,"metal")
            box(self.body,"Zip tab",(0,-.267,.583),(.049,.028,.091),"ffd76e",.012,"metal")
        for s,arm,leg in ((-1,self.right,self.legR),(1,self.left,self.legL)):
            arm.rotation_mode="YXZ"
            if not varsity:
                box(self.body,"Hood cord",(s*.133,-.26,.601),(.022,.023,.273),trim,.008,"cloth",(0,s*5,0))
            box(self.body,"Welt pocket",(s*.174,-.247,.194),(.205,.022,.046),trim,.011,"cloth",(0,-s*31,0))
            box(arm,"Sleeve",(0,0,-.17),(.31,.41,.605),trim if varsity else top,.062,"cloth")
            box(arm,"Band",(0,0,-.344),(.317,.418,.067),top if varsity else trim,.017,"cloth")
            box(arm,"Cuff",(0,0,-.445),(.307,.407,.103),top,.017,"cloth")
            box(arm,"Palm",(0,0,-.59),(.294,.373,.272),skin,.07,"skin")
            box(leg,"Trouser",(0,0,-.317),(.375,.428,.673),pants,.047,"cloth")
            shoe = obj(leg,"Sneaker pivot",(0,0,-.66))
            self.shoes.append(shoe)
            box(shoe,"Sneaker",(0,-.041,-.034),(.373,.56,.173),c.get("shoe",top),.044,"cloth")
            box(shoe,"Rubber",(0,-.043,-.12),(.378,.571,.06),"fbf8ef",.022)
            for i in range(2):
                box(shoe,"Lace",(0,-.205-i*.05,.052),(.17,.024,.019),"fff9df",.007)
        box(self.head,"Face",(0,0,0),(.865,.715,.778),skin,.206,"skin")
        for s in (-1,1):
            oval(self.head,"Ear",(s*.422,0,-.035),(.113,.181,.211),skin,"skin")
            eye = obj(self.head,"Blink",(s*.157,-.357,.031))
            oval(eye,"Iris",(0,0,0),(.09,.034,.143),INK,"eye")
            oval(eye,"Glint",(-.014,-.017,.031),(.026,.012,.032),"ffffff","light")
            self.eyes.append(eye)
            self.brows.append(box(self.head,"Brow",(s*.165,-.353,.157),(.149,.034,.032),hair,.014))
            oval(self.head,"Freckle",(s*.227,-.356,-.05),(.023,.01,.022),"c4734c")
        oval(self.mouth,"Lip",(0,0,0),(.205,.032,.117),"3f1829")
        oval(self.mouth,"Tongue",(0,-.016,-.023),(.119,.009,.045),"eb6672")
        style=c.get("style","sweep")
        box(self.head,"Hair cap",(0,.042,.303),(.94,.78,.319),hair,.155,"felt")
        for s in (-1,1):
            box(self.head,"Sideburn",(s*.398,.084,.123),(.135,.49,.334),hair,.065,"felt")
        if style=="curls":
            for i in range(12):
                oval(self.head,"Curl",(.365*cos(i*pi/6),.31*sin(i*pi/6),.371+.032*(i%3)),
                     (.314,.268,.291),hair,"felt")
        elif style=="cap":
            box(self.head,"Cap",(0,.018,.409),(.989,.86,.351),top,.166,"cloth")
            box(self.head,"Visor",(0,-.435,.306),(.913,.419,.074),trim,.033,"cloth")
        elif style in ("sweep","bun","bob"):
            for i in range(5):
                oval(self.head,"Fringe",(-.32+i*.151,-.298,.396+.035*sin(i)),
                     (.239,.258,.425 if style!="bun" else .33),hair,"felt",
                     (12,(43-i*5 if style=="sweep" else 26-i*13),0))
            if style=="bun":
                oval(self.head,"Top knot",(0,.22,.607),(.523,.514,.518),hair,"felt")
                box(self.head,"Tie",(0,.19,.465),(.51,.512,.089),trim,.04,shape="cyl")
            elif style=="bob":
                box(self.head,"Bob",(0,.265,.008),(.97,.413,.95),hair,.168,"felt")
        else:
            raise ValueError(f"Unknown haircut: {style}")

    def key(self,at,q,f,held=None):
        self.base.location = (*at[:2],at[2]+q["lift"])
        self.base.rotation_euler.z = radians(q["yaw"])
        self.body.location = (q["sway"],q["hips"],.8-q["bend"])
        self.body.rotation_euler.x = radians(q["lean"])
        self.body.rotation_euler.y = radians(q["roll"])
        self.body.rotation_euler.z = radians(q["twist"])
        self.head.rotation_euler = tuple(map(radians,(q["pitch"],q["tilt"],q["turn"])))
        for item in (self.base,self.body):
            item.keyframe_insert("location",frame=f)
            item.keyframe_insert("rotation_euler",frame=f)
        self.head.keyframe_insert("rotation_euler",frame=f)
        if hasattr(self,'rig'):
            if held:
                from objects import held_grip
                held_grip(self,q,held,f)
            self.rig.key(q,f)
            return
        if hasattr(self,"ink"):
            if held:
                from objects import held_grip
                held_grip(self,q,held,f)
            articulate(self,q,f)
            return
        for i,(name,leg) in enumerate((("right",self.legR),("left",self.legL))):
            s = 2*i-1
            arm = getattr(self,name)
            arm.rotation_euler = (radians(-q[name]),radians(-s*q["spread"]),0)
            arm.keyframe_insert("rotation_euler",frame=f)
            y,lift = q["feet"][i]
            h = .66-q["bend"]-lift
            leg.location.z = .81-q["bend"]
            leg.rotation_euler.x = atan2(y,h)
            leg.scale.z = hypot(y,h)/.66
            for field in ("location","rotation_euler","scale"):
                leg.keyframe_insert(field,frame=f)
            if self.shoes:
                shoe = self.shoes[i]
                shoe.rotation_euler.x = -leg.rotation_euler.x
                shoe.scale.z = 1/leg.scale.z
                shoe.keyframe_insert("rotation_euler",frame=f)
                shoe.keyframe_insert("scale",frame=f)
        face=q["face"]
        angry = face in ("angry","squint")
        shock = face in ("surprise","fear")
        sad = face in ("worried","sad","fear")
        for i,(eye,brow) in enumerate(zip(self.eyes,self.brows)):
            s = 2*i-1
            eye.location.x = s*.157+q["gaze"]*.022
            eye.scale.z = q["blink"]*(.53 if angry or face=="laugh" else 1.23 if shock else 1.)
            brow.location.z = .19 if shock else .125 if angry else .157
            brow.rotation_euler.y = radians(s*(-24 if angry else 23 if sad else 10 if face=="happy" else 0))
            for part,path in ((eye,"location"),(eye,"scale"),(brow,"location"),(brow,"rotation_euler")):
                part.keyframe_insert(path,frame=f)
        m = max(q["mouth"],.64 if shock or face=="laugh" else .19)
        self.mouth.scale = (q["width"]*(.62 if shock else 1.23 if face in ("happy","laugh") else .88),1,m*1.39)
        self.mouth.rotation_euler.y = radians(-9 if face=="proud" else 8 if sad else 0)
        self.mouth.keyframe_insert("scale",frame=f)
        self.mouth.keyframe_insert("rotation_euler",frame=f)


def crowd(root,p,plan,place,seed):
    """Independent motion on parallel lanes. No wrap teleport in the action zone."""
    rng = Random(seed)
    total = p.get("npcs",0)
    indoor=p["set"] in INDOOR
    slots=lanes(p)
    rows=max(1,len({slot[2] for slot in slots}))
    triggers = [s["hit"] for s in plan["shots"] if s["place"]==place and
                s.get("crowd",s["action"] in ("shock","cheer","jump","stomp"))]
    jumps = [s.get("apex",s["hit"]) for s in plan["shots"] if s["place"]==place and s.get("crowd_jump")]
    for i in range(total):
        x,y,row,drift=slots[i]
        side = -1 if row%4==1 else 1
        walking=bool(drift)
        g = obj(root,f"EXTRA · {i+1:03}",(x,y,terrain(p,(x,y))))
        scale = rng.uniform(.65,.79)
        g.scale = (scale,)*3
        g.rotation_euler.z = radians(90*side if walking else -x*3+rng.uniform(-12,12))
        top,skin,hair = rng.choice(SHIRTS),rng.choice(SKINS),rng.choice(HAIR)
        roles=p.get('roles') or locals_for(p['set'])
        role=roles[(i+row+seed)%len(roles)]
        outfits,detail,job=ROLES[role]
        g['role']=role;g['activity']=job
        options=p.get("extras",outfits)
        suit=options[(3*i+row+i//rows)%len(options)] if options else None
        if suit:
            jacket=printed(suit,"torso",top,skin)
            obj(g,"Jacket",(0,0,1.133),panel_mesh("chest",(.76,.44,.807),jacket,0,1))
        else:
            box(g,"Jacket",(0,0,1.133),(.76,.44,.807),top,.045)
        if not suit and i%3:
            box(g,"Stripe",(0,-.226,1.259),(.72 if i%3==1 else .18,.023,.098),"ffe5bd",.009)
        head = obj(g,"Look",(0,0,1.89))
        box(head,"Head",(0,0,-.06),(.603,.603,.57),skin,.06,"skin",shape="cyl")
        if role!='bald principal':box(head,"Hair",(0,.033,.177),(.665,.642,.237),hair,.108,"felt")
        if role.startswith('baby '):g.scale=(.49,)*3
        if detail in ('cap','badge','helmet','chef'):
            cap='fff9e6' if detail=='chef' else 'ffd245' if detail=='helmet' else top
            box(head,"Cap",(0,.01,.226),(.695,.695,.245),cap,.082,'cloth',shape='cyl')
            if detail=='chef':
                for dx in (-.18,0,.18):oval(head,'Toque',(dx,0,.4),(.42,.53,.4),cap,'cloth')
            else:box(head,"Brim",(0,-.31,.151),(.64,.38,.072),cap,.032)
        elif role=='bald principal':pass
        elif detail in ('ears','antenna'):
            for sign in (-1,1):
                oval(head,'Ear' if detail=='ears' else 'Antenna',(sign*.19,0,.46),
                     (.18,.15,.61) if detail=='ears' else (.085,.085,.44),top if detail=='ears' else '98d774')
        elif detail=='bun' or i%3==0:
            oval(head,"Knot",(.014,.139,.357),(.36,.36,.338),hair)
        elif i%3==1:
            box(head,"Brim",(0,-.32,.138),(.644,.37,.072),top,.032)
        else:
            for j in range(4):
                oval(head,"Locks",(-.224+.15*j,-.218,.171),(.195,.21,.24),hair,"felt",(0,18,0))
        limbs=[]
        for sign in (-1,1):
            oval(head,"Eye",(sign*.096,-.288,-.021),(.044,.024,.082),INK)
            arm=obj(g,"Shoulder",(sign*.567,0,1.4))
            if suit:
                obj(arm,"Sleeve",(0,0,-.15),panel_mesh("L" if sign==1 else "R",(.36,.385,.567),printed(suit,"arm",top,skin),0,.78))
            else:
                box(arm,"Sleeve",(0,0,-.151),(.36,.385,.567),top,.035)
            box(arm,"Hand",(0,0,-.521),(.35,.38,.2),skin,.025,"skin")
            leg=obj(g,"Hip",(sign*.189,0,.758))
            box(leg,"Jeans",(0,0,-.329),(.358,.389,.654),"26375a",.035)
            box(leg,"Trainers",(0,-.05,-.693),(.36,.49,.13),"fff9e9",.029)
            limbs.append((sign,arm,leg))
        box(head,"Smile",(0,-.302,-.151),(.122,.018,.019),INK,.007)
        if detail=='glasses':
            for side in (-1,1):
                for z in (-.081,.049):box(head,'Frame',(side*.12,-.31,z),(.224,.02,.019),INK,.008)
                for x in (.016,.219):box(head,'Frame',(side*x,-.31,-.02),(.018,.02,.133),INK,.006)
        elif detail=='satchel':
            box(g,'Backpack',(0,.296,1.14),(.61,.24,.68),top,.058,'cloth')
            for sign in (-1,1):box(g,'Bag strap',(sign*.24,-.225,1.16),(.063,.035,.759),'1b3345',.012,'cloth')
        elif detail=='badge':box(g,'Pin',(.21,-.23,1.33),(.117,.045,.142),'ffd14a',.024,'metal')
        elif detail=='medical':
            for w,h in ((.16,.055),(.055,.16)):box(g,'First aid',(.22,-.233,1.32),(w,.032,h),'fc4352',.015)
        elif detail=='apron':box(g,'Apron',(0,-.229,1.05),(.59,.04,.64),'f8eccc',.03,'cloth')
        elif detail=='tie':box(g,'Tie',(0,-.234,1.24),(.10,.04,.5),'c32846',.012)
        if job in ('check','read','carry','serve') and not walking:
            size={'check':(.21,.06,.31),'read':(.44,.11,.34),'carry':(.34,.29,.26),'serve':(.39,.36,.04)}[job]
            box(limbs[1][1],'Work · '+job,(0,-.095,-.73),size,'253650' if job=='check' else top,.026)
        phase,delay = rng.random()*6.28,rng.randint(3,12)
        stagger=i%4
        duration = plan["frames"]
        # Everyone in a path shares the same displacement, so they cannot overtake.
        for f in sorted(set([1,duration]+list(range(1,duration+1,5 if walking else 10))+
                            [h+stagger+e for h in jumps for e in range(-9,10,3) if 1<=h+stagger+e<=duration]+
                            [h+delay+e for h in triggers for e in (0,6,15,24) if h+delay+e<=duration])):
            t = f/30
            beat=max([0.]+[ease((f-h-delay)/6)*(1-ease((f-h-delay-15)/9)) for h in triggers])
            lift=max([0.]+[max(0,1-((f-h-stagger)/9)**2) for h in jumps])
            beat=max(beat,lift)
            if walking:
                u=t*.83+row*.72
                g.location.x=x+drift*sin(u)
                g.rotation_euler.z=radians(88*max(-1,min(1,4*cos(u))))
                g.keyframe_insert("rotation_euler",frame=f)
            g.location.z=terrain(p,g.location)+.47*g.scale.x*lift
            if walking or jumps:
                g.keyframe_insert("location",frame=f)
            head.rotation_euler.z = .164*sin(t*1.93+phase)-beat*.23+(.17*sin(t*.83+phase) if job=='watch' else 0)
            head.rotation_euler.x = .055*sin(t*2.7+phase)-beat*.2
            head.keyframe_insert("rotation_euler",frame=f)
            for sign,arm,leg in limbs:
                gait=sign*.27*sin(t*6.5+phase)*abs(cos(u)) if walking else 0
                idle=.78 if job in ('wave','cheer') and sign==1 else .09
                arm.rotation_euler.x = -gait-idle*(1.1+sin(t*2.38+phase))-beat*(1.65 if sign==1 else 2.32)
                if job in ('check','read','carry','serve') and sign==1 and not walking:
                    arm.rotation_euler.x=-1.23-.18*sin(phase+t*1.65)-beat*.69
                arm.keyframe_insert("rotation_euler",frame=f)
                if walking:
                    leg.rotation_euler.x = gait
                    leg.keyframe_insert("rotation_euler",frame=f)
                    shoe=next(o for o in leg.children if o.name.startswith('Trainers'))
                    shoe.rotation_euler.x=-gait
                    shoe.location.z=(-.693+.05*sin(gait))/cos(gait)
                    shoe.keyframe_insert("rotation_euler",frame=f)
                    shoe.keyframe_insert("location",frame=f)
