---
name: interactive-learning
description: Creates browser-based learning sessions with single-choice quizzes and readings with clickable terms. Use when a learner asks for an interactive lesson, wants to resume one, or reports that they answered a quiz or finished a reading in a session.
meta:
  tag: []
  requires_repo_tools: none
  requires_env: none
  dependencies: none
  requires_install: none
  requires_hooks: none
  requires_skills: none
  status: experimental
  description: 会話とブラウザを行き来しながら、クイズと読み物で学習する
  version: 1.0.0
---

# ブラウザで進める対話学習

学習者と同じ Mac 上で `python3` と普段のブラウザを使う。以下の `${CLAUDE_SKILL_DIR}` はこの `SKILL.md` があるディレクトリを指す。置換されない環境では、配置先の絶対パスを使う。

## 教材を作って開く

1. 会話からテーマ・レベル・形式を決める。教材作成に必要な情報が足りないときだけ聞く。
2. [教材形式](references/material-format.txt) と [教材例](examples/lesson.json) を参照し、`schema_version: 1`、`title`、`blocks` を持つ UTF-8 の JSON を作る。`blocks` の表示順に、用語をクリックできる `reading` と単一選択の `quiz` を必要な分だけ並べる。文章、設問、選択肢、正解 ID、解説は JSON に入れ、表示と採点はランタイムに任せる。
3. `python3 "${CLAUDE_SKILL_DIR}/scripts/learning.py" register /path/to/lesson.json` で検証と登録を行う。標準入力なら `register -` を使う。`invalid_input` が返ったら `error.field` と `error.message` を見て JSON を修正してから再登録する。
4. 成功時に返る `session_id` を会話に保持し、返された `url` を Mac の `open` コマンドで開く。起動できない場合は同じ Mac で開けるリンクを渡す。回答は「回答を確定」、読み物は「読了にする」で保存される。学習者に、操作を終えたら会話で知らせてもらう。

## 保存した結果で会話を続ける

学習者から回答や読了の報告が来たら、対象の `session_id` で `python3 "${CLAUDE_SKILL_DIR}/scripts/learning.py" result SESSION_ID` を実行する。`answers` と `completed_reading_ids` を使って、保存された進捗に基づいて会話を続ける。

- `not_started` なら、学習画面を案内して保存ボタンを伝える。
- `in_progress` なら、確定済みの回答と読了だけをもとに説明し、残りは学習画面から続けてもらう。
- `completed` なら、誤答や読了記録を踏まえ、希望に応じて説明や復習を続ける。

設問文、選んだ選択肢の本文、正解や解説が必要なときは、`python3 "${CLAUDE_SKILL_DIR}/scripts/learning.py" result SESSION_ID --question QUESTION_ID` で該当する回答済みの問題を取得する。元の教材 JSON が会話にない場合も、`answers` の `question_id` から詳細を取得できる。復習ではつまずいた点を短く説明し、必要なら新しい `quiz` や `reading` の JSON を登録して表示し、新しいセッション ID を保持する。

## 再開と再挑戦

セッションを再開する場合は `python3 "${CLAUDE_SKILL_DIR}/scripts/learning.py" open SESSION_ID` が返す現在の URL を開く。サーバーが停止していれば再起動する。対象の ID が会話から分からないときは、セッション ID または以前の URL を学習者に尋ねる。同じ教材に最初から取り組む場合は `retry SESSION_ID` を使い、返された新しい ID と URL で進める。

コマンド例、エラーからの復旧、通し検証は [操作例](references/usage.txt) を参照する。
