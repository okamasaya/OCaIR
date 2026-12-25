import argparse
parser=argparse.ArgumentParser()
parser.add_argument("--digits-only",action="store_true")
args=parser.parse_args()
from diy_automl.supervised import candidates,pipeline
from pathlib import Path
import numpy as np,json,csv
from collections import Counter
rows=json.loads(Path('data.json').read_text())
fonts=list(dict.fromkeys(r['font'] for r in rows))
results=[]
for font in fonts:
    test=[r for r in rows if r['font']==font]
    features={tuple(p['x']) for r in test for p in r['parts']}
    train=set((tuple(p['x']),p['pred']==ch) for r in rows if r['font']!=font and (not args.digits_only or r['truth'].isdigit())
              for p,ch in zip(r['parts'],r['truth']) if tuple(p['x']) not in features)
    X,y=zip(*sorted(train))
    assert not features.intersection(X)
    name,rf=candidates(seed=42)[1]
    assert rf.__class__.__name__=='RandomForestClassifier'
    keys=sorted(features)
    fallback=len(set(y))<2
    print(font,len(train),sum(not v for v in y),fallback)
    prob={} if fallback else dict(zip(keys,pipeline(rf).fit(np.array(X),np.array(y)).predict_proba(keys)[:,1]))
    for idx,r in enumerate(test):
        parts=r['parts']
        for part in parts:
            part["rf"]=float(prob[tuple(part["x"])]) if not fallback else None
        correct=''.join(p['pred'] for p in parts)==r['truth']
        group=next((x for x in 'OSB' if x in r['truth']),'digits')
        for method in ['fixed','fixed+O','RF','RF+O','fixed+RF+O']:
            accept=bool(parts)
            for p in parts:
                if 'fixed' in method:accept &= p['fixed']
                if 'RF' in method:accept &= p["fixed"] if fallback else bool(prob[tuple(p['x'])]>=.95)
                if '+O' in method:accept &= not p['reject']
            state=('correct' if correct else 'wrong') if accept else ('review' if parts else 'missing')
            results.append((font,idx,group,method,state))
def stats(scope,subset):
    for method in dict.fromkeys(r[3] for r in subset):
        c=Counter(r[4] for r in subset if r[3]==method)
        a=c['correct']+c['wrong']
        n=sum(c.values())
        yield [scope,method,n,c['correct'],c['wrong'],c['review'],c['missing'],round(c['wrong']/n,6),round(c['wrong']/a,6) if a else 'NA']
with open('digits-only.csv' if args.digits_only else 'results.csv','w',newline='') as f:
    out=csv.writer(f)
    out.writerow('scope method n correct wrong review missing wrong_all wrong_accepted'.split())
    out.writerows(stats('all',results))
    for label in ['digits','O','S','B']+fonts:
        out.writerows(stats(label,[r for r in results if label in (r[0],r[2])]))
if not args.digits_only: Path('scores.json').write_text(json.dumps(rows,separators=(',',':')))
