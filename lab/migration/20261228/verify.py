"""Compare Rust with unmodified Python, fail on the first bit difference."""
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import tempfile

import numpy as np
from reference import engine

ROOT = Path(__file__).resolve().parent


def frozen(path, digest):
    raw = (ROOT / path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError(f'Changed reference: {path}')
    return raw


def unpack(sample):
    mask, ratio = sample
    return np.unpackbits(np.frombuffer(bytes.fromhex(mask), np.uint8)).astype(bool), ratio


def bits(x):
    return struct.pack('>d', x).hex()


def compare(cases, exe):
    pairs = []
    for case in cases:
        query = case['input']
        expected = dict(case['python']['scores'])
        for key, samples in case['refs']:
            scores = []
            for i, ref in enumerate(samples):
                score = engine.rank(unpack(query), {key: [unpack(ref)]})[0][0]
                scores.append(score)
                line = f'{query[0]} {bits(query[1])} {ref[0]} {bits(ref[1])}'
                pairs.append((case['id'], key, i, line, bits(score)))
            if min(scores) != expected[key]:
                raise AssertionError((case['id'], key, 'Python changed'))
    data = ''.join(p[3]+'\n' for p in pairs)
    out = subprocess.run([exe], input=data, text=True, stdout=subprocess.PIPE, check=True)
    for (cid, key, idx, _, want), got in zip(pairs, out.stdout.splitlines(), strict=True):
        if want != got:
            raise AssertionError((cid, key, idx, want, got))
    print(f'{len(cases)} fixtures, {len(set(p[0] for p in pairs))} non-empty, '
          f'{len(pairs)} pairs: all f64 bits equal', flush=True)


def compare_predictions(cases, exe):
    from compare import python, reason
    from collections import Counter
    lines, expected = [], []
    counts = Counter()
    for case in cases:
        p = python(case)
        p['reason'] = reason(p['scores'])
        if p != case['python']:
            raise AssertionError((case['id'], 'Python prediction changed'))
        counts[p['reason']] += 1
        mask, ratio = case['input']
        fields = ['rank', mask, bits(ratio)]
        for key, samples in case['refs']:
            for m, r in samples:
                fields.extend([key, m, bits(r)])
        lines.append(' '.join(fields))
        result = [p['decision'], p['reason']]
        for key, d in p['scores']:
            result.extend([key, bits(d)])
        expected.append(' '.join(result))
    out = subprocess.run([exe], input='\n'.join(lines)+'\n', text=True,
                         stdout=subprocess.PIPE, check=True)
    for c, want, got in zip(cases, expected, out.stdout.splitlines(), strict=True):
        if want != got:
            raise AssertionError((c['id'], want, got))
    print(f'{len(cases)} rankings, decisions and reasons equal: {dict(counts)}', flush=True)


if __name__ == '__main__':
    cases = json.loads(frozen('baseline.json', 'e88f84cefbe6be28b0f65f6f45c1e28adce4265246c0c8e872b933947e8b35de'))
    frozen('reference/engine.py', 'e7d899d2616f14a68052fd7c70673c64072d65f0fa9274a549c2cd243f338222')
    subprocess.run(['rustc', '--version'], check=True)
    with tempfile.TemporaryDirectory() as tmp:
        exe = Path(tmp) / ('probe.exe' if os.name == 'nt' else 'probe')
        def build(src, *flags):
            subprocess.run(['rustc', '--edition=2021', str(ROOT/'src'/src), *flags, '-o', exe], check=True)
        build('distance.rs', '--test')
        subprocess.run([exe], check=True)
        for level in ('0', '3'):
            print('opt-level='+level, flush=True)
            build('probe.rs', '-C', 'opt-level='+level)
            compare(cases, exe)
            compare_predictions(cases, exe)
