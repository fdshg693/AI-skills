# Step1 調査: 詳細結果メモ

> [../01-research-learning-approaches.md](../01-research-learning-approaches.md) の実行で得られた詳細。本体の「調査結果」節には要約だけを残し、Step2 の本文は反映済み。後続の実装者はこのファイルを読み直さなくてよい。

## 外部の手法・事例（Web。general-purpose サブエージェントに委任）

### Claude Code の Output Style（Explanatory / Learning）

- 出典: https://code.claude.com/docs/en/output-styles
- Explanatory: 通常の作業に、選択の理由を 2〜3 点の `Insight` ブロックとして挟む。
- Learning: `Insight` に加え、設計判断がある箇所だけ `TODO(human)` を置いてユーザーに書かせ、書き終えたら `Insight` を返して続ける。
- 共通: セッション全体の応答に毎回かかる指示。状態を持たず、セッションをまたぐ進捗・理解度の記録は無い。サブエージェントには効かない。
- 本スキルとの差: Output Style は「タスクのついでに学ぶ」（主語はタスク、書かせる）。本スキルは「リポジトリの理解そのものが目的」（主語は学習者、読む・予測する・説明する中心、進捗の永続化、双方向の確認）。衝突しないので併用可。

### 公開されている学習・オンボーディング系スキル

