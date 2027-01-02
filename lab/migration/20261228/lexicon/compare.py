"""Compare two drafts by stable frame and row; the second is not ground truth."""
from collections import Counter
from pathlib import Path
import sys
from lexicon.review import Lexicon, load, suggestions


def compare(first,second):
    lex=Lexicon(load(Path(__file__).with_name('rail.json')))
    def frames(draft):
        if draft.get('format')!='digloq-draft-1':
            raise ValueError('invalid draft')
        result={f['file']:f.get('rows') or [] for f in draft['frames']}
        if len(result)!=len(draft['frames']):
            raise ValueError('duplicate frame')
        return result
    a,b=frames(first),frames(second)
    if first['date']!=second['date'] or a.keys()!=b.keys():
        raise ValueError('different date or frame set')
    counts=Counter()
    for name,rows in a.items():
        for x,y in zip(rows,b[name],strict=True):
            if x['line']!=y['line']:
                raise ValueError('line mismatch')
            counts['rows']+=1
            counts['different_status']+=x['status']!=y['status']
    for wide in (False,True):
        status=[s for s in suggestions(lex,first,wide=wide) if s['field']=='status']
        tag='wide' if wide else 'strict'
        counts[tag]=len(status)
        counts[tag+'_forms']=len({s['raw'] for s in status})
        counts[tag+'_match']=sum(any(c['word']==b[s['file']][s['row']-1]['status']
                                  for c in s['candidates']) for s in status)
    counts['line_candidates']=sum(s['field']=='line' for s in suggestions(lex,first))
    return dict(counts)


if __name__=='__main__':
    print(compare(load(sys.argv[1]),load(sys.argv[2])))
