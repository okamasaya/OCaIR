import unittest
from unittest.mock import patch
import numpy as np
from desktop.check_minutes import minute, train, END


class TestMinute(unittest.TestCase):
    def setUp(self):
        self.refs={c:[(np.arange(640)<i*100,1.0)] for i,c in enumerate(('2','6',END),1)}

    def test_format(self):
        def read(text):
            return minute([self.refs[c][0] for c in text],self.refs)
        self.assertEqual(read('2分'),'2')
        self.assertEqual(read('26'),'26')
        for bad in ('62','分2','2',''):
            self.assertEqual(read(bad),'?')

    def test_label_conflict(self):
        with patch('desktop.check_minutes.cells',return_value=[self.refs['2'][0],self.refs[END][0]]):
            with self.assertRaisesRegex(ValueError,'conflicting'):
                train(self.refs,[('0505','6',None)])
