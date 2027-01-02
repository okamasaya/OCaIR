"""Offline, single-language review order experiment. Scores are not probabilities."""
import argparse
import io
import json
import subprocess
from PIL import Image

from .margin_recheck import new_layouts, sample_groups
from .margins import padded
from .rail_text import clean
from .regions import batch


def parse_tsv(data, count):
    pages = [[] for _ in range(count)]
    seen = set()
    for line in data.splitlines()[1:]:
        parts = line.split('\t', 11)
        if len(parts) != 12:
            raise ValueError('invalid TSV')
        level, page = int(parts[0]), int(parts[1])
        if not 1 <= page <= count:
            raise ValueError('unexpected page')
        if level == 1:
            if page in seen:
                raise ValueError('duplicate page')
            seen.add(page)
        elif level == 5 and parts[11].strip():
            score = float(parts[10])
            if not 0 <= score <= 100:
                raise ValueError('invalid confidence')
            pages[page-1].append((parts[11], score))
    if len(seen) != count:
        raise ValueError('missing page')
    return [(''.join(t for t, _ in words), min((s for _, s in words), default=-1))
            for words in pages]


def read(images, tessdata, language):
    pages = [im.resize((4*im.width, 4*im.height), Image.Resampling.LANCZOS) for im in images]
    buf = io.BytesIO()
    pages[0].save(buf, 'TIFF', save_all=True, append_images=pages[1:])
    data = subprocess.check_output(['tesseract', 'stdin', 'stdout', '--tessdata-dir',
                                    str(tessdata), '-l', language, '--psm', '7',
                                    '-c', 'tessedit_create_tsv=1'],
                                   input=buf.getvalue(), timeout=120)
    return parse_tsv(data.decode(), len(images))


def observe(rows, field, tessdata, *, margins=(2,), diagnostics=False):
    if not margins:
        raise ValueError("missing comparison margins")
    language = {'line':'jpn', 'detail':'jpn', 'integer':'eng',
                'decimal':'eng', 'equipment':'eng'}[field]

    def norm(text):
        return clean(text, field == 'detail') if language == 'jpn' else ''.join(text.split())

    rows = list(rows)
    for i in range(0, len(rows), 32):
        chunk = rows[i:i+32]
        images = [padded(im, 0) for im, _ in chunk]
        base = read(images, tessdata, language)
        check = batch(images, tessdata, 7, language=language)
        retry = zip(*(batch([padded(im, m) for im in images], tessdata, 7, language=language)
                      for m in margins), strict=True)
        for (_, ref), (text, score), original, alt in zip(chunk, base, check, retry, strict=True):
            if not norm(ref) or norm(text) != norm(original):
                raise ValueError('reference or TSV alignment error')
            result = dict(wrong=norm(original) != norm(ref), confidence=score,
                       changed=any(norm(original) != norm(v) for v in alt))
            if diagnostics:
                result.update(field=field, reference=norm(ref), output=norm(original))
            yield result


def report(rows):
    rows = list(rows)
    if not rows:
        raise ValueError('empty evaluation')
    budget = (len(rows)+4)//5
    result = dict(n=len(rows), errors=sum(r['wrong'] for r in rows), budget=budget,
                  stable_errors=sum(r['wrong'] and not r['changed'] for r in rows))
    for key, rank in [('confidence', lambda r: r['confidence']),
                      ('change_first', lambda r: (not r['changed'], r['confidence'])),
                      ('change_only', lambda r: not r['changed'])]:
        ordered = sorted(rows, key=rank)
        edge = rank(ordered[budget-1])
        tied = [r for r in rows if rank(r) == edge]
        high = [r for r in rows if rank(r) < edge]
        k = budget - len(high)
        def expected(group):
            return sum(group(r) for r in high) + k * sum(group(r) for r in tied) / len(tied)
        result[key] = dict(caught=expected(lambda r: r['wrong']),
                           stable_caught=expected(lambda r: r['wrong'] and not r['changed']))
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('font_dir')
    parser.add_argument('tessdata')
    args = parser.parse_args()
    layouts = list(new_layouts(6))
    for name, group in [('original', layouts[:3]), ('additional', layouts[3:])]:
        samples = sample_groups(args.font_dir, group)
        results = [r for key, rows in samples.items() for r in observe(rows, key, args.tessdata)]
        print(json.dumps(dict(dataset=name, **report(results))), flush=True)
