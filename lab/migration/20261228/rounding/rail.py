"""Optional local experiment. Original screenshots and truth stay outside this package."""
from collections import Counter
from pathlib import Path
import sys
from unittest.mock import patch
import numpy as np
import real
from reference import engine
from rounding import candidate


def main(folder, truth_file):
    methods = {'desktop': engine.glyphs, 'studio': candidate.glyphs,
               'full': lambda rgb: candidate.glyphs(rgb, full_precision=True)}
    labels = dict(line.split() for line in truth_file.read_text().splitlines())
    rows = []
    for day in ('1217','1218','1029','1028'):
        archive, = folder.rglob(day+'.zip')
        for name, image in real.headers(archive):
            truth = labels[name]
            samples = {}
            for key, fn in methods.items():
                with patch.object(engine,'glyphs',fn):
                    samples[key] = list(real.digits(image,day,truth,True))
            rows.append((day, truth, samples))
    assert len(rows)==242

    def decode(item):
        m,r = item
        return np.unpackbits(np.frombuffer(bytes.fromhex(m),np.uint8)).astype(bool),r

    for train in methods:
        refs = {}
        for day,truth,samples in rows:
            if day=='1217':
                for k,s in zip(truth,samples[train],strict=True):
                    if s and s not in refs.setdefault(k,[]):
                        refs[k].append(s)
        refs = {k:list(map(decode,v)) for k,v in refs.items()}
        for test in methods:
            counts = Counter()
            for day,truth,samples in rows:
                if day=='1217':
                    continue
                result = ''.join(engine.predict(decode(s),refs) if s else '-' for s in samples[test])
                counts['exact_time'] += result == truth
                for k,c in zip(truth,result,strict=True):
                    counts[{k:'correct','?':'hold','-':'empty'}.get(c,'wrong')] += 1
            print(train,'->',test,dict(counts))


if __name__=='__main__':
    main(Path(sys.argv[1]),Path(sys.argv[2]))
