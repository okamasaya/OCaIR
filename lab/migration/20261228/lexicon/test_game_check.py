import unittest
from unittest.mock import patch
from PIL import Image

from .game_check import check, SPECS


class GameCheck(unittest.TestCase):
    @patch('lexicon.game_check.batch', side_effect=lambda crops, *_: [''] * len(crops))
    def test_templates(self, mock):
        for key, n in [('jiangling', 25), ('san8', 8), ('lubu', 9)]:
            spec = SPECS[key]
            out = check(spec, Image.new('RGB', tuple(spec['size'])), '.')
            self.assertEqual(out['psm7']['blank'], n)
            self.assertEqual(out['skipped'], ['金'] if key == 'jiangling' else [])
            self.assertNotIn('rows', out)
        self.assertIn(['都市', '軍団'], out['repeated'])

    @patch('lexicon.game_check.batch')
    def test_swapped_and_regressed(self, mock):
        a = [r['reference'] for r in SPECS['san8']['fields']]
        b = a.copy()
        a[3] = '47071500'
        b[4], b[5] = b[5], b[4]
        b[6] = ''
        mock.side_effect = [a, b]
        out = check(SPECS['san8'], Image.new('RGB', (952, 49)), '.', details=True)
        self.assertEqual(out['improved'], ['稲穂'])
        self.assertEqual(out['regressed'], ['天秤', '工具', '城門'])
        self.assertEqual(len(out['possible_mixups']), 2)
        self.assertEqual(out['rows'][3]['psm13'], '47071500')

    def test_scale_rejected(self):
        with self.assertRaises(ValueError):
            check(SPECS['san8'], Image.new('RGB', (476, 25)), '.')

    @patch('lexicon.game_check.batch', side_effect=lambda crops, *_: [''] * len(crops))
    def test_all_fields(self, mock):
        totals = [0, 0, 0]
        for name, spec in SPECS.items():
            out = check(spec, Image.new('RGB', tuple(spec['size'])), '.')
            totals[0] += out['evaluated']
            totals[1] += len(out['skipped'])
            totals[2] += len(out['training'])
            if name == 'dq6':
                self.assertEqual(out['training'], ['ちから', 'さいだいHP'])
        self.assertEqual(totals, [116, 5, 2])

    @patch('lexicon.game_check.batch')
    def test_ac6_symbols_and_spaces(self, mock):
        spec = SPECS['ac6']
        correct = [''.join(r['reference'].split()) for r in spec['fields']]
        mock.side_effect = [correct, [s.replace('0.68', '068').replace('VP-20D', 'VP20D')
                                      for s in correct]]
        report = check(spec, Image.new('RGB', tuple(spec['size'])), '.')
        self.assertEqual(report['psm13']['match'], 33)
        self.assertEqual([r['field'] for r in report['symbol_changes']],
                         ['QBリロード時間', 'GENERATOR'])
