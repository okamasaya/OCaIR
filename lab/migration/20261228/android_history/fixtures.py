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

# Compare identical incoming samples with complete versus truncated ancestry.
import json
from samples.transfer import preview
base = replace(create(dataset(495), '負荷試験', 'desktop-floor-1'),
               profile_id=v.profile_id, revision_id=uid(1))
versions = {
    'local': base, 'full': v, 'short': replace(v, ancestors=v.ancestors[:1]),
    'fork': replace(base.edit(dataset(494)), revision_id=uid(900)),
    'mode': replace(v, preprocessing='studio-midpoint-1'),
    'new': replace(v, profile_id=uid(901)),
}
for name, version in versions.items():
    (out/f'{name}.json').write_bytes(version.encode())

tests = []
for left, right, dirty in [('local','full',False), ('local','short',False),
                           ('local','full',True), ('fork','full',False),
                           ('full','local',False), ('local','local',False),
                           ('local','mode',False), ('local','new',False)]:
    p = preview(versions[left], versions[right].encode(), dirty=dirty)
    tests.append([left,right,dirty,p.relation,p.action,p.added,p.removed,p.common_revision or 0])
(out/'plans.json').write_text(json.dumps(tests), encoding='utf8')
