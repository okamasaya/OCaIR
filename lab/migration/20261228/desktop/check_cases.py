"""Pass Phase 4 directory and optionally the folder of original archives."""
import json
from pathlib import Path
import sys
from desktop import bridge
from reference import engine

root = Path(sys.argv[1]).resolve()
sys.path.insert(0,str(root))
from verify import unpack

def check(cases):
    for c in cases:
        item = unpack(c['input'])
        refs = {k:list(map(unpack,v)) for k,v in c['refs']}
        result, scores = bridge.native([item],refs)
        assert result == c['python']['decision'], c['id']
        assert scores[0] == engine.rank(item, refs), c['id']
    print(len(cases),'native decisions and scores PASS')

check(json.loads((root/'baseline.json').read_bytes()))
if len(sys.argv)>2:
    from real import evaluate
    check(evaluate(Path(sys.argv[2]),True))
