"""F-018/019. Synthetic game fields, fixed PSM 7, ordered languages."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from itertools import permutations
import json
from pathlib import Path

from .game_check import SPECS
from .game_smoke import render
from .regions import batch


def orders(languages):
    for length in range(1, len(languages) + 1):
        for group in permutations(languages, length):
            yield '+'.join(group)


def score(truth, outputs):
    if any(len(v) != len(truth) for v in outputs.values()):
        raise ValueError('unaligned OCR outputs')
    for lang, values in outputs.items():
        group = lang.split('+')
        reverse = outputs['+'.join(reversed(group))]
        counts = Counter()
        for i, (expected, value) in enumerate(zip(truth, values)):
            hit = value == expected
            base = outputs['jpn'][i] == expected
            any_single = any(outputs[k][i] == expected for k in group)
            counts.update(dict(n=1, correct=hit, blank=not value,
                               gained=hit and not base, lost=base and not hit,
                               changed=value != reverse[i],
                               new=hit and not any_single, missed=any_single and not hit))
        yield lang, counts


def run(font_dir, tessdata, languages, jobs):
    for language in languages:
        if not (Path(tessdata) / (language + '.traineddata')).is_file():
            raise FileNotFoundError(language)
    fonts = [Path(font_dir) / f'Noto{family}CJK-{weight}.ttc'
             for family in ('Sans', 'Serif') for weight in ('Regular', 'Bold')]
    configs = list(orders(languages))
    totals = {k: Counter() for k in configs}
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        for name, spec in SPECS.items():
            fields = [f for f in spec['fields'] if f['reference'] and not f.get('training')]
            truth = [''.join(f['reference'].split()) for f in fields]
            counts = {k: Counter() for k in configs}
            for font in fonts:
                image = render(spec, str(font))
                crops = [image.crop(f['region']) for f in fields]

                def read(lang):
                    return batch(crops, tessdata, 7, language=lang)

                outputs = dict(zip(configs, pool.map(read, configs), strict=True))
                for key, metrics in score(truth, outputs):
                    counts[key].update(metrics)
                    totals[key].update(metrics)
            yield name, counts
    yield 'all', totals


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('font_dir')
    parser.add_argument('tessdata')
    parser.add_argument('--chinese', action='store_true')
    parser.add_argument('--jobs', type=int, choices=(1, 2, 3), default=1)
    args = parser.parse_args()
    languages = ['jpn', 'eng'] + (['chi_sim'] if args.chinese else [])
    for case, counts in run(args.font_dir, args.tessdata, languages, args.jobs):
        print(json.dumps(dict(synthetic=True, case=case, counts=counts)), flush=True)
