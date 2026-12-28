"""Digloq Desktop. No Qt, network or automatic persistence."""
from pathlib import Path
import json
import math
import re
import numpy as np

def ocr(rgb):
    from tesserocr import PyTessBaseAPI, PSM
    data = Path(__file__).resolve().parent/'tessdata'
    if data.parent == Path.cwd():
        data = Path('tessdata')
    height, width, _ = rgb.shape
    with PyTessBaseAPI(path=str(data),
                       lang='jpn+eng', psm=PSM.AUTO) as api:
        api.SetImageBytes(rgb.tobytes(), width, height, 3, width*3)
        value = api.GetUTF8Text().strip()
        if not value:
            api.SetPageSegMode(PSM.SINGLE_BLOCK)
            value = api.GetUTF8Text().strip()
        return value

def glyphs(rgb):
    y = rgb.astype(np.uint16)
    gray = (3*y[:,:,0]+6*y[:,:,1]+y[:,:,2])//10
    mid = (float(gray.min())+float(gray.max()))/2
    if np.ptp(gray) < 50:
        return []
    mask = gray < mid if gray[[0,-1]].mean()>mid else gray > mid
    edges = np.flatnonzero(np.diff(np.pad(mask.any(0),1)))
    if not 2 <= len(edges) <= 124:
        return []
    result = []
    for l,r in edges.reshape(-1,2):
        t,b = np.flatnonzero(mask[:,l:r].any(1))[[0,-1]]
        w,h = r-l,b-t+1
        if h<10 or l==0 or t==0 or r==mask.shape[1] or b+1==mask.shape[0]:
            return []
        rows = t+((np.arange(32)+.5)*h/32).astype(int)
        cols = l+((np.arange(20)+.5)*w/20).astype(int)
        result.append((mask[np.ix_(rows,cols)].flatten(), float(w/h)))
    return result

def rank(item, refs):
    mask, ratio = item
    return sorted((min(float(np.mean(mask!=m))+.35*abs(ratio-r) for m,r in samples), label)
                  for label,samples in refs.items())

def predict(item,refs):
    scores = rank(item, refs)
    if len(scores)<2 or scores[0][0]>.14 or scores[1][0]-scores[0][0]<.035:
        return '?'
    return scores[0][1]

def classify(items, refs):
    return ''.join(predict(item,refs) for item in items)

def validate(item, kind):
    a,r = item
    if type(r) not in (int,float) or not 0<r<100000 or not math.isfinite(r):
        raise ValueError
    if kind=='text':
        if len(a)!=640 or not all(type(x) is bool for x in a):
            raise ValueError
        return np.array(a),r
    if len(a)!=48*48*3 or not all(type(x) is int and 0<=x<=255 for x in a):
        raise ValueError
    return np.array(a,np.uint8).reshape(48,48,3),r

def encode(refs, kind):
    key='mask' if kind=='text' else 'rgb'
    obj={'version':2 if kind=='text' else 'digloq-image-1',
         'entries':[[k,[{key:a.flatten().tolist(),'ratio':r} for a,r in v]]
                    for k,v in refs.items()]}
    return json.dumps(obj, ensure_ascii=False, separators=(',',':'))

def decode(data,kind):
    try:
        if len(data)>15_000_000:
            raise ValueError
        obj=json.loads(data)
        version=obj['version']
        text=kind=='text'
        if (text and (type(version)!=int or version not in (1,2))) or (not text and version!='digloq-image-1'):
            raise ValueError
        refs={}
        if type(obj['entries'])!=list or not 1<=len(obj['entries'])<=62:
            raise ValueError
        for k,values in obj['entries']:
            check_label(k,kind)
            if version==1:
                values=[values]
            if k in refs or type(values)!=list or not 1<=len(values)<=8:
                raise ValueError
            refs[k]=[]
            for value in values:
                item=validate((value['mask' if text else 'rgb'],value['ratio']),kind)
                if duplicate(refs[k],item):
                    raise ValueError
                refs[k].append(item)
        return refs
    except (KeyError,TypeError,ValueError,OverflowError,RecursionError):
        raise ValueError('見本の種類または形式が違います。現在の見本はそのままです。') from None

def check_label(k,kind):
    if not isinstance(k,str) or (kind=='text' and not re.fullmatch('[a-zA-Z0-9]',k)) or not (1<=len(k)<=48 and k.strip() and k.isprintable()):
        raise ValueError('文字は半角英数字、画像の名前は48文字以内で入力してください。')

def duplicate(values,item):
    return any(r==item[1] and np.array_equal(a,item[0]) for a,r in values)

def register(refs,items,labels,kind):
    if not items or len(items)!=len(labels):
        raise ValueError(f'切り出した文字数は {len(items)} です。入力と範囲を確認してください。')
    new={k:list(v) for k,v in refs.items()}
    skipped=added=0
    for item,label in zip(items,labels):
        check_label(label,kind)
        if kind=='text' and predict(item,refs)==label:
            continue
        values=new.setdefault(label,[])
        if duplicate(values,item):
            continue
        if len(values)>=8 or len(new)>62:
            if not values:
                del new[label]
            skipped+=1
            continue
        values.append(item)
        added+=1
    return new,added,skipped

def identify(item,refs):
    """Compare aligned crops. Distances are not calibrated probabilities."""
    a,ratio=item
    ranked=[]
    for name,values in refs.items():
        candidates=[]
        for b,r in values:
            delta=np.abs(a.astype(float)-b)
            score=delta.mean()/255+.15*abs(math.log(r/ratio))
            candidates.append((score,delta.max(2)>45))
        d,changes=min(candidates,key=lambda p:p[0])
        ranked.append((d,name,changes))
    ranked.sort(key=lambda p:p[0])
    if not ranked:
        return '',[],None
    d,k,changes=ranked[0]
    accepted=len(ranked)>1 and d<=.12 and ranked[1][0]-d>=.025
    return k if accepted else '',ranked,changes
