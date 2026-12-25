# Digloq Lab 0.6 Android 試用版
[APKをダウンロード](./Digloq-Lab-0.6.apk?raw=true) ・ [PC版手引き](./PC.md)

Android 8以上と更新済みのAndroid System WebViewを推奨。APKを端末で開きます。既存のSpotとは別アプリです。試験署名はビルドごとに異なるので、再インストール前に必要な見本を書き出してください。

1. 機内モードで「練習画像で試す」を押し、下にスクロールします。
2. AB?012をABX012に訂正し「見本に追加」で確認します。「直前の変更を戻す」も試せます。
3. 「見本を保存」で端末内にJSONを書き出し、終了後に「見本を開く」で読み込みます。PC版0.6と同形式です。
4. 自分の画像で始める際は練習用見本を全消去します。背景が均一で字間のある半角英数字1行を用意し、画像を選んで正解を入力、登録後に同じ書体の別画像を試します。直接撮影は未対応です。
5. 誤差評価のσは比較用です。かんたん画面は固定条件です。詳細はPC版の手引きを参照してください。

通信権限なし。自動保存なし。終了やOSによるプロセス破棄で未保存データは消えます。クリップボード、保存したファイル、キーボードやOSの管理領域は対象外です。画面キャプチャ抑止を設定しています。

## ビルド
Linux、Java 21、ECJ、Android SDK Platform 35とBuild Tools 35、Python 3、zip、opensslを使用。環境変数ECJ、ANDROID_JAR、BUILD_TOOLSを各jarとツールディレクトリに設定し bash build.sh を実行。PC版HTMLをprepare.pyで変換します。lab.invalid は同梱HTML専用の仮想URLです。python3 test.py はPlaywrightと/usr/bin/chromiumを使い、Android保存処理を模擬します。端末上のファイル選択、コピー、再起動後の読み込みは実機確認が必要です。
