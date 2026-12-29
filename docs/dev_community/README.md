# DEV Community の原稿

Zenn と Qiita の原稿をもとにした英語版です。どちらも下書きで、投稿は me が行います。

| 順番 | 原稿 | 日本語の原稿 |
|---|---|---|
| 1 | [When should a tiny OCR say "I read it"?](01-decision-boundary.md) | [Zenn](../../articles/digloq-decision-boundary.md) |
| 2 | [Porting a Python decision function to Rust without changing a single score](02-python-to-rust.md) | [Qiita](../qiita/digloq-python-to-rust.md) |

## 投稿の手順

1. DEV の設定で Basic Markdown を選び、新規投稿に、先頭の `---` から末尾まで貼り付けて下書き保存する
2. プレビューで数式、表、画像を確認し、Publish を選ぶ。連載名は `Digloq Development Notes`
3. 1 を公開したら、2 の最後の一文に 1 の URL を付ける

画像はコミットを固定した GitHub の URL なので、アップロードは要りません。`ai_disclosure_level` はこれまでの記事と同じ `some_ai` にしてあります。投稿時に確認してください。

2 のコードは [samples/python-to-rust](samples/python-to-rust/) と同じ内容で、Linux で実行しました。数値の出どころは [Zenn・Qiita の原稿](../qiita/README.md#数値の出どころ)と同じです。
