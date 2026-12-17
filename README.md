# 原画からアニメ調3Dへ　illust-to-blender

**初めに利用枠をご確認ください。** GPT-6.3 Astraを使う手順です。長い作業にはChatGPT ProとPersistent（∞）をおすすめします。どちらも必須ではありません。Plusでも進められますが、5時間枠と週枠があり、Persistentでは早く上限に届くことがあります。共有枠のPro 100・200・500は5時間枠がなく週枠があります。PlusならPersistentをオフにして推論の強さを「中」か「高」にし、今日は正面、次回は斜めというように分けられます。無料のBlenderとこの手順を使う基本制作は、対象のChatGPT有料プランの枠内なら追加料金なしで進められます。

シロタがPlusで長い制作を任せたときは、短い時間で5時間枠に届きました。5時間ずっと使えるという意味ではありません。ひと区切りごとに保存して何日かに分けるのも手です。残りは「設定 → 使用状況」で確認できます。モデルや機能ごとの上限は別にあり得ます。追加購入はこの手順に含みません。

2026年12月17日に [OpenAIの利用枠](https://help.openai.com/en/articles/20001625-understanding-chatgpt-and-codex-shared-usage-limits) と [Persistentの使い方](https://learn.chatgpt.com/docs/long-running-work) を確認しました。今の契約と画面の表示を優先してください。

## 自分の絵で始める

1. PCに [Blender](https://www.blender.org/download/) を入れます。動作確認はWindows版5.3.0です。
2. [この手順をZIPでダウンロード](https://github.com/shirotapandasan/illust-to-blender/archive/refs/heads/main.zip) して展開します。デスクトップのCodexで、`AGENTS.md` と `README.md` のあるフォルダーを開きます。PCのファイルを扱える状態でGPT-6.3 Astraを選びます。
3. 自分で利用できる原画を添付して、下の文を送ります。横や背中の絵があれば一緒に渡してください。正面1枚でも仮の形から始められます。

```text
これを導入して。AGENTS.md と $illust-to-blender を読んでください。
この原画の特徴を三つ教えてから、Blenderでアニメ調の立体を作ってください。
まず正面と斜め45度を並べて、絵と違う所を一つだけ直して見せてください。
原本を残し、次回ここから続けられるようにしてください。
```

**すでに3Dがある場合**は下の文が使えます。

```text
$illust-to-blender を使い、手元の .blend を複製してください。
今の形、骨、表情を保ったまま、線と色を原画に近づけてください。
原画、今の見え方、試作を同じ向きで並べ、仕上げた画像も開いてください。
```

**再開するとき**は同じフォルダーで「work/続き.md と最後の画像を開いて、次の一つから再開して」と送ります。

導入はこのフォルダーで完結します。スキルが一覧に出ない場合も `AGENTS.md` と [SKILL.md](.agents/skills/illust-to-blender/SKILL.md) を読むよう頼めます。他の作業場所でも使いたい人は [Codexのスキルの場所](https://learn.chatgpt.com/docs/build-skills) を参照してください。

## どこを見れば似てくるか

正面も真横もほとんど同じ。それでも斜めを向くと、奥の目の下だけが違って見える。シロタが自分のキャラの頬を前に出して比べたときに起きたことです。

このスキルはシロタが何度も作り直して見つけた確認の手順をAstraに渡します。自分の絵で残したい特徴を伝えたら、まず一緒に正面と斜めを見てください。単色で見ると違うのか、色を戻すと違うのかで、直す場所を絞れます。

| つまずいたら | まず試すこと |
|---|---|
| 正面は似ているのに斜めが違う | [頬の高さと奥行きを別々に比べる](.agents/skills/illust-to-blender/references/shape.md) |
| 顔が人形のように見える | [原画に線がない場所と髪の影を見直す](.agents/skills/illust-to-blender/references/look.md) |
| 腕が服を通り抜ける | [最初の一コマと前後を調べる](.agents/skills/illust-to-blender/references/motion.md) |
| 今日はここまでにしたい | [次に開くファイルと採用した案を残す](.agents/skills/illust-to-blender/references/resume.md) |

## 入っているもの

原画を見てどこをどう造形するか決めるのは担当AIです。ユーザーは比較画像を見て「うちの子に見えるか」を選べます。スキルに加えてBlenderで動く [三つの補助コード](.agents/skills/illust-to-blender/references/tools.md) が入っています。

- `shape.py` は原画から読み取った寸法で、編集できる仮形と二段階の明暗を作ります。
- `views.py` は同じカメラで複数の角度を撮り、1案または2案を見比べられるページを作ります。
- `motion.py` は動かした部品の交差候補と足裏の高さを指定した範囲で調べます。

キャラクターの原画、完成モデル、音声、学習済みの重みは含みません。一枚の絵に写っていない形には推定が入ります。完成度や日数は資料、利用枠、用途で変わります。VRMの読み書きや外部アプリでの再生は目的に応じた別の環境が必要です。基本の造形・描画に有料の3D生成サービスや別契約のAPIは使いません。

## 動作を確かめたい方へ

操作をAIに任せる場合はこの節を飛ばせます。テストでは仮の幾何形状を作り、正面と斜めの外形差、隠した部品、表面の交差、最終コマ、入力保護を検査します。出力先は毎回新しい名前にしてください。

```text
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P tests/smoke.py -- work/check-01
```

## ライセンス

Copyright © 2026 シロタ。手順とコードを [GNU GPL v3.0以降](LICENSE) で公開します。手元で使う原画やモデルの利用条件は各素材の権利者の指定に従ってください。キャラを含む自分の作業ファイルをこのリポジトリに追加する必要はありません。
