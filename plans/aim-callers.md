---
type: Plan
status: implementing-in-progress
steps: # 上から実行順
  scripts: done # 雛形と、そこから作ったスクリプトの、失敗の案内
  metadata: done # 導入コマンドと説明
  wrap-up: paused
---

# aim の入れ替えに、呼び出す側のスキルを合わせる 実装プラン

## やること

`aim` コマンドが、Python 製から Node 製（今の `aim2`）に入れ替わる。スキルのスクリプトは `aim [--model <略記>]` に標準入力で渡すだけなので、呼び方は変わらない。変わるのは次の 2 つ。

- **scripts**: `--model` の間違いを、Python の argparse の文言（`invalid choice`）で見分けている 11 本を、新しい aim の文言に合わせる。
- **metadata**: `requires_install` などに書いた `uv tool install --editable tools/llm/aim` を、`cd tools/llm/aim && pnpm add -g .` に替える。

全体の順序はアンブレラの親プラン `plans/aim-replace-rollout.md` にある。

**待つ条件**: 親プランの `swap` が終わっていること。

## 読むべきファイル・実行推奨Grep

**文言と、直す場所を確かめるため（優先度: 高）**

- 読む: アンブレラの `tools/llm/aim/src/config.ts` の `resolveModel`・`missingRequiredKeyMessage` — 未知の略記、無効にした略記、キーが無いときの文
- Grep: `invalid choice`（`plugins/`） — 直すスクリプトとテスト
- Grep: `editable tools/llm/aim|aim_cli`（`plugins/`。`output/` を除く） — 直す導入コマンドと説明

**雛形の決まりを確かめるため（優先度: 中）**

- 読む: `plugins/cc-knowledge/skills/writing-skill-web/web-patterns-reference.md` の、aim が失敗した場合の節

## 触るファイル

### scripts

- `plugins/cc-knowledge/skills/writing-skill-web/scripts/` の `generate_llms_excerpt.py`・`extract_doc_section.py`、`tests/` の `test_generate_llms_excerpt.py`・`test_extract_doc_section.py`、`web-patterns-reference.md`
- `plugins/topics/skills/` の `ai-sdk-docs/fetch_doc_page.py`・`apify-docs/fetch_doc_page.py`・`apify-docs/generate_apify_excerpt.py`・`ccusage-docs/extract_doc_section.py`・`linear-docs/fetch_doc_page.py`・`vercel-docs/fetch_doc_page.py`
- `plugins/ai-tools-knowledge/skills/` の `kilo-code-docs/extract_doc_section.py`・`vscode-copilot-docs/generate_copilot_excerpt.py`・`vscode-copilot-docs/verify_agent_relevance.py`

### metadata

- 上のスキルの `SKILL.md`（`requires_install` と本文）と `README.md`
- `plugins/topics/skills/openrouter-docs/references/server-tools.md` — `aim_cli.py` の `--web` を実例として紹介している段落を消す

`CATALOG.md` と、アンブレラの `.kilo/skills/` などのコピーは生成物なので、手で直さない。

## 決定事項・注意点／落とし穴

| 決定                                                           | 理由                                                                                                |
| -------------------------------------------------------------- | --------------------------------------------------------------------------------------------------- |
| スクリプト側を直し、aim の文言は `invalid choice` に合わせない | 新しい aim の文は日本語で揃っている。ほかのツールの内部の文言を真似ると、理由の分からない制約が残る |
| 旧 aim の文言の判定は残さない                                  | 旧 aim は無くなる                                                                                   |
| `requires_env: OPENROUTER_API_KEY` は変えない                  | 見本の既定のモデルは OpenRouter のまま。ほかのプロバイダを既定にするかは、その PC の設定            |

- `OPENROUTER_API_KEY` が無いときの判定は、キーの名前を探すだけなので、そのまま働く。テストで、新しい aim の文でも通ることを確かめる。
- 新しい aim は、成功したときも `session_id: ...` を標準エラーに出す。どのスクリプトも標準出力だけを結果に使っているが、標準エラーが空かどうかで成否を決める所が無いことを確かめる。
- 新しい aim のログには、応答本文も残る。「本文は送られるが、応答は残らない」という説明があれば直す。
- 直したスキルは `meta.version` を上げる。

## ルール更新ポイント

- `writing-skill-web` の `SKILL.md`・`web-patterns-reference.md`: aim の導入コマンドと、失敗の見分け方。新しい規則は足さない。

## 進め方

- **実行主体**: メインエージェント。雛形の 2 本を先に直してテストを通し、残りの 9 本は同じ形に揃える（サブエージェントに任せてよい）。

## 報告事項

- [x] `requires_install` の `cd tools/llm/aim && pnpm add -g .` はビルドをしない。新しい clone では先に `pnpm install` と `pnpm build` が要る（metadata） → 親プランの報告事項にある
- [x] `ai-sdk-docs` と `apify-docs` の `SKILL.md` は、6000 文字を超えると常に要約するように読める所がある。実際は `--summarize` を付けたときだけ。以前からのずれで、直していない（scripts） → 報告のみ
- [x] `GEMINI_API_KEY` など、OpenRouter 以外のキーが無いときは、`aim` の README を見るよう促す一般的な案内になる（scripts） → 決定どおり。報告のみ

## 完了記録

- **完了範囲**: 11 本のスクリプトの失敗の案内を新しい aim の文言に合わせ、スキル 8 本の導入コマンドと、`openrouter-docs` の `--web` の実例を直した。
- **検証結果**: `writing-skill-web` の pytest 103 件が成功。11 本とも、未知の略記・無効な略記・キー無しを本物の aim の出力で見分けた。API を使う成功の経路は、親プランの `install` で `ccusage-docs/extract_doc_section.py` の 1 本だけを動かし、要約が成功した。
- **計画との差分**: 差分なし。
