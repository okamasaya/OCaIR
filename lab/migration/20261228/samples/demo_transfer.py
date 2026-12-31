"""Run a deterministic conflict scenario with synthetic samples in memory."""
from samples.test_transfer import dataset
from samples.transfer import create, preview, apply, entries, decode


def main():
    base = create(dataset(100),'Demo','desktop-floor-1')
    pc = base.edit(dataset(120))
    phone = decode(base.encode()).edit(dataset(110,offset=2))
    for current,dirty in [(base,False),(base,True),(pc,False),(phone,False)]:
        plan = preview(current,phone.encode(),dirty=dirty)
        kept = apply(plan,current,dirty=dirty,confirm=True)
        print(f'{plan.action}: local={len(entries(current))}, incoming={len(entries(phone))}, '
              f'incoming_only={plan.added}, local_only={plan.removed}, '
              f'result={[len(entries(v)) for v in kept]}')


if __name__=='__main__':
    main()
