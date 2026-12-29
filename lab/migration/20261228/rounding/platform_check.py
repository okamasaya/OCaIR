"""Cross-platform replay of synthetic RGB rows and optional local rendering."""
import argparse
import hashlib
import json
import os
import platform
import sys
from itertools import product
from pathlib import Path

import numpy as np
import PIL
from PIL import features
from rounding.cell import divider, inspect_cell
from rounding.check_cell import table
from rounding.status import COLORS, FONTS, LABELS, font_path, model, render
from rounding.local_check import MODE

ROOT = Path(__file__).resolve().parent
FORMAT = 'digloq-cell-1'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def environment(rendering):
    info = dict(system=platform.system(), release=platform.release(),
                arch=platform.machine(), python=platform.python_version(),
                numpy=np.__version__, pillow=PIL.__version__,
                libraries={k:features.version(k) for k in ('freetype2','libjpeg_turbo','raqm')})
    if rendering:
        info['font_sha256'] = {f:digest(font_path(f).read_bytes()) for f in FONTS}
    return info


def generate():
    refs, rows = [], []
    for face in FONTS:
        refs.append([render(face,t,(0,0,0),0,100) for t in LABELS.values()])
        for _,rgb,dy,q,end,tail,line in cases(face):
            rows.append(table(face,rgb,dy,q,end,tail,line))
    return np.array(refs),np.array(rows)


def cases(face):
    specs = [('near',80,'',True),('normal',97,'',True),('gap',108,'',True),
             ('suffix',97,'中',True),('dots',97,'…',True),('no-line',80,'',False)]
    for (color,rgb),dy,q,(group,end,tail,line) in product(
            COLORS.items(),(-1,0,1),(65,92),specs):
        yield f'{face}/{color}/{dy}/{q}/{group}',rgb,dy,q,end,tail,line


def evaluate(refs,rows):
    results = {}
    images = iter(rows)
    if refs.shape!=(4,3,18,72,3) or rows.shape!=(720,18,132,3):
        raise ValueError('Unexpected fixture dimensions')
    for face,examples in zip(FONTS,refs,strict=True):
        samples = model(zip(LABELS,examples),MODE)
        for cid,_,_,_,end,_,_ in cases(face):
            row = next(images)
            results[cid] = [divider(row),*inspect_cell(row,samples,end),
                            *inspect_cell(row,samples)]
    return results


def compare(expected, actual):
    if expected.keys()!=actual.keys():
        raise ValueError('Different test IDs')
    fields = ['boundary','manual_label','manual_reason','auto_label','auto_reason']
    diff = {k:{'baseline':v,'observed':actual[k]} for k,v in expected.items()
            if v!=actual[k]}
    return dict(total=len(expected), different=len(diff),
                by_field={f:sum(expected[k][i]!=actual[k][i] for k in diff)
                          for i,f in enumerate(fields)}, differences=diff)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--build',type=Path,help='Create a NEW reference directory')
    parser.add_argument('--baseline',type=Path,default=ROOT/'linux')
    parser.add_argument('--fonts',type=Path)
    parser.add_argument('--render',action='store_true')
    parser.add_argument('--output',type=Path)
    args = parser.parse_args()
    if args.fonts:
        from rounding.status import font
        font.cache_clear()
        os.environ['DIGLOQ_FONT_DIR'] = str(args.fonts)
    if args.build:
        refs,rows = generate()
        data = dict(version=FORMAT,environment=environment(True),results=evaluate(refs,rows))
        args.build.mkdir(parents=True,exist_ok=False)
        archive = args.build/'pixels.npz'
        np.savez_compressed(archive,refs=refs,rows=rows)
        data['pixels_sha256'] = digest(archive.read_bytes())
        (args.build/'reference.json').write_text(json.dumps(data,indent=1),encoding='utf-8')
        return 0
    base = json.loads((args.baseline/'reference.json').read_text(encoding='utf-8'))
    archive = args.baseline/'pixels.npz'
    if base['version']!=FORMAT or digest(archive.read_bytes())!=base['pixels_sha256']:
        raise ValueError('Baseline version or archive checksum mismatch')
    with np.load(archive,allow_pickle=False) as bundle:
        refs,rows = bundle['refs'],bundle['rows']
    fixed = evaluate(refs,rows)
    report = dict(version=FORMAT, pixels_sha256=base['pixels_sha256'],
                  reference=base['environment'], environment=environment(False),
                  fixed=compare(base['results'],fixed))
    status = 1 if report['fixed']['different'] else 0
    if args.render or args.fonts:
        missing = [font_path(f).name for f in FONTS if not font_path(f).is_file()]
        if missing:
            report['render'] = {'missing_fonts':missing}
            status = 2
        else:
            report['environment'] = environment(True)
            newrefs,newrows = generate()
            local = evaluate(newrefs,newrows)
            report['render'] = compare(fixed,local)
            report['render']['changed_rows'] = int(np.any(rows!=newrows,axis=(1,2,3)).sum())
            report['render']['changed_refs'] = int(np.any(refs!=newrefs,axis=(2,3,4)).sum())
            if report['render']['different']:
                status = 1
    text = json.dumps(report,indent=2)
    if args.output:
        with args.output.open('x',encoding='utf-8') as f:
            f.write(text+'\n')
    print(text)
    return status


if __name__=='__main__':
    sys.exit(main())
