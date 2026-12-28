---
type: Plan
status: ready
steps: # 上から実行順
  add-guidance: todo # 2 つの SKILL.md に、自分のリポジトリのメモを先に読む案内を足す
  review-usage: todo # 使った結果を見て、広げる・続ける・やめるを決める
  wrap-up: todo
---

# リポジトリごとのメモを 2 つのスキルで試す 実装プラン

作成元: `tools/` の `plans/skill-tools-repo-aware/`（Step 5）。このプランだけで進められるように、要ることは書き写してある。

スキルの本文は、多くのリポジトリからの FB で最大公約数に近づき、リポジトリごとの細かい内容が抜け落ちる。skill-tools 0.44.0 から、元のスキルの `repo-notes/<repo_id>/` に置いた Markdown（メモ）のうち、導入先のリポジトリの分だけを配れる。ただし、`SKILL.md` に案内が無いとメモは読まれない。案内を 2 つのスキルにだけ置き、役に立つかを確かめる。

## やること

- **add-guidance**: `claude-cli-use` と `claude-agent-sdk` の `SKILL.md` に、「`repo-notes/` に自分のリポジトリの分があれば、作業の前に読む。無ければそのまま進む」と案内を足す。
- **review-usage**: `add-guidance` を含む `skills/` が push され、アンブレラの `main` のポインタも進んだ日（報告事項に書く）から 1 か月後か、メモが合わせて 3 件になった時点の早いほうで、下の「見ること」を調べ、ほかのスキルへ広げるか、2 つで続けるか、やめるかをユーザーと決める。

**着手条件（`add-guidance`）**: `tools/` の `skill-tools/.gitignore` に `repo-notes/` の行がある版が push され、アンブレラの `origin/main` のポインタもそこまで進んでいること。GitHub から取る古い skill-tools は、元のこの行を見てメモを外す。無いうちにメモを push すると、全リポジトリのメモがすべての導入先に配られる。2026-12-28 の時点では満たしていない。アンブレラのルートで次を実行し、`repo-notes/` が出れば満たしている。

```sh
git fetch origin && git -C tools fetch origin
git -C tools show "$(git rev-parse origin/main:tools):skill-tools/.gitignore" | grep '^repo-notes/'
```

## 読むべきファイル・実行推奨Grep

**使ってよい基準を確かめるため（優先度: 高）**

- 読む: [tools/skill-tools/docs/repo-notes.md](../../tools/skill-tools/docs/repo-notes.md) — メモにしてよい 3 つの条件、書き方、棚卸しの基準の正本

**案内を置く場所を決めるため（優先度: 高）**

- 読む: `plugins/cc-knowledge/skills/claude-cli-use/SKILL.md` — 「前提条件」の節
- 読む: `plugins/cc-knowledge/skills/claude-agent-sdk/SKILL.md` — 冒頭の、言語ごとのファイルへ振り分ける所

**結果を見るため（優先度: 中。`review-usage`）**

- 実行: `skill-tools notes list`・`skill-tools feedback list claude-cli-use --all`・`skill-tools feedback list claude-agent-sdk --all`

## 触るファイル

### 変更

- `plugins/cc-knowledge/skills/claude-cli-use/SKILL.md`・`plugins/cc-knowledge/skills/claude-agent-sdk/SKILL.md` — 案内と `meta.version`

### 新規

- 同じ 2 つのフォルダの `CHANGELOG.md` — 使う側の判断が変わるため

## 決定事項・注意点／落とし穴

| 決定                                                                           | 理由                                                                                                                                                  |
| ------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------- |
| 2 つのスキルだけで試す                                                         | 案内の無いスキルのメモは読まれないので、案内を置くスキルを選ぶことが乱用の歯止めになる                                                                |
| 案内は 2〜3 行にし、書いてよい基準は写さない                                   | 毎回読まれる。基準の正本は `docs/repo-notes.md`、要点は `skill-tools-cli` スキルにある                                                                |
| 自分の分かどうかは、フォルダ名と `origin` の `owner/repo`（小文字）で見分ける  | 設定やプラグインとしての導入で、ほかのリポジトリの分も入っていることがある。別名（`skill-tools.yaml` の `repo_id`）を使うリポジトリでは、その値を見る |
| ほかのリポジトリの分は参考とし、自分のメモや本文と食い違えば自分の側を優先する | 前提になる版や制約が違う                                                                                                                              |
| 案内に `skill-tools notes show` を必須の手順として書かない                     | skill-tools を入れていない導入先でも動くようにする。`repo-notes/` が無ければ何もしない                                                                |
| 見本のメモは置かない                                                           | 見本のために書いたメモは 3 つの条件を満たさない。実際に要るメモが出たときに、使った側のリポジトリが書く                                               |

- `AI-skills` は公開リポジトリ。push すると、メモの本文とリポジトリ名が公開される。
- どちらのスキルも `allowed-tools` を絞っていて、`git remote` は入っていない。自分の分しか無ければ `origin` を調べずに読む、と書き、余計な許可の確認を増やさない。
- link 方式と `--global` では、元にメモがあってもフォルダに入らない。導入時の `note:` が `notes show` を案内するので、`SKILL.md` には書かない。

**見ること（`review-usage`）**

- メモが書かれたか。書かれたものは 3 つの条件を満たすか。
- メモを読んだことで、同じ調査や失敗を避けられた例があるか。

1 つ目は `notes list` で分かる。2 つ目は記録に残らないので、FB の本文を見たうえで、メモを書いたリポジトリでの経験をユーザーに聞く。

メモが 1 件も無ければ、その間に 2 つのスキルが使われたかをユーザーに聞く。使われていて 0 件なら案内を外し、使われていなければ期間を延ばす。役立った例があれば、次に案内を置くスキルを 1 つずつ理由付きで選ぶ。まとめて全スキルには広げない。

## ルール更新ポイント

- 広げると決めたら、`tools/skill-tools/docs/repo-notes.md` の「読む」に、案内を置くスキルの選び方を足す（`tools/` の別のコミット）。

## 進め方

- **実行主体**: メイン。
- 検証（`add-guidance`）: 隔離した `claude -p`（アンブレラの [skill-dogfooding](../../maintenance/plugin/skills/skill-dogfooding/SKILL.md) の `run_dogfood.py`）で、メモが無い、自分の分だけある、ほかのリポジトリの分もある、の 3 通りを試す。自分の分だけを読み、無ければ止まらずに進めばよい。
  - `run_dogfood.py` はプラグインのフォルダを読む。`plugins/cc-knowledge` を一時フォルダに複製し、そこに確認用のメモを置いて `--plugin-dir` に渡す。`skills/` には置かない。
  - 作業フォルダは `git init` し、`origin` を付ける。`--allow "Bash(git remote:*)"` を渡す。
  - `claude-cli-use` は自動で起動しないので、`/cc-knowledge:claude-cli-use <依頼>` の形にする。メモを読むかだけを見る依頼にし、中で `claude` を動かさない。
  - 導入時に自分の分だけが入ることは、skill-tools のテストで確かめてあるので見ない。
- コミット前に [changing-skills-and-tools](../../maintenance/plugin/skills/changing-skills-and-tools/SKILL.md) の手順で下流を確かめる。
- `add-guidance` が終わったら、`review-usage` を `paused` にして待つ。

## 報告事項

## 完了記録
