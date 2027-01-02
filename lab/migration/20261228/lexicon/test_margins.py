import unittest
from unittest.mock import patch
from PIL import Image
from .margins import compare, padded


class Margins(unittest.TestCase):
    def test_padding_preserves_original(self):
        im = Image.new('RGB', (8, 4), 'pink')
        im.putpixel((0, 0), (0, 0, 0))
        raw = im.tobytes()
        out = padded(im, 2)
        self.assertEqual(out.size, (12, 8))
        self.assertEqual(out.getpixel((0, 0)), im.getpixel((7, 3)))
        self.assertEqual(out.crop((2, 2, 10, 6)).tobytes(), raw)
        self.assertEqual(im.tobytes(), raw)

    @patch('lexicon.margins.batch', side_effect=[['A', ''], ['B', 'B'], ['A','B'], ['A','B']])
    def test_equal_totals_can_hide_regression(self, mock):
        image = Image.new('RGB', (10, 4))
        results = list(compare([(image, 'A'), (image, 'B')], '.', field='equipment'))
        self.assertEqual(results[0]['blank'], 1)
        self.assertEqual(results[1]['gained'], 1)
        self.assertEqual(results[1]['lost'], 1)
        self.assertTrue(all(c.kwargs['language'] == 'eng' for c in mock.call_args_list))

    @patch('lexicon.margins.batch', return_value=['０７：３０頃...'])
    def test_detail(self, mock):
        results = list(compare([(Image.new('RGB', (10, 4)), '07:30頃')], '.', field='detail'))
        self.assertTrue(all(r['correct'] == 1 and r['language'] == 'jpn' for r in results))

    def test_missing_reference(self):
        with self.assertRaises(ValueError):
            list(compare([(None, ' ')], '.', field='line'))
