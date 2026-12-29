"""Python reference vs packed and batched NumPy on the 273 synthetic cases. Run compare.py --generate in lab/migration/20261228 first."""
import json,time,statistics as st,sys
from pathlib import Path
M_=Path(__file__).resolve().parents[2]/'lab/migration/20261228';sys.path.insert(0,str(M_))
import numpy as np
from reference import engine
from verify import unpack
C=json.load(open(M_/'baseline.json'))
raw=[(unpack(c['input']),{k:list(map(unpack,v)) for k,v in c['refs']}) for c in C]
want=[engine.predict(q,r) for q,r in raw]
# vectorised: references stacked once per case (packed to uint64), prepared outside the timed region like the Rust input
prep=[]
for q,r in raw:
    ks=sorted(r);M=[(i,m,a) for i,k in enumerate(ks) for m,a in r[k]]
    if not M:prep.append((None,)*6);continue
    pk=lambda m:np.packbits(m).view(np.uint64)
    prep.append((pk(q[0]),q[1],np.stack([pk(m) for _,m,_ in M]),np.array([a for *_,a in M]),np.r_[0,np.flatnonzero(np.diff([i for i,*_ in M]))+1],ks))
def vec():
    o=[]
    for q,r,M,A,I,ks in prep:
        if q is None or len(ks)<2:o.append('?');continue
        d=np.minimum.reduceat(np.bitwise_count(M^q).sum(1)/640+.35*np.abs(A-r),I)
        j=d.argmin();a=d[j];d[j]=9;o.append('?' if a>.14 or d.min()-a<.035 else ks[j])
    return o
assert vec()==want
def tm(fn,n=31):
    t=[]
    for _ in range(n):s=time.perf_counter_ns();fn();t.append((time.perf_counter_ns()-s)/1e6)
    return sorted(t)
for nm,fn in(('reference',lambda:[engine.predict(q,r) for q,r in raw]),('vectorised',vec)):
    t=tm(fn);print(nm,'median %.3f p95 %.3f'%(st.median(t),t[29]))
