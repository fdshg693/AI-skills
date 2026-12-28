---
type: Plan
status: ready
steps: # 上から実行順
  refresh-cline-docs: todo # 公式文書の写しを取り直す
  update-cline-skills: todo # cline-cli-use などから Cline Pass の前提を外す
  wrap-up: todo
---

# Cline のスキルから Cline Pass の前提を外す 実装プラン

Cline Pass と Cline アカウントは **2027-01-15 に終わる**（<https://docs.cline.bot/joining-replit.md>）。Cline 本体は続き、OpenRouter などのプロバイダで使える。全体の順序は、アンブレラの `plans/clinepass-end.md` にある。

## やること

- **refresh-cline-docs**: `cline-docs` の `output/` を取り直す。今の写しには、終了の案内が無く、Cline Pass の契約方法が載っている。
- **update-cline-skills**: `cline-cli-use` の前提・モデルの表・実行例を OpenRouter に替える。ほかの `cline-*` スキルに、Cline アカウントが要る案内があれば直す。

## 読むべきファイル・実行推奨Grep

**直す場所を確かめるため（優先度: 高）**

- 読む: `plugins/ai-tools-knowledge/skills/cline-cli-use/SKILL.md` — frontmatter の `description` とコメントにも前提が書いてある
- Grep: `cline-pass|Cline ?Pass|app\.cline\.bot|cline auth`（`cline-*`。`output/` を除く）

**コマンドの形を確かめるため（優先度: 高）**

- 読む: 取り直した `output/llms-full.txt` の「Cline is joining Replit」 — `cline auth -p openrouter -k ... -m ...`
- 読む: `cline-cli-docs/output/help_result.yaml` — `--provider`・`--model`・`auth` のフラグ

## 触るファイル

### 変更

- `plugins/ai-tools-knowledge/skills/cline-docs/output/llms.txt`・`llms-full.txt` — スクリプトで取り直す
- `plugins/ai-tools-knowledge/skills/cline-docs/SKILL.md` — Cline アカウントに触れるなら、終了日を 1 行
- `plugins/ai-tools-knowledge/skills/cline-cli-use/SKILL.md`
- Grep で見つかった、ほかの `cline-*` の `SKILL.md`

`CATALOG.md` は生成物なので、手で直さない。

## 決定事項・注意点／落とし穴

| 決定                                                                                          | 理由                                                                       |
| --------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------- |
| モデルの表は、軽量 `deepseek/deepseek-v4.1-flash-1214`、通常・高度 `moonshotai/kimi-k3.1-pro` | 今の表と同じモデルの OpenRouter の ID。`registry/models.yaml` の採用と合う |
| 実行例は `--provider openrouter` を明示する                                                   | 既定のプロバイダが Cline Pass のままの端末で、黙って失敗しないように       |
| 従量課金になることを前提の節に書く                                                            | 定額のつもりで委任すると、費用に気づかない                                 |

- この端末（Mac）には `cline` が無いので、実行例は動かして確かめられない。フラグはヘルプの写しと公式文書で確かめ、未確認であることを報告事項に書く。
- `llms-full.txt` は差分が大きい（1 か月で約 650KB）。写しだけを 1 コミットにする。
- 古い版の Cline は、終了を知らせずに失敗する。`cline-cli-use` に、更新を勧める 1 行を足す。
- 軽量用の `deepseek-v4.1-flash-1214` は、cline での動作が未確認。`workflow/` の `plans/cline-openrouter.md` の結果が先に出ていれば従い、まだなら表に未確認と書く。
- 変えたスキルは `meta.version` を上げる。

## ルール更新ポイント

- なし。

## 進め方

- **実行主体**: メインエージェント。取得はアンブレラの `upstream-docs-sync` スキルの対象 `cline-docs` で行ってもよい。

## 報告事項

## 完了記録
