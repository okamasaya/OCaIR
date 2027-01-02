import unittest
from unittest.mock import patch
from PIL import Image

from .reduction import measure, variants
from .scale import trial


class Reduction(unittest.TestCase):
    def setUp(self):
        self.cell = Image.new('RGB', (115, 25), 'white')
        self.cell.paste('yellow', (4, 5, 18, 20))
        self.cell.paste('red', (20, 5, 80, 20))

    def test_reproduce_and_isolate(self):
        before = self.cell.tobytes()
        v = dict(variants(self.cell))
        self.assertEqual(v['adaptive'], trial(self.cell, percent=75)[1])
        self.assertEqual(v['x14'].size, v['crop_first'].size)
        self.assertEqual(v['x14'].size, (72, 19))
        self.assertEqual(v['restore'].size, (96, 25))
        self.assertEqual(v['width_only'].size, (72, 25))
        self.assertEqual(v['height_only'].size, (96, 19))
        self.assertEqual(self.cell.tobytes(), before)

    def test_reject_unrelated_cells(self):
        with self.assertRaises(ValueError):
            list(variants(Image.new('RGB', (115, 25))))

    @patch('lexicon.reduction.batch', side_effect=lambda ims, *_: ['列車遅延'] * len(ims))
    def test_weight_and_chunk_boundary(self, mock):
        cases = [(self.cell, '列車遅延', i) for i in range(1, 34)]
        results = dict(measure(cases, '.'))
        self.assertEqual(len(results), 9)
        for values in results.values():
            self.assertEqual(values[-1], ('列車遅延', '列車遅延', 33))

    @patch('lexicon.reduction.batch', return_value=['列車遅延'])
    def test_retry_only_empty(self, mock):
        from .reduction import retry_empty
        cases = [(self.cell, '列車遅延', 2), (self.cell, '運転再開', 3)]
        base = [('列車遅延', '', 2), ('運転再開', '誤読', 3)]
        out = dict(retry_empty(cases, base, '.'))
        self.assertEqual(len(out), 14)
        self.assertEqual(out['zoom3'], [('列車遅延', '列車遅延', 2)])
        self.assertEqual(base[0][1], '')
        with self.assertRaises(ValueError):
            list(retry_empty(cases, base[::-1], '.'))
