# Digloq 次期計画｜2026-12-26 草稿 0.1

**少数の訂正で、同じ用途の別の文字も読みやすくなるか。** 基準見本との差から表示環境の癖を推定し、利用者が確認したことのない文字種にも適用する。読み上げ関連（04・07）は次期参考資料とし、当面の試験から外す。

|読者・作業|資料|
|---|---|
|製品の対象と完了条件|[01 要件](01-requirements.md)|
|共通の変形を推定する方法|[02 基本設計](02-design.md)|
|独立検証・採否の判断|[03 実験計画](03-protocol.md)|
|スマホのオフライン読み上げ|[04 機能提案・公式資料](04-speech.md)|
|Claudeさんの清書用|[05 Letter](05-letter.md) ・ [06 Full Paper](06-full.md) ・ [07 Technical Note](07-note.md)|
|既報と追加検証の境界|[08 引き継ぎ](08-handoff.md)|

[現行要件](https://github.com/okamasaya/OCaIR/blob/main/docs/digloq-requirements.md)と[基本設計](https://github.com/okamasaya/OCaIR/blob/main/docs/digloq-basic-design.md)への追補。現行配布版の仕様は変更しない。以下の各工程は計画段階。

1. PCで初回操作と取消を確認し、同じ合成入力からA〜Dを再現する。Python参照版とRust共通コアの判定を照合する。
2. 比較条件を凍結して未使用画像を評価し、独立集計と突合する。共通操作をタブレットに展開する。
3. スマホへ必要機能を展開し、[手動JSON移行と共通操作](../../digloq-portability.md)を検証する。

用語上「未確認の文字」は基準見本があり、その用途ではまだ訂正・登録していない文字種を指す。未知の文字体系を推定できるという意味は含まない。
