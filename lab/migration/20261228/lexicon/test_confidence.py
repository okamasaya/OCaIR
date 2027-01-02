import unittest
from unittest.mock import patch

from PIL import Image

from .confidence import observe, parse_tsv, report


def line(level, page, score=-1, text=''):
    return '\t'.join(map(str, [level, page, *([0]*8), score, text]))


class Confidence(unittest.TestCase):
    def test_minimum_and_empty(self):
        data = '\n'.join(['header', line(1,1), line(5,1,93,'AB'), line(5,1,12.5,'0'),
                           line(1,2)])
        self.assertEqual(parse_tsv(data, 2), [('AB0',12.5), ('',-1)])

    def test_bad_pages(self):
        for record in (line(1,2), line(1,1), line(5,1,'nan','abc'), 'bad'):
            with self.assertRaises(ValueError):
                parse_tsv('header\n'+line(1,1)+'\n'+record, 1)
        with self.assertRaises(ValueError):
            parse_tsv('header', 1)

    def test_tied_scores_do_not_use_label_order(self):
        data = [dict(wrong=i==0, confidence=10, changed=i==1) for i in range(5)]
        r = report(data)
        self.assertEqual(r, report(reversed(data)))
        self.assertEqual(r['confidence']['caught'], .2)
        self.assertEqual(r['change_first']['caught'], 0)
        self.assertEqual(r['budget'], 1)

    def test_stable_errors(self):
        data = [dict(wrong=i<2, confidence=i, changed=i==1) for i in range(6)]
        r = report(data)
        self.assertEqual(r['budget'], 2)
        self.assertEqual(r['confidence']['stable_caught'], 1)
        self.assertEqual(r['change_only']['caught'], 1.2)

    @patch('lexicon.confidence.read', return_value=[('ABC', 88)])
    @patch('lexicon.confidence.batch', return_value=['XYZ'])
    def test_mismatch(self, mock, read):
        with self.assertRaises(ValueError):
            list(observe([(Image.new('RGB',(8,5)),'ABC')], 'equipment', '.'))

    @patch('lexicon.confidence.read', return_value=[('表示', 31)])
    @patch('lexicon.confidence.batch', side_effect=[['表示'], ['表示'], ['表記'], ['表示']])
    def test_any_margin(self, mock, read):
        rows = [(Image.new('RGB', (8, 5)), '表示')]
        self.assertEqual(list(observe(rows, 'line', '.', margins=(2,4,8))),
                         [dict(wrong=False, confidence=31, changed=True)])
