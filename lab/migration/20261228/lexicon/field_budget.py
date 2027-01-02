"""Rail review experiment. Input groups must contain paired line/detail fields."""
from .review_format import warn


def measure(rows, mode):
    if not rows or mode not in ('confidence', 'warning', 'equal', 'detail_twice'):
        raise ValueError('unknown mode or empty sample')
    groups = {f: [r for r in rows if r['field'] == f] for f in ('line', 'detail')}
    if any(2*len(g) != len(rows) for g in groups.values()):
        raise ValueError('expected equally many line and detail fields')
    budget = (len(rows)+4)//5

    def rank(r):
        return (mode != 'confidence' and not warn(r['field'], r['output']), r['confidence'])

    def weights(group, slots):
        if not slots:
            return [0.] * len(group)
        keys = list(map(rank, group))
        edge = sorted(keys)[slots-1]
        share = (slots-sum(k < edge for k in keys))/keys.count(edge)
        return [share if k == edge else float(k < edge) for k in keys]

    if mode in ('equal', 'detail_twice'):
        line = budget//2 if mode == 'equal' else (budget+1)//3
        probs = {f: weights(g, line if f == 'line' else budget-line) for f,g in groups.items()}
    else:
        p = weights(rows, budget)
        probs = {f: [v for v,r in zip(p, rows) if r['field'] == f] for f in groups}

    result = {}
    for f, group in groups.items():
        errors = sum(r['wrong'] for r in group)
        caught = sum(v for v,r in zip(probs[f], group) if r['wrong'])
        result[f] = dict(n=len(group), errors=errors, slots=sum(probs[f]),
                         caught=caught, missed=errors-caught)
    return result


def regressions(before, after):
    """Compare metrics for the same frozen cohort, mode and budget."""
    if not before or before.keys() != after.keys():
        raise ValueError('field mismatch')
    if any(before[f]['n'] != after[f]['n'] for f in before):
        raise ValueError('size mismatch')
    return [(f, k) for f in before for k in ('errors', 'missed')
            if after[f][k] > before[f][k]+1e-9]
