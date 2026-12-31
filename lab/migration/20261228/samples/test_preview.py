import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from samples.preview import Preview, QApplication, QFileDialog, QMessageBox
from samples.test_legacy import sample, doc
from samples.legacy import parse


class ImportTest(unittest.TestCase):
    def test_transaction(self):
        app = QApplication.instance() or QApplication([])
        w = Preview()
        w.switch(1)
        old = w.models['text'] = parse(doc([['A',[sample()]]]))
        history = w.undo['text'] = {}
        w.result.setPlainText('修正途中')
        good = doc([['B',sample()]],1)
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/'model.json'
            with patch.object(QFileDialog,'getOpenFileName',return_value=(str(path),'')), \
                 patch.object(QMessageBox,'question',return_value=QMessageBox.No) as ask:
                for payload in (good[:-1],good.replace(b'"ratio"',b'"ratio":4,"ratio"'),good):
                    path.write_bytes(payload)
                    w.load_model()
                    self.assertIs(w.refs,old)
                    self.assertIs(w.undo['text'],history)
                    self.assertEqual(w.result.toPlainText(),'修正途中')
                self.assertEqual(ask.call_count,1)
                ask.return_value=QMessageBox.Yes
                w.load_model()
                self.assertEqual(list(w.refs),['B'])
                self.assertIsNone(w.undo['text'])
                self.assertEqual(path.read_bytes(),good)
        w.close()
