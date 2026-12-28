# スマホ向け OCR 技術調査と実機試験案

[要件](requirements.md) MOB-00・MOB-01／[基本設計](basic-design.md) M01〜M03。ソースとライセンスの一次調査。実機測定・採用決定は未実施。

> **2026-12-28 追記**　開発は PC から始め、タブレット、スマホの順に広げる。端末では [Rust 共通コア](rust-migration.md) を使い、Python は含めない。下の候補は、Rust から呼び出せるかを確認項目に加えて比較する。Android 実機での試験は、Rust コアを端末に移す段階で行う。

## AS_sniper から引き継ぐ設計

調査対象 [AS_sniper 6276309](https://github.com/okamasaya/AS_sniper/tree/6276309def465b773403a20b23902389a6815084)。既存アプリは変更しない。

| 確認箇所 | 判断 |
|---|---|
| shot_app.py の PickOverlay、RegionFrame | 選択と枠の確認を分ける操作をタッチ向けに再設計。PySide6 の部品は移植しない |
| shot_core.py の read_region、check_region、write_region | 左・上・右・下の順と境界検査を引き継ぐ。画面用の最小幅・高さ20pxは小さい文字の切り出しに流用しない |
| shot_winapi への依存、HotkeyFilter、撮影日程 | Windows のホットキーや定時撮影は端末版から外す。初回入力は保存済みスクショ |
| requirements.txt | PySide6、Pillow、jpholiday は既存アプリの依存関係。スマホ配布物の必須依存にはしない |

画面上の矩形 [100,80,220,120] で撮った120×40の画像では、画像上の対象は [0,0,120,40]。原点が既知で等倍のときだけ差し引く。倍率や撮影範囲が不明なら自動移行せず再選択する。コードの直接転用は権利確認後に判断する。

## 候補と配布条件

初回試作は Android 実機1台を仮の基準とする。iOS も実行可能な形式を優先する。OS の採用は未確定。

| 候補 | 用途と制約 | 確認した条件 |
|---|---|---|
| [PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR/blob/main/LICENSE) | PC で日本語対応の軽量な検出・認識モデルを選び、辞書と前後処理を固定。ONNX 変換後の文字列・座標の差を確認 | コードは Apache-2.0。重み・辞書・教材の再配布可否は個別確認 |
| [ONNX Runtime Mobile](https://onnxruntime.ai/docs/tutorials/mobile/) | Android と iOS で同一モデルを動かす第一候補。単体では OCR にならない。CPU で演算子と形状を検証後に量子化を比較。Rust からの呼び出し方と、各 OS 向けの作成手順を確認 | [MIT](https://github.com/microsoft/onnxruntime/blob/main/LICENSE)。著作権・許諾表示と同梱依存物を確認 |
| [tessdata_fast](https://github.com/tesseract-ocr/tessdata_fast#readme) | 印刷文字の比較用。整数化済みで追加学習の出発点にできない。エンジンと端末用ラッパーは別途必要 | [Apache-2.0](https://github.com/tesseract-ocr/tessdata_fast/blob/main/LICENSE)。配布時にライセンス文、該当する NOTICE、変更表示を点検 |
| 固定位置の数字照合 | 自作見本のみで計器を読む比較対象。汎用 OCR は読み込まない | 見本・フォントの利用条件を記録 |

版固定後に依存物、取得元、ハッシュ、ライセンス、同梱文書を台帳化する。未確認の重みは配布しない。

## A07 実施手順

1. 実機名、OS、RAM、アプリ・モデル版、画面輝度、空き容量、初期温度を記録する。評価前に合格値を決める。
2. 日英混在、先頭ゼロ、回転、空欄、英字混入、位置ずれの正解付き画像をローカルに準備。アプリ導入後、初回起動前に通信を切る。
3. M01〜M03 を通し、編集後のコピー一致、対象外の要確認、権限拒否時の復帰を記録する。初回モデル取得の通信要求が出れば不合格。
4. 同一画像で全面、範囲限定、専用方式を比較する。初回と反復を分け、処理時間中央値・95パーセンタイル、ピークメモリ、容量、CER、完全一致率、対象外誤受入率を記録する。
5. 0.7 で同一時間・同一件数の電池消費と温度変化、PC からのモデル導入、端末からの候補移行を追加。未測定値はゼロにしない。
