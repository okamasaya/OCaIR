import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from unittest.mock import patch
from time import perf_counter_ns
from desktop.main import QApplication, Desktop, STYLE, bridge, core

def once(items, refs, flag):
    scores = [core.rank(i, refs) for i in items]
    output = ''.join('?' if len(s)<2 or s[0][0]>.14 or s[1][0]-s[0][0]<.035
                     else s[0][1] for s in scores)
    return output, scores, 'Python'

app = QApplication([])
app.setStyle('Fusion')
app.setStyleSheet(STYLE)
w = Desktop()
w.show()
w.switch(1)
w.rust.setChecked(True)
w.practice()
app.processEvents()
assert w.details.text().startswith('Rust ')
assert w.result.toPlainText() == 'AB?012'
w.result.setPlainText('ABX012')
w.learn_now()
assert w.result.toPlainText() == 'ABX012'
w.revert()
assert w.result.toPlainText() == 'AB?012'
with patch.object(bridge,'load',side_effect=OSError):
    w.run()
    assert '利用不可' in w.details.text() and w.result.toPlainText() == 'AB?012'
print('practice, learn, undo, fallback PASS')
assert bridge.native(w.items,{}) == ('?'*6,[[]]*6)
refs = {k: [v[0]]*8 for k,v in w.refs.items()}
assert bridge.native(w.items,refs) == bridge.evaluate(w.items,refs,False)[:2]
expected = bridge.evaluate(w.items,w.refs,False)[:2]
assert expected == bridge.native(w.items,w.refs) == once(w.items,w.refs,False)[:2]
print('all distances, empty and 8 refs PASS')
modes = [('Python',False,bridge.evaluate),('Python-single',False,once),('Rust',True,bridge.evaluate)]
timings = {name:[] for name,_,_ in modes}
for i in range(104):
    for name,flag,fn in modes[i%3:]+modes[:i%3]:
        w.rust.setChecked(flag)
        with patch.object(bridge,'evaluate',fn):
            start = perf_counter_ns()
            w.run()
            app.processEvents()
            elapsed = perf_counter_ns()-start
        assert w.result.toPlainText() == expected[0]
        assert w.details.text().startswith('Rust ' if flag else 'Python ')
        if i>=5:
            timings[name].append(elapsed/1e6)
for name, times in timings.items():
    print(name,'median_ms',sorted(times)[49],'p95_ms',sorted(times)[94])
