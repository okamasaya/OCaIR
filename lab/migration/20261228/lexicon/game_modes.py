"""Offline, field-specific PSM evaluation. Never modifies the OCR output."""
import argparse
from collections import Counter
import json
from pathlib import Path

from .game_check import SPECS, check
from .game_smoke import render


def select(examples, threshold=2):
    """Prefer PSM 7 unless enough independent examples favour PSM 13."""
    wins = Counter()
    for row in examples:
        for mode in ('psm7', 'psm13'):
            wins[mode] += row[mode] == row['reference']
    return 'psm13' if wins['psm13'] - wins['psm7'] >= threshold else 'psm7'


def evaluate(samples, threshold=2, families=None):
    """Hold out one entire render per fold. Each group maps fields to verified rows."""
    if len(samples) < 2 or threshold < 1:
        raise ValueError('need separate groups and positive threshold')
    if families is None:
        families = {key: key for key in samples}
    if set(families) != set(samples) or len(set(families.values())) < 2:
        raise ValueError('need at least two disjoint families')
    fields = set(next(iter(samples.values())))
    if any(set(group) != fields for group in samples.values()):
        raise ValueError('field sets differ')
    for held, test in samples.items():
        training = [v for key, v in samples.items() if families[key] != families[held]]
        modes = {field: select([group[field] for group in training], threshold)
                 for field in test}
        totals = Counter(psm7=0, psm13=0, selected=0, switched=0, either=0)
        improved, regressed, unresolved = [], [], []
        for field, row in test.items():
            mode = modes[field]
            a = row['psm7'] == row['reference']
            b = row['psm13'] == row['reference']
            hit = row[mode] == row['reference']
            totals.update(dict(psm7=a, psm13=b, selected=hit,
                               switched=mode == 'psm13', either=a or b))
            if hit and not a:
                improved.append(field)
            if a and not hit:
                regressed.append(field)
            if not (a or b):
                unresolved.append(field)
        yield dict(held=held, n=len(test), **totals, improved=improved,
                   regressed=regressed, unresolved=unresolved)


def probe(fonts, tessdata, families=None):
    fonts = [Path(f).resolve(strict=True) for f in fonts]
    if len(fonts) < 2 or len(set(fonts)) != len(fonts):
        raise ValueError('use distinct font files')
    if families is not None and len(families) != len(fonts):
        raise ValueError('one family per font required')
    for case, spec in SPECS.items():
        samples = {}
        for i, font in enumerate(fonts):
            image = render(spec, str(font))
            rows = check(spec, image, tessdata, details=True)['rows']
            samples[i] = {r['field']: r for r in rows}
        splits = {'font': None}
        if families is not None:
            splits['family'] = dict(enumerate(families))
        for split, groups in splits.items():
            for threshold in (1, 2):
                for result in evaluate(samples, threshold, groups):
                    yield dict(synthetic=True, case=case, threshold=threshold, split=split,
                               font=fonts[result['held']].name, **result)


def summarize(reports):
    totals = {}
    for report in reports:
        key = report['split'], report['threshold']
        counts = totals.setdefault(key, Counter())
        for metric in ('n', 'psm7', 'psm13', 'selected', 'switched', 'either'):
            counts[metric] += report[metric]
        for metric in ('improved', 'regressed', 'unresolved'):
            counts[metric] += len(report[metric])
    for (split, threshold), values in totals.items():
        yield dict(synthetic=True, split=split, threshold=threshold, **values)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('tessdata')
    parser.add_argument('fonts', nargs='+')
    parser.add_argument('--families', nargs='+')
    parser.add_argument('--summary', action='store_true')
    args = parser.parse_args()
    reports = probe(args.fonts, args.tessdata, args.families)
    if args.summary:
        reports = summarize(reports)
    for report in reports:
        print(json.dumps(report, ensure_ascii=False))
