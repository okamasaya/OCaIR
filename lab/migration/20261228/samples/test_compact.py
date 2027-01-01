from dataclasses import replace
from hashlib import sha256
import json
import struct
import unittest
from unittest.mock import patch
from samples import compact, transfer
from samples.test_transfer import dataset


def signed(body):
    return transfer.packed(dict(body, checksum=sha256(transfer.packed(body)).hexdigest()))


class Compact(unittest.TestCase):
    def test_limit_and_lazy(self):
        raw = dataset(496)
        v = transfer.create(raw, 'A')
        self.assertEqual(len(v.samples), 496*90)
        self.assertEqual(v.legacy_bytes(), raw)
        self.assertEqual(list(v.references({'X'})), ['X'])
        with patch.object(compact, 'expand', side_effect=AssertionError), \
             patch.object(compact, 'parse', side_effect=AssertionError):
            p = transfer.preview(None, v.encode(), dirty=False)
            self.assertEqual(transfer.apply(p, None, dirty=False, confirm=True), (v,))
        with self.assertRaises(ValueError):
            replace(v, samples=v.samples + v.samples[:90])

    def test_previous(self):
        raw = dataset(2).replace(b'1.0', b'1')
        v = transfer.create(raw, 'A').edit(raw.replace(b'1.1', b'2'))
        body = dict(vars(v), format=transfer.PREVIOUS, samples=v.legacy_bytes().decode())
        self.assertEqual(transfer.decode(signed(body)), v)
        body['samples'] += ' '
        with self.assertRaises(ValueError):
            transfer.decode(signed(body))

    def test_reject(self):
        v = transfer.create(dataset(9), 'A')
        a = v.samples[:90]
        b = v.samples[-90:]
        for bad in (b'', a[:-1], a+a, a+b+v.samples[90:180],
                    a+b'0\x01'+a[2:], b'!'+a[1:], b'0\x02'+a[2:],
                    v.samples[:-90]+b'0\x00'+struct.pack('>d', 8)+a[10:],
                    b'0\x01'+struct.pack('>d', 1.5)+a[10:],
                    *(a[:2]+struct.pack('>d', r)+a[10:] for r in
                      (0, -1, 100000, float('nan'), float('inf')))):
            with self.assertRaises(ValueError):
                replace(v, samples=bad)
        body = json.loads(v.encode())
        del body['checksum']
        body['samples'] += '!'
        with self.assertRaises(ValueError):
            transfer.decode(signed(body))
