# 原画からアニメ調3Dへ　illust-to-blender

**最初に利用枠をご確認ください。** GPT-6.3 Astraを使う制作手順です。長く任せるならChatGPT ProとPersistent（∞）がおすすめです。Plusでも進められます。Plusは5時間枠と週枠があり、Persistentでは早く上限に届くことがあります。共有枠のPro 100・200・500は5時間枠がなく週枠があります。Plusなら∞をオフにして推論の強さを「中」か「高」にし、日を分けて進める手もあります。無料のBlenderと対象のChatGPT有料プランの枠内で、基本の造形と描画に追加料金はかかりません。

シロタがPlusでPersistentを使ったときは短い時間で5時間枠を使い切りました。5時間続けられるという意味ではありません。残量は「設定 → 使用状況」で確認できます。機能別の上限もあり得ます。条件は2026年12月17日確認。[OpenAIの利用枠](https://help.openai.com/en/articles/20001625-understanding-chatgpt-and-codex-shared-usage-limits) ／ [Persistentの設定](https://learn.chatgpt.com/docs/long-running-work)

## 最初の一体を作ってみる

PCに [無料のBlender](https://www.blender.org/download/) を入れます。デスクトップのCodexで新しい作業フォルダーを開き、GPT-6.3 Astraを選んでください。次のうち好きな方を一つ、コピーして送ります。

### まだ絵がない人は、ふたばペンギンから

```text
GitHubの shirotapandasan/illust-to-blender をここに導入して、見本のふたばペンギンを作って。
```

ふたばペンギンは頭に二枚の葉があるオリジナルの練習用キャラクターです。手元のPCで [見本のコード](sample.py) を動かすと、四つの向きから撮れる立体ができます。画像を自動変換するデモではありません。原画の添付や画像生成は不要です。

### 自分のキャラを作りたい人は、使える絵を1枚添えて

```text
GitHubの shirotapandasan/illust-to-blender をここに導入して、添付の原画からBlenderで3Dモデルを作って。まず正面と斜め45度を見せて。
```

**どこを残せば、うちの子に見える？**　目の形、髪の分け目、左右の違い、描かない線などを言葉で足してみてください。1枚に写らない横顔や背中は仮案から始めます。

**取得できないとき**　[ZIPをダウンロード](https://github.com/shirotapandasan/illust-to-blender/archive/refs/heads/main.zip) して展開し、`AGENTS.md` と `sample.py` があるフォルダーをCodexで開きます。すでにダウンロードした人も、ここからで大丈夫です。

```text
AGENTS.mdを読んで、見本のふたばペンギンを作って。
```

自分の原画があるときは、同じフォルダーで絵を添えて「この絵をBlenderで立体にして、正面と斜め45度を見せて」と頼めます。[全部の依頼文を見る](PROMPTS.md)　／　[コピー用ページをダウンロード後に開く](start.html)

## 見本ができたら、ここを開く

| 開きたいもの | 場所と見方 |
|---|---|
| 正面・斜め・横・背面 | `work/futaba/index.html` をブラウザーで開く。正面で見えないくちばしの厚みとしっぽを確認 |
| 編集できる立体 | `work/futaba/futaba.blend` をBlenderで開く。F12で輪郭と陰影を描画 |
| 4枚の画像 | 同じフォルダーの `front.png`、`angle45.png`、`side.png`、`back.png` |
| 次に試す内容 | 同じ場所の `続き.md`。再実行時は新しいフォルダー名を使います |

見本を作ったら、色を一か所変えてみましょう。

```text
元の版を残して、マフラーだけ水色に変えて。正面と斜め45度を前後で見せて。
```

## 自分のキャラの背中まで決める

元絵が1枚でも始められます。横顔や小物の向きを決めたいときは、先にキャラクターシートを用意します。自分で描いても、元絵を添えて画像を作れるChatGPTに頼んでもかまいません。

```text
この絵を基準に、3D制作に使うキャラクターシートを1枚の画像にしてください。正面・斜め45度・真横・背面の全身を左から順に並べます。頭の大きさ、足の高さ、配色、小物の左右をそろえてください。見えない部分は仮案として、画像とは別に教えてください。
```

足裏と頭の高さ、小物の左右、背中の模様を確認し、気に入ったシートと元の絵をCodexに渡します。画像生成は任意で、利用できる範囲や上限はアカウントによって変わります。

**[シート用の詳しい文、左右の直し方、3D制作に渡す文をまとめて見る](PROMPTS.md)**

## なぜこの手順を配るのか

正面も真横も同じ輪郭なのに、斜めを向くと奥の目の下だけが変わる。シロタが自分のキャラで頬を前に出してみたときに気づいたことです。だから最初から斜めも並べます。

何度も直す中で分かったことを、次の人が最初の一体から使えるようにしました。原画のどこを大切にするかを伝えて、出てきた絵を見比べてください。単色でも違うのか、色を戻すと違うのかで直す場所を絞れます。

| 困ったとき | 最初の一手 |
|---|---|
| 正面は似ているのに斜めが違う | [頬の高さと奥行きを別々に比べる](.agents/skills/illust-to-blender/references/shape.md) |
| すでに3Dがある、もう少し絵に寄せたい | [顔と骨を保って目元の線と髪の影を見直す](.agents/skills/illust-to-blender/references/look.md) |
| 腕が服を通り抜ける | [最初の一コマと前後を調べる](.agents/skills/illust-to-blender/references/motion.md) |
| 日を分けて作りたい | [保存して次に戻る方法](.agents/skills/illust-to-blender/references/resume.md) |

次の回も同じフォルダーを開きます。

```text
work/続き.md と直近の比較を開いて、前回の続きから進めて。
```

## 何が入っているか

[Codexのスキル](.agents/skills/illust-to-blender/SKILL.md) と見本のコード、[三つの補助コード](.agents/skills/illust-to-blender/references/tools.md) です。スキルが一覧に出ないときも、AGENTS.mdとSKILL.mdを読むよう頼めます。[Codex公式のスキルの使い方](https://learn.chatgpt.com/docs/build-skills)

- `shape.py` は読み取った寸法から仮の立体と二段階の陰影を作ります。
- `views.py` は同じカメラで1案または2案を複数の角度から比べるページを作ります。
- `motion.py` は指定した部品の交差候補と足裏の高さを調べます。

原画を見て個別の形を考えるのは担当AIです。出来上がりや日数は資料と作業内容によって変わります。見本は静止モデルです。画像1枚でアニメーションや配信用の設定まで自動で仕上がるわけではありません。VRM化や別アプリの確認は目的に合った別の環境が必要です。

公開物は手順とコードです。シロタとメイメイの原画、3Dモデル、音声や動画は含みません。原画と作業中のデータをGitHubに投稿する必要はありません。

## 手動で試す場合だけ

WindowsのBlender 5.3.0で検査しました。Blenderの実行ファイルがPATHにない場合は `blender` を実行ファイルの場所に置き換えます。PowerShellでパスを引用するときは先頭に `&` を付けます。既存の場所を上書きしないため出力先には未使用の名前を使ってください。

```text
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P sample.py -- --out work/futaba
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P sample.py -- --out work/futaba-blue --scarf "#46B8DA"
```

検査は `tests/smoke.py` で行えます。外部Pythonや外部パッケージの追加は不要です。

```text
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P tests/smoke.py -- work/check-01
```

## ライセンス

Copyright © 2026 シロタ。手順とコードは [GNU GPL v3.0以降](LICENSE) で公開しています。手元で使う絵やモデルの利用条件は各素材の権利者の指定に従ってください。
