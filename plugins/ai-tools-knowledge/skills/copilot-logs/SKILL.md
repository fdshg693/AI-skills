---
name: copilot-logs
description: >-
  GitHub Copilot（Copilot CLI と VS Code の Copilot Chat・Copilot ハーネス）がローカルに残す会話ログ
  （~/.copilot/session-state/<id>/ の events.jsonl と workspace.yaml、VS Code の workspaceStorage の
  chatSessions）の所在・保存系統・レコード構造・プロジェクトとの対応・トークンの数え方・安全な読み方・
  秘密情報の扱いを説明する。「Copilot の過去の会話を探したい」「Copilot のログを集計・解析したい」
  「Copilot CLI と VS Code のセッションを区別したい」「Copilot のどのセッションがいま開いているか知りたい」「Copilot のトークン使用量をローカルで数えたい」
  ときに使う。OpenTelemetry・診断ログ・監査ログ・usage metrics は対象外（github-copilot-observability-docs を使う）。
  hooks の書き方は copilot-hooks を使う。
meta:
  tag: []
  requires_repo_tools: none
  requires_env: none
  dependencies: none
  requires_install: none
  requires_hooks: none
  requires_skills: github-copilot-observability-docs
  status: experimental
  description: GitHub Copilot（CLI・VS Code）のローカル会話ログの所在と形式
  version: 1.0.4
---

# GitHub Copilot のローカル会話ログ

Copilot CLI と VS Code の Copilot がローカルに残す会話ログの所在と形式をまとめる。**正本は `$COPILOT_HOME/session-state/<session-id>/`（既定 `~/.copilot/`）**で、Copilot CLI と VS Code の Copilot ハーネスのセッションが同じ場所・同じ形式で残る。VS Code の旧チャット（`chatSessions`）は別系統として補足する。

> 公式に書かれているのはディレクトリの役割まで（`copilot help config` の「Files and directories」、[cli-config-dir-reference](https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-config-dir-reference)）。レコードの中身は**実データからの推定で、バージョン依存・未保証**（確認した版は「公式記載と推定の区別」）。

## 所在

