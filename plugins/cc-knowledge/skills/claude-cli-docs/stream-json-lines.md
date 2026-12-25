# `--output-format stream-json` の行の実測

`claude -p --output-format stream-json --verbose` の出力を、行ごとに読み取るプログラムを書くときに読む。起動・終了コード・費用・継続は [headless-findings.md](headless-findings.md)。

- 環境: CLI 2.1.354、Windows 11、Haiku 5.5、2026年12月。`acceptEdits`・`--restricted`・`--permission-prompts none`。MCP ツールあり。
- 断りの無いものは、読む・書く・許可したコマンド・拒否されるコマンド・MCP ツールを順に行わせた**1回**の結果（約19秒、35行、約141KB）。ここに無い種類の行もありうるので、知らない `type`・`subtype` は無視して先へ進む作りにする。
- 各行の型とフィールドは公式の [agent-sdk/typescript](https://code.claude.com/docs/en/agent-sdk/typescript) を見る。ここには、出る時と量など、実際に動かして分かったことだけを書く。

## 出た行

| 行（`type` / `subtype`）                       | 出た時                                                                                                                                |
| ---------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------- |
| `system` / `init`                              | 最初に1回。約6KB。継続（`--resume`）でも毎回最初に出て、`session_id` は変わらなかった（6回）。先頭とは決め打ちしない（下の注意）      |
| `rate_limit_event`                             | 最初の応答の前に1回                                                                                                                   |
| `system` / `thinking_tokens`                   | 思考の途中。1回の思考で2行                                                                                                            |
| `assistant`                                    | 応答のブロックごとに1行                                                                                                               |
| `system` / `task_started`・`task_notification` | `sleep 5` のときだけ（届く時は下の注意）。すぐ終わる `git add` では出なかった                                                         |
| `system` / `permission_denied`                 | 拒否された直後                                                                                                                        |
| `user`                                         | ツールの終了ごと（`tool_result`）                                                                                                     |
| `system` / `vcs_state_changed`                 | エージェントが `git commit` した直後（別の1回）。`kind: commit`・ブランチ・`cwd` が入る。公式の型の説明には見当たらない（2026年12月） |
| `result`                                       | 最後に1回。約5KB                                                                                                                      |

`--input-format stream-json` で発言を足した場合は、`init` と `result` がターンごとに出て、`command_lifecycle` の行も出る（[headless-findings.md](headless-findings.md) の「実行中に発言を足す」）。

## 読み取るときの注意

- **1つの応答は、ブロック（`thinking`・`text`・`tool_use`）ごとに別の行に分かれ、`message.id` が同じになる**（公式どおり）。行の数を応答の数として数えない。
- `init` が1行目とは限らない。無い `session_id` の継続では出ない（[headless-findings.md](headless-findings.md) の「継続」）。公式の [headless](https://code.claude.com/docs/en/headless) によると、プラグインの導入やフックの行が先に来ることもある。
- `thinking` の行の文は空で、`signature` だけが入っていた。
- `tool_use` の行は、コマンドの終了を待たずに届いた。**`task_started` は開始の約5秒後だったので、開始の合図には使えない。** 開始は `tool_use` の行で見る。
- `tool_result` の `is_error` は、拒否では `true`、成功では `false` か、キー自体が無い。
- この回の拒否は、`permission_denied` と、`is_error: true` の `tool_result` の2行になった。`tool_use_id` で対応が取れる。`permission_denied` にコマンドの文は入らないので、`tool_use` の行から取る。公式によると `permission_denied` は出ないこともあり、正は `result` 行の `permission_denials`。2件と数えない。
- **ツールの結果は、同じ行の `message`（モデルに渡した文）と `tool_use_result`（構造化された出力。形はツールごとに違う）の両方に入る。** 約48KB のファイルを `Read` した行は約100KB になった。ほかの行は最大でも約6KB。1行の長さに上限のある読み方（Python の `asyncio` の `StreamReader` は既定で 64KiB）では、上限を上げる。
- 日本語は `\u` に変換されず、UTF-8 のまま出た。Windows では、読む側で UTF-8 を明示する。
- 標準出力に JSON でない行は無く、標準エラーは空だった。

## 保存・表示するとき

- `cwd` などの絶対パスが入る。Windows ではユーザー名を含むことが多い。
- ツールの結果がそのまま入るので、読んだファイルやコマンドの出力に秘密があれば残る。
- この回では、`--mcp-config` の `headers` に環境変数で渡したトークンの値も、名前に TOKEN・KEY・SECRET・PASS を含む環境変数の値も、出力に無かった。
