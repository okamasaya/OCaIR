"""Decision boundary from distances measured on the OTHER fonts. Input: lab/desktop/scores.json.gz (published)."""
import gzip,json,numpy as np
from pathlib import Path
from math import erf,sqrt
ROOT=Path(__file__).resolve().parents[2]
R=json.load(gzip.open(ROOT/'lab/desktop/scores.json.gz'))
F=list(dict.fromkeys(r['font'] for r in R));f=np.array([F.index(r['font']) for r in R])
has=np.array([bool(r['parts']) for r in R]);ok=np.array([bool(r['parts']) and ''.join(p['pred'] for p in r['parts'])==r['truth'] for r in R])
dg=np.array([r['truth'].isdigit() for r in R]);rej=np.array([any(p['reject'] for p in r['parts']) for r in R])
dm=np.array([max([p['x'][0] for p in r['parts']],default=9) for r in R]);mg=np.array([min([p['x'][2] for p in r['parts']],default=-1) for r in R])
fixed=np.array([bool(r['parts']) and all(p['fixed'] for p in r['parts']) for r in R])
P=[(i,p['x'][0],p['x'][2],p['pred']==c) for i,r in enumerate(R) for p,c in zip(r['parts'],r['truth']) if len(r['parts'])==len(r['truth'])]
pi=np.array([p[0] for p in P]);d=np.array([p[1] for p in P]);m=np.array([p[2] for p in P]);good=np.array([p[3] for p in P]);N=len(F)
assert (fixed==(has&(dm<=.14)&(mg>=.035))).all()
rng=np.random.default_rng(20261229);B=rng.integers(0,N,(20000,N))
nd=np.array([(dg&(f==i)).sum() for i in range(N)]);na=np.array([(f==i).sum() for i in range(N)])
def per(A):return np.array([(A&ok&(f==i)).sum() for i in range(N)]),np.array([(A&~ok&(f==i)).sum() for i in range(N)])
def ci(x,n):b=x[B].sum(1)/n[B].sum(1)*100;return np.percentile(b,[2.5,97.5]).round(1).tolist()
out={'fonts':F,'chars':len(P),'good':int(good.sum()),'mu':d[good].mean(),'sd':d[good].std()}
print('chars',len(P),'correct cand',good.sum(),'mu %.4f sd %.4f'%(d[good].mean(),d[good].std()),'per-font mean',[round(d[good&(f[pi]==i)].mean(),3) for i in range(N)])
fm=np.array([d[good&(f[pi]==i)].mean() for i in range(N)]);fs=np.array([d[good&(f[pi]==i)].std() for i in range(N)])
print('between-font sd of mean %.4f, mean within-font sd %.4f'%(fm.std(ddof=1),fs.mean()))
def lims(k):return np.array([d[good&(f[pi]!=i)].mean()+k*d[good&(f[pi]!=i)].std() for i in range(N)])
def rule(k):
    u=lims(k);return has&(mg>=.035)&(dm<=u[f]),u
# uncertainty of the boundary itself: resample fonts / resample characters
gs=[d[good&(f[pi]==i)] for i in range(N)]
for k in(1.5,2,2.5):
    a=[];c=[];al=d[good]
    for b in B[:2000]:x=np.concatenate([gs[i] for i in b]);a.append(x.mean()+k*x.std())
    for _ in range(2000):x=al[rng.integers(0,len(al),len(al))];c.append(x.mean()+k*x.std())
    print('k',k,'boundary all fonts %.4f'%(al.mean()+k*al.std()),'SE by character %.4f'%np.std(c),'SE by font %.4f'%np.std(a),'95%% by font %s'%np.percentile(a,[2.5,97.5]).round(3))
base={'plain':fixed,'O':fixed&~rej}
for tag,mask in(('plain',np.ones(len(R),bool)),('O',~rej)):
    c0,w0=per(base[tag]);print('==',tag,'fixed .14',c0.sum(),w0.sum(),'rate %.1f'%(c0.sum()/nd.sum()*100),ci(c0,nd),'per font',c0.tolist(),w0.tolist())
    for k in(1,1.5,2,2.5,3):
        A,u=rule(k);A=A&mask;c,w=per(A);t=.5*(1+erf(k/sqrt(2)))
        kept=np.mean([(d[good&(f[pi]==i)]<=u[i]).mean() for i in range(N)])
        print('k',k,'lim %.3f [%.3f,%.3f]'%(u.mean(),u.min(),u.max()),'correct',c.sum(),'%.1f%%'%(c.sum()/nd.sum()*100),ci(c,nd),'wrong',w.sum(),'of confirmed %.2f%%'%(w.sum()/(c.sum()+w.sum())*100),'worst font %.1f%%'%((w/na).max()*100),'| diff vs .14 %+.1fpt'%((c-c0).sum()/nd.sum()*100),ci(c-c0,nd),'wrong diff',(w-w0).sum(),ci(w-w0,na),'| kept %.3f normal %.3f'%(kept,t),'fonts up/same/down',(c>c0).sum(),(c==c0).sum(),(c<c0).sum(),w.tolist())
    print('sweep',[(round(t,3),int((has&mask&(mg>=.035)&(dm<=t)&ok).sum()),int((has&mask&(mg>=.035)&(dm<=t)&~ok).sum())) for t in np.arange(.08,.241,.01)])
    # baseline: largest fixed limit that is error-free on the other fonts (grid .001)
    G=np.arange(.05,.301,.001);A=np.zeros(len(R),bool);ch=[]
    for i in range(N):
        tr=(f!=i)&has&mask&(mg>=.035);z=[t for t in G if not (tr&(dm<=t)&~ok).any()];t=max(z) if z else 0;ch.append(round(t,3));A|=(f==i)&has&mask&(mg>=.035)&(dm<=t)
    c,w=per(A);print('largest error-free on others',ch,c.sum(),w.sum())
x=np.array([p['x'] for r in R for p in r['parts']])
for nm,v,t in(('distance',x[:,0],.14),('margin',x[:,2],.035)):
    print(nm,'glyphs',len(v),'within 1e-9',(abs(v-t)<1e-9).sum(),'1e-6',(abs(v-t)<1e-6).sum(),'1/640',(abs(v-t)<1/640).sum())
print('ranking accuracy (no threshold) chars %.4f'%good.mean(),'digit items',(ok&dg).sum(),'/',dg.sum())
