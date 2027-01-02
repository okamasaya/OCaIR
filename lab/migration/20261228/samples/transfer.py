"""Experimental, memory-only envelope for validated legacy OCR samples."""
from dataclasses import dataclass, replace
from hashlib import sha256
import json
from uuid import UUID, uuid4
from base64 import b64encode, b64decode
from reference import engine
from samples import compact
from samples.legacy import LAB_LIMIT, unique

LEGACY = 'digloq.lab.transfer-0'
PREVIOUS = 'digloq.lab.transfer-1'
FORMAT = 'digloq.lab.transfer-2'
MAX_ANCESTORS = 100
MAX_BYTES = LAB_LIMIT + 65536
MODES = {'unknown', 'desktop-floor-1', 'studio-midpoint-1'}


def packed(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False,
                      separators=(',', ':'), allow_nan=False).encode()


def valid_id(value):
    return isinstance(value, str) and str(UUID(value)) == value and UUID(value).version == 4


@dataclass(frozen=True)
class Version:
    profile_id: str
    revision_id: str
    revision: int
    parent_revision_id: str | None
    name: str
    preprocessing: str
    samples: bytes
    ancestors: tuple[str, ...] = ()

    def __post_init__(self):
        if not valid_id(self.profile_id) or not valid_id(self.revision_id):
            raise ValueError('invalid identifier')
        if type(self.revision) is not int or not 1 <= self.revision <= 2**53-1:
            raise ValueError('invalid revision')
        if self.revision == 1:
            if self.parent_revision_id is not None:
                raise ValueError('unexpected parent')
        elif not valid_id(self.parent_revision_id) or self.parent_revision_id == self.revision_id:
            raise ValueError('invalid parent')
        ids = self.ancestors
        if (type(ids) is not tuple or len(ids) > min(MAX_ANCESTORS,self.revision-1)
                or not all(valid_id(i) for i in ids) or len(set(ids)) != len(ids)
                or self.revision_id in ids
                or (ids[0] if ids else None) != self.parent_revision_id):
            raise ValueError('invalid ancestry')
        if not (isinstance(self.name,str) and self.name.strip() and self.name.isprintable()
                and len(self.name)<=48 and self.preprocessing in MODES):
            raise ValueError('invalid metadata')
        compact.validate(self.samples)

    def references(self, labels=None):
        return compact.expand(self.samples, labels)

    def legacy_bytes(self):
        return engine.encode(self.references(), 'text').encode()

    def encode(self):
        body = dict(vars(self), format=FORMAT, samples=b64encode(self.samples).decode('ascii'))
        return packed(dict(body, checksum=sha256(packed(body)).hexdigest()))

    def edit(self, data):
        samples = compact.compress(data)
        if self.samples == samples:
            return self
        return replace(self, samples=samples, revision=self.revision+1,
                       parent_revision_id=self.revision_id, revision_id=str(uuid4()),
                       ancestors=(self.revision_id, *self.ancestors[:MAX_ANCESTORS-1]))


def create(data, name, preprocessing='unknown'):
    return Version(str(uuid4()),str(uuid4()),1,None,name,preprocessing,
                   compact.compress(data))


class TransferError(ValueError):
    """Input problems that can be explained without exposing file contents."""


