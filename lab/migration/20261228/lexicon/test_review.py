import unittest
from copy import deepcopy
from pathlib import Path
from lexicon.review import Lexicon,load,suggestions
from lexicon.compare import compare


class Review(unittest.TestCase):
    def setUp(self):
        self.data=load(Path(__file__).with_name('rail.json'))
        self.lex=Lexicon(self.data)

    def test_demo(self):
        item=self.lex.review(' 列車遅邊 ','status')
        self.assertEqual(item['raw'],' 列車遅邊 ')
        self.assertIsNone(item['accepted'])
        self.assertEqual(item['candidates'][0]['positions'],[4])
        self.assertEqual(self.lex.review('運転見合せ','status')['state'],'known')
        self.assertEqual(self.lex.review('東北新赤線','status')['state'],'hold')

    def test_range(self):
        for raw in ('12:25','列車…','列車遅邊!','列車12','列車妖天'):
            self.assertEqual(self.lex.review(raw,'status')['state'],'hold')
        self.assertEqual(self.lex.review('列車妖天','status',wide=True)['state'],'review')
        self.assertEqual(self.lex.review('東南新赤線','line',wide=True)['state'],'hold')

    def test_tie(self):
        self.data['entries'].append(dict(id='other',word='列車遅刻',field='status',aliases=[]))
        self.assertEqual(Lexicon(self.data).review('列車遅邊','status')['state'],'ambiguous')
        self.data['entries'][-1]['aliases']=['列車遅延']
        with self.assertRaises(ValueError):
            Lexicon(self.data)

    def test_compare(self):
        first=dict(date='2026-12-17',format='digloq-draft-1',frames=[dict(file='a',rows=[
            dict(line='東北新赤線',status='列車妖天')])])
        second=deepcopy(first)
        second['frames'][0]['rows'][0]['status']='列車遅延'
        self.assertEqual(compare(first,second)['wide_match'],1)
        self.assertEqual(first['frames'][0]['rows'][0]['status'],'列車妖天')
        second['frames'][0]['rows'][0]['line']='別路線'
        with self.assertRaises(ValueError):
            compare(first,second)
