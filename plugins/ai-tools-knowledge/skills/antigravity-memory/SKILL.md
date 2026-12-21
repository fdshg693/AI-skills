---
# Sources (fetched 2026-12-22 via the antigravity-docs skill, raw Markdown twins
# at https://antigravity.google/docs/<path>.md — see that skill's docs_url_map.md
# for the current fetch rule):
#   https://antigravity.google/docs/rules
#   https://antigravity.google/docs/customization-discovery
#   https://antigravity.google/docs/migration/workflows-to-skills
#   https://antigravity.google/docs/commands/learn
#   https://antigravity.google/docs/cli/gcli-migration
# (docs/rules-workflows and docs/ide/rules returned 404 on 2026-12-22.)
# Depends on: antigravity-docs skill — re-fetch the sources above to refresh this
# reference when the docs change.
name: antigravity-memory
description: Guides placement and authoring of persistent Agent context in Google Antigravity — AGENTS.md / GEMINI.md, workspace Rules (.agents/rules), global rules (~/.gemini/), rules.json manifests, legacy Workflows, and the /learn command. Use when deciding what belongs in each mechanism, explaining how/when Antigravity reads these files (parent-folder discovery, subfolders, reload timing, size limits), or troubleshooting why a rule isn't applied. Not for Agent Skills (use antigravity-skills) or general Antigravity features (use antigravity-docs).
meta:
  tag: []
  requires_repo_tools: none
  requires_env: none
  dependencies: none
  requires_install: none
  requires_hooks: none
  requires_skills: antigravity-docs, antigravity-skills
  status: stable
  description: no description
  version: 1.1.1
---

# Antigravityのメモリ設計（AGENTS.md / GEMINI.md / Rules）

Google Antigravity がプロジェクト知識を「記憶」する仕組みは、公式ドキュメント上では
**Rules** に一本化されている。`AGENTS.md`・`GEMINI.md`（frontmatter 不要、常時有効）と
`.agents/rules/*.md`（frontmatter で発火方式を選ぶ）が、ワークスペースとグローバルの
2 スコープで読まれる。旧来の **Workflows** は非推奨で、Skills への移行が案内されている。
このスキルは、どこに何を書くべきかの判断と、読み込みの範囲・タイミング・上限の説明を行う。

## 最重要: 仕組みの全体像

| 機能                       | 場所                                                                                                     | スコープ                                       | 向いている内容                         |
| -------------------------- | -------------------------------------------------------------------------------------------------------- | ---------------------------------------------- | -------------------------------------- |
| ワークスペース context     | `<dir>/AGENTS.md`・`<dir>/GEMINI.md`（`<dir>/.agents/` 直下も可）                                        | ワークスペース + 親フォルダ（repo ルートまで） | クロスツール共通の常時有効な指示       |
| ワークスペース Rules       | `<dir>/.agents/rules/*.md`（旧 `.agent/rules/` も対応）                                                  | 同上                                           | 条件付きの規約（glob・モデル判断など） |
| グローバル（単体ファイル） | `~/.gemini/AGENTS.md`・`~/.gemini/GEMINI.md`・`~/.gemini/config/AGENTS.md`・`~/.gemini/config/GEMINI.md` | 全ワークスペース                               | 個人の全プロジェクト共通の指示         |
| グローバル（モジュール）   | `~/.gemini/config/rules/*.md`（frontmatter 必須）                                                        | 全ワークスペース                               | 条件付きの個人ルール                   |
| プラグイン同梱 Rules       | `~/.gemini/config/plugins/<plugin-folder>/rules/`                                                        | プラグイン有効時                               | 配布する規約                           |
| Workflows（非推奨）        | `.agents/workflows/<name>.md`・`~/.gemini/config/global_workflows/<name>.md`                             | `/workflow-name` 呼び出し時                    | 新規は Skills に書く（下記）           |
| Skills                     | `.agents/skills/<name>/SKILL.md` 等                                                                      | 関連依頼時だけ                                 | 手順・専門ワークフロー                 |

- Skills との切り分けは **antigravity-skills** スキルを使う（本スキルは Rules/context/Workflows 専用）。
- 公式の切り分け: **rule は制約・不変条件**（「検証には必ず `zod`」）、**skill は複数ステップの手順**
  （「DB マイグレーションの流し方」）。
- Rules は**累積**する。見つかったものはすべてプロンプトに入り、上書き・置き換えはしない
  （同名で 1 つが勝つのは Skills とカスタムエージェントだけ）。

## 読み込みの範囲とタイミング（公式記載あり）

