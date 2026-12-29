# Zenn・Qiita の原稿

どちらも下書きです。投稿は me が行います。

| 投稿先 | 原稿 | 内容 | タグ |
|---|---|---|---|
| Zenn | [「読めた」と言ってよい境界を、実験データのように決める](../../articles/digloq-decision-boundary.md) | コンセプト、誤差評価、失敗、Rust を選ぶ理由 | `ocr` `python` `rust` `機械学習` `個人開発` |
| Qiita | [Pythonの判定処理をRustに移すとき、得点まで一致させる手順と3つの落とし穴](digloq-python-to-rust.md) | そのまま動くコードと移植の手順 | `Python` `Rust` `NumPy` `テスト` `画像処理` |

## 投稿の手順

Zenn を先に投稿します。Qiita の末尾に Zenn の URL があるためです。

- **Zenn（GitHub 連携）**: 原稿を連携リポジトリの `articles/` に、[画像](../../images/digloq/)の `boundary-dist.png`、`boundary-trade.png`、`boundary-speed.png` を `images/digloq/` に置き、確認後に `published: true` にする
- **Zenn（Web エディタ）**: 先頭の `---` で囲まれた部分を除いて貼り、画像3枚をアップロードして差し替える
- **Qiita**: 先頭の見出しをタイトル欄に、残りを本文に貼る。画像はない
- Qiita の公開後、Zenn の末尾に Qiita への相互リンクを足す

## 数値の出どころ

- 境界、丸め、速さ: [レターと Full paper](../../report/README.md)
- 正解数 809 と 789: [文字切り出しの互換性と正解数](../../lab/migration/20261228/rounding/README.md)
- Qiita のコード: [samples/python-to-rust](samples/python-to-rust/) を Linux で実行した結果

本文に実画像の結果は載せていません。
