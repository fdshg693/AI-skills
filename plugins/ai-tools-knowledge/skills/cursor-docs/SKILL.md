---
name: cursor-docs
description: Use when answering questions about Cursor, now called Grok Build — the desktop Agents Window (`.cursor/`) and what its official docs say about features, settings, Agent mode, Plan mode, rules, skills, subagents, hooks, MCP, cloud agents, SDK, models & pricing, integrations, etc. Grounds answers in the latest official docs (docs.grok.com/build, formerly cursor.com/docs) instead of training-data memory, which may be stale. Not for the flags of the legacy CLI (`agent` / `cursor-agent`; use cursor-cli-docs).
allowed-tools: Bash(uv run "${CLAUDE_SKILL_DIR}/*.py" *) PowerShell(uv run "${CLAUDE_SKILL_DIR}/*.py" *)
# !`<command>`を使ってスクリプトを実行することで、確実にコマンドを実行できるようにする。
meta:
  tag: []
  requires_repo_tools: none
  requires_env: none
  dependencies: requests
  requires_install: uv
  requires_hooks: none
  requires_skills: none
  status: stable
  description: no description
  version: 1.0.7
---

!`uv run "${CLAUDE_SKILL_DIR}/download_cursor_reference.py" || echo "起動時の download に失敗しました。output/llms.txt に前回取得した内容があればそれを使えます。"`

# Grok Build（旧 Cursor）最新ドキュメント参照

Grok Build（旧 Cursor）の Agents Window に関する質問に、学習データの記憶ではなく公式ドキュメント `docs.grok.com/build` を根拠に回答するためのスキル。

## どの製品の文書か

`cursor.com/docs/*` は `docs.grok.com/build/*` に転送される。文書は次の 2 つの製品に分かれていて、同じ機能でも仕様が違う。

| 製品                                     | URL                            | 設定フォルダ | このスキル                                   |
| ---------------------------------------- | ------------------------------ | ------------ | -------------------------------------------- |
| Agents Window（デスクトップ。旧 Cursor） | `/build/agents-window/` の下   | `.cursor/`   | 対象                                         |
| Terminal UI（新しい端末版 `grok`）       | `/build/` の下のうち、それ以外 | `.grok/`     | 索引には載るが、Agents Window の根拠にしない |
| 旧 CLI（`agent`・`cursor-agent`）        | 公式文書は無くなった           | `.cursor/`   | 対象外。**cursor-cli-docs** スキルを使う     |

- `cursor.com/docs/cli/*` を開くと、旧 CLI ではなく `grok` の説明が出る。旧 CLI の質問に、その内容で答えない。
- Agents Window の文書に無い挙動を、`grok` の文書から補わない。フックのイベント名・時間切れ・失敗時の扱いや、`.cursor/rules/` の `.md` の扱いが違う。
- SDK・Cloud Agents・管理・料金のページも、URL は `/build/agents-window/` の下にある。

## 手順

1. **関連箇所を探す**

   - `./output/llms.txt` を Grep/Read して、質問に関連しそうなページの URL を特定する。`docs.grok.com/llms.txt` のうち、URL が `/build/` のものだけを残した索引
   - 各行は `- [分類 — ページ名](URL)` の形。見出し（`## Grok Build — Agents Window`・`— Terminal UI`・`— Cloud and APIs`・`— Admin & plans` など）で大まかに絞り込める

2. **該当ページの本文を取得する**

   - 見つけた `.md` で終わる URL を WebFetch で取得する。加工済みの Markdown がそのまま返る
   - 複数ページにまたがりそうな質問は、関連しそうな URL を複数 WebFetch してよい
   - ページの先頭に「On the other surface」とあれば、もう一方の製品の対応ページへの案内

3. **回答する**

   - 取得した本文に基づいて回答し、どちらの製品の話かと、参照した URL を明示する
   - `./output/llms.txt` に該当ページが見つからない場合は、その旨を伝えた上で `https://docs.grok.com/build` や `https://cursor.com/changelog` を WebFetch 等で直接探索してもよい

## 料金を聞かれたとき

旧 Cursor プランの契約は続いていて、料金の体系が新しいもの（X のサブスクリプション）と違う。どちらの契約かを確かめ、旧プランなら `/build/agents-window/account/pricing/legacy-cursor-plans.md` を根拠にする。

## 補足

- スクリプトはこのスキルのディレクトリを基準に `output/` を読み書きする
- ダウンロードは24時間以内に取得済みならスキップされる（`--force` で強制再取得）。`/build/` のページが 1 件も無ければエラーにし、前回の `output/llms.txt` を残す
- `llms-full.txt` も公開されているが、API や Grok 本体を含む全ページの連結で大きいので使わない
- `output/llms.txt` は生成物だが、ネットワークが使えない環境でも索引だけは参照できるようリポジトリにコミットして同梱している（本文自体はコミットされないため、本文が必要な質問には結局 WebFetch が要る）
