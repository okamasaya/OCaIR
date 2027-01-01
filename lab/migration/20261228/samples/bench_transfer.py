"""Run each implementation in a fresh Linux process with synthetic samples."""
from dataclasses import replace
from statistics import median
from time import perf_counter
from uuid import uuid4
import tracemalloc
from samples.test_transfer import dataset


def run(api):
    current = api.create(dataset(495), 'A')
    ids = tuple(str(uuid4()) for _ in range(99)) + (current.revision_id,)
    raw = replace(current.edit(dataset(496)), revision=101, ancestors=ids,
                  parent_revision_id=ids[0]).encode()
    times = []
    for _ in range(5):
        start = perf_counter()
        plan = api.preview(current, raw, dirty=False)
        times.append(perf_counter()-start)
        assert (plan.action, plan.added, plan.removed) == ('replace', 1, 0)
    tracemalloc.start()
    api.preview(current, raw, dirty=False)
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    print(f'{len(raw)} bytes, median {median(times)*1000:.3f} ms, Python peak {peak} bytes')


if __name__ == '__main__':
    from samples import transfer
    run(transfer)