| 系統                               | 場所                                                                                                                                                                                                                                  |
| ---------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| A. セッション（CLI・VS Code 共通） | `$COPILOT_HOME/session-state/<session-id>/`（既定 Windows `%USERPROFILE%\.copilot\`、macOS/Linux `~/.copilot/`）                                                                                                                      |
| B. 検索用の索引                    | `$COPILOT_HOME/session-store.db`（SQLite）                                                                                                                                                                                            |
| C. VS Code の旧チャット            | `%APPDATA%\Code\User\workspaceStorage\<hash>\chatSessions\<id>.jsonl`（mac `~/Library/Application Support/Code/User/...`、Linux `~/.config/Code/User/...`。Insiders は `Code - Insiders`）と `globalStorage\emptyWindowChatSessions\` |
| （会話ではない）プロセスログ       | `$COPILOT_HOME/logs/process-<timestamp>-<pid>.log`（7 日・50 件で自動削除。`--log-dir` で移せる）                                                                                                                                     |

- `COPILOT_HOME` が state 一式の場所を変える。XDG の変数では動かない。`COPILOT_CACHE_HOME`（ダウンロード済みの CLI）は会話と無関係。
- C の `workspaceStorage\<hash>\` の下には `GitHub.copilot-chat\transcripts\<id>.jsonl`（A の `events.jsonl` と同じ形の薄い記録。`session.start` に `vscodeVersion`）と `debug-logs\<id>\main.jsonl` もある。

## 保存系統と正本

| 系統 | 中身                                                  | 位置づけ                                                                                 |
| ---- | ----------------------------------------------------- | ---------------------------------------------------------------------------------------- |
| A    | 1 セッション 1 ディレクトリ。イベントログとメタデータ | **正本**。CLI と VS Code の Copilot ハーネスが同じ形式で書く。標準ライブラリだけで読める |
| B    | セッション・ターン・トークン・全文検索の索引          | A から作られる生成物。正本にしない                                                       |
| C    | VS Code の旧チャットの差分ログ                        | 別系統。A の VS Code セッションと ID は重ならなかった                                    |

## A. `session-state/<session-id>/`

| ファイル                                                                   | 中身                                                                                                                       |
| -------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------- |
| `events.jsonl`                                                             | イベントログ（下記）。**無いディレクトリもある**（始めただけのセッション）                                                 |
| `workspace.yaml`                                                           | セッションのメタデータ（下記）                                                                                             |
| `vscode.metadata.json`                                                     | VS Code のセッションだけ。`origin`・`created`・`modified`                                                                  |
| `session.db`                                                               | SQLite。エージェント間の受け渡し（`inbox_entries`）                                                                        |
| `plan.md`・`checkpoints/`・`files/`・`research/`・`rewind-file-snapshots/` | 計画・チェックポイント・作業ファイル。会話ログではない                                                                     |
| `*.lock`・`inuse.<pid>.lock`                                               | ロック。`inuse.<pid>.lock` は使用中の印だが、強制終了では残る（[開いているセッションと状態](#開いているセッションと状態)） |

### workspace.yaml

トップレベルがフラットな `key: value` の YAML。

| キー                       | 意味                                                                                                      |
| -------------------------- | --------------------------------------------------------------------------------------------------------- |
| `id`                       | セッション ID（ディレクトリ名と同じ）                                                                     |
| `cwd`                      | 作業ディレクトリ                                                                                          |
| `git_root`・`branch`       | Git のルートとブランチ（無いこともある）                                                                  |
| `client_name`              | **ホスト**。Copilot CLI は `github/cli`、VS Code は `vscode-agent-host`（古い版は `sdk`）。無いこともある |
| `last_client_name`         | 最後に使ったホスト（あるときだけ）                                                                        |
| `name`・`user_named`       | セッション名と、ユーザーが付けたか                                                                        |
| `summary_count`            | 要約（コンパクション）の回数                                                                              |
| `created_at`・`updated_at` | 作成・更新時刻（ISO 8601）                                                                                |

ほかに `fork_count`・`remote_steerable`・`mc_*` が付くことがある。未知のキーは無視する。

### events.jsonl

1 行 1 イベント。

```json
{"type": "session.start", "data": {...}, "id": "<uuid>", "timestamp": "2026-12-01T09:00:00.000Z", "parentId": null}
```

- `id`・`parentId` でイベントが親子につながる。`timestamp` は ISO 8601。
- 主な `type` と `data` のキー:

| `type`                                       | `data` の主なキー                                                                                                                                  |
| -------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------- |
| `session.start`                              | `sessionId`・`startTime`・`selectedModel`・`copilotVersion`・`producer`（確認した全件で `copilot-agent`）・`context`（`cwd`・`gitRoot`・`branch`） |
| `session.context_changed`                    | `cwd`・`gitRoot`・`branch`                                                                                                                         |
| `session.model_change`                       | モデルの変更                                                                                                                                       |
| `user.message`                               | `content`・`transformedContent`・`attachments`・`turnId`・`interactionId`                                                                          |
| `assistant.turn_start`・`assistant.turn_end` | ターンの区切り                                                                                                                                     |
| `assistant.message`                          | `content`・`model`・`toolRequests`・`outputTokens`（VS Code のセッションでは無い）・`reasoningText`・`encryptedContent`・`turnId`                  |
| `tool.execution_start`                       | `toolCallId`・`toolName`・`arguments`・`turnId`                                                                                                    |
| `tool.execution_complete`                    | `toolCallId`・`success`・`result`                                                                                                                  |
| `external_tool.requested`・`completed`       | 外部（VS Code 側など）で実行したツール                                                                                                             |
| `hook.start`・`hook.end`                     | フックの実行（`hookType`・`success`・`error`、`input`）                                                                                            |
| `system.message`・`instruction.update`       | システムプロンプト・読み込んだ指示                                                                                                                 |
| `session.usage_record`                       | API 呼び出し 1 回分の `usage`（`model`・`inputTokens`・`outputTokens`・`cacheReadTokens`・`cacheWriteTokens`・`reasoningTokens`・`duration` ほか） |
| `session.usage_checkpoint`                   | 使用量の途中経過                                                                                                                                   |
| `session.shutdown`                           | `modelMetrics`（モデルごとの `usage` 合計と `requests`）・`currentModel`・`shutdownType`・`codeChanges`・`sessionStartTime`                        |

- サブエージェントのイベントは同じファイルに入る（専用ファイルは無い）。
- 未知の `type` は版によって増える前提で、読み飛ばす。

### スキル・サブエージェント・フックの記録

Copilot CLI 1.0.116〜1.0.129、macOS、2026-12-28 に実ログの構造で確認した。

- **スキル**: `skill.invoked`（`name`・`trigger`・`source`・`path`・`content`）。サブエージェントの中では、本文の代わりに `contentId` を持つ `skill.invoked_ref` になることがある。どちらも `skill` ツールの呼び出しと 1 対 1 で対になるので、片方だけを数える。確認した `trigger` は `agent-invoked` だけ。`skill.context_delivered_ref` は本文を渡した記録で、利用ではない。
- **サブエージェント**: `subagent.started` と `subagent.completed`（`agentName`・`toolCallId`・`durationMs`・`totalTokens`・`totalToolCalls`）。`toolCallId` は `task` ツールの呼び出しを指す。`subagent.selected`・`deselected`・`configured` は、使うエージェントの切り替えと設定で、起動ではない。
- **フック**: `hook.start` と `hook.end` を `hookInvocationId` で対にする。成功も含めて毎回残るので、実行回数を数えられる。時間は 2 つの `timestamp` の差で求める。**どのスクリプトかは記録されない**（`error.source` に設定の出どころだけが出る）。
- フックの対象のツールは `hook.start` の `input` にある。`postToolUse` 系と `permissionRequest` は `toolName`、**`preToolUse` は `toolCalls[]`**（`toolName` は無い）。
- **`hook.end` の `success: true` は「許可した」ではない。** `preToolUse` の拒否は `output` に、ツール呼び出しの ID をキー、`Denied by preToolUse hook` で始まる文を値として入る。終了コード 2 の拒否は `success: true`、**フックが異常終了したときの拒否は `success: false` で、これもツールを止める**。`agentStop`・`subagentStop` が止めたときは `output.decision`・`reason`。
- **ツールの成否**は `tool.execution_complete` の `success`。拒否は `error.code` が `denied`（フックと人の拒否の両方）、実行の失敗は `failure`。

### 開いているセッションと状態

Copilot CLI 1.0.119〜1.0.129 と VS Code の Copilot ハーネス、macOS、2026-12-27 に使い捨てのセッションで確認した。

**開いているか**: CLI も VS Code も、使用中のセッションに `inuse.<pid>.lock`（中身は PID）を置く。待機中も残り、正常終了で消える。

- **強制終了では残り続ける。** PID が生きていて、そのプロセスがロックの更新時刻より前に始まっていることを確かめる。
- **1 つのプロセスが複数のセッションを持つことがある。** CLI で動作中に `/fork` すると、元のセッションが裏で動き続け、同じ PID のロックが 2 つになる。VS Code は複数のチャットで PID が同じ。PID を見て止める前に、同じ PID のロックを数える。
- まだ何も送っていない画面の分もロックだけができ、`events.jsonl` が無い。

**状態**: `events.jsonl` の並びで分かる。

| 状態     | 見分け方                                                                                          |
| -------- | ------------------------------------------------------------------------------------------------- |
| 入力待ち | `permission.requested` に対応する `permission.completed` が無い。または `ask_user` ツールの実行中 |
| 動作中   | 最後の区切りが `user.message`・`assistant.turn_start`・`tool.execution_start`                     |
| 待機中   | 最後の区切りが `session.usage_checkpoint`・`session.shutdown`・`abort`                            |

`assistant.turn_end` は 1 つの依頼の途中にも出るので、それだけで待機中としない。行の末尾近くに `agentId` があるものはサブエージェントのターンなので、親の状態の判断から除く。再開したセッションでは、最後の `session.start`・`session.resume` より前の未完了は数えない。強制終了では動作中の並びのまま残るので、必ずロックと組み合わせる。

使用中のセッションへの `copilot --resume=<id>` は `SessionInUseError` で断られる。

### トークンの数え方

- **主: `session.shutdown.data.modelMetrics[<model>].usage`**（`inputTokens`・`outputTokens`・`cacheReadTokens`・`cacheWriteTokens`・`reasoningTokens`）をモデルごとに足す。確認した全セッション（CLI・VS Code）にあった。
- **補: `session.usage_record.data.usage` の合計**。`session.shutdown` が無いとき（使用中・異常終了）に使う。`usage_record` は VS Code のセッションでは確認できた範囲で 1 件も無く、CLI でも出ないセッションがある。両方あるときに足し合わせると二重になる。
- **`inputTokens` はキャッシュ分を含む**（`inputTokens` = キャッシュなし入力 + `cacheReadTokens` + `cacheWriteTokens`。`usage_record`・`modelMetrics` とも）。キャッシュなしの入力は差し引いて求める。CLI のセッションの `modelMetrics[<model>].tokenDetails`（`input`・`cache_read`・`cache_write`・`output` の `tokenCount`）がこの差し引いた値と一致した。VS Code のセッションには `tokenDetails` が無い。
- `outputTokens` と `reasoningTokens` の関係（含むか別か）は未確認。
- `session.shutdown` が 1 ファイルに複数ある場合（再開したセッション）に `modelMetrics` が累計か実行ごとかは未確認（確認した範囲では全件 1 個）。
- `assistant.message.outputTokens` はメッセージ単位の出力トークンで、VS Code のセッションには無い。
- 同じ `modelMetrics` に `totalNanoAiu`・`requests`（premium request の数）もある。

## セッション⇔プロジェクト対応

- ディレクトリ名がセッション ID。`workspace.yaml` の `id` と `events.jsonl` の `session.start.data.sessionId` も同じ値。
- プロジェクトは `workspace.yaml` の `cwd`・`git_root` か、`session.start.data.context.cwd`。途中の移動は `session.context_changed`。
- ホストは `workspace.yaml` の `client_name` で見分ける。
  - `github/cli`: Copilot CLI。
  - `vscode-agent-host`: VS Code。隣に `vscode.metadata.json` は無い（macOS、2026-12-28 に確認）。
  - `sdk`: 古い版の VS Code の値（2026-12-04 に確認）。`vscode.metadata.json` が隣にあるものを VS Code とみなす。
  - 始めたホストと最後に使ったホストは違うことがある。後者は `last_client_name` を見る。
- C（VS Code の旧チャット）は `workspaceStorage\<hash>\workspace.json` でワークスペースのフォルダーと対応する。

## C. VS Code の旧チャット（`chatSessions`）

- `<id>.jsonl` は差分ログ。1 行目付近の `kind: 0` が全体のスナップショット `v`、`kind: 1` はパス `k` への代入、`kind: 2` はパス `k` への追加。先頭から再生して状態を組み立てる。
- 再生後の `v.requests[]` に `message`・`response`・`modelId`・`timestamp`（エポックミリ秒）・`agent`。
- 古い形式の `<id>.json`（全体のスナップショット）と `globalStorage\emptyWindowChatSessions\`（フォルダーを開いていないウィンドウ）も同じ中身。
- Cursor など VS Code 派生も同じ `workspaceStorage` の構造を持つ。`Code`・`Code - Insiders` だけを見て、派生のデータと混ぜない。

## 読み取り安全性

- すべて読み取り専用で開く。SQLite（`session-store.db`・`session.db`）は `file:<path>?mode=ro`（`uri=True`）。
- `events.jsonl` は会話中に追記される。最後の行が壊れていたら捨てる。
- `events.jsonl` の無いセッションディレクトリ、`session.shutdown` の無い `events.jsonl` を前提にする。
- `workspace.yaml` は YAML パーサーが無くても、トップレベルのフラットな `key: value` として読める（入れ子のキーは無視してよい）。

## 秘密情報

| 対象                                                                              | 扱い                                                         |
| --------------------------------------------------------------------------------- | ------------------------------------------------------------ |
| `$COPILOT_HOME/config.json`                                                       | アカウント・信頼済みフォルダー。読まない                     |
| `$COPILOT_HOME/mcp-config.json`                                                   | MCP サーバーの `env`（認証情報を含みうる）。読まない         |
| `$COPILOT_HOME/ide/`                                                              | IDE 連携のロック。読まない                                   |
| VS Code の `globalStorage\github.copilot-chat\`                                   | 拡張の状態。読まない                                         |
| `events.jsonl` の `hook.start.data.input`・`system.message`・`instruction.update` | プロンプト・指示の本文がそのまま入る。出力・索引に含めない   |
| `tool.execution_complete.data.result`・`tool.execution_start.data.arguments`      | シェル出力・ファイル内容・環境変数が入りうる。原文を出さない |
| `cwd`・パスに含まれるユーザー名                                                   | 共有用の出力では伏せる                                       |

会話本文そのものも機密を含みうる。外部へ送らない。

## 公式記載と推定の区別

- **公式に記載あり**: `$COPILOT_HOME` の役割、`session-state/<session-id>/` に `events.jsonl`・`workspace.yaml`・`plan.md`・`session.db`・`checkpoints/`・`files/` があること、`logs/` の自動削除、`config.json` が認証と信頼済みフォルダーを持つこと（`copilot help config`）。
- **実データからの推定**: レコードの `type` とキー、`client_name` の値、トークンの所在、VS Code の `chatSessions` の差分形式。
  - 「スキル・サブエージェント・フックの記録」と「開いているセッションと状態」の節の確認した版は、その節に書いた。`client_name` の `vscode-agent-host` は、`copilotVersion` が 1.0.116 と 1.0.125 系のセッション（macOS、2026-12-28）で確認した。ほかは次のとおり。
  - 確認した版: **Copilot CLI 1.0.120 と VS Code の Copilot ハーネス、2026-12-04**、Windows 上でキーと件数だけを読み取り専用で確認（本文は見ていない）。
- 形式は予告なく変わる。読めなくなったら、まず `session.start.data.copilotVersion` で版を確かめる。

## 未確認事項

- `session.usage_record` が出る条件（CLI でも出ないセッションがある）。
- 人がスラッシュで使ったスキルの `trigger` の値。
- `producer` が `copilot-agent` 以外になる場合。
- cloud agent のセッションがローカルに残るか（残らない想定）。
- Linux の実データと、macOS の C（`chatSessions`）の実データ（パスは公式の記載どおりの想定。macOS の A は 2026-12-27 に確認した）。
- C の `chatSessions` の保持期間と、A への移行の有無。

## 関連

- hooks の書き方とイベントの入出力: **copilot-hooks** スキル
- OpenTelemetry・診断ログ・監査ログ・usage metrics: **github-copilot-observability-docs** スキル
- CLI のフラグ（`--resume`・`--log-dir`）: **copilot-cli-docs** スキル
