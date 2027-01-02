"""Paired checks of labeled glyphs. No registration, persistence or network."""
from collections import Counter
from dataclasses import dataclass
from desktop import bridge
from samples import compact, transfer


@dataclass(frozen=True)
class Report:
    rows: tuple
    excluded: int
    backends: tuple
    notes: tuple

    def summary(self):
        n = len(self.rows)
        lines = [f'評価 {n}件 ／ 学習分と重複し除外 {self.excluded}件 ／ {", ".join(self.backends)}']
        for i, stage in [(1, '統合前'), (2, '統合後')]:
            correct = sum(r[0] == r[i] for r in self.rows)
            held = sum(r[i] == '?' for r in self.rows)
            lines.append(f'{stage}　正解 {correct}/{n}（{correct/n:.1%}）　誤認識 {n-correct-held}　保留 {held}')
        gains = sum(a != y == b for y,a,b in self.rows)
        losses = sum(a == y != b for y,a,b in self.rows)
        lines.append(f'新たに正解 {gains}件 ／ 正解から外れた見本 {losses}件')
        return '\n'.join(lines+list(self.notes))

    def details(self):
        counts = Counter(row for row in self.rows if row[1] != row[2])
        return '\n'.join(f'正解 {y}　{a} → {b}　{n}件'
                         for (y,a,b),n in sorted(counts.items())) or '判定の変化なし'


def evaluate(plan, chosen, raw, use_rust=False):
    """Yield after small batches so Qt can service events. Last yield is a report."""
    validation = transfer.decode(raw)
    training = {row[2:] for version in (plan.current, plan.incoming)
                for row in compact.records(version.samples)}
    truth = {}
    excluded = 0
    for row in compact.records(validation.samples):
        features = row[2:]
        if features in training:
            excluded += 1
            continue
        if features in truth:
            raise ValueError('同じ画素と縦横比に異なる正解があります。検証用の見本を確認してください。')
        truth[features] = row
    if not truth:
        raise ValueError('検証用の見本がすべて学習分と重複しています。別の画像から作成してください。')
    before = plan.current.references()
    after = compact.expand(plan.current.samples + b''.join(chosen))
    notes = []
    if len(before)<2 or len(after)<2:
        notes.append('登録文字が1種類の段階では全件が保留になります。')
    modes = {v.preprocessing for v in (plan.current,plan.incoming,validation)}
    if len(modes)>1 or 'unknown' in modes:
        notes.append('前処理が異なるか不明です。元画像からの認識精度は別途確認してください。')
    inputs = [(label, item) for label, items in compact.expand(b''.join(truth.values())).items()
              for item in items]
    rows = []
    engines = set()
    for i in range(0,len(inputs),8):
        labels, items = zip(*inputs[i:i+8])
        a, _, first = bridge.evaluate(items,before,use_rust)
        b, _, second = bridge.evaluate(items,after,use_rust)
        engines.update((first,second))
        rows.extend(zip(labels,a,b,strict=True))
        yield len(rows),len(inputs)
    yield Report(tuple(rows), excluded, tuple(sorted(engines)), tuple(notes))
