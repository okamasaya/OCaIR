"""Additional near-neighbor challenge; no changes to calibration."""
from collections import Counter
from rounding.loss import CAL, TEST, FONTS, FIXED, evaluate
from rounding.status import LABELS

EXTRA = ('列車遅れ','列車通過','列車変更','運転情報','運転状態','運転見合せ','運転見合わせ中')
assert not set(EXTRA) & (set(CAL)|set(TEST)|set(LABELS.values()))

if __name__=='__main__':
    data = [evaluate(face,EXTRA,(65,75,88,92)) for face in FONTS]
    for key in (FIXED,('align-desktop',70)):
        c = sum((r[key] for r in data),Counter())
        assert c['false']+c['reject']==1680
        print(key,dict(c))
