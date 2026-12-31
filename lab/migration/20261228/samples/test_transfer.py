from dataclasses import replace
import string
import unittest
from reference import engine
from samples.legacy import parse
from samples.test_legacy import doc, sample
from samples.transfer import MAX_BYTES, create, preview, apply, decode, entries


def dataset(count, offset=0):
    groups = {}
    for i in range(count):
        label = (string.digits+string.ascii_letters)[i//8]
        item = sample(i%8)
        if i>=100:
            item["ratio"] += offset
        start = (i//8 * 37) % 620
        item["mask"][start:start+20] = [True]*20
        groups.setdefault(label,[]).append(item)
    return doc(list(groups.items()))


class Transfer(unittest.TestCase):
    def setUp(self):
        self.base = create(dataset(2),'運行情報','desktop-floor-1')
        self.next = self.base.edit(dataset(3))

    def receive(self, local, remote, action, dirty=False, confirm=True):
        p = preview(local,remote.encode(),dirty=dirty)
        self.assertEqual(p.action,action)
        return apply(p,local,dirty=dirty,confirm=confirm)

    def test_round_trip(self):
        pc = self.base
        phone, = self.receive(None, pc, 'add')
        self.assertEqual(pc,phone)
        self.assertIs(phone.edit(dataset(2)),phone)
        edited = phone.edit(dataset(10))
        self.assertEqual(edited.parent_revision_id,pc.revision_id)
        returned, = self.receive(pc,edited,'replace')
        self.assertEqual(edited.encode(),returned.encode())
        self.assertEqual(self.receive(returned,edited,'unchanged'),(returned,))
        refs = parse(returned.legacy_bytes())
        self.assertEqual(list(refs),['0','1'])
        self.assertEqual(engine.classify([refs['0'][0],refs['1'][0]],refs),'01')

    def test_same_name_different_profiles(self):
        other = create(dataset(3), self.base.name)
        self.assertEqual(self.receive(self.base,other,'add'),(self.base,other))

    def test_branch_100_120_110(self):
        root = create(dataset(100),'A')
        pc = root.edit(dataset(120))
        mobile = root.edit(dataset(110,offset=2))
        p = preview(pc,mobile.encode(),dirty=False)
        self.assertEqual((p.added,p.removed),(10,20))
        kept,copy = self.receive(pc,mobile,'copy_history')
        self.assertIs(kept,pc)
        self.assertNotEqual(copy.profile_id,pc.profile_id)
        self.assertEqual((len(entries(kept)),len(entries(copy))),(120,110))
        self.assertEqual((copy.revision,copy.parent_revision_id),(1,None))

    def test_dirty_old_and_skipped(self):
        self.receive(self.base,self.next,'copy_unsaved',dirty=True)
        self.receive(self.next,self.base,'copy_history')
        self.receive(self.base,self.next.edit(dataset(4)),'replace')
        self.receive(self.base,replace(self.next,preprocessing='studio-midpoint-1'),
                     'copy_preprocessing')

    def test_cancel_and_stale(self):
        self.assertEqual(self.receive(self.base,self.next,'replace',confirm=False),(self.base,))
        p = preview(self.base,self.next.encode(),dirty=False)
        for local,dirty in [(self.base,True),(self.next,False)]:
            with self.assertRaises(ValueError):
                apply(p,local,dirty=dirty,confirm=True)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            preview(self.base,replace(self.base,name='別名').encode(),dirty=False)
        raw = self.next.encode()
        for data in [raw[:-1],raw.replace(b'floor',b'other'),b'[]',b'{'*2000,
                     b' '* (MAX_BYTES+1),raw.replace(b'"revision":',b'"revision":1,"revision":')]:
            with self.assertRaises(ValueError):
                decode(data)
        for change in [dict(revision=True),dict(revision_id='abc'),dict(preprocessing='auto'),
                       dict(parent_revision_id=self.next.revision_id),dict(samples='{}')]:
            with self.assertRaises(ValueError):
                replace(self.next,**change)

    def test_legacy(self):
        v = create(doc([['0',sample()]],1),'旧版')
        self.assertEqual(v.preprocessing,'unknown')
        self.assertEqual(decode(v.encode()),v)
