import numpy as np

def judge(q, rq, refs, ratios):
    """q: 640個のbool、refs: (n, 640)のbool。戻り値は (判定, 全候補の得点)"""
    d = [float(np.count_nonzero(q != m)) / 640 + 0.35 * abs(rq - r)
         for m, r in zip(refs, ratios)]
    order = sorted(range(len(d)), key=d.__getitem__)  # 安定ソート。同点は番号順
    if len(d) < 2:
        return -1, d
    if d[order[0]] > 0.14:
        return -2, d
    if d[order[1]] - d[order[0]] < 0.035:
        return -3, d
    return order[0], d
