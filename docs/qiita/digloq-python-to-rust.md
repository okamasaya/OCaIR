# Pythonの判定処理をRustに移すとき、得点まで一致させる手順と3つの落とし穴

Pythonで動いている小さな判定処理を、Rustの共有ライブラリに置き換えます。目標は、速くすることの前に、**結果を1つも変えないこと**です。

題材は、開発中の文字認識ツール[Digloq](https://github.com/okamasaya/OCaIR)の判定部分です。20×32の白黒画像を見本と比べ、「確定」か「保留」かを決めます。この記事のコードは、要点が見えるように書き直した単体版で、外部のcrateは使いません。

先に、つまずいた点をまとめます。

1. しきい値ちょうどの判定は、小数の丸めで変わる
2. 切り捨てを「いつ」行うかで、言語間の結果がずれる
3. 「Rustで49倍」の一部は、Pythonのままでも得られた

動作確認の環境は、Linux、Python 3.13.18、NumPy 2.5.5、Rust 1.97.0です。WindowsとmacOSでは試していません。

## 1. 基準になるPython版

```python:reference.py
import numpy as np

def judge(q, rq, refs, ratios):
    """q: 640個のbool、refs: (n, 640)のbool。戻り値は (判定, 全候補の得点)"""
    d = [float(np.count_nonzero(q != m)) / 640 + 0.35 * abs(rq - r)
         for m, r in zip(refs, ratios)]
    order = sorted(range(len(d)), key=d.__getitem__)  # 安定ソート。同点は番号順
    if len(d) < 2:
        return -1, d
    if d[order[0]] > 0.14:
        return -2, d
    if d[order[1]] - d[order[0]] < 0.035:
        return -3, d
    return order[0], d
```

一番近い見本までの距離が0.14以下で、2番目との差が0.035以上なら、その見本の番号を返します。それ以外は負の番号で、保留の理由を返します。

判定だけでなく**全候補の得点も返す**のがポイントです。判定だけを比べると、「たまたま同じ答えになった」違いを見逃します。

## 2. Rust版

640画素を80バイトに詰め、XORで異なる画素を数えます。

```rust:matcher.rs
use std::slice;

const BYTES: usize = 80; // 20 x 32 画素 = 640 ビット

fn distance(a: &[u8], ra: f64, b: &[u8], rb: f64) -> f64 {
    let h: u32 = a.iter().zip(b).map(|(x, y)| (x ^ y).count_ones()).sum();
    h as f64 / 640.0 + 0.35 * (ra - rb).abs()
}

/// 戻り値: 0以上=確定した見本の番号、-1=見本不足、-2=遠い、-3=次点と近い、-9=不正な入力
#[no_mangle]
pub unsafe extern "C" fn judge(
    q: *const u8, rq: f64, refs: *const u8, ratios: *const f64, n: usize, out: *mut f64,
) -> i32 {
    if q.is_null() || refs.is_null() || ratios.is_null() || out.is_null() || n > 62 {
        return -9;
    }
    let q = slice::from_raw_parts(q, BYTES);
    let refs = slice::from_raw_parts(refs, BYTES * n);
    let ratios = slice::from_raw_parts(ratios, n);
    let out = slice::from_raw_parts_mut(out, n);
    let valid = |r: f64| r > 0.0 && r < 100_000.0; // NaN もここで落ちる
    if !valid(rq) || !ratios.iter().all(|&r| valid(r)) {
        return -9;
    }
    for i in 0..n {
        out[i] = distance(q, rq, &refs[i * BYTES..(i + 1) * BYTES], ratios[i]);
    }
    let mut order: Vec<usize> = (0..n).collect();
    order.sort_by(|&i, &j| out[i].total_cmp(&out[j])); // 安定ソート。同点は番号順
    if n < 2 {
        -1
    } else if out[order[0]] > 0.14 {
        -2
    } else if out[order[1]] - out[order[0]] < 0.035 {
        -3
    } else {
        order[0] as i32
    }
}
```

結果をそろえるために、次の点を合わせています。

- **計算の順序**：`h / 640 + 0.35 * |差|` を、Pythonと同じ順に`f64`で計算する。小数の足し算は、順序を変えると最後の桁が変わることがある
- **同点の扱い**：Pythonの`sorted`は安定ソートなので、Rustも安定な`sort_by`を使う。`sort_unstable_by`にすると、同点のときの順番が保証されない
- **NaN**：比較がすべて偽になるので、`r > 0.0 && r < 100_000.0`の形で書けば一緒に弾ける。Python版には入力検査がないので、ここだけは意図して動作を変えている

ビルドはこれだけです。

```sh
rustc -O --edition 2021 --crate-type cdylib matcher.rs -o libmatcher.so
```

`-o`のファイル名は、macOSなら`libmatcher.dylib`、Windowsなら`matcher.dll`にします。

## 3. 無作為に2万回比べる

```python:compare.py
import ctypes
import sys
from collections import Counter
import numpy as np
from reference import judge

lib = ctypes.CDLL(sys.argv[1])
P = ctypes.c_void_p
lib.judge.argtypes = [P, ctypes.c_double, P, P, ctypes.c_size_t, P]
lib.judge.restype = ctypes.c_int32

def rust(q, rq, refs, ratios):
    n = len(refs)
    pq = np.packbits(q)
    pr = np.packbits(refs, axis=1) if n else np.zeros(1, np.uint8)
    ra = np.array(ratios if n else [1.0], dtype=np.float64)
    out = np.zeros(max(n, 1))
    code = lib.judge(pq.ctypes.data, rq, pr.ctypes.data, ra.ctypes.data, n, out.ctypes.data)
    return code, out[:n].tolist()

rng = np.random.default_rng(20261229)
count, bad = Counter(), 0
for _ in range(20_000):
    base = rng.random(640) < 0.5
    n = int(rng.integers(0, 7))
    refs, ratios = np.zeros((n, 640), bool), []
    for i in range(n):
        m = base.copy()
        m[rng.choice(640, int(rng.integers(0, 130)), replace=False)] ^= True
        refs[i] = m
        ratios.append(0.6 + float(rng.choice([0, 0, 0.1, 0.4, rng.uniform(-0.09, 0.3)])))
    py, rs = judge(base, 0.6, refs, ratios), rust(base, 0.6, refs, ratios)
    bad += py != rs          # 判定と全候補の得点を、丸めずに比べる
    count[min(py[0], 0)] += 1
print("不一致:", bad)
print("確定 {0}、見本不足 {1}、遠い {2}、次点と近い {3}".format(*(count[k] for k in (0, -1, -2, -3))))
for r in (float("nan"), 0.0):
    print("縦横比", r, "->", rust(base, r, np.zeros((2, 640), bool), [1.0, 1.0])[0])
```

```sh
python compare.py ./libmatcher.so
```

```text
不一致: 0
確定 7803、見本不足 5695、遠い 1601、次点と近い 4901
縦横比 nan -> -9
縦横比 0.0 -> -9
```

見てほしいのは2行目です。**どの分岐にも十分な件数が入っているか**を必ず確認します。全部が「遠い」になる乱数で2万回一致しても、確定の処理は1回も試されていません。

比較は`py != rs`で、得点を丸めずに比べています。`np.isclose`のような許容幅を使うと、次に書く境界の問題が隠れます。

`np.packbits`は、先頭の画素をバイトの最上位ビットに入れます。今回は両方の画像を同じ順で詰めて数えるだけなので向きは影響しませんが、Rust側で画素の位置を扱うなら、そろえる必要があります。

## 落とし穴1：しきい値ちょうどの判定

0.035は、2進数の小数では正確に表せません。計算上の差がちょうど0.035になる組を2万通り作り、「0.035未満」と判定される数を数えます。正しくは0件です。

```python:ties.py
import numpy as np

def below(T):
    """差がちょうど0.035になる2万組のうち、「0.035未満」と判定された数"""
    n = 0
    for h in range(200):              # 異なる画素の数
        for r in range(100):          # 縦横比の差は 0.1 に固定
            near = T(h) / T(640) + T(0.35) * abs(T(1) - T((1000 + r) / 1000))
            far = T(h) / T(640) + T(0.35) * abs(T(1) - T((1100 + r) / 1000))
            n += bool(far - near < T(0.035))
    return n

def below_int():
    n = 0
    for h in range(200):
        for r in range(100):
            near = 20_000_000 * h + 4480 * (r * 1000)
            far = 20_000_000 * h + 4480 * ((r + 100) * 1000)
            n += far - near < 448_000_000
    return n

print("float64:", below(np.float64), "/ 20000")
print("float32:", below(np.float32), "/ 20000")
print("整数   :", below_int(), "/ 20000")
```

```text
float64: 7652 / 20000
float32: 8847 / 20000
整数   : 0 / 20000
```

わざと境界に置いた組なので、実際にこの割合で間違うわけではありません。手元の公開データでは、9,564文字のうち10文字が境界に一致していました。

ここから言えることは2つあります。

- 移植のついでに`f64`を`f32`へ変えない。境界での判定が変わる
- 端末や言語をまたいで同じ判定にしたいなら、整数で持つ

整数版は、縦横比を100万分の1単位で持ち、式全体を128億倍しています。0.035は448,000,000、0.14は1,792,000,000になり、比較に誤差が入りません。ただし、縦横比を丸める分だけ元の式とは別の規則になります。**移植と同時に入れず、版を分けて切り替える**のが安全です。

## 落とし穴2：切り捨てる順番

画像を白黒に分ける処理で、JavaScript版とPython版の結果がずれていました。どちらも「明るさの最小と最大の中間で分ける」処理です。

```python:rounding.py
import numpy as np

rgb = np.array([[1, 1, 100], [55, 55, 55], [100, 100, 100]])
v = rgb @ [3, 6, 1] / 10       # 明るさ: 10.9, 55.0, 100.0
gray = np.floor(v)

early = (gray.min() + gray.max()) / 2   # 先に切り捨ててから、しきい値を計算
late = (v.min() + v.max()) / 2          # 小数のまま、しきい値を計算
print("先に切り捨て:", early, gray < early)
print("後で切り捨て:", late, gray < late)
```

```text
先に切り捨て: 55.0 [ True False False]
後で切り捨て: 55.45 [ True  True False]
```

真ん中の画素が、片方では文字、もう片方では背景になります。

実際の切り出し処理で1,500枚を比べると、白地に黒の600枚はすべて一致し、色つきの600枚で115枚、雑音入りの300枚で34枚がずれました。**見やすいテスト画像だけでは見つかりません。** 色つき、低コントラスト、雑音入りを最初から混ぜておくのがよさそうです。

順番をJavaScript版に合わせると全件が一致しました。ただし、一致したほうが正確とは限りません。別の1,500枚での追試では、正解数は元のPython版が809、合わせた版が789でした。どちらを正式な動作にするかは、互換性と正解数を別々に見て決めます。

## 落とし穴3：何が速くしたのか

本体の273件の判定で、時間の中央値を比べました（31回、1コア）。

| 実装 | 中央値 | 基準との比 |
| --- | ---: | ---: |
| Python（1件ずつ） | 5.14 ms | 1 |
| NumPy（80バイトに詰めて一括） | 1.54 ms | 3.3 |
| Rust（640バイトのまま） | 0.182 ms | 28 |
| Rust（80バイト） | 0.105 ms | 49 |

「Pythonをまとめて計算に直した版」と「Rustでデータを詰めない版」を間に挟むと、49倍の内訳が見えます。Pythonのままでも3.3倍になり、同じ詰め方でRustにするとさらに14.6倍です。見本が少ない条件なので、呼び出しの手間が大きいNumPyには不利な比較です。

さらに、画像の準備と画面の更新まで含めた操作全体では、4.92 msが4.12 msになっただけでした。短縮は16%で、そのうち約9%は、Python版で同じ計算を二度していた無駄を直した分です。

移植の前に、全体の中でその部品が占める時間を測っておくと、期待しすぎずに済みます。今回Rustに移す主な理由は、速さではなく、PCとスマホで同じ判定の実装を共有することです。

## 移植の手順のまとめ

1. Python版の入力と出力を、正常、境界、異常の場合について固定する
2. Rust版に同じ入力を与え、判定と全候補の得点を、丸めずに比べる
3. 分岐ごとの件数を見て、試験が偏っていないか確かめる
4. 一致した部品だけを切り替える。Python版は比較相手として残す
5. 仕様の変更（整数化、丸めの統一）は、移植と混ぜずに後で行う

コードは[サンプルのフォルダ](https://github.com/okamasaya/OCaIR/tree/main/docs/qiita/samples/python-to-rust)に置いてあります。本体のRust実装と比較プログラムは[移行の記録](https://github.com/okamasaya/OCaIR/tree/main/lab/migration/20261228)にあります。

判定のしきい値そのものをどう決めたかは、Zennの記事に書きました。

[「読めた」と言ってよい境界を、実験データのように決める](https://zenn.dev/okamasaya/articles/digloq-decision-boundary)
