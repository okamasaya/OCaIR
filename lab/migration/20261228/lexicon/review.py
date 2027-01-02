"""Offline, whole-field suggestions. No file writes, network or model updates."""
import argparse
import json
from pathlib import Path
from unicodedata import normalize


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError('JSONキー重複')
    return obj


def load(path):
    with Path(path).open('rb') as stream:
        raw = stream.read(8_000_001)
    if len(raw)>8_000_000:
        raise ValueError('ファイルサイズ超過')
    return json.loads(raw.decode('utf-8-sig'), object_pairs_hook=unique)


def valid(text):
    return isinstance(text,str) and 0<len(text)<=80 and text==text.strip() and text.isprintable()


class Lexicon:
    def __init__(self, data):
        if (not isinstance(data,dict) or data.get('schema')!='digloq.lexicon.draft-1'
                or not all(valid(data.get(k)) for k in ('language','domain','revision'))
                or not isinstance(data.get('entries'),list) or not 1<=len(data['entries'])<=5000):
            raise ValueError('辞書形式が不正です')
        self.meta={k:data[k] for k in ('language','domain','revision')}
        self.exact={}
        self.groups={}
        ids=set()
        for entry in data['entries']:
            if (not isinstance(entry,dict) or not all(valid(entry.get(k)) for k in ('id','field','word'))
                    or entry['id'] in ids or not isinstance(entry.get('aliases'),list)
                    or len(entry['aliases'])>20 or not all(map(valid,entry['aliases']))
                    or ('reading' in entry and not valid(entry['reading']))):
                raise ValueError('語彙項目またはIDが不正です')
            ids.add(entry['id'])
            field=entry['field']
            for form in [entry['word'],*entry['aliases']]:
                word=normalize('NFC',form)
                if (field,word) in self.exact:
                    raise ValueError('同じ欄で表記が重複しています')
                self.exact[field,word]=entry['id']
            self.groups.setdefault((field,len(entry['word'])),[]).append(entry)

    def review(self, raw, field, *, wide=False):
        if not isinstance(raw,str):
            raise ValueError('文字列が必要です')
        text=normalize('NFC',raw.strip())
        result=dict(raw=raw,field=field,candidates=[],accepted=None)
        if (field,text) in self.exact:
            return dict(result,state='known',entry_id=self.exact[field,text])
        if not (3<=len(text)<=80 and text.isalpha()):
            return dict(result,state='hold')
        limit = 2 if wide and field=='status' and len(text)>=4 else 1
        best = limit
        for entry in self.groups.get((field,len(text)),[]):
            word=entry['word']
            if not word.isalpha():
                continue
            diff=[i for i,(a,b) in enumerate(zip(text,word),1) if a!=b]
            if len(diff)<=best:
                if len(diff)<best:
                    result['candidates'].clear()
                best=len(diff)
                result['candidates'].append(dict(id=entry['id'],word=word,positions=diff))
        n=len(result['candidates'])
        return dict(result,state='hold' if not n else 'review' if n==1 else 'ambiguous')


def suggestions(lex,draft, *, wide=False):
    if lex.meta['language']!='ja' or lex.meta['domain']!='railway':
        raise ValueError('日本語鉄道辞書が必要です')
    if not isinstance(draft,dict) or draft.get('format')!='digloq-draft-1':
        raise ValueError('日次下書き形式が必要です')
    for frame in draft['frames']:
        for index,row in enumerate(frame.get('rows') or [],1):
            for field in ('line','status'):
                raw=row.get(field)
                if not isinstance(raw,str):
                    continue
                review=lex.review(raw,field,wide=wide)
                if review['candidates']:
                    yield dict(file=frame['file'],row=index,**review)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('draft',nargs='?')
    parser.add_argument('--dictionary',default=Path(__file__).with_name('rail.json'))
    parser.add_argument('--wide-status',action='store_true')
    args=parser.parse_args()
    lex=Lexicon(load(args.dictionary))
    if args.draft:
        rows=list(suggestions(lex,load(args.draft),wide=args.wide_status))
    else:
        rows=[lex.review(x,'status') for x in ('列車遅邊','運転見合せ','平常運転','未登録','12:25')]
    print(json.dumps(dict(dictionary=lex.meta,results=rows),ensure_ascii=False,indent=2))
