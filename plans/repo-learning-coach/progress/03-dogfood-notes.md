# Step3 ドッグフードメモ

> [../03-dogfood.md](../03-dogfood.md) の実行で生じた細かい判断と記録。

## ケース準備（2026-12-16）

- ケース: `experiments/cases/learn-repo-with-coach/`（README・`work/`・`private/`）。題材 `tools/skill-tools`（tools `e40b213`）、スキル skills `26368e1`（0.1.0）。
- 試用環境: `cp skill-tools.example.yaml skill-tools.yaml` のあと、`install_skills` を `skills/plugins/coding/skills/learning-codebase/SKILL.md` の 1 件だけにした。example のままの `--dry-run` では 12 件を入れる予定になり、`claude-settings`・`gh-pr`・`skill-tools-cli` がユーザー全体の `~/.claude/skills/` と重複する警告が出た。`skill-tools skills sync` で `.claude/skills/learning-codebase` に 0.1.0 が入った。
- 起動確認は、ユーザーの初回セッションで行う（このセッションの開始時点ではスキル一覧に無かったため、新しいセッションが必要）。

## 試用セッション

ケース README の観察欄を正本とし、ここには詳細な根拠が必要なときだけ書く。
