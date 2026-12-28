---
# 前提条件: `claude` CLI（Claude Code）がインストールされ、PATHから呼び出せること。
# 棲み分け: CLIのオプションやサブコマンドの確認はclaude-cli-docs、Claude Codeの機能仕様はclaude-code-docsを使う。
# 副作用（コード変更・シェル実行）とAPI課金があるため、ユーザーが明示的に呼び出した場合だけ使う。
name: claude-cli-use
description: Use when delegating a coding, analysis, or research task to the Claude Code CLI (`claude`) as a one-shot non-interactive worker, including choosing Sonnet, Haiku, or Opus by task difficulty. Do not use for interactive Claude Code sessions or for answering detailed CLI option questions.
argument-hint: <claude CLIに委譲するタスクの説明>
disable-model-invocation: true
allowed-tools: Bash(claude *), PowerShell(claude *)
meta:
  tag: []
  requires_repo_tools: none
  requires_env: none
  dependencies: none
  requires_install: claude-cli
  requires_hooks: none
  requires_skills: claude-cli-docs, claude-code-docs
  status: stable
  description: no description
  version: 1.0.7
---

# Claude CLI 非対話実行

Claude Code CLI（`claude`）を、`-p`/`--print`による単発の非対話実行で使う。対話セッションやスラッシュコマンドの操作は対象外とし、必要ならユーザーに通常の`claude`起動を案内する。

## 前提条件

実行前に`claude --version`でCLIが使えることを確認する。コマンドが見つからない場合は、インストール・PATH設定・認証をユーザーに案内し、未認証のまま実行しない。

CLIのオプションや現在のモデルIDに不確実さがある場合は、[claude-cli-docs](../claude-cli-docs/SKILL.md)を使って`claude --help`の実出力を確認する。終了コード・`--resume`・権限モードごとに通る操作など、`claude -p`の実際の挙動は[headless-findings.md](../claude-cli-docs/headless-findings.md)にある。Claude Codeの設定・機能の仕様確認には[claude-code-docs](../claude-code-docs/SKILL.md)を使う。

## モデル選択

タスクを分類してから、次の基準で`--model`を選ぶ。

| タスクの性質                                                             | モデル             | `--model` |
| ------------------------------------------------------------------------ | ------------------ | --------- |
| 通常の実装、レビュー、設計、日常的なコード作業                           | **Sonnet（既定）** | `sonnet`  |
| 事実収集、広範囲の読み取り、ログ・ドキュメント調査、要約                 | **Haiku**          | `haiku`   |
| 難しい設計判断、複雑なデバッグ、セキュリティ・正確性が最重要の高度な推論 | **Opus**           | `opus`    |

- 判断に迷ったら`sonnet`を使う。
- 調査タスクでも、変更の実装や難しい因果推論が主目的なら`sonnet`を使う。読み取り量が多いだけで高度な推論が必要でなければ`haiku`を使う。
- Fable（`--model fable`）はOpusより高額なので既定では使わない。ユーザーが指定したときか、Opusでは足りないと判断して承認を得たときだけ使う。後者では実行前に「なぜFableが必要か」「Opusとの差」「実行するコマンド」を提示し、ユーザーの明示的な承認（例:「Fableで実行して」）を得るまでCLIを実行しない。
- `model not found`が出た場合だけ`claude --help`で利用可能なモデル指定を確認する。指定されたモデルを別モデルへ黙って置き換えない。

## 実行の基本形

通常の委譲はSonnetで行う。どの実行にも`--max-budget-usd`で費用の上限を付ける（金額はタスクの規模で決める）。

```bash
claude -p --model sonnet --max-budget-usd 1 "<タスクの説明>"
```

調査・要約など、変更を伴わないタスクはHaikuと読み取り用ツール制限を併用する。

```bash
claude -p --model haiku --max-budget-usd 0.2 --tools Read,Grep,Glob --permission-mode plan "<調査タスクの説明>"
```

難しい推論を要するタスクはOpusで行う。

```bash
claude -p --model opus --max-budget-usd 2 "<高度な推論を要するタスクの説明>"
```

- `-p`/`--print`を必ず付け、単発の結果を受け取る。後続処理で機械的に解析する場合だけ`--output-format json`を追加する。
- `--max-budget-usd`は`--print`のときだけ効く。呼び出し側の費用上限は委譲先に及ばないので、委譲先のコマンドに必ず付ける。
- プロンプトには、目的、対象範囲、期待する出力、変更可否、検証方法を明記する。大きなタスクは独立した小さな委譲に分割する。
- 現在の作業ディレクトリを委譲先として使い、必要な追加ディレクトリだけ`--add-dir`で許可する。
- 委譲先もプロジェクト配下の`CLAUDE.md`、設定、スキル等を読み込むことがある。読み込みによる前提や副作用が不要な読み取り専用タスクでは、プロンプトで対象と禁止事項を明示し、必要に応じて`--tools`で範囲を絞る。
- `--bare`は`CLAUDE.md`の自動読み込み・フック・プラグイン同期なども止めるが、認証が`ANTHROPIC_API_KEY`（または`--settings`で渡す`apiKeyHelper`）に限られ、OAuthログインやキーチェーンを読まない。APIキーで認証している環境でだけ使い、使えるか分からなければ付けない。

## 前のセッションを続けるとき

`claude -p --resume <セッションID> "<続きの指示>"`で、同じ会話を続けられる（2.1.358、macOSで確認）。

- **そのセッションが開いていないことを先に確かめる。** 端末で開いているセッションに`-p --resume`すると、警告なしに同じ記録へ書き込み、元の画面の会話には入らないまま会話が分かれる。開いているかは`claude agents --json`で分かる。
- モデルは引き継がれるが、権限モードは引き継がれず`default`になる。作業フォルダも引き継がれないので、元のフォルダで実行する。
- `claude --bg --resume <ID>`は、次の場合に元のセッションを続けず**写しを作る**。終了コードは0なので、出力の短いIDが元のIDの先頭と同じかで確かめる。
  - 元のセッションが開いている
  - 以前backgroundだったセッションに、`--model`などの引数を付けた

## 権限と副作用

読み取り専用タスクでは、`--tools Read,Grep,Glob --permission-mode plan`のように書き込み・シェル実行を許可しない構成を優先する。実装タスクでは、通常のClaude Code権限確認を残したまま実行する。

`--dangerously-skip-permissions`は既定で付けない。ユーザーが対象ディレクトリ、変更内容、リスクを理解したうえで明示的に許可した場合に限り、信頼できる隔離環境でのみ使用する。CLIヘルプにも「インターネット接続のないサンドボックス向けに推奨」とあるため、通常の作業環境で権限確認をバイパスしない。

完了後は、委譲先の変更ファイル、実行結果、検証結果を確認し、失敗・指示不履行・見落としがあればそのまま採用せず、必要な修正や再委譲を行う。
