# PC環境の比較試験

[表の境界判定](CELL.md)から選んだ合成720件の回帰試験。利用者の画像や実行ファイルは含まない。初回は下記の固定画像だけで実行できる。Python 3.12の仮想環境を推奨。ZIPは展開先、Gitは lab/migration/20261228 で実行する。

```sh
python -m pip install numpy==2.3.5 Pillow==13.0.0
python -m rounding.platform_check
```

Windowsでは python の代わりに py -3.12、macOSでは python3.12 も使用できる。固定画像の試験にフォントは不要。依存関係を用意した後はネット接続不要。出力は標準出力のみ。保存するときだけ --output 名前.json を付ける。既存ファイルは上書きしない。

## 描画差も調べる場合

NotoSansCJK-Regular.ttc、NotoSansCJK-Bold.ttc、NotoSerifCJK-Regular.ttc、NotoSerifCJK-Bold.ttc を同じフォルダーに用意して指定する。拡張子やフォントの版に注意。

```sh
python -m rounding.platform_check --fonts "フォントのあるフォルダー" --output report.json
```

Linuxの標準配置 /usr/share/fonts/opentype/noto では --render でも実行できる。固定画像と再描画を別々に確認する。

- fixed はLinux基準と、同じRGB画素・同じ見本を使った現環境の比較。
- render は同じ現環境で、固定画像から再描画した画像と見本に入れ替えたときの比較。画面キャプチャやOS標準描画を含まない。
- different は境界位置、手動ラベル・理由、自動ラベル・理由のいずれかが異なる件数。正解率ではない。differences の配列はこの順。changed_rows と changed_refs は画素が異なる入力数と見本数。
- 終了コード0は判定一致、1は判定差または実行エラー、2はフォント不足または引数不備。画素だけが異なる場合も判定が同じなら0。render がなければ再描画は未実施。

## 実測記録

|環境|固定画像で判定差|再描画で画素差|再描画で判定差|
|---|---:|---:|---:|
|Linux x86_64・基準と同一構成|0/720|0/720|0/720|
|同じLinuxでゴシック標準だけを明朝に差し替えた動作確認|0/720|180/720|46/720|
|Windows・macOS|未検証|未検証|未検証|

書体差し替え時は見本12枚中3枚も変化した。OS間の差を測った結果ではない。スマホ実機・製品全体は対象外。

4書体×5色×縦3位置×JPEG品質2種×6条件。Linux基準は linux/reference.json と linux/pixels.npz の組。環境情報、フォントと画素アーカイブのSHA-256、期待値を記録した。OS名・版、CPUアーキテクチャ、依存ライブラリをJSONに含める。端末名やファイルパスは収集しない。

開発用の確認は python -m unittest rounding.test_platform 。新しい基準を別途作る場合のみ --build 新規ディレクトリ を指定し、--baseline で選ぶ。環境間の比較では配布した同一の基準を使い、自分の環境で上書きしない。
