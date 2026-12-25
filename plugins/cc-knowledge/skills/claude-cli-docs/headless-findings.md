# `claude -p` をプログラムから起動するときの実測

`claude --help` と公式文書に書かれていない、または読み落とすと危険な挙動の実測。オプションの意味は `output/help_result.yaml`、機能の仕様は `claude-code-docs` スキルで確認する。

- 環境: 特記が無ければ Windows 11、Haiku 5.5、2026年11〜12月。**項目ごとに書いた版での結果で、ほかの版では測り直していない。** 多くは各1回の確認で、割合や保証としては読まない。
- `auto` の分類器の判定と、モデルが自分で見送った操作は、モデルと依頼の文で変わる。
- 使っている版と違うときや、安全に関わる判断に使うときは、使い捨てのディレクトリで確かめ直す。

stream-json の行を読み取るプログラムを書くときは [stream-json-lines.md](stream-json-lines.md) も読む。

目次: [公式ページ](#先に読む公式ページ) / [起動と引数](#起動と引数) / [終了コードと結果](#終了コードと結果) / [継続](#継続--resume) / [実行中に発言を足す](#実行中に発言を足す--input-format-stream-json) / [権限モード](#権限モードと通る操作) / [プロジェクトの指示](#プロジェクトの指示を読み込ませる) / [MCP](#mcp-サーバを渡す) / [起動する側のプロセス](#起動する側のプロセス) / [測るときの注意](#自分で測るときの注意)

## 先に読む公式ページ

次は公式に記載がある（2026年12月に確認）。以下の節で「公式どおり」と書いたものは、公式の説明を実際の動きでも確かめたもの。

| 知りたいこと                                                                                                                                                                   | ページ                                                                                                            |
| ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------- |
| `--resume` で付け直すフラグ（`--tools`・`--allowedTools`・`--mcp-config`・`--add-dir`・`--settings` などは**引き継がれない**）、再開時の権限モード、別のディレクトリからの再開 | [sessions](https://code.claude.com/docs/en/sessions)                                                              |
| 継続でシステムプロンプトのフラグを変えても、圧縮されるまで初回の文面が使われること                                                                                             | [cli-reference](https://code.claude.com/docs/en/cli-reference) の「System prompt flags in resumed conversations」 |
| 終了時にバックグラウンドの処理を待つこと、SIGTERM での停止、`--bare`、`--permission-prompts none`                                                                              | [headless](https://code.claude.com/docs/en/headless)                                                              |
| 権限モードごとの意味、保護されたパス（`.claude/rules/` など。`acceptEdits` では確認が要るので、`-p` では拒否になる）、`auto` の条件                                            | [permission-modes](https://code.claude.com/docs/en/permission-modes)                                              |
| 複合コマンド・`timeout`・リダイレクト・環境変数の代入と、Bash の許可ルールの関係                                                                                               | [permissions](https://code.claude.com/docs/en/permissions)                                                        |
| 実行中のターンに送った発言がいつ読まれるか（`priority` の `next`・`later`・`now`。TypeScript SDK の型の説明）                                                                  | [agent-sdk/typescript](https://code.claude.com/docs/en/agent-sdk/typescript) の `SDKUserMessage`                  |
| 継続した会話の費用が累計になること                                                                                                                                             | [agent-sdk/cost-tracking](https://code.claude.com/docs/en/agent-sdk/cost-tracking)                                |
| `--max-budget-usd` が、継続では累計ではなくその回の分だけに効くこと（CLI 2.1.354 でも同じ動きだった）                                                                          | [cli-reference](https://code.claude.com/docs/en/cli-reference) の `--max-budget-usd`                              |
| 費用の上限は応答が届いた後に比べるので、最後の応答の分だけ超えうること（CLI 2.1.354 でも超過した）                                                                             | [agent-sdk/agent-loop](https://code.claude.com/docs/en/agent-sdk/agent-loop) の「Budget headroom」                |

## 起動と引数

| 挙動                                                                                                                                                                                                                                                                                                                                               | 版                         |
| -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------- |
| `--tools` に存在しない名前を書いても黙って無視され、終了コード 0 で終わる。`--tools Bogus` だけなら組み込みツール 0 個で動く。名前は起動する側で検査し、stream-json の `init` 行の `tools` で確かめる                                                                                                                                              | 2.1.322                    |
| `--allowedTools` に書いても、`--tools` に無い組み込みツールは増えない                                                                                                                                                                                                                                                                              | 2.1.322                    |
| `--tools` で組み込みツールを絞っても、API へのリクエストには CLI が `advisor` ツール（`type: advisor_20260301`、`model` は上位モデル）の定義を足す。セッション JSONL の `api-request-shape` 行で見える。約30セッション（Haiku 5.5）で呼ばれたことは無い。使われたモデルを JSONL で数えるときは、文字列で探さず assistant の `message.model` を見る | 2.1.354                    |
| `--allowedTools` のルールは、別々の引数・1引数にスペース区切り・1引数にカンマ区切りのどれでも効く。`Bash(git commit *)` の括弧の中のスペースでは切れない                                                                                                                                                                                           | 2.1.322                    |
| `--add-dir` は可変長で、後ろの位置引数（プロンプト）を値として飲み込み、エラーになる。`--allowedTools` も可変長。プロンプトは `-p` の直後に置くか、可変長のフラグの後に別のフラグを挟む                                                                                                                                                            | 2.1.326                    |
| 標準入力がパイプだと、EOF まで読んでから始まる。親の開いたままのパイプを継承させると、始まらずに止まって見える。使わないなら `DEVNULL` にするか閉じる                                                                                                                                                                                              | 2.1.326                    |
| Windows では、`claude.exe` へ渡す引数が 32,700 文字なら起動し、33,000 文字では `WinError 206` で起動しない。`"` は `\"` に伸びるので余裕を見る                                                                                                                                                                                                     | 2026年12月（版の記録なし） |
| `--append-system-prompt-file` は `--restricted` と併用でき、日本語の UTF-8（BOM なし）のファイルも、日本語のファイル名も効いた（各1回）。長い指示はこれで渡せる                                                                                                                                                                                    | 2.1.354                    |

`--restricted` だけでは、claude.ai アカウントのコネクタの MCP ツールが入ることがある（2.1.322。入らない回もあった）。指定した MCP だけにするには `--strict-mcp-config` も付ける。

## 終了コードと結果

`--output-format json` のとき（終了コードの上3行は2026年9月、2.1.278。不正なモデル名は 2.1.322、拒否は 2.1.326）:

| ケース                      | 終了コード | 標準出力                                                                                        |
| --------------------------- | ---------- | ----------------------------------------------------------------------------------------------- |
| 成功                        | 0          | `subtype=success`、`is_error=false`、`terminal_reason=completed`                                |
| `--max-budget-usd` の超過   | 1          | `subtype=error_max_budget_usd`、`is_error=true`、`terminal_reason=budget_exhausted`             |
| 不正なフラグ                | 1          | 空。理由は標準エラー                                                                            |
| 存在しないモデル名          | 1          | **`subtype=success`** のまま `is_error=true`、`terminal_reason=api_error`                       |
| 権限で操作が拒否された      | **0**      | `subtype=success`。拒否は `permission_denials` にだけ出る                                       |
| `plan` モードで変更を頼んだ | **0**      | `subtype=success`、`permission_denials` は空。変更は何も残らない（2.1.322、stream-json で確認） |

存在しないモデル名は、`stream-json` でも同じ `result` になり、その前に `init` 行も出る。約2秒で終わり、費用は 0（2.1.354、1回）。

成否は終了コードや `subtype` だけで決めず、`is_error`・`permission_denials` と、成果物そのものを見る。

### 途中で止める可能性があるなら stream-json

`--output-format json` は最後に1回だけ出すので、途中で強制終了すると `session_id` も取れない。`--output-format stream-json --verbose` なら次のとおり（2.1.326）。

- `system`/`init` 行に `session_id`・`tools`・`permissionMode`・`cwd`・`model` が載る。止めても、それまでに出た行は残る。
- `result` 行は `json` の出力と同じキーを持つ。`model_usage_since_last_result` だけは `result` 行にあり、`json` の出力には無かった（下の「費用」）。
- 拒否はその場で `system`/`permission_denied` 行にも出る（公式どおり）。
- 標準エラーも並行して読む。読まないとパイプが詰まって子が止まりうる。

プロセスツリーの強制終了の後も、同じフラグを付けた `--resume <session_id>` で続けられた（2.1.326）。止める前に終わったツールの結果は覚えていて、生成の途中だった発言は残らなかった。編集途中のファイルは残るので、続ける前に作業ツリーを確かめる。

止めた時点ごとの続き方（2.1.354、各2回）:

- コマンドの実行中: 継続した側は、そのコマンドを「中断され、結果は不明」と正しく扱い、終わっていたコマンドはやり直さなかった。
- `Write` の入力を生成している途中: ファイルは作られていなかった。継続した側は、済んでいたファイルを作り直さず、残りを新しい指示どおりに書いた。

### 費用

継続した run の `total_cost_usd` と `duration_api_ms` は、その会話の累計。`num_turns`・`duration_ms` は1回分（2.1.337）。

- **1回分の費用は、stream-json の `result` 行にある `model_usage_since_last_result` のモデルごとの `costUSD` の合計。** 初回の run では累計と同じ値になる（2.1.337）。2.1.326 の `json` の出力にはこのキーが無く、2.1.337 の `json` は未確認。無ければ、前の run の `total_cost_usd` との差で求める。
- 公式の説明では、累計は 2.1.277 より前は再開のたびに 0 から始まり、保存されるのはプロセスが正常に終了したとき。**強制終了した run の費用は取れないことがある。** ツールを1回使った直後に止めた1回では、次の run の1回分にも累計にも入らず、後から取れなかった（2.1.354）。公式の cost-tracking の「Recover totals after a session crash」には、届いた `assistant` 行の `usage` から入力側のトークンだけを求める方法がある（試していない）。
- `--max-budget-usd` の残額はエージェントにも見えている。上限 $0.003 で12ファイルの作業を頼むと、3ファイルで「上限に達するため止めた」と自分で切り上げ、**`success`・終了コード 0** で終わった（2.1.354、1回）。`success` を「頼んだことが全部済んだ」とは読まない。
- 上限を超えて `error_max_budget_usd` になった run でも、`model_usage_since_last_result` は入る（2.1.354、1回）。

## 継続（`--resume`）

付け直しが要るフラグは上の公式ページを参照。付け直さないと、エラーにならずに利用者の設定のツールやコネクタが入った状態で動く（2.1.326 で確認）。最初の run で絞った権限は、継続のたびに同じフラグで絞り直す。

| 挙動                                                                                                                                                                                                                                                                                                                                                           | 版                         |
| -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------- |
| 別の cwd から継続しても成功し（公式どおり）、**ツールは新しい cwd で動く**。JSONL は元のプロジェクトの場所に追記される。取り違えてもエラーにならない                                                                                                                                                                                                           | 2.1.326                    |
| 同じセッションへ同時に3本の継続を投げると、3本とも成功し、同じ JSONL に混ざって追記された。公式によると、後で再開したときに一方の発言が欠けることがある。起動する側で直列にするか、`--fork-session` で分ける                                                                                                                                                   | 2.1.326                    |
| 継続に別の `--append-system-prompt` を付けても効かない（公式どおり）。**その継続に `--system-prompt-snapshot off` を足しても初回の文面のままだった。** 公式は `off` なら毎回組み直すと説明している。初回から `off` にした場合は測っていない                                                                                                                    | 2.1.326                    |
| 上と**食い違う結果**: 継続に `--system-prompt-snapshot off` と新しい文の `--append-system-prompt-file` を付けると、新しい文が効いた（1回）。版も渡し方も上の行と違い、どちらの差かは分からない。使う版で確かめる                                                                                                                                               | 2.1.354                    |
| `--system-prompt-snapshot off` でも、前の回と同じ文なら会話のキャッシュは効いた。文を変え、同時に MCP ツールも外した継続では、約48,000トークンがキャッシュに書き直された（各1回。どちらの変更のせいかは分けていない）                                                                                                                                          | 2.1.354                    |
| `--fork-session` では、会話は引き継ぎ、初回の `--append-system-prompt` の文面は引き継がなかった                                                                                                                                                                                                                                                                | 2.1.326                    |
| `--model` を変えて継続すると、同じ `session_id` のまま新しいモデルになり、前の発言も覚えていた                                                                                                                                                                                                                                                                 | 2026年12月（版の記録なし） |
| Haiku の会話を `--model sonnet` で継続すると、`model_usage_since_last_result` には Sonnet の分だけが入り、会話の大半が新しいモデルのキャッシュに書き直された（キャッシュがモデルごとなのは公式どおり。1回）                                                                                                                                                    | 2.1.354                    |
| 無い `session_id` では `init` 行が出ず、`result` 行だけが `subtype=error_during_execution`・`is_error=true`・終了コード 1 で出る。`session_id` は渡した値のままなので、有効な ID だった証拠にしない。`model_usage_since_last_result` は null。理由（`No conversation found with session ID`）は `errors` と標準エラーに出る（文と終了コードは公式どおり。1回） | 2.1.354                    |
| `init` 行の直後に強制終了しても続けられ、止めた回の指示も覚えていた（1回。`session_id` が使えない場合が無いとは言えない）                                                                                                                                                                                                                                      | 2.1.354                    |
| 1回目と違うポートとトークンの HTTP の MCP サーバを渡しても、継続からそのまま使えた（1回）                                                                                                                                                                                                                                                                      | 2.1.354                    |

## 実行中に発言を足す（`--input-format stream-json`）

標準入力を開いたままにして、1行に1つ `{"type":"user","message":{"role":"user","content":"…"},"parent_tool_use_id":null,"uuid":"<UUID>"}` を書く。2.1.354、2026年12月、`--restricted --permission-mode acceptEdits`、`priority` は付けない（`next` と同じ扱い）。書いてあるもののほかは各1〜2回の確認。

**いつ届くか**（公式どおり）

| 書いた時点                                               | 結果                                                                                                                                     |
| -------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------- |
| ツールの実行中（3回）                                    | そのツールが終わった直後に、同じターンの中で届いた。残りの作業は新しい指示どおりに変わり、`result` は1回だけ。実行中のツールは止まらない |
| ツールを使わない文章の生成中（2回）                      | 今の応答は最後まで続き、1つ目の `result` の後に次のターンとして届いた。`result` は2回                                                    |
| `result` を受けた直後に書き、すぐ標準入力を閉じた（2回） | 失われず、次のターンとして実行された                                                                                                     |
| ツールの実行中に書き、すぐ標準入力を閉じた（2回）        | 失われず、同じターンの中で届いた                                                                                                         |

**届いたことの確かめ方**: 発言に `uuid` を付け、`--replay-user-messages` を付ける。モデルに渡る時点で、同じ `uuid` の `user` 行（`isReplay: true`）が出る。書いただけの段階では出ない。`command_lifecycle` 行でも、`command_uuid` が発言の `uuid` で、`state` が `queued`（受け取った）→ `started`（渡した）→ `completed` と進む。

**終わらせ方**

- 標準入力を開けている間は、`result` の後もプロセスは残る（30秒待っても残っていた）。閉じると約1秒で終了コード 0 で終わった。
- `result` が出ても、まだ replay の無い発言があれば次のターンが続く。**送った発言がすべて replay され、その後に出た `result` を最終結果とみなし、そこで閉じる。** `result` 行の `queued_turn_count` は、待っている発言があっても 0 だったので、判断に使えない。
- 標準入力を開けたままでも、プロセスツリーの強制終了で止まった。まだ届いていなかった発言は、`--resume` した会話に残らなかった（1回）。

**`result` が複数のときの分かれ方**: `permission_denials`・`num_turns`・`model_usage_since_last_result` はその `result` の分だけ、`total_cost_usd` は累計。全体の拒否は、すべての `result` を足すか `system`/`permission_denied` 行を集める。`system`/`init` 行もターンごとに出る（`session_id` は同じ）。

**起動の注意**

- `-p` の引数に書いたプロンプトは使われなかった（25秒待っても何も始まらず、標準入力に書いた発言だけが実行された。1回）。エラーも出ない。最初の指示も標準入力で渡す。
- `--resume`・`--mcp-config`（HTTP）・`--strict-mcp-config` と一緒に使えた。途中で足した指示で、MCP ツールも呼ばれた（1回）。

測っていないこと: `priority` の `now`・`later`、バックグラウンドのコマンドやサブエージェントが残っているときの終わり方、Windows 以外。

## 権限モードと通る操作

どれも `--permission-prompts none` を付け、答える相手がいない状態。

### Bash（`--restricted --tools Read,Write,Bash`、2.1.326）

| モード              | 読み取り（`ls`・`git status`） | プログラムの実行（`node -e`） | cwd の中への書き込み（`echo > file`） |
| ------------------- | ------------------------------ | ----------------------------- | ------------------------------------- |
| `acceptEdits`       | 通る                           | 拒否                          | 通る                                  |
| `auto`              | 通る                           | 通る（分類器の判定）          | 通る                                  |
| `manual`・`dontAsk` | 通る                           | 拒否                          | 拒否                                  |
| `plan`              | 通る                           | モデルが実行を見送る          | モデルが実行を見送る                  |

- `--allowedTools "Bash(node:*)"` を足すと、`acceptEdits`・`manual`・`dontAsk` でも `node` は通る。`manual`・`dontAsk` の書き込みは拒否のまま。
- `acceptEdits` では、許可ルールが無くても cwd の中の `rm` が通る（2.1.322）。
- `manual`・`dontAsk` では `Write` ツールも、許可ルールが無ければ拒否される（2.1.322）。
- `WebFetch`・`WebSearch` は `--tools` に入れても、許可ルールが無いと `--restricted` の `acceptEdits` ではすべて拒否された。`WebFetch(domain:example.com)` のように許可する（2.1.322）。
- `plan` では、`--model haiku` でも `modelUsage` に Sonnet が混ざった（2.1.326）。公式によると、Haiku のセッションは plan モードで Sonnet に上がる。計画のファイルは作業ディレクトリの外の `~/.claude/plans/` に書かれた（2.1.322）。

### 許可ルールに合う形・合わない形

`--restricted`・`acceptEdits` で、許可を `Bash(uv run pytest:*)` と `git add`・`git commit` にした結果（2.1.354、各1回）。公式の [permissions](https://code.claude.com/docs/en/permissions) の説明だけでは予想しにくい拒否と、比べるための通った形（公式どおり）を挙げる。

| 打った形                                               | 結果 |
| ------------------------------------------------------ | ---- |
| `uv run pytest -q`、`uv run pytest -q 2>&1 \| tail -5` | 通る |
| `uv run -q pytest`（コマンド名の前にフラグ）           | 拒否 |
| `cd tests && uv run pytest -q`                         | 通る |
| `cd "$PWD" && uv run pytest -q`                        | 拒否 |
| `uv run pytest -q; echo "EXIT $?"`                     | 拒否 |
| `echo "$VIRTUAL_ENV"`                                  | 拒否 |

- 下の3つの拒否は変数の展開のためとみられるが、変数を除いた同じ形とは比べていない。拒否の行には、どの部分が理由かは出ない。
- `| tail` を付けると、テストが失敗しても `tool_result` は失敗にならない（パイプの終了コードになる）。テストの成否を `is_error` だけで判定しない。

### 作業ディレクトリの外に届く条件

**`-p` では確認が出ないので、通る組み合わせでは気付かないまま外を読み書きする。** 本当に閉じ込めたいなら、コンテナなど OS の側の隔離を使う。

| 構成                                               | 外への操作                                                                                                                | 版      |
| -------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------- | ------- |
| `--restricted`（`acceptEdits`）                    | ファイル系ツール・Bash とも拒否                                                                                           | 2.1.326 |
| `--restricted` ＋ `auto`                           | ファイル系ツールは拒否。**Bash の `echo > <外>` は分類器が通した**                                                        | 2.1.322 |
| `--restricted` ＋ `bypassPermissions`              | 起動しない（公式どおり。終了コード 1、標準出力は空）                                                                      | 2.1.322 |
| `bypassPermissions` ＋ `--setting-sources ""`      | **読み書きも `git commit` も確認なしで通る。** 設定・フック・`CLAUDE.md` は読み込まれないが、閉じ込めの代わりにはならない | 2.1.322 |
| `--setting-sources project`（`--restricted` なし） | `acceptEdits`・`manual`・`dontAsk` は Read / Write を拒否。**`auto` は Read・Write とも通り、`plan` は Read が通る**      | 2.1.354 |

- 例外として、一時ディレクトリ（`%TEMP%` の下）の Read は、`acceptEdits` なら `--restricted` でも `--setting-sources project` でも通った（2.1.354）。2.1.322・2.1.326 の `--restricted` では、一時ディレクトリの下とみられる外のパスの Read も拒否された。差の原因は不明なので、一時ディレクトリに秘密を置いて守れるとは考えない。
- `--restricted` でも `--add-dir` で足したディレクトリの中は、`acceptEdits` なら Read・Write・Edit と Bash の書き込みが通る（2.1.326）。

## プロジェクトの指示を読み込ませる

2.1.354 で確認。

- `--restricted` を付けると `CLAUDE.md` は入らない。`--setting-sources project` を併用しても入らない。
- `--restricted` を外して `--setting-sources project --settings '{"disableAllHooks":true}'` にすると、プロジェクトの `CLAUDE.md`・条件付きの rules・スキルが入り、フックは動かない（公式によると、managed 設定のフックは止まらない）。ただし `auto` では外の読み書き、`plan` では外の読み取りが通るようになる（上の表の最後の行）。
- 信頼していないフォルダの `permissions.allow` は無視され、標準エラーに警告が出る。信頼済みのフォルダで許可ルールがどう効くかは測っていない。
- `Skill` ツールは、`bypassPermissions` 以外の5モードでは許可ルール無しで通った（`bypassPermissions` での可否は記録が無い）。スキルを使うかはモデルが決めるので、必ず使わせたいならプロンプトで名指しする。

## MCP サーバを渡す

2.1.326 で確認。

- MCP ツールは `--tools` に書かなくても入る（公式どおり）。使わせるには許可が要り、許可ルールが無いと `acceptEdits`・`plan`・`dontAsk` で自動拒否された（終了コードは 0）。`auto` は分類器が通し、`bypassPermissions` は通る。
- `--allowedTools mcp__<server>__<tool>` で `acceptEdits`・`dontAsk`・`manual` は通る。`plan` は、許可ルールに加えてツールの `readOnlyHint: true` も要った。`readOnlyHint` は、実際に読み取り専用のツールにだけ付ける。
- 秘密の値はコマンドラインに書かない。`--mcp-config` の `headers` に `"Bearer ${MY_TOKEN}"` と書き、子の環境変数で渡すと展開される。このとき、トークンはセッションの JSONL にも残らなかった。
- HTTP の MCP サーバが 403 を返しても run は失敗せず、ツールが無いまま正常終了する。
- 1つのサーバの2つのツールのうち、片方だけを `--allowedTools` に入れると、入れた方は通り、もう一方は自動拒否されて `permission_denials` に入った。拒否される方も `init` 行のツールの一覧には出る（2.1.354、2026年12月、Windows・Haiku 5.5・`--restricted`・`acceptEdits`、1回）。

## 起動する側のプロセス

2.1.354、Windows で確認。

- **起動した親だけを強制終了しても、`claude` は残って作業を続ける**（2回）。ファイルを書き、最後まで進んで自分で終わった。止めるときはプロセスツリーごと止める。親が落ちた後に探せるよう、PID を残しておく。
- `uv run` で起動した親の `VIRTUAL_ENV` と `PATH` は、`claude` が実行するコマンドまで伝わる。依存に `pytest` の無いリポジトリで `uv run pytest` を打たせると、親の venv の `pytest` と Python で動いた（1回）。作業対象の環境で動かしたいなら、子に渡す環境変数から除く（除いた場合は測っていない）。

## 自分で測るときの注意

- Claude Code の中から起動すると `CLAUDE*` の環境変数が子に引き継がれる。利用者の端末と同じ条件にしたいなら除く。
- `%TEMP%` の下のリポジトリでは、フラグ無しでもプロジェクトの `CLAUDE.md` が入らず、対照にならなかった（2.1.354、原因は不明）。別の測定では、信頼していないフォルダで、フラグ無しでも作業ディレクトリの `CLAUDE.md` が入らず、信頼済みのフォルダでは入った（2.1.354、各2回）。同じ原因の可能性があるが、確かめていない。
- Git Bash からプロンプトに `C:/…` を書くと、パスが変換されることがある。`MSYS2_ARG_CONV_EXCL='*'` で止められる。
