import unittest
from copy import deepcopy
from unittest.mock import patch

from PIL import Image

from .margin_recheck import SPECS, compare, errors, new_layouts


class Recheck(unittest.TestCase):
    def test_unseen_and_repeatable(self):
        original = deepcopy(SPECS['ac6'])
        layouts = list(new_layouts())
        self.assertEqual(layouts, list(new_layouts()))
        self.assertEqual(SPECS['ac6'], original)
        words = [''.join(row['reference'].split()) for spec in layouts for row in spec['fields']]
        self.assertEqual(len(set(words)), 99)
        self.assertTrue(set(words).isdisjoint(''.join(row['reference'].split())
                                             for row in original['fields']))

    def test_errors(self):
        self.assertEqual(errors('0.56', '056'), {'decimal_position', 'symbols'})
        self.assertEqual(errors('0012', '012'), {'digit_count'})
        self.assertEqual(errors('52', '51'), {'digit_value'})
        self.assertEqual(errors('A-1', 'A1'), {'symbols'})
        self.assertEqual(errors('A-1', ''), {'blank'})

    @patch('lexicon.margin_recheck.batch', side_effect=[['12','3'], ['1','34']])
    def test_gain_and_loss(self, mock):
        im = Image.new('RGB', (20, 12))
        results = compare([(im, '12'), (im, '34')], '.')
        self.assertEqual(results['gained'], 1)
        self.assertEqual(results['lost'], 1)
        self.assertEqual(results['before_digit_count'], 1)
        self.assertEqual(results['after_digit_count'], 1)
        self.assertTrue(all(c.kwargs['language']=='eng' for c in mock.call_args_list))

    @patch('lexicon.margin_recheck.batch', side_effect=[['1','2','3'], ['1','4','5']])
    def test_disagreement_does_not_prove_error(self, mock):
        im = Image.new('RGB', (20, 12))
        results = compare([(im, '9'), (im, '2'), (im, '5')], '.')
        self.assertEqual(results['disagree'], 2)
        self.assertEqual(results['original_errors_flagged'], 1)
        self.assertEqual(results['same_wrong'], 1)
