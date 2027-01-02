"""Compare ordered languages on labeled status cells. No file output."""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .regions import batch
from .scale import trial

CONFIGS = ('jpn', 'eng', 'chi_sim', 'jpn+eng', 'eng+jpn', 'chi_sim+jpn',
           'jpn+chi_sim', 'jpn+chi_sim+eng')


def measure(rows, tessdata, percent=100, jobs=1):
    for key in CONFIGS[:3]:
        if not (Path(tessdata) / (key + '.traineddata')).is_file():
            raise FileNotFoundError(key)
    unique = {}
    for day, truth, image in rows:
        if not truth or truth in ('見切れ', '判読不可'):
            continue
        rgb = image.convert('RGB')
        key = rgb.size, rgb.tobytes()
        if key not in unique:
            unique[key] = truth, trial(rgb, percent)[1], Counter()
        ref, _, counts = unique[key]
        if ref != truth:
            raise ValueError('conflicting labels for identical pixels')
        counts[day] += 1
    cells = list(unique.values())

    def read(lang):
        return [text for i in range(0, len(cells), 32)
                for text in batch([im for _, im, _ in cells[i:i+32]], tessdata, 7,
                                  language=lang)]

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        answers = dict(zip(CONFIGS, pool.map(read, CONFIGS), strict=True))
    return summarize(cells, answers)


def summarize(cells, answers):
    results = defaultdict(lambda: defaultdict(Counter))
    for lang, texts in answers.items():
        for i, ((truth, _, counts), text) in enumerate(zip(cells, texts, strict=True)):
            hit = text == truth
            base = answers['jpn'][i] == truth
            novel = hit and not any(answers[k][i] == truth for k in lang.split('+'))
            weights = {'all': sum(counts.values()), 'unique': 1,
                       'normal' if truth == '平常運転' else 'alert': sum(counts.values())}
            weights.update({'day_' + day: n for day, n in counts.items()})
            for group, n in weights.items():
                results[group][lang].update(dict(n=n, correct=n*hit, gained=n*(hit and not base),
                                                 lost=n*(base and not hit), new=n*novel,
                                                 blank=n*(not text)))
    return results
