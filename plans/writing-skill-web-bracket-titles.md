---
type: Plan
status: ready
steps: # 上から実行順
  read-escaped-titles: todo # writing-skill-web の 3 つと litellm-docs を直し、書いてから読むテストを足す
  wrap-up: todo
---

# `]` を含むタイトルが落ちる不具合の修正 実装プラン

移動元: アンブレラの `plans/auto-refactor-found-bugs/`（`13016b1` まで）の `05-writing-skill-web.md` を独立させたもの。見つけたときの記録は、同じ commit の `rough/01-initial-idea.md` にある

自動リファクタの試用中（2026-12-25）に見つかり、振る舞いを変えないために残した不具合を直す。

## やること

索引を書く側が `]` を `\]` にしたタイトルを、読む側の `ENTRY_RE` で読めるようにし、タイトルは元の `]` に戻す。読んだタイトルを抜粋に書き出す `generate_llms_excerpt.py` では、書くときに `\]` へ直す。

## 読むべきファイル・実行推奨Grep

**書く側と読む側の形を確かめるため（優先度: 高）**

- 読む: `skills/plugins/cc-knowledge/skills/writing-skill-web/scripts/download_url_index.py` の `format_entries` と、`generate_llms_excerpt.py` の `format_entry` — どちらも書く側
- 読む: 同じフォルダの `select_url_index.py`・`generate_llms_excerpt.py`・`check_llms_excerpt.py`
- 読む: `chat-skills/_plugin/chat-apps-knowledge/skills/ai-chat-apps/search_index.py` — すでに対応している例（下の注意も見る）

**コピーの漏れを確かめるため（優先度: 中）**

- Grep: `ENTRY_RE = `（`skills/plugins/`）

## 触るファイル

### 変更

- `skills/plugins/cc-knowledge/skills/writing-skill-web/scripts/select_url_index.py`・`generate_llms_excerpt.py`・`check_llms_excerpt.py`
- `skills/plugins/cc-knowledge/skills/writing-skill-web/tests/test_select_url_index.py`・`test_generate_llms_excerpt.py`・`test_check_llms_excerpt.py`
- `skills/plugins/topics/skills/litellm-docs/select_url_index.py`
- 両方の `SKILL.md` — `meta.version`

## 決定事項・注意点／落とし穴

| 決定                                                                  | 理由                                                                                                                                                                                                 |
| --------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| タイトルの部分は `(?:\\\]\|[^]])+` の形にする                         | `ai-chat-apps` の `(?:[^\]\\]\|\\.)+` は、`\` で終わるタイトルを読めない。今読めているものを落とさないため。この形で、手元の索引 5,141 項目の結果は変わらなかった                                    |
| 戻すのは `\]` だけにする                                              | 書く側が変えるのは `]` だけ。ほかの `\` は元のタイトルの文字                                                                                                                                         |
| `generate_llms_excerpt.py` の `format_entry` でもエスケープする       | 戻したタイトルをそのまま書くと、`check_llms_excerpt.py` が壊れた行として終了コード 1 にする                                                                                                          |
| 3 つのスクリプトをそろえる                                            | `generate` と `check` の `ENTRY_RE` は同じに保つ決まりで、`format_entries` の索引も入力にできる                                                                                                      |
| `litellm-docs` も直し、`apify-docs`・`vscode-copilot-docs` は直さない | `litellm-docs` は書く側も同じエスケープをする。残り 2 つは、公開元の `llms.txt` をそのまま読む                                                                                                       |
| セクション境界の判定は変えない                                        | `Source:` 行を持つ手元の `llms-full.txt` 3 つ（claude-code 225、cline 115、openrouter 388 区切り）で、厳しい判定と緩い判定の結果が完全に一致した（2026-12-26）。どちらかに寄せる根拠になる実物が無い |

- 今の索引に `\]` を含む項目は無いので、出力は変わらない。効くのは、これから取得する索引。
- 制限: タイトルが `\` で終わり、説明が Markdown のリンクで終わる行は、新しい形では誤読する。実物には無いので許容する。
- スクリプトは、新しいスキルへコピーして使うテンプレート。共通モジュールに切り出さない。

## ルール更新ポイント

- なし。

## 進め方

- **実行主体**: メイン。
- 検証: `format_entries` の出力を各スクリプトで読み、タイトルが元に戻ることをテストする。`\` で終わるタイトルも入れる。`generate` が書いた抜粋を `check` の `parse_entries` で読む往復もテストする。`litellm-docs` にはテストが無いので、同じ例を手元で 1 回読ませ、今の `docs-urls.md` の選択結果が前後で同じことを確かめる。実行方法は `writing-skill-web/tests/README.md`。
- コミット前に [changing-skills-and-tools](../../maintenance/plugin/skills/changing-skills-and-tools/SKILL.md) の手順で下流を確かめる。
- 直した不具合ごとに、直す前のコードで落ちるテストを付ける。1 つの不具合を 1 コミットにする（単独で戻せるように）。
- ほかのエージェントも同じツリーで作業しているので、着手前とコミット前に、このリポジトリで `git status` を見る。自分のものでない変更は、ステージも退避もしない。

## 報告事項

- [ ] `llms-full.txt` のセクション境界の判定は、3 つのスクリプトで違うまま。実物で差が出たら直す（プラン作成時）

## 完了記録
