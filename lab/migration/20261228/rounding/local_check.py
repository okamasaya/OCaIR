"""Whole strip vs weakest 12px cell. Synthetic fixed pitch labels only."""
from collections import Counter
from itertools import product
import numpy as np
from rounding.status import LABELS, FONTS, COLORS, render, model, extract, engine
from rounding.stress import EXTRA

MODE = 'align-desktop'


def decide(img, refs):
    item = extract(img, MODE)
    pred = engine.predict(item, refs) if item is not None else '?'
    if pred == '?':
        return '?', '?'
    a, b = item[0], refs[pred][0][0]
    union, common = a | b, a & b
    if 10*common.sum() < 7*union.sum():
        return '?', '?'
    # Relative to the aligned left edge, not true character segmentation.
    def counts(bits):
        return bits.reshape(18, 6, 12).sum(axis=(0,2))
    ok = np.all(2*counts(common) >= counts(union))
    return pred, pred if ok else '?'


def run(words, qualities, baseline=False):
    totals = [Counter(), Counter()]
    for face in FONTS:
        refs = model([(k,render(face,t,(0,0,0),0,100))
                      for k,t in LABELS.items()], MODE)
        texts = list(LABELS.items())+[(None,t) for t in words]
        for (key,text),rgb,y,q in product(texts,COLORS.values(),(-1,0,1),qualities):
            img = render(face,text,rgb,y,q)
            for c,p in zip(totals,decide(img,refs),strict=True):
                if key:
                    c['correct' if p==key else 'hold' if p=='?' else 'wrong'] += 1
                elif p!='?':
                    c[text] += 1
    for name,c in zip(('whole','local'),totals):
        print(name,dict(c),'unknown errors excluding clipped',sum(c[t] for t in words if len(t)<=6))
        assert c['correct']+c['hold']+c['wrong']==720
    if not baseline:
        return
    assert totals[0]['correct']==541 and sum(totals[0][t] for t in EXTRA)==481
    # Same decoded pixels: hidden suffix is unrecoverable.
    for face in FONTS:
        for color in COLORS.values():
            a,b = [render(face,t,color,0,90) for t in ('運転見合わせ','運転見合わせ中')]
            assert np.array_equal(a,b)
    print('identical prefix and clipped suffix: 20/20')


if __name__=='__main__':
    run(EXTRA,(65,75,88,92),True)
    run(('列車遅発','列車遅延中','運転状況等','運行状況','運転見通し','運転見合せ中'),(62,78,87,93))
