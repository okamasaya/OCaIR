"""Numerical error at the boundary. Exact values with fractions; float64 and float32 as an implementation would do."""
import gzip,json,numpy as np
from pathlib import Path
from fractions import Fraction as Fr
R=json.load(gzip.open(Path(__file__).resolve().parents[2]/'lab/desktop/scores.json.gz'))
v=np.array([p['x'][2] for r in R for p in r['parts']]);t=v[abs(v-.035)<1e-9]
print('published margins at .035:',len(t),[repr(float(z)) for z in sorted(set(t))],'judged >=.035:',(t>=.035).sum())
# synthetic pairs whose margin is exactly .035: same hamming, ratio difference exactly 0.1
n=lo64=lo32=dis=0
for a in range(200):
    for r in range(100):
        q=Fr(1);r1=q+Fr(r,1000);r2=r1+Fr(1,10)
        assert Fr(35,100)*(r2-r1)==Fr(35,1000)
        def s(T,rr):return T(a)/T(640)+T(.35)*abs(T(1)-T(float(rr)))
        x=s(np.float64,r2)-s(np.float64,r1)>=np.float64(.035);y=s(np.float32,r2)-s(np.float32,r1)>=np.float32(.035)
        n+=1;lo64+=not x;lo32+=not y;dis+=bool(x)!=bool(y)
print('exact ties',n,'float64 below %d (%.1f%%)'%(lo64,lo64/n*100),'float32 below %d (%.1f%%)'%(lo32,lo32/n*100),'disagree %d (%.1f%%)'%(dis,dis/n*100))
# integer score: S = 10^6*hamming*? ; distance*12.8e6 = 20000*h + 7*rho with rho ratio diff in 1e-6*0.64 -> use 640*1e6*20 scale
def S(h,rho):return 20000000*h+4480*rho   # 640*20*1e6 * (h/640 + .35*rho/1e6)
SC=640*20*10**6;assert SC*Fr(35,1000)==448000000 and SC*Fr(14,100)==1792000000
bad=0
for a in range(200):
    for r in range(100):bad+=not(S(a,(r+100)*1000)-S(a,r*1000)>=448000000)
print('integer: ties judged below',bad)
