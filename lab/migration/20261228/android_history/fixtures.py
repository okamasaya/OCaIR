"""Generate only synthetic, deterministic transfer-2 assets."""
import sys
from dataclasses import replace
from pathlib import Path
from uuid import UUID
from samples.test_transfer import dataset
from samples.transfer import create, decode

def uid(i):
    return str(UUID(int=i, version=4))

out = Path(sys.argv[1])
for count, depth in [(8,0), (496,0), (496,100)]:
    history = tuple(uid(i) for i in range(depth,0,-1))
    v = replace(create(dataset(count), '負荷試験', 'desktop-floor-1'),
                profile_id=uid(200+count), revision_id=uid(depth+1),
                revision=depth+1, ancestors=history,
                parent_revision_id=history[0] if history else None)
    raw = v.encode()
    assert decode(raw) == v
    (out/f'{count}-{depth}.json').write_bytes(raw)
