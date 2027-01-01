"""Display synthetic handoff decisions without writing any data."""
from samples.transfer import create, preview
from samples.test_transfer import dataset


def main():
    pc = create(dataset(1),'Demo')
    v2 = pc.edit(dataset(2))
    phone = v2.edit(dataset(3)).edit(dataset(4))
    for local,incoming,dirty in [(pc,phone,False),(pc,phone,True),
                                 (v2.edit(dataset(5)),phone,False),(phone,pc,False)]:
        p = preview(local,incoming.encode(),dirty=dirty)
        print(f'手元 v{local.revision} / 受信 v{incoming.revision} / '
              f'共通 v{p.common_revision} / {p.relation} / {p.action}')


if __name__=='__main__':
    main()
