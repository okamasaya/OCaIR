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
    evidence: tuple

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
        changes = '\n'.join(f'正解 {y}　{a} → {b}　{n}件'
                         for (y,a,b),n in sorted(counts.items())) or '判定の変化なし'


        if not self.evidence:
            return changes
        return changes + '\n\n誤認識・保留の記録（検証JSONの見本順、距離は小さいほど近い）\n' + '\n'.join(self.evidence)


def distance_text(value, limit):
    # Keep the comparison side visible even one floating-point step from a limit.
    rounded = f'{value:.6f}'
    if float(rounded) == limit and value != limit:
        for digits in range(7,19):
            longer = f'{value:.{digits}f}'
            if float(longer) != limit:
                return longer
        return repr(float(value))
    return rounded


def decision(output, scores):
    candidates = '、'.join(f'{label} {distance_text(distance,.14)}' for distance,label in scores[:2])
    if len(scores)<2:
        reason = '比較候補不足'
    else:
        gap = scores[1][0]-scores[0][0]
        reason = f'差 {distance_text(gap,.035)}'
        if output=='?':
            if scores[0][0]>.14:
                reason += '／最短距離超過（0.14超）'
            if gap<.035:
                reason += '／候補が近接（差が0.035未満）'
            if scores[0][0]<=.14 and gap>=.035:
                reason += '／保留理由未確認'
    return f'{output}（{candidates}、{reason}）'


def evaluate(plan, chosen, raw, use_rust=False):
    """Yield after small batches so Qt can service events. Last yield is a report."""
    validation = transfer.decode(raw)
    training = {}
    for source,version in [('手元',plan.current), ('受信',plan.incoming)]:
        for row in compact.records(version.samples):
            training.setdefault(row[2:],set()).add((source,chr(row[0])))
    conflicts = []
    truth = {}
    excluded = 0
    numbers = []
    seen = {}
    for number,row in enumerate(compact.records(validation.samples),1):
        features = row[2:]
        if features in seen:
            index, label = seen[features]
            raise ValueError(f'検証用の #{index}（{label}）と #{number}（{chr(row[0])}）は'
                             '同じ画素と縦横比に異なる正解があります。ラベルを確認してください。')
        seen[features] = (number, chr(row[0]))
        if features in training:
            others = sorted(f'{side} {label}' for side,label in training[features]
                            if label != chr(row[0]))
            if others:
                conflicts.append(f'検証 #{number}（{chr(row[0])}）と{"、".join(others)}')
            excluded += 1
            continue
        truth[features] = row
        numbers.append(number)
    notes = []
    if conflicts:
        warning = (f'要確認：除外した{len(conflicts)}件で学習側とラベルが異なります。'
                   + ' ／ '.join(conflicts[:3]))
        if not truth:
            raise ValueError(warning+'。評価できる見本はありません。')
        notes.append(warning)
    if not truth:
        raise ValueError('検証用の見本がすべて学習分と重複しています。別の画像から作成してください。')
    before = plan.current.references()
    after = compact.expand(plan.current.samples + b''.join(chosen))
    if len(before)<2 or len(after)<2:
        notes.append('登録文字が1種類の段階では全件が保留になります。')
    modes = {v.preprocessing for v in (plan.current,plan.incoming,validation)}
    if len(modes)>1 or 'unknown' in modes:
        notes.append('前処理が異なるか不明です。元画像からの認識精度は別途確認してください。')
    inputs = [(label, item) for label, items in compact.expand(b''.join(truth.values())).items()
              for item in items]
    rows = []
    evidence = []
    engines = set()
    for i in range(0,len(inputs),8):
        labels, items = zip(*inputs[i:i+8])
        a, old_scores, first = bridge.evaluate(items,before,use_rust)
        b, new_scores, second = bridge.evaluate(items,after,use_rust)
        engines.update((first,second))
        for j,(y,old,new) in enumerate(zip(labels,a,b,strict=True)):
            rows.append((y,old,new))
            if old != y or new != y:
                evidence.append(f'#{numbers[i+j]} 正解 {y}　幅/高さ {items[j][1]:.6g}\n'
                                f'前 {decision(old,old_scores[j])}\n後 {decision(new,new_scores[j])}')
        yield len(rows),len(inputs)
    yield Report(tuple(rows), excluded, tuple(sorted(engines)), tuple(notes), tuple(evidence))