- **ワークスペースフォルダから親フォルダをたどり、リポジトリのルートまで**の各階層で
  `AGENTS.md`・`GEMINI.md`・`.agents/` を読む（ルートは `.git` などがあるフォルダ。
  リポジトリ外ならワークスペースフォルダだけ）。
  - ワークスペースフォルダ = App ではプロジェクトに追加した各フォルダ、CLI では `agy` を
    起動したフォルダ + `--add-dir`／`/add-dir` で足したフォルダ。
  - 例: CLI を `services/api/` で起動すると `services/api/.agents/` とルートの `.agents/` の両方が効く。
- **ワークスペースより下のサブフォルダは読まない。** ルートを開いた状態で `src/routes/AGENTS.md`
  を置いても、エージェントがそのフォルダのファイルを読み書きしても読み込まれない。
  - Claude Code のネスト CLAUDE.md（下位ディレクトリのファイルを触ると読む）と挙動が違う。
    類推して説明しないこと。
- **`.agents/rules/` は 1 階層だけ走査する。** `.agents/rules/frontend/react.md` のような入れ子は、
  `.agents/rules.json` の `include_only` で名指ししない限り無視される。
- **再読込: 毎ターンの前に rules と skills を読み直す。** 新規作成・編集はリスタート無しで次のメッセージから効く。
  （CLI の `/skills` 一覧の更新だけは新しい会話か `/skills reload`。）
- `GEMINI.md` と `AGENTS.md` の両方を置いた場合、両方とも読まれる（累積）。どちらを優先するかの記載は無い。
- **CLAUDE.md への対応は公式記載が無い。** 読まれるのは `AGENTS.md` と `GEMINI.md` だけ。

## frontmatter と発火方式

- `AGENTS.md`・`GEMINI.md` は frontmatter 不要で常時有効（`always_on`）。任意で `description`
  （無ければ `summary`）を書くと、予算超過で格下げされたときの要約として使われる。
- `.agents/rules/*.md`・`~/.gemini/config/rules/*.md` は **YAML frontmatter と有効な `trigger` が必須**。
  無い・不正な値（`alwaysOn`・`modelDecision` のような camelCase）だと**黙って捨てられる**。

```yaml
---
trigger: model_decision # 必須: always_on | model_decision | glob | manual
description: "..." # model_decision では必須。他でも推奨
globs: "*.ts, *.tsx" # glob では必須（単数形 glob: も可）
---
```

- **`always_on`** — 毎ターン全文を注入。frontmatter が要らなければ `AGENTS.md` に直接書くのが推奨。
- **`model_decision`** — パスと `description` だけを先に注入し、関連するときに全文を読む（段階的開示）。
- **`glob`** — `globs` のパターンに一致するファイルを扱うときに有効になる。`*` で始まるパターンは
  YAML のエイリアスと解釈されないようクォートする。
- **`manual`** — `@` メンションしたときだけ。**Antigravity CLI はルールのメンションに非対応。**
- Claude Code の `.claude/rules`（`paths` 等）や Cursor の `alwaysApply` のキー名は流用できない。

## ファイル参照・共有・上限

- ルール内の参照は 2 種類（`AGENTS.md`・`GEMINI.md`・`rules/*.md` 共通）:
  - `@[label](path)` — 対象ファイルの中身を**インライン展開**する（frontmatter は除去）。
    相対パスはルールファイル基準、`~/` はホーム。
  - `@filename` — 中身は展開せず、絶対ワークスペースパス（`@/workspace/path`）に書き換えて参照だけを渡す。
- 共有・入れ子の読み込みは `.agents/rules.json`（`entries`・`inherits`・`include_only`・`exclude`。
  ワイルドカード不可）。全プロジェクト共通は `~/.gemini/config/rules.json`。共有リポジトリで
  個人別フォルダを読ませるにはルートの `.gemini/config.json` に `personal_customization_dir`（`{user}` 置換）。
  詳細は公式 `docs/customization-discovery` を確認する。
- **上限は 2 つ**:
  - 1 ファイル **24,000 bytes**（`@[label](path)` 展開後）。超えた分は切り捨て。
  - グローバル + `always_on` のルール全体で **20,000 tokens**。超えると大きいファイルから
    `- <path>: <description>` のポインタに格下げされ、エージェントが必要時に読む。
    格下げに備えて `description` を書いておく。

## Workflows（非推奨）と /learn

