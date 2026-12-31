# 文字見本を手動で往復するための世代管理試験

[共通操作・手動移行仕様](../../../../docs/digloq-portability.md)の分岐判断を、Pythonのメモリ内で検証する。Linux上の模擬端末であり、製品GUI、クラウド同期、実機間のファイル送受信は含まない。既存の試作版へこのJSONを取り込まないこと。

## 再現

Python 3.12、NumPy 2.3.5。ZIPの展開先または lab/migration/20261228 で実行。

    python -m samples.demo_transfer
    python -m samples.history_demo
    python -m unittest samples.test_history samples.test_transfer samples.test_legacy

合成見本だけを使用する。出力例は transfer.txt。ファイルの自動保存、端末識別情報の収集、外部通信は行わない。

## 確認前に提示する情報

同じ100見本からPCが20件、スマホが異なる10件を追加した場合、差分は「手元のみ20件、受信のみ10件」。置換による消失を避け、承認した場合だけ手元120件を維持し、受信110件を新しい用途IDの初版として追加する。130件への推測統合はしない。

|状態|承認した場合|
|---|---|
|未登録の用途ID|IDと版を保ったまま追加|
|同一ID・同一版・内容一致|変更なし|
|同一ID・同一版・内容不一致|試読時に拒否|
|履歴で直系と確認でき、前処理も同じで未保存編集なし|置換|
|分岐・旧版・履歴不足・未保存編集・前処理の変更|受信版を別用途に複製|

preview は候補を検査し、apply は確認時に再判定する。取消時は手元の版をそのまま返し、確認中に手元の版や未保存フラグが変われば再確認を要求する。呼出側は対象IDの現在版と未保存状態を渡し、編集バッファと取消履歴を保持する。複製は独立した初版となる。同じ分岐の再複製を防ぐ処理は未実装。

## 交換形式の境界

出力は試験専用 digloq.lab.transfer-2。transfer-1 の旧文字見本v2文字列も読み込み可能。旧版からは前処理を推測せず unknown とし、由来を確認できる場合のみ desktop-floor-1 または studio-midpoint-1 を指定する。自動的な処理切替はしない。見本の順序や数値表記の変化も版の差になる。

外側は最大2,265,536バイト、旧形式の読み込みにも同じ外側上限を適用する。チェックサムはPythonのキー順を固定したJSONのSHA-256で、破損検出用。送信元の認証やRFC 8785対応は行わない。正式な digloq.profile、見本ごとの永続ID・権利情報・統計、原子的なファイル保存、Rust単独でのJSON相互運用は別工程。

## 個人利用での履歴確認

- PCが初版のまま、スマホだけで3回変更して第4版にした場合は、受信側の祖先に初版IDがある。未保存編集がなければ、変更内容を確認して置換または取消を選ぶ。
- 第2版からPCで第3版、スマホで別の第3版と第4版を作った場合は、第2版で分岐したと表示できる。版番号が大きくてもPC側を消さない。
- ancestors は親から新しい順に最大100件の版UUIDを持つ。過去の画像、各版の見本、端末名、操作日時は記録しない。過去版を復元するには旧ファイルを手元に残す。
- 旧試験形式 transfer-0 は直接の親のみを引き継ぐ。履歴の不足を推測で補わない。同じ版IDで履歴も含めて内容が異なるときは拒否する。重複、自分自身、親との不一致、比較時の共通区間の矛盾も拒否する。来歴の真正性は保証しない。

この複数世代の置換候補は、直接の親のみを対象とした手動移行仕様に対する試験案。製品UIには未接続。

## 軽量化試験

samples は標準Base64。1件90バイトを順番に連結する。先頭は半角英数字1バイト、次は整数なら1、浮動小数なら0、続いて縦横比をビッグエンディアンのIEEE 754倍精度8バイト、最後に640画素を先頭から上位ビット順で80バイト。各文字は連続した最大8件、合計496件まで。旧形式は読み込み時に一度変換する。旧アプリに戻す際は Version.legacy_bytes() で見本だけを取り出す。版履歴は含まれない。

差分比較は圧縮したまま実施。Version.references({'A'}) で必要な文字だけ展開する。既定はPython検証。Linuxで次の手順により見本部分の検証だけをRustに切り替えられる。外側のJSON、チェックサム、Base64はPythonで処理する。明示的にRustを選んだ場合、ライブラリが無いとエラーになる。

    python -m samples.bench_transfer
    rustc --edition=2021 --crate-type cdylib -O samples/compact.rs -o samples/digloq_samples.so
    DIGLOQ_SAMPLE_RUST=1 python -m samples.bench_transfer
    DIGLOQ_SAMPLE_RUST=1 python -m unittest samples.test_compact samples.test_history samples.test_transfer samples.test_legacy

Linux、Python 3.12、NumPy 2.3.5。手元495件、受信496件、祖先100件。preview 5回の中央値。ピークは別の1回で tracemalloc を開始して測った追加割当。プロセス全体やネイティブ領域は含まない。

|方式|JSON バイト|中央値 ms|Pythonピーク バイト|
|---|---:|---:|---:|
|106b8a3 の transfer-1|1,913,017|844.114|11,228,301|
|transfer-2 Python|63,776|1.617|241,524|
|transfer-2 Rust検証併用|63,776|0.909|241,576|

旧版の再測定は旧 transfer.py を before_transfer.py として import できる場所に置き、修正済みの生成器で次を実行する。

    python -c 'from samples.bench_transfer import run; import before_transfer; run(before_transfer)'

旧形式からの初回変換、OCR、ファイル入出力、実機での負荷は測定外。形式変更と解析回数削減の効果を含むため、旧版との倍率は言語単独の差を示さない。
