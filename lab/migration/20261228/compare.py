"""Use --generate once to create a reference. Run without flags to verify."""
import sys,random,json,subprocess,math,hashlib
from pathlib import Path
from collections import Counter
import numpy as np
from reference import engine

root=Path(__file__).resolve().parent
def item(n=0,r=1.0):
    return [(((1<<n)-1)<<(640-n)).to_bytes(80,'big').hex(),r]
def unpack(pair):
    return np.unpackbits(np.frombuffer(bytes.fromhex(pair[0]),np.uint8)).astype(bool),pair[1]
def generate():
    cases=[]
    def add(name,refs,q=None):
        cases.append(dict(id=name,input=q or item(),refs=list(refs.items())))
    add('empty',{})
    add('one',{'A':[item()]})
    add('reverse-tie',{'B':[item()],'A':[item()]})
    add('exact',{'A':[item()],'B':[item(300)]})
    add('gap-equal',{'A':[item(0,.125)],'B':[item(2,.21607142857142858)]},item(0,.125))
    add('distance-equal',{'A':[item(3,.5116071428571429)],'B':[item(500)]},item(0,.125))
    add('best-of-eight',{'B':[item(240)],'A':[item(n) for n in range(350,280,-10)]+[item()]})
    for i,r in enumerate([math.nextafter(1.1,0),1.1,math.nextafter(1.1,2)]):
        add('gap-'+str(i),{'A':[item()],'B':[item(0,r)]})
    for i,r in enumerate([math.nextafter(1.4,0),1.4,math.nextafter(1.4,2)]):
        add('distance-'+str(i),{'A':[item(0,r)],'B':[item(500)]})
    for n in (22,23,89,90):
        add('mask-'+str(n),{'A':[item() if n<30 else item(n)],'B':[item(n if n<30 else 300)]})
    rng=random.Random(20261228)
    for i in range(256):
        bits=rng.getrandbits(640)
        def make(n,r):
            return [(bits^sum(1<<j for j in rng.sample(range(640),n))).to_bytes(80,'big').hex(),r]
        ratio=rng.randint(1,30)/32
        add('random-'+str(i),{k:[make(rng.randint(0,170),ratio+rng.random()/6) for _ in range(2)] for k in 'A0B'},make(0,ratio))
    return cases
def reason(s):
    if len(s)<2:return 'insufficient'
    if s[0][1]>.14:return 'distance'
    if s[1][1]-s[0][1]<.035:return 'gap'
    return 'accept'
def python(c):
    q=unpack(c['input'])
    refs={k:list(map(unpack,v)) for k,v in c['refs']}
    return dict(decision=engine.predict(q,refs),scores=[[k,d] for d,k in engine.rank(q,refs)])
def js(cases):
    return json.loads(subprocess.run(['node',str(root/'lab.cjs')],input=json.dumps(cases),text=True,check=True,capture_output=True).stdout)
def evaluate(cases):
    counts=Counter()
    for c,j in zip(cases,js(cases),strict=True):
        p=python(c)
        for o in [p,j]:o['reason']=reason(o['scores'])
        if p['decision']!=j['decision'] or p['reason']!=j['reason'] or dict(p['scores'])!=dict(j['scores']):
            raise ValueError(c['id'])
        if p['scores']!=j['scores']:
            counts['order_diff']+=1
            print('order differs:',c['id'])
        if 'python' in c and (p!=c['python'] or j!=c['js']):raise ValueError(c['id'])
        c.update(python=p,js=j)
        counts[p['reason']]+=1
    print(len(cases),dict(counts))
path=root/'baseline.json'
if __name__ == '__main__':
    if '--generate' in sys.argv:
        cases=generate()
        evaluate(cases)
        with path.open('x') as f:json.dump(cases,f,indent=1)
    else:
        evaluate(json.loads(path.read_text()))
    print(hashlib.sha256(path.read_bytes()).hexdigest())
