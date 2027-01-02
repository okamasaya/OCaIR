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


class Diagnostics(unittest.TestCase):
    def compare(self, rgb):
        from desktop.segmentation import segment
        items,stop=segment(rgb)
        expected=glyphs(rgb)
        self.assertEqual(len(items),len(expected))
        self.assertEqual(stop is None,bool(expected))
        for (mask,ratio),(original,r) in zip(items,expected):
            np.testing.assert_array_equal(mask,original)
            self.assertEqual(ratio,r)
        return stop

    def test_stops(self):
        self.assertEqual(self.compare(strip(contrast=49)).reason,'contrast')
        self.assertEqual(self.compare(strip(height=9,margin=0)).reason,'height')
        self.assertEqual(self.compare(strip(margin=0)).sides,'左')
        self.assertEqual(self.compare(strip(margin=0)[:,::-1]).sides,'右')
        self.assertEqual(self.compare(strip()[1:]).sides,'上')
        self.assertEqual(self.compare(strip()[:-1]).sides,'下')
        self.assertEqual(self.compare(strip(height=9)[:,::-1]).index,2)
        self.assertIsNone(self.compare(strip(gap=0)))

    def test_count_limit(self):
        rgb=np.full((14,127,3),255,np.uint8)
        rgb[1:13,1::2]=0
        self.assertEqual(self.compare(rgb).value,63)
        self.assertIsNone(self.compare(rgb[:,:125]))

    def test_polarities(self):
        for contrast in (49,50,51,255):
            for height in (8,9,10,11,12):
                for gap in (0,1,3):
                    for margin in (0,1,2):
                        rgb=strip(height,contrast,margin,gap)
                        self.compare(rgb)
                        self.compare(255-rgb)

    def test_ui(self):
        import os
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        from desktop.main import Desktop,QApplication,QImage
        app=QApplication.instance() or QApplication([])
        w=Desktop()
        self.addCleanup(w.close)
        w.switch(1)
        for rgb,msg in [(strip(contrast=49),'明暗差'),(strip(height=9),'高さ'),
                        (strip(margin=0),'左端'),(strip(),'見本に追加')]:
            h,width,_=rgb.shape
            w.accept_image(QImage(rgb.tobytes(),width,h,width*3,QImage.Format_RGB888).copy())
            self.assertIn(msg,w.note.text())
            self.assertEqual(len(w.items),len(glyphs(rgb)))
