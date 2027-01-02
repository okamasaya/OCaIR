import unittest
from unittest.mock import patch
from PIL import Image
from .rail_languages import measure, summarize


class RailLanguages(unittest.TestCase):
    def test_weight_and_tradeoffs(self):
        cells = [('平常運転', None, {'A': 10, 'B': 1}),
                 ('列車遅延', None, {'B': 2})]
        results = summarize(cells, {'jpn': ['平常運転', ''], 'eng': ['', 'x'],
                                    'jpn+eng': ['x', '列車遅延']})
        key = 'jpn+eng'
        self.assertEqual(results['all'][key],
                         dict(n=13, correct=2, gained=2, lost=11, new=2, blank=0))
        self.assertEqual(results['day_B'][key]['lost'], 1)
        self.assertEqual(results['unique'][key]['new'], 1)
        self.assertEqual(results['alert'][key]['correct'], 2)
        self.assertEqual(results['normal']['jpn']['correct'], 11)

    @patch('lexicon.rail_languages.Path.is_file', return_value=True)
    @patch('lexicon.rail_languages.batch', return_value=['平常運転'])
    def test_dedup(self, ocr, exists):
        im = Image.new('RGB', (115, 25), 'white')
        data = [('A', '平常運転', im), ('A', '見切れ', im), ('B', '平常運転', im.copy())]
        result = measure(data, '.')
        self.assertEqual(result['unique']['jpn']['n'], 1)
        self.assertEqual(result['all']['jpn']['n'], 2)
        with self.assertRaises(ValueError):
            measure(data + [('C', '列車遅延', im)], '.')

    def test_length_mismatch(self):
        with self.assertRaises(ValueError):
            summarize([('平常運転', None, {'A': 1})], {'jpn': []})
