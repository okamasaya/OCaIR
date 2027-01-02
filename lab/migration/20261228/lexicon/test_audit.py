import unittest
from pathlib import Path

from .audit import audit
from .review import Lexicon, load


class Audit(unittest.TestCase):
    def setUp(self):
        self.lex = Lexicon(load(Path(__file__).with_name('rail.json')))
        self.draft = {'format': 'digloq-draft-1', 'frames': [
            {'file': 'a', 'rows': [{'status': s} for s in
                                   ('列車遅邊', '徐行運転', '運転再開', '平常陣転', '運転状況')]}]}
        self.labels = [{'画像': 'a', '行': str(i), '状況（下書き）': row['status'],
                        '元画像照合': truth}
                       for i, (row, truth) in enumerate(zip(self.draft['frames'][0]['rows'],
                           ('列車遅延', '徐行運転', '運転再開', '見切れ', '平常運転')), 1)]

    def test_unknown_correct_words(self):
        strict = audit(self.lex, self.draft, self.labels)
        self.assertEqual(strict['proposed'], 1)
        wide = audit(self.lex, self.draft, self.labels, wide=True)
        self.assertEqual(wide['hit'], 1)
        self.assertEqual(wide['wrong_option'], 2)
        self.assertEqual(wide['false_normal'], 1)
        self.assertEqual(wide['excluded_proposed'], 1)
        self.assertEqual(wide['missed'], 1)

    def test_alignment(self):
        for records in (self.labels[:-1], self.labels * 2,
                        [*self.labels[:-1], dict(self.labels[-1], **{'状況（下書き）': '?'})]):
            with self.assertRaises(ValueError):
                audit(self.lex, self.draft, records)
