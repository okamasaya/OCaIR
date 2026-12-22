# Digloq（ディグロック）

**不完全だから、育てられる。**

Digloq は、読み取りの失敗を次の改善に生かすという発想から生まれた造語です。画像・文字認識の基盤とリポジトリには OCaIR の名前を残します。公開中の試作版や配布ファイルには OCaIR と表示されます。

> ユーザー自身が、自分の用途に特化した画像認識・文字認識システムをGUIで構築し、育成できる軽量なスタンドアローンアプリケーション。

たとえば、品番の先頭の「0」を「O」と読み違えたら、その部分だけを切り抜き、正しい読み方を登録します。こうした修正を次の画像に生かし、手直しが減ったかを自分で確かめられる製品を目指します。

学習支援の中核に [UC_AutoMaiL](https://github.com/okamasaya/DIY_AutoML) を組み込む計画です。PCで候補を比較し、選んだ設定やモデルをスマホでもオフラインで使えるようにします。現在は文字認識から開発を進めており、UC_AutoMaiL連携と画像認識への拡張は計画段階です。

## 現在試せるもの

[公式サイト](https://okamasaya.github.io/OCaIR/) · [見本スタジオ](https://okamasaya.github.io/OCaIR/studio.html) · [数字専用版](https://okamasaya.github.io/OCaIR/digits.html) · [Android 軽量版](preview/README.md)

画像を端末内で処理する個人開発の文字認識ツールです。無料プロトタイプでは、固定書体の半角英数字を読み取れます。見本スタジオで「デモ① 見本」→「登録」→「デモ② 読取用」→「見本で照合」と進むと、画像を用意せずに試せます。

[PC試作版の開発手順](prototype/desktop.md) · [要件定義](docs/requirements.md) · [実機テスト](mobile/README.md)

公式サイトは [gh-pages ブランチ](https://github.com/okamasaya/OCaIR/tree/gh-pages) のルートから配信します。main の変更は自動反映されません。Web版を更新するときは公開ページのホームへのリンクを維持し、両デモを再確認してください。
