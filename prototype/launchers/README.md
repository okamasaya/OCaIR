# OCaIR 0.4 Preview ｜ macOS・Linux

既存の PC 版 HTML に OS 別の起動ファイルを添えた検証用パッケージ。ネイティブアプリのインストールやサーバー起動は不要。日英 OCR とサンプル3枚は HTML に含まれる。処理はブラウザ内で行う。

## 利用者向け

ZIP をローカルフォルダへ展開する。どちらの OS でも OCaIR-PC.html を Chrome 系ブラウザで直接開ける。起動ファイルと HTML は同じフォルダに置く。

- macOS は Finder で OCaIR.command を開く。Chrome、Edge、Safari の順で探す。macOS の保護機能でスクリプトが開けない場合は、設定を変更せず HTML をブラウザで開く。Safari は未検証。
- Linux は展開先の端末で `sh ./ocair.sh` を実行する。Chromium 系を優先し、Firefox、既定アプリの順に試す。実行属性が失われても sh から起動できる。GUI 環境が必要。

画像選択後は「まとめて認識」を押す。貼付は Mac で ⌘+V、Linux で Ctrl+V。動作確認は「サンプル3枚」→「1行」→「まとめて認識」→「Excel (.xlsx)」。保存内容を確認してから作業データを破棄する。詳細は同梱の desktop.md を参照。

ローカル HTML の実行制限や WebAssembly の非対応で認識できない場合は、現行版の Chrome / Chromium で試す。機密画像を使う前にサンプルで動作を確認する。

## 開発者向け

[PC 版手順](../desktop.md)で作成済みの OCaIR-PC.html を prototype に置き、prototype で python launchers/package.py を実行する。既存ファイルをZIPにまとめるだけで、OCRの再ビルドは行わない。生成物は手元の検証用。モデルを含む一般配布前に再配布条件を確認する。
