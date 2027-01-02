import unittest
from pathlib import Path

from PIL import Image

from .background import Reference, prepare, rail_flags, guard
from .review import Lexicon, load


class Background(unittest.TestCase):
    def setUp(self):
        self.white = Image.new('RGB', (100, 25), 'white')
        self.ref = Reference.fit([self.white, self.white])
        self.lex = Lexicon(load(Path(__file__).with_name('rail.json')))

    def test_pink(self):
        cell = Image.new('RGB', self.white.size, (255, 230, 240))
        cell.putpixel((10, 10), (255, 40, 40))
        original = cell.tobytes()
        evidence, mono = prepare(cell, self.ref)
        self.assertEqual(original, cell.tobytes())
        self.assertEqual(mono.getpixel((10, 10)), 0)
        self.assertEqual(mono.getpixel((0, 0)), 255)
        flags = rail_flags(cell, evidence)
        self.assertTrue(flags['background_shift'])
        proposal = self.lex.review('徐行運転', 'status', wide=True)
        held = guard(proposal, flags)
        self.assertEqual(held['state'], 'hold')
        self.assertEqual(held['withheld'][0]['word'], '平常運転')
        self.assertEqual(held['raw'], '徐行運転')
        self.assertEqual(held['candidates'], [])
        self.assertEqual(proposal['state'], 'review')

    def test_white_with_yellow(self):
        q = self.lex.review('平常運転', 'status')
        for yellow in (False, True):
            if yellow:
                self.white.paste('yellow', (1, 1, 8, 8))
            flags = rail_flags(self.white, prepare(self.white, self.ref)[0])
            self.assertFalse(flags['background_shift'])
            self.assertEqual(guard(q, flags)['state'], 'hold' if yellow else 'known')
            other = self.lex.review('列車遅邊', 'status')
            self.assertEqual(guard(other, flags), other)

    def test_insufficient_reference(self):
        with self.assertRaises(ValueError):
            Reference.fit([self.white])
