---
# 同梱ファイル: references/hooks.md（イベント別の入出力・終了コード・読み込み元の詳細）
name: copilot-hooks
description: Use when creating, editing, reviewing, or debugging GitHub Copilot hooks for Copilot CLI, the Copilot harness in VS Code / Copilot app, or Copilot cloud agent — where hook files are read (.github/hooks/*.json, ~/.copilot/hooks/*.json, the hooks key of settings.json including a repository's .claude/settings.json, plugin hooks.json), the {version, hooks} file format and entry keys (command/bash/powershell, exec+args, cwd, env, timeoutSec, matcher), choosing events (sessionStart, sessionEnd, userPromptSubmitted, preToolUse, postToolUse, agentStop, subagentStart/Stop, notification, preCompact, errorOccurred), camelCase vs Claude-style PascalCase payloads, stdout JSON output (permissionDecision, additionalContext, decision), exit codes and fail-closed preToolUse, folder trust, and host differences. Do not use for Copilot plugin packaging in general (use copilot-writing-plugins), Copilot product questions (use github-copilot-docs), CLI flags (use copilot-cli-docs), or Claude Code hooks (use writing-hooks — same event names behave differently).
meta:
  tag: []
  requires_repo_tools: none
  requires_env: none
  dependencies: none
  requires_install: none
  requires_hooks: none
  requires_skills: github-copilot-docs, copilot-cli-docs
  status: experimental
  description: GitHub Copilot（CLI・VS Code・cloud agent）の hooks の書き方と契約
  version: 1.0.0
---

# GitHub Copilot Hooks の書き方

Copilot の hooks は、セッション中の出来事（ツール呼び出しの前後、ターン終了など）で自分のコマンドを走らせ、イベントを JSON で stdin に渡す仕組み。ここでは**書く・レビューするときの手順とチェックリスト**をまとめる。イベント別の入出力・終了コード・読み込み元の詳細は [references/hooks.md](references/hooks.md) にある。

## ホストの範囲

- **Copilot CLI・VS Code の Copilot ハーネス（Session Target が Copilot）・Copilot app** は同じ書式・同じ読み込み元を共有する。全イベントが使える。
- **Copilot cloud agent** は、クローンしたリポジトリの `.github/hooks/*.json` だけを読む。Linux だけで `bash`（または `command`）だけを使い、`notification`・`permissionRequest` は発火しない。sandbox の中なので手元の絶対パスは存在しない。
- VS Code の旧 "Local" ハーネス（`chat.hookFilesLocations`・`chat.useClaudeHooks`）は移行対象の旧方式で、ここでは扱わない。

## 作成手順

1. **置き場所を決める** — 全リポジトリ共通なら `~/.copilot/hooks/<name>.json`（`$COPILOT_HOME/hooks/`）、このリポジトリだけなら `.github/hooks/<name>.json`。ディレクトリ内の `*.json` は全部読まれ、同じイベントのエントリは全部走る（上書きではなく合算）。リポジトリのフックは**フォルダーを信頼するまで走らない**。
2. **イベントを選ぶ** — 拒否したいなら `preToolUse`、事後に文脈を足すなら `postToolUse`、開始時の文脈は `sessionStart`、ターン終了は `agentStop`（`sessionEnd` とは別）、ユーザーの注意が要る場面は `notification`（CLI だけ）。一覧は [references/hooks.md](references/hooks.md#イベント一覧)。
3. **イベント名の書き方でペイロードが決まることを意識する** — camelCase 名（`preToolUse`）は camelCase のフィールド（`sessionId`・数値ミリ秒の `timestamp`・`toolName`・`toolArgs`）。PascalCase 名（`PreToolUse`）は Claude 互換の snake_case（`session_id`・ISO 8601 の `timestamp`・`tool_name` は Claude のツール名）。Copilot 用に新しく書くなら camelCase に揃える。
4. **コマンドを書く** — `command` は Windows では PowerShell、それ以外では bash で実行される。片方だけ変えたいなら `bash` / `powershell` を併記する（`bash` だけのエントリは Windows でも bash で走る）。既定の作業ディレクトリは**リポジトリルート**（リポジトリ外ではカレント）。フックファイルの隣のスクリプトは `$COPILOT_HOOK_DIR` から辿る。
5. **出力を決める** — 何も返さないなら exit 0 で stdout を空にする。返すなら exit 0 で**最後に JSON を 1 つだけ** stdout に出す（2 つ並べると不正 JSON として捨てられる）。
6. **手元で試す** — サンプル JSON を stdin に流して exit code と stdout を確かめてから、`copilot` で動かす。`-p` の非対話モードでは `--trust-folder` を付けないとリポジトリのフックが走らない。読み込まれたフックは `/env` で確認できる。

## チェックリスト

- [ ] **`preToolUse` は fail-closed**。非 0 終了・クラッシュで呼び出しが拒否される（タイムアウトだけは通す）。記録や通知が目的のフックを `preToolUse` に登録しない
- [ ] `agentStop` / `subagentStop` で `{"decision": "block"}` を返すと次のターンを強制する（`reason` が次のプロンプトになる）。止める意図がないなら `decision` を返さない
- [ ] exit 2 は既定で警告だが、`preToolUse`・`permissionRequest` では**拒否**になる。その他の非 0 は失敗として記録され、処理は続く
- [ ] `additionalContext` が効くのは `sessionStart`・`subagentStart`・`postToolUse`・`postToolUseFailure`・`notification`。`userPromptSubmitted` は文書間で食い違う（[references/hooks.md](references/hooks.md#出力)）ので頼らない
- [ ] `matcher` は `^(?:PATTERN)$` で値全体に当てる正規表現。対象はイベントで違う（ツール系は `toolName`、`notification` は `notification_type`、`subagentStart` は `agentName`、`preCompact` は `trigger`）。不正な正規表現のエントリは警告を出して飛ばされる
- [ ] サブエージェント内で起きたイベントには `agentId`・`agentType`・`parentAgentId` が付く。セッション単位の処理（記録・通知）では、これがあるイベントを親と区別する
- [ ] **Copilot 本体の PID・セッション ID は環境変数に無い**（`COPILOT_AGENT_SESSION_ID` はエージェントのシェルコマンドにだけ渡る）。セッション ID は stdin の `sessionId` から取る。フックはシェル経由で起動されるので親 PID は毎回違うシェルになる
- [ ] `notification` は非同期・fire-and-forget で、cloud agent では発火しない
- [ ] `exec` + `args`（シェルを通さない）は CLI だけ。cloud agent でも走らせたいエントリは `bash` か `command` で書く
- [ ] リポジトリの `.github/hooks/*.json` は cloud agent にも読まれる。手元専用（絶対パス入り・ローカルのスクリプト依存）のフックファイルはコミットしない
- [ ] **Copilot はリポジトリの `.claude/settings.json`・`.claude/settings.local.json` の `hooks` も読む**。Claude Code 用に登録したフックが Copilot でも PascalCase のペイロードで走りうる（下記）
- [ ] `settings.json` の `hooks` は 1 項目でも不正だとフィールド全体が捨てられる。フックファイルなら不正な項目だけが落ちる
- [ ] フックに秘密情報を渡さない・出さない。`env` は変数展開されるが、cloud agent は既定で外向き通信が GitHub/Copilot のホストに限られる

## Claude Code のフック設定との関係

- Claude Code のイベント名（`PreToolUse`・`PostToolUse`・`UserPromptSubmit`・`Stop`・`SessionStart`・`SessionEnd`・`SubagentStop`・`PreCompact` など）は対応する Copilot のイベントで走り、ツールの matcher（`Bash`・`Read`・`Edit`・`Write`）も Copilot のツールに当たる。
- Claude Code の入れ子の書き方（`{matcher, hooks: [...]}`）も読む。
- `~/.claude/settings.json`（ユーザー単位）は読まない。読むのはリポジトリの `.claude/` だけ。
- 確認できた範囲（CLI 1.0.120）では、`command` に文字列で書いたエントリは走るが、`command: "python"` + `args: [...]` の形は `args` が捨てられて `python` だけが起動する（stdin のペイロードを Python として読んで失敗するか、何もせず終わる）。スクリプトは走らないが、フック失敗がログに残る。
- Claude 用のフックだけを Copilot から外す設定は無い。リポジトリ設定の `disableAllHooks` はユーザー・リポジトリ・プラグインの全フックを止める（ポリシーのフックは止まらない）。

## 困ったときは

1. まず [references/hooks.md](references/hooks.md)（イベント別の入出力・matcher の対象・終了コード・読み込み元・信頼）を確認する。
2. `/env` で読み込まれたフックと、起動時の `! Invalid hook configuration in FILE: REASON` の警告を確認する。リポジトリのフックが出てこないなら、フォルダーの信頼を疑う。
3. 走ったかどうかは、セッションの `events.jsonl` の `hook.start` / `hook.end`（`hookType`・`success`・`error`）で確かめられる（**copilot-logs** スキル）。
4. 仕様が変わっている可能性があるときは、手元の `copilot help hooks`・`copilot help config`・`copilot help environment`（**copilot-cli-docs** スキル）と公式リファレンス（**github-copilot-docs** スキル）を見る。
