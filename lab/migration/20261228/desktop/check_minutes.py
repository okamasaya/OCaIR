"""Offline minute-field experiment. Usage: python -m desktop.check_minutes 1217.zip 1218.zip"""
from collections import Counter
from pathlib import Path
import sys
from zipfile import ZipFile

import numpy as np
from PySide6.QtGui import QImage
from desktop.main import pixels
from desktop.segmentation import segment
from reference.engine import duplicate, predict

# Manually read screen values, not derived from filenames. 1217 05:05 is held out.
LABELS = {
    '1217': '56 2 8 11 17 23 26 32 38 41 48 54 56 2 9 11 17 23 26 32 38 41 48 54',
    '1218': '59 1 7 13 17 23 29 32 37 43 47 53 59 2 7 14 17 23 29 32 38 44 47 53',
}
END = '分'


def frames(path,day):
    with ZipFile(path) as z:
        for i,label in enumerate(LABELS[day].split()):
            stamp=f'{5+i//12:02}{5*(i%12):02}'
            info=z.getinfo(f'{day}/{day}_{stamp}.jpg')
            if info.file_size > 8_000_000:
                raise ValueError('Unexpected image size')
            im=QImage.fromData(z.read(info))
            if im.width()!=580 or im.height()<32:
                raise ValueError('Unexpected layout')
            yield stamp,label,pixels(im.copy(214,15,14,17))


def cells(rgb):
    result=[]
    for part in np.hsplit(rgb,2):
        enlarged=part.repeat(2,0).repeat(2,1)
        items,_=segment(np.pad(enlarged,((0,0),(2,2),(0,0)),constant_values=255))
        if len(items)!=1:
            return []
        result.extend(items)
    return result


def train(refs,examples):
    for stamp,truth,rgb in examples:
        items=cells(rgb)
        if not items:
            raise ValueError(stamp)
        for key,item in zip(truth if len(truth)==2 else truth+END,items,strict=True):
            if any(k!=key and duplicate(group,item) for k,group in refs.items()):
                raise ValueError(f'{stamp}: conflicting template labels')
            group=refs.setdefault(key,[])
            if not duplicate(group,item):
                group.append(item)
            if len(group)>8:
                raise ValueError('Too many templates')


def minute(items,refs):
    if len(items)!=2:
        return '?'
    first,last=(predict(item,refs) for item in items)
    if not first.isdigit():
        return '?'
    if last==END:
        return first
    if last.isdigit() and int(first+last)<60:
        return first+last
    return '?'


def run(day1,day2):
    a=list(frames(day1,'1217'))
    b=list(frames(day2,'1218'))
    refs={}
    train(refs,a[:1]+a[2:12])
    extended={k:list(v) for k,v in refs.items()}
    train(extended,b[:12])
    digits={k:v for k,v in refs.items() if k!=END}
    for group,tests in [('1217-0505',a[1:2]),('1217-06',a[12:]),('1218-06',b[12:])]:
        exact=0
        stats=[Counter() for _ in range(5)]
        for stamp,truth,rgb in tests:
            fixed=segment(rgb.repeat(2,0).repeat(2,1))[0]
            split=cells(rgb)
            if split and all(any(duplicate(group,item) for group in extended.values()) for item in split):
                exact+=1
            trials=[(fixed,digits),(split,digits),(split,refs),(split,extended)]
            results=[minute(items,d) for items,d in trials]
            # Preserve the initial reading. Only retry when it was withheld.
            results.append(results[0] if results[0]!='?' else results[3])
            print(group,stamp,truth,*results)
            for total,value in zip(stats,results,strict=True):
                total['hold' if value=='?' else 'right' if value==truth else 'wrong']+=1
        print(group,'exact cells',exact,'correct/wrong/held',*[f"{v['right']}/{v['wrong']}/{v['hold']}" for v in stats])


if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
