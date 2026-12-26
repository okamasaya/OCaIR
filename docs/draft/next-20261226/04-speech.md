# 04　スマホでのオフライン読み上げ提案

## すでにある機能

- [Google Lookout](https://support.google.com/accessibility/android/answer/9031274?hl=ja) はカメラのテキストや文書を読み上げる。[Appleの視覚支援](https://www.apple.com/jp/accessibility/vision/) はVoiceOverによるスキャン済み請求書などの読み上げを案内している。
- [Envision Glasses](https://www.letsenvision.com/glasses) は眼鏡型端末で文字を音声化する例。製品ごとの機能、言語、通信条件は異なる。これらの全機能が通信不要という主張はしない。

## 最初の用途

品番の転記中に視線を移さず、確認した文字を一字ずつ聞き直す。例「AB?012」は「エー、ビー、3文字目は要確認、数字のゼロ、いち、に」。未確認候補を正解として読まない。0/O、1/I/l、大文字と小文字は読み分ける。読み上げ用の言い換えは原文、コピー、JSON、学習用正解に反映しない。

通常は確認済みの選択箇所だけを手動で再生する。視覚だけで確認できない場合は「候補を聞く」で未確定であることを先に伝える。再生・停止・再読・速度調整を画面読み上げから操作できるようにする。画面移動、入力差替え、着信、イヤホン切断時は停止し、スピーカーへの自動切替で続けない。機密用途ではイヤホン必須を選べるようにする。

## 実装候補と境界

|環境|処理案|使えない場合|
|---|---|---|
|Android先行|既存Labの確定文字をネイティブ側へ渡し、[TextToSpeech](https://developer.android.com/reference/android/speech/tts/TextToSpeech) で再生。[Voice.isNetworkConnectionRequired()](https://developer.android.com/reference/android/speech/tts/Voice#isNetworkConnectionRequired()) が false で、対象言語が導入済みの声を明示選択|音声未導入、初期化失敗、言語不一致で停止。設定案内と文字表示を残す|
|iPhone・iPad|文字側アプリに [AVSpeechSynthesizer](https://developer.apple.com/documentation/avfaudio/avspeechsynthesizer) を接続し、端末で利用できる日本語音声を確認|端末再起動後にオフライン再生できない声は対象外|
|眼鏡連携|まず対応機器の音声出力をスマホから利用。次にカメラ映像のローカル取得可否を調査|SDK、撮影表示、通信経路、オフライン起動、電力が未確認なら眼鏡単体対応をうたわない|

初回は半角英数字でOCRと発声を個別に検証する。日本語の文章には別途OCRが必要。Androidでは[ML Kit日本語モデルの同梱方式](https://developers.google.com/ml-kit/vision/text-recognition/v2/android?hl=ja)を候補に、サイズ・配布条件・外部通信を確認する。

OS音声を事前に導入して通信なしで動く構成と、音声エンジン・辞書・モデルまでアプリ内に同梱する完全自己完結構成を分ける。前者を先に試す。Androidの外部TTSサービスは別プロセスになり得る。アプリに通信権限がなくてもサービス側の保存・送信は別途点検する。許容できない環境では読み上げを無効化する。音声ファイル生成、履歴保存、クラウドへの自動切替は禁止する。

## 受入試験

1. 必要な音声を準備後、機内モードでWi-Fiを切り、端末再起動から初回発声まで確認。音声未導入の別条件では無断ダウンロードしない。
2. 同じ品番を音声あり・なしで転記し、見逃し数、所要時間、発声待ち、聞き直し回数を比較。合成データを使い、オンライン時もアプリとTTSサービスの通信を別々に調べる。
3. 発声中に停止、画像変更、イヤホン切断を試し、旧文字の再生や音漏れが起きたら機密用途への提供を保留する。
