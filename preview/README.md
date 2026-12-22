# 0.3 見本スタジオ

[Android 軽量版 APK](https://github.com/okamasaya/OCaIR/raw/main/preview/OCaIR-0.3-studio.apk) ｜ [試験結果と制約](../docs/clear-report.md)

登録した半角英数字の見本で照合する試験版。前回の見本を JSON 保存してから更新する。コピー・TXT 保存後のクリアと手動破棄を追加。元写真、出力先、登録見本、OS のコピー履歴は残る。日英 OCR 版とは同じパッケージで併存不可。実機確認待ち。

SHA-256 69657c0f3ebf538a40a0c098b2cb367a533ac0bee6014003f9778b5f33027fb1

# OCaIR Android 0.2 撮影プレビュー

[軽量版 APK](https://github.com/okamasaya/OCaIR/raw/main/preview/OCaIR-camera-lite.apk) ｜ [旧版 0.1](OCaIR-0.1-preview.apk)

軽量版は登録済みの半角英数字の見本だけを使う。0.1 と同じテスト署名。見本はメモリ上にあるため、更新前に JSON を保存する。Android 8 以上と更新済み WebView が対象候補。実機確認待ち。

1. JSON を読み込むか、デモ① → 登録で数字と A、B の見本を用意する。
2. 「撮影して読み取る」を押し、余白を残して明るい背景の1行を撮影する。カメラで確定すると自動照合する。
3. 背景や影が入った場合は文字の周囲を指で囲み「選択範囲を再読取」。似た文字の誤認に注意。
4. カメラ取消時の前回結果維持、機内モード、縦横写真、コピー、JSON 復元も確認する。カメラ起動中に OS がアプリを終了すると未保存の見本は失われる。

OS のカメラアプリへ一時 URI のみを渡す。画像はキャッシュに一時保存し、読込完了、取消、次回起動時に削除する。カメラアプリ独自の保存動作は端末による。

軽量版 SHA-256 be9ef7d93e7abf6733ce138536965464b2ebac7472a687968b1296888513d02e

## 日英 OCR 同梱の検証ビルド

モデルを含む試験用 APK の一般配布は権利確認後とする。prototype で npm ci --ignore-scripts、python build_studio.py、python build.py、python build_camera.py を実行し、[Android ビルド手順](../mobile/README.md)の環境変数に STUDIO_HTML（camera.html の絶対パス）を追加する。PREVIEW_KEY は既存テスト鍵を使う場合だけ指定。未指定なら新規署名。軽量版と同一パッケージのため併存不可。

python fixtures.py の後に python check_camera.py を実行。通信オフの Chromium でカメラ入力に合成 PNG を渡し、自動照合 AB0012、日英 OCR「商品 番号 0012」、取消時の結果維持を確認。実カメラと Android WebView は未確認。
