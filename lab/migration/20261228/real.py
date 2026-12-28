from pathlib import Path
from PIL import Image
import io, zipfile
import numpy as np
from reference import engine

def headers(path):
    day = path.stem
    with zipfile.ZipFile(path) as z:
        for i in sorted(z.namelist()):
            name = Path(i).name
            if not name.startswith(day+'_') or not name.endswith('.jpg') or not '0500' <= name[5:9] <= '1000':
                continue
            with Image.open(io.BytesIO(z.read(i))) as im:
                yield name, im.convert('RGB').crop((190,10,255,40))

from collections import Counter, defaultdict
import subprocess, tempfile, sys
from compare import python, reason
from verify import compare_predictions, ROOT


def digits(image, day, truth, align):
    x, y = (7, 8) if day.startswith('12') else (4, 15)
    if align:
        # Locate the top of the 時 character in the header strip.
        rows = np.flatnonzero((np.asarray(image)[:, x+7:x+17, 0] < 150).any(axis=1))
        if rows.size:
            y = int(rows[0])
    for offset in (0, 18, 25)[:len(truth)]:
        left = x + offset
        crop = image.crop((left, y, left+6, y+11))
        rgb = np.asarray(crop.resize((18, 33), Image.Resampling.NEAREST))
        items = engine.glyphs(np.pad(rgb, ((3,3),(3,3),(0,0)), constant_values=255))
        if len(items) != 1:
            yield None
        else:
            mask, ratio = items[0]
            yield [np.packbits(mask).tobytes().hex(), ratio]


def evaluate(folder, align):
    refs = defaultdict(list)
    cases = []
    by_day = defaultdict(dict)
    for line in (ROOT/'labels.txt').read_text().splitlines():
        file, truth = line.split()
        by_day[file[:4]][file] = truth
    for day in ("1217", "1218", "1029", "1028"):
        labels = by_day[day]
        path, = folder.rglob(day+'.zip')
        counts = Counter()
        for (name, im), expected in zip(headers(path), labels, strict=True):
            if name != expected:
                raise ValueError((name,expected))
            truth = labels[name]
            result = ''
            for index, (key, sample) in enumerate(zip(truth, digits(im,day,truth,align), strict=True)):
                if sample is None:
                    counts['segment_fail'] += 1
                    result += '-'
                elif day == '1217':
                    if sample not in refs[key]:
                        refs[key].append(sample)
                else:
                    case = dict(id=f'{name}-{index}', input=sample, refs=list(refs.items()))
                    p = python(case)
                    p['reason'] = reason(p['scores'])
                    case['python'] = p
                    cases.append(case)
                    got = p['decision']
                    result += got
                    counts['correct' if got == key else p['reason'] if got == '?' else 'wrong'] += 1
            if day != '1217':
                counts['exact_time'] += result == truth
                if result != truth:
                    print(name, truth, result)
        print(day, len(labels), sum(map(len,labels.values())), dict(counts))
        if day == '1217':
            print('unique references', {k:len(v) for k,v in sorted(refs.items())})
            if set(refs) != set('123456789'):
                raise ValueError('incomplete reference set')
    return cases


if __name__ == '__main__':
    align = "--align" in sys.argv
    print("align", align)
    cases = evaluate(Path(sys.argv[1]), align)
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp)/'real.exe'
        for level in ('0','3'):
            subprocess.run(['rustc','--edition=2021',ROOT/'src/probe.rs','-C',
                            'opt-level='+level,'-o',exe],check=True)
            print('opt-level='+level)
            compare_predictions(cases,exe)
