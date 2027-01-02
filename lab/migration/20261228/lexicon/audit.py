"""照合CSVを使い、状況欄の候補を行単位で評価する。"""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path

from .review import Lexicon, load, suggestions


def audit(lex, draft, records, *, wide=False):
    labels = {}
    for row in records:
        key = row['画像'], int(row['行'])
        if key in labels:
            raise ValueError('照合行の重複')
        labels[key] = row['状況（下書き）'], row.get('元画像の状況', row.get('元画像照合'))
    proposals = {(r['file'], r['row']): r['candidates']
                 for r in suggestions(lex, draft, wide=wide) if r['field'] == 'status'}
    counts = Counter()
    inputs = set()
    normal = '平常運転'
    for frame in draft['frames']:
        for i, row in enumerate(frame.get('rows') or [], 1):
            key = frame['file'], i
            raw, truth = labels.pop(key, (None, None))
            if truth is None or raw != row.get('status'):
                raise ValueError('照合行の欠落または原文不一致')
            candidates = proposals.get(key, [])
            if truth in ('', '見切れ', '判読不可'):
                counts['excluded'] += 1
                counts['excluded_proposed'] += bool(candidates)
                continue
            counts['checked'] += 1
            counts['raw_errors'] += raw != truth
            if not candidates:
                counts['missed'] += raw != truth
                continue
            inputs.add(raw)
            words = {c['word'] for c in candidates}
            counts['proposed'] += 1
            counts['hit'] += truth in words
            counts['wrong_option'] += bool(words - {truth})
            counts['false_normal'] += truth != normal and normal in words
            counts['false_alert'] += truth == normal and bool(words - {normal})
    if labels:
        raise ValueError('余分な照合行')
    return dict(counts, distinct_inputs=len(inputs))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('draft')
    parser.add_argument('labels')
    args = parser.parse_args()
    lex = Lexicon(load(Path(__file__).with_name('rail.json')))
    draft = load(args.draft)
    with open(args.labels, encoding='utf-8-sig', newline='') as stream:
        records = list(csv.DictReader(stream))
    print(json.dumps({mode: audit(lex, draft, records, wide=mode == 'wide')
                      for mode in ('strict', 'wide')}, indent=2))
