"""Estimate the review value of OCR disagreements without changing text."""
import argparse
import json
from .margin_recheck import new_layouts, sample_groups
from .margins import padded
from .rail_text import clean
from .regions import batch

MARGINS = (0, 2, 4, 8)


def _read(rows, field, tessdata):
    language = {'line': 'jpn', 'detail': 'jpn', 'integer': 'eng',
                'decimal': 'eng', 'equipment': 'eng'}[field]
    def norm(value):
        return clean(value, field == 'detail') if language == 'jpn' else ''.join(value.split())

    rows = list(rows)
    truth = [norm(ref) for _, ref in rows]
    if not truth or not all(truth):
        raise ValueError('verified labels required')
    columns = []
    for pad in MARGINS:
        column = []
        for start in range(0, len(rows), 32):
            images = [padded(im, pad) for im, _ in rows[start:start + 32]]
            column.extend(map(norm, batch(images, tessdata, 7, language=language)))
        columns.append(column)
    for ref, base, *rest in zip(truth, *columns, strict=True):
        yield base, base != ref, tuple(text != base for text in rest)


def observations(rows, field, tessdata):
    for _, wrong, flags in _read(rows, field, tessdata):
        yield wrong, flags


def statistics(data):
    rows = list(data)
    def count(subset):
        selected = list(subset)
        return dict(n=len(selected), errors=sum(wrong for wrong, flags in selected))

    return dict(total=count(rows),
                by_changes=[count(r for r in rows if sum(r[1]) == k) for k in range(4)],
                single=[count(r for r in rows if r[1][i]) for i in range(3)],
                cumulative=[count(r for r in rows if any(r[1][:i])) for i in range(1, 4)])


def run(font_dir, tessdata):
    layouts = list(new_layouts(6))
    for name, group in [('original', layouts[:3]), ('additional', layouts[3:])]:
        all_rows = []
        for key, samples in sample_groups(font_dir, group).items():
            rows = list(observations(samples, key, tessdata))
            all_rows.extend(rows)
            yield dict(dataset=name, field=key, **statistics(rows))
        yield dict(dataset=name, field='all', **statistics(all_rows))


def mode_check(rows, field, tessdata):
    """Measure incremental flags from PSM 13 after the three padding tests."""
    if field not in ('line', 'detail'):
        raise ValueError('expected railway field')
    rows = list(rows)
    observed = list(_read(rows, field, tessdata))
    result = dict(extra_flags=0, extra_errors=0, still_missed=0)
    images = [padded(im, 0) for im, _ in rows]
    # Compare normalized text, never use the answer to decide what to flag.
    outputs = batch(images, tessdata, 13, language='jpn')
    for (a, wrong, flags), b in zip(observed, outputs, strict=True):
        if any(flags):
            continue
        changed = a != clean(b, field == 'detail')
        result['extra_flags'] += changed
        result['extra_errors'] += changed and wrong
        result['still_missed'] += not changed and wrong
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('font_dir')
    parser.add_argument('tessdata')
    args = parser.parse_args()
    for report in run(args.font_dir, args.tessdata):
        print(json.dumps(report), flush=True)
