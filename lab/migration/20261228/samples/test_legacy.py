import contextlib
import io
import json
import string
import tempfile
import unittest
from pathlib import Path

from reference import engine
from samples.legacy import parse, export_v2, LAB_LIMIT, DESKTOP_LIMIT, main


def sample(i=0):
    return dict(mask=[False]*640,ratio=1+i/10)


def doc(entries, version=2):
    return json.dumps(dict(version=version,entries=entries),separators=(',',':')).encode()


class Legacy(unittest.TestCase):
    def test_roundtrip(self):
        for version in (1,2):
            for count in (1,8) if version==2 else (1,):
                values = [sample(i) for i in range(count)]
                values[0]['mask'][639] = True
                data = doc([[k,values if version==2 else values[0]] for k in '0aA'],version)
                out = export_v2(parse(data))
                self.assertEqual(out,engine.encode(engine.decode(data,'text'),'text').encode())
                self.assertEqual(out,export_v2(parse(out)))
                self.assertEqual(list(parse(out)),list('0aA'))

    def test_maximum(self):
        keys = string.ascii_letters+string.digits
        data = doc([[k,[sample(i) for i in range(8)]] for k in keys])
        refs = parse(data)
        self.assertEqual(sum(map(len,refs.values())),496)
        self.assertEqual(data,export_v2(refs))

    def test_invalid(self):
        good = doc([['A',[sample()]]])
        bad = [b'',b'null',b'{}',good[:-1],good+b'{}',b'\xff',good.decode().encode('utf16'),
               good.replace(b'"ratio"',b'"ratio":2,"ratio"'),
               good.replace(b'"version"',b'"vers\\u0069on":1,"version"'),
               b'['*7+b']'*7,doc([]),doc([['A',[]]]),doc([['A',[sample()]*2]]),
               doc([['A',[sample()]],['A',[sample(1)]]]),doc([['B',[sample(i) for i in range(9)]]]),
               doc([['0',[sample()]]]*63),doc([['A',[dict(sample(),extra=1)]]])]
        bad += [doc([['A',[sample()]]],v) for v in (True,2.0,3,'digloq-image-1','digloq.profile')]
        bad += [doc([[k,[sample()]]]) for k in ('','00','あ','?','０',None)]
        bad += [doc([['A',[dict(sample(),ratio=v)]]]) for v in
                (True,0,-1,100000,None,'1',float('nan'),float('inf'))]
        bad += [doc([['A',[dict(sample(),mask=v)]]]) for v in
                ([0]*640,[True]*639,[True]*641,None,'1'*640)]
        for i,raw in enumerate(bad):
            with self.subTest(case=i),self.assertRaises(ValueError):
                parse(raw)

    def test_size(self):
        data = doc([['A',[sample()]]])
        for n in (LAB_LIMIT,LAB_LIMIT+1,DESKTOP_LIMIT):
            self.assertEqual(export_v2(parse(data.ljust(n))),data)
        with self.assertRaises(ValueError):
            parse(data.ljust(DESKTOP_LIMIT+1))

    def test_read_only(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/'model.json'
            for raw,status in [(doc([['A',[sample()]]]),0),(b'broken',1)]:
                path.write_bytes(raw)
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(main(path),status)
                self.assertEqual(path.read_bytes(),raw)
                self.assertEqual(list(Path(d).iterdir()),[path])
