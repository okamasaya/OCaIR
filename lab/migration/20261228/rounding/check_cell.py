from collections import Counter
from io import BytesIO
from itertools import product
import numpy as np
from PIL import Image, ImageDraw
from rounding.cell import inspect_cell, divider
from rounding.right_edge import inspect, wide, WIDTH
from rounding.local_check import MODE
from rounding.status import LABELS, FONTS, COLORS, BG, font, model, render


def table(face, rgb, dy, quality, end, tail='', rule=True):
    img = Image.new('RGB',(132,18),BG)
    draw = ImageDraw.Draw(img)
    for x,text in [(0,LABELS['H']),(WIDTH,tail),(end+4,'駅')]:
        draw.text((x,14+dy),text,font=font(face),fill=rgb,anchor='ls')
    if rule:
        draw.line((end,0,end,17),fill=(201,201,201))
    buf = BytesIO()
    img.save(buf,format='JPEG',quality=quality)
    return np.array(Image.open(BytesIO(buf.getvalue())))


def run(qualities=(65,75,88,92)):
    groups = {}
    rng = np.random.default_rng(20261229)
    for face in FONTS:
        refs = model([(k,render(face,t,(0,0,0),0,100)) for k,t in LABELS.items()],MODE)
        for rgb,dy,q in product(COLORS.values(),(-1,0,1),qualities):
            def sample(name, row, end, key=None):
                c = groups.setdefault(name, Counter())
                c['n'] += 1
                c['old'] += inspect(row,refs)[0]!='?'
                found = divider(row)
                c['found'] += found==end
                c['wrong_boundary'] += found is not None and found!=end
                for label,limit in [('manual',end),('auto',None)]:
                    pred,reason = inspect_cell(row,refs,limit)
                    c[label] += pred!='?'
                    if key and pred!='?':
                        assert pred==key
                    if reason=='check_boundary':
                        c[label+'_missing'] += 1
            for k,t in LABELS.items():
                sample('known',wide(face,t,rgb,dy,q,0),96,k)
            for tail in ('中','…','...'):
                sample('suffix '+tail,wide(face,LABELS['H']+tail,rgb,dy,q,0),96)
            row = wide(face,LABELS['H'],rgb,dy,q,0)
            row[:,72:96] = np.clip(row[:,72:96]+rng.normal(0,8,(18,24,3)),0,255)
            sample('noise',row,96,'H')
            sample('no line',table(face,rgb,dy,q,80,rule=False),80,'H')
            for end in (80,97,108):
                sample(f'neighbor {end}',table(face,rgb,dy,q,end),end,'H')
            for tail in ('中','…'):
                sample('table '+tail,table(face,rgb,dy,q,97,tail),97)
    for name,c in groups.items():
        print(name,dict(c))
    if qualities==(65,75,88,92):
        assert groups["suffix …"]['old']==39
    assert groups['known']['manual']==groups['known']['old']
    assert not groups['table 中']['auto']
    assert not groups['no line']['auto']
    assert inspect_cell(row[:,:72],refs,72)[1]=='check_boundary'


if __name__=='__main__':
    run()
    print("additional JPEG quality test")
    run((58,69,82,97))
