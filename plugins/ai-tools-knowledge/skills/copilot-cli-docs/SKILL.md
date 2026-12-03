---
name: copilot-cli-docs
description: Use when answering questions about the GitHub Copilot CLI (`copilot` command) — options, commands, help topics, MCP config, permissions, etc. Grounds answers in the CLI's own `--help` output instead of training-data memory, which may be stale.
meta:
  tag: []
  requires_repo_tools: none
  requires_env: none
  dependencies: python, copilot-cli
  requires_install: none
  requires_hooks: none
  requires_skills: none
  status: stable
  description: no description
  version: 1.1.0
---

# GitHub Copilot CLI ヘルプ参照

GitHub Copilot CLI（`copilot` コマンド）に関する質問に、学習データの記憶ではなく `copilot --help` の実際の出力を根拠に回答するためのスキル。

## 参照先

`output/` は `copilot --version` が `version` に記録した版のスナップショット（1.0.119 で取得）。

| ファイル                               | 中身                                                                                               | 使いどころ                                                                                                      |
| -------------------------------------- | -------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------- |
| `output/help_result.yaml`              | `copilot --help` を構造化したもの（`options` / `commands` / `help_topics` / `examples`）           | オプション名・フラグの説明、サブコマンドとトピックの一覧                                                        |
| `output/topics/<topic>.txt`            | `copilot help <topic>` の全文（permissions・environment・config・providers・limits・logging など） | 権限ルールの書式、環境変数、設定キー、BYOK、ログなど `--help` が「`copilot help <topic>` を見よ」と案内する詳細 |
| `output/commands/<cmd>[.<sub>...].txt` | サブコマンドの `--help` 全文（例: `mcp.add.txt`、`plugin.marketplace.add.txt`）                    | `copilot mcp add` などサブコマンドの引数とオプション                                                            |

## 手順

1. **版を確かめる**

   - `copilot --version` と `help_result.yaml` の `version` を比べる。違えば下の再生成を先に行う
   - 再生成は、このスキルのディレクトリを作業ディレクトリにして `python generate_copilot_help_yaml.py`（取得から 24 時間以内なら `--force` が要る）。Copilot CLI と Python（PyYAML）が必要。`uv run --with pyyaml python generate_copilot_help_yaml.py --force` でも動く。実行前に内容を確認する
   - 再生成すると `topics/`・`commands/` は作り直され、消えたトピックやコマンドのファイルは残らない

2. **該当ファイルを Read/Grep して回答する**

   - オプション・サブコマンド名・Examples は `help_result.yaml`、仕組みや書式の詳細は `topics/`、サブコマンドの引数は `commands/` を引く
   - 回答には、どのファイルのどのオプション/トピックを参照したかを明示する（例: `--allow-tool` オプションの説明と `topics/permissions.txt` の Tool rules に基づく、など）
   - スナップショットに無い内容は、記憶で補わず「ヘルプには記載がない」と伝える
