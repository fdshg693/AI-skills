---
type: Plan
status: implementing-in-progress
steps: # 上から実行順
  update-cursor-docs: done # 取得元と cursor-docs の説明を、今の公式文書に合わせる
  update-cursor-skills: done # 残りの cursor-* を、Agents Window と旧 CLI の説明に直す
  refresh-memory-references: done # 公式文書の写しを取り直す
  wrap-up: paused
---

# cursor-* スキルを Grok Build の公式文書に合わせる 実装プラン

Cursor の公式文書は `docs.grok.com/build/` に置き換わった。`cursor.com/docs/*` は転送されるが、端末向けの文書は**新しい `grok` のもの**に転送される。旧 CLI（`agent`・`cursor-agent`）を使う人が `cursor.com/docs/cli/*` を開くと、違う製品の説明を読むことになる。

全体の順序は、アンブレラの `plans/cline-cursor-transition/` にある。`grok` そのもののスキル（`grok-*`）は作らない（2026-12-28 に決定）。このプランは、ほかを待たずに進められる。

## やること

- **update-cursor-docs**: 取得元を `https://docs.grok.com/llms.txt` にし、Grok Build の節だけを索引に残す。`SKILL.md` の説明（節の名前、URL の形）を合わせる。
- **update-cursor-skills**: 各スキルに、どの製品の話かを書く。対象は「Agents Window（`.cursor/`）」と「旧 CLI」。
- **refresh-memory-references**: `references/` に写した公式文書を取り直し、本文の食い違いを直す。

## 読むべきファイル・実行推奨Grep

**取得の仕組みを確かめるため（優先度: 高）**

- 読む: `plugins/ai-tools-knowledge/skills/cursor-docs/download_cursor_reference.py`・`SKILL.md`
- 読む: `https://docs.grok.com/llms.txt` — API・Grok 本体のページが混ざる。Agents Window（`/build/agents-window/`）と端末（それ以外の `/build/`）の節に分かれている

**直す場所を確かめるため（優先度: 高）**

- Grep: `cursor\.com`（`cursor-*`。`output/` を除く。24 ファイル）
- 読む: アンブレラの `plans/cline-cursor-transition/rough/01-initial-idea.md` — 2 つの面の違い

**ほかで参照している所（優先度: 中）**

- 読む: アンブレラの `maintenance/plugin/skills/upstream-docs-sync/targets.toml` の `cursor-docs`・`cursor-cli`
- 読む: `.textgraph.toml` — 写した文書を検査から外している

## 触るファイル

### 変更（`plugins/ai-tools-knowledge/skills/`）

- `cursor-docs/` — スクリプト、`SKILL.md`、`output/llms.txt`
- `cursor-cli-docs/SKILL.md`・`cursor-cli-use/SKILL.md`・`cursor-cli-use/README.md` — 旧 CLI 用であること、公式文書はもう無いこと、`grok` への切り替え方と戻し方
- `cursor-memory/`（`SKILL.md`・`memory.md`・`references/*.md`）、`cursor-skill-use/`（`SKILL.md`・`authoring.md`・`reference.md`・`references/*.md`）、`cursor-plugin-use/SKILL.md`
- `cursor-sdk-use/`（`SKILL.md`・`hooks.md`・`mcp.md`・`subagents.md`・`custom-tools.md`・`references/*.md`）、`cursor-logs/SKILL.md`

`cursor-cli-use/memos/` は日付付きの記録なので、本文は変えない。`README.md` に、料金の記録（`02-pricing-billing.md`）が旧プランのものだと書く。

## 決定事項・注意点／落とし穴

| 決定                                                              | 理由                                                                                                                            |
| ----------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------- |
| スキルの名前は `cursor-*` のまま変えない                          | `.cursor/`・`cursor-sdk`・`CURSOR_API_KEY`・`cursor-agent` は、公式にも名前が残っている。名前を変えると、導入先で入れ直しになる |
| `description` に「Grok Build（旧 Cursor）の Agents Window」と書く | どちらの名前で聞かれても選ばれるように                                                                                          |
| 索引は Grok Build の節だけに絞る                                  | 全体は約 76KB で、大半が API と Grok 本体のページ。探すときの邪魔になる                                                         |
| 旧 CLI の仕様は `cursor-cli-docs` のヘルプの写しを正本にする      | 公式文書から旧 CLI のページが消えた                                                                                             |

- 節の絞り込みは、見出しの名前ではなく URL の `/build/` で行う。見出しは変わりやすい。1 件も残らなければエラーにし、前回の `output/` を残す。
- **`.cursor/rules/` の `.md` の扱いは面で逆になる。** Agents Window は無視し、`grok` は毎回全文を読む。`grok` は直下の `.mdc` も読む（`alwaysApply: true` は全文、`globs`・`description` 付きは参照だけ、手動のものは読まない）。`cursor-memory` に両方書く。
- **旧プランの扱い**: 旧プランは続き、他社モデルの枠も含む。X のサブスクリプションへの切り替えは任意で、元に戻せない。古い料金の説明を、新しい料金で上書きしない。
- Agents Window の文書に無い挙動を、`grok` の文書から写さない。同じ機能でも、イベント名・時間切れ・失敗時の扱いが違う。
- 変えたスキルは `meta.version` を上げる。

## ルール更新ポイント

- なし。取得元が変わるので、アンブレラの `upstream-docs-sync/README.md` の説明が合っているかだけを確かめ、違えば報告事項に書く。

## 進め方

- **実行主体**: `update-cursor-docs` はメインエージェント。残りはスキルごとに独立しているので、サブエージェントに分けてもよい。採否はメインが決める。

## 報告事項

- [x] `agent-compat` の `hooks/REFERENCES.md` に、古い `cursor.com/docs/hooks.md` が残っている → アンブレラの `cline-cursor-transition` の Step 4
- [x] `cursor-cli-use/README.md` のモデルの説明は 2026-07 の Grok 4.5 のまま。`SKILL.md` の表は Grok 4.7 → アンブレラの `cline-cursor-transition` の報告事項
- [x] `cursor-cli-use` の `SKILL.md` に足した `agent --version` の確認を、`grok` に切り替わった端末では試していない → アンブレラの `cline-cursor-transition` の報告事項

## 完了記録

- 2026-12-28 完了。取得元を `docs.grok.com/llms.txt` の `/build/`（384 ページ）に替え、`cursor-*` の 8 スキルを Agents Window と旧 CLI の説明に直した。写し 4 つを取り直し、SDK の抜粋 2 つを更新した。
- 写しとの食い違いで直した主な点: ローカルのプラグインは外へのシンボリックリンクを読まない、スキルの GitHub からの直接の取り込みは無い、`/babysit` は `/autopilot`、権限のフックは不正な応答で止まる、Agent Plugins の形式が増えた。
