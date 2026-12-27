---
type: Plan Step
---

# Step 4: ドッグフードの発見をスキルへ反映

> [03-dogfood.md](03-dogfood.md) の観察が3セッション分以上たまったら着手する。

## やること

ケース README の観察から、スキルに反映する発見を選び、SKILL.md・同梱ファイルを直す。反映判断（採用／保留／ケース固有で見送り）はケース README の「原本への反映」に記録する。

## 読むべきファイル・実行推奨Grep

**反映対象を決めるため（優先度: 高）**

- 読む: `experiments/cases/<ケース名>/README.md` — 観察と反映候補
- 読む: `skills/plugins/coding/skills/learning-codebase/` 一式 — 現状の手順・書式

**バージョン・影響範囲を確認するため（優先度: 中）**

- 読む: `maintenance/docs/skill-md-commits.md` — `meta.version` のバンプ規約
- 実行: `just --justfile maintenance/scripts/justfile skill-tool-impact skills/plugins/coding/skills/learning-codebase/SKILL.md` — 下流スキルの有無

## 触るファイル

### 変更

- `skills/plugins/coding/skills/learning-codebase/SKILL.md`・`progress-format.md`・`question-patterns.md` — 発見の反映。`meta.version` は自動バンプ（`skill-version-bump`、末尾 +1）に任せ 0.1.x で進める
- `experiments/cases/<ケース名>/README.md` — 反映判断と反映コミットの記録、新しい版の取り込み
- `maintenance/skill-risk/dogfood.yaml` — 反映後の試用の記録
- アンブレラの `skills`・`experiments` サブモジュールポインタ

## 決定事項・注意点／落とし穴

| 決定                                                                                                                                       | 理由                                                                                    |
| ------------------------------------------------------------------------------------------------------------------------------------------ | --------------------------------------------------------------------------------------- |
| 進捗ファイルの書式を変えるときは、旧書式のファイルを読めるか（移行手順が要るか）を `progress-format.md` に書く                             | 既に試用中の進捗ファイルを壊さないため                                                  |
| `meta.status` は反映後にもう1セッション試し、効果が確かめられたら `draft` → `experimental` に上げる（`stable` へは複数ケースで試してから） | 反映の効果を確かめてから段階的に上げる。兄弟の `interactive-learning` も `experimental` |

- 落とし穴: 発見がスキルではなく題材側（このリポジトリの README の不足など）に原因がある場合は、スキルを直さず別タスクとして切り出す。

## ルール更新ポイント

- スキル外にも効く知見（学習用ファイルの置き場所の慣習など）が出たら、`skills/AGENTS.md` への追記要否をここで判断する。

## 作業単位

Step 3 の後に決める。反映する発見 1 件を 1 項目（1 コミット）にする。

## 進め方

- **実行主体**: メインエージェント。反映候補の採否はユーザーに確認する。
