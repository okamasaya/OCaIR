import unittest
from .game_languages import orders, score, run


class Languages(unittest.TestCase):
    def test_permutations(self):
        configs = list(orders(['jpn', 'eng', 'chi_sim']))
        self.assertEqual(len(set(configs)), 15)
        self.assertEqual(len(configs), 15)
        self.assertEqual(len(list(orders(['jpn', 'eng']))), 4)

    def test_complement_and_new_results(self):
        outputs = {'jpn': ['a','x','x','d'], 'eng': ['x','b','x','d'],
                   'jpn+eng': ['a','b','c',''], 'eng+jpn': ['a','b','x','d']}
        r = dict(score(['a','b','c','d'], outputs))['jpn+eng']
        self.assertEqual(dict(r), dict(n=4, correct=3, blank=1, gained=2,
                                      lost=1, changed=2, new=1, missed=1))

    def test_changed_even_when_both_wrong(self):
        r = dict(score(['a'], {'jpn':['x'], 'eng':['y'], 'jpn+eng':['x'], 'eng+jpn':['y']}))
        self.assertEqual(r['eng+jpn']['changed'], 1)
        self.assertEqual(r['eng+jpn']['correct'], 0)

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            list(score(['a'], {'jpn': []}))
        with self.assertRaises(FileNotFoundError):
            list(run('.', '.', ['missing'], 1))
