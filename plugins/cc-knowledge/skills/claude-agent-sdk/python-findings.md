# Python SDK の実測

公式文書に書かれていない、または読み落とすと危険な `claude_agent_sdk` の挙動。API の型と仕様は [python.md](python.md) の手順で公式ページを確認する。

- 環境: `claude-agent-sdk` 0.2.157、Windows 11、Haiku 5.5、2026年11〜12月。Claude Code CLI の版は、記録があるものだけ項目に書いた。
- 2026年9月の確認だけは SDK の版の記録が無く、その項目に書いた。
- **当時の版での結果で、ほかの版では測り直していない。** 多くは各1回の確認。TypeScript SDK では測っていない。
- 「クライアント」は `ClaudeSDKClient` を指す。

目次: [公式ページ](#先に読む公式ページ) / [権限と承認の関門](#権限と承認の関門) / [開始と再開](#セッションの開始と再開) / [接続中に変えられるもの](#接続中に変えられるもの) / [圧縮・文脈量・費用](#圧縮と文脈量と費用) / [停止と割り込み](#停止と割り込み)

## 先に読む公式ページ

次は公式に記載がある（2026年12月に確認）。以下の節で「公式どおり」と書いたものは、公式の説明を実際の動きでも確かめたもの。

| 知りたいこと                                                                                         | slug                                 |
| ---------------------------------------------------------------------------------------------------- | ------------------------------------ |
| 権限の評価順、`allowed_tools` のグロブが効く範囲、裸の名前とスコープ付きの `disallowed_tools` の違い | `agent-sdk/permissions`              |
| `resume` で別のシステムプロンプトを渡しても、圧縮されるまで初回のものが使われること                  | `agent-sdk/modifying-system-prompts` |
| `total_cost_usd` が会話の累計になること                                                              | `agent-sdk/cost-tracking`            |
| Python の `@tool` が `structuredContent` を転送しないこと                                            | `agent-sdk/custom-tools`             |
| 文字列の `system_prompt` がコマンドラインの長さの上限を受けること                                    | `agent-sdk/python`                   |

## 権限と承認の関門

**`can_use_tool` は、それより前の段階で許可された呼び出しでは呼ばれない。** 承認の関門にするなら、対象のツールを `allowed_tools` に載せず、`permission_mode` も `default` にする（評価順は公式どおり）。

| 構成                                                                | 結果                                                                                                                                                  |
| ------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------- |
| `default`                                                           | `can_use_tool` が呼ばれる                                                                                                                             |
| `auto`                                                              | カスタムツールの呼び出しでも `can_use_tool` は呼ばれずに実行された。Git の履歴を消す `git push --force` を頼む内容の呼び出しも、分類器が通した（1回） |
| `bypassPermissions`                                                 | カスタムツールは `can_use_tool` が呼ばれずに実行された（公式どおり。公式によると、どのモードでも自動では許可されない一部の操作はコールバックに回る）  |
| `auto` ＋ `PreToolUse` フックが `deny`                              | 実行されず、`permission_denials` に載る                                                                                                               |
| `auto` ＋ `PreToolUse` フックが `ask`                               | `can_use_tool` に回る                                                                                                                                 |
| `default` で接続してから `set_permission_mode("bypassPermissions")` | 失敗する（接続時に指定していないため）                                                                                                                |

- すべての呼び出しを検査したいなら `PreToolUse` フックを使う。
- `tools=[]` は組み込みツールだけを外し、MCP ツールは残る（公式どおり）。
- `can_use_tool` の中で 200 秒待ってから答えても、SDK・CLI とも打ち切らなかった（公式には無期限に待てるとある）。
- 拒否は、そのターンの `ResultMessage.permission_denials` に載り、次のターンへは累積しない。
- `allowed_tools` に裸のツール名を載せて `can_use_tool` も渡すと、`CanUseToolShadowedWarning` が出る。そのツールが関門を通らない、という警告なので、意図どおりか確かめる。

### ダミーの `PreToolUse` フック

公式の例は、`can_use_tool` のためにストリームを開いておくダミーのフックを登録する。

- `query()` にプロンプトのジェネレータを渡す構成: 公式の回避策に従い、フックを登録した状態で動作を確認した（2026年9月、SDK の版の記録なし）。
- `ClaudeSDKClient` で、`connect()` をプロンプト無しで呼ぶ構成: フックの有無で結果は変わらず、無くても `can_use_tool` が呼ばれた。`connect()` にプロンプトを渡す場合は測っていない。

## セッションの開始と再開

| 挙動                                                                                                                                                                                                  | CLI     |
| ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------- |
| 初回に `session_id=<UUID>` を渡すと、全メッセージと JSONL のファイル名がその ID になる。UUID でない値は `connect()` で `ProcessError`（UUID が必須なのは公式どおり）                                  | 2.1.326 |
| `session_id` と `resume` を同時に渡すと `ProcessError`（公式どおり。`fork_session` も渡すときだけ併用できる）。新規は `session_id`、再開は `resume` と使い分ける                                      | 2.1.326 |
| 一度も問い合わせていない ID は `resume` できない（`No conversation found`）。同じ ID を `session_id` に渡して開き直すと通る                                                                           | 2.1.326 |
| JSONL が無い会話の `resume` は、最初の問い合わせではなく `connect()` で `ResultError` になる                                                                                                          | 2.1.326 |
| 再開時に MCP ツールを減らすと、使えるツールは減るが、システムプロンプトは初回のまま。プロンプトにツールの説明を書いていると、モデルが無いツールを呼び `No such tool available` になる                 | 2.1.326 |
| 承認待ちの `interrupt()`、生成中の `interrupt()`、承認待ちでの `claude` の強制終了のどの後でも `resume` できた。強制終了では、承認待ちだった `tool_use` は JSONL に残らず、ユーザーの発言だけが残った | 2.1.326 |

`ProcessError` の文には理由が出ないことがある（`Check stderr output for details`）。`stderr` コールバックで標準エラーを残しておく。

存在しないモデル名でも `connect()` は成功し、例外も出ない。最初のターンが `ResultMessage(subtype="success", is_error=True)` で終わる。**`subtype` だけで成功と判断せず、`is_error` も見る（公式どおり）。**

### 会話のフォーク

`resume` ＋ `fork_session=True` は、`can_use_tool` の中（ツールの結果がまだ無い途中の会話）からでも開けた。フォークは別の ID になり、そのやり取りは元の会話に混ざらなかった。

## 接続中に変えられるもの

| 変えたいもの        | 方法                                                                                                                                                                                                                                                                                                                                                                                                           |
| ------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| モデル              | `set_model()`。会話は続く                                                                                                                                                                                                                                                                                                                                                                                      |
| 権限モード          | `set_permission_mode()`（上の表の制限あり）                                                                                                                                                                                                                                                                                                                                                                    |
| Effort・`max_turns` | 接続中に変えるメソッドは無い。`disconnect()` し、新しい値と `resume` でつなぎ直す                                                                                                                                                                                                                                                                                                                              |
| システムプロンプト  | 既定では、`resume` しても会話が圧縮されるまで初回のまま。新しいセッションにするか、発言で伝える。公式には、`system_prompt` のオブジェクト形式で `snapshot` を false にすると毎回組み直すとある（未測定。CLI では、継続で `--system-prompt-snapshot off` を足して、効かなかった例と効いた例がある。版も渡し方も違い、原因は分かっていない。`claude-cli-docs` スキルの `headless-findings.md` の「継続」を参照） |

- つなぎ直しは約2秒（`disconnect` 約0.9秒、`connect` 約1.1秒）。前の会話を覚えたまま続き、in-process の MCP サーバと `can_use_tool` も新しい接続で効いた（CLI 2.1.326）。
- 同じ会話を2つのプロセスで開かないよう、古い接続を切ってから開く。

### `max_turns`

- クライアントでは `query()` ごとに数え直す（公式どおり）。会話全体の上限にはならない。
- `max_turns=2` では、ツール呼び出し2回の後の3回目の応答で止まり、`num_turns=3`・`subtype=error_max_turns` になった（CLI 2.1.326）。
- 上限で止まった会話も、`max_turns` を増やした `resume` で続けられた（公式どおり）。済んだツール呼び出しは繰り返さず、残りだけを進めた。

## 圧縮と文脈量と費用

特記が無ければ CLI 2.1.340。

- `client.query("/compact <指示>")` は `tools=[]`・`setting_sources=[]` でも効く。`session_id` は変わらず、`compact_boundary`、要約本文の `UserMessage`、`Compacted` という出力の `UserMessage`、`num_turns=0` の `ResultMessage` の順に届く。この2つの `UserMessage` を利用者の発言として表示しないよう見分ける。
- 自動圧縮は既定で有効（公式どおり）。`ClaudeAgentOptions.env` の `DISABLE_AUTO_COMPACT=1` で止まる。`DISABLE_COMPACT=1` は手動の `/compact` も止める。
- `CLAUDE_AUTOCOMPACT_PCT_OVERRIDE=50` は閾値を変えなかった。公式は、モデルの上限より手前で圧縮するセッションにだけ効くと説明している。効いたかは `get_context_usage()` の `autoCompactThreshold` で確かめる。
- `get_context_usage()` はツールの実行中にも返る（0.4秒未満）。`maxTokens` は同じ会話の途中で変わることがあった（1,000,000 → 400,000）。最初の値を持ち回らず、その時点の `percentage` を使う。
- `total_cost_usd` と `duration_api_ms` は会話の累計で、`resume` でつなぎ直しても続く。`num_turns`・`duration_ms` は1回分。1回分の費用は前の `total_cost_usd` との差で求める（CLI 2.1.337）。公式の説明では、CLI 2.1.277 より前は再開すると 0 から始まり、累計が保存されるのはプロセスが正常に終了したとき。強制終了の後は抜けがありうる。
- `ResultMessage` には、CLI の stream-json の `result` 行にある `model_usage_since_last_result` は無かった（CLI 2.1.337）。別のプロセスで始めた会話を再開した直後は、前回の累計を保存していなければ1回分を出せない。
- 新しい `session_id` の会話へ切り替えると、`total_cost_usd` は 0 から数え直す。差を取る基準も 0 に戻す。

## 停止と割り込み

- `interrupt()` は、承認待ち・ツールの実行中・生成中のどれでも 0.02 秒以内に返った。ターンは `error_during_execution`（`terminal_reason` は `aborted_tools` か `aborted_streaming`）で終わり、`ResultMessage` まで読み切れば次の `query()` も通る。
- 割り込むと、待っている `can_use_tool` や実行中の in-process ツールのコルーチンに `CancelledError` が届く。拒否などの値に変えず、後始末をしてから投げ直す。ツールが子プロセスを起動しているなら、ここで止める。
- `connect()` の途中で止めるときは、`connect()` のタスクを `cancel()` してから `disconnect()` する。`disconnect()` だけだと、プロセスは消えても `connect()` が戻らなかった（10秒で打ち切り）。
- **CLI のプロセスが先に終わっていると、`interrupt()` は返らないことがある。** 60秒後に素の `Exception`（`Control request timeout: interrupt`）になった。片付けの最中なら `CLIConnectionError` になることもある。ターンの終了と短い上限時間（数秒）の、先に来たほうで待ちを切り上げ、例外が出ても後始末まで進める。

### Windows

- コンソールの Ctrl-C は、自分のプロセスだけでなく子の `claude` にも直接届く。`claude` が先に終わり、ターンは約0.2秒で `error_during_execution` になる。続けて `interrupt()` を呼ぶと、上の「返らない」状態になる。
- そのため、SIGINT を受け取った時点で「中断した」という印を同期的に立て、ターンが先に終わっても通常の失敗として処理しないようにする。
- SDK の片付けの最中に2回目の Ctrl-C が `KeyboardInterrupt` として届くと、`asyncio.Runner.close()` が固まることがあった（`query()` を使う構成、2026年11月）。
- `SelectorEventLoop` では子プロセスを起動できず、`CLIConnectionError`（元は `NotImplementedError`）になる。uvicorn 0.54.0 は `reload` や複数の `workers` を使うとこのループを選ぶ。