- 旧来の Markdown Workflows（`/workflow-name` で呼ぶ手順書。1 ファイル 12,000 文字上限）は**非推奨**。
  手順は Skills（`.agents/skills/<name>/SKILL.md`、`/<skill-name>` でも呼べる）へ移す。
  App 2.12.0 以降は `/migrate-workflows` で移行できる（CLI・IDE には無い。手動移行の手順は公式
  `docs/migration/workflows-to-skills`）。
- 「新しい Workflows」は **Dynamic Workflows**（`/run-workflow`。エージェントが Python スクリプトを書いて
  複数エージェントを並列・直列に動かす）で、Markdown の手順書とは別物。
- **会話から自動でメモリを書き溜める機能は無い**（公式「Agents don't remember conversations」）。
  代わりに **`/learn`** を明示的に実行すると、直近のやり取りから訂正・解決策を拾って rule か skill の
  **提案**を作る（確認前にファイルを書き換えない。既存のものがあれば更新を優先）。
- Agent Settings で言及される `~/.gemini/antigravity/` は Artifacts と Knowledge Items の格納場所で、
  Rules とは別物（混同しない）。

## 依頼別の対応

1. **「プロジェクト全体の規約を置きたい」** — 常時効かせるならリポジトリルートの `AGENTS.md`
   （他ツールと共有できる）。条件付き（ファイル種別・領域）なら `.agents/rules/*.md` に `glob`／
   `model_decision`。`GEMINI.md` と `AGENTS.md` を両方置くと両方読まれるので、内容を重複させない。
2. **「サブディレクトリごとに違うルールを読ませたい」** — `.agents/rules/` の `glob` ルールで
   パスを絞るのが確実。サブディレクトリの `AGENTS.md` は、そのサブディレクトリ（か更に下）を
   ワークスペースとして開いた／`agy` を起動したときだけ読まれ、ルートを開いた状態では読まれない。
3. **「チーム/自分だけの使い分けをしたい」** — チーム共有はワークスペース側（Git にコミット）、
   自分の全プロジェクト共通は `~/.gemini/AGENTS.md` 等か `~/.gemini/config/rules/`、
   共有リポジトリ内の個人分は `personal_customization_dir`。
4. **「ルールが効かない」** — 置き場所（ワークスペース〜repo ルートの間か）、深さ（`rules/` 直下か）、
   frontmatter と `trigger` の値、24,000 bytes・20,000 tokens の上限、CLI で `manual` を `@` していないか、
   を順に確認する。App は Settings → Projects → Customizations で読み込まれたルールを見られる。
5. **「メモリ仕様について質問」** — 上記で答えられない場合は下記フォールバックで最新の公式ドキュメントを確認する。

## チェックリスト

- [ ] サブフォルダの `AGENTS.md` が、ルートを開いた状態でも読まれると案内していないか（読まれない）
- [ ] `CLAUDE.md` というファイル名が Antigravity で直接読まれると案内していないか
- [ ] Claude Code / Cursor の frontmatter キー名や camelCase の `trigger` 値を使っていないか（黙って捨てられる）
- [ ] `.agents/rules/` の入れ子フォルダに置いたルールを `rules.json` で名指ししているか
- [ ] 1 ファイル 24,000 bytes・常時ルール合計 20,000 tokens を超えていないか
- [ ] 新規の手順を非推奨の Workflows で書こうとしていないか（Skills へ）
- [ ] 「会話から自動でメモリが生成される」と案内していないか（`/learn` は明示実行・提案のみ）
- [ ] 秘密情報・API キーを AGENTS.md/GEMINI.md/Rules ファイルに書き込んでいないか

## 困ったときは

1. 仕様が変わっている可能性がある場合は **antigravity-docs** スキルで次のページを再取得する
   （このスキルはスナップショットであり陳腐化しうる）。
   - `docs/rules`（置き場所・frontmatter・参照・上限）
   - `docs/customization-discovery`（親フォルダ探索・走査の深さ・マニフェスト・再読込）
   - `docs/migration/workflows-to-skills`（Workflows の非推奨と移行）
   - `docs/commands/learn`（`/learn`）
   - 各ページの Markdown 原文は `https://antigravity.google/docs/<path>.md`（パスに `.md` を付けるだけ）。
     ページの一覧は `https://antigravity.google/llms.txt`。詳細は antigravity-docs スキルの `docs_url_map.md`。
2. Skills との切り分け、SKILL.md フォーマット、プラグイン同梱の `rules/` 構造は
   **antigravity-skills** スキルを使う。
3. 他ツール（Claude Code / Cursor / Cline / Codex）のメモリ仕様と混同しない —
   それぞれ claude-code-memory / cursor-memory / cline-memory / codex-memory スキルを使う。
