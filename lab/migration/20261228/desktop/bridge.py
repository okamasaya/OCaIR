import ctypes as ct
import struct
import sys
from functools import lru_cache
from pathlib import Path
import numpy as np
from reference import engine

LIB = Path(__file__).resolve().with_name('digloq_v1' + {
    'win32': '.dll', 'darwin': '.dylib'}.get(sys.platform, '.so'))


@lru_cache(maxsize=1)
def load():
    fn = ct.CDLL(str(LIB)).digloq_v1
    fn.argtypes = [ct.c_char_p, ct.c_size_t, ct.c_size_t, ct.c_void_p, ct.c_size_t]
    fn.restype = ct.c_size_t
    return fn


def encode(item):
    mask, ratio = item
    if mask.shape != (640,) or mask.dtype != np.bool_:
        raise ValueError('invalid glyph')
    return np.packbits(mask).tobytes() + struct.pack('<d', ratio)


def native(items, refs):
    if not 1 <= len(items) <= 62 or len(refs) > 62:
        raise ValueError('invalid count')
    data = bytearray(b''.join(map(encode, items)))
    nr = 0
    for key, samples in refs.items():
        engine.check_label(key, 'text')
        if not 1 <= len(samples) <= 8:
            raise ValueError('invalid references')
        for s in samples:
            data.append(ord(key))
            data.extend(encode(s))
            nr += 1
    stride = 1 + len(refs)*9
    size = stride * len(items)
    result = ct.create_string_buffer(size)
    if load()(bytes(data), len(items), nr, result, size) != size:
        raise ValueError('invalid response')
    raw = result.raw
    output = raw[::stride].decode('ascii')
    scores = [[(d, chr(k)) for k, d in struct.iter_unpack('<Bd', raw[i+1:i+stride])]
              for i in range(0, size, stride)]
    return output, scores


def evaluate(items, refs, use_rust):
    if use_rust and items:
        try:
            return (*native(items, refs), 'Rust')
        except (OSError, AttributeError, ValueError):
            backend = 'Rust利用不可 → Python'
    else:
        backend = 'Python'
    return engine.classify(items, refs), [engine.rank(i, refs) for i in items], backend
