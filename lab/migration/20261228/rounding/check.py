from collections import Counter
from pathlib import Path
import base64
import json
import subprocess
import numpy as np
from reference import engine
from rounding import candidate

ROOT = Path(__file__).resolve().parent
SEGMENTS = ['abcdef','bc','abdeg','abcdg','bcfg','acdfg','acdefg','abc','abcdefg','abcdfg']


def render(d, fg, bg, dx=0, dy=0, width=9):
    # Fourfold supersampling and fractional positioning.
    m = np.zeros((128, 80), dtype=bool)
    for k, (x,y,w,h) in zip('abcdefg', [
        (20,16,40,width),(60-width,16,width,48),(60-width,64,width,48),
        (20,112-width,40,width),(20,64,width,48),(20,16,width,48),
        (20,64-width//2,40,width)]):
        if k in SEGMENTS[d]:
            m[y+dy:y+dy+h,x+dx:x+dx+w] = True
    a = m.reshape(32,4,20,4).mean((1,3))[:,:,None]
    return np.rint(a*np.broadcast_to(fg,3)+(1-a)*bg).astype(np.uint8)


def cases():
    rng = np.random.default_rng(20261229)
    for group, count in [('mono',600),('color',600),('noise',300)]:
        for i in range(count):
            fg,bg = (0,255) if group=='mono' else rng.integers(0,256,(2,3))
            image = render(i%10,fg,bg,*rng.integers(0,4,2),rng.integers(7,13))
            if group=='noise':
                image = np.clip(image+rng.integers(-8,9,image.shape),0,255).astype('uint8')
            yield group,str(i%10),image


def stream(images):
    for img in images:
        data = np.pad(img,((0,0),(0,0),(0,1)),constant_values=255)
        yield json.dumps([img.shape[1],img.shape[0],base64.b64encode(data).decode()])+'\n'


def signature(items):
    return [[''.join(m.astype('uint8').astype(str)),r] for m,r in items]


def main():
    refs = {str(i):engine.glyphs(render(i,0,255)) for i in range(10)}
    assert all(len(v)==1 for v in refs.values())
    rows = list(cases())
    oracle = subprocess.check_output(['node',ROOT/'oracle.cjs'],
        input=''.join(stream(im for _,_,im in rows)),text=True).splitlines()
    stats = {g:Counter() for g in ('mono','color','noise')}
    for (group, label, im), ref in zip(rows,oracle,strict=True):
        st = stats[group]
        st['n'] += 1
        prev, new = engine.glyphs(im), candidate.glyphs(im)
        st['mask_or_shape_diff'] += signature(prev)!=json.loads(ref)
        if signature(new)!=json.loads(ref):
            raise AssertionError((group,st['n']))
        def verdict(items):
            return engine.classify(items,refs) if items else '-'
        old, cur = verdict(prev),verdict(new)
        full = verdict(candidate.glyphs(im,full_precision=True))
        st['change'] += old!=cur
        for name,value in [('old',old),('new',cur),('full',full)]:
            state = {label:'correct','?':'hold','-':'empty'}.get(value,'wrong')
            st[name+'_'+state] += 1
        if old!=cur:
            st['gain'] += cur==label
            st['loss'] += old==label
    for group, values in stats.items():
        print(group,dict(values))
    print('JS vs candidate matched',len(rows))


if __name__ == '__main__':
    main()
