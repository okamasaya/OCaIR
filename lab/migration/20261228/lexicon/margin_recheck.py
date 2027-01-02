"""Recheck 2px padding on unseen synthetic English model numbers and values."""
import argparse
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import random
import string

from .game_check import SPECS
from .game_smoke import render
from .margins import padded
from .regions import batch


def new_layouts(count=3):
    rng = random.Random(42)
    source = SPECS['ac6']
    used = {''.join(f['reference'].split()) for f in source['fields']}
    for _ in range(count):
        layout = deepcopy(source)
        for row in layout['fields']:
            old = row['reference']
            for attempt in range(100):
                text = ''.join(rng.choice(string.digits) if c.isdigit() else c for c in old)
                if text == old and not any(c.isdigit() for c in old):
                    text = rng.choice(string.ascii_uppercase) + old[1:]
                key = ''.join(text.split())
                if key not in used:
                    row['reference'] = text
                    used.add(key)
                    break
            else:
                raise ValueError('cannot generate distinct reference')
        yield layout


def errors(ref, text):
    if not text:
        return {'blank'}
    def digits(value):
        return ''.join(c for c in value if c.isdigit())
    def marks(value):
        return [(i, c) for i, c in enumerate(value) if not c.isalnum()]
    flags = set()
    if len(digits(ref)) != len(digits(text)):
        flags.add('digit_count')
    elif digits(ref) != digits(text):
        flags.add('digit_value')
    if marks(ref) != marks(text):
        flags.add('symbols')
    if '.' in ref and ref.find('.') != text.find('.'):
        flags.add('decimal_position')
    return flags


def compare(rows, tessdata):
    rows = list(rows)
    totals = Counter()
    for pad in (0, 2):
        images = [padded(image, pad) for image, ref in rows]
        outputs = []
        for i in range(0, len(images), 32):
            outputs.extend(batch(images[i:i+32], tessdata, 7, language='eng'))
        if pad == 0:
            before = outputs
    for (_, ref), a, b in zip(rows, before, outputs, strict=True):
        totals.update(dict(n=1, original=a == ref, padded=b == ref,
                           disagree=a != b, original_errors_flagged=a != b and a != ref,
                           same_wrong=a == b and a != ref,
                           gained=a != ref and b == ref, lost=a == ref and b != ref))
        for prefix, value in [('before', a), ('after', b)]:
            totals.update(prefix + '_' + flag for flag in errors(ref, value))
    return totals


def sample_groups(font_dir, layouts):
    groups = {'integer': [], 'decimal': [], 'equipment': []}
    for layout in layouts:
        for family in ('Sans', 'Serif'):
            for weight in ('Regular', 'Bold'):
                font = Path(font_dir) / f'Noto{family}CJK-{weight}.ttc'
                im = render(layout, str(font))
                for field in layout['fields']:
                    ref = ''.join(field['reference'].split())
                    key = 'equipment'
                    if ref.replace('.', '').isdigit():
                        key = 'decimal' if '.' in ref else 'integer'
                    groups[key].append((im.crop(field['region']), ref))
    return groups


def run(font_dir, tessdata):
    groups = sample_groups(font_dir, new_layouts())
    for key, rows in groups.items():
        yield dict(synthetic=True, field=key, **compare(rows, tessdata))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('font_dir')
    parser.add_argument('tessdata')
    args = parser.parse_args()
    for result in run(args.font_dir, args.tessdata):
        print(json.dumps(result), flush=True)
