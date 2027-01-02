import unittest
from PIL import Image
from .color_probe import stats, variants


class ColorProbe(unittest.TestCase):
    def test_polarity(self):
        for bg, fg in [('#008200', '#ff0000'), ('white', 'black'), ('black', 'white')]:
            source = Image.new('RGB', (2, 1), bg)
            source.putpixel((1, 0), Image.new('RGB', (1, 1), fg).getpixel((0, 0)))
            saved = source.tobytes()
            original, inverted, band = variants(source)
            self.assertEqual(original.tobytes(), saved)
            self.assertEqual(band.tobytes(), bytes([255]*3+[0]*3))
            self.assertEqual(inverted.tobytes(), bytes(255-x for x in saved))

    def test_no_net_gain(self):
        self.assertEqual(stats('AB','AC','DB'), dict(hits=1,gained=1,lost=1))
        with self.assertRaises(ValueError):
            stats('AB','AB','A')
