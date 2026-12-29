---
title: "Porting a Python decision function to Rust without changing a single score"
published: false
description: "A small runnable example: compare every score over 20,000 random cases, then look at three traps in thresholds, rounding order, and speed claims."
tags: rust, python, testing, numpy
series: "Digloq Development Notes"
ai_disclosure_level: some_ai
---

I replaced a small Python decision function with a Rust shared library. Before making it fast, I wanted to **change none of the results**.

The function comes from [Digloq](https://github.com/okamasaya/OCaIR), an offline OCR tool I am building. It compares a 20×32 black-and-white glyph with templates and either accepts one or holds the answer for a person to check. The code here is a standalone rewrite that shows the idea, with no external crates.

Three things caught me out:

1. Floating-point rounding decides what happens exactly at a threshold.
2. *When* you truncate a value can make two languages disagree.
3. Part of "49 times faster in Rust" was available without leaving Python.

I ran everything on Linux with Python 3.13.18, NumPy 2.5.5, and Rust 1.97.0. I have not tried it on Windows or macOS.

## 1. The Python reference

`reference.py`

```python
import numpy as np

def judge(q, rq, refs, ratios):
    """q: 640 bools, refs: (n, 640) bools. Returns (decision, all scores)."""
    d = [float(np.count_nonzero(q != m)) / 640 + 0.35 * abs(rq - r)
         for m, r in zip(refs, ratios)]
    order = sorted(range(len(d)), key=d.__getitem__)  # stable sort: ties keep index order
    if len(d) < 2:
        return -1, d
    if d[order[0]] > 0.14:
        return -2, d
    if d[order[1]] - d[order[0]] < 0.035:
        return -3, d
    return order[0], d
```

It returns a template's index when the closest one is within 0.14 and the runner-up is at least 0.035 further away. Negative numbers say why the answer was held.

It also returns **every candidate's score**. If you only compare decisions, you miss the cases where two versions reach the same answer by luck.

## 2. The Rust version

This packs 640 pixels into 80 bytes and counts differing pixels with XOR.

`matcher.rs`

```rust
use std::slice;

const BYTES: usize = 80; // 20 x 32 pixels = 640 bits

fn distance(a: &[u8], ra: f64, b: &[u8], rb: f64) -> f64 {
    let h: u32 = a.iter().zip(b).map(|(x, y)| (x ^ y).count_ones()).sum();
    h as f64 / 640.0 + 0.35 * (ra - rb).abs()
}

/// Returns the accepted template index (>= 0), or why it was held:
/// -1 = too few templates, -2 = too far, -3 = runner-up too close, -9 = invalid input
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
    let valid = |r: f64| r > 0.0 && r < 100_000.0; // NaN fails here too
    if !valid(rq) || !ratios.iter().all(|&r| valid(r)) {
        return -9;
    }
    for i in 0..n {
        out[i] = distance(q, rq, &refs[i * BYTES..(i + 1) * BYTES], ratios[i]);
    }
    let mut order: Vec<usize> = (0..n).collect();
    order.sort_by(|&i, &j| out[i].total_cmp(&out[j])); // stable sort: ties keep index order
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

A few details keep the results identical:

- **Order of operations.** `h / 640 + 0.35 * |difference|` is computed in `f64` in the same order as in Python. Reordering floating-point operations can change the last digit.
- **Ties.** Python's `sorted` is stable, so the Rust side uses the stable `sort_by`. `sort_unstable_by` does not guarantee the order of equal elements.
- **NaN.** Every comparison with NaN is false, so `r > 0.0 && r < 100_000.0` rejects it along with the other bad values. The Python version has no input check, so this is one deliberate difference.

Build it with:

```sh
rustc -O --edition 2021 --crate-type cdylib matcher.rs -o libmatcher.so
```

Name the output `libmatcher.dylib` on macOS or `matcher.dll` on Windows.

## 3. Compare 20,000 random cases

`compare.py`

```python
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
    bad += py != rs          # decision and every score, no tolerance
    count[min(py[0], 0)] += 1
print("mismatches:", bad)
print("accepted {0}, too few templates {1}, too far {2}, runner-up too close {3}".format(*(count[k] for k in (0, -1, -2, -3))))
for r in (float("nan"), 0.0):
    print("aspect ratio", r, "->", rust(base, r, np.zeros((2, 640), bool), [1.0, 1.0])[0])
```

```sh
python compare.py ./libmatcher.so
```

```text
mismatches: 0
accepted 7803, too few templates 5695, too far 1601, runner-up too close 4901
aspect ratio nan -> -9
aspect ratio 0.0 -> -9
```

Look at the second line. **Check that every branch got a decent number of cases.** If your random inputs all land in "too far", 20,000 matches tell you nothing about the accept path.

The comparison is a plain `py != rs`, with no rounding. A tolerance such as `np.isclose` would hide the next problem.

`np.packbits` puts the first pixel in the most significant bit. That does not matter here, because both glyphs are packed the same way and only counted. It will matter if the Rust side ever needs pixel positions.

## Trap 1: values exactly on the threshold

0.035 has no exact binary representation. This script builds 20,000 pairs whose margin should be exactly 0.035 and counts how many are judged to be below it. The right answer is zero.

`ties.py`

```python
import numpy as np

def below(T):
    """Of 20,000 pairs whose margin is exactly 0.035, count those judged below it."""
    n = 0
    for h in range(200):              # differing pixels
        for r in range(100):          # ratio gap fixed at 0.1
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
print("integer:", below_int(), "/ 20000")
```

```text
float64: 7652 / 20000
float32: 8847 / 20000
integer: 0 / 20000
```

These pairs were put on the boundary on purpose, so this is not how often real inputs go wrong. In my published data, 10 of 9,564 characters landed exactly on the boundary.

I took two rules from this:

- Do not switch from `f64` to `f32` as part of a port. Decisions at the boundary will change.
- If you need identical decisions across devices and languages, store integers.

The integer version keeps the aspect ratio in millionths and multiplies the whole formula by 12.8 billion. The thresholds become 448,000,000 for 0.035 and 1,792,000,000 for 0.14, and the comparison is exact. Rounding the ratio does make it a slightly different rule, so **ship it as a separate version, not inside the port.**

## Trap 2: when you truncate

The step that turns an image into black and white gave different results in JavaScript and Python. Both split pixels at the midpoint between the darkest and the brightest value.

`rounding.py`

```python
import numpy as np

rgb = np.array([[1, 1, 100], [55, 55, 55], [100, 100, 100]])
v = rgb @ [3, 6, 1] / 10       # luminance: 10.9, 55.0, 100.0
gray = np.floor(v)

early = (gray.min() + gray.max()) / 2   # truncate first, then take the midpoint
late = (v.min() + v.max()) / 2          # take the midpoint from the exact values
print("truncate early:", early, gray < early)
print("truncate late: ", late, gray < late)
```

```text
truncate early: 55.0 [ True False False]
truncate late:  55.45 [ True  True False]
```

The middle pixel is ink in one version and background in the other.

In the real glyph-cutting code, I compared 1,500 images. All 600 black-on-white images agreed. Of 600 colored images, 115 differed, and so did 34 of 300 noisy ones. **Clean test images will not show you this.** Mix in color, low contrast, and noise from the start.

Matching JavaScript's order made every image agree. Agreement is not accuracy, though. In a separate run on another 1,500 images, the original Python version got 809 right and the matched version got 789. Look at compatibility and accuracy separately before choosing the official behavior.

## Trap 3: what actually made it faster

These are median times for 273 decisions in the real tool (31 runs, one core).

| Implementation | Median | Speedup |
| --- | ---: | ---: |
| Python, one at a time | 5.14 ms | 1 |
| NumPy, packed into 80 bytes and batched | 1.54 ms | 3.3 |
| Rust, 640 bytes per glyph | 0.182 ms | 28 |
| Rust, 80 bytes per glyph | 0.105 ms | 49 |

The two middle rows break the 49 apart. Packing and batching gives 3.3 without leaving Python, and moving that same layout to Rust gives another 14.6. There are few templates per decision here, so call overhead puts NumPy at a disadvantage.

For the whole operation, including image preparation and the screen update, 4.92 ms became 4.12 ms. That is 16%, and about 9% was available just by removing a ranking that the Python version computed twice.

Measure how much of the total your function takes before you port it. My main reason for moving this to Rust is to share one implementation between PCs and phones.

## The procedure

1. Freeze the Python version's inputs and outputs for normal, boundary, and invalid cases.
2. Feed the same inputs to Rust and compare decisions and all scores, without rounding.
3. Count the cases per branch to make sure the test is not lopsided.
4. Switch over only the parts that match. Keep the Python version as the reference.
5. Leave changes to the rules, such as integer scores or a new truncation order, for later.

The files are in the [sample folder](https://github.com/okamasaya/OCaIR/tree/main/docs/dev_community/samples/python-to-rust). The tool's real matcher and comparison scripts are in the [migration record (in Japanese)](https://github.com/okamasaya/OCaIR/tree/main/lab/migration/20261228).

The first article in this series covers how I chose the threshold itself.
