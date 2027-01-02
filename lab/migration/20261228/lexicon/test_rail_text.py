import unittest
from unittest.mock import patch
from .rail_text import clean, compare


class VisibleText(unittest.TestCase):
    def test_visible(self):
        self.assertEqual(clean('０７：０５ 頃…', True), '07:05頃')
        self.assertEqual(clean('Ａ〜Ｂ', False), 'A~B')
        self.assertEqual(clean('1.25...', True), '1.25')
        self.assertEqual(clean('線…', False), '線...')

    @patch('lexicon.rail_text.CONFIGS', ('jpn', 'jpn+eng'))
    @patch('lexicon.rail_text.batch', side_effect=[['A','C'], ['X','B'], ['1…','2'], ['1','2']])
    def test_paired(self, mock):
        reports = list(compare([(None,None,'A','1'), (None,None,'B','2')], '.'))
        self.assertEqual((reports[1]['gained'], reports[1]['lost']), (1,1))
        self.assertEqual(reports[2]['correct'], 2)

    def test_missing(self):
        with self.assertRaises(ValueError):
            list(compare([], '.'))
