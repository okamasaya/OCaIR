"""Compare OCR modes on an explicitly selected game screenshot in memory."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

from PIL import Image

from .regions import batch

SPECS = json.loads(Path(__file__).with_name('game_fields.json').read_text('utf-8'))


def symbols(text):
    return [(i, c) for i, c in enumerate(text) if not c.isalnum()]


def check(spec, image, tessdata, *, details=False):
    if list(image.size) != spec['size']:
        raise ValueError(f"expected {spec['size']}, got {image.size}")
    names = set()
    fields, crops, skipped = [], [], []
    training = []
    owners = defaultdict(list)
    for record in spec['fields']:
        name, ref = record['field'], record['reference']
        x, y, r, b = record['region']
        if name in names or not (0 <= x < r <= image.width and 0 <= y < b <= image.height):
            raise ValueError(f'bad field or bounds: {name}')
        names.add(name)
        if record.get('training'):
            training.append(name)
            continue
        if ref is None:
            skipped.append(name)
            continue
        ref = ''.join(ref.split())
        owners[ref].append(name)
        fields.append((name, ref))
        crops.append(image.crop((x, y, r, b)).convert('RGB'))

    def state(text, ref):
        return 'blank' if not text else 'match' if text == ref else 'wrong'

    before, after = [batch(crops, tessdata, mode) for mode in (13, 7)]
    totals = [Counter(match=0, wrong=0, blank=0) for _ in range(2)]
    report = dict(evaluated=len(fields), skipped=skipped, psm13=totals[0], psm7=totals[1],
                  training=training, symbol_changes=[], improved=[], regressed=[], possible_mixups=[],
                  repeated=[v for v in owners.values() if len(v) > 1])
    if details:
        report['rows'] = []
    for (name, ref), a, b in zip(fields, before, after, strict=True):
        for counts, mode, value in zip(totals, (13, 7), (a, b)):
            counts[state(value, ref)] += 1
            if value and symbols(value) != symbols(ref):
                report['symbol_changes'].append(dict(field=name, psm=mode))
            if value != ref and value in owners:
                report['possible_mixups'].append(dict(field=name, psm=mode, matches=owners[value]))
        if a != ref and b == ref:
            report['improved'].append(name)
        if a == ref and b != ref:
            report['regressed'].append(name)
        if details:
            report['rows'].append(dict(field=name, reference=ref, psm13=a, psm7=b))
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('case', choices=SPECS)
    parser.add_argument('image')
    parser.add_argument('tessdata')
    parser.add_argument('--details', action='store_true')
    args = parser.parse_args()
    with Image.open(args.image) as image:
        result = check(SPECS[args.case], image, args.tessdata, details=args.details)
    print(json.dumps(dict(case=args.case, **result), ensure_ascii=False, indent=2))
