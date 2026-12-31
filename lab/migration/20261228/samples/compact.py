"""Fixed-width OCR samples. Keep pixel arrays packed during transfer."""
import ctypes
from functools import cache
import os
from pathlib import Path
from struct import Struct
import numpy as np
from reference import engine
from samples.legacy import parse

HEADER = Struct('>cBd')
SIZE = HEADER.size + 80
LIMIT = SIZE * 496


def compress(raw, *, canonical=False):
    refs = parse(raw)
    if canonical and engine.encode(refs, 'text').encode() != raw:
        raise ValueError('noncanonical samples')
    return b''.join(HEADER.pack(label.encode(), int(type(r) is int), r)
                    + np.packbits(mask, bitorder='big').tobytes()
                    for label, items in refs.items() for mask, r in items)


def records(data):
    for i in range(0, len(data), SIZE):
        yield data[i:i+SIZE]


def validate_python(data):
    groups = {}
    last = None
    for record in records(data):
        label, integer, ratio = HEADER.unpack_from(record)
        if (not label.isalnum() or not 0 < ratio < 100000 or integer > 1
                or (integer and not ratio.is_integer())):
            raise ValueError('invalid sample')
        if label != last and label in groups:
            raise ValueError('split group')
        group = groups.setdefault(label, set())
        key = record[2:]
        if len(group) >= 8 or key in group:
            raise ValueError('duplicate or excess sample')
        group.add(key)
        last = label


@cache
def native():
    fn = ctypes.CDLL(str(Path(__file__).with_name('digloq_samples.so').resolve())).check_samples
    fn.argtypes = [ctypes.c_char_p, ctypes.c_size_t]
    fn.restype = ctypes.c_size_t
    return fn


def validate(data):
    if type(data) is not bytes or not 0 < len(data) <= LIMIT or len(data) % SIZE:
        raise ValueError('invalid sample size')
    if os.environ.get('DIGLOQ_SAMPLE_RUST') == '1':
        if native()(data, len(data)) != len(data)//SIZE:
            raise ValueError('invalid samples')
    else:
        validate_python(data)


def expand(data, labels=None):
    refs = {}
    for record in records(data):
        code, integer, ratio = HEADER.unpack_from(record)
        label = code.decode()
        if labels is None or label in labels:
            pixels = np.frombuffer(record, dtype=np.uint8, offset=HEADER.size)
            mask = np.unpackbits(pixels, bitorder='big').view(np.bool_)
            refs.setdefault(label, []).append((mask, int(ratio) if integer else ratio))
    return refs
