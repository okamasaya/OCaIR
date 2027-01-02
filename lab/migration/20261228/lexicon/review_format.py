"""Offline format warnings for the two evaluation profiles. Never rewrite OCR."""
import re
from collections import Counter


def warn(field, output):
    if field == 'line':
        return '[' in output and '~' not in output.split('[', 1)[1].split(']', 1)[0]
    if field == 'integer':
        return not bool(re.fullmatch('[0-9]+', output))
    if field == 'equipment':
        return bool(re.search('O[0-9]|[0-9]O', output))
    return False


def evaluate(rows, profile):
    if not rows or profile not in ('rail', 'game'):
        raise ValueError('expected rows and a known profile')
    budget = (len(rows)+4)//5

    def baseline(r):
        return (profile == 'game' and not r['changed'], r['confidence'])

    def flagged(r):
        return warn(r['field'], r['output'])

    def metrics(rank):
        edge = sorted(map(rank, rows))[budget-1]
        tied = sum(rank(r) == edge for r in rows)
        fraction = (budget-sum(rank(r) < edge for r in rows))/tied
        missed = Counter()
        for r in rows:
            if r['wrong']:
                missed[r['field']] += (1-fraction if rank(r) == edge else float(rank(r) > edge))
        return dict(boundary_ties=tied, missed_by_field=dict(missed),
                    caught=sum(r['wrong'] for r in rows)-sum(missed.values()))

    return dict(n=len(rows), budget=budget, errors=sum(r['wrong'] for r in rows),
                warnings=sum(map(flagged, rows)),
                false_warnings=sum(flagged(r) and not r['wrong'] for r in rows),
                baseline=metrics(baseline),
                priority=metrics(lambda r: (not flagged(r), baseline(r))))