| 例                                                                                                                                                                                                  | 進捗の持ち方                                                                                              | 参考になる点                                                                                                                                                                                |
| --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [kirilxd/claude-tutor](https://github.com/kirilxd/claude-tutor)                                                                                                                                     | `~/.claude/learning/` に JSON（index/profile/plans/progress）。フックでスキーマ保護・復習期限通知         | SM-2 の間隔反復、適応難易度。JSON とフックは MVP には重い                                                                                                                                   |
| [citypaul/.dotfiles teach-me](https://github.com/citypaul/.dotfiles/blob/HEAD/claude/.claude/skills/teach-me/SKILL.md)                                                                              | `learning/<topic>/` に Markdown（plan・glossary・session-log・lessons 等）                                | 最も近い。再開時にログを読み前回分を復習。Bloom＋ソクラテス式。表面的な答えでは理解済みにしない。session-log に「証拠・誤解の訂正・前提知識の申告」を追記。単発の質問ではファイルを作らない |
| [RoundTable02/tutor-skills](https://github.com/bevibing/tutor-skills)                                                                                                                               | Obsidian の StudyVault（ダッシュボード・モジュールマップ・概念ごとの試行数/正答数/最終テスト日/誤答メモ） | Codebase Mode がある。1 ラウンド 4 問                                                                                                                                                       |
| [affaan-m/ECC codebase-onboarding](https://github.com/affaan-m/ECC/blob/HEAD/skills/codebase-onboarding/SKILL.md)・[code-tour](https://github.com/affaan-m/ECC/blob/HEAD/skills/code-tour/SKILL.md) | 進捗なし（一方向の資料生成）                                                                              | Key Entry Points／Request Lifecycle（1 リクエストを入口から応答まで）／Where to Look 表。ツアーの長さを読者で変える                                                                         |

### 学習科学の手法

- 想起練習（https://www.learningscientists.org/blog/2016/6/23-1 ）: 少し忘れかけた頃に資料を見ずに思い出させる。直後の復唱は効果が薄い → セッション冒頭で前回分を想起させる。
- 間隔反復: Markdown 運用なら「最終確認日」を持ち、古いものを優先して聞くだけで足りる。
- 改訂版 Bloom（https://en.wikipedia.org/wiki/Bloom%27s_taxonomy ）: Remember → Understand → Apply → Analyze → Evaluate → Create。
- PRIMM（https://primmportal.com/ 、NCCE https://teachcomputing.org/pedagogy ）: Predict → Run → Investigate → Modify → Make。書く前に読む・追う・説明する。変更は小さいものから徐々に大きく。
- Block Model（Schulte 2008, https://dl.acm.org/doi/10.1145/1404520.1404535 ）: Atoms／Blocks／Relations／Macro structure の粒度 × Text surface／Execution／Function の観点。**ページ取得は 403 で、内容は未確認**。地図の行の粒度（関数・ファイル・機能の流れ・全体構造）を混在させてよい根拠に使う程度に留める。
- 足場かけと漸減（https://en.wikipedia.org/wiki/Instructional_scaffolding ）: 最近接発達領域の少し先を狙い、上達に応じて支援を減らす。

### オンボーディング手法

- 入口から（README・エントリポイント・設定・ディレクトリの地図）
- 1 機能（1 リクエスト）を入口から出口まで追う
- ファイル:行に紐づく順路で案内する（CodeTour https://github.com/microsoft/codetour ）
- 「〜したいなら〜を見る」表
- テストを先に読む（定番だが一次情報は未取得）

## リポジトリ内の規約（メインが読んだ）

- `writing-skill/writing.md`・`bestpractices.md`: name は動名詞形・英数字とハイフン。description は三人称で「何をするか＋いつ使うか」、ワークフローの要約を書かない。本文 500 行以内、同梱ファイルは 1 階層リンク、100 行超なら目次。暗黙の前提・他スキル依存は frontmatter の `#` コメントに書く。選択肢は既定を 1 つ示す。
- `interactive-learning`（no-code）: description は「ブラウザのクイズ・読み物の作成、保存した教材・結果の再開・復習・ライブラリ」が起動条件。リポジトリ・コードには触れないので、本スキルの description を「リポジトリ／コードベースの理解」に限定すれば重ならない。進捗は Python ランタイム＋ストレージで持つ形で、Markdown のみの本スキルには流用しない。
- `exploring-this-repo`（maintenance）: このリポジトリ限定の地図とルーティング。本スキルは任意リポジトリの学習者の理解を扱うので役割は別。ただし題材がこのリポジトリのとき、地図づくりにこのスキルを読むのは有効（ドッグフード時の補助）。
- `crafting-learning-prompts`: 「ユーザーの知識を推測しない」原則、AskUserQuestion のラウンド設計（選択肢 2〜4、1 回 4 問まで、2〜3 ラウンド）、観察できる行動で書いた理解度ラベル表。そのまま流用できる。meta は `status: draft`・`version: 0.1.0` で始めている。
- `registry/meta_field.yaml`: status は `draft | experimental | stable | deprecated`。新スキルは `draft`。依存なしは `none`。`tag` は `[]`（pre-commit がバックフィル）。
- `codegraph-docs/using-codegraph.md`: 地図は `codegraph status` → `codegraph files --max-depth 2`（広い explore はしない）。流れは名前の付いたシンボルで `codegraph explore`。MCP が見えなければ CLI。索引が無ければ init は人間の判断。→ 本スキルでは「`.codegraph/` があれば status/files/explore を使う、無ければ README・ls・grep」で足りる。
- スキル名 `learning-codebase` は既存スキルと衝突しない（`skills/plugins/*/skills/` に同名なし）。

## 検討したが見送った選択肢

- JSON の進捗＋フックによるスキーマ保護（claude-tutor 型）: 他 AI ツールで動かず、人が読みにくい。Markdown のみの決定（overview）を維持。
- SM-2 の厳密な間隔反復: 計算が要りスクリプト化が必要になる。MVP は「最終確認日が古い・誤答あり」を優先するだけにし、足りなければ Step4 で再検討。
- 理解度 6 段階（Bloom そのまま）: 段階が細かすぎて判定がぶれる。下記の Lv0〜5 に圧縮。

## プラン本文への反映

- [../02-mvp-skill.md](../02-mvp-skill.md): 理解度スケール（Lv0〜5）、セッション冒頭の想起質問、次の一歩の XS/S/M と「現レベル +1」、確認質問を PRIMM 順に、初回は入口と 1 機能の追跡、Output Style との差別化、「記録しない」の選択肢、codegraph の具体的なコマンド、を決定事項・やること・触るファイルへ反映した。
