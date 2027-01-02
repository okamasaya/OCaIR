import unittest

from .review_format import evaluate, warn


class Format(unittest.TestCase):
    def test_scoped(self):
        self.assertTrue(warn('line', '中央線[東京高尾]'))
        self.assertFalse(warn('line', '中央線[東京~高尾]'))
        self.assertFalse(warn('detail', '[東京]'))
        self.assertTrue(warn('integer', 'O15'))
        self.assertFalse(warn('integer', '015'))
        self.assertTrue(warn('equipment', 'PO8'))
        self.assertFalse(warn('equipment', 'P08'))
        self.assertTrue(warn('equipment', 'CO2'))  # legitimate counterexample

    def test_ties_and_displacement(self):
        rows = [dict(field='equipment', output=t, confidence=90, changed=False,
                     wrong=t=='AB') for t in ('AB', 'CO2', 'CD')]
        result = evaluate(rows, 'game')
        self.assertEqual(result, evaluate(rows[::-1], 'game'))
        self.assertEqual(result['false_warnings'], 1)
        self.assertAlmostEqual(result['baseline']['caught'], 1/3)
        self.assertEqual(result['priority']['caught'], 0)
