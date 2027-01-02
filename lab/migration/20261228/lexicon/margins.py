"""Single-language margin study for Japanese rail and English AC6 fields."""
import argparse
import json
from pathlib import Path

from PIL import ImageOps

from .background import background
from .game_check import SPECS
from .game_smoke import render
from .rail_text import clean
from .regions import batch


def padded(image, margin):
    rgb = image.convert('RGB')
    if margin < 0:
        raise ValueError('negative margin')
    if not margin:
        return rgb
    return ImageOps.expand(rgb, margin, tuple(map(int, background(rgb))))


def compare(samples, tessdata, *, field):
    language = {'line': 'jpn', 'detail': 'jpn', 'numeric': 'eng', 'equipment': 'eng'}[field]
    samples = list(samples)
    if not samples:
        raise ValueError('empty sample set')

    def normalize(value):
        if language == 'jpn':
            return clean(value, field == 'detail')
        return ''.join(value.split())

    truth = [normalize(t) for _, t in samples]
    if not all(truth):
        raise ValueError('missing reference')
    for margin in (0, 2, 4, 8):
        images = [padded(im, margin) for im, _ in samples]
        answers = []
        for i in range(0, len(images), 32):
            answers.extend(batch(images[i:i+32], tessdata, 7, language=language))
        hits = [normalize(a) == t for a, t in zip(answers, truth, strict=True)]
        if not margin:
            baseline = hits
        yield dict(field=field, language=language, margin=margin, total=len(hits),
                   correct=sum(hits), blank=answers.count(''),
                   gained=sum(a and not b for a,b in zip(hits, baseline)),
                   lost=sum(b and not a for a,b in zip(hits, baseline)))


def synthetic(font_dir, tessdata):
    spec = SPECS['ac6']
    groups = {'numeric': [], 'equipment': []}
    for family in ('Sans', 'Serif'):
        for weight in ('Regular', 'Bold'):
            font = Path(font_dir) / f'Noto{family}CJK-{weight}.ttc'
            image = render(spec, str(font))
            for row in spec['fields']:
                ref = row['reference']
                field = 'numeric' if ref.replace('.', '').isdigit() else 'equipment'
                groups[field].append((image.crop(row['region']), ref))
    for field, samples in groups.items():
        yield from compare(samples, tessdata, field=field)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('font_dir')
    parser.add_argument('tessdata')
    args = parser.parse_args()
    for result in synthetic(args.font_dir, args.tessdata):
        print(json.dumps(result))
