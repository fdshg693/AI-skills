---
# 同梱ファイル: format.md（B: CLI store.db と C: IDE state.vscdb の詳細）
name: cursor-logs
description: >-
  Cursor（現 Grok Build の Agents Window・IDE と、旧 CLI の cursor-agent/agent）のローカルに残るチャット・エージェント会話ログ
  （projects/*/agent-transcripts の JSONL、CLI の chats/store.db、IDE の state.vscdb）の
  所在・保存系統・レコード構造・プロジェクトとの対応・安全な読み方・秘密情報の扱いを説明する。
  「Cursor の過去の会話を探したい」「Cursor のログを集計・解析したい」「Cursor の会話履歴が
  どこに保存されるか知りたい」「transcript に時刻やモデルが無い理由を知りたい」ときに使う。
  ルールやエージェント機能など Cursor の機能全般は対象外（cursor-docs を使う）。
meta:
  tag: []
  requires_repo_tools: none
  requires_env: none
  dependencies: none
  requires_install: none
  requires_hooks: none
  requires_skills: cursor-docs
  status: experimental
  description: Cursorのローカルログ（3系統）の所在と形式
  version: 1.0.3
---

# Cursor のローカルログ（3 系統）

Cursor IDE（現 Grok Build の Agents Window）と旧 CLI（`cursor-agent`／`agent`）がローカルに残す会話ログの所在と形式をまとめる。新しい端末版の `grok` のログ（`~/.grok/`）は対象外。保存先は 3 系統あり、**A（agent-transcripts の JSONL）を正本**、B（CLI の `store.db`）と C（IDE の `state.vscdb`）を補完として扱う。B・C の内部構造は同梱の [format.md](format.md) にある。

> Cursor の公式文書にはローカル保存形式の記載が見つからない。本スキルの内容は**ほぼすべて実データからの推定で、バージョン依存・未保証**（確認した版と日付は「公式記載と推定の区別」を参照）。

## 所在

| 系統                           | Windows                                                                                                       | macOS / Linux                                                                                    |
| ------------------------------ | ------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------ |
| A. transcript（IDE・CLI 共通） | `%USERPROFILE%\.cursor\projects\<enc-cwd>\agent-transcripts\<sessionId>\<sessionId>.jsonl`                    | `${CURSOR_CONFIG_DIR:-~/.cursor}/projects/<enc-cwd>/agent-transcripts/...`                       |
| A'. サブエージェント           | 同じ `<sessionId>\` の下の `subagents\<id>.jsonl`                                                             | 同左                                                                                             |
| B. CLI chats                   | `%USERPROFILE%\.cursor\chats\<md5(cwd)>\<chatId>\{meta.json, store.db[-wal,-shm], prompt_history.json}`       | `~/.cursor/chats/`（macOS の CLI 2026.12.23 で確認。`~/.config/cursor/chats/` という報告もある） |
| C. IDE SQLite                  | `%APPDATA%\Cursor\User\globalStorage\state.vscdb` と `workspaceStorage\<32hex>\{state.vscdb, workspace.json}` | mac: `~/Library/Application Support/Cursor/User/...`、Linux: `~/.config/Cursor/User/...`         |

- 環境変数 `CURSOR_CONFIG_DIR` で `~/.cursor` を上書きできるという情報がある（サードパーティ文書。未検証）。探索時は既定パスと併せて候補に入れる。
- `projects\<enc-cwd>\` の下にはほかに `terminals/`、`agent-tools/*.txt`、`uploads/`、`canvases/`、`mcps/`、`repo.json`（`{id}`）がある。
- 補助データ: `~/.cursor/ai-tracking/ai-code-tracking.db`（SQLite。`ai_code_hashes` に model・conversationId・timestamp など）。`ide_state.json`・`agent-cli-state.json` は状態フラグだけでログではない。

## 保存系統と正本

| 系統 | 中身                                                 | 位置づけ                                                                                |
| ---- | ---------------------------------------------------- | --------------------------------------------------------------------------------------- |
| A    | 会話本文とツール呼び出しの入力（JSONL）              | **正本**。IDE と CLI の両方が同じ形式で書く。標準ライブラリの JSON 読み込みだけで扱える |
| B    | CLI セッションの完全な状態（ツール結果・推論を含む） | 補完。cwd・タイトル・モデル・作成／更新時刻・tool-result を補う                         |
| C    | IDE Composer/Agent の完全な状態（時刻・ツール結果）  | 補完。セッション一覧・cwd・タイトル・モデル・メッセージ単位の時刻・ツール結果を補う     |

**A の最大の注意点**: A には**時刻・モデル・usage・ツール結果（tool_result）・メッセージ id・親子リンクが無い**。

- 時刻は user 行に埋め込まれた `<timestamp>` タグから復元する（後述）。assistant 行は直前の user 行の時刻を引き継ぐしかない。タグが無ければファイルの mtime で代用する。**`<timestamp>` タグが 1 つも無い transcript もある**ので、時刻は必ず B・C の作成／更新時刻か mtime に落とせるようにする。
- モデル・タイトル・正確な開始／終了時刻は B（`meta.json`・`store.db` の meta）か C（`composerHeaders`・`composerData`）から取る。
- ツール結果は B の `tool-result` か C の `toolFormerData.result` にしかない。A のツール呼び出しとの対応は「同じツール名と引数の出現順」で突き合わせるしかない。
- トークン数・コストはどの系統からもローカルでは実質取れない（C の `tokenCount` は確認した全件で 0）。

## レコード構造（A: transcript JSONL）

1 行 1 JSON。レコード種別は次の 2 つだけ。

| 種別       | フィールド                                                                              | 備考                                                                     |
| ---------- | --------------------------------------------------------------------------------------- | ------------------------------------------------------------------------ |
| メッセージ | `role`（`user`／`assistant`）、`message.content[]`                                      | content 要素は `{type:"text", text}` か `{type:"tool_use", name, input}` |
| ターン終端 | `type:"turn_ended"`、`status`（`success`／`error`／`aborted`）、`error`（任意の文字列） | ファイル末尾に来ることが多い                                             |

最小例（架空値）:

```json
{"role":"user","message":{"content":[{"type":"text","text":"<timestamp>Monday, Nov 16, 2026, 9:00 AM (UTC+9)</timestamp>\n<user_query>\nREADME を要約して\n</user_query>"}]}}
{"role":"assistant","message":{"content":[{"type":"tool_use","name":"Read","input":{"path":"/home/example/proj/README.md"}}]}}
{"role":"assistant","message":{"content":[{"type":"text","text":"要約です。"}]}}
{"type":"turn_ended","status":"success"}
```

### user テキストの埋め込みタグ

- 本文は `<user_query>…</user_query>` で包まれる。
- `<timestamp>Weekday, Mon D, YYYY, H:MM AM (UTC+N)</timestamp>` が user 行のおよそ 9 割に入っている。分単位・UTC オフセット付きのローカル時刻。
  - 曜日・月名は英語固定。ロケールに依存しない解析にする（`strptime` の `%a`/`%b` はロケール依存なので注意）。
  - 日は 1 桁と 2 桁の両方がある。オフセットは `UTC+9` のような形。
- ほかに `<attached_files>`、`<code_selection>`、`<manually_attached_skills>`、`<external_links>`、`<uploaded_documents>` などのタグがある。集計時は本文とタグを分けて扱う。

### tool_use

- `name` の例: `Read`、`Grep`、`Glob`、`StrReplace`、`Write`、`ApplyPatch`、`Shell`、`ReadFile`、`CallDynamicTool`（MCP）、`Task`、`Subagent`、`TodoWrite`、`WebFetch`、`CreatePlan`。版によって増減する前提で、未知の名前を許容する。
- サブエージェントは `Task`／`Subagent` の input `{description, prompt, subagent_type, model?, readonly?, run_in_background?, resume?}` で起動される。CLI 2026.12.23 では `Task` が `CallDynamicTool` に包まれる（次の節）。子の transcript は `subagents/<id>.jsonl` に出るが、**どの呼び出しがどの子かは A だけでは対応付けられない**（`input.model` が A で唯一取れるモデル情報）。

### スキル・サブエージェント・フックの記録

CLI 2026.12.23、macOS、`agent -p`（単発実行）、2026-12-28 に確認した。IDE と対話モードは未確認。**A に残るのは呼び出しだけで、フック・成否・子の ID は B にしかない。**

**スキル**

- モデルが選んだとき: 専用の記録は無い。`Read` の `input.path` が `…/<名前>/SKILL.md` になることから推定する。依頼と関係の無いスキルを読んだ例もあったので、読んだことは使ったことの証拠としては弱い。
- 人が `/<名前>` で始めたとき: `user` の本文に `<manually_attached_skills>` が入り、`Skill Name: <名前>`・`Path:`・`SKILL.md content:` が続く。`Read` は出ない。
- 候補の一覧: A には無い。B の最初の `user` メッセージに `<agent_skill fullPath="…/SKILL.md">説明</agent_skill>` で並ぶ。`fullPath` の先頭は `$3` のような略号になることがある。

**サブエージェント**

- A・B とも、`CallDynamicTool` の `input` が `{namespace: "cursor", toolName: "Task", arguments: {description, subagent_type, prompt, run_in_background?, resume?}}` になる。種類は `arguments.subagent_type`。直前に出る `GetDynamicTools`（`toolName: "Task"`）は定義の取得で、起動ではない。
- 子との対応は B で取れる。子の `store.db` の `subagentInfo.toolCallId` が、親の `tool-call` の `toolCallId` と完全に一致する（値は途中に改行を含む）。親の結果の `highLevelToolCallResult.output.success` にも `agentId`（子の ID）と `durationMs`（文字列）がある。トークンは無い。
- 子の B には `meta.json` が無い。`subagentInfo` の `parentAgentId` は直接の親、`rootParentAgentId` は一番上の親。
- 孫の A は、一番上の親ではなく `<直接の親の ID>/subagents/<孫の ID>.jsonl` に出る。このフォルダには、親自身の `<ID>.jsonl` が無い。
- `resume` で再開すると、同じ子のファイルに続く。`subagentInfo.toolCallId` は最初の呼び出しのままなので、2 回目以降は `arguments.resume` か結果の `agentId` で対応させる。
- 無い種類を指定すると、`output.error` に `Invalid arguments: subagent_type: …` が入り、子はできない。

**フック**（`.cursor/hooks.json` の `preToolUse`）

| 終わり方                                  | 記録（B の `tool-result`）                                                     |
| ----------------------------------------- | ------------------------------------------------------------------------------ |
| 出力なし・`allow`・2 以外の非 0・時間切れ | 無い。ツールはそのまま動く                                                     |
| JSON の `permission: "deny"`              | `Rejected: <user_message>`。`output.rejected.reason` に同じ文、`isError: true` |
| 終了コード 2                              | `Rejected: Hook blocked with message: <stderr>`。ほかは同じ                    |
| `sessionStart` の `additional_context`    | 最初の `user` メッセージの `<hooks_context description="…">`                   |

- どの記録にも、スクリプト名・イベント名・時間が無い。A には拒否も注入も残らない。
- 終了コード 2 は `Hook blocked with message:` で見分けられる。JSON の拒否には決まった文が無く、`reason` があることだけが手がかりになる（承認が要る操作の拒否には `reason` が無い）。
- `agent -p` では `stop` と `subagentStop` のフックは呼ばれなかった。

**ツールの成否**（B の `highLevelToolCallResult`）

- `isError` は、拒否と引数の誤りでは `true`。コマンドの失敗では `output` が `success` ではなく `failure` になり、`exitCode` が入る。`output` のキー（`success`・`failure`・`rejected`・`error`）で見分けるのが確実。
- 承認が要る操作の拒否（`--force` なしの単発実行）は `Rejected: ` の後が空で、`output.rejected` に `reason` が無い。

**再開**（`--resume`）: 同じファイルに続き、写しはできない。CLI のヘルプに fork は無い。

## セッション⇔プロジェクト対応

- **`<enc-cwd>`**: cwd の英数字以外の連続を `-` に置き換え、両端の `-` を落としたものと推定される（例: `C:\work\demo` → `C-work-demo`）。
  - Windows ではドライブ文字の大小が揃わないことがある（`c-work-demo` と `C-work-demo`）。**大文字小文字を無視して照合する。**
  - 変換は可逆ではない（元の `-`・`.`・区切り文字を区別できない）。cwd → enc の方向でだけ使い、正確な cwd は B（`meta.json.cwd`）か C（`workspaceIdentifier.uri.fsPath`・`workspace.json`）から取る。
- 13 桁の数字（エポックミリ秒）や `empty-window` という名前のフォルダは、フォルダを開いていない IDE ウィンドウのもの。C の `composerHeaders.workspaceId` と同じ値になる。
- **セッション ID の共通性**: A の `<sessionId>` は、IDE なら C の `composerId`、CLI なら B の `chatId` と一致する（どちらにも無いものも少数ある）。どちらに id があるかで IDE／CLI を判別できる。A を軸に B・C で補完する。
- B のフォルダ名は `md5(cwd の UTF-8 バイト列)` の hex。C の対応は [format.md](format.md) を参照。

## 読み取り安全性・保持期間

- **SQLite（B・C・ai-tracking）は読み取り専用 URI で開く**: `file:<path>?mode=ro`（`uri=True`）。Cursor 起動中でも開ける。journal_mode は WAL。
  - `immutable=1` でも開けるが WAL を読まないため**直近の書き込みが欠ける**。ロックで開けないときのフォールバックに限り、欠けうることを利用者に伝える。
  - DB ファイルをコピーして読むなら `-wal`・`-shm` も一緒にコピーする。
  - IDE の `globalStorage/state.vscdb` は GB 単位になりうる。`json_extract` で SQL 側で絞り込み、`LIMIT`／`rowid` でページングする。全件を一度にメモリへ載せない。
- **追記中の JSONL**: A は会話中に追記される。最終行が壊れた JSON なら捨てる。
- **保持期間**: 公式の記載は無い。`projects/.agent-data-cleanup-YYYY-MM-DD`（空ファイル）がほぼ毎日作られており、Cursor が自動クリーンアップしていると推定される。基準・日数・対象系統は不明。古いセッションが欠けていても異常とは限らない。逆に、サイドバーから消えても transcript がディスクに残っていたという報告もある。

## 秘密情報

次は読まない、または出力・索引・要約から必ず除外する。

| 対象                                                                             | 扱い                                                         |
| -------------------------------------------------------------------------------- | ------------------------------------------------------------ |
| `blobEncryptionKey`、`speculativeSummarizationEncryptionKey`（`*EncryptionKey`） | B の meta、C の `composerData` にある。必ず除外する          |
| C の `ItemTable` の `secret:*` キー                                              | 読まない                                                     |
| ツール結果（B の `tool-result`、C の `toolFormerData.result`）、C の bubble 本文 | シェル出力・ファイル内容・環境変数が入りうる。原文を出さない |
| B の blobs に混ざるファイル内容キャッシュ                                        | 会話として扱わない                                           |
| `prompt_history.json`、C の `aiService.prompts`、`uploads/`、`terminals/`        | 既定では読まない                                             |
| cwd・URI・パスに含まれるユーザー名                                               | 共有用の出力では伏せる                                       |

A の本文自体も機密を含みうる。会話本文をそのまま外部へ送らない。

## 公式記載と推定の区別

- **公式に記載あり**: なし。docs.grok.com/build（旧 cursor.com/docs）にはローカル保存先・形式の記述が見つからない（関連は shared transcripts と privacy のページ程度）。CLI の help に `--resume [chatId]`・`ls`・`resume`・`create-chat` があることだけは確認できる（保存先の記述は無い）。
- **実データからの推定（バージョン依存・未保証）**: 本スキルのパス・フィールド・エンコード規則・ID の対応・件数に関する記述すべて。
  - 確認した版: **Cursor IDE 3.30 系 / CLI（cursor-agent）2026.10 系、2026-11-17**、Windows 上で読み取り専用で確認。**CLI 2026.12.23、2026-12-28**、macOS で A と B の場所と「スキル・サブエージェント・フックの記録」を確認。
  - Linux のパス、macOS の C のパスの細部、`CURSOR_CONFIG_DIR`、`~/.config/cursor/chats` は forum とサードパーティ文書による傍証のみ。
- 形式は予告なく変わる。読み取りが壊れたら、まず版の違い（C の `composerData._v`、B の `meta.json.schemaVersion`）を確認する。

## 未確認事項

- 自動クリーンアップ（`.agent-data-cleanup-*`）の基準・日数・対象系統（A/B/C）。
- IDE での、`subagents/<id>` と親の呼び出しの対応付け（C の `subagentComposerIds` で取れる見込みだが未検証。CLI は B で確認済み）。
- IDE と CLI の対話モードでの、フックとスキルの記録。
- C の `tokenCount` が常に 0 なのは仕様か。ローカルで usage・cost を取れる場所は ai-tracking.db の model 列以外に見つかっていない。
- Linux での実パス（`~/.cursor` か `~/.config/cursor` か）と、CLI の版ごとの移行。
- Agents Window に変わった後の版で、C の場所と形式が同じか（確認した版は IDE 3.30 系まで）。
- `blobEncryptionKey` がある `store.db` で一部の blob が暗号化されるか（確認範囲ではメッセージは平文 JSON）。
- C の `agentKv:blob:*` の中身と、4 分割 `bubbleId` キーの第 3 要素の意味（[format.md](format.md)）。

## 関連

- B・C の内部構造: [format.md](format.md)
- Cursor の機能全般・公式ドキュメント: **cursor-docs** スキル
