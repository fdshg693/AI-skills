---
name: vscode-copilot-docs
description: Use when answering questions about GitHub Copilot's presence inside VS Code itself (Copilot Chat, Agent mode/Agents window, agent customization, MCP servers, inline suggestions, custom instructions/prompt files, etc.). Grounds answers in a curated excerpt of code.visualstudio.com's official docs instead of training-data memory, which may be stale.
meta:
  tag: []
  requires_repo_tools: aim
  requires_env: OPENROUTER_API_KEY
  dependencies: pyyaml
  requires_install: uv, cd tools/llm/aim && pnpm install && pnpm build && pnpm add -g .
  requires_hooks: none
  requires_skills: vscode-docs,github-copilot-docs,aim-cli
  status: stable
  description: no description
  version: 1.0.11
---

# VS Code 内の GitHub Copilot 最新ドキュメント参照（抜粋版）

VS Code エディタに統合された GitHub Copilot 機能（Chat, Agent mode, Agents window, MCP, カスタムインストラクション等）に関する質問に、学習データの記憶ではなく `code.visualstudio.com` の公式ドキュメントを根拠に回答するためのスキル。

## 依存・外部送信

ページ本文はこのスキルでは取らない（抜粋の URL を WebFetch する）。`generate_copilot_excerpt.py` と `verify_agent_relevance.py` は判定が目的で、実行すると索引や抜粋を aim 経由で OpenRouter に送る。料金が発生する。`OPENROUTER_API_KEY` が要る。

- `--model` は利用者が略記を指定したときだけ渡す。省略時はその PC の aim の default に任せる。略記の choices は固定しない
- `requires_install` の `cd tools/llm/aim && pnpm install && pnpm build && pnpm add -g .` はこのリポジトリ専用。配布先に `tools/llm/aim` は無い。導入は aim の README を見る

## 手順

1. **抜粋ファイルを探す**

   - `./output/copilot-excerpt.md` を Grep/Read して、質問に関連しそうなページの URL と短い説明を特定する
   - Copilot の機能はほぼ `## AI in VS Code` に並ぶ（Chat・Agents window・ツール・カスタマイズ・MCP・ガイド・リファレンス・トラブルシューティング）。それ以外は `## Extension Guides`（拡張機能からの AI API）、`## Agent Foundations` などの学習コース、Source Control などの節にある Copilot 関連ページ
   - URL は上流の llms.txt どおり `.md` 付き（Markdown 版のページ）。そのまま WebFetch してよい

2. **該当ページの本文を取得する**（説明文だけで回答できない場合）

   - 見つけた URL を WebFetch で取得する
   - 複数ページにまたがりそうな質問なら、関連しそうな URL を複数 WebFetch してよい

3. **回答する**

   - 取得した本文に基づいて回答し、参照した URL を明示する
   - `./output/copilot-excerpt.md` に該当ページが見つからない場合は、`vscode-docs` スキル（others プラグイン）の `output/llms.txt` 全体（VS Code の他機能も含む）を探すか、`https://code.visualstudio.com/docs` 配下を WebFetch 等で直接探索してもよい
   - GitHub Copilot 全般（GitHub.com 側の機能、Copilot CLI 単体、plans/billing 等）については [github-copilot-docs](../github-copilot-docs/SKILL.md) スキルの方が適切な場合がある
