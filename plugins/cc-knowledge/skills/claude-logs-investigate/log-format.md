# Claude Code ローカルログのファイル形式

`~/.claude/` に残るセッショントランスクリプトと周辺ファイルの、ファイル別の形式・読み方の注意。所在の概要とデバッグ手段は [SKILL.md](SKILL.md) の「既存ログを見る」にあり、ここではそれに無い事項を中心に書く。

- 確認バージョン: Claude Code 2.1.325、2026-11-17。実データの `version` は 2.1.301〜2.1.325。
- 公式に書かれているのは所在・保持・平文保存・ディレクトリ名の規則まで。**レコードの構造は公式に記載が無く、ほぼすべて実データからの推定**（バージョン依存・未保証）。区別は「公式記載／実データ推定の区別」の節にまとめた。
- 「実行中のセッション」の節は 2.1.354〜2.1.358（2026-12-27）、「スキル・サブエージェント・フックの記録」の節は 2.1.358（2026-12-28）、どちらも macOS で確認した。
- 例の値はすべて架空。

## 所在

- 基点は `~/.claude`（Windows は `%USERPROFILE%\.claude`、macOS/Linux は `~/.claude`）。`CLAUDE_CONFIG_DIR` を設定すると全体がそのディレクトリへ移る。
- 一時ディレクトリ（scratchpad）は基点の外: Windows は `%TEMP%\claude\<project>\<session>\scratchpad\`、Linux は `/tmp/claude-<uid>/...`、macOS は `/private/tmp/claude-<uid>/...`。

| パス（`~/.claude/` から）                                                              | 中身                                                                                  |
| -------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------- |
| `projects/<enc-cwd>/<sessionId>.jsonl`                                                 | メインのトランスクリプト（正本）                                                      |
| `projects/<enc-cwd>/<sessionId>/subagents/agent-<agentId>.jsonl`・`.meta.json`         | サブエージェントのトランスクリプト（メインと同じ形式）と、そのメタデータ              |
| `projects/<enc-cwd>/<sessionId>/subagents/workflows/wf_<id>/agent-*.jsonl`             | Workflow から起動したサブエージェント。同じフォルダに `journal.jsonl`（公式記載なし） |
| `projects/<enc-cwd>/<sessionId>/tool-results/<rand>.txt`                               | 大きいツール出力の退避先                                                              |
| `projects/<enc-cwd>/<sessionId>/mcp-tasks/`                                            | MCP タスクの再開用データ                                                              |
| `projects/<enc-cwd>/<sid>.orphaned-<ts>-<suffix>.jsonl`・`<sid>.jsonl.superseded-<ts>` | 退避された旧トランスクリプト。セッション一覧（`/resume`）には出ない                   |
| `projects/<enc-cwd>/memory/*.md`                                                       | auto memory。ログではない                                                             |
| `history.jsonl`                                                                        | 入力したプロンプトの履歴（プロジェクト横断）                                          |
| `sessions/<pid>.json`                                                                  | 実行中セッションの登録簿（[実行中のセッション](#実行中のセッション)）                 |
| `stats-cache.json`                                                                     | `/usage` 用の集計キャッシュ                                                           |
| `file-history/<sessionId>/<hash>@v<n>`                                                 | 編集前のファイルの写し（チェックポイント用）                                          |
| `debug/<sessionId>.txt`・`session-env/<sessionId>/`・`shell-snapshots/`                | [SKILL.md](SKILL.md) 参照                                                             |
| `plans/`・`tasks/`・`paste-cache/`・`image-cache/`・`teams/`                           | 公式に記載あり。中身の形式は未確認                                                    |
| `todos/`・`statsig/`・`logs/`                                                          | 旧版の名残。今の版では書かれない                                                      |

## 保存系統と正本

- **正本は `projects/<enc-cwd>/<sessionId>.jsonl`**（とその子の `subagents/**/agent-*.jsonl`）。会話・ツール呼び出し・ツール結果に加え、システムプロンプト・ツール定義・リクエストのパラメータまで入る（公式記載）。
- `history.jsonl`・`sessions/*.json`・`stats-cache.json` は補助。入力の履歴、実行中の一覧、集計キャッシュであって、会話の正本ではない。
- `tool-results/*.txt` はトランスクリプトから参照される本体の退避先。必要なときだけ開く。
- `*.orphaned-*`・`*.superseded-*` は退避された旧版。現行セッションとして数えない。`journal.jsonl`・`memory/` もトランスクリプトではない。
- **読まずに飛ばしてよいレコード**: `api-request`・`api-request-shape`・`api-request-blob` は API リクエストの重複保存で、大きく、会話本文やシステムプロンプトを含む。行の文字列に `"type":"api-request` が含まれるかで、パース前に判定して捨てると速い。

## レコード構造

形式は JSONL（1 行 1 JSON、基本は追記のみ）。1 行が数百 KB〜1MB 近くになることがあるので、全体を読み込まずに行ごとにストリームで読む。

### 種別（`type`）

| 種別                                                     | 内容                                                                                                                          |
| -------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------- |
| `user` / `assistant`                                     | 会話本体                                                                                                                      |
| `attachment`                                             | 注入された文脈（`attachment.type` が `environment`・`nested_memory`・`date`・`skill_listing`・`edited_text_file` など 27 種） |
| `system`                                                 | `subtype` が `stop_hook_summary`・`turn_duration`・`api_error`・`local_command` など                                          |
| `cost-state`                                             | セッションのコストとトークンの累積値                                                                                          |
| `ai-title` / `custom-title` / `last-prompt`              | 自動の題 `aiTitle` / `/rename` の題 `customTitle` / `lastPrompt`・`leafUuid`                                                  |
| `session-owner`                                          | `accountUuid`・`organizationUuid`。ファイル先頭行のことが多い                                                                 |
| `queue-operation`                                        | `operation`（`enqueue` / `dequeue` / `remove`）・`content`                                                                    |
| `file-history-snapshot` / `file-history-delta`           | `trackingPath`・`backup.backupFileName` など                                                                                  |
| `pr-link`                                                | `prNumber`・`prUrl`・`prRepository`                                                                                           |
| `mode` / `permission-mode` / `tools-used` / `atis-latch` | 種別名どおり。`tools-used.tools[]` は使ったツール名の一覧                                                                     |
| `api-request` / `api-request-shape` / `api-request-blob` | リクエストの `params`・`shape.system[]`/`shape.tools[]`・`message` の重複保存（上記のとおり飛ばす）                           |

ファイルの先頭行は `user` とは限らない（`session-owner`・`queue-operation` が多い）。`claude -p --output-format stream-json` の `system`/`init` 行はトランスクリプトには無い（2.1.322）。使えたツールの一覧は `api-request-shape` の `shape.tools` で確かめる（`DeferredToolPlaceholder`・`advisor` など CLI 内部のものも混ざる）。版ごとに種別が増えるので、知らない `type` は無視して読み進める。

### 会話レコードの共通フィールド（`user` / `assistant` / `attachment` / `system`）

| フィールド                                   | 意味                                                                                                    |
| -------------------------------------------- | ------------------------------------------------------------------------------------------------------- |
| `uuid`・`parentUuid`                         | レコードの木構造。`parentUuid` が null なのはファイル先頭の `user`                                      |
| `isSidechain`                                | サブエージェントのファイルでは true、メインでは false                                                   |
| `sessionId`                                  | メインではファイル名と一致。サブエージェントでは親のセッション ID、Workflow 配下では祖先のセッション ID |
| `agentId`                                    | サブエージェントのレコードだけにある。ファイル名 `agent-<agentId>` と対応                               |
| `timestamp`                                  | ISO8601 の UTC、ミリ秒付き（`2026-01-01T00:00:00.000Z`）                                                |
| `cwd`・`gitBranch`・`version`・`userType`    | 起動環境。`cwd` はセッション途中で変わりうる                                                            |
| `entrypoint`                                 | `cli`・`claude-vscode`・`sdk-cli`・`sdk-py` など                                                        |
| `promptId`（user）・`requestId`（assistant） | ターン・API リクエストとの対応                                                                          |

### `assistant`

- `message` は API の Message をそのまま持つ（`id`・`model`・`role`・`content[]`・`stop_reason`・`usage`）。ほかに `requestedModel`・`effort`・`isApiErrorMessage`・`error`。
- **1 レコードに content ブロックは 1 個だけ。** 1 つの API 応答（`thinking`＋`text`＋`tool_use` など）が、同じ `message.id` を持つ複数のレコードに分かれて記録される。
- `usage` は同じ `message.id` のレコードにほぼ同じ値が繰り返し入る。**トークンを合計するときは `message.id`（または `requestId`）ごとに 1 回だけ数える**（同じ id の最後のレコードを採るのが無難）。そのまま足すと数倍に膨らむ。
- `usage` の中身: `input_tokens`・`output_tokens`・`cache_creation_input_tokens`・`cache_read_input_tokens`・`cache_creation{}`・`service_tier`・`server_tool_use`・`output_tokens_details` など。
- `message.model` が `<synthetic>` のものはエラーなどの合成応答で、実際のモデル呼び出しではない。

### `user`

- `message.content` は文字列（人の入力）か配列。配列の要素は `tool_result`・`text`・`image`。
- ツール結果のレコードには `toolUseResult` が付く。ツールごとの構造化データ（`stdout`・`stderr`、`filePath`・`originalFile`・`structuredPatch`、`oldString`・`newString`、`persistedOutputPath` など）。`sourceToolAssistantUUID` が呼び出し元の assistant レコードを指し、`tool_result.tool_use_id` が `tool_use.id` と対応する。
- `isMeta: true` はシステムが注入したもので、人の入力ではない。

### `cost-state`

`totalCostUSD`・`totalDuration`・`startTime`（epoch ms）・`totalLinesAdded`・`totalLinesRemoved`・`modelUsage{<model>: {inputTokens, outputTokens, thinkingTokens, cacheReadInputTokens, cacheCreationInputTokens, webSearchRequests, costUSD}}`。値は累積なので、**最後の `cost-state` がそのセッションの合計**になる（推定。例外は下記）。レコード単位のコストは無い。

- **`claude -p -r <sessionId>` で再開しても累積は続く。** 同じ `<sessionId>.jsonl` に追記され、再開後の `cost-state` は再開前の分を含み、`startTime` も変わらない。複数の `cost-state` を足すと二重に数える（2.1.322、Linux/WSL2 で確認）。
- `--output-format json` の結果の `total_cost_usd` も同じ累積値。一方、`usage` はその回の分だけなので、再開した回だけの費用は前回の `total_cost_usd` との差で求める（同上）。`--output-format stream-json` なら、`result` 行の `model_usage_since_last_result` のモデルごとの `costUSD` の合計がその回の費用になる（2.1.337。2.1.326 の `json` の出力にはこのキーが無かった）。
- **最後の `cost-state` より後に記録された API 応答の費用は含まれない。** そのような応答が残ったセッションがまれにある（原因は未確認）。
- **fork したセッションの `cost-state` は fork 後の分だけ。** ファイルには fork 元の会話が `forkedFrom` 付きでコピーされ、その応答の `timestamp` は `startTime` より前になる。fork 先の `usage` を全部足すと fork 元と重複し、`cost-state` とも合わない。fork 後の分だけを数えるなら `forkedFrom` の付いたレコードを除く（2.1.337 の 2 セッションで確認）。

### 最小例（値はすべて架空）

```json
{"type":"assistant","uuid":"22222222-0000-0000-0000-000000000002","parentUuid":"22222222-0000-0000-0000-000000000001","isSidechain":false,"sessionId":"11111111-1111-1111-1111-111111111111","timestamp":"2026-01-01T00:00:00.000Z","cwd":"C:\\Users\\alice\\proj","version":"2.1.325","requestId":"req_example","message":{"id":"msg_example","model":"claude-opus-5-5","role":"assistant","content":[{"type":"tool_use","id":"toolu_example","name":"Bash","input":{"command":"ls"}}],"usage":{"input_tokens":10,"output_tokens":20,"cache_read_input_tokens":30,"cache_creation_input_tokens":40}}}
{"type":"user","uuid":"22222222-0000-0000-0000-000000000003","parentUuid":"22222222-0000-0000-0000-000000000002","sessionId":"11111111-1111-1111-1111-111111111111","timestamp":"2026-01-01T00:00:01.000Z","sourceToolAssistantUUID":"22222222-0000-0000-0000-000000000002","message":{"role":"user","content":[{"type":"tool_result","tool_use_id":"toolu_example","content":"README.md"}]},"toolUseResult":{"stdout":"README.md","stderr":"","interrupted":false}}
{"type":"cost-state","sessionId":"11111111-1111-1111-1111-111111111111","totalCostUSD":0.12,"startTime":1700000000000,"modelUsage":{"claude-opus-5-5":{"inputTokens":10,"outputTokens":20,"costUSD":0.12}}}
```

### サブエージェントの `.meta.json` と `journal.jsonl`

- `.meta.json`: `agentType`・`description`・`toolUseId`（親の Agent 呼び出しの `tool_use.id`）・`spawnDepth`・`finished`・`isBuiltIn`、任意で `model`・`effort`・`workflowPhase`。
- `journal.jsonl`（Workflow 配下）: `type`・`agentId`・`key`・`label`・`phase`。

### 周辺ファイル

| ファイル              | フィールド                                                                                                                                     |
| --------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------- |
| `history.jsonl`       | `display`・`pastedContents{}`・`timestamp`（epoch ms の整数）・`project`（cwd の絶対パス）・`sessionId`                                        |
| `sessions/<pid>.json` | `pid`・`sessionId`・`cwd`・`startedAt`・`updatedAt`（epoch ms）・`version`・`kind`・`entrypoint`・`name`・`status`・`messagingSocketPath` など |
| `stats-cache.json`    | `version`・`dailyActivity[]`・`dailyModelTokens[]`・`modelUsage{}`・`totalSessions`・`longestSession`・`hourCounts`                            |

時刻の表し方がファイルで違う（トランスクリプトは ISO8601 文字列、`history.jsonl`・`sessions/`・`cost-state.startTime` は epoch ms）。

## スキル・サブエージェント・フックの記録

Claude Code 2.1.358、macOS、2026-12-28 に、実ログの構造と使い捨てのセッションで確認した。すべて推定（公式の記載なし）。

### スキル

| 使われ方                                     | 残る記録                                                                                                                                                                              |
| -------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| モデルが呼んだ                               | `Skill` の `tool_use`（`input.skill`）。結果の `toolUseResult` は `commandName`・`success`                                                                                            |
| 人がスラッシュで呼んだ                       | `user` の文字列が **`<command-message>` で始まり**、`<command-name>/名前</command-name>` が続く。次の行は `isMeta` の `user`（スキルの本文）。`Skill` の呼び出しは残らない            |
| `context: fork` のスキルをモデルが呼んだ     | `Skill` の `tool_use` と、`subagents/` の子。`toolUseResult` に `status: "forked"`・`agentId`。子の `.meta.json` の `toolUseId` は `Skill` の呼び出しを指す                           |
| `context: fork` のスキルをスラッシュで呼んだ | 親には `/名前` という素の `user` だけで、`<command-name>` が無い。子の `.meta.json` に `isWholeTurn: true` があり、`toolUseId` と `description` は無い。名前は子の `attributionSkill` |
| サブエージェント定義の `skills:`（事前読込） | 子の先頭近くの **`isMeta`** の `user` に、`<command-name>名前</command-name>`（`/` なし）と `<skill-format>true</skill-format>`                                                       |

- 組み込みのコマンド（`/clear`・`/compact`・`/model` など）は **`<command-name>` で始まる**。先頭のタグでスキルと見分けられる。
- 候補の一覧（`skill_listing.names`）との照合では見分けられない。`disable-model-invocation: true` のスキルは候補に出ないが、スラッシュで使える。
- **`skill_listing`**: `isInitial: true` が全件、`false` は差分（新しい名前か、出たことのある名前の一部）。そのセッションの候補は、全部の `names` の和集合で求める。サブエージェントのファイルにも出る。
- 1 つのセッションの候補に、`plugin:名前` と `名前` の両方が並ぶことがある。
- **`attributionSkill`**（`assistant`）: スキルが読み込まれた次の応答から付き、**そのターンの終わりまで付いたまま**になる。スキルの手順が終わった後の作業も含む。次の人の入力で外れ、途中で別のスキルを呼べばそちらに変わる。サブエージェントにも引き継がれることがある（Workflow の子で確認）。合計は「スキルを使った後の、同じターンのトークン」で、スキル自体の費用ではない。`Skill` を呼んだ応答そのものには付かない。

### サブエージェント

- 親の `Agent` の `tool_use.id` が、子の `.meta.json` の `toolUseId` と一致する。種類は `input.subagent_type` と `agentType`。孫も同じ方法で結び付き、`parentAgentId` と `spawnDepth: 2` が付く。
- `toolUseResult` の形は 2 つ。終わるまで待ったときは `totalTokens`・`totalDurationMs`・`totalToolUseCount` があり、background（`isAsync: true`）には無い。どちらにも `agentId` がある。
- **background の結果は、終了の通知に残る。** `queue-operation`（`operation: "enqueue"`）の `content` が `<task-notification>` で始まり、`<tool-use-id>` が `Agent` の呼び出しを指す。`<status>` は `completed`・`failed`・`killed`、`<usage>` に `<subagent_tokens>`・`<duration_ms>`（無いこともある）。同じ通知が `user` や `attachment`（`queued_command`）にも写る。再開すると同じ子の通知が増える。`<result>` は子の返答そのものなので、中に同じタグが入りうる。`Bash` などの background の通知も同じ形。
- **再開**: `SendMessage` の `tool_use`（`input.to` が `agentId`）だけが増え、`Agent` は増えない。会話は同じ `agent-<id>.jsonl` に追記される。
- **Workflow の子**: `.meta.json` に `toolUseId` が無く、`agentType` は `workflow-subagent`、`inWorkflowRun: true`。親の `Workflow` の結果の `toolUseResult.runId` が、フォルダ名 `wf_<id>` と一致する。

### フック

**何も出力せずに成功したフックは、`Stop` を除いて記録されない。** 実行回数や「止めた割合」は、トランスクリプトからは出せない。

| フックの終わり方                           | `PreToolUse`                                                          | `PostToolUse`                                               |
| ------------------------------------------ | --------------------------------------------------------------------- | ----------------------------------------------------------- |
| 終了コード 0、出力なし                     | 記録なし                                                              | 記録なし                                                    |
| 終了コード 0、出力あり                     | `hook_success`                                                        | `hook_success`                                              |
| 止めた（JSON の拒否・block、終了コード 2） | **`attachment` は無い。** `tool_result` にだけ残る（下記）            | `hook_blocking_error`（`blockingError.command` にコマンド） |
| そのほかの終了コード                       | `hook_non_blocking_error`                                             | 同じ                                                        |
| 時間切れ                                   | `hook_cancelled`（`timedOut: true`・`timeoutMs`）。ツールは実行される | 未確認                                                      |

- **`PreToolUse` が止めた記録**: `tool_result` が `is_error: true` で、本文が `PreToolUse:<ツール> hook error: ` で始まる。レコードの `toolDenialKind`（ほかに `user-rejected`・`cancelled`）は `permission-rule` だが、権限ルールによる拒否でも同じ値なので、本文の先頭で見分ける。終了コード 2 なら続けて `[<コマンド>]: ` が入る。**JSON で拒否したときはコマンドが入らず、どのフックか分からない。**
- **`toolDenialKind` の無い拒否の記録もある。** その場合は `is_error: true` の本文の先頭（`The user doesn't want to `、`Permission to use `・`Permission for this `）で、実行の失敗と見分ける。
- `hook_success`・`hook_non_blocking_error`・`hook_cancelled` は、フック 1 個につき 1 件。`command`・`durationMs` がある。同じイベントに複数のフックがあれば、`command` で見分ける。
- `hook_additional_context`・`hook_system_message` は `hook_success` の中身を写したもので、`command` が無い。複数のフックの文脈は 1 件にまとまる。**実行として数えない。**
- 鍵は `toolUseID` と `hookEvent` と `command`。
- **`Stop`** は `system` の `stop_hook_summary` に、出力の有無によらず毎回、全部のフックが載る（`hookInfos[]` の `command`・`durationMs`）。止めた文は `hookErrors`、失敗したフックの番号は `failedHookErrorIndexes`。止めたフックと `async: true` のフックには `durationMs` が無い。`command` に、コマンドではなく表示用の文（`statusMessage` と見られる）が入っていることがある。
- 出力や失敗のあった `Stop` は、`stop_hook_summary` と `attachment` の両方に、同じ `toolUseID` で残る。足すと二重になる。`SubagentStop` は `attachment` だけ。
- **止めた文は会話にも写る**: `PreToolUse` は `tool_result`、`Stop` は `isMeta` の `user`（`Stop hook feedback:` で始まる）。`PostToolUse` の文は `attachment` にだけ残る。

### 写された記録（二重に数えないために）

| 原因                                                  | 写しの見分け方                                                                                  |
| ----------------------------------------------------- | ----------------------------------------------------------------------------------------------- |
| VS Code の fork                                       | `forkedFrom`（`sessionId`・`messageUuid`）が付く。`uuid` は新しく、`messageUuid` が元の `uuid`  |
| `claude -p -r <id> --fork-session`                    | **印が無い。** `uuid` と `timestamp` は元と同じで、`sessionId` だけが新しい                     |
| fork したセッションなどの `subagents/`                | 印が無い。`uuid`・`timestamp`・`sessionId` とも元と同じ記録が、別のセッションのフォルダにもある |
| fork 型のサブエージェント（`.meta.json` の `isFork`） | 自分を起動した親の `Agent` の `tool_use` が、子のファイルにも別の `uuid` で入る                 |

`tool_use.id` はどの写しでも変わらない。ツール呼び出しは `tool_use.id`、ほかの記録は `forkedFrom.messageUuid`（無ければ `uuid`）で重複を除ける。

## 実行中のセッション

`sessions/<pid>.json` は、1 プロセスにつき 1 ファイル。1 プロセスが持つセッションは 1 つ。形式は公式に記載が無い。

| 起動のしかた                | `kind`        | `entrypoint`                                        |
| --------------------------- | ------------- | --------------------------------------------------- |
| 端末                        | `interactive` | `cli`                                               |
| `claude -p`                 | `interactive` | `sdk-cli`                                           |
| Agent SDK（Python）         | `interactive` | `sdk-py`                                            |
| VS Code 拡張                | `interactive` | `claude-vscode`                                     |
| background（`claude --bg`） | `bg`          | `cli`（`jobId` が付く。`jobs/<短い ID>/` ができる） |

- **状態は `status`**: `busy`（動作中）・`waiting`（入力待ち）・`idle`（待機中）。起動直後は空。`waiting` のときは `waitingFor` に理由が入る（許可待ちは `permission prompt`、`AskUserQuestion` は `input needed`）。
- **ファイルがあるだけでは、開いているとは言えない。** 正常終了では消えるが、強制終了（`SIGKILL`）では `busy` のまま残る。`pid` が生きていて、`procStart`（UTC）がそのプロセスの開始時刻と合うことを確かめる（PID は使い回される）。
- 逆に、止めるときは記録がプロセスより先に消える。終わったことは PID で確かめる。
- `claude agents --json`（公式のコマンド）は同じ一覧を返すが、`entrypoint` が出ず、`kind` の `bg` は `background` になる。**死んだプロセスの `.json` を消す副作用がある**（公式に記載なし）。
- フォルダを信頼するかの確認画面が出ている間は、登録簿に載らない。
- Claude Code の中から `claude -p` を起動すると、環境変数 `CLAUDE_CODE_ENTRYPOINT` が引き継がれ、`entrypoint` が親のもの（`claude-vscode` など）になることがある。
- 自分のセッションは、環境変数 `CLAUDE_CODE_SESSION_ID` と比べて見分ける。
- `sessions/*.key` は認証情報なので開かない。
- **実行中のサブエージェント**: `subagents/agent-*.meta.json` の `finished` は、実行中は無く、終わると `true` になる。強制終了では無いまま残りうるので、親が動作中のときだけ数える。ファイルの更新時刻は、長いコマンドの間止まるので使えない。

### 外から届いた文の記録

ほかのセッションなどから届いた文は、トランスクリプトに次の順で現れる。

| 起きたこと     | 現れるレコード                                                                                           |
| -------------- | -------------------------------------------------------------------------------------------------------- |
| 受け取った     | `queue-operation` の `enqueue`（`content` に文が入る）                                                   |
| 待機中に読んだ | `queue-operation` の `dequeue`（文は無い）と `user`。`origin.kind` は `peer`（別のセッション）か `human` |
| 動作中に読んだ | `queue-operation` の `remove`（文がある）と `attachment`                                                 |

許可の確認を省くモードのセッションでは、届いた文が承認待ちになることがある。VS Code では、その間トランスクリプトにも `status` にも現れず、届かなかった場合と見分けられない。

## セッション⇔プロジェクト対応

- `<enc-cwd>` は起動時の cwd の英数字以外をすべて `-` に置き換えたもの。例: `C:\Users\alice\proj` → `C--Users-alice-proj`。
- **シンボリックリンクは解決後の実パスが使われる。** リンク `link-dir` → `real-dir` の中で起動すると、ディレクトリ名もレコードの `cwd` も `real-dir` 側になる。リンク側のパスで探しても見つからないので、`pwd -P` などで実パスにしてから絞る（2.1.322、Linux/WSL2 で確認。Windows の Junction は未確認）。
- **変換は元に戻せない。** `proj/temp` と `proj-temp` はどちらも `proj-temp` になる。プロジェクトの判定は**各レコードの `cwd` を正**にし、ディレクトリ名は絞り込みの手掛かりにとどめる。
- **Windows ではドライブレターの大文字・小文字が起動元の書き方のまま残る。** VS Code から起動すると小文字になりやすく、同じフォルダが `c--Users-alice-proj` と `C--Users-alice-proj` の 2 ディレクトリに分かれる。パスで絞るときはディレクトリ名を大文字小文字を区別せずに比べ、レコードの `cwd` もドライブレターを正規化してから比べる。
- 別の cwd から `claude -p --resume <sessionId>` で再開すると、レコードは元のプロジェクトのファイルに追記される（2.1.326、Windows）。
- 同じセッションを同時に複数のプロセスで再開すると、同じファイルに混ざって追記される（2.1.326）。行の順を1本の会話の順とみなさない。
- `cwd` はセッションの途中で変わりうる（サブディレクトリへの移動など）。プロジェクトは最初の `user` か `attachment` の `cwd` で決めるとよい。
- サブエージェントとの対応:
  - ファイルは親セッションのフォルダ `<sessionId>/subagents/` の下にあり、レコードの `sessionId` は親（Workflow 配下では祖先）のもの、`isSidechain` は true。
  - `.meta.json` の `toolUseId` が、親トランスクリプトの Agent 呼び出し（`tool_use.id`）を指す（無い場合は[サブエージェント](#サブエージェント)）。
  - `projects/<enc-cwd>/*.jsonl` を列挙するときは直下だけを見る。再帰するとサブエージェントを別セッションとして数えてしまう。
- 公式 Agent SDK の `listSessions({dir})`（TS）／`list_sessions`（Python）は git worktree の別パスもまとめて返す（`includeWorktrees`）。`getSessionMessages` と合わせて、形式の参照先として使える。

## 読み取り安全性・保持期間

- **読み取り**: SQLite は使っておらず、ロックもかからない（推定）。書き込み中のファイルは最終行が途中で切れていることがあるので、JSON のパースエラーは行単位で読み飛ばす。文字コードは UTF-8 で、不正なバイトは置換して読む。
- **保持（公式記載）**: `settings.json` の `cleanupPeriodDays`（既定 30、最小 1。0 は検証エラー）を過ぎたものがスイープされる（いつ実行されるかは未確認）。
  - 対象: `projects/*/<session>.jsonl`、`subagents/`（親と一緒に消える）、`tool-results/`、`file-history/`（直近 100 チェックポイント分は残す）、`debug/`、`plans/`、`session-env/`、`tasks/`、`paste-cache/`、`shell-snapshots/`（正常終了時にも削除）。
  - **消えないもの**: `history.jsonl` と `stats-cache.json` は手で消すまで残る（HIPAA 構成のときだけ `history.jsonl` の古い行が消える）。`memory/` も対象外。古いセッションの痕跡はこの 2 つに残りうる。
  - `sessions/<pid>.json` はセッション終了時に消える。
  - Desktop・Cowork で始めたセッションは `desktopSessionCleanupPeriodDays` に従う（v2.1.248 以降）。`--bare` のときと設定が壊れているときはスイープが止まる。
  - 最後にスイープした時刻は `~/.claude/.last-cleanup` にある（公式記載なし）。

## 秘密情報

公式に「平文で保存し暗号化しない。`.env` を読めば値がトランスクリプトに残る」とある。

- **読まない**: `~/.claude/.credentials.json`、`~/.claude/sessions/*.key`。
- **本文として扱い、そのまま出力しない**:
  - 会話・出力: `message.content` の text、`tool_use.input`、`tool_result.content`、`toolUseResult`（`originalFile` はファイル全文）、`tool-results/*.txt`、`api-request-blob`、`api-request-shape`（システムプロンプト・CLAUDE.md の中身）
  - 入力・貼り付け: `attachment`、`queue-operation.content`、`last-prompt`、`history.jsonl` の `display`・`pastedContents`
  - 識別子: `session-owner` の `accountUuid`・`organizationUuid`、`pr-link`、`cwd`（ユーザー名を含む）
  - その他: `file-history/` の写し、`shell-snapshots/`（環境変数）
- 集計や一覧に使うのは `type`・`timestamp`・`message.model`・`usage`・ツール名（`tool_use.name`）・`cost-state` の数値など、本文を含まないフィールドにとどめるのが安全。

## 公式記載／実データ推定の区別

確認: Claude Code 2.1.325（2026-11-17）。

**公式に記載あり**（`code.claude.com/docs/en/claude-directory`、settings、Agent SDK。`claude-code-docs` スキルで最新版を確認できる）

- `~/.claude` の所在と `CLAUDE_CONFIG_DIR`、scratchpad の所在
- トランスクリプトに会話・ツール・システムプロンプト等が平文で入ること
- `subagents/`（メインと同じ形式）、`tool-results/`、`mcp-tasks/`、orphaned / superseded の扱い
- `<project>` のエンコード規則（非英数字を `-`）
- `cleanupPeriodDays`・`desktopSessionCleanupPeriodDays` とスイープの対象・対象外
- SDK の `listSessions` / `getSessionMessages` / `list_sessions`

**実データからの推定**（公式記載なし。バージョン依存・未保証）

- レコードの `type` 一覧と各フィールド
- assistant の 1 ブロック 1 行の分割と `usage` の重複
- `cost-state` の値が累積であること。`claude -p -r` の再開をまたいで続くこと、fork 先では fork 後の分だけになること
- シンボリックリンク解決後の実パスが `<enc-cwd>` と `cwd` に使われること
- ドライブレターの大文字小文字によるディレクトリの分裂、`cwd` の途中変更
- `subagents/workflows/`・`.meta.json`・`journal.jsonl` の構造
- `.last-cleanup`
- 「スキル・サブエージェント・フックの記録」の節の全部
- 「実行中のセッション」の節の全部（`claude agents --json` があることと、`status` の値を除く）

## 未確認事項

- compact の記録のされ方。手動の `/compact` では、要約本文が `isCompactSummary: true` の行に残り、`sessionId` は変わらない（2.1.340、SDK から実行）。SDK のストリームには `system` / `compact_boundary` と `compact_metadata{trigger, pre_tokens, post_tokens}` が出るが、トランスクリプト側の境界の形（`compactMetadata`・`logicalParentUuid` の有無）は未確認。
- 旧形式の `summary`・`progress` レコードが今の版で出るか。古いファイルに残っている可能性はあるので、未知の種別として読み飛ばせるようにしておく。
- サブエージェントのトークン・コストが親の `cost-state` に含まれるか。対話の `/resume` で再開したときも、`claude -p -r` と同じく `cost-state` の累積が続くか。
- `PostToolUse` のフックの時間切れと、フックが起動できなかったときの記録。
- 同じ `message.id` で `usage` の値が違うレコードがまれにある理由（ストリーミング途中の値か）。
- 長いパス（200 文字超など）でディレクトリ名が切り詰め・ハッシュ化されるか。
- CLI 単体で起動したときのドライブレターの大文字小文字。
- `teams/`・`debug/`・`session-env/`・`plans/`・`tasks/` などの中身の形式。
