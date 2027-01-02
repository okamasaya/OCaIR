import unittest
from PIL import Image

from .scale import left_edge, trial


class Marker(unittest.TestCase):
    def setUp(self):
        self.cell = Image.new('RGB', (115, 25), 'white')
        self.cell.paste('yellow', (4, 5, 18, 20))
        self.cell.paste('red', (20, 5, 80, 20))

    def test_offset_preserves_text(self):
        before = self.cell.tobytes()
        self.assertEqual(left_edge(self.cell), 19)
        fixed, adaptive = trial(self.cell, inset=8)
        self.assertEqual(fixed.width, 104)
        self.assertEqual(adaptive.tobytes(), self.cell.crop((19, 0, 115, 25)).tobytes())
        self.assertEqual(before, self.cell.tobytes())

    def test_scale_and_margin(self):
        for percent in (75, 125, 150):
            fixed, adaptive = trial(self.cell, percent)
            self.assertAlmostEqual(adaptive.width, 96 * percent / 100, delta=2)
        self.assertEqual(trial(self.cell, right=8)[1].width, 88)

    def test_unexpected_geometry(self):
        for box in (None, (70, 5, 84, 20), (0, 5, 14, 20), (3, 5, 5, 6)):
            image = Image.new('RGB', (115, 25), 'white')
            if box:
                image.paste('yellow', box)
            self.assertEqual(left_edge(image), 0)
        with self.assertRaises(ValueError):
            trial(self.cell, right=115)
