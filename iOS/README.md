# Digloq Spot 0.1 ｜ iPhone 用 PWA

[設置用 ZIP をダウンロード](https://github.com/okamasaya/OCaIR/raw/main/iOS/Digloq-Spot-iPhone-PWA.zip)

画像を指で囲んで似たものを探す機能と、正常な見本からの変化を表示する機能を試せます。試作版です。オフライン Chromium で再起動と練習画像を確認済みです。iPhone 実機での確認はこれからです。

## 設置する方へ
ZIP は iOS に直接インストールするファイルではありません。index.html、sw.js、manifest.webmanifest、small.png、spot.png の5ファイルを同じ専用ディレクトリに置き、HTTPS で配信します。GitHub のファイル閲覧画面では動作しません。更新時は sw.js と index.html のキャッシュ名を一緒に変更してください。

## iPhone で使う方へ
1. Safari で設置先の URL を開き、共有メニューから「ホーム画面に追加」を選びます。「Webアプリとして開く」が表示されたらオンにします。
2. ホーム画面のアイコンからオンラインで一度起動し、「オフライン準備完了」を確認します。
3. 機内モードで Wi-Fi もオフにして起動し、「練習画像で試す」を選んでください。

アプリ本体をブラウザに保存します。選択画像や判定結果は自動保存しません。サイトデータ消去や容量不足で再接続が必要になる場合があります。
