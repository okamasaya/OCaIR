import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import unittest
from unittest.mock import patch
from desktop.main import QApplication,Desktop,QImage,check_answer,core,sample,shape
from desktop.test_input_boundaries import strip


class AnswerCheck(unittest.TestCase):
    def setUp(self):
        self.app=QApplication.instance() or QApplication([])
        self.w=Desktop()
        self.addCleanup(self.w.close)
        self.w.switch(1)
        self.w.accept_image(sample('AB'))
        self.assertEqual(len(self.w.items),2)

    def test_invalid_never_reaches_registration(self):
        w=self.w
        with patch.object(core,'register') as register:
            for text,expected in [('', '入力 0'),('A','入力が少ない'),('ABC','字間'),
                                  ('ＡB','1文字目'),('A?','2文字目'),('A!','半角'),
                                  ('A B','空白'),('AB\n','改行'),(' AB','空白')]:
                with self.subTest(text=text):
                    w.result.setPlainText(text)
                    self.assertFalse(w.learn.isEnabled())
                    self.assertIn(expected,w.answer_status.text())
                    w.learn_now()
            register.assert_not_called()
        self.assertFalse(w.refs)
        self.assertIsNone(w.undo['text'])

    def test_correct_and_undo(self):
        w=self.w
        w.result.setPlainText('A')
        self.assertTrue(w.copy.isEnabled())
        self.assertTrue(w.save.isEnabled())
        w.result.insertPlainText('B')
        self.assertTrue(w.learn.isEnabled())
        self.assertIn('検出 2 ／ 入力 2',w.answer_status.text())
        w.result.setPlainText('AB')
        w.learn.click()
        self.assertEqual(list(w.refs),['A','B'])
        w.back.click()
        self.assertEqual(w.refs,{})

    def test_recrop_and_clear(self):
        w=self.w
        w.result.setPlainText('AB')
        for rgb in (strip(gap=0),strip(height=9)):
            h,width,_=rgb.shape
            w.accept_image(QImage(rgb.tobytes(),width,h,width*3,QImage.Format_RGB888).copy())
            w.result.setPlainText('AB')
            self.assertFalse(w.learn.isEnabled())
            if w.items:
                self.assertIn('検出 1 ／ 入力 2',w.answer_status.text())
            else:
                self.assertIn('高さ',w.note.text())
                self.assertTrue(w.answer_status.isHidden())
        w.clear()
        self.assertEqual(w.answer_status.text(),'')

    def test_other_modes(self):
        w=self.w
        w.clear()
        w.switch(2)
        w.accept_image(shape(0))
        w.result.setPlainText('白い丸')
        self.assertTrue(w.learn.isEnabled())
        self.assertTrue(w.answer_status.isHidden())
        w.learn.click()
        self.assertIn('白い丸',w.refs)
        w.clear()
        w.switch(0)
        w.result.setPlainText('日本語の文章')
        self.assertTrue(w.copy.isEnabled())
        self.assertTrue(w.answer_status.isHidden())

    def test_boundaries(self):
        self.assertTrue(check_answer('aZ0'*20+'99',62)[0])
        self.assertFalse(check_answer('A',0)[0])
