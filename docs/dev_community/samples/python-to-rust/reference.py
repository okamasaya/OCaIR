import numpy as np

def judge(q, rq, refs, ratios):
    """q: 640 bools, refs: (n, 640) bools. Returns (decision, all scores)."""
    d = [float(np.count_nonzero(q != m)) / 640 + 0.35 * abs(rq - r)
         for m, r in zip(refs, ratios)]
    order = sorted(range(len(d)), key=d.__getitem__)  # stable sort: ties keep index order
    if len(d) < 2:
        return -1, d
    if d[order[0]] > 0.14:
        return -2, d
    if d[order[1]] - d[order[0]] < 0.035:
        return -3, d
    return order[0], d
