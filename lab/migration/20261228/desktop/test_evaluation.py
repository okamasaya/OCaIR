import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from PySide6.QtWidgets import QApplication, QFileDialog
from PySide6.QtCore import Qt
from samples import transfer
from samples.merge import candidates, merge
from samples.test_legacy import doc
from desktop.evaluation import evaluate
from desktop.merge import Selection


def data(a,b):
    def item(r):
        return dict(mask=[100<=i<200 for i in range(640)],ratio=r)
    return doc([['A',list(map(item,a))],['B',list(map(item,b))]])


def example():
    base=transfer.create(data([1.0],[2.0]),'判定比較','desktop-floor-1')
    pc=base.edit(data([1.0],[2.0,2.1]))
    phone=base.edit(data([1.0,1.75],[2.0]))
    test=transfer.create(data([1.0,1.1,1.65,1.75],[1.8,2.01]),'検証用','desktop-floor-1')
    return base,pc,phone,test


class Evaluation(unittest.TestCase):
    def setUp(self):
        self.base,self.pc,self.phone,self.test=example()
        self.plan=transfer.preview(self.pc,self.phone.encode(),dirty=False)
        self.rows=candidates(self.pc,self.phone,self.base)

    def test_pair(self):
        args=self.plan,self.rows,self.test.encode()
        report=list(evaluate(*args))[-1]
        self.assertEqual(report.excluded,2)
        self.assertEqual(report.rows,(('A','A','A'),('A','B','A'),('B','B','A'),('B','B','B')))
        self.assertIn('正解から外れた見本 1件',report.summary())
        self.assertEqual(list(evaluate(*args,True))[-1].rows,report.rows)
        result=merge(self.pc,self.phone,self.base,self.rows)
        self.assertEqual(result.legacy_bytes(),data([1.0,1.75],[2.0,2.1]))

    def test_exclusions(self):
        for raw in (self.pc.encode(),self.phone.encode(),b'{}',
                    transfer.create(data([1.2],[1.2]),'矛盾').encode()):
            with self.assertRaises(ValueError):
                list(evaluate(self.plan,self.rows,raw))
        validation=transfer.create(data([1.5],[1.9]),'保留')
        report=list(evaluate(self.plan,self.rows,validation.encode()))[-1]
        self.assertIn(('A','?','A'),report.rows)
        self.assertIn('保留 1',report.summary())

    def test_refresh(self):
        app=QApplication.instance() or QApplication([])
        window=Selection(None,self.plan,self.rows)
        with TemporaryDirectory() as d:
            path=Path(d)/'test.json'
            path.write_bytes(self.test.encode())
            with patch.object(QFileDialog,'getOpenFileName',return_value=(str(path),'')):
                item=window.listing.item(0)
                item.setCheckState(Qt.Checked)
                window.compare()
                self.assertFalse(window.save.isEnabled())
                while window.job is not None:
                    window.advance()
                self.assertIn('正解 3/4',window.report.toPlainText())
                self.assertTrue(window.save.isEnabled())
                item.setCheckState(Qt.Unchecked)
                self.assertFalse(window.report.toPlainText())
                item.setCheckState(Qt.Checked)
                window.compare()
                item.setCheckState(Qt.Unchecked)
                self.assertIsNone(window.job)
                self.assertFalse(window.timer.isActive())
        window.close()

    def test_evidence_and_control(self):
        # Keep the failure visible even though overall accuracy stays constant.
        for rust in [False,True]:
            report=list(evaluate(self.plan,self.rows,self.test.encode(),rust))[-1]
            self.assertIn('#5 正解 B',report.details())
            self.assertIn('A 0.017500、B 0.070000、差 0.052500',report.details())
            control=list(evaluate(self.plan,[],self.test.encode(),rust))[-1]
            self.assertTrue(all(a==b for _,a,b in control.rows))
            self.assertIn('#3 正解 A',control.details())
            self.assertNotIn('#5 正解 B',control.details())

    def test_hold_reasons(self):
        from desktop.evaluation import decision
        self.assertIn('近接',decision('?',[(.1,'A'),(.12,'B')]))
        self.assertIn('超過',decision('?',[(.15,'A'),(.25,'B')]))
        self.assertIn('不足',decision('?',[(0,'A')]))

    def test_conflict_even_when_excluded(self):
        raw = transfer.create(data([1.0,1.1],[1.0]),'検証').encode()
        with self.assertRaisesRegex(ValueError, '#1（A）と #3（B）'):
            list(evaluate(self.plan,self.rows,raw))

    def test_rounding_at_decision_limits(self):
        from math import nextafter
        from desktop.evaluation import decision, distance_text
        for limit in (.14,.035):
            for value in (nextafter(limit,0),limit,nextafter(limit,1)):
                self.assertEqual(float(distance_text(value,limit)),value)
        text = decision('?',[(.14000001,'A'),(.175,'B')])
        self.assertIn('0.14000001',text)
        self.assertNotIn('差 0.035000',text)

    def test_reselect_cancel_error_and_recovery(self):
        app=QApplication.instance() or QApplication([])
        w=Selection(None,self.plan,self.rows)
        self.addCleanup(w.close)
        item=w.listing.item(0)
        item.setCheckState(Qt.Checked)
        with TemporaryDirectory() as d:
            def choose(name,content):
                path=Path(d)/name
                if content is not None:
                    path.write_bytes(content)
                with patch.object(QFileDialog,'getOpenFileName',return_value=(str(path),'')):
                    w.compare()
                while w.job:
                    w.advance()
                self.assertEqual(w.source.text(),'検証用ファイル：'+name)
                self.assertTrue(w.check.isEnabled())
                return w.report.toPlainText()
            good=self.test.encode()
            previous=choose('one.json',good)
            self.assertIn('正解 3/4',previous)
            with patch.object(QFileDialog,'getOpenFileName',return_value=('', '')):
                w.compare()
            self.assertEqual(w.report.toPlainText(),previous)
            self.assertIn('one.json',w.source.text())
            for name,raw,reason in [
                ('missing.json',None,'開けません'),
                ('empty.json',b'  ','空です'),
                ('old.json',self.test.legacy_bytes(),'履歴なし'),
                ('broken.json',good[:-1],'末尾'),
                ('large.json',b'x'*(transfer.MAX_BYTES+1),'バイトまで'),
                ('other.json',b'{}','対応する'),
                ('changed.json',good.replace('検証用'.encode(),b'X'),'チェックサム')]:
                message=choose(name,raw)
                self.assertIn(reason,message)
                self.assertNotIn('正解 3/4',message)
            self.assertEqual(choose('two.json',good),previous)
            item.setCheckState(Qt.Unchecked)
            self.assertFalse(w.source.text())
            self.assertFalse(w.report.toPlainText())

    def test_different_labels_across_sets(self):
        raw = transfer.create(data([1.1],[1.0]),'検証').encode()
        report=list(evaluate(self.plan, self.rows, raw))[-1]
        self.assertEqual((report.excluded,len(report.rows)),(1,1))
        self.assertIn('検証 #2（B）',report.summary())
        self.assertIn('手元 A',report.summary())
        self.assertIn('受信 A',report.summary())
        all_overlap=transfer.create(data([2.0],[1.75]),'全件重複').encode()
        with self.assertRaisesRegex(ValueError,'要確認.*評価できる見本はありません'):
            list(evaluate(self.plan,self.rows,all_overlap))
