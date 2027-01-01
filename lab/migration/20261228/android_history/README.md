# Digloq History 0.1

Android 8 以上の試験用アプリ。既存の Lab と異なるパッケージ org.digloq.history。個人のファイルを開く機能やOCRはありません。付属の合成見本だけを使用します。

1. APKをインストールし、機内モードで「計測を始める」を押します。
2. 見本8件での基準、496件の履歴なし、同じ496件の履歴100件を順に表示します。
3. 3回ほど繰り返し、最後の2条件の中央値、P95、平均割当を比べます。端末名とOSは画面上部に出ます。計測結果を残す場合は手動で画面を撮影してください。

端末でのファイル選択やストレージ読み取りは計測外です。Pythonが生成した固定の transfer-2 のみを対象とし、JavaでJSON解析、チェックサムと履歴・見本の検査、Base64復号を行います。汎用インポーターには使用しないでください。PCの preview と異なり差分計算は含みません。

各条件で予備5回、計測31回。平均割当はARTの art.gc.bytes-allocated の差を31で割った参考値です。別スレッドの割当を含み、最大使用量や常駐量は測りません。GC・端末温度・実行順の影響を受けるため単発の差から結論は出せません。

## 再ビルド

Linux、Python 3.12、NumPy、Java 21、ECJ、Android SDK Platform 35、Build Tools 35、zip、openssl が必要です。BUILD_TOOLS、ANDROID_JAR、ECJ に各パスを指定し、このディレクトリで bash build.sh を実行します。毎回別の試験署名になるため、再ビルド版は旧試験版の削除後にインストールします。

ホスト試験は生成したAPKの assets を一時ディレクトリに展開し、Probe.java と Check.java を org.json 20240303 をクラスパスに加えてコンパイルします。展開先で org.digloq.history.Check を実行します。Android上はOS標準の org.json を使用します。
