import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from PySide6.QtCore import Qt
from desktop.main import Desktop, QApplication, QFileDialog, QMessageBox
from desktop.merge import Selection
from samples import transfer
from samples.merge import candidates, merge
from samples.test_legacy import doc, sample


def data(*numbers):
    items=[]
    for number in numbers:
        value=sample(number)
        for y in range(6,26):
            value['mask'][y*20+number+4]=True
        items.append(value)
    return doc([['A',items]])


def example():
    base=transfer.create(data(0,1,2,3,4),'英文','desktop-floor-1')
    local=base.edit(data(0,1,2,3,4,5,6))
    remote=replace(base.edit(data(0,1,2,3,4,5,7,8)),preprocessing='unknown')
    return base,local,remote


class MergeTest(unittest.TestCase):
    def setUp(self):
        self.app=QApplication.instance() or QApplication([])
        self.base,self.local,self.remote=example()
        self.rows=candidates(self.local,self.remote,self.base)

    def test_selected_only(self):
        self.assertEqual(len(self.rows),2)
        merged=merge(self.local,self.remote,self.base,self.rows[:1])
        self.assertEqual(merged.legacy_bytes(),data(*range(8)))
        self.assertEqual(merged.preprocessing,'unknown')
        self.assertEqual(merged.parent_revision_id,self.local.revision_id)
        self.assertEqual(transfer.decode(merged.encode()),merged)
        self.assertEqual(candidates(merged,self.remote,self.base),self.rows[1:])

    def test_invalid(self):
        for selection in ([],self.rows,[b'invalid']):
            with self.assertRaises(ValueError):
                merge(self.local,self.remote,self.base,selection)
        for sides in [(self.local,self.remote,example()[0]),
                      (self.local,self.base.edit(data(1,7)),self.base),
                      (self.base.edit(data(1,7)),self.remote,self.base),
                      (self.local,self.local,self.base)]:
            with self.assertRaises(ValueError):
                candidates(*sides)

    def test_capacity(self):
        plan=transfer.preview(self.local,self.remote.encode(),dirty=False)
        dialog=Selection(None,plan,self.rows)
        self.assertFalse(dialog.save.isEnabled())
        dialog.listing.item(0).setCheckState(Qt.Checked)
        self.assertTrue(dialog.save.isEnabled())
        dialog.listing.item(1).setCheckState(Qt.Checked)
        self.assertFalse(dialog.save.isEnabled())
        dialog.close()

    def test_manual_save(self):
        w=Desktop()
        self.addCleanup(w.close)
        w.switch(1)
        w.activate_version(self.local)
        w.result.setPlainText('編集中')
        with TemporaryDirectory() as tmp:
            base,remote,out=[Path(tmp)/s for s in ('base.json','remote.json','merged.json')]
            base.write_bytes(self.base.encode())
            remote.write_bytes(self.remote.encode())
            with patch.object(QFileDialog,'getOpenFileName',side_effect=[(str(remote),''),(str(base),'')]*3), \
                 patch.object(QMessageBox,'exec',return_value=QMessageBox.Apply), \
                 patch.object(Selection,'exec',side_effect=[0,1,1]), \
                 patch.object(Selection,'selected',return_value=self.rows[:1]), \
                 patch.object(QFileDialog,'getSaveFileName',side_effect=[(str(base),''),(str(out),'')]):
                w.load_history()
                self.assertFalse(out.exists())
                w.load_history()
                self.assertEqual(base.read_bytes(),self.base.encode())
                w.load_history()
                self.assertEqual(transfer.decode(out.read_bytes()).legacy_bytes(),data(*range(8)))
                self.assertEqual(w.version,self.local)
                self.assertEqual(w.result.toPlainText(),'編集中')
