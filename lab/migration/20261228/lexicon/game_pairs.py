"""F-017: two-example comparison with synthetic CJK fonts."""
import argparse
from collections import Counter
import json
from pathlib import Path

from .game_modes import evaluate, summarize
from .game_check import SPECS, check
from .game_smoke import render
from .regions import batch

# Order: Sans regular, Sans bold, Serif regular, Serif bold.
GROUPS = {
    'other_family': (0, 0, 1, 1),
    'other_weight': (0, 1, 0, 1),
    'mixed': (0, 1, 1, 0),
}


def paired(samples):
    if set(samples) != set(range(4)):
        raise ValueError('expected four renders')
    for split, ids in GROUPS.items():
        for threshold in (1, 2):
            for row in evaluate(samples, threshold, dict(enumerate(ids))):
                yield dict(split=split, threshold=threshold, **row)


def failure_type(row):
    a, b = row['psm7'], row['psm13']
    if row['reference'] in (a, b):
        return None
    if not a and not b:
        return 'both_blank'
    if not a or not b:
        return 'one_blank'
    return 'same_wrong' if a == b else 'different_wrong'


def run(font_dir, tessdata, details=False):
    fonts = [Path(font_dir) / f'Noto{family}CJK-{weight}.ttc'
             for family in ('Sans', 'Serif') for weight in ('Regular', 'Bold')]
    results = []
    english = {'numeric': Counter(), 'equipment': Counter()}
    for case, spec in SPECS.items():
        samples = {}
        failures = Counter()
        for i, font in enumerate(fonts):
            image = render(spec, str(font))
            rows = check(spec, image, tessdata, details=True)['rows']
            samples[i] = {r['field']: r for r in rows}
            for row in rows:
                kind = failure_type(row)
                if kind:
                    failures[kind] += 1
                    if details:
                        yield dict(case=case, font=font.name, failure=kind, **row)
            # AC6's 33 value fields are designated alphanumeric before scoring.
            if case == 'ac6':
                crops = [image.crop(r['region']) for r in spec['fields']]
                answers = batch(crops, tessdata, 7, language='eng')
                if len(rows) != 33 or rows[20]['field'] != 'EN出力' or rows[21]['field'] != 'R-ARM UNIT':
                    raise ValueError('check AC6 field order')
                for index, (row, text) in enumerate(zip(rows, answers, strict=True)):
                    old = row['psm7'] == row['reference']
                    new = text == row['reference']
                    group = 'numeric' if index < 21 else 'equipment'
                    english[group].update(dict(
                        n=1, jpn=old, eng=new, improved=new and not old,
                        regressed=old and not new, recovered=new and bool(failure_type(row))))
        results.extend(dict(case=case, **r) for r in paired(samples))
        yield dict(case=case, failures=dict(failures))
    yield dict(ac6_psm7=dict(english))
    yield from summarize(results)
    for row in summarize(r for r in results if r['case'] != 'dq6'):
        yield dict(excluding='dq6', **row)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('font_dir')
    parser.add_argument('tessdata')
    parser.add_argument('--details', action='store_true')
    args = parser.parse_args()
    for result in run(args.font_dir, args.tessdata, args.details):
        print(json.dumps(dict(result, synthetic=True), ensure_ascii=False))
