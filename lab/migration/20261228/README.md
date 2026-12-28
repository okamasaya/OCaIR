# Digloq 開発記録 2026-12-28

[当日の判断と測定条件](../../../discussions/chatgpt/handoff_20261228.md)に対応する実験用ソース。製品の既定はPython。半角英数字1行の見本照合と判定をRustに切り替えて比較できる。共通のPython基準を reference/engine.py に置き、デスクトップ側のインポートを整理した。

- Phase 1〜2 は src/distance.rs と src/ranking.rs。640画素を80バイトにまとめ、ラベルごとの最小距離から順位と保留を決める。
- Phase 3 の real.py は非公開試験の手順。実画像・正解表は含めない。
- Phase 4 は benchmark.py と src/bench.rs。PERF.txt は当日の単体測定。実画像由来の集計値も含む。
- Phase 5 は desktop/ と src/desktop.rs。工程記録は desktop/development.csv。共有ライブラリは信頼できるソースからビルドする。

## 合成273件の再現

このディレクトリで実行する。Linux x86_64、Python 3.12、NumPy 2.3.5、Rust 1.85.1、Node.jsとリンカーを使用。Node.jsは旧JS照合と合成データ生成に使用する。生成は初回のみ。既存の baseline.json を使う場合は --generate を外す。verify.py が基準データとPythonソースのハッシュを検査する。

```sh
python -m pip install numpy==2.3.5
python compare.py --generate
python verify.py
python benchmark.py
```

最後の計測はLinux専用。旧JSとPythonで同点順の差が1件ある。判定は同じ。Rustの比較基準はPython。

## デスクトップの接続試験

```sh
python -m pip install PySide6-Essentials==6.8.3
rustc --edition=2021 -O --crate-type cdylib src/desktop.rs -o desktop/digloq_v1.so
python -m desktop.check_cases .
python -m desktop.check_gui
python -m desktop.main
```

最後の起動は画面のある環境で行う。「英数字を教える」でRustを選んで練習を開始する。ライブラリ読込失敗時はPythonに戻る。Windowsでは出力拡張子を .dll、macOSでは .dylib に変更する。両OSは未検証。

文章OCRは別機能。必要なら tesserocr と reference/tessdata/ 配下に jpn.traineddata と eng.traineddata を用意する。desktop/requirements.txt は元の配布想定（NumPy 2.2.6）。desktop/NOTICE.md は元の試用版の依存関係の記録で、本ディレクトリに実行環境やモデルは含まない。
