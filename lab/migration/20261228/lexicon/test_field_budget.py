import unittest
from .field_budget import measure, regressions


class FieldBudget(unittest.TestCase):
    def setUp(self):
        self.rows = [dict(field=f, wrong=i==0, output='A[B]' if i==0 else 'A',
                          confidence=0) for i in range(24) for f in ('line','detail')]

    def test_split_and_ties(self):
        for mode in ('confidence','warning','equal','detail_twice'):
            result = measure(self.rows, mode)
            self.assertEqual(result, measure(self.rows[::-1], mode))
            self.assertAlmostEqual(sum(d['slots'] for d in result.values()), 10)
        result = measure(self.rows, 'detail_twice')
        self.assertAlmostEqual(result['line']['slots'], 3)
        self.assertEqual(result['line']['caught'], 1)
        self.assertAlmostEqual(result['detail']['caught'], 7/24)

    def test_hidden_loss(self):
        before = measure(self.rows, 'confidence')
        after = measure(self.rows, 'warning')
        self.assertEqual(regressions(before, after), [('detail','missed')])
        self.assertEqual(regressions(before, before), [])

    def test_invalid(self):
        with self.assertRaises(ValueError):
            measure(self.rows[:-1], 'equal')
        with self.assertRaises(ValueError):
            regressions(measure(self.rows,'equal'), measure(self.rows[1:-1],'equal'))
