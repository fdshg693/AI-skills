# GitHub Copilot Hooks リファレンス

[SKILL.md](../SKILL.md) の補足。

出典（2026-12-04 確認）:

- 公式リファレンス <https://docs.github.com/en/copilot/reference/hooks-reference>（`.../copilot-cli-reference/cli-hooks-reference` は同じ内容）
- 概念 <https://docs.github.com/en/copilot/concepts/customizations/hooks>
- VS Code <https://code.visualstudio.com/docs/agent-customization/hooks>、<https://code.visualstudio.com/docs/agent-customization/migrate-customizations>
- Copilot CLI 1.0.120 の `copilot help hooks`・`copilot help config`・`copilot help environment`
- Windows 上の CLI 1.0.120 での実測（「実測」と書いたもの）

最新の内容は上記ページか **github-copilot-docs**・**copilot-cli-docs** スキルで確認する。

## 目次

- [読み込み元と順序](#読み込み元と順序)
- [ファイルの書式](#ファイルの書式)
- [エントリのキー](#エントリのキー)
- [環境変数](#環境変数)
- [イベント一覧](#イベント一覧)
- [入力（stdin）](#入力stdin)
- [出力](#出力)
- [終了コードとタイムアウト](#終了コードとタイムアウト)
- [matcher](#matcher)
- [信頼・無効化・制限](#信頼無効化制限)
- [範囲付きルール（hooks ではないが関係する実測）](#範囲付きルールhooks-ではないが関係する実測)
- [未確認・食い違い](#未確認食い違い)

## 読み込み元と順序

全部を合算して実行する。同じイベントのエントリはどれも走り、上位が下位を置き換えることはない。

| 読み込み元               | 場所                                                                                                                                        | ホスト     |
| ------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------- | ---------- |
| ポリシー（ファイル）     | POSIX `/etc/github-copilot/policy.d/*.json`（root 所有・他者書き込み不可）、Windows `C:\ProgramData\GitHub\Copilot\policy.d\*.json`。名前順 | CLI        |
| ポリシー（レジストリ）   | `HKLM\Software\Policies\GitHub\Copilot` の各サブキーの `Policy`（REG_SZ の JSON）                                                           | CLI        |
| リポジトリのファイル     | `.github/hooks/*.json`                                                                                                                      | CLI・cloud |
| ユーザーのファイル       | `~/.copilot/hooks/*.json`（`$COPILOT_HOME/hooks/`）                                                                                         | CLI        |
| リポジトリの設定ファイル | `.github/copilot/settings.json`・`settings.local.json` の `hooks`、**`.claude/settings.json`・`.claude/settings.local.json` の `hooks`**    | CLI        |
| ユーザーの設定ファイル   | `~/.copilot/settings.json` の `hooks`（`~/.copilot/config.json` は読まない。`~/.claude/settings.json` も読まない）                          | CLI        |
| プラグイン               | インストール先の `hooks.json` または `hooks/hooks.json`                                                                                     | CLI        |
| カスタムエージェント     | エージェントの frontmatter の `hooks`。そのエージェントを選んでいる間だけ。リモート・組織のエージェント定義では走らない                     | CLI        |

- 「CLI」は Copilot CLI・VS Code の Copilot ハーネス・Copilot app で共通（公式リファレンスは CLI と cloud だけを書いているが、VS Code の文書は Copilot ハーネスが同じ読み込み元を使うとしている）。
- cloud agent はクローンしたリポジトリの `.github/hooks/*.json` だけを読む。作業ディレクトリはクローン時 `/workspace`、それ以外は `/root`。
- 公式リファレンスの中でも、本文（ポリシー → ユーザー → プロジェクト → プラグイン）と箇条書き（ポリシー → リポジトリ → ユーザー → …）で順序の書き方が食い違う。順序に依存するフックを書かない。

## ファイルの書式

```json
{
  "version": 1,
  "disableAllHooks": false,
  "hooks": {
    "preToolUse": [
      {
        "type": "command",
        "bash": "./scripts/check.sh",
        "powershell": "./scripts/check.ps1",
        "matcher": "bash|powershell",
        "timeoutSec": 10
      }
    ]
  }
}
```

- `version` は `1` だけ。違う値・不正な JSON・配列でないイベント値はファイル全体を捨てる。不正な項目は 1 件ずつ落とされ、ほかの項目は読まれる。
- `settings.json` の `hooks` は同じ形（`version` なしでイベント名をキーにする）だが、1 項目でも不正だとフィールド全体を捨てる。
- イベント名のキーは camelCase（`preToolUse`）か PascalCase の別名（`PreToolUse`）。どちらで書くかでペイロードの形が変わる（[入力](#入力stdin)）。
- Claude Code の入れ子 `{"matcher": "...", "hooks": [ ... ]}` も読む（CLI の changelog）。

## エントリのキー

| キー                               | 対象           | 意味                                                                                                               | 既定                                         |
| ---------------------------------- | -------------- | ------------------------------------------------------------------------------------------------------------------ | -------------------------------------------- |
| `type`                             | 全部           | `command`・`http`・`prompt`                                                                                        | `command`                                    |
| `bash`                             | command        | macOS・Linux（と、`powershell` が無いときの Windows）で bash に渡すコマンド                                        | —                                            |
| `powershell`                       | command        | Windows で PowerShell に渡すコマンド                                                                               | —                                            |
| `command`                          | command        | `bash` と `powershell` の両方の代わり（明示した方が優先）                                                          | —                                            |
| `windows`・`linux`・`osx`          | command        | `command` を OS ごとに上書き（`copilot help hooks` に記載。公式リファレンスではエージェントの frontmatter だけ）   | —                                            |
| `exec`・`args`                     | command（CLI） | シェルを通さずに起動する実行ファイルと引数の配列。パイプ・リダイレクト・グロブは使えない。シェルのキーと併用しない | —                                            |
| `cwd`                              | command        | 作業ディレクトリ。リポジトリルート基準の相対か絶対                                                                 | リポジトリルート（リポジトリ外ではカレント） |
| `env`                              | command        | 追加の環境変数。変数展開される                                                                                     | —                                            |
| `timeoutSec`（別名 `timeout`）     | command・http  | タイムアウト秒。`timeout` は `timeoutSec` が無いときだけ使われる                                                   | 30                                           |
| `matcher`                          | エントリ       | [matcher](#matcher)                                                                                                | 全部に当たる                                 |
| `url`・`headers`・`allowedEnvVars` | http           | JSON を POST する先。`preToolUse`・`permissionRequest` と `allowedEnvVars` 使用時は https 必須                     | —                                            |
| `prompt`                           | prompt         | 自動送信するテキスト（スラッシュコマンドも可）。`sessionStart` だけ                                                | —                                            |

- 相対パスのスクリプト（`./scripts/check.sh`）は作業ディレクトリ基準で、フックファイルの隣ではない。隣のスクリプトは bash なら `"$COPILOT_HOOK_DIR/check.sh"`、PowerShell なら `& (Join-Path $env:COPILOT_HOOK_DIR 'check.ps1')`。
- bash の実体は `COPILOT_BASH_PATH` で変えられる（Windows の既定は PATH 上の bash）。
- 実測: Windows で `"command": "python \"<絶対パス>\""` は PowerShell 経由で走った。

## 環境変数

| 変数                                                   | 中身                                                                                                                 |
| ------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------- |
| `COPILOT_PROJECT_DIR`（`CLAUDE_PROJECT_DIR` としても） | リポジトリルート（リポジトリ外では作業ディレクトリ）                                                                 |
| `COPILOT_HOOK_DIR`                                     | そのフックを定義したファイルのディレクトリ                                                                           |
| `COPILOT_HOOK_DEPTH`                                   | フック起動の入れ子の深さ（CLI 自体がフックから起動されていなければ `1`）。セッションが互いを起動し続けるのを止める用 |
| `COPILOT_CLI`                                          | `1`                                                                                                                  |
| `COPILOT_TRACEPARENT`・`COPILOT_TRACESTATE`            | 呼び出し元の W3C trace context（あれば）                                                                             |
| `COPILOT_PLUGIN_ROOT`・`COPILOT_PLUGIN_DATA`           | プラグインのフックだけ。`PLUGIN_ROOT`・`CLAUDE_PLUGIN_ROOT`・`CLAUDE_PLUGIN_DATA` としても渡る                       |

- Copilot 本体の PID やセッション ID を表す変数はフックに渡らない（`COPILOT_AGENT_SESSION_ID` はエージェントのシェルコマンドにだけ渡る）。
- 実測: フックはシェル経由で起動され、`ppid` は呼び出しのたびに違うシェルの PID になる。Windows で `python` がシム（pnpm・mise など）だと、親は短命の `python.exe` になり、祖先をたどってもシェル以外の最初のプロセスは Copilot 本体ではない。

## イベント一覧

| イベント（camelCase / PascalCase 別名）     | 発火                                                                   | matcher の対象      | 止められるか                       | cloud agent             |
| ------------------------------------------- | ---------------------------------------------------------------------- | ------------------- | ---------------------------------- | ----------------------- |
| `sessionStart` / `SessionStart`             | 新規・再開のセッション開始                                             | —                   | いいえ（文脈を足すだけ）           | ジョブごとに 1 回       |
| `sessionEnd` / `SessionEnd`                 | セッション終了（`/clear` でも。そのときは切り離して実行）              | —                   | いいえ（出力は無視）               | ジョブごとに 1 回       |
| `userPromptSubmitted` / `UserPromptSubmit`  | ユーザーがプロンプトを送った                                           | —                   | 記載なし                           | 最大 1 回               |
| `userPromptTransformed`                     | プロンプトがモデル向けの内容に変換された（システム通知では発火しない） | —                   | いいえ（書き換えだけ）             | 発火                    |
| `preToolUse` / `PreToolUse`                 | ツール実行の前                                                         | `toolName`          | はい（`allow`・`deny`・`ask`）     | 発火（`ask` は `deny`） |
| `postToolUse` / `PostToolUse`               | ツールが成功した後                                                     | `toolName`          | 結果の差し替え・文脈の追加         | 発火                    |
| `postToolUseFailure` / `PostToolUseFailure` | ツールが失敗した後                                                     | —                   | 文脈の追加                         | 発火                    |
| `permissionRequest` / `PermissionRequest`   | 許可の判断の前                                                         | `toolName`          | はい（`allow`・`deny`）            | 発火しない              |
| `agentStop` / `Stop`                        | メインエージェントのターン終了（`sessionEnd` とは別）                  | —                   | はい（`block` で次のターンを強制） | 発火                    |
| `subagentStart`                             | サブエージェントの起動直前                                             | `agentName`         | いいえ                             | 発火                    |
| `subagentStop` / `SubagentStop`             | サブエージェントの正常終了                                             | —                   | はい（`block` で続行を強制）       | 発火                    |
| `errorOccurred` / `ErrorOccurred`           | 実行中のエラー                                                         | —                   | いいえ（出力は無視）               | 発火                    |
| `preCompact` / `PreCompact`                 | コンパクションの直前                                                   | `trigger`           | いいえ                             | `trigger: "auto"` だけ  |
| `notification`                              | システム通知（非同期・fire-and-forget）                                | `notification_type` | いいえ                             | 発火しない              |

- `notification_type`: `permission_prompt`・`elicitation_dialog`・`agent_idle`・`agent_completed`・`shell_completed`・`shell_detached_completed`。
- 作業ディレクトリの変更を知らせるイベントは無い。
- 暴走防止: `agentStop` が 8 回続けて `block` すると CLI がターンを終える。

## 入力（stdin）

**イベント名の書き方で 2 系統に分かれる。**

| 項目               | camelCase 名（`preToolUse`）                            | PascalCase 名（`PreToolUse`）                                                    |
| ------------------ | ------------------------------------------------------- | -------------------------------------------------------------------------------- |
| 共通フィールド     | `sessionId`・`timestamp`（数値・エポックミリ秒）・`cwd` | `hook_event_name`・`session_id`・`timestamp`（ISO 8601 文字列）・`cwd`           |
| ツール名           | 実行時の名前（`bash`・`view`・`edit` …）                | `PreToolUse`・`PermissionRequest` では Claude の名前（`Bash`・`Read`・`Edit` …） |
| サブエージェント内 | `agentId`・`agentType`・`parentAgentId`                 | `agent_id`・`agent_type`・`parent_agent_id`                                      |

- 公式リファレンスは PascalCase 側を「VS Code compatible format」と呼ぶ。`subagentStart`・`userPromptTransformed`・`notification` には PascalCase の別名が無く、`PermissionRequest`・`SubagentStart`・`Notification` は camelCase のフィールドのまま（`copilot help hooks`）。
- 実測: `toolArgs` は JSON 文字列ではなくオブジェクトで来た。
- 実測: camelCase 名で登録すると、`sessionStart`・`sessionEnd`・`userPromptSubmitted`・`postToolUse`・`agentStop`・`subagentStart`・`subagentStop` のペイロードに**イベント名が入らない**（1 本のスクリプトを複数イベントに登録するなら、イベント固有のフィールドで見分けるか、コマンドの引数で渡す）。`notification` には `hook_event_name: "Notification"`、`permissionRequest` には `hookName: "permissionRequest"` が入る。
- 実測: サブエージェント内のイベント（`userPromptSubmitted`・`postToolUse`・`agentStop` など）の `sessionId` はサブエージェントの ID（`agentId` と同じ）で、親のセッション ID は `parentAgentId`。`subagentStart`・`subagentStop` は親側で発火し、`sessionId` は親のまま `agentId`・`parentAgentId` が付く。`events.jsonl` でもサブエージェントのレコードにはトップレベルの `agentId` が付く。

イベント固有のフィールド（camelCase 側。PascalCase 側は snake_case にしたもの）:

| イベント                | フィールド                                                                                                                                     |
| ----------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------- |
| `sessionStart`          | `source`（`startup`・`resume`・`new`）、`initialPrompt?`                                                                                       |
| `sessionEnd`            | `reason`（`complete`・`error`・`abort`・`timeout`・`user_exit`）                                                                               |
| `userPromptSubmitted`   | `prompt`                                                                                                                                       |
| `userPromptTransformed` | `prompt`・`transformedPrompt`                                                                                                                  |
| `preToolUse`            | `toolName`・`toolArgs`（PascalCase は `tool_input`）                                                                                           |
| `postToolUse`           | `toolName`・`toolArgs`・`toolResult`（`{resultType: "success", textResultForLlm}`）                                                            |
| `postToolUseFailure`    | `toolName`・`toolArgs`・`error`                                                                                                                |
| `agentStop`             | `transcriptPath`・`stopReason`（`end_turn`）・`stop_hook_active`（camelCase 側でも snake_case）                                                |
| `subagentStart`         | `transcriptPath`・`agentName`・`agentDisplayName?`・`agentDescription?`                                                                        |
| `subagentStop`          | `transcriptPath`・`agentId`・`agentType`・`agentName`・`agentDisplayName?`・`response`（PascalCase は `last_assistant_message`）・`stopReason` |
| `errorOccurred`         | `error`（`{message, name, stack?}`）・`errorContext`（`model_call`・`tool_execution`・`system`・`user_input`）・`recoverable`                  |
| `preCompact`            | `transcriptPath`・`trigger`（`manual`・`auto`）・`customInstructions`                                                                          |
| `notification`          | `hook_event_name: "Notification"`・`message`・`title?`・`notification_type`                                                                    |
| `permissionRequest`     | `toolName`・`toolInput`（`requestSandboxBypass` を含みうる）。入力の全体は公式に記載なし                                                       |

- 実測: `agentStop` の `transcriptPath` は `~/.copilot/session-state/<sessionId>/events.jsonl`。その形式は **copilot-logs** スキル。

## 出力

stdout を行ごとに見て、`{"type": "progress"}` の 1 行 JSON はタイムラインの表示に回して除き、残りの行をつなげて 1 つの JSON として読む。空・不正 JSON は「出力なし」。JSON を 2 つ並べると不正になり、どちらも捨てられる。上限は 1 回 10 MiB。

| イベント                      | 受け付けるフィールド                                                                                                |
| ----------------------------- | ------------------------------------------------------------------------------------------------------------------- |
| `sessionStart`                | `additionalContext`（複数のフックの分は空行でつなぐ）                                                               |
| `sessionEnd`                  | なし                                                                                                                |
| `userPromptSubmitted`         | `modifiedPrompt`（SDK のフックだけ。設定ファイルのフックの出力は捨てる、と公式リファレンス）                        |
| `userPromptTransformed`       | `modifiedTransformedPrompt`                                                                                         |
| `preToolUse`                  | `permissionDecision`（`allow`・`deny`・`ask`）、`permissionDecisionReason`（`deny` では必須）、`modifiedArgs`       |
| `postToolUse`                 | `modifiedResult`、`additionalContext`（合計 10 KB まで）                                                            |
| `postToolUseFailure`          | `additionalContext`                                                                                                 |
| `permissionRequest`           | `behavior`（`allow`・`deny`）、`message`（`deny` 時にモデルへ）、`interrupt`（`deny` と併せてエージェントを止める） |
| `agentStop`                   | `decision`（`block`・`allow`）、`reason`（`block` のとき次のターンのプロンプト）                                    |
| `subagentStart`               | `additionalContext`（サブエージェントの最初のユーザーメッセージの前に付く）                                         |
| `subagentStop`                | `decision`・`reason`・`modifiedResponse`                                                                            |
| `errorOccurred`・`preCompact` | なし                                                                                                                |
| `notification`                | `additionalContext`（ユーザーメッセージとして前置きされ、アイドルなら処理が始まる）                                 |

## 終了コードとタイムアウト

| 結果         | 扱い                                                                                                                                                            |
| ------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 0            | 成功。stdout があれば JSON として読む                                                                                                                           |
| 2            | 既定は警告（stderr を表示して続行）。`preToolUse`・`permissionRequest` は拒否（stdout の JSON を拒否に併合）。`postToolUseFailure` は stdout を失敗の説明に足す |
| その他の非 0 | 失敗として記録して続行（fail-open）。**`preToolUse` だけは "hook errored" で拒否**                                                                              |
| クラッシュ   | `preToolUse` は拒否（fail-closed）                                                                                                                              |
| タイムアウト | `timeoutSec` で止めて記録し、続行。`preToolUse` もポリシーのフックも含めて fail-open                                                                            |

- `preToolUse` の HTTP フックは、ネットワークエラー・タイムアウト・2xx 以外のどれでも通す（fail-open）。
- 起動時か `/cd` でリポジトリに入ったとき、設定の誤りは `! Invalid hook configuration in FILE: REASON` と表示される。

## matcher

- `^(?:PATTERN)$` として値全体に当てる。不正な正規表現のエントリは警告を出して飛ばす。省略すると全部に当たる。
- 対象: `preToolUse`・`postToolUse`・`permissionRequest` は `toolName`、`notification` は `notification_type`、`subagentStart` は `agentName`、`preCompact` は `trigger`。そのほかのイベントの matcher は記載なし。
- PascalCase の `PreToolUse`・`PermissionRequest` は Claude の規則: `*`・`**`・空は全部、リテラルか `|` の並びは実行時の名前か Claude の名前に当たり、それ以外は Claude の名前に対する大文字小文字を区別する正規表現。
- ツール名の対応（PascalCase のペイロード）: `bash`・`powershell` → `Bash`、`view` → `Read`、`create` → `Write`、`edit`・`str_replace_editor`・`apply_patch` → `Edit`、`grep`・`rg` → `Grep`、`glob` → `Glob`、`web_fetch` → `WebFetch`、`web_search` → `WebSearch`、`ask_user` → `AskUserQuestion`、`update_todo` → `TodoWrite`、`task` → `Agent`（`Task` も可）。そのほかは実行時の名前のまま。
- 実行時のツール名の例: `ask_user`・`bash`・`create`・`edit`・`glob`・`grep`・`powershell`（cloud には無い）・`task`・`view`・`web_fetch`。

## 信頼・無効化・制限

- **フォルダーの信頼**: リポジトリのフック（`.github/hooks/`・リポジトリの設定ファイル）は、フォルダーを信頼するまで走らない。信頼済みフォルダーは `~/.copilot/config.json` の `trustedFolders` に入る。`-p` では `--trust-folder` を付けて初めて走った（実測）。`--trust-folder` は起動ディレクトリだけを信頼するので、サブディレクトリから起動するとリポジトリルートの `.github/hooks` は「Skipped repository hooks」の警告を出して飛ばされる（実測。ルートから起動するか `-C <root>`）。`COPILOT_ALLOW_ALL=true` もフォルダーを信頼したことになる。
- **ポリシーのフック**: 管理者が入れ、ユーザーは変えられない。sandbox の外で走り、フォルダーの信頼と無関係に使える。`disableAllHooks` でも止まらない。
- **`disableAllHooks`**: フックファイルに書くとそのファイルだけを止める（CLI・cloud）。リポジトリの `settings.json` に書くと、そのリポジトリのセッションでユーザー・リポジトリ・プラグインの全フックを止める（CLI だけ）。
- **`disabledHooks`**: 見つかったが走らせないフック（内容のハッシュがキー）。ポリシーのフックは止められない（`copilot help config`）。
- **管理された制限**: `strictPluginOnlyCustomization`（`true` か `"hooks"` を含む配列）は単独のユーザー・リポジトリのフックを止める。`allowManagedHooksOnly: true` は管理されたフックと、管理された `enabledPlugins` が要求するプラグインのフックだけを許す。
- **sandbox**（CLI）: セッションの sandbox が有効なら、リポジトリ・ユーザー・プラグインのコマンドフックもシェルコマンドと同じ制限で走る。`cwd`・`env` で権限は広がらない。
- **cloud agent**: 非対話で、ツールの許可は事前に与えられ、通知は無い。ファイルシステムは使い捨て（残したい出力は `http` で送る）。外向き通信は既定で GitHub/Copilot のホストだけ。

## 範囲付きルール（hooks ではないが関係する実測）

Claude Code のフックで行う「範囲付きルールの注入」を Copilot で省けるかに関わるので、ここに残す（Windows 上の CLI 1.0.120 で実測）。

- `.claude/rules/*.md` のうち `paths:` frontmatter が無いものは、本文がセッション開始時からシステムプロンプトに入る。
- `paths:` があるものは本文が入らず、`Path`（glob）・ファイルの絶対パス・`Description` の表として載るだけ。本文はモデルが必要と判断したときに `view` ツールで読む（強制ではないので、一致するファイルを触っても読まないことも、一致しないのに読むこともありうる）。

## 未確認・食い違い

- `userPromptSubmitted` の `additionalContext`: `copilot help hooks`（1.0.120）は「足せる」、公式リファレンスは「設定ファイルのフックの出力は捨てる」。
- `windows`・`linux`・`osx` キー: `copilot help hooks` は通常のフックで使えるとし、公式リファレンスはエージェントの frontmatter だけに書く。
- 読み込み元の順序（[上記](#読み込み元と順序)）。
- VS Code の Copilot ハーネスで `notification` イベントが発火するか。
