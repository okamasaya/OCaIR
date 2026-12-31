import unittest
from dataclasses import replace
from uuid import uuid4
from hashlib import sha256
from samples.transfer import create, decode, preview, apply, packed, LEGACY
from samples.test_transfer import dataset


def legacy(v):
    payload = dict(vars(v),format=LEGACY,samples=v.legacy_bytes().decode())
    del payload['ancestors']
    return packed(dict(payload,checksum=sha256(packed(payload)).hexdigest()))


class History(unittest.TestCase):
    def setUp(self):
        self.pc = create(dataset(1),'PC')
        self.v2 = self.pc.edit(dataset(2))
        self.phone = self.v2.edit(dataset(3)).edit(dataset(4))

    def test_three_edits(self):
        plan = preview(self.pc,self.phone.encode(),dirty=False)
        self.assertEqual((plan.action,plan.relation,plan.common_revision),
                         ('replace','descendant',1))
        self.assertEqual(apply(plan,self.pc,dirty=False,confirm=False),(self.pc,))
        self.assertEqual(apply(plan,self.pc,dirty=False,confirm=True),(self.phone,))
        self.assertEqual(preview(self.pc,self.phone.encode(),dirty=True).action,'copy_unsaved')
        self.assertEqual(preview(self.phone,self.pc.encode(),dirty=False).relation,'older')

    def test_divergence(self):
        pc = self.v2.edit(dataset(5))
        plan = preview(pc,self.phone.encode(),dirty=False)
        self.assertEqual((plan.relation,plan.common_revision),('branch',2))
        kept,copy = apply(plan,pc,dirty=False,confirm=True)
        self.assertEqual(kept,pc)
        self.assertEqual(copy.ancestors,())
        self.assertEqual(copy.samples,self.phone.samples)

    def test_old_format(self):
        old = decode(legacy(self.phone))
        self.assertEqual(old.ancestors,(self.phone.parent_revision_id,))
        p = preview(self.pc,legacy(self.phone),dirty=False)
        self.assertEqual((p.relation,p.action),('unknown','copy_history'))

    def test_limit(self):
        v = self.pc
        for i in range(100):
            v = v.edit(dataset(2-i%2))
        self.assertEqual(preview(self.pc,v.encode(),dirty=False).action,'replace')
        v = v.edit(dataset(2))
        self.assertEqual(len(v.ancestors),100)
        self.assertEqual(preview(self.pc,v.encode(),dirty=False).action,'copy_history')

    def test_corruption(self):
        a,b,c = self.phone.ancestors
        for ids in [(a,a,c),(a,self.phone.revision_id),(b,c),(),(a,b,c,str(uuid4()))]:
            with self.assertRaises(ValueError):
                replace(self.phone,ancestors=ids)
        for ids in [(a,b,str(uuid4())),(a,c)]:
            invalid = replace(self.phone,ancestors=ids)
            with self.assertRaises(ValueError):
                preview(self.v2,invalid.encode(),dirty=False)
