"""Characterize existing one-line segmentation before tuning the classifier."""
import unittest
import numpy as np
from reference.engine import glyphs


def strip(height=10, contrast=50, margin=1, gap=1):
    # Two vertical strokes, one of them shorter. No fonts or user data.
    image = np.full((14, margin+7+gap), 255, dtype=np.uint8)
    image[1:1+height, margin:margin+3] = 255-contrast
    image[1:13, margin+3+gap:margin+6+gap] = 255-contrast
    return np.repeat(image[:, :, None], 3, axis=2)


class InputBoundaries(unittest.TestCase):
    def test_baseline(self):
        self.assertEqual(len(glyphs(strip())), 2)

    def test_one_short_stroke_rejects_whole_line(self):
        self.assertEqual(len(glyphs(strip(height=9))), 0)

    def test_left_edge_rejects_whole_line(self):
        self.assertEqual(len(glyphs(strip(margin=0))), 0)

    def test_contrast(self):
        self.assertEqual(len(glyphs(strip(contrast=49))), 0)

    def test_touching_strokes_merge(self):
        self.assertEqual(len(glyphs(strip(gap=0))), 1)
