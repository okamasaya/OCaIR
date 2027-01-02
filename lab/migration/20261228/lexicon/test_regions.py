import unittest
from unittest.mock import patch

from PIL import Image

from .regions import batch, compare, views


class Regions(unittest.TestCase):
    def test_views(self):
        cell = Image.new('RGB', (115, 25), 'white')
        cell.paste('yellow', (2, 5, 17, 20))
        cell.paste('red', (20, 5, 60, 20))
        before = cell.tobytes()
        variants = dict(views(cell))
        self.assertEqual([v.width for v in variants.values()], [115, 63, 96, 44])
        self.assertEqual(before, cell.tobytes())
        small = cell.crop((0, 0, 80, 25))
        self.assertEqual(dict(views(small))[True, False].width, 80)

    @patch('lexicon.regions.subprocess.check_output', return_value=b'one')
    def test_missing_page(self, mock):
        with self.assertRaises(ValueError):
            batch([Image.new('RGB', (5, 5))] * 2, '.', 7)

    @patch('lexicon.regions.batch', return_value=['平常運転'])
    def test_weight(self, mock):
        cell = Image.new('RGB', (115, 25), 'white')
        rows = [(cell, '平常運転')] * 3 + [(cell, '見切れ')]
        results = list(compare(rows, '.'))
        self.assertEqual(len(results), 8)
        self.assertTrue(all(row[-1] == {'平常運転': 3} for row in results))
