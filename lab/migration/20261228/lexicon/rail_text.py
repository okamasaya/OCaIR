"""Compare visible railway labels and truncated snippets in memory."""
import re
from unicodedata import normalize
from .rail_languages import CONFIGS
from .regions import batch


def clean(text, detail):
    text = normalize('NFKC', ''.join(text.split())).replace('〜', '~')
    return re.sub(r'\.{2,}$', '', text) if detail else text


def compare(samples, tessdata):
    # (route crop, detail crop, verified route, verified visible detail)
    samples = list(samples)
    if not samples:
        raise ValueError('no samples')
    for i, field in enumerate(('line', 'detail')):
        truth = [clean(row[i+2], i) for row in samples]
        if not all(truth):
            raise ValueError('missing reference')
        images = [row[i] for row in samples]
        for lang in CONFIGS:
            values = batch(images, tessdata, 7, language=lang)
            hits = [clean(v, i) == t for v, t in zip(values, truth, strict=True)]
            if lang == 'jpn':
                baseline = hits
            yield dict(field=field, language=lang, total=len(hits), correct=sum(hits),
                       gained=sum(h and not b for h,b in zip(hits, baseline)),
                       lost=sum(b and not h for h,b in zip(hits, baseline)))
