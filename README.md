# Digloq（ディグロック）

[確認した見逃し・誤認識と対処方法](docs/known-limits.md)

[撮影・範囲指定のコツと、見本を登録する前の注意点](docs/capture-guide.md)

| 試用版 | 入手先 | 試せること |
|---|---|---|
| PC · Lab 0.6 | [ZIP](https://github.com/okamasaya/OCaIR/raw/main/lab/desktop/Digloq-Lab-0.6.zip) / [手順](lab/desktop/) | 半角英数字1行の読み取り、見本の追加、誤差評価、画像比較 |
| Android · Lab 0.6 | [APK](https://github.com/okamasaya/OCaIR/raw/main/lab/android/Digloq-Lab-0.6.apk) / [手順](lab/android/) | PC版と同じ形式の見本を端末内で利用 |
| iPhone・iPad · Spot 0.4 | [ZIP](https://github.com/okamasaya/OCaIR/raw/main/iOS/spot-0.4/DigloqSpot-Apple-0.4.zip) / [手順](iOS/spot-0.4/) | 見本検索と正常画像との比較。XcodeまたはSwift Playgroundsで開きます |

[意見交換の案内・投稿ひな形](discussions/)

**不完全だから、育てられる。**

Digloq は、読み取りの失敗を次の改善に生かすという発想から生まれた造語です。画像・文字認識の基盤とリポジトリには OCaIR の名前を残します。公開中の試作版や配布ファイルには OCaIR と表示されます。

> ユーザー自身が、自分の用途に特化した画像認識・文字認識システムをGUIで構築し、育成できる軽量なスタンドアローンアプリケーション。

たとえば、品番の先頭の「0」を「O」と読み違えたら、その部分だけを切り抜き、正しい読み方を登録します。こうした修正を次の画像に生かし、手直しが減ったかを自分で確かめられる製品を目指します。

製品版は、本体をRustで作り直す方針です。読む、直す、登録する、保存するという基本の操作は、Pythonを入れなくても動く形にします。Pythonは、PCで学習モデルを探すUC_AutoMaiLなどの拡張機能と、新しい部品の検証に使います。PCを基準に、タブレット、スマホへ同じ操作を広げ、学習データは利用者がファイルで手動で移します。

Windowsでは [AS_sniper](https://github.com/okamasaya/AS_sniper) で必要な範囲を撮り、DigloqのGUIから見本にする部分を選べるようにします。学習支援の中核に [UC_AutoMaiL](https://github.com/okamasaya/DIY_AutoML) を組み込む計画です。まず「この読み取りを確定してよいか」をPCで評価し、次に前処理や認識方法の選択を最適化します。利用者が選んだ設定やモデルをスマホでもオフラインで使えるようにします。現在は文字認識から開発を進めており、UC_AutoMaiL連携と画像認識への拡張は計画段階です。

[Digloq 製品要件定義書](docs/digloq-requirements.md) で、撮影から教材作成、比較、採用、復元までの流れと受入条件を定めています。

[共通操作・手動移行仕様案](docs/digloq-portability.md) にPCからタブレット・スマホへの展開と、見本JSONの往復手順をまとめています。

[Digloq 基本設計書](docs/digloq-basic-design.md) には、画面遷移、AS_sniper と UC_AutoMaiL の連携、教材と実行版の管理、受入試験との対応をまとめています。

[Rust 移行計画](docs/rust-migration.md) に、移す順番、切り替えの条件、今の状態をまとめています。

## 現在試せるもの

公開中の試用版は、すべてRustへ移行する前の試作です。

**Digloq Spot 0.1**　[Android 試験版 APK をダウンロード](https://github.com/okamasaya/OCaIR/raw/main/spot/Digloq-Spot-0.1.apk) · [Android 版の手順](spot/README.md) · [iPhone 版（PWA）一式と設置手順](iOS/)

画像上の見本を囲んで似たものを探したり、正常時の見本と比べて変化した場所を確認できます。Android 8 以降を想定したテスト署名版で、実機検証前です。起動後は「練習画像で試す」から始められます。

[公式サイト](https://okamasaya.github.io/OCaIR/) · [見本スタジオ](https://okamasaya.github.io/OCaIR/studio.html) · [数字専用版](https://okamasaya.github.io/OCaIR/digits.html) · [Android 軽量版](preview/README.md)

画像を端末内で処理する個人開発の文字認識ツールです。無料プロトタイプでは、固定書体の半角英数字を読み取れます。見本スタジオで「デモ① 見本」→「登録」→「デモ② 読取用」→「見本で照合」と進むと、画像を用意せずに試せます。

[PC試作版の開発手順](prototype/desktop.md) · [OCR 技術別冊](docs/requirements.md) · [実機テスト](mobile/README.md)

公式サイトは [gh-pages ブランチ](https://github.com/okamasaya/OCaIR/tree/gh-pages) のルートから配信します。main の変更は自動反映されません。Web版を更新するときは公開ページのホームへのリンクを維持し、両デモを再確認してください。


リリース時にはDigloqという名称にする予定です。
Digloq — Imperfect by design. Grown by you.
