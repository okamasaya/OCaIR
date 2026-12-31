"""Experimental, memory-only envelope for validated legacy OCR samples."""
from dataclasses import dataclass, replace
from hashlib import sha256
import json
from uuid import UUID, uuid4
from samples.legacy import LAB_LIMIT, export_v2, parse, unique

FORMAT = 'digloq.lab.transfer-0'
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
    samples: str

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
        if not (isinstance(self.name,str) and self.name.strip() and self.name.isprintable()
                and len(self.name)<=48 and self.preprocessing in MODES):
            raise ValueError('invalid metadata')
        if not isinstance(self.samples,str) or len(self.samples)>LAB_LIMIT:
            raise ValueError('invalid samples')
        raw = self.samples.encode()
        if export_v2(parse(raw)) != raw:
            raise ValueError('noncanonical samples')

    def encode(self):
        body = dict(vars(self), format=FORMAT)
        return packed(dict(body, checksum=sha256(packed(body)).hexdigest()))

    def edit(self, data):
        samples = export_v2(parse(data)).decode()
        if self.samples == samples:
            return self
        return replace(self, samples=samples, revision=self.revision+1,
                       parent_revision_id=self.revision_id, revision_id=str(uuid4()))


def create(data, name, preprocessing='unknown'):
    return Version(str(uuid4()),str(uuid4()),1,None,name,preprocessing,
                   export_v2(parse(data)).decode())


def decode(raw):
    if not isinstance(raw,bytes) or len(raw)>MAX_BYTES:
        raise ValueError('invalid size')
    try:
        body = json.loads(raw.decode('utf8'),object_pairs_hook=unique)
        if type(body)!=dict:
            raise ValueError
        checksum = body.pop('checksum')
        if checksum != sha256(packed(body)).hexdigest() or body.pop('format')!=FORMAT:
            raise ValueError
        return Version(**body)
    except (TypeError,ValueError,KeyError,RecursionError,OverflowError):
        raise ValueError('invalid transfer') from None


def entries(v):
    if v is None:
        return set()
    return {(label,mask.tobytes(),ratio) for label,items in parse(v.samples.encode()).items()
            for mask,ratio in items}


@dataclass(frozen=True)
class Plan:
    current: Version | None
    incoming: Version
    dirty: bool
    action: str
    added: int
    removed: int


def preview(current, raw, *, dirty):
    incoming = decode(raw)
    if type(dirty)!=bool:
        raise ValueError('explicit editing state required')
    if current is None or incoming.profile_id != current.profile_id:
        action = 'add'
    elif current.revision_id == incoming.revision_id:
        if current != incoming:
            raise ValueError('conflicting revision')
        action = 'unchanged'
    elif dirty:
        action = 'copy_unsaved'
    elif incoming.preprocessing != current.preprocessing:
        action = 'copy_preprocessing'
    elif (incoming.parent_revision_id == current.revision_id and
          incoming.revision == current.revision+1):
        action = 'replace'
    else:
        action = 'copy_history'
    old = entries(current) if action != 'add' else set()
    new = entries(incoming)
    return Plan(current,incoming,dirty,action,len(new-old),len(old-new))


def apply(plan, current, *, dirty, confirm):
    """Return a new tuple of profiles. A cancelled or stale plan cannot replace data."""
    kept = () if current is None else (current,)
    if confirm is False:
        return kept
    if confirm is not True or plan != preview(current,plan.incoming.encode(),dirty=dirty):
        raise ValueError('review again')
    if plan.action == 'unchanged':
        return kept
    if plan.action == 'add':
        return kept+(plan.incoming,)
    if plan.action == 'replace':
        return (plan.incoming,)
    copy = replace(plan.incoming,profile_id=str(uuid4()),revision_id=str(uuid4()),
                   revision=1,parent_revision_id=None)
    return kept+(copy,)
