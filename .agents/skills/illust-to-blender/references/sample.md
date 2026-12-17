# ふたばペンギンで試す

利用者が見本・サンプルを頼んだ場合の手順。原画を要求せず、形の指定ファイルも作らせない。依頼が自分のキャラの制作なら直接そちらへ進む。

1. この配布物の `README.md` と `sample.py` がある場所を確認する。スキルだけを別の場所へコピーしている場合は、利用者が取得した配布元のフォルダーを先に探す。見つからなければ [配布元](https://github.com/shirotapandasan/illust-to-blender) のZIPに同梱されることを案内する。別の同名リポジトリは使わない。
2. 既にあるBlender実行ファイルを探す。WindowsではProgram Files内のBlender Foundation、macOSではアプリケーションのBlender.app、LinuxではPATHなどを確認する。作業中のBlenderを閉じず、別プロセスで実行する。
3. 新規の保存先を選ぶ。次のコマンドを配布物のルートで実行する。パスは実環境のものに置き換える。PowerShellで引用した実行ファイルの前には `&` を付ける。

```text
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P sample.py -- --out work/futaba
```

4. 作成された `index.html` と正面・斜めの画像を実際に開いて比べる。他の2枚、`futaba.blend` と保存メモも確認する。最初の回答で画像を並べ、次に開くファイルへリンクする。作業中は簡易表示、F12は仕上げの描画。静止モデルであり、リグやアバターの登録は含まれない。
5. マフラーの色を変える依頼は、元のフォルダーを残して下のようにする。コード全体の再生成は不要。正面同士、斜め同士で変更箇所を確認する。

```text
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P sample.py -- --out work/futaba-blue --scarf "#46B8DA"
```

既存の出力先や誤った色を指定した場合は実行を止める設計。すでに作ったものがあるなら空き番号を選び、使った名前と次の一歩を作業ルートの `work/続き.md` に残す。各出力フォルダーにも短い保存メモがある。

見本が作れた理由を聞かれたら、コードで頭・羽・葉・小物を組み立ててカメラを動かした例と説明する。自分のキャラクターに進むときは元絵を見て個別に造形し直す。ここでの形や比率は持ち越さない。
