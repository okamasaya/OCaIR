# 論文（LaTeX）

| 版 | PDF | ページ数 |
|---|---|---|
| レター | [letter/digloq_letter.pdf](letter/digloq_letter.pdf) | 4 |
| Full paper（詳細版、第 1 版） | [fullpaper/digloq_fullpaper.pdf](fullpaper/digloq_fullpaper.pdf) | 7 |

既存の公開データの再集計と、2026-12-28 の Rust 照合部品の検証をまとめた。境界の評価は合成画像だけで行った。

## ビルド

TeX Live（LuaLaTeX、jlreq）が必要。このフォルダで実行する。

```bash
latexmk -lualatex -outdir=letter letter/digloq_letter.tex
latexmk -lualatex -outdir=fullpaper -jobname=digloq_fullpaper fullpaper/digloq_fullpaper_v1.tex
```

Full paper の tex は版ごとに別のファイルとして残し、PDF は上書きする。`preamble.tex` と `references.tex` は両方で共有する。

## 数値の再計算

`experiments/` にプログラムを置いた。

- `boundary.py`、`numeric.py`: NumPy だけで動く。入力は `lab/desktop/scores.json.gz`
- `figs.py`: 上に加えて Matplotlib
- `speed.py`: 先に [lab/migration/20261228](../lab/migration/20261228/README.md) で `compare.py --generate` を実行する
- `segmentation.py`: 同じ場所で共有ライブラリを作る。Node.js と Pillow も使う。件数は、入っている書体で変わる