def decode(raw):
    if not isinstance(raw,bytes) or len(raw)>MAX_BYTES:
        raise TransferError(f'履歴付きJSONは {MAX_BYTES:,} バイトまでです。')
    if not raw.strip():
        raise TransferError('ファイルが空です。保存済みの履歴付きJSONを選んでください。')
    try:
        body = json.loads(raw.decode('utf8'),object_pairs_hook=unique)
        if type(body)!=dict:
            raise ValueError
        if 'format' not in body and 'entries' in body and body.get('version') in (1,2):
            raise TransferError('履歴なしの見本形式です。「見本を開く」で読み込み、「履歴付きで保存」してください。')
        if body.get('format') not in (LEGACY, PREVIOUS, FORMAT):
            raise TransferError('対応する履歴付きJSONではありません。ファイルの種類と版を確認してください。')
        checksum = body.pop('checksum')
        if checksum != sha256(packed(body)).hexdigest():
            raise TransferError('チェックサムが一致しません。元のファイルを再度コピーしてください。')
        fmt = body.pop('format')
        if fmt == LEGACY and 'ancestors' not in body:
            parent = body['parent_revision_id']
            body['ancestors'] = (parent,) if parent else ()
        elif fmt in (PREVIOUS, FORMAT) and type(body.get('ancestors')) is list:
            body['ancestors'] = tuple(body['ancestors'])
        else:
            raise ValueError
        encoded = body['samples']
        if fmt == FORMAT:
            if len(encoded) > compact.LIMIT * 4 // 3:
                raise ValueError
            data = b64decode(encoded, validate=True)
            if b64encode(data).decode('ascii') != encoded:
                raise ValueError
            body['samples'] = data
        else:
            if not isinstance(encoded, str) or len(encoded) > LAB_LIMIT:
                raise ValueError
            body['samples'] = compact.compress(encoded.encode(), canonical=True)
        return Version(**body)
    except TransferError:
        raise
    except (UnicodeDecodeError,json.JSONDecodeError,RecursionError):
        raise TransferError('JSONを読み取れません。UTF-8形式で、末尾まで保存されているか確認してください。') from None
    except (TypeError,ValueError,KeyError,OverflowError):
        raise TransferError('履歴または見本の形式が不正です。元の履歴付きJSONを確認してください。') from None


def entries(v):
    if v is None:
        return set()
    # As before, numeric equality treats ratios 1 and 1.0 alike.
    return {row[:1] + row[2:] for row in compact.records(v.samples)}


@dataclass(frozen=True)
class Plan:
    current: Version | None
    incoming: Version
    dirty: bool
    action: str
    added: int
    removed: int
    relation: str
    common_revision: int | None


def lineage(left, right):
    if left is None or left.profile_id != right.profile_id:
        return 'new', None
    a = (left.revision_id, *left.ancestors)
    b = (right.revision_id, *right.ancestors)
    common = set(a).intersection(b)
    if not common:
        return 'unknown', None
    i = next(i for i,k in enumerate(a) if k in common)
    j = b.index(a[i])
    overlap = min(len(a)-i,len(b)-j)
    if left.revision-i != right.revision-j or a[i:i+overlap] != b[j:j+overlap]:
        raise ValueError('inconsistent ancestry')
    if i == j == 0:
        return 'same', left.revision
    if not i:
        return 'descendant', left.revision
    if not j:
        return 'older', right.revision
    return 'branch', left.revision-i


def preview(current, raw, *, dirty):
    return _plan(current, decode(raw), dirty=dirty)


def _plan(current, incoming, *, dirty):
    if type(incoming) is not Version:
        raise ValueError('invalid version')
    if type(dirty)!=bool:
        raise ValueError('explicit editing state required')
    relation, common = lineage(current, incoming)
    if relation == 'new':
        action = 'add'
    elif current.revision_id == incoming.revision_id:
        if current != incoming:
            raise ValueError('conflicting revision')
        action = 'unchanged'
    elif dirty:
        action = 'copy_unsaved'
    elif incoming.preprocessing != current.preprocessing:
        action = 'copy_preprocessing'
    elif relation == 'descendant':
        action = 'replace'
    else:
        action = 'copy_history'
    old = entries(current) if action != 'add' else set()
    new = entries(incoming)
    return Plan(current,incoming,dirty,action,len(new-old),len(old-new),relation,common)


def apply(plan, current, *, dirty, confirm):
    """Return a new tuple of profiles. A cancelled or stale plan cannot replace data."""
    kept = () if current is None else (current,)
    if confirm is False:
        return kept
    if confirm is not True or plan != _plan(current,plan.incoming,dirty=dirty):
        raise ValueError('review again')
    if plan.action == 'unchanged':
        return kept
    if plan.action == 'add':
        return kept+(plan.incoming,)
    if plan.action == 'replace':
        return (plan.incoming,)
    copy = replace(plan.incoming,profile_id=str(uuid4()),revision_id=str(uuid4()),
                   revision=1,parent_revision_id=None,ancestors=())
    return kept+(copy,)
