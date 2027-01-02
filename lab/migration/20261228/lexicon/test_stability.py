import unittest
from unittest.mock import patch
from PIL import Image
from .stability import observations, statistics, new_layouts


class Stability(unittest.TestCase):
    def test_disjoint_values(self):
        layouts = list(new_layouts(6))
        self.assertEqual(layouts[:3], list(new_layouts()))
        values = {''.join(row['reference'].split())
                  for layout in layouts for row in layout['fields']}
        self.assertEqual(len(values), 198)

    @patch('lexicon.stability.batch', side_effect=[['7','5'], ['7','6'], ['7','6'], ['7','6']])
    def test_counts_are_relative_to_original(self, mock):
        rows = [(Image.new('RGB', (8, 5)), key) for key in ['8', '5']]
        obs = list(observations(rows, 'integer', '.'))
        self.assertEqual(obs, [(True, (False, False, False)), (False, (True, True, True))])
        self.assertEqual(statistics(obs)['by_changes'][0], {'n': 1, 'errors': 1})

    def test_unique_review_counts(self):
        data = [(True, (True, True, False)), (False, (False, True, True)),
                (True, (False, False, True))]
        report = statistics(data)
        self.assertEqual(report['cumulative'], [dict(n=1, errors=1), dict(n=2, errors=1),
                                                dict(n=3, errors=2)])
        self.assertEqual(report['single'][2], dict(n=2, errors=1))

    @patch('lexicon.stability.batch', side_effect=[['１…'], ['1'], [''], ['1...']])
    def test_normalization_and_blank(self, mock):
        obs = list(observations([(Image.new('RGB', (8, 5)), '1')], 'detail', '.'))
        self.assertEqual(obs, [(False, (False, True, False))])
        self.assertTrue(all(c.kwargs['language'] == 'jpn' for c in mock.call_args_list))

    @patch('lexicon.stability.batch', side_effect=[['A','B','C','D'], ['X','B','C','D'],
                                                 ['A','B','C','D'], ['A','B','C','D'],
                                                 ['X','Y','Z','D']])
    def test_incremental_mode(self, mock):
        from .stability import mode_check
        data = [(Image.new('RGB', (8, 5)), t) for t in ('X','Y','C','Q')]
        self.assertEqual(mode_check(data, 'line', '.'),
                         dict(extra_flags=2, extra_errors=1, still_missed=1))
