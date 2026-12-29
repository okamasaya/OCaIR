import ctypes
import sys
from collections import Counter
import numpy as np
from reference import judge

lib = ctypes.CDLL(sys.argv[1])
P = ctypes.c_void_p
lib.judge.argtypes = [P, ctypes.c_double, P, P, ctypes.c_size_t, P]
lib.judge.restype = ctypes.c_int32

def rust(q, rq, refs, ratios):
    n = len(refs)
    pq = np.packbits(q)
    pr = np.packbits(refs, axis=1) if n else np.zeros(1, np.uint8)
    ra = np.array(ratios if n else [1.0], dtype=np.float64)
    out = np.zeros(max(n, 1))
    code = lib.judge(pq.ctypes.data, rq, pr.ctypes.data, ra.ctypes.data, n, out.ctypes.data)
    return code, out[:n].tolist()

rng = np.random.default_rng(20261229)
count, bad = Counter(), 0
for _ in range(20_000):
    base = rng.random(640) < 0.5
    n = int(rng.integers(0, 7))
    refs, ratios = np.zeros((n, 640), bool), []
    for i in range(n):
        m = base.copy()
        m[rng.choice(640, int(rng.integers(0, 130)), replace=False)] ^= True
        refs[i] = m
        ratios.append(0.6 + float(rng.choice([0, 0, 0.1, 0.4, rng.uniform(-0.09, 0.3)])))
    py, rs = judge(base, 0.6, refs, ratios), rust(base, 0.6, refs, ratios)
    bad += py != rs          # decision and every score, no tolerance
    count[min(py[0], 0)] += 1
print("mismatches:", bad)
print("accepted {0}, too few templates {1}, too far {2}, runner-up too close {3}".format(*(count[k] for k in (0, -1, -2, -3))))
for r in (float("nan"), 0.0):
    print("aspect ratio", r, "->", rust(base, r, np.zeros((2, 640), bool), [1.0, 1.0])[0])
