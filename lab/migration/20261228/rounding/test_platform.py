import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from rounding.platform_check import main, compare, ROOT


def run_check(*flags):
    buf = io.StringIO()
    with patch.dict('os.environ'), patch.object(sys,'argv',['check',*map(str,flags)]), contextlib.redirect_stdout(buf):
        code = main()
    return code,json.loads(buf.getvalue())


class Replay(unittest.TestCase):
    def test_missing_fonts(self):
        with tempfile.TemporaryDirectory() as tmp:
            code,result = run_check('--fonts',tmp)
            self.assertEqual(code,2)
            self.assertEqual(result['fixed']['different'],0)
            self.assertEqual(len(result['render']['missing_fonts']),4)

    def test_mismatch(self):
        result = compare({'a':[97,'D','accepted','?','uncertain']},
                         {'a':[98,'D','accepted','?','check_boundary']})
        self.assertEqual(result['different'],1)
        self.assertEqual(result['by_field']['auto_reason'],1)
        self.assertEqual(result['by_field']['boundary'],1)
        with self.assertRaises(ValueError):
            compare({'a':[]},{'b':[]})

    def test_corruption(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder/'reference.json').write_bytes((ROOT/'linux/reference.json').read_bytes())
            (folder/'pixels.npz').write_bytes(b'invalid')
            with self.assertRaisesRegex(ValueError,'checksum'):
                run_check('--baseline',folder)

    def test_existing_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'test.json'
            path.write_bytes(b'keep')
            with self.assertRaises(FileExistsError):
                run_check('--output',path)
            self.assertEqual(path.read_bytes(),b'keep')
