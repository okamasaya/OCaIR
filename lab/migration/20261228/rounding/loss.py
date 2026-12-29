"""Choose per-font preprocessing on calibration data only. No image persistence."""
from collections import Counter
from itertools import product
from rounding.status import FONTS, COLORS, LABELS, PROFILES, render, model, extract, engine

FIXED = ('align-desktop', 65)
CANDIDATES = list(product(PROFILES, (55,60,65,70,75,80,85,90)))
WEIGHTS = (1,10,100)
CAL = ('平常運転','運転再開','運転変更','運転休止','')
TEST = ('通常運転','運転再開予定','運転終了','運転中止','列車運休','遅延証明書')
assert not set(CAL) & set(TEST)


def evaluate(face, unknown, qualities):
    examples = [(k,render(face,t,(0,0,0),0,100)) for k,t in LABELS.items()]
    refs = {p:model(examples,p) for p in PROFILES}
    results = {c:Counter() for c in CANDIDATES}
    texts = list(LABELS.items()) + [(None,t) for t in unknown]
    for (truth,text),rgb,y,q in product(texts,COLORS.values(),(-1,0,1),qualities):
        img = render(face,text,rgb,y,q)
        for p in PROFILES:
            item = extract(img,p)
            pred = '?' if item is None else engine.predict(item,refs[p])
            overlap = -1
            if pred != '?':
                a,b = item[0],refs[p][pred][0][0]
                overlap = 100*(a & b).sum()/(a | b).sum()
            for threshold in range(55,91,5):
                if overlap < threshold:
                    outcome = 'hold' if truth else 'reject'
                elif not truth:
                    outcome = 'false'
                    results[p,threshold]['error_'+text+'>'+pred] += 1
                else:
                    outcome = 'correct' if pred==truth else 'wrong'
                results[p,threshold][outcome] += 1
    return results


def cost(c,w):
    return c['hold'] + w*(c['wrong']+c['false'])


def choose(results,w):
    def key(k):
        c = results[k]
        return cost(c,w), c['wrong']+c['false'], k!=FIXED
    return min(results,key=key)


def main():
    cal = [evaluate(f,CAL,(80,95)) for f in FONTS]
    pooled = {k:sum((r[k] for r in cal),Counter()) for k in CANDIDATES}
    plans = {'fixed':[FIXED]*len(FONTS)}
    for w in WEIGHTS:
        plans[f'global-{w}'] = [choose(pooled,w)]*len(FONTS)
        plans[f'font-{w}'] = [choose(r,w) for r in cal]
    test = [evaluate(f,TEST,(60,70,85,90)) for f in FONTS]
    for k in (FIXED,("align-desktop",70)):
        c = sum((r[k] for r in test),Counter())
        print(k, {label:n for label,n in c.items() if label.startswith("error_")})
    print('plan correct hold wrong false reject L1 L10 L100 profiles')
    for name,keys in plans.items():
        c = sum((r[k] for r,k in zip(test,keys,strict=True)),Counter())
        assert c['correct']+c['hold']+c['wrong']==720
        assert c['false']+c['reject']==1440
        print(name,*(c[k] for k in ('correct','hold','wrong','false','reject')),
              *(cost(c,w) for w in WEIGHTS), *(f'{p}/{t}' for p,t in keys))


if __name__=='__main__':
    main()
