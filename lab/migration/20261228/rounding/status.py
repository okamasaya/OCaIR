"""Offline experiment: fixed 72x18 status strips, not free-form OCR."""
import io
import json
import zipfile
import sys
from collections import Counter
from pathlib import Path
import os
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from reference import engine

LABELS = {'D':'列車遅延','S':'運転状況','H':'運転見合わせ'}
PROFILES = ('desktop','studio','full','green','spread')
PROFILES += tuple("align-"+p for p in PROFILES)
FONTS = ('Sans-Regular','Sans-Bold','Serif-Regular','Serif-Bold')
COLORS = {'black':(0,0,0),'red':(248,64,64),'purple':(149,0,175),
          'pale':(255,170,180),'edge':(255,158,163)}
BG = (255,234,242)


def extract(a, mode):
    align = mode.startswith("align-")
    mode = mode.removeprefix("align-")
    rgb = a.astype(float)
    r,g,b = rgb.transpose(2,0,1)
    raw = (3*r+6*g+b)/10
    if mode == 'desktop':
        raw = np.floor(raw)
    if mode == 'green':
        raw = g
    if mode == 'spread':
        raw = rgb[:,:,np.argmax(np.ptp(rgb,axis=(0,1)))]
    if np.ptp(raw)<50:
        return None
    pix = np.floor(raw) if mode=='studio' else raw
    mask = pix < (raw.max()+raw.min())/2
    if align and mask.any():
        y,x = np.nonzero(mask)
        mask = np.roll(mask,(-y.min(),-x.min()),axis=(0,1))
    return (mask.flatten(),4.) if mask.any() else None


def font_path(face):
    folder = Path(os.environ.get("DIGLOQ_FONT_DIR", "/usr/share/fonts/opentype/noto"))
    return folder / ("Noto" + face.replace("-", "CJK-") + ".ttc")


@lru_cache(None)
def font(face):
    return ImageFont.truetype(str(font_path(face)),12)


def render(face, text, color, offset, quality):
    im = Image.new('RGB',(72,18),BG)
    ImageDraw.Draw(im).text((0,14+offset),text,font=font(face),fill=color,anchor='ls')
    buf = io.BytesIO()
    im.save(buf,format='JPEG',quality=quality)
    return np.array(Image.open(io.BytesIO(buf.getvalue())))


def model(examples,mode):
    refs = {}
    for key,img in examples:
        item = extract(img,mode)
        if item is not None:
            refs.setdefault(key,[]).append(item)
    assert set(refs)==set(LABELS)
    return refs


def score(samples,refs,mode,guard=False):
    c = Counter()
    for key,image in samples:
        item = extract(image,mode)
        pred = engine.predict(item,refs) if item is not None else '?'
        if guard and pred!='?':
            a = item[0]
            b = refs[pred][0][0]
            if (a & b).sum() < 0.65*(a | b).sum():
                pred = '?'
        c['hold' if pred=='?' else 'correct' if pred==key else 'wrong']+=1
    return (c['correct'],c['hold'],c['wrong'])


def synthetic(guard):
    false = Counter()
    totals = {p:np.zeros(3,int) for p in (*PROFILES,'selected')}
    bycolor = {k:Counter() for k in COLORS}
    for face in FONTS:
        examples = [(k,render(face,t,(0,0,0),0,100)) for k,t in LABELS.items()]
        models = {p:model(examples,p) for p in PROFILES}
        for color,rgb in COLORS.items():
            def batch(qualities):
                return [(k,render(face,t,rgb,dy,q)) for k,t in LABELS.items()
                        for dy in (-1,0,1) for q in qualities]
            tune = batch([80,95])
            test = batch([60,70,85,90])
            def evaluate(data):
                return {p:score(data,models[p],p,guard) for p in PROFILES}
            dev = evaluate(tune)
            best = min(PROFILES,key=lambda p:(dev[p][2],-dev[p][0]))
            unknown = [(None,render(face,t,rgb,dy,q))
                       for t in ("平常運転","運転再開","運転変更","運転休止","")
                       for dy in (-1,0,1) for q in (60,90)]
            neg = evaluate(unknown)
            for p,v in neg.items():
                false[p] += v[2]
            false['selected'] += neg[best][2]
            results = evaluate(test)
            results['selected'] = results[best]
            for p,v in results.items():
                totals[p] += v
                bycolor[color][p]+=v[0]
            print(face,color,best,results['desktop'],results[best])
    print('correct, hold, wrong')
    for p,v in totals.items():
        print(p,*v)
    print('false positives / 600',dict(false))
    for color,v in bycolor.items():
        print(color,dict(v))


def rail(folder,guard,labels):
    train, test = [], []
    for day,frames in json.loads(labels.read_text()).items():
        path, = folder.rglob(day+'.zip')
        x,y = (238,123) if day=='1217' else (235,130)
        with zipfile.ZipFile(path) as z:
            for time,keys in zip(('0730','0800','0830'),frames,strict=True):
                img = Image.open(io.BytesIO(z.read(f'{day}/{day}_{time}.jpg'))).convert('RGB')
                for j,k in enumerate(keys):
                    top = y+28*j
                    item = k,np.array(img.crop((x,top,x+72,top+18)))
                    if day=='1029':
                        if k not in dict(train):
                            train.append(item)
                    else:
                        test.append(item)
    print('real test counts',Counter(k for k,_ in test))
    for p in PROFILES:
        print(p,score(test,model(train,p),p,guard))


if __name__=='__main__':
    for guard in (False,True):
        print('ink guard',guard)
        synthetic(guard)
        if len(sys.argv)>1:
            rail(Path(sys.argv[1]),guard,Path(sys.argv[2]))
