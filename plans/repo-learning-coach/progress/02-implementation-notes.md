# Step2 実装メモ

> [../02-mvp-skill.md](../02-mvp-skill.md) の実行で生じた細かい判断。

## 作ったもの（skills `26368e1`）

- `skills/plugins/coding/skills/learning-codebase/SKILL.md` — 引数（範囲パス・`--progress`）、4 段の手順（判定 → 次の一歩 → 対話 → 記録）、大原則 4 つ、Output Style との違い。
- `progress-format.md` — `profile.md`・`map.md`（列: 項目／粒度／Lv／証拠／最終確認／誤答／どこを見るか）・`sessions/YYYY-MM-DD-NN.md` の書式、Lv 表、復習対象の選び方、肥大化対策。
- `question-patterns.md` — 経験の聞き方、Lv ごとの確認質問の型（PRIMM 順）、足場かけ 3 段、次の一歩 XS/S/M と技術力別の出し分け。

## 実装中に決めた細かい判断

- 自己申告だけで付ける Lv は最大 1。2 以上は確認質問の正答を証拠にする（プランの「証拠があるときだけ上げる」を具体化）。
- 誤答列は累計で、正答しても 0 に戻さない。足場かけの 3 段目（一緒に読む）まで行った問いは誤答として数える。
- Lv 5 の問いで根拠（ADR・コミット・コメント）が見つからないときは「推測」と明示し、Lv の証拠にしない。
- 範囲が複数ある場合は保存先を分ける（1 つの `map.md` に混ぜない）。
- セッションログ 10 件超で `sessions/summary.md` に要約、元ファイルの削除はユーザーに聞く。
- `crafting-learning-prompts` 側の逆向き誘導は今回は入れない（meta.version バンプを伴うため、Step4 で必要性を判断）。

## 検証

- skills サブモジュールの pre-commit（Prettier・plugin index 検査・CATALOG.md 再生成・secretlint）が通過。初回は CATALOG.md 再生成が未ステージで index 検査が止まり、ステージして再実行。
- description を `interactive-learning`（ブラウザのクイズ・読み物）・`crafting-learning-prompts`（外部チャット用プロンプト）・`exploring-this-repo`（このリポジトリ専用の地図）と読み比べ、起動条件を「リポジトリ／コードベースの理解」に限定して重ならないことを確認。
- 自己評価（evaluating.md 観点）: SKILL.md 約 110 行、同梱ファイルは 1 階層リンク、100 行超の question-patterns.md には目次あり。動作確認（自動起動）は Step3 のドッグフードで行う。
