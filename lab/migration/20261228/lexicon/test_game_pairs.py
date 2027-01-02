import unittest
from unittest.mock import patch
from PIL import Image

from .game_pairs import failure_type, paired
from .regions import batch


class Matched(unittest.TestCase):
    def test_balanced_pairs(self):
        # With the held row preferring 7 and every other row preferring 13,
        # any inclusion of the held row prevents a two-point advantage.
        for held in range(4):
            samples = {i: {'x': dict(reference='1', psm7=str(int(i == held)),
                                      psm13=str(int(i != held)))} for i in range(4)}
            rows = [r for r in paired(samples) if r['held'] == held and r['threshold'] == 2]
            self.assertEqual(len(rows), 3)
            self.assertTrue(all(r['regressed'] == ['x'] for r in rows))
        with self.assertRaises(ValueError):
            list(paired({}))

    def test_split_identity(self):
        samples = {i: {'x': dict(reference='1', psm7='0', psm13=str(int(i < 2)))}
                   for i in range(4)}
        switched = {r['split']: r['switched'] for r in paired(samples)
                    if r['held'] == 0 and r['threshold'] == 1}
        self.assertEqual(switched, dict(other_family=0, other_weight=1, mixed=1))

    def test_errors(self):
        for a, b, kind in [('', '', 'both_blank'), ('', '2', 'one_blank'),
                           ('2', '2', 'same_wrong'), ('2', '3', 'different_wrong'),
                           ('1', '2', None), ('', '1', None)]:
            self.assertEqual(failure_type(dict(reference='1', psm7=a, psm13=b)), kind)

    @patch('lexicon.regions.subprocess.check_output', return_value=b'1')
    def test_language(self, mock):
        for options, language in [({}, 'jpn'), ({'language': 'eng'}, 'eng')]:
            batch([Image.new('RGB', (10, 10))], '.', 7, **options)
            args = mock.call_args.args[0]
            self.assertEqual(args[args.index('-l') + 1], language)
