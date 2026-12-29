"""Read-only preflight for Lab text v1/v2. No profile activation or persistence."""
import json
import re
import sys
from pathlib import Path
from reference import engine

LAB_LIMIT = 2_200_000
DESKTOP_LIMIT = 15_000_000
# Text fields are small. Bound tokens and nesting before materializing JSON.
TOKEN = re.compile(r'"(?:[^"\\]|\\.){0,128}+"|[^\s\[\]{}:,"]++|\S')
LIMITS = (2, 62, 2, 8, 640, 640)


def check_structure(text):
    stack = []
    containers = 0
    for match in TOKEN.finditer(text):
        start = match.start()
        ch = text[start]
        if match.end()-start > 128 or (ch=='"' and match.end()==start+1):
            raise ValueError('文字列または数値が不正です')
        if ch in '[{':
            containers += 1
            if containers > 2 + 2*62 + 2*62*8:
                raise ValueError("見本の構造が大きすぎます")
            if len(stack) == len(LIMITS):
                raise ValueError('JSONの階層が深すぎます')
            stack.append([ch, 1])
        elif ch in ']}':
            if not stack or stack.pop()[0] != ( '[' if ch==']' else '{'):
                raise ValueError('括弧が不正です')
        elif ch == ',' and stack:
            stack[-1][1] += 1
            limit = 2 if stack[-1][0]=='{' else LIMITS[len(stack)-1]
            if stack[-1][1] > limit:
                raise ValueError('要素数が上限を超えています')


def unique(pairs):
    obj = dict(pairs)
    if len(obj)!=len(pairs):
        raise ValueError('JSONキーが重複しています')
    return obj


def parse(data):
    if not isinstance(data,bytes) or len(data)>DESKTOP_LIMIT:
        raise ValueError('バイト列の大きさが不正です')
    text = data.decode('utf-8-sig')
    check_structure(text)
    obj = json.loads(text,object_pairs_hook=unique)
    if type(obj)!=dict or set(obj)!={'version','entries'}:
        raise ValueError('文字見本の形式を確認してください')
    version = obj['version']
    if type(version)!=int or version not in (1,2):
        raise ValueError('旧Labの文字見本v1またはv2が必要です')
    entries = obj['entries']
    if type(entries)!=list or not 1<=len(entries)<=62:
        raise ValueError('文字の種類は1〜62です')
    refs = {}
    for pair in entries:
        if type(pair)!=list or len(pair)!=2:
            raise ValueError('見本の組が不正です')
        label,raw = pair
        engine.check_label(label,'text')
        if label in refs:
            raise ValueError('文字が重複しています')
        samples = [raw] if version==1 else raw
        if type(samples)!=list or not 1<=len(samples)<=8:
            raise ValueError('1文字につき1〜8見本が必要です')
        refs[label]=[]
        for sample in samples:
            if type(sample)!=dict or set(sample)!={'mask','ratio'} or type(sample['mask'])!=list:
                raise ValueError('見本の項目が不正です')
            item = engine.validate((sample['mask'],sample['ratio']),'text')
            if engine.duplicate(refs[label],item):
                raise ValueError('同じ見本が重複しています')
            refs[label].append(item)
    return refs


def export_v2(refs):
    payload = engine.encode(refs,'text').encode('utf8')
    if len(payload)>LAB_LIMIT:
        raise ValueError('Labの上限を超えています')
    parse(payload)
    return payload


def main(path):
    try:
        with Path(path).open('rb') as f:
            data = f.read(DESKTOP_LIMIT+1)
        refs = parse(data)
        output = export_v2(refs)
    except (OSError,ValueError):
        print('検査失敗。旧Lab文字見本の形式・内容・容量を確認してください。')
        return 1
    print(json.dumps(dict(labels=len(refs),samples=sum(map(len,refs.values())),
                          input_bytes=len(data),within_lab_limit=len(data)<=LAB_LIMIT,
                          v2_bytes=len(output))))
    return 0


if __name__=='__main__':
    sys.exit(main(sys.argv[1]) if len(sys.argv)==2 else 'python -m samples.legacy FILE.json')
