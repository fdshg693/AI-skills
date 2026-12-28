---
type: Plan Step
---

# Step 1: 学習支援の手法・事例とスキル規約の事前調査

> [00-overview.md](00-overview.md) の続き。

## やること

MVP の設計（対話の流れ・理解度の段階・進捗ファイルの形）を固めるため、既存の手法・事例と、このリポジトリのスキル規約を調べる。コードは書かない。結果は要約して本ステップの「調査結果」と [02-mvp-skill.md](02-mvp-skill.md) の本文へ直接反映する。

## 調査観点・キーワード

**外部の手法・事例（Web。`web-lookup` スキルを使う）**

- Claude Code の `Learning` / `Explanatory` 出力スタイル — 何をしていて、本スキルと何が重なるか（重なるなら差別化点を明確にする）
- 公開されているコードベース学習・チュータリング系の Agent Skill / プロンプト（GitHub・grep.app）— 進捗ファイルを持つ例があるか、その書式
- 学習科学の手法のうち対話に落とし込めるもの: 想起練習（retrieval practice）、間隔反復、Bloom の分類（覚える→説明する→予測する→変更する）、ソクラテス式問答、足場かけ（scaffolding）— 「理解度の段階」と「次の一歩の大きさ」の設計に使う
- 初心者が新しいコードベースに入るときのオンボーディング手法（エントリポイントから辿る、1機能を端から端まで追う、等）

**リポジトリ内の規約（ファイルを読む）**

- `skills/plugins/cc-knowledge/skills/writing-skill/writing.md`・`bestpractices.md` — SKILL.md の書き方・分量・同梱ファイルの分け方
- `skills/plugins/no-code/skills/interactive-learning/` — 進捗保存・復習を持つ既存の学習スキル。description の起動条件の重なりと、進捗データの持ち方で流用できる点
- `maintenance/plugin/skills/exploring-this-repo/SKILL.md` — このリポジトリを題材にしたとき競合して起動しうるスキル。役割の線引き
- `skills/plugins/coding/skills/crafting-learning-prompts/` — 兄弟スキルの AskUserQuestion の使い方・理解度ラベル（観察できる行動で書く表）を流用できるか
- `maintenance/docs/skill-meta-fields.md`・`registry/meta_field.yaml` — 新規スキルの `meta` の埋め方
- `skills/plugins/topics/skills/codegraph-docs/SKILL.md` — 地図づくりに codegraph を「あれば使う」とき、どのコマンドが要るか

## 調査結果（後続ステップから参照する）

- **Output Style との差**: 組み込みの `Learning`／`Explanatory` は「タスクのついでに学ぶ」指示で、状態を持たない（`Insight` ブロック、`TODO(human)` で書かせる）。本スキルは「リポジトリの理解が目的・読む/予測/説明が中心・進捗を永続化・双方向」で差別化し、併用可と明記する — https://code.claude.com/docs/en/output-styles
- **近い先行例**: [teach-me](https://github.com/citypaul/.dotfiles/blob/HEAD/claude/.claude/skills/teach-me/SKILL.md)（Markdown ワークスペース、再開時に前回分を復習、証拠・誤解の訂正をログへ追記、単発の質問ではファイルを作らない）。JSON＋フックの [claude-tutor](https://github.com/kirilxd/claude-tutor) は MVP には重いので見送り。オンボーディング資料系（[ECC codebase-onboarding](https://github.com/affaan-m/ECC/blob/HEAD/skills/codebase-onboarding/SKILL.md)）からは「入口・1 リクエストの流れ・Where to Look 表」を地図の作り方に取り込む。
- **理解度スケール**: Bloom（https://en.wikipedia.org/wiki/Bloom%27s_taxonomy ）と PRIMM（https://primmportal.com/ ）を合成し、Lv0 未着手／1 場所と役割を言える／2 流れを説明できる／3 挙動を予測できる／4 変更できる／5 設計・トレードオフを語れる、の 6 値（実質 5 段階）。上げるのは観察した行動の証拠があるときだけ。
- **次の一歩**: 現レベル +1 を狙い、XS（約 5 分: 予測問題か想起質問 1 問）／S（15〜30 分: 1 機能を入口から出口まで追う）／M（1 時間〜: 小さな変更とテスト）。上達に応じてヒントを減らす（足場かけの漸減）。
- **セッション冒頭**: 前回分の想起質問を 1〜2 問（想起練習。https://www.learningscientists.org/blog/2016/6/23-1 ）。地図の「最終確認日」が古い・誤答ありの項目を優先する軽い間隔反復で足り、SM-2 は入れない。
- **リポジトリ内規約**: description は三人称で「何を＋いつ」、ワークフロー要約は書かない（writing-skill）。`interactive-learning` は起動条件がブラウザ教材なので「リポジトリ・コードベースの理解」に限定すれば重ならない。`crafting-learning-prompts` の AskUserQuestion のラウンド設計と行動ベースの理解度ラベルを流用する。codegraph は `.codegraph/` があれば `status`→`files --max-depth 2`→名前付きの `explore`、無ければ README・grep。名前 `learning-codebase` は衝突なし。meta は `status: draft`・`version: 0.1.0`。

> 上記は要約。サブエージェントの調査の詳細・見送った選択肢は [progress/01-research-results.md](progress/01-research-results.md)。Step2 のプラン本文は反映済みで、progress を読み直す必要はない。

## 進め方

- **実行主体**: Web 調査は `general-purpose` サブエージェントに委任し、「要約 + URL」だけを返させる。リポジトリ内規約はメインが読む（Step2 で直接使うため）。設計への採否はメインが判断する。
- **TODO化**: ステップ全体で1項目。要約を書き、Step2 の決定事項を更新したら完了。
