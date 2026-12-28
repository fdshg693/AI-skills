---
type: Plan
status: implementing-in-progress
steps:
  01-research-learning-approaches: done
  02-mvp-skill: done
  03-dogfood: paused
  04-feedback-reflection: todo
  99-wrap-up: todo
---

# リポジトリ学習コーチ スキル 実装プラン - 概要

移動元: アンブレラの `plans/repo-learning-coach/`（`f50bae5` まで。それより前の履歴はアンブレラにある）

## 要件

- `skills/plugins/coding/skills/` に、ユーザーがリポジトリのコードを学ぶのを助けるスキルを新設する（仮名 `learning-codebase`。Step2 で確定）。
- 対話は双方向: ユーザーの質問を引き出す（説明・探索）と、AI が理解度を試す質問をする（確認）の両方を行う。
- 理解の進捗をマークダウンファイルに蓄積し、セッションをまたいで再開・追跡できる。
- ユーザーの理解度・技術力によらず、毎回必ず「次の一歩」を提案する（初学者にも熟練者にも、使い始めでも再開時でも役立つ）。
- MVP 完成後、このリポジトリの小範囲を題材にユーザーがドッグフードし、役立つかを確かめる。

## 実装ステップ

1. [01-research-learning-approaches.md](01-research-learning-approaches.md) — 調査（サブエージェントへ委任、採否はメイン）
2. [02-mvp-skill.md](02-mvp-skill.md) — MVP 実装（`skills/` サブモジュール内でコミット → アンブレラでポインタ更新）
3. [03-dogfood.md](03-dogfood.md) — ユーザーが複数セッションで試す。エージェントは準備と観察記録の補助
4. [04-feedback-reflection.md](04-feedback-reflection.md) — 発見の反映とバージョン更新

## 主要な決定事項

| 決定                                                                                                                                                                                                   | 理由                                                                                                                                                                      |
| ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 置き場所は `skills/plugins/coding/skills/`（汎用スキル）                                                                                                                                               | `tools/` の CLI を必須にしない。CLI（codegraph 等）は「あれば使う」扱い — [repo-layout の置き場所の判定基準](../../../maintenance/docs/repo-layout.md#置き場所の判定基準) |
| 進捗はマークダウンのみで持つ（スクリプト・DB は MVP では作らない）                                                                                                                                     | 人もエージェントもそのまま読み書きでき、他 AI ツールでも動く。集計が必要になったら Step4 以降で検討                                                                       |
| 理解度は自己申告と「確認質問での回答」の証拠を分けて記録する                                                                                                                                           | 自己申告だけでは理解度がぶれる（crafting-learning-prompts と同じ「ユーザーの知識を推測しない」原則）。証拠の無い「理解済み」を作らない                                    |
| 次の一歩は毎回、大きさの違う複数案（数分で終わる最小の一歩を必ず含む）で出す                                                                                                                           | 技術力・残り時間・気分によらず、どれか1つは選べるようにするため                                                                                                           |
| 確認質問は、出題前にコードを読んで答えの根拠（ファイル:行）を確定させてから出す                                                                                                                        | AI の思い込みで誤った正解を押し付けないため                                                                                                                               |
| `crafting-learning-prompts` とは役割を分け、一般技術の知識不足が分かったらそちらへ誘導する                                                                                                             | 本スキルはリポジトリ固有の理解を対話で深める。一般技術を外部チャットで学ぶ用途は既存スキルが担う                                                                          |
| `interactive-learning`（no-code。ブラウザのクイズ・読み物、進捗保存・復習が起動条件）と description の起動条件が重ならないようにする。本スキルの起動条件は「リポジトリ・コードベースの理解」に限定する | 起動条件が重なると自動起動がどちらになるか不安定になる                                                                                                                    |
| 学習者の進捗（理解度・誤答・ログ）は公開リポジトリにコミットしない。ドッグフードでも `experiments` ケースの `private/`（gitignore 済み）に置き、ケース README には共有できる要点だけを残す             | 理解度は個人的な情報。`AI-experiments` は公開リポジトリ                                                                                                                   |
| ドッグフードは `experiments/cases/` にケースを作って記録する                                                                                                                                           | 長期の実利用の置き場所の判定基準どおり。観察と原本（スキル）への反映判断を分けて残せる                                                                                    |

## 変更/新規ファイル一覧

（各ファイルの役割・読むべき既存ファイルは各ステップを参照）

### 新規

- `skills/plugins/coding/skills/learning-codebase/SKILL.md`（名前は Step2 で確定）
- `skills/plugins/coding/skills/learning-codebase/progress-format.md`
- `skills/plugins/coding/skills/learning-codebase/question-patterns.md`
- `experiments/cases/<ケース名>/README.md`・`private/`（Step3。進捗ファイルはコミットしない）

### 変更

- `skills/plugins/coding/skills/CATALOG.md`・`.claude-plugin/skill-catalog.json`（生成物。pre-commit が再生成。手編集しない）
- `skills/plugins/coding/skills/crafting-learning-prompts/SKILL.md`（相互誘導の1行を足すなら。`meta.version` バンプ）
- アンブレラの `skills`・`experiments` サブモジュールポインタ
- `maintenance/skill-risk/dogfood.yaml`（Step3・4。試用の記録。`record_dogfood.py` で書く）

## ルール更新ポイント

- 新しい規約ファイルは作らない。スキル固有の約束事（進捗ファイルの書式・置き場所）はスキル同梱の `progress-format.md` を正本にする。
- Step4 でドッグフードの結果、スキル外にも効く知見（例: 学習用ファイルの置き場所の慣習）が出たら、そのとき `skills/AGENTS.md` へ追記するかを判断する。

## 進め方

- **TODO化**: ステップ一覧の各項目を1つの TODO にする。Step3 はユーザーの試用を待つ複数セッション前提なので、ケース README の「次の一手」を再開点にする（本プランの `steps` と二重管理しない）。
