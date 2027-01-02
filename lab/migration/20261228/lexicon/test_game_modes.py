import unittest
from .game_modes import evaluate, select, probe


def sample(a, b):
    return dict(reference='1', psm7=a, psm13=b)


class Selection(unittest.TestCase):
    def test_ties_and_small_samples(self):
        win = sample('2', '1')
        self.assertEqual(select([]), 'psm7')
        self.assertEqual(select([win]), 'psm7')
        self.assertEqual(select([win, win]), 'psm13')
        self.assertEqual(select([win, sample('1', '2')], 1), 'psm7')

    def test_holdout_does_not_vote(self):
        data = {i: {'A': sample('0', '1'), 'B': sample('', '0')} for i in range(3)}
        data[0]['A'] = sample('1', '0')
        first, second, third = evaluate(data)
        self.assertEqual(first['regressed'], ['A'])
        self.assertEqual(first['unresolved'], ['B'])
        self.assertEqual(first['selected'], 0)
        self.assertEqual(first['either'], 1)
        self.assertEqual(second['switched'], 0)
        self.assertEqual(third['switched'], 0)

    def test_gain(self):
        data = {i: {'A': sample('0', '1')} for i in range(3)}
        for result in evaluate(data):
            self.assertEqual(result['improved'], ['A'])
            self.assertEqual(result['selected'], 1)

    def test_bad_inputs(self):
        with self.assertRaises(ValueError):
            list(evaluate({0: {}, 1: {'x': sample('', '')}}))
        with self.assertRaises(ValueError):
            list(evaluate({0: {}}))
        with self.assertRaises(ValueError):
            list(probe([__file__, __file__], '.'))

    def test_family_exclusion(self):
        data = {i: {'A': sample('0', '1') if i < 2 else sample('1', '1')}
                for i in range(4)}
        families = {0: 'sans', 1: 'sans', 2: 'serif', 3: 'serif'}
        folds = list(evaluate(data, 1, families))
        self.assertEqual([r['switched'] for r in folds], [0, 0, 1, 1])
        with self.assertRaises(ValueError):
            list(evaluate(data, 1, dict.fromkeys(data, 'same')))
