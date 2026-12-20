"""Asset choices shared by the planner, offline inventory and Blender shaders."""
from functools import lru_cache
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parent
def read(path):return json.loads((ROOT/path).read_text(encoding='utf8'))

EXPRESSIONS=read('faces/pack.json')['faces']
EXPRESSIONS.update(
    confused=['eyes-eyebrowconfused.png','mouth-confusedmouth.png',None],
    mad=['eyes-AngrySquintBetter.png','mouth-angryteeth.png','decal-Angry.png'],
    fangs=['eyes-evil_iv.png','mouth-agressivefiv.png',None],
    scared=['eyes-eyebrowscared.png','mouth-yellingsad.png',None],
    glasses=['eyes-Normal2.png','mouth-smirk.png',None])
ALIASES={'surprise':'shock','fear':'scared','proud':'smirk'}
HAIR=read('hair/index.json')
HAIR_ALIASES={'11268431947':'12401269941'}
SAFE_HAIR=tuple(key for key,x in HAIR.items() if key not in HAIR_ALIASES and
                not x.get('tags',{}).get('coversFace') and x.get('tags',{}).get('face',0)<=.1)
# Local head-space corrections measured with both eye decals at three viewing angles.
HAIR_OFFSET={'12401269941':[0,.025,.084],'11268431947':[0,.025,.084],
             '6580281577':[0,.010,.031],'16878193624':[0,.020,.053],
             '12342594369':[0,.024,.084],'17266891295':[0,.024,.084],
             '16081537394':[0,.024,.084],'14855174896':[0,.024,.084],'8169113830':[0,.04,.102]}
LONG=('4599157519','8273742858','12340233084','2283903158','15896152563')
SHORT=('12401269941','4829021752','6580281577','12254154663','12342594369',
       '10644617308','17266891295','16081537394','115860934341949','3780589016')

def hair_pool(role):
    if role in ('grandpa','grandma','old man','old lady'):return ('15828334167',)
    if role in ('mom','sister','little sister','teen girl','aunt','baby sister','cozy girl','goth girl'):return LONG
    if role in ('dad','brother','little brother','uncle','baby brother','cozy boy','flannel dad'):return SHORT
    return SAFE_HAIR

# Complement the eight incomplete historical entries with the studio's own atlases.
# Keep all supplied source images and descriptor files byte-identical.
COMPLEMENTS={'gc5z4d2xtr':'cobalt','66m6nfkkk5':'tide','fb9h38ngfr':'pine','j3r7hxc7x7':'sea',
             '5f3276g7xc':'orchid','ppd4d43bs7':'ember','gx5644md55':'mint','jg84cdb259':'cherry'}

@lru_cache(None)
def garments(ref,shirt=None,pants=None):
    def layers(k):
        directory=Path('outfits')/k
        return {part:directory/path for part,path in read(directory/'outfit.json')['files'].items()}
    source=layers(ref)
    if ref in COMPLEMENTS:source={**layers(COMPLEMENTS[ref]),**source}
    for part,key in [('shirt',shirt),('pants',pants)]:
        if key:
            alt=layers(key)
            if part not in alt:raise ValueError(f'{key}: no {part} image in this wardrobe')
            source[part]=alt[part]
    if not {'shirt','pants'}<=source.keys():raise ValueError(f'{ref}: incomplete wardrobe')
    return source
