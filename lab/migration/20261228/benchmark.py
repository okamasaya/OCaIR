"""Linux standalone comparison. No image data written to disk."""
import contextlib
import io
import json
import platform
import statistics
import struct
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from verify import ROOT, engine, np, unpack, compare_predictions


def worker():
    f = sys.stdin.buffer

    def sample():
        return unpack((f.read(80).hex(), struct.unpack('>d', f.read(8))[0]))

    cases = []
    for _ in range(int.from_bytes(f.read(4), 'big')):
        query, refs = sample(), {}
        for _ in range(f.read(1)[0]):
            refs.setdefault(f.read(1).decode('ascii'), []).append(sample())
        cases.append((query, refs))

    def run():
        return [engine.predict(q, r) for q, r in cases]

    expected = run()
    print(''.join(expected))
    for _ in range(31):
        start = time.perf_counter_ns()
        result = run()
        ns = time.perf_counter_ns() - start
        if result != expected:
            raise ValueError('unstable prediction')
        print(ns)
    print(next(x.split()[1] for x in Path('/proc/self/status').read_text().splitlines()
               if x.startswith('VmHWM:')))


def payload(cases):
    data = bytearray(struct.pack('>I', len(cases)))

    def add(sample):
        mask, ratio = sample
        data.extend(bytes.fromhex(mask))
        data.extend(struct.pack('>d', ratio))

    for c in cases:
        add(c['input'])
        data.append(sum(len(v) for _, v in c['refs']))
        for key, samples in c['refs']:
            if len(key) != 1 or not key.isascii():
                raise ValueError(key)
            for s in samples:
                data.append(ord(key))
                add(s)
    return data


def measure(cases, exe):
    expected = ''.join(c['python']['decision'] for c in cases)
    data = payload(cases)
    for cmd in ([sys.executable, __file__, '--worker'], [exe]):
        lines = subprocess.check_output(cmd, input=data).decode().splitlines()
        if len(lines) != 33 or lines[0] != expected:
            raise ValueError('worker output differs from reference')
        ms = sorted(int(n)/1e6 for n in lines[1:-1])
        print(Path(cmd[0]).name, 'median_ms', statistics.median(ms),
              'p95_ms', ms[29], 'peak_KiB', lines[-1], flush=True)


def main():
    print(platform.platform(), platform.python_version(), np.__version__,
          subprocess.check_output(['rustc','--version'], text=True).strip())
    print(next(x for x in Path('/proc/cpuinfo').read_text().splitlines()
               if x.startswith('model name')))
    with tempfile.TemporaryDirectory() as tmp:
        exe, probe = Path(tmp)/'rust', Path(tmp)/'probe'
        for name, out in [('bench',exe), ('probe',probe)]:
            subprocess.run(['rustc','--edition=2021','-O', ROOT/f'src/{name}.rs',
                            '-o',out], check=True)
        cases = json.loads((ROOT/'baseline.json').read_bytes())
        compare_predictions(cases, probe)
        measure(cases, exe)
        if len(sys.argv) > 1:
            from real import evaluate
            with contextlib.redirect_stdout(io.StringIO()):
                cases = evaluate(Path(sys.argv[1]), True)
            compare_predictions(cases, probe)
            measure(cases, exe)


if __name__ == '__main__':
    if sys.argv[1:] == ['--worker']:
        worker()
    else:
        main()
