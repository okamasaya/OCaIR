import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from desktop.main import Desktop, QApplication, QFileDialog, QMessageBox
from desktop.history import QInputDialog
from samples import transfer
from samples.test_transfer import dataset


class DesktopHistory(unittest.TestCase):
    def setUp(self):
        self.app = QApplication.instance() or QApplication([])
        self.w = Desktop()
        self.w.switch(1)
        self.addCleanup(self.w.close)
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.file = Path(tmp.name)/'input.json'
        self.out = Path(tmp.name)/'output.json'
        self.enterContext(patch.object(QFileDialog, 'getOpenFileName', return_value=(str(self.file), '')))
        self.save = self.enterContext(patch.object(QFileDialog, 'getSaveFileName', return_value=(str(self.out), '')))
        self.ask = self.enterContext(patch.object(QMessageBox, 'exec', return_value=QMessageBox.Yes))
        self.base = transfer.create(dataset(2), '見本', 'desktop-floor-1')
        self.file.write_bytes(self.base.encode())

    def test_cancel_invalid_replace(self):
        w = self.w
        w.load_history()
        incoming = self.base.edit(dataset(3))
        w.result.setPlainText('修正中')
        self.ask.return_value = QMessageBox.No
        for data in (b'{}', incoming.encode()):
            self.file.write_bytes(data)
            w.load_history()
            self.assertEqual(w.result.toPlainText(), '修正中')
            self.assertEqual(w.version, self.base)
        self.ask.return_value = QMessageBox.Yes
        w.load_history()
        self.assertEqual(w.version, incoming)
        self.assertEqual(len(w.refs['0']), 3)
        self.assertFalse(self.out.exists())

    def test_dirty_copy_and_undo(self):
        w = self.w
        w.load_history()
        w.replace(self.base.edit(dataset(4)).references())
        incoming = self.base.edit(dataset(3))
        self.file.write_bytes(incoming.encode())
        w.load_history()
        copy = transfer.decode(self.out.read_bytes())
        self.assertNotEqual(copy.profile_id, self.base.profile_id)
        self.assertEqual(copy.samples, incoming.samples)
        self.assertEqual(len(w.refs['0']), 4)
        w.revert()
        self.assertFalse(w.history_dirty())

    def test_explicit_save(self):
        w = self.w
        w.replace(self.base.references())
        with patch.object(QInputDialog, 'getText', return_value=('テスト', True)):
            w.save_history()
        old = transfer.decode(self.out.read_bytes())
        self.assertEqual(w.version, old)
        w.replace(self.base.edit(dataset(3)).references())
        with patch.object(QFileDialog, 'getSaveFileName', return_value=('', '')):
            w.save_history()
        self.assertEqual(w.version, old)
        w.save_history()
        self.assertEqual(transfer.decode(self.out.read_bytes()).parent_revision_id, old.revision_id)
        w.practice()
        self.assertTrue(w.history_bar.isHidden())

    def test_returned_window(self):
        from dataclasses import replace
        from desktop.history import History, differences
        from PySide6.QtCore import QCoreApplication, QEvent
        w = self.w
        w.load_history()
        incoming = replace(self.base.edit(dataset(3)), preprocessing='unknown')
        self.file.write_bytes(incoming.encode())
        plan = transfer.preview(self.base, incoming.encode(), dirty=False)
        self.assertEqual(differences(plan), '受信のみ：0 × 1')
        w.replace(self.base.edit(dataset(5)).references())
        w.result.setPlainText('修正途中')
        undo = w.undo['text']
        self.ask.return_value = QMessageBox.Open
        w.load_history()
        other, = History._received.values()
        self.assertEqual(w.version, self.base)
        self.assertTrue(w.history_dirty())
        self.assertIs(w.undo['text'], undo)
        self.assertEqual(w.result.toPlainText(), '修正途中')
        self.assertFalse(self.out.exists())
        self.assertEqual(other.version, incoming)
        self.assertFalse(other.history_dirty())
        self.assertIsNone(other.undo['text'])
        w.close()
        self.assertTrue(other.isVisible())
        other.replace(self.base.edit(dataset(4)).references())
        other.save_history()
        saved = transfer.decode(self.out.read_bytes())
        self.assertEqual(saved.parent_revision_id, incoming.revision_id)
        self.assertEqual(saved.profile_id, incoming.profile_id)
        other.close()
        QCoreApplication.sendPostedEvents(None, QEvent.DeferredDelete)
        self.assertFalse(History._received)

    def test_no_separate_for_removal_or_fork(self):
        from desktop.history import History
        self.w.load_history()
        self.ask.return_value = QMessageBox.Open
        self.w.activate_version(self.base.edit(dataset(3)))
        current = self.w.version
        for v in (current.edit(dataset(1)), self.base.edit(dataset(4))):
            self.file.write_bytes(v.encode())
            self.w.load_history()
            self.assertFalse(History._received)
            self.assertEqual(self.w.version, current)
