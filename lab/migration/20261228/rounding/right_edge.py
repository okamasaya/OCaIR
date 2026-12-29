"""Experiment for light-background 72x18 status cells, with same-field context."""
from collections import Counter
from itertools import product
from io import BytesIO
import numpy as np
from PIL import Image, ImageDraw
from rounding.local_check import MODE, decide
from rounding.status import LABELS, FONTS, COLORS, BG, font, model, render

WIDTH = 72
MARGIN = 24


def inspect(row, refs):
    """Pass only pixels inside the status field. Avoid inferring unseen text."""
    if row.dtype != np.uint8 or row.ndim != 3 or row.shape[0] != 18 or row.shape[2] != 3:
        raise ValueError('expected 18-row uint8 RGB strip')
    if row.shape[1] < WIDTH + MARGIN:
        return '?', 'insufficient_context'
    guess = decide(row[:, :WIDTH], refs)[1]
    if guess == '?':
        return '?', 'uncertain'
    margin = row[:, WIDTH:WIDTH+MARGIN].astype(float)
    # Use the strongest channel difference to retain pale colored marks.
    bg = np.median(margin, axis=(0,1))
    ink = np.max(bg-margin, axis=2) >= 32
    if ink.sum() >= 4:
        return '?', 'possible_suffix'
    return guess, 'accepted'


def wide(face, text, rgb, dy, quality, gap):
    img = Image.new('RGB',(108,18),BG)
    draw = ImageDraw.Draw(img)
    draw.text((0,14+dy), text[:6], font=font(face), fill=rgb, anchor='ls')
    draw.text((WIDTH+gap,14+dy), text[6:], font=font(face), fill=rgb, anchor='ls')
    buf = BytesIO()
    img.save(buf,format='JPEG',quality=quality)
    return np.array(Image.open(BytesIO(buf.getvalue())))


def run():
    rng = np.random.default_rng(20261229)
    groups = {k:Counter() for k in ('known','suffix','gap','dots','outside','neighbor','noise')}
    for face in FONTS:
        refs = model([(k,render(face,t,(0,0,0),0,100)) for k,t in LABELS.items()],MODE)
        for rgb,dy,q in product(COLORS.values(),(-1,0,1),(65,75,88,92)):
            cases = [('known',v,0,k) for k,v in LABELS.items()]
            for name,tail,gap in [('suffix','中',0),('gap','中',12),('dots','…',0),
                                  ('outside','中',24),('neighbor','駅',6),('noise','',0)]:
                cases.append((name,LABELS['H']+tail,gap,'H' if name in ('neighbor','noise') else None))
            for group,text,gap,key in cases:
                row = wide(face,text,rgb,dy,q,gap)
                if group=='noise':
                    margin = row[:,WIDTH:WIDTH+MARGIN]
                    margin[:] = np.clip(margin + rng.normal(0,8,margin.shape),0,255)
                old = decide(row[:,:WIDTH],refs)[1]
                new,reason = inspect(row,refs)
                assert inspect(row[:,:WIDTH],refs)==('?', 'insufficient_context')
                c = groups[group]
                c['n'] += 1
                c['old_accept'] += old!='?'
                c[reason] += 1
                if new!='?':
                    assert new==old
                    c['correct' if new==key else 'false'] += 1
    for k,c in groups.items():
        print(k,dict(c))
    assert groups['known']['n']==720
    assert groups['known']['correct']==groups['known']['old_accept']
    assert groups['suffix']['old_accept']>0 and not groups['suffix']['false']
    assert groups['outside']['false']>0  # A finite window has a blind spot.


if __name__=='__main__':
    run()
