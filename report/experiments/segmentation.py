"""Random comparison of the Rust matcher with Python, then glyph segmentation JavaScript vs Python.
Build lab/migration/20261228/desktop/digloq_v1.so first (see its README). Needs Node.js, Pillow and system fonts; counts depend on the fonts found."""
import sys,random,json,subprocess,glob,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];TMP=Path(tempfile.mkdtemp())
sys.path.insert(0,str(ROOT/'lab/migration/20261228'))
import numpy as np
from desktop import bridge
from reference import engine
rng=np.random.default_rng(7);R=random.Random(7)
L='0123456789ABCXYZabcxyz'
from collections import Counter
cnt=Counter();bad=0;N=20000
for n in range(N):
    base=rng.random(640)<.5
    def near(k,r):
        m=base.copy();i=rng.choice(640,k,replace=False);m[i]^=True;return m,float(r)
    r0=R.uniform(.1,2)
    refs={}
    ks=R.sample(L,R.randint(0,6))
    for k in ks: refs[k]=[near(R.randint(0,130),r0+R.choice([0,0,.1,.4,R.uniform(-.09,.3)])) for _ in range(R.randint(1,8))]
    items=[near(R.choice([0,0,0,3,R.randint(0,40)]),r0) for _ in range(R.randint(1,4))]
    o,s=bridge.native(items,refs)
    if o!=engine.classify(items,refs) or s!=[engine.rank(i,refs) for i in items]: bad+=1
    cnt.update('accept' if c!='?' else 'hold' for c in o)
print('native vs python',N,'mismatch',bad,dict(cnt))
# invalid -> fallback
for q in [(np.zeros(640,bool),float('nan')),(np.zeros(640,bool),0.0),(np.zeros(639,bool),1.0)]:
    try: print('native accepted',bridge.native([q],{'A':[(np.zeros(640,bool),1.)]}))
    except ValueError as e: print('native rejected:',e)
f=bridge.load(); import ctypes
b=ctypes.create_string_buffer(9999)
print('bad args ->',f(bytes(200),0,0,b,1),f(bytes(200),63,0,b,1),f(bytes(200),1,1,b,99),f(None,1,0,b,1))
# segmentation: JS vs Python
from PIL import Image,ImageDraw,ImageFont
fonts=glob.glob('/usr/share/fonts/**/*.ttf',recursive=True)+glob.glob('/usr/share/fonts/**/*.otf',recursive=True)
fonts=[x for x in fonts if any(t in x.lower() for t in('dejavu','liberation','urw','noto','free'))and 'cjk' not in x.lower() and 'emoji' not in x.lower() and 'symbol' not in x.lower()][:25]
cases=[]
for n in range(1500):
    try: ft=ImageFont.truetype(R.choice(fonts),R.randint(14,60))
    except Exception: continue
    t=''.join(R.choice('0123456789ABCDEFXYZ') for _ in range(R.randint(1,6)))
    bg=tuple(R.randint(0,255) for _ in range(3));fg=tuple(R.randint(0,255) for _ in range(3))
    if n%2: bg,fg=(255,255,255),(0,0,0)
    im=Image.new('RGB',(60*len(t)+30,90),bg);d=ImageDraw.Draw(im)
    for i,c in enumerate(t): d.text((15+i*60,8),c,fill=fg,font=ft)
    if n%5==4:
        a=np.asarray(im).astype(int)+rng.integers(-6,7,(90,im.width,3));im=Image.fromarray(np.clip(a,0,255).astype(np.uint8))
    cases.append((n,np.asarray(im)))
s=open(ROOT/'studio.html',encoding='utf-8').read();i=s.index('function glyphs(canvas)');j=s.index("function sample(text",i)
open(TMP/'g.cjs','w').write(s[i:j]+"""
const fs=require('fs'),b=fs.readFileSync(__dirname+'/g.bin');let p=0,o=[]
while(p<b.length){const w=b.readUInt32LE(p),h=b.readUInt32LE(p+4);p+=8;const d=b.subarray(p,p+w*h*4);p+=w*h*4
const r=glyphs({width:w,height:h,getContext:()=>({getImageData:()=>({data:d})})});o.push(r.map(x=>[x.mask.map(v=>v?1:0).join(''),x.ratio]))}
fs.writeFileSync(__dirname+'/g.json',JSON.stringify(o))""")
buf=bytearray()
for _,a in cases:
    h,w,_x=a.shape;buf+=w.to_bytes(4,'little')+h.to_bytes(4,'little')+np.dstack([a,np.full((h,w),255,np.uint8)]).tobytes()
open(TMP/'g.bin','wb').write(buf);subprocess.run(['node',TMP/'g.cjs'],check=True)
js=json.load(open(TMP/'g.json'));same=cd=md=0;ex=[];px=[]
kinds=Counter()
for (n,a),J in zip(cases,js):
    P=[(''.join('1' if v else '0' for v in m),r) for m,r in engine.glyphs(a)]
    kind='bw' if n%2 and n%5!=4 else 'noise' if n%5==4 else 'color'
    kinds[kind,'n']+=1
    if len(P)!=len(J): cd+=1;kinds[kind,'count']+=1
    elif all(x[0]==y[0] and x[1]==y[1] for x,y in zip(P,J)): same+=1
    else:
        md+=1;kinds[kind,'mask']+=1;px.append(max(sum(u!=v for u,v in zip(x[0],y[0])) for x,y in zip(P,J)))
print('segmentation cases',len(cases),'same',same,'count differs',cd,'mask/ratio differs',md,'max px',max(px,default=0),dict(kinds))
# cause: order of rounding
cases=[a for _,a in cases]
def run(fn):
    d=0;lab=[]
    for a,J in zip(cases,js):
        P=[(''.join('1' if v else '0' for v in m),float(r)) for m,r in fn(a)]
        ok=len(P)==len(J) and all(x[0]==y[0] and x[1]==y[1] for x,y in zip(P,J));d+=not ok;lab.append(ok)
    return d
def fixed(rgb):
    y=rgb.astype(np.float64);v=(3*y[:,:,0]+6*y[:,:,1]+y[:,:,2])/10
    gray=np.floor(v);lo,hi=v.min(),v.max()
    if hi-lo<50:return []
    mid=(hi+lo)/2
    mask=gray<mid if v[[0,-1]].mean()>mid else gray>mid
    e=np.flatnonzero(np.diff(np.pad(mask.any(0),1)));out=[]
    for l,r in e.reshape(-1,2):
        t,bb=np.flatnonzero(mask[:,l:r].any(1))[[0,-1]];w,h=r-l,bb-t+1
        if h<10 or l==0 or t==0 or r==mask.shape[1] or bb+1==mask.shape[0]:return []
        rows=t+((np.arange(32)+.5)*h/32).astype(int);cols=l+((np.arange(20)+.5)*w/20).astype(int)
        out.append((mask[np.ix_(rows,cols)].flatten(),float(w/h)))
    return out
print('python as is: differs',run(engine.glyphs),'/',len(cases));print('python with JS rounding: differs',run(fixed))
# does it change decisions? refs from half, all by python/JS masks: distance between the two masks
ds=[]
for a,J in zip(cases,js):
    P=engine.glyphs(a)
    if len(P)==len(J):
        for (m,r),(jm,jr) in zip(P,J):
            d=np.mean(m!=np.array([c=='1' for c in jm]))+.35*abs(r-jr)
            if d>0:ds.append(d)
ds=np.array(ds);print('glyphs that differ',len(ds),'median',np.median(ds).round(4),'max',ds.max().round(3),'over .035',int((ds>=.035).sum()),'over .14',int((ds>.14).sum()))
